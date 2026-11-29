import unittest
import warnings

import spotipy
from spotipy import _deprecation
from spotipy._deprecation import (warn, warn_once, warn_removed,
                                  warn_spotify_deprecated)


def _caught(func, *args):
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        func(*args)
    return caught


class SpotipyV3WarningTest(unittest.TestCase):

    def test_is_exported_and_a_future_warning(self):
        self.assertTrue(issubclass(spotipy.SpotipyV3Warning, FutureWarning))

    def test_shown_by_default(self):
        # FutureWarning is not in Python's default ignore list (PEP 565),
        # unlike DeprecationWarning outside __main__.
        with warnings.catch_warnings(record=True) as caught:
            warnings.resetwarnings()
            warnings.simplefilter("default")
            warn("x")
        self.assertEqual(len(caught), 1)


class HelperTest(unittest.TestCase):

    def setUp(self):
        _deprecation._warned_keys.clear()
        self.addCleanup(_deprecation._warned_keys.clear)

    def test_warning_points_at_this_file(self):
        caught = _caught(warn, "x")
        self.assertEqual(caught[0].filename, __file__)

    def test_warn_once_only_once(self):
        caught = _caught(lambda: [warn_once("k", "x") for _ in range(3)])
        self.assertEqual(len(caught), 1)

    def test_warn_removed_names_the_replacement(self):
        caught = _caught(warn_removed, "`old()`", "`new()`")
        self.assertIs(caught[0].category, spotipy.SpotipyV3Warning)
        self.assertEqual(str(caught[0].message),
                         "`old()` is removed in spotipy 3.0; use `new()` instead.")

    def test_warn_spotify_deprecated_is_deprecation_warning(self):
        caught = _caught(warn_spotify_deprecated, "audio_features(...)")
        self.assertIs(caught[0].category, DeprecationWarning)
        self.assertIn("deprecated by Spotify and may stop working; this method "
                      "remains available in spotipy 3.0", str(caught[0].message))
