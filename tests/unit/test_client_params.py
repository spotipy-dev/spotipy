import unittest
import unittest.mock as mock
import warnings

from spotipy import Spotify

ARTIST = "0OdUWJ0sBjDrqHygGUXeCF"


class WireParamsTest(unittest.TestCase):

    def setUp(self):
        self.sp = Spotify(auth="TOKEN")
        patcher = mock.patch.object(Spotify, "_internal_call", return_value={})
        self.call = patcher.start()
        self.addCleanup(patcher.stop)

    def params(self):
        return self.call.call_args[0][3]

    def test_artist_albums_sends_market_not_country(self):
        self.sp.artist_albums(ARTIST, country="JP")
        self.assertEqual(self.params().get("market"), "JP")
        self.assertNotIn("country", self.params())

    def test_artist_albums_without_country_sends_no_market(self):
        self.sp.artist_albums(ARTIST)
        self.assertIsNone(self.params().get("market"))

    def test_artist_top_tracks_default_sends_market_us(self):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", DeprecationWarning)
            self.sp.artist_top_tracks(ARTIST)
        self.assertEqual(self.params().get("market"), "US")
        self.assertNotIn("country", self.params())

    def test_artist_top_tracks_custom_country(self):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", DeprecationWarning)
            self.sp.artist_top_tracks(ARTIST, country="JP")
        self.assertEqual(self.params().get("market"), "JP")


class PlaylistIsFollowingTest(unittest.TestCase):

    def test_does_not_crash_and_warns_with_replacement(self):
        sp = Spotify(auth="TOKEN")
        with mock.patch.object(Spotify, "_internal_call", return_value=[True]) as call:
            with warnings.catch_warnings(record=True) as caught:
                warnings.simplefilter("always")
                result = sp.playlist_is_following("37i9dQZF1DXcBWIGoYBM5M", ["user1"])
        self.assertEqual(result, [True])
        self.assertIn("followers/contains?ids=user1", call.call_args[0][1])
        self.assertTrue(any(issubclass(w.category, DeprecationWarning) and
                            "current_user_saved_items" in str(w.message)
                            for w in caught))
