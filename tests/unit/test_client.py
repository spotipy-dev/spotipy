import unittest
from io import BytesIO
from unittest.mock import patch

from urllib3.response import HTTPResponse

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
