import unittest
import unittest.mock as mock
import warnings

from spotipy import Spotify, SpotipyV3Warning

ARTIST = "0OdUWJ0sBjDrqHygGUXeCF"
TRACK = "4u7EnebtmKWzUH433cf5Qv"
PLAYLIST = "37i9dQZF1DXcBWIGoYBM5M"

# Spotify deprecated these endpoints (its Business-tier spec marks them deprecated);
# the methods stay in spotipy 3.0.
SPOTIFY_DEPRECATED = [
    ("artist_related_artists", (ARTIST,)),
    ("playlist_is_following", (PLAYLIST, ["plamere"])),
    ("featured_playlists", ()),
    ("category_playlists", ("toplists",)),
    ("recommendations", ([ARTIST],)),
    ("recommendation_genre_seeds", ()),
    ("audio_analysis", (TRACK,)),
    ("audio_features", ([TRACK],)),
]


# Not deprecated by Spotify: Business-tier endpoints that Personal apps created
# since Feb 2026 can't call. No warning (see docs/app-tiers.rst).
BUSINESS_TIER = [
    ("user", ("plamere",)),
    ("user_playlists", ("plamere",)),
    ("new_releases", ()),
    ("category", ("toplists",)),
    ("categories", ()),
    ("available_markets", ()),
]


class SpotifyDeprecatedTest(unittest.TestCase):

    def setUp(self):
        self.sp = Spotify(auth="T")
        patcher = mock.patch.object(Spotify, "_internal_call", return_value={})
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_each_warns_once_at_the_callers_line(self):
        for name, args in SPOTIFY_DEPRECATED:
            with self.subTest(name):
                with warnings.catch_warnings(record=True) as caught:
                    warnings.simplefilter("always")
                    getattr(self.sp, name)(*args)
                # audio_features also warns about its 3.0 return shape (D75).
                caught = [w for w in caught if w.category is DeprecationWarning]
                self.assertEqual(len(caught), 1, [str(w.message) for w in caught])
                w = caught[0]
                self.assertIs(w.category, DeprecationWarning)
                self.assertIn(f"`{name}(", str(w.message))
                self.assertIn("deprecated by Spotify and may stop working; this method "
                              "remains available in spotipy 3.0", str(w.message))
                self.assertEqual(w.filename, __file__)

    def test_business_tier_methods_do_not_warn(self):
        for name, args in BUSINESS_TIER:
            with self.subTest(name):
                with warnings.catch_warnings(record=True) as caught:
                    warnings.simplefilter("always")
                    getattr(self.sp, name)(*args)
                self.assertEqual([str(w.message) for w in caught], [])

    def test_not_a_v3_warning(self):
        # These must not fail a suite that errors on SpotipyV3Warning.
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", DeprecationWarning)
            warnings.simplefilter("error", SpotipyV3Warning)
            for name, args in SPOTIFY_DEPRECATED:
                getattr(self.sp, name)(*args)

    def test_search_markets_user_warnings_point_at_caller(self):
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            self.sp.search_markets("q", markets="not-a-list")
        caught = [w for w in caught if w.category is not SpotipyV3Warning]  # 3.0 removal
        self.assertEqual(len(caught), 2)
        for w in caught:
            self.assertIs(w.category, UserWarning)
            self.assertEqual(w.filename, __file__)
