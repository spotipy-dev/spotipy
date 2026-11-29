import unittest
import unittest.mock as mock

import requests

from spotipy import Spotify, SpotipyV3Warning
from spotipy._redact import redact
from spotipy.cache_handler import MemoryCacheHandler
from spotipy.oauth2 import SpotifyClientCredentials, SpotifyOAuth

SECRET_BITS = ["ACCESS-TOKEN-XYZ", "CLIENT-SECRET-XYZ", "REFRESH-XYZ", "Basic "]


def _ok_response(payload):
    response = mock.Mock()
    response.raise_for_status.return_value = None
    response.json.return_value = payload
    return response


class RedactTest(unittest.TestCase):

    def test_redact_masks_known_keys_case_insensitively(self):
        out = redact({"Authorization": "Bearer x", "code": "c", "market": "US"})
        self.assertEqual(out, {"Authorization": "<redacted>", "code": "<redacted>",
                               "market": "US"})

    def test_redact_leaves_non_dicts_alone(self):
        self.assertEqual(redact("plain"), "plain")
        self.assertIsNone(redact(None))

    def test_api_request_does_not_log_bearer_token(self):
        # spec= makes isinstance(session, requests.Session) true; spotipy
        # silently replaces any other object with a real session.
        session = mock.Mock(spec=requests.Session)
        session.request.return_value = _ok_response({})
        sp = Spotify(auth="ACCESS-TOKEN-XYZ", requests_session=session)
        with self.assertLogs("spotipy.client", level="DEBUG") as logs:
            sp.track("4u7EnebtmKWzUH433cf5Qv")
        joined = "\n".join(logs.output)
        self.assertNotIn("ACCESS-TOKEN-XYZ", joined)
        self.assertIn("<redacted>", joined)

    def test_token_request_body_is_redacted(self):
        session = mock.Mock(spec=requests.Session)
        session.post.return_value = _ok_response(
            {"access_token": "ACCESS-TOKEN-XYZ", "expires_in": 3600,
             "token_type": "Bearer"})
        creds = SpotifyClientCredentials("id", "CLIENT-SECRET-XYZ",
                                         requests_session=session)
        with self.assertLogs("spotipy.oauth2", level="DEBUG") as logs, \
                self.assertWarns(SpotipyV3Warning):  # default cache file
            creds.get_access_token(as_dict=False, check_cache=False)
        joined = "\n".join(logs.output)
        for bit in SECRET_BITS:
            self.assertNotIn(bit, joined)

    def test_refresh_request_body_is_redacted(self):
        session = mock.Mock(spec=requests.Session)
        session.post.return_value = _ok_response(
            {"access_token": "ACCESS-TOKEN-XYZ", "expires_in": 3600,
             "token_type": "Bearer", "scope": ""})
        oauth = SpotifyOAuth("id", "CLIENT-SECRET-XYZ", "http://127.0.0.1:8080",
                             requests_session=session,
                             cache_handler=MemoryCacheHandler())
        with self.assertLogs("spotipy.oauth2", level="DEBUG") as logs:
            oauth.refresh_access_token("REFRESH-XYZ")
        joined = "\n".join(logs.output)
        for bit in SECRET_BITS:
            self.assertNotIn(bit, joined)
