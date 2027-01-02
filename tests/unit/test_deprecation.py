import sys
import types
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


class StacklevelThroughInternalLayersTest(unittest.TestCase):
    """The warning must point at the caller however many spotipy frames sit between."""

    SOURCE = (
        "from spotipy import _deprecation\n"
        "def direct():\n"
        "    _deprecation.warn('x')\n"
        "def one(): \n"
        "    direct()\n"
        "def two():\n"
        "    one()\n"
        "def removed_one():\n"
        "    _deprecation.warn_removed('`a`', '`b`')\n"
        "def removed_two():\n"
        "    removed_one()\n"
    )

    def setUp(self):
        name = "spotipy._fake_layer"
        module = types.ModuleType(name)
        sys.modules[name] = module
        self.addCleanup(sys.modules.pop, name, None)
        exec(compile(self.SOURCE, "<fake_layer>", "exec"), module.__dict__)
        self.layer = module

    def _check(self, func):
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            func()
            line = sys._getframe().f_lineno - 1
        self.assertEqual(len(caught), 1)
        self.assertEqual(caught[0].filename, __file__)
        self.assertEqual(caught[0].lineno, line)
        return caught[0]

    def test_direct_call(self):
        self._check(self.layer.direct)

    def test_one_internal_layer(self):
        self._check(self.layer.one)

    def test_two_internal_layers(self):
        self._check(self.layer.two)

    def test_warn_removed_through_two_layers(self):
        w = self._check(self.layer.removed_two)
        self.assertIs(w.category, spotipy.SpotipyV3Warning)
