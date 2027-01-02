import unittest
import unittest.mock as mock
import warnings

from spotipy import Spotify, SpotipyV3Warning


def v3_warnings(func, *args, **kwargs):
    """Call func and return the SpotipyV3Warnings it emitted."""
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        func(*args, **kwargs)
    return [w for w in caught if issubclass(w.category, SpotipyV3Warning)]


# (method, args, replacement named in the warning). The aliases that 2.27 also
# warned about are removed in 3.0 (test_v3_removals.py); this one stays for now.
REMOVED_METHODS = [
    ("user_playlist_create", ("u", "name"), "current_user_playlist_create("),
]


class RemovedMethodsTest(unittest.TestCase):

    def setUp(self):
        self.sp = Spotify(auth="T")
        patcher = mock.patch.object(Spotify, "_internal_call", return_value={})
        self.call = patcher.start()
        self.addCleanup(patcher.stop)

    def test_each_warns_once_naming_the_replacement(self):
        for name, args, replacement in REMOVED_METHODS:
            with self.subTest(name, args=args):
                caught = v3_warnings(getattr(self.sp, name), *args)
                self.assertEqual(len(caught), 1, [str(w.message) for w in caught])
                message = str(caught[0].message)
                self.assertIn(f"`{name}(", message)
                self.assertIn("is removed in spotipy 3.0; use `" + replacement, message)
                self.assertEqual(caught[0].filename, __file__)
