import unittest
from io import BytesIO
from unittest.mock import patch

from urllib3.response import HTTPResponse

import spotipy
from spotipy import Spotify, SpotifyException


class RetryTest(unittest.TestCase):
    @patch("urllib3.connectionpool.HTTPConnectionPool._make_request")
    def test_retry_exhaustion_preserves_http_status(self, request):
        client = Spotify(retries=1, backoff_factor=0)
        client._session.trust_env = False
        for status in (500, 429):
            with self.subTest(status=status):
                request.reset_mock()
                data = b'{"error":{"message":"failed"}}'
                request.side_effect = [
                    HTTPResponse(status=status, body=BytesIO(data), preload_content=False)
                    for _ in range(2)
                ]
                with self.assertRaises(SpotifyException) as exc:
                    client.track("abc")
                self.assertEqual(request.call_count, 2)
                self.assertEqual(exc.exception.http_status, status)
                self.assertIn("failed", exc.exception.msg)


class ArtistAlbumsTest(unittest.TestCase):
    def setUp(self):
        self.spotify = Spotify(auth='fake-token', requests_session=False)
        self.artist_id = '0TnOYISbd1XYRBk9myaseg'
        self.endpoint = (
            f'https://api.spotify.com/v1/artists/{self.artist_id}/albums'
        )

    @patch('spotipy.client.requests.api.request')
    def test_artist_albums_default_limit_matches_api(self, request):
        request.return_value.json.return_value = {'items': []}

        self.assertEqual(self.spotify.artist_albums(self.artist_id), {'items': []})

        method, url = request.call_args.args
        self.assertEqual((method, url), ('GET', self.endpoint))
        self.assertEqual(request.call_args.kwargs['params']['limit'], 10)
        self.assertEqual(request.call_args.kwargs['params']['offset'], 0)

    @patch('spotipy.client.requests.api.request')
    def test_artist_albums_forwards_explicit_pagination(self, request):
        self.spotify.artist_albums(
            f'spotify:artist:{self.artist_id}',
            include_groups='album,single',
            limit=5,
            offset=10,
        )

        method, url = request.call_args.args
        self.assertEqual((method, url), ('GET', self.endpoint))
        params = request.call_args.kwargs['params']
        self.assertEqual(params['limit'], 5)
        self.assertEqual(params['offset'], 10)
        self.assertEqual(params['include_groups'], 'album,single')


class TestGetId(unittest.TestCase):
    def setUp(self):
        self.sp = spotipy.Spotify(requests_session=False)

    def test_legacy_user_playlist_uri(self):
        playlist_id = "37i9dQZF1DXcBWIGoYBM5M"
        uri = f"spotify:user:spotify:playlist:{playlist_id}"
        self.assertEqual(self.sp._get_id("playlist", uri), playlist_id)

    def test_legacy_user_playlist_uri_wrong_type(self):
        uri = "spotify:user:spotify:playlist:37i9dQZF1DXcBWIGoYBM5M"
        with self.assertRaises(SpotifyException):
            self.sp._get_id("track", uri)


if __name__ == "__main__":
    unittest.main()
