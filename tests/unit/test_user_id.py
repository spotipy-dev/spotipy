import unittest
import unittest.mock as mock
import warnings

from spotipy import Spotify
from spotipy.exceptions import SpotifyException


def _client():
    sp = Spotify(auth="token")
    sp._internal_call = mock.Mock(return_value={})
    return sp


def _calls(sp, user):
    """Call every method that puts a user id in the path; return the URLs built."""
    sp.user(user)
    sp.user_playlist(user)
    sp.user_playlists(user)
    sp.user_playlist_create(user, "name")
    sp.user_playlist_remove_specific_occurrences_of_tracks(
        user, "3cEYpjA9oz9GiPac4AsH4n", []
    )
    return [c.args[1] for c in sp._internal_call.call_args_list]


class UserIdPathTests(unittest.TestCase):
    def setUp(self):
        warnings.simplefilter("ignore", DeprecationWarning)
        self.addCleanup(warnings.resetwarnings)

    def test_normal_ids_are_unchanged(self):
        for user in ("spotify", "john.smith", "a_b-c", "1234567890"):
            urls = _calls(_client(), user)
            self.assertEqual(
                urls,
                [
                    f"users/{user}",
                    f"users/{user}/starred",
                    f"users/{user}/playlists",
                    f"users/{user}/playlists",
                    f"users/{user}/playlists/3cEYpjA9oz9GiPac4AsH4n/tracks",
                ],
            )

    def test_separators_are_encoded_into_one_segment(self):
        cases = {
            "../me": "..%2Fme",
            "../../me": "..%2F..%2Fme",
            "a/b": "a%2Fb",
            "a\\b": "a%5Cb",
            "a?market=US": "a%3Fmarket%3DUS",
            "a#b": "a%23b",
            "%2e%2e": "%252e%252e",
            "a b": "a%20b",
        }
        for user, encoded in cases.items():
            with self.subTest(user=user):
                urls = _calls(_client(), user)
                self.assertEqual(urls[0], f"users/{encoded}")
                for url in urls:
                    self.assertTrue(url.startswith(f"users/{encoded}"), url)

    def test_dot_segments_and_empty_are_refused(self):
        for user in ("", ".", ".."):
            for name, call in (
                ("user", lambda sp, u: sp.user(u)),
                ("user_playlist", lambda sp, u: sp.user_playlist(u)),
                ("user_playlists", lambda sp, u: sp.user_playlists(u)),
                ("user_playlist_create",
                 lambda sp, u: sp.user_playlist_create(u, "name")),
                ("user_playlist_remove_specific_occurrences_of_tracks",
                 lambda sp, u: sp.user_playlist_remove_specific_occurrences_of_tracks(
                     u, "3cEYpjA9oz9GiPac4AsH4n", [])),
            ):
                with self.subTest(user=user, method=name):
                    sp = _client()
                    with self.assertRaises(SpotifyException) as cm:
                        call(sp, user)
                    self.assertEqual(cm.exception.http_status, 400)
                    sp._internal_call.assert_not_called()

    def test_user_playlist_with_playlist_id_does_not_use_user(self):
        sp = _client()
        sp.user_playlist("..", "3cEYpjA9oz9GiPac4AsH4n")
        self.assertEqual(
            sp._internal_call.call_args.args[1], "playlists/3cEYpjA9oz9GiPac4AsH4n"
        )
