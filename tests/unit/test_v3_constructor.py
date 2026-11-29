import unittest
import warnings

from spotipy import Spotify, SpotipyV3Warning
from spotipy.cache_handler import MemoryCacheHandler
from spotipy.oauth2 import SpotifyClientCredentials


def v3_warnings(func, *args, **kwargs):
    """Call func and return the SpotipyV3Warnings it emitted."""
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        func(*args, **kwargs)
    return [w for w in caught if issubclass(w.category, SpotipyV3Warning)]


def _creds():
    return SpotifyClientCredentials("id", "secret", cache_handler=MemoryCacheHandler())


class ManagerKeywordsTest(unittest.TestCase):

    def test_client_credentials_manager_warns_and_still_works(self):
        creds = _creds()
        caught = v3_warnings(Spotify, client_credentials_manager=creds)
        self.assertEqual(len(caught), 1)
        self.assertIn("use Spotify(auth_manager=...) instead", str(caught[0].message))
        self.assertEqual(caught[0].filename, __file__)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", SpotipyV3Warning)
            self.assertIs(Spotify(client_credentials_manager=creds).auth_manager, creds)

    def test_oauth_manager_warns(self):
        caught = v3_warnings(Spotify, oauth_manager=_creds())
        self.assertEqual(len(caught), 1)
        self.assertIn("Spotify(oauth_manager=...)", str(caught[0].message))

    def test_auth_manager_does_not_warn(self):
        self.assertEqual(v3_warnings(Spotify, auth_manager=_creds()), [])
        self.assertEqual(v3_warnings(Spotify, auth="T"), [])
