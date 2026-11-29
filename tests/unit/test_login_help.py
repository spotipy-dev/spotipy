import os
import unittest
import unittest.mock as mock

from spotipy.cache_handler import MemoryCacheHandler
from spotipy.exceptions import SpotifyOauthError
from spotipy.oauth2 import (DEFAULT_REDIRECT_URI, SpotifyImplicitGrant,
                            SpotifyOAuth, SpotifyPKCE)


def _oauth(**kwargs):
    return SpotifyOAuth("id", "secret", cache_handler=MemoryCacheHandler(), **kwargs)


def _pkce(**kwargs):
    return SpotifyPKCE("id", cache_handler=MemoryCacheHandler(), **kwargs)


class DefaultRedirectUriTest(unittest.TestCase):

    def setUp(self):
        env = mock.patch.dict(os.environ)
        env.start()
        self.addCleanup(env.stop)
        os.environ.pop("SPOTIPY_REDIRECT_URI", None)

    def test_default_when_nothing_is_set(self):
        self.assertEqual(DEFAULT_REDIRECT_URI, "http://127.0.0.1:8080/callback")
        for make in (_oauth, _pkce):
            self.assertEqual(make().redirect_uri, DEFAULT_REDIRECT_URI)

    def test_env_var_still_wins(self):
        os.environ["SPOTIPY_REDIRECT_URI"] = "http://127.0.0.1:9090/cb"
        for make in (_oauth, _pkce):
            self.assertEqual(make().redirect_uri, "http://127.0.0.1:9090/cb")

    def test_argument_still_wins(self):
        os.environ["SPOTIPY_REDIRECT_URI"] = "http://127.0.0.1:9090/cb"
        for make in (_oauth, _pkce):
            self.assertEqual(make(redirect_uri="https://example.com/cb").redirect_uri,
                             "https://example.com/cb")

    def test_implicit_grant_still_requires_one(self):
        with self.assertRaises(SpotifyOauthError):
            SpotifyImplicitGrant("id", cache_handler=MemoryCacheHandler())
