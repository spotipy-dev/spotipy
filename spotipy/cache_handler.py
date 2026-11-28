__all__ = [
    'CacheHandler',
    'CacheFileHandler',
    'DjangoSessionCacheHandler',
    'FlaskSessionCacheHandler',
    'MemoryCacheHandler',
    'RedisCacheHandler',
    'MemcacheCacheHandler']

import errno
import json
import logging
import os
import stat
import tempfile
import time

from redis import RedisError

from spotipy.util import CLIENT_CREDS_ENV_VARS

logger = logging.getLogger(__name__)

_POSIX = os.name == "posix"
_NOFOLLOW = getattr(os, "O_NOFOLLOW", 0)
# Never block opening a FIFO planted at the cache path; _safe_fd rejects it.
_NONBLOCK = getattr(os, "O_NONBLOCK", 0)


def _safe_fd(fd):
    """Return False if the open cache file must not be trusted (POSIX only).

    Rejects non-regular files and files owned by another user. A file we own
    that is group/world-writable (written by old spotipy under umask 002) is
    fixed to 0600 and accepted, with a warning.
    """
    if not _POSIX:
        return True
    st = os.fstat(fd)
    if not stat.S_ISREG(st.st_mode):
        logger.warning("Token cache is not a regular file; ignoring it.")
        return False
    if st.st_uid != os.geteuid():
        logger.warning("Token cache is owned by another user; ignoring it.")
        return False
    if st.st_mode & (stat.S_IWGRP | stat.S_IWOTH | stat.S_IRGRP | stat.S_IROTH):
        logger.warning("Token cache was readable or writable by others; "
                       "restricting it to 0600.")
        try:
            os.fchmod(fd, 0o600)
        except OSError:
            logger.warning("Couldn't restrict token cache permissions to 0600.")
    return True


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
    fd = os.open(path, os.O_WRONLY | _NOFOLLOW | _NONBLOCK)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        if not _safe_fd(f.fileno()):
            return
        f.truncate(0)
        f.write(data)
        f.flush()
        os.fsync(f.fileno())


class CacheHandler():
    """
    An abstraction layer for handling the caching and retrieval of
    authorization tokens.

    Custom extensions of this class must implement get_cached_token
    and save_token_to_cache methods with the same input and output
    structure as the CacheHandler class.
    """

    def get_cached_token(self):
        """
        Get and return a token_info dictionary object.
        """
        # return token_info
        raise NotImplementedError()

    def save_token_to_cache(self, token_info):
        """
        Save a token_info dictionary object to the cache and return None.
        """
        raise NotImplementedError()


class CacheFileHandler(CacheHandler):
    """
    Handles reading and writing cached Spotify authorization tokens
    as json files on disk.
    """

    def __init__(self,
                 cache_path=None,
                 username=None,
                 encoder_cls=None):
        """
        Parameters:
             * cache_path: May be supplied, will otherwise be generated
                           (takes precedence over `username`)
             * username: May be supplied or set as environment variable
                         (will set `cache_path` to `.cache-{username}`)
             * encoder_cls: May be supplied as a means of overwriting the
                        default serializer used for writing tokens to disk
        """
        self.encoder_cls = encoder_cls
        if cache_path:
            self.cache_path = cache_path
        else:
            cache_path = ".cache"
            username = (username or os.getenv(CLIENT_CREDS_ENV_VARS["client_username"]))
            if username:
                cache_path += "-" + str(username)
            self.cache_path = cache_path

    def get_cached_token(self):
        try:
            fd = os.open(self.cache_path, os.O_RDONLY | _NOFOLLOW | _NONBLOCK)
        except OSError as error:
            if error.errno == errno.ENOENT:
                logger.debug(f"cache does not exist at: {self.cache_path}")
            elif error.errno in (errno.ELOOP, errno.EMLINK):
                logger.warning(f"Token cache at {self.cache_path} is a symlink; "
                               f"ignoring it. Pass the real file as cache_path.")
            else:
                logger.warning(f"Couldn't read cache at: {self.cache_path}")
            return None

        with os.fdopen(fd, encoding="utf-8") as f:
            if not _safe_fd(f.fileno()):
                return None
            token_info_string = f.read()

        try:
            return json.loads(token_info_string)
        except json.JSONDecodeError:
            logger.warning(f"Couldn't decode JSON from cache at: {self.cache_path}")
            return None

    def save_token_to_cache(self, token_info):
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
        except OSError:
            logger.warning(f"Couldn't write token to cache at: {self.cache_path}")
        finally:
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)


class MemoryCacheHandler(CacheHandler):
    """
    A cache handler that simply stores the token info in memory as an
    instance attribute of this class. The token info will be lost when this
    instance is freed.
    """

    def __init__(self, token_info=None):
        """
        Parameters:
            * token_info: The token info to store in memory. Can be None.
        """
        self.token_info = token_info

    def get_cached_token(self):
        return self.token_info

    def save_token_to_cache(self, token_info):
        self.token_info = token_info


class DjangoSessionCacheHandler(CacheHandler):
    """
    A cache handler that stores the token info in the session framework
    provided by Django.

    Read more at https://docs.djangoproject.com/en/3.2/topics/http/sessions/
    """

    def __init__(self, request):
        """
        Parameters:
            * request: HttpRequest object provided by Django for every
            incoming request
        """
        self.request = request

    def get_cached_token(self):
        token_info = None
        try:
            token_info = self.request.session['token_info']
        except KeyError:
            logger.debug("Token not found in the session")

        return token_info

    def save_token_to_cache(self, token_info):
        try:
            self.request.session['token_info'] = token_info
        except Exception as e:
            logger.warning(f"Error saving token to cache: {e}")


class FlaskSessionCacheHandler(CacheHandler):
    """
    A cache handler that stores the token info in the session framework
    provided by flask.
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
    A cache handler that stores the token info in the Redis.
    """

    def __init__(self, redis, key=None):
        """
        Parameters:
            * redis: Redis object provided by redis-py library
            (https://github.com/redis/redis-py)
            * key: May be supplied, will otherwise be generated
                   (takes precedence over `token_info`)
        """
        self.redis = redis
        self.key = key if key else 'token_info'

    def get_cached_token(self):
        token_info = None
        try:
            token_info = self.redis.get(self.key)
            if token_info:
                return json.loads(token_info)
        except RedisError as e:
            logger.warning(f"Error getting token from cache: {e}")

        return token_info

    def save_token_to_cache(self, token_info):
        try:
            self.redis.set(self.key, json.dumps(token_info))
        except RedisError as e:
            logger.warning(f"Error saving token to cache: {e}")


class MemcacheCacheHandler(CacheHandler):
    """A Cache handler that stores the token info in Memcache using the pymemcache client
    """

    def __init__(self, memcache, key=None) -> None:
        """
        Parameters:
            * memcache: memcache client object provided by pymemcache
            (https://pymemcache.readthedocs.io/en/latest/getting_started.html)
            * key: May be supplied, will otherwise be generated
                   (takes precedence over `token_info`)
        """
        self.memcache = memcache
        self.key = key if key else 'token_info'

    def get_cached_token(self):
        from pymemcache import MemcacheError
        try:
            token_info = self.memcache.get(self.key)
            if token_info:
                return json.loads(token_info.decode())
        except MemcacheError as e:
            logger.warning(f"Error getting token to cache: {e}")

    def save_token_to_cache(self, token_info):
        from pymemcache import MemcacheError
        try:
            self.memcache.set(self.key, json.dumps(token_info))
        except MemcacheError as e:
            logger.warning(f"Error saving token to cache: {e}")
