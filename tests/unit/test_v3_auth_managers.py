import os
import tempfile
import unittest
import warnings

from spotipy import SpotipyV3Warning, util
from spotipy.cache_handler import MemoryCacheHandler
from spotipy.oauth2 import (SpotifyClientCredentials, SpotifyImplicitGrant,
                            SpotifyOAuth, SpotifyPKCE)


def v3_warnings(func, *args, **kwargs):
    """Call func and return the SpotipyV3Warnings it emitted."""
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        func(*args, **kwargs)
    return [w for w in caught if issubclass(w.category, SpotipyV3Warning)]


def all_warnings(func, *args, **kwargs):
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        func(*args, **kwargs)
    return caught


TOKEN = {"access_token": "A", "token_type": "Bearer", "expires_in": 3600,
         "expires_at": 9999999999, "refresh_token": "R", "scope": None}


class AuthManagerWarningsTest(unittest.TestCase):

    def managers(self):
        cache = MemoryCacheHandler(dict(TOKEN))
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", SpotipyV3Warning)  # SpotifyImplicitGrant(...)
            return [
                SpotifyOAuth("id", "secret", "http://127.0.0.1:8080", cache_handler=cache),
                SpotifyPKCE("id", "http://127.0.0.1:8080", cache_handler=cache),
                SpotifyImplicitGrant("id", "http://127.0.0.1:8080", cache_handler=cache),
            ]

    def test_get_cached_token_and_save_token_info_warn(self):
        for manager in self.managers():
            name = type(manager).__name__
            with self.subTest(name):
                caught = v3_warnings(manager.get_cached_token)
                self.assertEqual(len(caught), 1)
                # SpotifyImplicitGrant has no get_token_info().
                use = ("cache_handler.get_cached_token()" if name == "SpotifyImplicitGrant"
                       else "get_token_info(login=False)")
                self.assertIn(f"`{name}.get_cached_token()` is removed in spotipy 3.0; use "
                              f"`auth_manager.{use}`", str(caught[0].message))
                self.assertEqual(caught[0].filename, __file__)
                caught = v3_warnings(manager._save_token_info, dict(TOKEN))
                self.assertEqual(len(caught), 1)
                self.assertIn("cache_handler.save_token_to_cache(token_info)",
                              str(caught[0].message))

    def test_implicit_grant_warns_when_constructed(self):
        caught = v3_warnings(SpotifyImplicitGrant, "id", "http://127.0.0.1:8080",
                             cache_handler=MemoryCacheHandler())
        self.assertEqual(len(caught), 1)
        self.assertEqual(
            str(caught[0].message),
            "`SpotifyImplicitGrant` is removed in spotipy 3.0 (Spotify removed the "
            "implicit grant flow); use `SpotifyPKCE` instead.")
        self.assertEqual(caught[0].filename, __file__)

    def test_prompt_for_user_token_warns(self):
        manager = SpotifyOAuth("id", "secret", "http://127.0.0.1:8080",
                               cache_handler=MemoryCacheHandler(dict(TOKEN)))
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            token = util.prompt_for_user_token(oauth_manager=manager)
        self.assertEqual(token, "A")
        v3 = [w for w in caught if issubclass(w.category, SpotipyV3Warning)]
        self.assertEqual(len(v3), 1)
        self.assertIn("spotipy.Spotify(auth_manager=SpotifyOAuth(", str(v3[0].message))
        self.assertEqual(v3[0].filename, __file__)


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
