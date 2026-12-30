__all__ = [
    "SpotifyClientCredentials",
    "SpotifyOAuth",
    "SpotifyOauthError",
    "SpotifyOAuthError",
    "SpotifyStateError",
    "SpotifyImplicitGrant",
    "SpotifyPKCE"
]

import base64
import errno
import html
import inspect
import logging
import os
import secrets
import sys
import time
import urllib.parse as urllibparse
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qsl, urlparse

import requests

from spotipy import _deprecation
from spotipy._redact import redact, redact_state
from spotipy.cache_handler import CacheFileHandler, CacheHandler
from spotipy.exceptions import (SpotifyOAuthError, SpotifyOauthError,
                                SpotifyStateError)
from spotipy.util import (CLIENT_CREDS_ENV_VARS, REQUESTS_SESSION,
                          get_host_port, normalize_scope)

logger = logging.getLogger(__name__)

#: Used by SpotifyOAuth and SpotifyPKCE when neither ``redirect_uri=`` nor
#: ``SPOTIPY_REDIRECT_URI`` is set. Register it for your app in the dashboard.
DEFAULT_REDIRECT_URI = "http://127.0.0.1:8080/callback"


# Methods a login passes ``state`` to since 2.27; 2.26 called them without it.
_LOGIN_STATE_METHODS = ("get_authorize_url", "_open_auth_url")
_ignores_state_cache = {}


def _state_kind(method):
    """How ``method`` takes a ``state``: "keyword", "positional", or None.

    Only a parameter named ``state`` (or ``*args``/``**kwargs``) counts, so a
    ``state`` never lands in another parameter such as ``show_dialog``.
    """
    try:
        parameters = inspect.signature(method).parameters
    except (TypeError, ValueError):
        return "positional"
    state = parameters.get("state")
    if state is not None:
        # First (``(self, state=None)``): positionally, as before. Elsewhere
        # (``(self, show_dialog=False, state=None)``): by name.
        first = next(iter(parameters)) == "state"
        if state.kind == state.KEYWORD_ONLY or (
                not first and state.kind == state.POSITIONAL_OR_KEYWORD):
            return "keyword"
        return "positional"
    kinds = {parameter.kind for parameter in parameters.values()}
    if inspect.Parameter.VAR_POSITIONAL in kinds:
        return "positional"
    if inspect.Parameter.VAR_KEYWORD in kinds:
        return "keyword"
    return None


def _call_with_state(method, state):
    """Call ``method`` with ``state`` in its ``state`` parameter, or without it."""
    kind = _state_kind(method)
    if kind == "keyword":
        return method(state=state)
    if kind == "positional":
        return method(state)
    return method()


def _call_as_2_26_passed_state(method, state):
    """``get_authorize_url(state)`` as SpotifyPKCE/SpotifyImplicitGrant did in 2.26.

    2.26 passed ``state`` positionally, even ``None``. An override with no
    ``state`` parameter gets it only if it requires an argument (``(self, s)``).
    """
    if _state_kind(method) is not None:
        return _call_with_state(method, state)
    try:
        inspect.signature(method).bind()
    except TypeError:
        return method(state)
    return method()


def _ignores_login_state(manager):
    """True if ``manager`` overrides a login method without ``state``.

    Such overrides (``def get_authorize_url(self)``) worked in 2.26, which
    called them with no argument; 2.27 keeps that and warns once per class.
    The answer is cached per class, unless the method is set on the instance.
    """
    cls = type(manager)
    on_instance = getattr(manager, "__dict__", {})
    key = None
    if not any(name in on_instance for name in _LOGIN_STATE_METHODS):
        key = (cls,) + tuple(inspect.getattr_static(cls, name, None)
                             for name in _LOGIN_STATE_METHODS)
    names = _ignores_state_cache.get(key) if key is not None else None
    if names is None:
        names = tuple(name for name in _LOGIN_STATE_METHODS
                      if _state_kind(getattr(manager, name)) is None)
        if key is not None:
            _ignores_state_cache[key] = names
    if names:
        _deprecation.warn_once(
            f"login-state-override:{cls.__module__}.{cls.__qualname__}",
            f"{cls.__qualname__} overrides {' and '.join(n + '()' for n in names)} "
            "without a `state` parameter, so this login runs without spotipy's random "
            "`state` check, as in 2.26. spotipy 3.0 passes `state` to "
            "get_authorize_url() and _open_auth_url(); add a `state=None` parameter "
            "to the override.")
    return bool(names)


def _make_authorization_headers(client_id, client_secret):
    auth_header = base64.b64encode(
        str(client_id + ":" + client_secret).encode("ascii")
    )
    return {"Authorization": f"Basic {auth_header.decode('ascii')}"}


def _warn_on_redirect_uri(redirect_uri):
    """Warn about redirect URIs that spotipy 3.0 rejects (Spotify does already)."""
    try:
        parsed = urlparse(redirect_uri)
        host = parsed.hostname
    except ValueError:
        return
    if parsed.scheme != "http":
        return
    if host == "localhost":
        _deprecation.warn(
            f"redirect_uri {redirect_uri!r} uses `localhost`, which Spotify no longer "
            "accepts; spotipy 3.0 raises for it. Use `http://127.0.0.1:<port>/...` "
            "instead and register that exact URI for your app.")
    elif host not in ("127.0.0.1", "::1"):
        _deprecation.warn(
            f"redirect_uri {redirect_uri!r} uses http:// on a host that is not a "
            "loopback address, which Spotify no longer accepts; spotipy 3.0 raises for "
            "it. Use https://, or `http://127.0.0.1:<port>/...` for a local script.")


def _redirect_uri_or_default(redirect_uri):
    env_uri = os.getenv(CLIENT_CREDS_ENV_VARS["redirect_uri"])
    if redirect_uri is not None or env_uri is not None:
        # An empty value is kept (and rejected later), as in 2.26.
        return redirect_uri or env_uri
    logger.info(f"No redirect_uri given and SPOTIPY_REDIRECT_URI is not set; "
                f"using {DEFAULT_REDIRECT_URI}")
    return DEFAULT_REDIRECT_URI


def _ensure_value(value, env_key):
    env_val = CLIENT_CREDS_ENV_VARS[env_key]
    _val = value or os.getenv(env_val)
    if _val is None:
        msg = f"No {env_key}. Pass it or set a {env_val} environment variable."
        raise SpotifyOauthError(msg)
    return _val


class _AsDictUnset:
    """Default for ``as_dict``: returns the dict, with a 3.0 warning."""

    def __repr__(self):
        return "True"


_AS_DICT_UNSET = _AsDictUnset()


def _as_dict_or_warn(as_dict):
    """Resolve ``get_access_token``'s ``as_dict``, warning where 3.0 changes it."""
    if as_dict is _AS_DICT_UNSET:
        _deprecation.warn_once(
            "get_access_token-dict",
            "`get_access_token()` returns the token dict in spotipy 2.x but the token "
            "string in spotipy 3.0. Use `get_token_info()` for the dict, or pass "
            "`as_dict=False` for the string.")
        return True
    if as_dict:
        _deprecation.warn_once(
            "get_access_token-as_dict-true",
            "`get_access_token(as_dict=True)` is removed in spotipy 3.0; use "
            "`get_token_info()` instead.")
    return as_dict


class SpotifyAuthBase:
    def __init__(self, requests_session):
        if isinstance(requests_session, requests.Session):
            self._session = requests_session
        else:
            if requests_session:  # Build a new session.
                self._session = requests.Session()
            else:  # Use the Requests API module as a "session".
                from requests import api
                self._session = api

    def _normalize_scope(self, scope):
        return normalize_scope(scope)

    def _login_state(self):
        """The ``state`` for a login spotipy runs itself (local server or paste).

        The user's own ``state`` if they gave one, else a fresh random one, so
        a redirect with a wrong ``state`` is refused (CSRF). In 2.27 a redirect
        with no ``state`` at all is still accepted with a ``SpotipyV3Warning``;
        3.0 refuses it. Web apps that build the authorize
        URL themselves and call ``get_access_token(code=...)`` never get here.

        A subclass whose ``get_authorize_url``/``_open_auth_url`` override takes
        no ``state`` keeps the 2.26 login: only the user's own ``state``, if any.
        """
        if _ignores_login_state(self):
            return self.state
        return self.state if self.state is not None else secrets.token_urlsafe(16)

    def _call_with_login_state(self, name, state):
        """Call ``get_authorize_url``/``_open_auth_url`` as 2.26 did for old overrides."""
        method = getattr(self, name)
        if _ignores_login_state(self):
            return method()
        return _call_with_state(method, state)

    @property
    def client_id(self):
        return self._client_id

    @client_id.setter
    def client_id(self, val):
        self._client_id = _ensure_value(val, "client_id")

    @property
    def client_secret(self):
        return self._client_secret

    @client_secret.setter
    def client_secret(self, val):
        self._client_secret = _ensure_value(val, "client_secret")

    @property
    def redirect_uri(self):
        return self._redirect_uri

    @redirect_uri.setter
    def redirect_uri(self, val):
        self._redirect_uri = _ensure_value(val, "redirect_uri")

    @staticmethod
    def _get_user_input(prompt):
        try:
            return raw_input(prompt)
        except NameError:
            return input(prompt)

    def _check_token(self, token_info):
        """``validate_token()`` without its 3.0 warning, for spotipy's own calls."""
        method = self.validate_token
        if getattr(method, "__func__", None) in _ORIGINAL_VALIDATE_TOKEN:
            return self._validate_token(token_info)
        return method(token_info)  # 2.x: a subclass override or a mock is still used

    def _cached_token_info(self, code, login):
        """The cached token, refreshed if expired, or ``None`` if there is none.

        With ``login=False``, a refresh token Spotify no longer accepts (the user
        removed the app's access) counts as not logged in. Other errors raise.
        """
        try:
            token_info = self._check_token(self.cache_handler.get_cached_token())
            if token_info is not None and self.is_token_expired(token_info):
                token_info = self.refresh_access_token(token_info["refresh_token"])
        except SpotifyOauthError as error:
            if login or code or error.error != "invalid_grant":
                raise
            return None
        if token_info is not None and code:
            _deprecation.warn(
                "The `code` passed here was ignored because a token is cached. In an app "
                "with several users, that token can belong to someone else. spotipy 3.0 "
                "always exchanges the `code`: pass `check_cache=False` to do that now, or "
                "leave `code` out to use the cached token.")
        return token_info

    @staticmethod
    def is_token_expired(token_info):
        now = int(time.time())
        return token_info["expires_at"] - now < 60

    @staticmethod
    def _is_scope_subset(needle_scope, haystack_scope):
        needle_scope = set(needle_scope.split()) if needle_scope else set()
        haystack_scope = (
            set(haystack_scope.split()) if haystack_scope else set()
        )
        return needle_scope <= haystack_scope

    def _handle_oauth_error(self, http_error):
        response = http_error.response
        try:
            error_payload = response.json()
            error = error_payload.get('error')
            error_description = error_payload.get('error_description')
        except ValueError:
            # if the response cannot be decoded into JSON (which raises a ValueError),
            # then try to decode it into text

            # if we receive an empty string (which is falsy), then replace it with `None`
            error = response.text or None
            error_description = None

        raise SpotifyOauthError(
            f'error: {error}, error_description: {error_description}',
            error=error,
            error_description=error_description
        )

    def __del__(self):
        """Make sure the connection (pool) gets closed"""
        if getattr(self, "_session", None) and isinstance(self._session, REQUESTS_SESSION):
            self._session.close()


def _check_pasted_state(auth_manager, expected_state, state, source="pasted redirect URL"):
    """Check the state returned by a login (a pasted redirect URL or the local callback).

    2.26 accepted a login without a state when the caller hadn't set one, for
    example after opening their own ``get_authorize_url()``. 2.27 generates a
    state itself, so a login without one is still accepted, with a warning;
    3.0 requires it. A different state always raises.
    """
    if expected_state is None or state == expected_state:
        return
    if state is None and auth_manager.state is None:
        _deprecation.warn(
            f"The {source} has no `state`; spotipy 3.0 will refuse it. "
            "Open the login URL spotipy prints or opens, not one built separately.")
        return
    raise SpotifyStateError(expected_state, state)


class SpotifyClientCredentials(SpotifyAuthBase):
    OAUTH_TOKEN_URL = "https://accounts.spotify.com/api/token"

    def __init__(
        self,
        client_id=None,
        client_secret=None,
        proxies=None,
        requests_session=True,
        requests_timeout=None,
        cache_handler=None
    ):
        """
        Creates a Client Credentials Flow Manager.

        The Client Credentials flow is used in server-to-server authentication.
        Only endpoints that do not access user information can be accessed.
        This means that endpoints that require authorization scopes cannot be accessed.
        The advantage, however, of this authorization flow is that it does not require any
        user interaction

        You can either provide a client_id and client_secret to the
        constructor or set SPOTIPY_CLIENT_ID and SPOTIPY_CLIENT_SECRET
        environment variables

        Parameters:
             * client_id: Must be supplied or set as environment variable
             * client_secret: Must be supplied or set as environment variable
             * proxies: Optional, proxy for the requests library to route through
             * requests_session: A Requests session
             * requests_timeout: Optional, tell Requests to stop waiting for a response after
                                 a given number of seconds
             * cache_handler: An instance of the `CacheHandler` class to handle
                              getting and saving cached authorization tokens.
                              Optional, will otherwise use `CacheFileHandler`.
                              (takes precedence over `cache_path` and `username`)

        """

        super().__init__(requests_session)

        self.client_id = client_id
        self.client_secret = client_secret
        self.proxies = proxies
        self.requests_timeout = requests_timeout
        if cache_handler:
            assert issubclass(cache_handler.__class__, CacheHandler), \
                "cache_handler must be a subclass of CacheHandler: " + str(type(cache_handler)) \
                + " != " + str(CacheHandler)
            self.cache_handler = cache_handler
        else:
            self.cache_handler = CacheFileHandler()
        # Only the handler spotipy picked changes in 3.0, not one the user set.
        self._default_cache_handler = None if cache_handler else self.cache_handler

    def get_access_token(self, as_dict=_AS_DICT_UNSET, check_cache=True):
        """
        If a valid access token is in memory, returns it
        Else fetches a new token and returns it

            Parameters:
            - as_dict: a boolean indicating if returning the access token
                as a token_info dictionary, otherwise it will be returned
                as a string. In spotipy 3.0 this method always returns the
                string; use ``get_token_info()`` for the dictionary.
        """
        as_dict = _as_dict_or_warn(as_dict)
        token_info = self._token_info(check_cache=check_cache)
        return token_info if as_dict else token_info["access_token"]

    def get_token_info(self, check_cache=True, login=True):
        """Return the token info dictionary (``access_token``, ``expires_at``, ...).

        Replaces ``get_access_token(as_dict=True)``, which is removed in spotipy 3.0.
        ``login`` is accepted for the same signature as the user-login managers;
        client credentials need no login, so it changes nothing here.
        """
        return self._token_info(check_cache=check_cache)

    def _token_info(self, check_cache=True):
        """Return the token info dict, from the cache or freshly requested."""

        if check_cache:
            token_info = self.cache_handler.get_cached_token()
            if token_info and not self.is_token_expired(token_info):
                return token_info

        token_info = self._request_access_token()
        token_info = self._add_custom_values_to_token_info(token_info)
        if self.cache_handler is self._default_cache_handler:
            _deprecation.warn_once(
                "client-credentials-file-cache",
                "SpotifyClientCredentials is writing its token to the cache file "
                f"{self.cache_handler.cache_path!r}. spotipy 3.0 keeps client-credentials "
                "tokens in memory instead: pass `cache_handler=MemoryCacheHandler()` to "
                "switch now, or `cache_handler=CacheFileHandler(...)` to keep a file.")
        self.cache_handler.save_token_to_cache(token_info)
        return token_info

    def _request_access_token(self):
        """Gets client credentials access token """
        payload = {"grant_type": "client_credentials"}

        headers = _make_authorization_headers(
            self.client_id, self.client_secret
        )

        logger.debug(f"Sending POST request to {self.OAUTH_TOKEN_URL} with Headers: "
                     f"{redact(headers)} and Body: {redact(payload)}")

        try:
            response = self._session.post(
                self.OAUTH_TOKEN_URL,
                data=payload,
                headers=headers,
                proxies=self.proxies,
                timeout=self.requests_timeout,
            )
            response.raise_for_status()
            token_info = response.json()
            return token_info
        except requests.exceptions.HTTPError as http_error:
            self._handle_oauth_error(http_error)

    def _add_custom_values_to_token_info(self, token_info):
        """
        Store some values that aren't directly provided by a Web API
        response.
        """
        token_info["expires_at"] = int(time.time()) + token_info["expires_in"]
        return token_info


class SpotifyOAuth(SpotifyAuthBase):
    """
    Implements Authorization Code Flow for Spotify's OAuth implementation.
    """
    OAUTH_AUTHORIZE_URL = "https://accounts.spotify.com/authorize"
    OAUTH_TOKEN_URL = "https://accounts.spotify.com/api/token"

    def __init__(
            self,
            client_id=None,
            client_secret=None,
            redirect_uri=None,
            state=None,
            scope=None,
            cache_path=None,
            username=None,
            proxies=None,
            show_dialog=False,
            requests_session=True,
            requests_timeout=None,
            open_browser=True,
            cache_handler=None,
            auth_timeout=None
    ):
        """
        Creates a SpotifyOAuth object

        Parameters:
             * client_id: Must be supplied or set as environment variable
             * client_secret: Must be supplied or set as environment variable
             * redirect_uri: Optional, or set the SPOTIPY_REDIRECT_URI environment variable.
                             Default: http://127.0.0.1:8080/callback (add it to your app)
             * state: Optional. If not given, spotipy generates one for the logins it
                      runs itself (local server, pasted URL) and checks it.
             * scope: Optional, either a list of scopes or comma separated string of scopes.
                      e.g, "playlist-read-private,playlist-read-collaborative"
             * cache_path: Optional, will otherwise be generated
                           (takes precedence over `username`)
             * username: Optional or set as environment variable
                         (will set `cache_path` to `.cache-{username}`)
             * proxies: Optional, proxy for the requests library to route through
             * show_dialog: Optional, interpreted as boolean
             * requests_session: A Requests session
             * requests_timeout: Optional, tell Requests to stop waiting for a response after
                                 a given number of seconds
             * open_browser: Optional, whether the web browser should be opened to
                             authorize a user
             * cache_handler: An instance of the `CacheHandler` class to handle
                              getting and saving cached authorization tokens.
                              Optional, will otherwise use `CacheFileHandler`.
                              (takes precedence over `cache_path` and `username`)
             * auth_timeout: Optional, seconds to wait for the browser login to reach
                             the local redirect server before raising
                             `SpotifyOauthError`. Default None waits forever
                             (spotipy 3.0 defaults to 300).
        """

        super().__init__(requests_session)

        self.client_id = client_id
        self.client_secret = client_secret
        self.redirect_uri = _redirect_uri_or_default(redirect_uri)
        _warn_on_redirect_uri(self.redirect_uri)
        self.state = state
        self.scope = self._normalize_scope(scope)
        if cache_handler and (username or cache_path):
            _deprecation.warn("A cache_handler has been specified along with a cache_path "
                              "or username. The cache_path and username arguments will "
                              "be ignored.", UserWarning)
        if cache_handler:
            assert issubclass(cache_handler.__class__, CacheHandler), \
                "cache_handler must be a subclass of CacheHandler: " + str(type(cache_handler)) \
                + " != " + str(CacheHandler)
            self.cache_handler = cache_handler
        else:
            username = (username or os.getenv(CLIENT_CREDS_ENV_VARS["client_username"]))
            self.cache_handler = CacheFileHandler(
                username=username,
                cache_path=cache_path
            )
        self.proxies = proxies
        self.requests_timeout = requests_timeout
        self.show_dialog = show_dialog
        self.open_browser = open_browser
        self.auth_timeout = auth_timeout

    def validate_token(self, token_info):
        """Return ``token_info`` refreshed if expired, or ``None`` if unusable.

        Private in spotipy 3.0: use ``get_token_info(login=False)``.
        """
        _deprecation.warn_removed("`validate_token()`", "`get_token_info(login=False)`")
        return self._validate_token(token_info)

    def _validate_token(self, token_info):
        if token_info is None:
            return None

        # if scopes don't match, then bail
        if "scope" not in token_info or not self._is_scope_subset(
                self.scope, token_info["scope"]
        ):
            return None

        if self.is_token_expired(token_info):
            token_info = self.refresh_access_token(
                token_info["refresh_token"]
            )

        return token_info

    def get_authorize_url(self, state=None):
        """ Gets the URL to use to authorize this app
        """
        payload = {
            "client_id": self.client_id,
            "response_type": "code",
            "redirect_uri": self.redirect_uri,
        }
        if self.scope:
            payload["scope"] = self.scope
        if state is None:
            state = self.state
        if state is not None:
            payload["state"] = state
        if self.show_dialog:
            payload["show_dialog"] = True

        urlparams = urllibparse.urlencode(payload)

        return f"{self.OAUTH_AUTHORIZE_URL}?{urlparams}"

    def parse_response_code(self, url):
        """ Parse the response code in the given response url

            Parameters:
                - url - the response url
        """
        _, code = self.parse_auth_response_url(url)
        if code is None:
            return url
        else:
            return code

    @staticmethod
    def parse_auth_response_url(url):
        query_s = urlparse(url).query
        form = dict(parse_qsl(query_s))
        if "error" in form:
            raise SpotifyOauthError(f"Received error from auth server: {form['error']}",
                                    error=form["error"])
        return tuple(form.get(param) for param in ["state", "code"])

    def _make_authorization_headers(self):
        return _make_authorization_headers(self.client_id, self.client_secret)

    def _open_auth_url(self, state=None):
        # Without a state, call it as 2.26 did, so an override without one works.
        if state is None:
            auth_url = self.get_authorize_url()
        else:
            auth_url = _call_with_state(self.get_authorize_url, state)
        try:
            webbrowser.open(auth_url)
            logger.info(f"Opened {redact_state(auth_url)} in your browser")
        except webbrowser.Error:
            logger.error(f"Please navigate here: {redact_state(auth_url)}")

    def _get_auth_response_interactive(self, open_browser=False):
        expected_state = self._login_state()
        _print_redirect_help(self.redirect_uri)
        if open_browser:
            self._call_with_login_state("_open_auth_url", expected_state)
            prompt = "Enter the URL you were redirected to: "
        else:
            url = self._call_with_login_state("get_authorize_url", expected_state)
            prompt = (
                f"Go to the following URL: {url}\n"
                "Enter the URL you were redirected to: "
            )
        response = self._get_user_input(prompt)
        state, code = SpotifyOAuth.parse_auth_response_url(response)
        _check_pasted_state(self, expected_state, state)
        return code

    def _get_auth_response_local_server(self, redirect_port):
        expected_state = self._login_state()
        server = _start_login_server(self.redirect_uri, redirect_port)
        try:
            _print_redirect_help(self.redirect_uri)
            self._call_with_login_state("_open_auth_url", expected_state)
            _wait_for_redirect(server, self.redirect_uri, self.auth_timeout)
        finally:
            server.server_close()

        if server.error is not None:
            raise server.error
        _check_pasted_state(self, expected_state, server.state, source="login callback")
        return server.auth_code

    def get_auth_response(self, open_browser=None):
        logger.info('User authentication requires interaction with your '
                    'web browser. Once you enter your credentials and '
                    'give authorization, you will be redirected to '
                    'a url.  Paste that url you were directed to to '
                    'complete the authorization.')

        redirect_info = urlparse(self.redirect_uri)
        redirect_host, redirect_port = get_host_port(redirect_info.netloc)

        if open_browser is None:
            open_browser = self.open_browser

        if (
                open_browser
                and redirect_host in ("127.0.0.1", "localhost")
                and redirect_info.scheme == "http"
        ):
            # Only start a local http server if a port is specified
            if redirect_port:
                return self._get_auth_response_local_server(redirect_port)
            else:
                logger.warning(f'Using `{redirect_host}` as redirect URI without a port. '
                               f'Specify a port (e.g. `{redirect_host}:8080`) to allow '
                               'automatic retrieval of authentication code '
                               'instead of having to copy and paste '
                               'the URL your browser is redirected to.')

        return self._get_auth_response_interactive(open_browser=open_browser)

    def get_authorization_code(self, response=None):
        if response:
            return self.parse_response_code(response)
        return self.get_auth_response()

    def get_access_token(self, code=None, as_dict=_AS_DICT_UNSET, check_cache=True):
        """ Gets the access token for the app given the code

            Parameters:
                - code: the response code
                - as_dict: a boolean indicating if returning the access token
                            as a token_info dictionary, otherwise it will be returned
                            as a string. In spotipy 3.0 this method always returns
                            the string; use ``get_token_info()`` for the dictionary.
        """
        as_dict = _as_dict_or_warn(as_dict)
        token_info = self._token_info(code=code, check_cache=check_cache)
        if token_info is None:
            return None
        return token_info if as_dict else token_info["access_token"]

    def get_token_info(self, code=None, check_cache=True, login=True):
        """Return the token info dictionary (``access_token``, ``refresh_token``, ...).

        Replaces ``get_access_token(as_dict=True)``, which is removed in spotipy 3.0.
        With ``login=False`` no login is started: a cached token is returned
        (refreshed if expired), or ``None`` when there is none or the user removed
        the app's access. Use it to check whether the user is logged in.
        """
        return self._token_info(code=code, check_cache=check_cache, login=login)

    def _token_info(self, code=None, check_cache=True, login=True):
        """Return the token info dict for ``code``, or from the cache."""
        if check_cache:
            token_info = self._cached_token_info(code, login)
            if token_info is not None:
                return token_info

        if not code and not login:
            return None

        payload = {
            "redirect_uri": self.redirect_uri,
            "code": code or self.get_auth_response(),
            "grant_type": "authorization_code",
        }
        if self.scope:
            payload["scope"] = self.scope
        if self.state:
            payload["state"] = self.state

        headers = self._make_authorization_headers()

        logger.debug(f"Sending POST request to {self.OAUTH_TOKEN_URL} with Headers: "
                     f"{redact(headers)} and Body: {redact(payload)}")

        try:
            response = self._session.post(
                self.OAUTH_TOKEN_URL,
                data=payload,
                headers=headers,
                proxies=self.proxies,
                timeout=self.requests_timeout,
            )
            response.raise_for_status()
            token_info = response.json()
            token_info = self._add_custom_values_to_token_info(token_info)
            self.cache_handler.save_token_to_cache(token_info)
            return token_info
        except requests.exceptions.HTTPError as http_error:
            self._handle_oauth_error(http_error)

    def refresh_access_token(self, refresh_token):
        payload = {
            "refresh_token": refresh_token,
            "grant_type": "refresh_token",
        }

        headers = self._make_authorization_headers()

        logger.debug(f"Sending POST request to {self.OAUTH_TOKEN_URL} with Headers: "
                     f"{redact(headers)} and Body: {redact(payload)}")

        try:
            response = self._session.post(
                self.OAUTH_TOKEN_URL,
                data=payload,
                headers=headers,
                proxies=self.proxies,
                timeout=self.requests_timeout,
            )
            response.raise_for_status()
            token_info = response.json()
            token_info = self._add_custom_values_to_token_info(token_info)
            if "refresh_token" not in token_info:
                token_info["refresh_token"] = refresh_token
            self.cache_handler.save_token_to_cache(token_info)
            return token_info
        except requests.exceptions.HTTPError as http_error:
            self._handle_oauth_error(http_error)

    def _add_custom_values_to_token_info(self, token_info):
        """
        Store some values that aren't directly provided by a Web API
        response.
        """
        token_info["expires_at"] = int(time.time()) + token_info["expires_in"]
        token_info["scope"] = self.scope
        return token_info

    def get_cached_token(self):
        """ Gets the cached token for the app

            .. deprecated::
            Removed in spotipy 3.0. Use
            ``auth_manager.get_token_info(login=False)``.
        """
        _deprecation.warn_removed(
            f"`{type(self).__name__}.get_cached_token()`",
            "`auth_manager.get_token_info(login=False)`")
        return self._check_token(self.cache_handler.get_cached_token())

    def _save_token_info(self, token_info):
        _deprecation.warn_removed(
            f"`{type(self).__name__}._save_token_info()`",
            "`auth_manager.cache_handler.save_token_to_cache(token_info)`")
        self.cache_handler.save_token_to_cache(token_info)
        return None


class SpotifyPKCE(SpotifyAuthBase):
    """ Implements PKCE Authorization Flow for client apps

    This auth manager enables *user and non-user* endpoints with only
    a client ID, redirect URI, and username. When the app requests
    an access token for the first time, the user is prompted to
    authorize the new client app. After authorizing the app, the client
    app is then given both access and refresh tokens. This is the
    preferred way of authorizing a mobile/desktop client.

    """

    OAUTH_AUTHORIZE_URL = "https://accounts.spotify.com/authorize"
    OAUTH_TOKEN_URL = "https://accounts.spotify.com/api/token"

    def __init__(self,
                 client_id=None,
                 redirect_uri=None,
                 state=None,
                 scope=None,
                 cache_path=None,
                 username=None,
                 proxies=None,
                 requests_timeout=None,
                 requests_session=True,
                 open_browser=True,
                 cache_handler=None,
                 auth_timeout=None):
        """
        Creates Auth Manager with the PKCE Auth flow.

        Parameters:
             * client_id: Must be supplied or set as environment variable
             * redirect_uri: Optional, or set the SPOTIPY_REDIRECT_URI environment variable.
                             Default: http://127.0.0.1:8080/callback (add it to your app)
             * state: Optional. If not given, spotipy generates one for the logins it
                      runs itself (local server, pasted URL) and checks it.
             * scope: Optional, either a list of scopes or comma separated string of scopes.
                      e.g, "playlist-read-private,playlist-read-collaborative"
             * cache_path: Optional, will otherwise be generated
                           (takes precedence over `username`)
             * username: Optional or set as environment variable
                         (will set `cache_path` to `.cache-{username}`)
             * proxies: Optional, proxy for the requests library to route through
             * requests_timeout: Optional, tell Requests to stop waiting for a response after
                                 a given number of seconds
             * requests_session: A Requests session
             * open_browser: Optional, whether the web browser should be opened to
                             authorize a user
             * cache_handler: An instance of the `CacheHandler` class to handle
                              getting and saving cached authorization tokens.
                              Optional, will otherwise use `CacheFileHandler`.
                              (takes precedence over `cache_path` and `username`)
             * auth_timeout: Optional, seconds to wait for the browser login to reach
                             the local redirect server before raising
                             `SpotifyOauthError`. Default None waits forever
                             (spotipy 3.0 defaults to 300).
        """

        super().__init__(requests_session)
        self.client_id = client_id
        self.redirect_uri = _redirect_uri_or_default(redirect_uri)
        _warn_on_redirect_uri(self.redirect_uri)
        self.state = state
        self.scope = self._normalize_scope(scope)
        if cache_handler and (username or cache_path):
            _deprecation.warn("A cache_handler has been specified along with a cache_path "
                              "or username. The cache_path and username arguments will "
                              "be ignored.", UserWarning)
        if cache_handler:
            assert issubclass(type(cache_handler), CacheHandler), \
                "type(cache_handler): " + str(type(cache_handler)) + " != " + str(CacheHandler)
            self.cache_handler = cache_handler
        else:
            username = (username or os.getenv(CLIENT_CREDS_ENV_VARS["client_username"]))
            self.cache_handler = CacheFileHandler(
                username=username,
                cache_path=cache_path
            )
        self.proxies = proxies
        self.requests_timeout = requests_timeout

        self._code_challenge_method = "S256"  # Spotify requires SHA256
        self.code_verifier = None
        self.code_challenge = None
        self.authorization_code = None
        self.open_browser = open_browser
        self.auth_timeout = auth_timeout

    def _get_code_verifier(self):
        """ Spotify PCKE code verifier - See step 1 of the reference guide below
        Reference:
        https://developer.spotify.com/documentation/general/guides/authorization-guide/#authorization-code-flow-with-proof-key-for-code-exchange-pkce
        """
        # Range (33,96) is used to select between 44-128 base64 characters for the
        # next operation. The range looks weird because base64 is 6 bytes
        import random
        length = random.randint(33, 96)

        # The seeded length generates between a 44 and 128 base64 characters encoded string
        import secrets
        return secrets.token_urlsafe(length)

    def _get_code_challenge(self):
        """ Spotify PCKE code challenge - See step 1 of the reference guide below
        Reference:
        https://developer.spotify.com/documentation/general/guides/authorization-guide/#authorization-code-flow-with-proof-key-for-code-exchange-pkce
        """
        import base64
        import hashlib
        code_challenge_digest = hashlib.sha256(self.code_verifier.encode('utf-8')).digest()
        code_challenge = base64.urlsafe_b64encode(code_challenge_digest).decode('utf-8')
        return code_challenge.replace('=', '')

    def get_authorize_url(self, state=None):
        """ Gets the URL to use to authorize this app """
        if not self.code_challenge:
            self._handshake()
        payload = {
            "client_id": self.client_id,
            "response_type": "code",
            "redirect_uri": self.redirect_uri,
            "code_challenge_method": self._code_challenge_method,
            "code_challenge": self.code_challenge
        }
        if self.scope:
            payload["scope"] = self.scope
        if state is None:
            state = self.state
        if state is not None:
            payload["state"] = state
        urlparams = urllibparse.urlencode(payload)
        return f"{self.OAUTH_AUTHORIZE_URL}?{urlparams}"

    def _open_auth_url(self, state=None):
        # 2.26 passed ``state`` (even None) on; keep that for overrides.
        auth_url = _call_as_2_26_passed_state(self.get_authorize_url, state)
        try:
            webbrowser.open(auth_url)
            logger.info(f"Opened {redact_state(auth_url)} in your browser")
        except webbrowser.Error:
            logger.error(f"Please navigate here: {redact_state(auth_url)}")

    def _get_auth_response(self, open_browser=None):
        logger.info('User authentication requires interaction with your '
                    'web browser. Once you enter your credentials and '
                    'give authorization, you will be redirected to '
                    'a url.  Paste that url you were directed to to '
                    'complete the authorization.')

        redirect_info = urlparse(self.redirect_uri)
        redirect_host, redirect_port = get_host_port(redirect_info.netloc)

        if open_browser is None:
            open_browser = self.open_browser

        if (
                open_browser
                and redirect_host in ("127.0.0.1", "localhost")
                and redirect_info.scheme == "http"
        ):
            # Only start a local http server if a port is specified
            if redirect_port:
                return self._get_auth_response_local_server(redirect_port)
            else:
                logger.warning(f'Using `{redirect_host}` as redirect URI without a port. '
                               f'Specify a port (e.g. `{redirect_host}:8080`) to allow '
                               'automatic retrieval of authentication code '
                               'instead of having to copy and paste '
                               'the URL your browser is redirected to.')
        return self._get_auth_response_interactive(open_browser=open_browser)

    def _get_auth_response_local_server(self, redirect_port):
        expected_state = self._login_state()
        server = _start_login_server(self.redirect_uri, redirect_port)
        try:
            _print_redirect_help(self.redirect_uri)
            self._call_with_login_state("_open_auth_url", expected_state)
            _wait_for_redirect(server, self.redirect_uri, self.auth_timeout)
        finally:
            server.server_close()

        if server.error is not None:
            raise SpotifyOauthError(f"Received error from OAuth server: {server.error}")
        _check_pasted_state(self, expected_state, server.state, source="login callback")
        return server.auth_code

    def _get_auth_response_interactive(self, open_browser=False):
        expected_state = self._login_state()
        _print_redirect_help(self.redirect_uri)
        if open_browser or self.open_browser:
            self._call_with_login_state("_open_auth_url", expected_state)
            prompt = "Enter the URL you were redirected to: "
        else:
            url = self._call_with_login_state("get_authorize_url", expected_state)
            prompt = (f"Go to the following URL: {url}\n"
                      f"Enter the URL you were redirected to: ")
        response = self._get_user_input(prompt)
        state, code = self.parse_auth_response_url(response)
        _check_pasted_state(self, expected_state, state)
        return code

    def get_authorization_code(self, response=None):
        if response:
            return self.parse_response_code(response)
        return self._get_auth_response()

    def validate_token(self, token_info):
        """Return ``token_info`` refreshed if expired, or ``None`` if unusable.

        Private in spotipy 3.0: use ``get_token_info(login=False)``.
        """
        _deprecation.warn_removed("`validate_token()`", "`get_token_info(login=False)`")
        return self._validate_token(token_info)

    def _validate_token(self, token_info):
        if token_info is None:
            return None

        # if scopes don't match, then bail
        if not self._is_scope_subset(self.scope, token_info.get("scope")):
            return None

        if self.is_token_expired(token_info):
            token_info = self.refresh_access_token(
                token_info["refresh_token"]
            )

        return token_info

    def _add_custom_values_to_token_info(self, token_info):
        """
        Store some values that aren't directly provided by a Web API
        response.
        """
        token_info["expires_at"] = int(time.time()) + token_info["expires_in"]
        return token_info

    def get_pkce_handshake_parameters(self):
        """Removed from the public API in spotipy 3.0: spotipy builds them itself."""
        _deprecation.warn_removed("`get_pkce_handshake_parameters()`",
                                  "nothing: spotipy builds the PKCE parameters itself")
        return self._get_pkce_handshake_parameters()

    def _handshake(self):
        # 2.x called the public method: keep using a subclass override or mock of it
        method = getattr(self.get_pkce_handshake_parameters, "__func__", None)
        if method is not _ORIGINAL_PKCE_HANDSHAKE:
            return self.get_pkce_handshake_parameters()
        return self._get_pkce_handshake_parameters()

    def _get_pkce_handshake_parameters(self):
        self.code_verifier = self._get_code_verifier()
        self.code_challenge = self._get_code_challenge()

    def get_access_token(self, code=None, check_cache=True):
        """ Gets the access token for the app

            If the code is not given and no cached token is used, an
            authentication window will be shown to the user to get a new
            code.

            Parameters:
                - code - the response code from authentication
                - check_cache - if true, checks for a locally stored token
                                before requesting a new token
        """
        token_info = self._token_info(code=code, check_cache=check_cache)
        return None if token_info is None else token_info["access_token"]

    def get_token_info(self, code=None, check_cache=True, login=True):
        """Return the token info dictionary (``access_token``, ``refresh_token``, ...).

        With ``login=False`` no login is started: a cached token is returned
        (refreshed if expired), or ``None`` when there is none or the user removed
        the app's access.
        """
        return self._token_info(code=code, check_cache=check_cache, login=login)

    def _token_info(self, code=None, check_cache=True, login=True):
        """ Gets the access token for the app

            If the code is not given and no cached token is used, an
            authentication window will be shown to the user to get a new
            code.

            Parameters:
                - code - the response code from authentication
                - check_cache - if true, checks for a locally stored token
                                before requesting a new token
        """

        if check_cache:
            token_info = self._cached_token_info(code, login)
            if token_info is not None:
                return token_info

        if not code and not login:
            return None

        if self.code_verifier is None or self.code_challenge is None:
            self._handshake()

        payload = {
            "client_id": self.client_id,
            "grant_type": "authorization_code",
            "code": code or self.get_authorization_code(),
            "redirect_uri": self.redirect_uri,
            "code_verifier": self.code_verifier
        }

        headers = {"Content-Type": "application/x-www-form-urlencoded"}

        logger.debug(f"Sending POST request to {self.OAUTH_TOKEN_URL} with Headers: "
                     f"{redact(headers)} and Body: {redact(payload)}")

        try:
            response = self._session.post(
                self.OAUTH_TOKEN_URL,
                data=payload,
                headers=headers,
                proxies=self.proxies,
                timeout=self.requests_timeout,
            )
            response.raise_for_status()
            token_info = response.json()
            token_info = self._add_custom_values_to_token_info(token_info)
            self.cache_handler.save_token_to_cache(token_info)
            return token_info
        except requests.exceptions.HTTPError as http_error:
            self._handle_oauth_error(http_error)

    def refresh_access_token(self, refresh_token):
        payload = {
            "refresh_token": refresh_token,
            "grant_type": "refresh_token",
            "client_id": self.client_id,
        }

        headers = {"Content-Type": "application/x-www-form-urlencoded"}

        logger.debug(f"Sending POST request to {self.OAUTH_TOKEN_URL} with Headers: "
                     f"{redact(headers)} and Body: {redact(payload)}")

        try:
            response = self._session.post(
                self.OAUTH_TOKEN_URL,
                data=payload,
                headers=headers,
                proxies=self.proxies,
                timeout=self.requests_timeout,
            )
            response.raise_for_status()
            token_info = response.json()
            token_info = self._add_custom_values_to_token_info(token_info)
            if "refresh_token" not in token_info:
                token_info["refresh_token"] = refresh_token
            self.cache_handler.save_token_to_cache(token_info)
            return token_info
        except requests.exceptions.HTTPError as http_error:
            self._handle_oauth_error(http_error)

    def parse_response_code(self, url):
        """ Parse the response code in the given response url

            Parameters:
                - url - the response url
        """
        _, code = self.parse_auth_response_url(url)
        if code is None:
            return url
        else:
            return code

    @staticmethod
    def parse_auth_response_url(url):
        return SpotifyOAuth.parse_auth_response_url(url)

    def get_cached_token(self):
        """ Gets the cached token for the app

            .. deprecated::
            Removed in spotipy 3.0. Use
            ``auth_manager.get_token_info(login=False)``.
        """
        _deprecation.warn_removed(
            f"`{type(self).__name__}.get_cached_token()`",
            "`auth_manager.get_token_info(login=False)`")
        return self._check_token(self.cache_handler.get_cached_token())

    def _save_token_info(self, token_info):
        _deprecation.warn_removed(
            f"`{type(self).__name__}._save_token_info()`",
            "`auth_manager.cache_handler.save_token_to_cache(token_info)`")
        self.cache_handler.save_token_to_cache(token_info)
        return None


# Saved once, so a later class-level patch of the public method is detected.
_ORIGINAL_PKCE_HANDSHAKE = SpotifyPKCE.get_pkce_handshake_parameters
_ORIGINAL_VALIDATE_TOKEN = (SpotifyOAuth.validate_token, SpotifyPKCE.validate_token)


class SpotifyImplicitGrant(SpotifyAuthBase):
    """ Implements Implicit Grant Flow for client apps

    This auth manager enables *user and non-user* endpoints with only
    a client secret, redirect uri, and username. The user will need to
    copy and paste a URI from the browser every hour.

    Security Warning
    -----------------
    The OAuth standard no longer recommends the Implicit Grant Flow for
    client-side code. Spotify has implemented the OAuth-suggested PKCE
    extension that removes the need for a client secret in the
    Authentication Code flow. Use the SpotifyPKCE auth manager instead
    of SpotifyImplicitGrant.

    SpotifyPKCE contains all the functionality of
    SpotifyImplicitGrant, plus automatic response retrieval and
    refreshable tokens. Only a few replacements need to be made:

    * get_auth_response()['access_token'] ->
      get_access_token(get_authorization_code())
    * get_auth_response() ->
      get_access_token(get_authorization_code()); get_cached_token()
    * parse_response_token(url)['access_token'] ->
      get_access_token(parse_response_code(url))
    * parse_response_token(url) ->
      get_access_token(parse_response_code(url)); get_cached_token()

    The security concern in the Implicit Grant flow is that the token is
    returned in the URL and can be intercepted through the browser. A
    request with an authorization code and proof of origin could not be
    easily intercepted without a compromised network.
    """
    OAUTH_AUTHORIZE_URL = "https://accounts.spotify.com/authorize"

    def __init__(self,
                 client_id=None,
                 redirect_uri=None,
                 state=None,
                 scope=None,
                 cache_path=None,
                 username=None,
                 show_dialog=False,
                 cache_handler=None):
        """ Creates Auth Manager using the Implicit Grant flow

        **See help(SpotifyImplicitGrant) for full Security Warning**

        Parameters
        ----------
        * client_id: Must be supplied or set as environment variable
        * redirect_uri: Must be supplied or set as environment variable
        * state: May be supplied, no verification is performed
        * scope: Optional, either a list of scopes or comma separated string of scopes.
                 e.g, "playlist-read-private,playlist-read-collaborative"
        * cache_handler: An instance of the `CacheHandler` class to handle
                              getting and saving cached authorization tokens.
                              May be supplied, will otherwise use `CacheFileHandler`.
                              (takes precedence over `cache_path` and `username`)
        * cache_path: May be supplied, will otherwise be generated
                      (takes precedence over `username`)
        * username: May be supplied or set as environment variable
                    (will set `cache_path` to `.cache-{username}`)
        * show_dialog: Interpreted as boolean
        """
        _deprecation.warn(
            "`SpotifyImplicitGrant` is removed in spotipy 3.0 (Spotify removed the "
            "implicit grant flow); use `SpotifyPKCE` instead.")

        self.client_id = client_id
        self.redirect_uri = redirect_uri
        self.state = state
        if cache_handler and (username or cache_path):
            _deprecation.warn("A cache_handler has been specified along with a cache_path "
                              "or username. The cache_path and username arguments will "
                              "be ignored.", UserWarning)
        if cache_handler:
            assert issubclass(type(cache_handler), CacheHandler), \
                "type(cache_handler): " + str(type(cache_handler)) + " != " + str(CacheHandler)
            self.cache_handler = cache_handler
        else:
            username = (username or os.getenv(CLIENT_CREDS_ENV_VARS["client_username"]))
            self.cache_handler = CacheFileHandler(
                username=username,
                cache_path=cache_path
            )
        self.scope = self._normalize_scope(scope)
        self.show_dialog = show_dialog
        self._session = None  # As to not break inherited __del__

    def validate_token(self, token_info):
        if token_info is None:
            return None

        # if scopes don't match, then bail
        if "scope" not in token_info or not self._is_scope_subset(
                self.scope, token_info["scope"]
        ):
            return None

        if self.is_token_expired(token_info):
            return None

        return token_info

    def get_access_token(self,
                         state=None,
                         response=None,
                         check_cache=True):
        """ Gets Auth Token from cache (preferred) or user interaction

        Parameters
        ----------
        * state: May be given, overrides (without changing) self.state
        * response: URI with token, can break expiration checks
        * check_cache: Interpreted as boolean
        """
        if check_cache:
            token_info = self._check_token(self.cache_handler.get_cached_token())
            if not (token_info is None or self.is_token_expired(token_info)):
                return token_info["access_token"]

        if response:
            token_info = self.parse_response_token(response)
        else:
            token_info = self.get_auth_response(state)
        token_info = self._add_custom_values_to_token_info(token_info)
        self.cache_handler.save_token_to_cache(token_info)

        return token_info["access_token"]

    def get_authorize_url(self, state=None):
        """ Gets the URL to use to authorize this app """
        payload = {
            "client_id": self.client_id,
            "response_type": "token",
            "redirect_uri": self.redirect_uri,
        }
        if self.scope:
            payload["scope"] = self.scope
        if state is None:
            state = self.state
        if state is not None:
            payload["state"] = state
        if self.show_dialog:
            payload["show_dialog"] = True

        urlparams = urllibparse.urlencode(payload)

        return f"{self.OAUTH_AUTHORIZE_URL}?{urlparams}"

    def parse_response_token(self, url, state=None):
        """ Parse the response code in the given response url """
        remote_state, token, t_type, exp_in = self.parse_auth_response_url(url)
        if state is None:
            state = self.state
        if state is not None and remote_state != state:
            raise SpotifyStateError(state, remote_state)
        return {"access_token": token, "token_type": t_type,
                "expires_in": exp_in, "state": state}

    @staticmethod
    def parse_auth_response_url(url):
        url_components = urlparse(url)
        fragment_s = url_components.fragment
        query_s = url_components.query
        form = dict(i.split('=') for i
                    in (fragment_s or query_s or url).split('&'))
        if "error" in form:
            raise SpotifyOauthError(f"Received error from auth server: {form['error']}",
                                    state=form["state"])
        if "expires_in" in form:
            form["expires_in"] = int(form["expires_in"])
        return tuple(form.get(param) for param in ["state", "access_token",
                                                   "token_type", "expires_in"])

    def _open_auth_url(self, state=None):
        # 2.26 passed ``state`` (even None) on; keep that for overrides.
        auth_url = _call_as_2_26_passed_state(self.get_authorize_url, state)
        try:
            webbrowser.open(auth_url)
            logger.info(f"Opened {redact_state(auth_url)} in your browser")
        except webbrowser.Error:
            logger.error(f"Please navigate here: {redact_state(auth_url)}")

    def get_auth_response(self, state=None):
        """ Gets a new auth **token** with user interaction """
        logger.info('User authentication requires interaction with your '
                    'web browser. Once you enter your credentials and '
                    'give authorization, you will be redirected to '
                    'a url.  Paste that url you were directed to to '
                    'complete the authorization.')

        redirect_info = urlparse(self.redirect_uri)
        redirect_host, redirect_port = get_host_port(redirect_info.netloc)
        # Implicit Grant tokens are returned in a hash fragment
        # which is only available to the browser. Therefore, interactive
        # URL retrieval is required.
        if (redirect_host in ("127.0.0.1", "localhost")
                and redirect_info.scheme == "http" and redirect_port):
            logger.warning('Using a local redirect URI with a '
                           'port, likely expecting automatic '
                           'retrieval. Due to technical limitations, '
                           'the authentication token cannot be '
                           'automatically retrieved and must be '
                           'copied and pasted.')

        self._open_auth_url(state)
        logger.info('Paste that url you were directed to in order to '
                    'complete the authorization')
        response = SpotifyImplicitGrant._get_user_input("Enter the URL you "
                                                        "were redirected to: ")
        return self.parse_response_token(response, state)

    def _add_custom_values_to_token_info(self, token_info):
        """
        Store some values that aren't directly provided by a Web API
        response.
        """
        token_info["expires_at"] = int(time.time()) + token_info["expires_in"]
        token_info["scope"] = self.scope
        return token_info

    def get_cached_token(self):
        """ Gets the cached token for the app

            .. deprecated::
            Removed in spotipy 3.0. Use
            ``auth_manager.cache_handler.get_cached_token()``.
        """
        _deprecation.warn_removed(
            f"`{type(self).__name__}.get_cached_token()`",
            "`auth_manager.cache_handler.get_cached_token()`")
        return self._check_token(self.cache_handler.get_cached_token())

    def _save_token_info(self, token_info):
        _deprecation.warn_removed(
            f"`{type(self).__name__}._save_token_info()`",
            "`auth_manager.cache_handler.save_token_to_cache(token_info)`")
        self.cache_handler.save_token_to_cache(token_info)
        return None


class RequestHandler(BaseHTTPRequestHandler):
    # Socket timeout: a silent connection (e.g. a browser pre-connect) now blocks
    # the polling loop for at most 5 s instead of forever.
    timeout = 5

    def do_GET(self):
        self.server.auth_code = self.server.error = None
        try:
            state, auth_code = SpotifyOAuth.parse_auth_response_url(self.path)
            self.server.state = state
            self.server.auth_code = auth_code
        except SpotifyOauthError as error:
            self.server.error = error

        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.end_headers()

        if self.server.auth_code:
            status = "successful"
        elif self.server.error:
            status = f"failed ({html.escape(str(self.server.error))})"
        else:
            self._write("<html><body><h1>Invalid request</h1></body></html>")
            return

        self._write(f"""<html>
<script>
window.close()
</script>
<body>
<h1>Authentication status: {status}</h1>
This window can be closed.
<script>
window.close()
</script>
<button class="closeButton" style="cursor: pointer" onclick="window.close();">
Close Window
</button>
</body>
</html>""")

    def _write(self, text):
        return self.wfile.write(text.encode("utf-8"))

    def log_message(self, format, *args):
        return


_ADDRESS_IN_USE = {errno.EADDRINUSE, getattr(errno, "WSAEADDRINUSE", errno.EADDRINUSE)}


def _print_redirect_help(redirect_uri):
    # stderr, before the browser opens: Spotify shows "INVALID_CLIENT: Invalid
    # redirect URI" in the browser only, so the user needs the exact URI here.
    print(f"spotipy: logging in with redirect URI {redirect_uri}\n"
          "It must be listed exactly in the Spotify dashboard > your app > Settings > "
          "Redirect URIs.", file=sys.stderr)


def _start_login_server(redirect_uri, port):
    try:
        return start_local_http_server(port)
    except OSError as error:
        if error.errno not in _ADDRESS_IN_USE:
            raise
        other_port = port + 1 if port < 65535 else port - 1
        suggestion = urlparse(redirect_uri)._replace(
            netloc=f"127.0.0.1:{other_port}").geturl()
        raise OSError(
            error.errno,
            f"Port {port} is already in use, so spotipy can't receive the login "
            f"redirect at {redirect_uri}. Pass redirect_uri= with a free port (e.g. "
            f"{suggestion}) and add that exact URI in the "
            "Spotify dashboard > your app > Settings > Redirect URIs.") from error


def _wait_for_redirect(server, redirect_uri, auth_timeout):
    """Serve the local callback until it brings a code or an error.

    ``handle_request()`` gives up every second (``server.timeout``), so Python
    gets a chance to deliver Ctrl+C. On Windows a blocking accept can't be
    interrupted otherwise (CPython issue 85609, spotipy #957).
    """
    print("Waiting for authentication in your browser... If nothing happens, check "
          f"your client_id and that {redirect_uri} is registered for your app.",
          file=sys.stderr)
    server.timeout = 1.0
    deadline = None if auth_timeout is None else time.monotonic() + auth_timeout
    while server.auth_code is None and server.error is None:
        if deadline is not None and time.monotonic() >= deadline:
            raise SpotifyOauthError(
                f"No login redirect reached {redirect_uri} within {auth_timeout:g} s. "
                "Check that client_id is right and that this exact redirect URI is "
                "registered for your app (Spotify dashboard > your app > Settings), "
                "then try again. Pass a larger auth_timeout= to wait longer.")
        server.handle_request()


def start_local_http_server(port, handler=RequestHandler):
    server = HTTPServer(("127.0.0.1", port), handler)
    server.allow_reuse_address = True
    server.auth_code = None
    server.auth_token_form = None
    server.error = None
    server.state = None
    return server
