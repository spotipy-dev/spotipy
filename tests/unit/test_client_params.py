import unittest
import unittest.mock as mock
import warnings

from spotipy import Spotify, SpotipyV3Warning
from spotipy.exceptions import SpotifyException

try:
    from _helpers import ignore_spotify_deprecated
except ImportError:  # collected as tests.unit.*
    from ._helpers import ignore_spotify_deprecated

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
        with self.assertWarns(SpotipyV3Warning):
            self.sp.artist_albums(ARTIST, country="JP")
        self.assertEqual(self.params().get("market"), "JP")
        self.assertNotIn("country", self.params())

    def test_artist_albums_without_country_sends_no_market(self):
        self.sp.artist_albums(ARTIST)
        self.assertIsNone(self.params().get("market"))

    def test_artist_top_tracks_default_sends_market_us(self):
        with ignore_spotify_deprecated():
            self.sp.artist_top_tracks(ARTIST)
        self.assertEqual(self.params().get("market"), "US")
        self.assertNotIn("country", self.params())

    def test_artist_top_tracks_custom_country(self):
        with self.assertWarns(SpotipyV3Warning), ignore_spotify_deprecated():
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


class LibraryEndpointsTest(unittest.TestCase):

    def setUp(self):
        self.sp = Spotify(auth="TOKEN")
        patcher = mock.patch.object(Spotify, "_internal_call", return_value={})
        self.call = patcher.start()
        self.addCleanup(patcher.stop)

    def test_unfollow_playlist_uses_me_library(self):
        self.sp.current_user_unfollow_playlist("37i9dQZF1DXcBWIGoYBM5M")
        method, url, _, params = self.call.call_args[0]
        self.assertEqual((method, url), ("DELETE", "me/library"))
        self.assertEqual(params["uris"], "spotify:playlist:37i9dQZF1DXcBWIGoYBM5M")

    def test_unfollow_playlist_rejects_non_playlist_uri(self):
        with self.assertRaises(SpotifyException):
            self.sp.current_user_unfollow_playlist("spotify:track:4u7EnebtmKWzUH433cf5Qv")
        self.call.assert_not_called()

    def test_unfollow_playlist_accepts_url(self):
        self.sp.current_user_unfollow_playlist(
            "https://open.spotify.com/playlist/37i9dQZF1DXcBWIGoYBM5M")
        params = self.call.call_args[0][3]
        self.assertEqual(params["uris"], "spotify:playlist:37i9dQZF1DXcBWIGoYBM5M")

    def test_unfollow_playlist_accepts_uri(self):
        self.sp.current_user_unfollow_playlist("spotify:playlist:37i9dQZF1DXcBWIGoYBM5M")
        params = self.call.call_args[0][3]
        self.assertEqual(params["uris"], "spotify:playlist:37i9dQZF1DXcBWIGoYBM5M")

    def test_saved_episodes_contains_uses_me_library_contains(self):
        self.sp.current_user_saved_episodes_contains(
            ["512ojhOuo1ktJprKbVcKyQ", "spotify:episode:4rOoJ6Egrf8K2IrywzwOMk"])
        method, url, _, params = self.call.call_args[0]
        self.assertEqual((method, url), ("GET", "me/library/contains"))
        self.assertEqual(params["uris"],
                         "spotify:episode:512ojhOuo1ktJprKbVcKyQ,"
                         "spotify:episode:4rOoJ6Egrf8K2IrywzwOMk")


class SearchIncludeExternalTest(unittest.TestCase):

    def setUp(self):
        self.sp = Spotify(auth="TOKEN")
        patcher = mock.patch.object(Spotify, "_internal_call", return_value={})
        self.call = patcher.start()
        self.addCleanup(patcher.stop)

    def test_include_external_is_sent_when_set(self):
        self.sp.search("q", type="episode", include_external="audio")
        self.assertEqual(self.call.call_args[0][3]["include_external"], "audio")

    def test_not_sent_by_default(self):
        self.sp.search("q")
        self.assertEqual(self.call.call_args[0][3],
                         {"q": "q", "limit": 10, "offset": 0, "type": "track", "market": None})

    def test_positional_arguments_do_not_shift(self):
        self.sp.search("q", 5, 10, "album", "JP")
        params = self.call.call_args[0][3]
        self.assertEqual((params["limit"], params["offset"], params["type"], params["market"]),
                         (5, 10, "album", "JP"))
        self.assertNotIn("include_external", params)
