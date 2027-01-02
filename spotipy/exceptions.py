class SpotifyBaseException(Exception):
    pass


class SpotifyException(SpotifyBaseException):

    def __init__(self, http_status, code, msg, reason=None, headers=None):
        self.http_status = http_status
        self._code = code
        self.msg = msg
        self.reason = reason
        # `headers` is used to support `Retry-After` in the event of a
        # 429 status code.
        if headers is None:
            headers = {}
        self.headers = headers

    def __str__(self):
        return (f"http status: {self.http_status}, "
                f"code: {getattr(self, '_code', -1)} - {self.msg}, "
                f"reason: {self.reason}")

    @property
    def code(self):
        """Usually -1; removed in spotipy 3.0 (use ``http_status``)."""
        from spotipy import _deprecation  # avoid an import cycle
        _deprecation.warn_removed("`SpotifyException.code`", "`http_status`")
        return self._code

    @code.setter
    def code(self, value):
        self._code = value


class SpotifyRateLimitError(SpotifyException):
    """Spotify asked to wait longer (``Retry-After``) than ``max_retry_after``.

    ``retry_after`` is the wait in seconds. Sleep that long and try again, or
    stop. Only raised when ``Spotify(max_retry_after=...)`` is set (2.27).
    """

    def __init__(self, http_status=429, code=-1, msg="", reason=None, headers=None,
                 retry_after=None):
        super().__init__(http_status, code, msg, reason=reason, headers=headers)
        self.retry_after = retry_after


class SpotifyOauthError(SpotifyBaseException):
    """
    Exception raised for errors during Auth Code or Implicit Grant flow.

    :param message: The error message.
    :param error: (Optional) The specific error code.
    :param error_description: (Optional) A description of the error.
    """

    def __init__(self, message, error=None, error_description=None, *args, **kwargs):
        self.error = error
        self.error_description = error_description
        self.__dict__.update(kwargs)
        super().__init__(message, *args)


# Same class, spelled like ``SpotifyOAuth``. Both names work in 2.x and 3.x.
SpotifyOAuthError = SpotifyOauthError


class SpotifyStateError(SpotifyOauthError):
    """
    Exception raised when the state sent and state received are different.

    :param local_state: The state sent.
    :param remote_state: The state received.
    :param message: (Optional) The error message.
    :param error: (Optional) The specific error code.
    :param error_description: (Optional) A description of the error.
    """

    def __init__(self, local_state=None, remote_state=None, message=None,
                 error=None, error_description=None, *args, **kwargs):
        self.local_state = local_state
        self.remote_state = remote_state
        if not message:
            message = f"Expected {local_state} but received {remote_state}"
        super().__init__(message, error, error_description, *args, **kwargs)


class SpotipyV3Warning(FutureWarning):
    """Something your code does changes or is removed in spotipy 3.0.

    Shown by default. The message names what to use instead. Pin
    ``spotipy<3`` to stay on 2.x.
    """
