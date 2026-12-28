"""Helpers to keep secrets out of log lines."""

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
