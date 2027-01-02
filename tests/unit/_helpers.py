import contextlib
import warnings


@contextlib.contextmanager
def ignore_spotify_deprecated():
    """Silence only the "deprecated by Spotify" DeprecationWarnings (not SpotipyV3Warning)."""
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", message=".*deprecated by Spotify.*",
                                category=DeprecationWarning)
        yield
