import unittest
from unittest.mock import patch

from spotipy import Spotify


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
