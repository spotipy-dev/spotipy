import os
import tempfile
import unittest
import warnings

from spotipy.cache_handler import MemoryCacheHandler
from spotipy.oauth2 import SpotifyClientCredentials, SpotifyOAuth, SpotifyPKCE


def all_warnings(func, *args, **kwargs):
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        func(*args, **kwargs)
    return caught


TOKEN = {"access_token": "A", "token_type": "Bearer", "expires_in": 3600,
         "expires_at": 9999999999, "refresh_token": "R", "scope": None}


class StaleWarningsRemovedTest(unittest.TestCase):

    def test_get_token_info_and_as_dict_false_do_not_warn(self):
        # 3.0: get_access_token() returns the string; get_token_info() the dict.
        manager = SpotifyOAuth("id", "secret", "http://127.0.0.1:8080",
                               cache_handler=MemoryCacheHandler(dict(TOKEN)))
        self.assertEqual(all_warnings(manager.get_token_info), [])
        self.assertEqual(all_warnings(manager.get_access_token, as_dict=False), [])
        self.assertEqual(manager.get_token_info()["access_token"], "A")
        creds = SpotifyClientCredentials("id", "secret",
                                         cache_handler=MemoryCacheHandler(dict(TOKEN)))
        self.assertEqual(all_warnings(creds.get_token_info), [])
        self.assertEqual(creds.get_token_info()["access_token"], "A")

    def test_cache_path_and_username_no_longer_warn(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, ".cache")
            self.assertEqual(all_warnings(SpotifyOAuth, "id", "secret", "REDIR",
                                          cache_path=path, username="u"), [])
            self.assertEqual(all_warnings(SpotifyPKCE, "id", "REDIR",
                                          cache_path=path, username="u"), [])
