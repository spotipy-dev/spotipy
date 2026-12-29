"""Every public method that takes a Spotify ID accepts every documented form of it.

The docstrings promise "URIs, URLs or IDs". This test calls each method with
each form (the HTTP call is mocked) and checks what would be sent.
"""
import unittest
import unittest.mock as mock
import warnings

from spotipy import Spotify, SpotifyException, SpotipyV3Warning

ID = "6rqhFgbbKwnb9MLmUQDhG6"
USER = "spotipyuser"


def forms(type_, id_=ID):
    """The documented ways to name one item."""
    out = {
        "bare id": id_,
        "uri": f"spotify:{type_}:{id_}",
        "url": f"https://open.spotify.com/{type_}/{id_}",
        "url intl si": f"https://open.spotify.com/intl-de/{type_}/{id_}?si=abc123",
        "url no scheme": f"open.spotify.com/{type_}/{id_}",
    }
    if type_ == "playlist":
        out["legacy user uri"] = f"spotify:user:someone:playlist:{id_}"
        out["legacy user uri, dotted username"] = f"spotify:user:some.one_1-x:playlist:{id_}"
    if type_ == "user":
        # Older Spotify usernames can contain dots, dashes and underscores,
        # like the live-test account "spotipy-test-user".
        out["username with punctuation"] = "spotipy-test.user_1"
    return out


# (method, the argument that carries the ID, its type, is it a list,
#  sends a URI (True) or a bare ID (False), other required arguments)
CASES = [
    ("track", "track_id", "track", False, False, {}),
    ("tracks", "tracks", "track", True, False, {}),
    ("artist", "artist_id", "artist", False, False, {}),
    ("artists", "artists", "artist", True, False, {}),
    ("artist_albums", "artist_id", "artist", False, False, {}),
    ("artist_top_tracks", "artist_id", "artist", False, False, {}),
    ("album", "album_id", "album", False, False, {}),
    ("album_tracks", "album_id", "album", False, False, {}),
    ("albums", "albums", "album", True, False, {}),
    ("show", "show_id", "show", False, False, {}),
    ("shows", "shows", "show", True, False, {}),
    ("show_episodes", "show_id", "show", False, False, {}),
    ("episode", "episode_id", "episode", False, False, {}),
    ("episodes", "episodes", "episode", True, False, {}),
    ("get_audiobook", "id", "audiobook", False, False, {}),
    ("get_audiobooks", "ids", "audiobook", True, False, {}),
    ("get_audiobook_chapters", "id", "audiobook", False, False, {}),
    ("playlist", "playlist_id", "playlist", False, False, {}),
    ("playlist_items", "playlist_id", "playlist", False, False, {}),
    ("playlist_cover_image", "playlist_id", "playlist", False, False, {}),
    ("playlist_upload_cover_image", "playlist_id", "playlist", False, False,
     {"image_b64": "aGk="}),
    ("playlist_change_details", "playlist_id", "playlist", False, False, {"name": "x"}),
    ("playlist_reorder_items", "playlist_id", "playlist", False, False,
     {"range_start": 0, "insert_before": 1}),
    ("current_user_unfollow_playlist", "playlist_id", "playlist", False, False, {}),
    ("current_user_follow_playlist", "playlist_id", "playlist", False, True, {}),
    ("playlist_add_items", "items", "track", True, True, {"playlist_id": ID}),
    ("playlist_add_items", "items", "episode", True, True, {"playlist_id": ID}),
    ("playlist_replace_items", "items", "track", True, True, {"playlist_id": ID}),
    ("playlist_replace_items", "items", "episode", True, True, {"playlist_id": ID}),
    ("playlist_remove_all_occurrences_of_items", "items", "track", True, True,
     {"playlist_id": ID}),
    ("playlist_remove_all_occurrences_of_items", "items", "episode", True, True,
     {"playlist_id": ID}),
    ("current_user_saved_albums_add", "albums", "album", True, True, {}),
    ("current_user_saved_albums_delete", "albums", "album", True, True, {}),
    ("current_user_saved_albums_contains", "albums", "album", True, True, {}),
    ("current_user_saved_tracks_add", "tracks", "track", True, True, {}),
    ("current_user_saved_tracks_delete", "tracks", "track", True, True, {}),
    ("current_user_saved_tracks_contains", "tracks", "track", True, True, {}),
    ("current_user_saved_episodes_add", "episodes", "episode", True, True, {}),
    ("current_user_saved_episodes_delete", "episodes", "episode", True, True, {}),
    ("current_user_saved_episodes_contains", "episodes", "episode", True, True, {}),
    ("current_user_saved_shows_add", "shows", "show", True, True, {}),
    ("current_user_saved_shows_delete", "shows", "show", True, True, {}),
    ("current_user_saved_shows_contains", "shows", "show", True, True, {}),
    ("current_user_following_artists", "ids", "artist", True, True, {}),
    ("user_follow_artists", "ids", "artist", True, True, {}),
    ("user_unfollow_artists", "ids", "artist", True, True, {}),
    ("current_user_following_users", "ids", "user", True, True, {}),
    ("user_follow_users", "ids", "user", True, True, {}),
    ("user_unfollow_users", "ids", "user", True, True, {}),
    ("add_to_queue", "uri", "track", False, True, {}),
    ("add_to_queue", "uri", "episode", False, True, {}),
    ("audio_analysis", "track_id", "track", False, False, {}),
    ("audio_features", "tracks", "track", True, False, {}),
]


def call(method, arg, value, is_list, extra, caught=None):
    """Call ``method`` with the HTTP call mocked; collect SpotipyV3Warnings in ``caught``."""
    sp = Spotify(auth="TOKEN")
    with mock.patch.object(Spotify, "_internal_call", return_value={}) as internal, \
            warnings.catch_warnings(record=True) as recorded:
        warnings.simplefilter("always")
        getattr(sp, method)(**{arg: [value] if is_list else value}, **extra)
    if caught is not None:
        caught.extend(str(w.message) for w in recorded
                      if issubclass(w.category, SpotipyV3Warning))
    return internal


WRONG_TYPE = {"track": "album", "episode": "show", "user": "artist"}


class IdFormsTest(unittest.TestCase):

    def test_documented_forms_are_accepted(self):
        for method, arg, type_, is_list, sends_uri, extra in CASES:
            for form, value in forms(type_, USER if type_ == "user" else ID).items():
                # A bare ID doesn't say it is an episode, so in methods that
                # take both tracks and episodes it is a track (by design).
                if type_ == "episode" and sends_uri and form == "bare id":
                    continue
                with self.subTest(method=method, type=type_, form=form):
                    id_ = value if form == "username with punctuation" else (
                        USER if type_ == "user" else ID)
                    caught = []
                    sent = str(call(method, arg, value, is_list, extra, caught).call_args)
                    self.assertEqual(caught, [])
                    if sends_uri:
                        self.assertIn(f"spotify:{type_}:{id_}", sent)
                    else:
                        self.assertIn(id_, sent)
                    self.assertNotIn("open.spotify.com", sent)
                    self.assertNotIn("spotify:user:some", sent)

    def test_a_url_of_another_type_is_refused(self):
        for method, arg, type_, is_list, _, extra in CASES:
            other = WRONG_TYPE.get(type_, "track")
            with self.subTest(method=method, type=type_), \
                    self.assertRaises(SpotifyException):
                call(method, arg, f"https://open.spotify.com/{other}/{ID}", is_list, extra)

    def test_tracks_and_episodes_mix_in_playlist_items_without_warning(self):
        for method in ("playlist_add_items", "playlist_replace_items",
                       "playlist_remove_all_occurrences_of_items"):
            with self.subTest(method=method):
                caught = []
                call(method, "items", f"spotify:episode:{ID}", True,
                     {"playlist_id": ID}, caught)
                self.assertEqual(caught, [])
        caught = []
        call("add_to_queue", "uri", f"spotify:episode:{ID}", False, {}, caught)
        self.assertEqual(caught, [])

    def test_a_uri_of_another_type(self):
        # Methods that send IDs refuse a URI of another type. Methods that
        # send URIs still pass it on in 2.x, with a SpotipyV3Warning: 3.0
        # refuses it (D74).
        for method, arg, type_, is_list, sends_uri, extra in CASES:
            other = WRONG_TYPE.get(type_, "track")
            uri = f"spotify:{other}:{ID}"
            with self.subTest(method=method, type=type_):
                if sends_uri:
                    caught = []
                    sent = str(call(method, arg, uri, is_list, extra, caught).call_args)
                    self.assertIn(uri, sent)
                    self.assertEqual(len(caught), 1)
                    expected = rf"where an? [a-z ]*\b{type_}\b[a-z ]* is expected"
                    self.assertRegex(caught[0], expected)
                else:
                    with self.assertRaises(SpotifyException):
                        call(method, arg, uri, is_list, extra)


if __name__ == "__main__":
    unittest.main()
