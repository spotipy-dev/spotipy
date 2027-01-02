from __future__ import annotations

import errno
import json
import logging
import os
import stat
import tempfile
import time
from abc import ABC, abstractmethod
from json import JSONEncoder
from typing import TYPE_CHECKING, TypedDict

from spotipy import _deprecation
from spotipy.util import CLIENT_CREDS_ENV_VARS

if TYPE_CHECKING:
    import redis.client

__all__ = [
    "CacheHandler",
    "CacheFileHandler",
    "DjangoSessionCacheHandler",
    "FlaskSessionCacheHandler",
    "MemoryCacheHandler",
    "RedisCacheHandler",
    "MemcacheCacheHandler",
]

logger = logging.getLogger(__name__)

_POSIX = os.name == "posix"
_NOFOLLOW = getattr(os, "O_NOFOLLOW", 0)
# Never block opening a FIFO planted at the cache path; the fd checks reject it.
_NONBLOCK = getattr(os, "O_NONBLOCK", 0)

_LEGACY_KEY_WARNING = (
    "{cls} with no key= stores every user's token under the same key "
    "'token_info'. A multi-user app must pass key= with a value unique to each "
    "user (e.g. key=f'spotipy:{{user_id}}'). spotipy 3.0 changes the default key, "
    "and still reads the legacy 'token_info' key so existing tokens keep working.")


def _restrict_to_owner(fd, path):
    """Fix a cache file we own that others can read or write to 0600."""
    st = os.fstat(fd)
    if st.st_mode & (stat.S_IWGRP | stat.S_IWOTH | stat.S_IRGRP | stat.S_IROTH):
        logger.warning(f"Token cache {path} was readable or writable by others; "
                       f"restricting it to 0600.")
        try:
            os.fchmod(fd, 0o600)
        except OSError:
            logger.warning(f"Couldn't restrict token cache {path} to 0600; "
                           f"run chmod 600 on it.")


def _safe_read_fd(fd, path):
    """Return False if the open cache file must not be read (POSIX only).

    Rejects non-regular files and foreign-owned files that others can write.
    A foreign-owned file that is not writable by others is still used, with a
    warning (refused from spotipy 3.0). A file we own that is readable or
    writable by others (old spotipy under umask 002) is fixed to 0600.
    """
    if not _POSIX:
        return True
    st = os.fstat(fd)
    if not stat.S_ISREG(st.st_mode):
        logger.warning(f"Token cache {path} is not a regular file; ignoring it. "
                       f"Point cache_path at a regular file.")
        return False
    if st.st_uid != os.geteuid():
        if st.st_mode & (stat.S_IWGRP | stat.S_IWOTH):
            logger.warning(f"Token cache {path} is owned by another user and "
                           f"writable by others; ignoring it. Make the cache "
                           f"owned by the user running spotipy.")
            return False
        logger.warning(f"Token cache {path} is owned by another user; this will "
                       f"be refused in spotipy 3.0. Make the cache owned by the "
                       f"user running spotipy, or set cache_path to a file it owns.")
        return True
    _restrict_to_owner(fd, path)
    return True


def _write_refusal(fd):
    """Return why the open cache file must not be written, or None (POSIX only).

    Strict: only a regular file owned by us is written through.
    """
    if not _POSIX:
        return None
    st = os.fstat(fd)
    if not stat.S_ISREG(st.st_mode):
        return "cache is not a regular file"
    if st.st_uid != os.geteuid():
        return "cache is owned by another user"
    _restrict_to_owner(fd, "")
    return None


class _WriteRefused(Exception):
    """The in-place write was refused for a security reason (not an I/O error)."""


def _replace_with_retry(src, dst):
    # Windows refuses os.replace while another process has dst open.
    for attempt in range(5):
        try:
            os.replace(src, dst)
            return
        except PermissionError:
            if os.name != "nt" or attempt == 4:
                raise
            time.sleep(0.05 * (attempt + 1))


def _write_in_place(path, data):
    # Fallback for a single file bind-mounted into a container, where
    # os.replace fails with EBUSY/EXDEV.
    try:
        fd = os.open(path, os.O_WRONLY | _NOFOLLOW | _NONBLOCK)
    except OSError as error:
        if error.errno in (errno.ELOOP, errno.EMLINK):
            raise _WriteRefused("cache is a symlink")
        raise
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        reason = _write_refusal(f.fileno())
        if reason:
            raise _WriteRefused(reason)
        f.truncate(0)
        f.write(data)
        f.flush()
        os.fsync(f.fileno())


class _TokenInfoRequired(TypedDict):
    access_token: str
    token_type: str
    expires_in: int
    expires_at: int


class TokenInfo(_TokenInfoRequired, total=False):
    """A token_info dict: Spotify's token response plus ``expires_at``.

    ``scope`` and ``refresh_token`` may be missing (client-credentials tokens
    have no refresh token). ``total=False`` makes them NotRequired without
    needing typing_extensions on Python 3.10.
    """
    scope: str
    refresh_token: str


class CacheHandler(ABC):
    """
    An abstraction layer for handling the caching and retrieval of
    authorization tokens.

    Subclasses must implement get_cached_token and save_token_to_cache with
    the same input and output structure as this class. delete_cached_token
    has a default that does nothing; override it to remove the stored token.
    """

    @abstractmethod
    def get_cached_token(self) -> TokenInfo | None:
        """
        Get and return a token_info dictionary object.

        :return: A token_info dictionary object or None if no token is cached.
        """

    def _warn_write_refused(self, refused):
        # Once per handler, so a read-only mount doesn't warn on every refresh.
        if getattr(self, "_write_refused_warned", False):
            return
        self._write_refused_warned = True
        logger.warning(f"Not updating token cache {self.cache_path}: {refused}. "
                       f"Pass the real file you own as cache_path.")

    @abstractmethod
    def save_token_to_cache(self, token_info: TokenInfo) -> None:
        """
        Save a token_info dictionary object to the cache.

        :param token_info: A token_info dictionary object to be cached.
        """

    def delete_cached_token(self):
        """
        Remove the cached token_info and return None. The default does nothing.
        """


class CacheFileHandler(CacheHandler):
    """
    Read and write cached Spotify authorization tokens as json files on disk.
    """

    def __init__(
        self,
        cache_path: str | None = None,
        username: str | None = None,
        encoder_cls: type[JSONEncoder] | None = None,
    ) -> None:
        """
        Initialize CacheFileHandler instance.

        :param cache_path: (Optional) Path to cache. (Will override 'username')
        :param username: (Optional) Client username. (Can also be supplied via env var.)
        :param encoder_cls: (Optional) JSON encoder class to override default.
        """
        self.encoder_cls = encoder_cls
        if cache_path:
            self.cache_path = cache_path
        else:
            cache_path = ".cache"
            username = username or os.getenv(CLIENT_CREDS_ENV_VARS["client_username"])
            if username:
                cache_path += "-" + str(username)
            self.cache_path = cache_path

    def get_cached_token(self) -> TokenInfo | None:
        """
        Get cached token from file.

        :return: A token_info dictionary object or None if no token is cached.
        """
        if os.path.islink(self.cache_path):
            logger.warning(f"Token cache {self.cache_path} is a symlink; this will "
                           f"be refused in spotipy 3.0. Pass the real file as "
                           f"cache_path.")
        try:
            fd = os.open(self.cache_path, os.O_RDONLY | _NONBLOCK)
        except OSError as error:
            if error.errno == errno.ENOENT:
                logger.debug(f"cache does not exist at: {self.cache_path}")
            elif error.errno in (errno.ELOOP, errno.EMLINK):
                logger.warning(f"Couldn't open token cache at {self.cache_path} "
                               f"(too many symlinks); pass the real file as cache_path.")
            else:
                logger.warning(f"Couldn't read cache at: {self.cache_path}")
            return None

        with os.fdopen(fd, encoding="utf-8") as f:
            if not _safe_read_fd(f.fileno(), self.cache_path):
                return None
            token_info_string = f.read()

        try:
            return json.loads(token_info_string)
        except json.JSONDecodeError:
            logger.warning(f"Couldn't decode JSON from cache at: {self.cache_path}")
            return None

    def save_token_to_cache(self, token_info: TokenInfo) -> None:
        """
        Save token cache to file.

        :param token_info: A token_info dictionary object to be cached.
        """
        data = json.dumps(token_info, cls=self.encoder_cls)
        directory = os.path.dirname(os.path.abspath(self.cache_path))
        try:
            # mkstemp creates the file 0600 with O_EXCL, whatever the umask.
            fd, tmp_path = tempfile.mkstemp(
                dir=directory, prefix=".spotipy-cache-", suffix=".tmp")
        except OSError as error:
            if error.errno in (errno.EACCES, errno.EPERM, errno.EROFS) \
                    and os.path.exists(self.cache_path):
                # Writable file in a non-writable directory (k8s subPath,
                # root-owned app dir): update it in place.
                try:
                    _write_in_place(self.cache_path, data)
                    return
                except _WriteRefused as refused:
                    self._warn_write_refused(refused)
                    return
                except OSError:
                    pass
            logger.warning(f"Couldn't write token to cache at: {self.cache_path}")
            return
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                f.write(data)
                f.flush()
                os.fsync(f.fileno())
            try:
                _replace_with_retry(tmp_path, self.cache_path)
            except OSError as error:
                if error.errno not in (errno.EBUSY, errno.EXDEV):
                    raise
                _write_in_place(self.cache_path, data)
        except _WriteRefused as refused:
            self._warn_write_refused(refused)
        except OSError:
            logger.warning(f"Couldn't write token to cache at: {self.cache_path}")
        finally:
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)


class MemoryCacheHandler(CacheHandler):
    """
    Cache handler that stores the token non-persistently as an instance attribute.
    """

    def __init__(self, token_info: TokenInfo | None = None) -> None:
        """
        Initialize MemoryCacheHandler instance.

        :param token_info: Optional initial cached token.
        """
        self.token_info = token_info

    def get_cached_token(self) -> TokenInfo | None:
        """
        Retrieve the cached token from the instance.

        :return: A token_info dictionary object or None if no token is cached.
        """
        return self.token_info

    def save_token_to_cache(self, token_info: TokenInfo) -> None:
        """
        Cache the token in this instance.

        :param token_info: A token_info dictionary object to be cached.
        """
        self.token_info = token_info


class DjangoSessionCacheHandler(CacheHandler):
    """
    A cache handler that stores the token info in the session framework
    provided by Django.

    Read more at https://docs.djangoproject.com/en/3.2/topics/http/sessions/
    """

    def __init__(self, request):
        """
        Initialize DjangoSessionCacheHandler instance.

        :param request: HttpRequest object provided by Django for every incoming request.
        """
        self.request = request

    def get_cached_token(self):
        token_info = None
        try:
            token_info = self.request.session["token_info"]
        except KeyError:
            logger.debug("Token not found in the session")

        return token_info

    def save_token_to_cache(self, token_info):
        try:
            self.request.session["token_info"] = token_info
        except Exception as e:
            logger.warning(f"Error saving token to cache: {e}")


class FlaskSessionCacheHandler(CacheHandler):
    """
    A cache handler that stores the token info in the session framework
    provided by Flask.
    """

    def __init__(self, session):
        self.session = session

    def get_cached_token(self):
        token_info = None
        try:
            token_info = self.session["token_info"]
        except KeyError:
            logger.debug("Token not found in the session")

        return token_info

    def save_token_to_cache(self, token_info):
        try:
            self.session["token_info"] = token_info
        except Exception as e:
            logger.warning(f"Error saving token to cache: {e}")


class RedisCacheHandler(CacheHandler):
    """
    A cache handler that stores the token info in Redis.
    """

    def __init__(self, redis: redis.client.Redis, key: str | None = None) -> None:
        """
        Initialize RedisCacheHandler instance.

        :param redis: The Redis object to function as the cache.
        :param key: (Optional) The key used to store the token in the cache.
        """
        try:
            from redis import RedisError  # noqa: F401
        except ImportError as e:
            raise ImportError('RedisCacheHandler needs the redis package: '
                              'pip install "spotipy[redis]"') from e
        self.redis = redis
        if not key:
            _deprecation.warn(_LEGACY_KEY_WARNING.format(cls="RedisCacheHandler"))
        self.key = key or "token_info"

    def get_cached_token(self) -> TokenInfo | None:
        """
        Fetch cached token from Redis.

        :return: A token_info dictionary object or None if no token is cached.
        """
        from redis import RedisError

        try:
            token_info = self.redis.get(self.key)
            # An empty value is a cache miss, as in 2.x.
            if token_info:
                return json.loads(token_info)
        except (RedisError, ValueError) as e:
            # ValueError covers a cached value that is not valid JSON
            # (e.g. written by another app sharing the same key), which
            # should be treated as a cache miss like CacheFileHandler does.
            logger.warning(f"Error getting token from cache: {e}")

        return None

    def save_token_to_cache(self, token_info: TokenInfo) -> None:
        """
        Cache token in Redis.

        :param token_info: A token_info dictionary object to be cached.
        """
        from redis import RedisError

        try:
            self.redis.set(self.key, json.dumps(token_info))
        except RedisError as e:
            logger.warning(f"Error saving token to cache: {e}")


class MemcacheCacheHandler(CacheHandler):
    """
    A cache handler that stores the token info in Memcache using the pymemcache client.
    """

    def __init__(self, memcache, key=None) -> None:
        """
        Initialize MemcacheCacheHandler instance.

        :param memcache: Memcache client object provided by pymemcache.
        :param key: (Optional) The key used to store the token in the cache.
        """
        self.memcache = memcache
        if not key:
            _deprecation.warn(_LEGACY_KEY_WARNING.format(cls="MemcacheCacheHandler"))
        self.key = key or "token_info"

    def get_cached_token(self):
        from pymemcache import MemcacheError

        try:
            token_info = self.memcache.get(self.key)
            if token_info:
                return json.loads(token_info.decode())
        except (MemcacheError, ValueError) as e:
            # ValueError covers a cached value that is not valid JSON
            # (e.g. written by another app sharing the same key), which
            # should be treated as a cache miss like CacheFileHandler does.
            logger.warning(f"Error getting token to cache: {e}")

    def save_token_to_cache(self, token_info):
        from pymemcache import MemcacheError

        try:
            self.memcache.set(self.key, json.dumps(token_info))
        except MemcacheError as e:
            logger.warning(f"Error saving token to cache: {e}")
