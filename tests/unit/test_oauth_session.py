import unittest
import unittest.mock as mock

import requests

from spotipy.cache_handler import MemoryCacheHandler
from spotipy.oauth2 import SpotifyClientCredentials, SpotifyOAuth, SpotifyPKCE


def _session():
    # spec= makes isinstance(session, requests.Session) true; spotipy
    # silently replaces any other object with a real session.
    session = mock.Mock(spec=requests.Session)
    response = mock.Mock()
    response.raise_for_status.return_value = None
    response.json.return_value = {"access_token": "A", "expires_in": 3600,
                                  "token_type": "Bearer", "scope": "",
                                  "refresh_token": "R"}
    session.post.return_value = response
    return session


class VerifyNotOverriddenTest(unittest.TestCase):

    def assert_no_verify(self, session):
        self.assertTrue(session.post.called)
        self.assertNotIn("verify", session.post.call_args.kwargs)

    def test_client_credentials(self):
        s = _session()
        SpotifyClientCredentials("id", "secret", requests_session=s,
                                 cache_handler=MemoryCacheHandler()
                                 ).get_access_token(as_dict=False)
        self.assert_no_verify(s)

    def test_oauth_code_exchange(self):
        s = _session()
        SpotifyOAuth("id", "secret", "http://127.0.0.1:8080", requests_session=s,
                     cache_handler=MemoryCacheHandler()
                     ).get_access_token(code="c", as_dict=True, check_cache=False)
        self.assert_no_verify(s)

    def test_pkce_code_exchange(self):
        s = _session()
        pkce = SpotifyPKCE("id", "http://127.0.0.1:8080", requests_session=s,
                           cache_handler=MemoryCacheHandler())
        pkce.code_verifier = "verifier"
        pkce.get_access_token(code="c", check_cache=False)
        self.assert_no_verify(s)
