import unittest
import unittest.mock as mock

from spotipy import Spotify, SpotifyException


class PlaylistItemUrisTest(unittest.TestCase):

    PLAYLIST = "37i9dQZF1DXcBWIGoYBM5M"
    # An ID, URL and URI for a track, then a URL (as shared) and URI for an episode
    ITEMS = [
        "6rqhFgbbKwnb9MLmUQDhG6",
        "https://open.spotify.com/track/6rqhFgbbKwnb9MLmUQDhG6",
        "spotify:track:6rqhFgbbKwnb9MLmUQDhG6",
        "https://open.spotify.com/episode/68kq3bNz6hEuq8NtdfwERG?si=abc",
        "spotify:episode:68kq3bNz6hEuq8NtdfwERG",
    ]
    URIS = 3 * ["spotify:track:6rqhFgbbKwnb9MLmUQDhG6"] + \
        2 * ["spotify:episode:68kq3bNz6hEuq8NtdfwERG"]

    def setUp(self):
        self.sp = Spotify(auth="TOKEN")
        patcher = mock.patch.object(Spotify, "_internal_call", return_value={})
        self.call = patcher.start()
        self.addCleanup(patcher.stop)

    def payload(self):
        return self.call.call_args[0][2]

    def test_add_items(self):
        self.sp.playlist_add_items(self.PLAYLIST, self.ITEMS)
        self.assertEqual(self.payload(), self.URIS)

    def test_add_to_queue(self):
        for item, uri in zip(self.ITEMS, self.URIS):
            with self.subTest(item=item):
                self.sp.add_to_queue(item)
                self.call.assert_called_with("POST", f"me/player/queue?uri={uri}", None, {})

    def test_replace_items(self):
        self.sp.playlist_replace_items(self.PLAYLIST, self.ITEMS)
        self.assertEqual(self.payload(), {"uris": self.URIS})

    def test_remove_all_occurrences(self):
        self.sp.playlist_remove_all_occurrences_of_items(self.PLAYLIST, self.ITEMS)
        self.assertEqual(self.payload(), {"items": [{"uri": uri} for uri in self.URIS]})

    def test_remove_specific_occurrences(self):
        items = [{"uri": item, "positions": [i]} for i, item in enumerate(self.ITEMS)]
        self.sp.playlist_remove_specific_occurrences_of_items(self.PLAYLIST, items)
        self.assertEqual(self.payload(), {"items": [
            {"uri": uri, "positions": [i]} for i, uri in enumerate(self.URIS)]})

    def test_other_urls_are_still_refused(self):
        with self.assertRaises(SpotifyException):
            self.sp.playlist_add_items(
                self.PLAYLIST, ["https://open.spotify.com/show/5c26B28vZMN8PG0Nppmn5G"])
        self.call.assert_not_called()
