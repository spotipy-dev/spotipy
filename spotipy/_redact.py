"""Helpers to keep secrets out of log lines."""

import re

_SENSITIVE = frozenset({
    "authorization", "code", "refresh_token", "code_verifier",
    "client_secret", "access_token",
})


def redact(mapping):
    """Return a copy of ``mapping`` with sensitive values replaced.

    Anything that is not a dict is returned unchanged.
    """
    if not isinstance(mapping, dict):
        return mapping
    return {key: "<redacted>" if str(key).lower() in _SENSITIVE else value
            for key, value in mapping.items()}


_STATE_PARAM = re.compile(r"([?&]state=)[^&#]*")


def redact_state(url):
    """Return ``url`` with its ``state`` query value replaced, for log lines.

    The ``state`` of a live login is a CSRF token, so it stays out of logs.
    """
    return _STATE_PARAM.sub(r"\1<redacted>", url)
