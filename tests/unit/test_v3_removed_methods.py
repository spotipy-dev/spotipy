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


PLAYLIST = "37i9dQZF1DXcBWIGoYBM5M"
TRACK = "4u7EnebtmKWzUH433cf5Qv"
EPISODE = "512ojhOuo1ktJprKbVcKyQ"

# (method, args, replacement named in the warning)
REMOVED_METHODS = [
    ("playlist_tracks", (PLAYLIST,), "playlist_items("),
    ("user_playlist", ("u", PLAYLIST), "playlist(playlist_id)"),
    ("user_playlist", ("u",), "playlist(playlist_id)"),
    ("user_playlist_tracks", ("u", PLAYLIST), "playlist_items("),
    ("user_playlist_change_details", ("u", PLAYLIST, "name"), "playlist_change_details("),
    ("user_playlist_unfollow", ("u", PLAYLIST), "current_user_unfollow_playlist("),
    ("user_playlist_add_tracks", ("u", PLAYLIST, [TRACK]), "playlist_add_items("),
    ("user_playlist_add_episodes", ("u", PLAYLIST, [EPISODE]), "playlist_add_items("),
    ("user_playlist_replace_tracks", ("u", PLAYLIST, [TRACK]), "playlist_replace_items("),
    ("user_playlist_reorder_tracks", ("u", PLAYLIST, 0, 2), "playlist_reorder_items("),
    ("user_playlist_remove_all_occurrences_of_tracks", ("u", PLAYLIST, [TRACK]),
     "playlist_remove_all_occurrences_of_items("),
    ("user_playlist_follow_playlist", ("u", PLAYLIST), "current_user_follow_playlist("),
    ("user_playlist_is_following", ("u", PLAYLIST, ["u"]),
     "current_user_saved_items([playlist_uri])"),
    ("user_playlist_create", ("u", "name"), "current_user_playlist_create("),
    ("user_playlist_remove_specific_occurrences_of_tracks",
     ("u", PLAYLIST, [{"uri": TRACK, "positions": [0]}]),
     "playlist_remove_specific_occurrences_of_items("),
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

    def test_user_playlist_tracks_still_returns_tracks_only(self):
        v3_warnings(self.sp.user_playlist_tracks, "u", PLAYLIST)
        method, url, _, params = self.call.call_args[0]
        self.assertEqual(url, f"playlists/{PLAYLIST}/items")
        self.assertEqual(params["additional_types"], "track")
        self.assertEqual(params["limit"], 100)
