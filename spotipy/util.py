from __future__ import annotations

""" Shows a user's playlists. This needs to be authenticated via OAuth. """

__all__ = ["CLIENT_CREDS_ENV_VARS", "prompt_for_user_token"]

import logging
import os
from types import TracebackType

import requests
import urllib3

import spotipy
from spotipy import _deprecation
from spotipy.exceptions import SpotifyRateLimitError

logger = logging.getLogger(__name__)

CLIENT_CREDS_ENV_VARS = {
    "client_id": "SPOTIPY_CLIENT_ID",
    "client_secret": "SPOTIPY_CLIENT_SECRET",
    "client_username": "SPOTIPY_CLIENT_USERNAME",
    "redirect_uri": "SPOTIPY_REDIRECT_URI",
}

# workaround for garbage collection
REQUESTS_SESSION = requests.Session


def prompt_for_user_token(
    username=None,
    scope=None,
    client_id=None,
    client_secret=None,
    redirect_uri=None,
    cache_path=None,
    oauth_manager=None,
    show_dialog=False
):
    """ Prompt the user to login if necessary and returns a user token
        suitable for use with the spotipy.Spotify constructor.

        .. deprecated::
            Removed in spotipy 3.0. Use
            ``spotipy.Spotify(auth_manager=SpotifyOAuth(scope=...))`` instead.

        Parameters:
            - username - the Spotify username. (optional)
            - scope - the desired scope of the request. (optional)
            - client_id - the client ID of your app. (required)
            - client_secret - the client secret of your app. (required)
            - redirect_uri - the redirect URI of your app. (required)
            - cache_path - path to location to save tokens. (required)
            - oauth_manager - OAuth manager object. (optional)
            - show_dialog - If True, a login prompt always shows or defaults to False. (optional)
    """
    _deprecation.warn_removed(
        "`util.prompt_for_user_token(...)`",
        "`spotipy.Spotify(auth_manager=SpotifyOAuth(scope=...))`")

    if not oauth_manager:
        if not client_id:
            client_id = os.getenv("SPOTIPY_CLIENT_ID")

        if not client_secret:
            client_secret = os.getenv("SPOTIPY_CLIENT_SECRET")

        if not redirect_uri:
            redirect_uri = os.getenv("SPOTIPY_REDIRECT_URI")

        if not client_id:
            logger.warning(
                """
                You need to set your Spotify API credentials.
                You can do this by setting environment variables like so:

                export SPOTIPY_CLIENT_ID='your-spotify-client-id'
                export SPOTIPY_CLIENT_SECRET='your-spotify-client-secret'
                export SPOTIPY_REDIRECT_URI='your-app-redirect-url'

                Get your credentials at
                    https://developer.spotify.com/my-applications
            """
            )
            raise spotipy.SpotifyException(550, -1, "no credentials set")

    sp_oauth = oauth_manager or spotipy.SpotifyOAuth(
        client_id,
        client_secret,
        redirect_uri,
        scope=scope,
        cache_path=cache_path,
        username=username,
        show_dialog=show_dialog
    )

    # try to get a valid token for this user, from the cache,
    # if not in the cache, then create a new (this will send
    # the user to a web page where they can authorize this app)

    # A custom manager may not inherit from spotipy's, so it may lack _check_token.
    check_token = getattr(sp_oauth, "_check_token", sp_oauth.validate_token)
    token_info = check_token(sp_oauth.cache_handler.get_cached_token())

    if not token_info:
        code = sp_oauth.get_auth_response()
        token = sp_oauth.get_access_token(code, as_dict=False)
    else:
        return token_info["access_token"]

    # Auth'ed API request
    if token:
        return token
    else:
        return None


def get_host_port(netloc):
    """ Split the network location string into host and port and returns a tuple
        where the host is a string and the the port is an integer.

        Parameters:
            - netloc - a string representing the network location.
    """
    if ":" in netloc:
        host, port = netloc.split(":", 1)
        port = int(port)
    else:
        host = netloc
        port = None

    return host, port


def normalize_scope(scope):
    """Normalize the scope to verify that it is a list or tuple. A string
    input will split the string by commas to create a list of scopes.
    A list or tuple input is used directly.

    Parameters:
        - scope - a string representing scopes separated by commas,
                  or a list/tuple of scopes.
    """
    if scope:
        if isinstance(scope, str):
            scopes = scope.split(',')
        elif isinstance(scope, list) or isinstance(scope, tuple):
            scopes = scope
        else:
            raise Exception(
                "Unsupported scope value, please either provide a list of scopes, "
                "or a string of scopes separated by commas."
            )
        return " ".join(sorted(scopes))
    else:
        return None


class Retry(urllib3.Retry):
    """
    Custom class for printing a warning when a rate/request limit is reached.

    ``max_retry_after``: if Spotify's ``Retry-After`` is longer than this many
    seconds, raise ``SpotifyRateLimitError`` instead of sleeping. ``None``
    (the 2.x default) sleeps however long Spotify asks.
    """

    #: The wait above which spotipy 3.0 raises by default.
    V3_MAX_RETRY_AFTER = 60

    def __init__(self, *args, max_retry_after=None, **kwargs):
        self.max_retry_after = max_retry_after
        super().__init__(*args, **kwargs)

    def new(self, **kw):
        # urllib3 builds a fresh Retry after every attempt; keep our setting.
        kw.setdefault("max_retry_after", self.max_retry_after)
        return super().new(**kw)

    def sleep_for_retry(self, response):
        retry_after = self.get_retry_after(response)
        if retry_after is not None:
            if (self.max_retry_after is not None and retry_after > self.max_retry_after
                    and response.status == 429):
                raise SpotifyRateLimitError(
                    response.status, -1,
                    f"Spotify asked to wait {retry_after:g} s (Retry-After), more than "
                    f"max_retry_after={self.max_retry_after:g} s. Sleep and try again "
                    "later, or stop.",
                    headers=dict(response.headers), retry_after=retry_after)
            if (self.max_retry_after is None and retry_after > self.V3_MAX_RETRY_AFTER
                    and response.status == 429):
                _deprecation.warn_once(
                    "long-retry-after",
                    f"spotipy is sleeping {retry_after:g} s because Spotify sent "
                    "Retry-After. spotipy 3.0 raises SpotifyRateLimitError for waits "
                    f"over {self.V3_MAX_RETRY_AFTER} s instead; pass "
                    "Spotify(max_retry_after=...) to choose the limit now.")
        retry_log_after = getattr(self, "_retry_log_after", None)
        if retry_log_after is not None:
            logger.warning("Your application has reached a rate/request limit. "
                           f"Retry will occur after: {retry_log_after} s")
        return super().sleep_for_retry(response)

    def increment(
            self,
            method: str | None = None,
            url: str | None = None,
            response: urllib3.BaseHTTPResponse | None = None,
            error: Exception | None = None,
            _pool: urllib3.connectionpool.ConnectionPool | None = None,
            _stacktrace: TracebackType | None = None,
    ) -> urllib3.Retry:
        retry_header = None
        if response:
            retry_header = response.headers.get("Retry-After")
            if self.is_retry(method, response.status, bool(retry_header)):
                retry_header = retry_header or 0
            else:
                retry_header = None
        new_retry = super().increment(method,
                                      url,
                                      response=response,
                                      error=error,
                                      _pool=_pool,
                                      _stacktrace=_stacktrace)
        # Logged by sleep_for_retry, once it's sure the retry happens (it may
        # raise SpotifyRateLimitError instead).
        new_retry._retry_log_after = retry_header
        # Reached only when a retry will happen (super raises when exhausted).
        if (response is not None and response.status >= 500
                and (method or "").upper() != "GET"):
            _deprecation.warn_once(
                "retry-5xx-non-get",
                f"spotipy retried a {method} request after HTTP {response.status}. "
                "spotipy 3.0 retries 5xx errors for GET only, because retrying a "
                "write can apply it twice (e.g. add the same tracks twice). "
                "Retry writes in your own code if you need to.")
        return new_retry
