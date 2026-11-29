"""Warnings that point at the caller's code, not at spotipy's."""

import logging
import os
import sys
import warnings

from spotipy.exceptions import SpotipyV3Warning

MIGRATION_GUIDE_URL = "https://spotipy.readthedocs.io/en/latest/migrating-to-v3.html"

# Frames from these packages are skipped, so a warning points at the first
# line outside them: the user's own call, even when it fires deep inside a
# requests/urllib3 retry.
_INTERNAL_PACKAGES = ("spotipy", "requests", "urllib3")

_warned_keys = set()
_notice_shown = False

logger = logging.getLogger("spotipy")


def _is_internal(frame):
    name = frame.f_globals.get("__name__", "")
    return any(name == pkg or name.startswith(pkg + ".") for pkg in _INTERNAL_PACKAGES)


def _user_stacklevel():
    # Level 1 is the function that calls warnings.warn (``warn`` below).
    level = 1
    frame = sys._getframe(1)
    while frame is not None and _is_internal(frame):
        frame = frame.f_back
        level += 1
    return level if frame is not None else 1


def warn(message, category=SpotipyV3Warning):
    """Emit ``message`` attributed to the first frame outside spotipy."""
    warnings.warn(message, category, stacklevel=_user_stacklevel())


def warn_once(key, message, category=SpotipyV3Warning):
    """Like ``warn``, but at most once per process for each ``key``."""
    if key in _warned_keys:
        return
    _warned_keys.add(key)
    warn(message, category)


def warn_removed(old, new):
    """``old`` is removed (or changes) in spotipy 3.0; ``new`` replaces it."""
    warn(f"{old} is removed in spotipy 3.0; use {new} instead.")


def warn_spotify_deprecated(method, hint=""):
    """``method`` stays in spotipy 3.0, but Spotify deprecated its endpoint."""
    message = (f"`{method}` is deprecated by Spotify and may stop working; "
               f"this method remains available in spotipy 3.0.")
    if hint:
        message += " " + hint
    warn(message, DeprecationWarning)


def show_v3_notice():
    """Log the "spotipy 3.0 is coming" notice, once per process.

    It goes through ``logging`` (WARNING, so it reaches stderr even when the
    app configured no logging), not ``warnings``: a test suite run with
    ``-W error`` must not fail just because spotipy is imported.
    """
    global _notice_shown
    if _notice_shown:
        return
    _notice_shown = True
    if os.getenv("SPOTIPY_NO_V3_NOTICE", "").strip().lower() in ("1", "true", "yes"):
        return
    if sys.version_info < (3, 10):
        message = ("spotipy 3.0 is coming: run your code with warnings shown to see "
                   "what changes; migration guide: "
                   f"{MIGRATION_GUIDE_URL}. Python {sys.version_info[0]}.{sys.version_info[1]} "
                   "stays on spotipy 2.x: spotipy 3.0 needs Python 3.10 or newer")
    else:
        message = ("spotipy 3.0 is coming: run your code with warnings shown to see "
                   "what changes; pin `spotipy<3` to stay on 2.x; migration guide: "
                   f"{MIGRATION_GUIDE_URL}")
    message += ". Set SPOTIPY_NO_V3_NOTICE=1 to hide this notice."
    logger.warning(message)
