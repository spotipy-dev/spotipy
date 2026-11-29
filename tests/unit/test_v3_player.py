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


BAD_PLAYER_CALLS = [
    ("start_playback", (), {"context_uri": "spotify:album:x", "uris": ["spotify:track:y"]}),
    ("start_playback", (), {"uris": "spotify:track:y"}),
    ("seek_track", ("1000",), {}),
    ("repeat", ("all",), {}),
    ("volume", ("50",), {}),
    ("volume", (101,), {}),
    ("shuffle", ("true",), {}),
]


class PlayerArgumentsTest(unittest.TestCase):

    def setUp(self):
        self.sp = Spotify(auth="T")
        patcher = mock.patch.object(Spotify, "_internal_call", return_value={})
        self.call = patcher.start()
        self.addCleanup(patcher.stop)

    def test_bad_arguments_still_log_and_return_none_and_now_warn(self):
        for name, args, kwargs in BAD_PLAYER_CALLS:
            with self.subTest(name, args=args, kwargs=kwargs):
                with self.assertLogs("spotipy.client", level="WARNING"):
                    with warnings.catch_warnings(record=True) as caught:
                        warnings.simplefilter("always")
                        result = getattr(self.sp, name)(*args, **kwargs)
                self.assertIsNone(result)
                self.call.assert_not_called()
                caught = [w for w in caught if issubclass(w.category, SpotipyV3Warning)]
                self.assertEqual(len(caught), 1)
                self.assertIs(caught[0].category, SpotipyV3Warning)
                self.assertIn("spotipy 3.0 raises ValueError", str(caught[0].message))
                self.assertEqual(caught[0].filename, __file__)

    def test_good_arguments_do_not_warn(self):
        for name, args, kwargs in [
                ("seek_track", (1000,), {}), ("repeat", ("off",), {}),
                ("volume", (50,), {}), ("volume", (0,), {}), ("volume", (100,), {}),
                ("shuffle", (True,), {}), ("start_playback", (), {}),
                ("start_playback", (), {"uris": ["spotify:track:y"]}),
                ("start_playback", (), {"context_uri": "spotify:album:x"})]:
            with self.subTest(name, args=args, kwargs=kwargs):
                self.assertEqual(v3_warnings(getattr(self.sp, name), *args, **kwargs), [])
