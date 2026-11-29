import unittest
import unittest.mock as mock
import warnings

from spotipy import Spotify, SpotipyV3Warning

try:
    from _helpers import ignore_spotify_deprecated
except ImportError:  # collected as tests.unit.*
    from ._helpers import ignore_spotify_deprecated


def v3_warnings(func, *args, **kwargs):
    """Call func and return the SpotipyV3Warnings it emitted."""
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        func(*args, **kwargs)
    return [w for w in caught if issubclass(w.category, SpotipyV3Warning)]


ARTIST = "0OdUWJ0sBjDrqHygGUXeCF"


class MarketParameterTest(unittest.TestCase):

    def setUp(self):
        self.sp = Spotify(auth="T")
        patcher = mock.patch.object(Spotify, "_internal_call", return_value={})
        self.call = patcher.start()
        self.addCleanup(patcher.stop)

    def params(self):
        return self.call.call_args[0][3]

    def test_artist_albums_market_sends_market_without_warning(self):
        self.assertEqual(v3_warnings(self.sp.artist_albums, ARTIST, market="JP"), [])
        self.assertEqual(self.params()["market"], "JP")

    def test_artist_albums_country_warns_and_still_sends_market(self):
        caught = v3_warnings(self.sp.artist_albums, ARTIST, country="JP")
        self.assertEqual(len(caught), 1)
        self.assertIn("use artist_albums(market=...) instead", str(caught[0].message))
        self.assertEqual(caught[0].filename, __file__)
        self.assertEqual(self.params()["market"], "JP")

    def test_artist_albums_positional_arguments_do_not_shift(self):
        # artist_id, album_type, include_groups, country, limit, offset
        v3_warnings(self.sp.artist_albums, ARTIST, None, "single", "JP", 5, 10)
        self.assertEqual(self.params(), {"include_groups": "single", "market": "JP",
                                         "limit": 5, "offset": 10})

    def test_artist_albums_both_raises_type_error(self):
        with self.assertRaises(TypeError):
            self.sp.artist_albums(ARTIST, country="JP", market="JP")

    def test_artist_top_tracks_market(self):
        self.assertEqual(v3_warnings(self.sp.artist_top_tracks, ARTIST, market="JP"), [])
        self.assertEqual(self.params()["market"], "JP")

    def test_artist_top_tracks_default_is_still_us(self):
        self.assertEqual(v3_warnings(self.sp.artist_top_tracks, ARTIST), [])
        self.assertEqual(self.params()["market"], "US")

    def test_artist_top_tracks_country_none_is_still_us(self):
        self.assertEqual(v3_warnings(self.sp.artist_top_tracks, ARTIST, country=None), [])
        self.assertEqual(self.params()["market"], "US")

    def test_artist_top_tracks_positional_country_warns(self):
        caught = v3_warnings(self.sp.artist_top_tracks, ARTIST, "JP")
        self.assertEqual(len(caught), 1)
        self.assertIn("artist_top_tracks(country=...)", str(caught[0].message))
        self.assertEqual(self.params()["market"], "JP")

    def test_artist_top_tracks_both_raises_type_error(self):
        with self.assertRaises(TypeError), ignore_spotify_deprecated():
            self.sp.artist_top_tracks(ARTIST, country="JP", market="JP")

    def test_album_type_is_a_v3_warning(self):
        caught = v3_warnings(self.sp.artist_albums, ARTIST, album_type="single")
        self.assertEqual(len(caught), 1)
        self.assertIn("use artist_albums(include_groups=...) instead", str(caught[0].message))
        self.assertEqual(self.params()["include_groups"], "single")
