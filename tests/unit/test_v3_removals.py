"""3.0 removals replayed from the old v3 branch (c8e0458, Peter Schorn), and
what the 3.0 plan keeps from 2.x (D2, D2b, D22-7, D24)."""

import inspect
import unittest

import spotipy
from spotipy import Spotify, _deprecation, util
from spotipy.cache_handler import MemoryCacheHandler
from spotipy.oauth2 import SpotifyClientCredentials, SpotifyOAuth, SpotifyPKCE

TOKEN = {"access_token": "A", "token_type": "Bearer", "expires_in": 3600,
         "expires_at": 9999999999, "refresh_token": "R", "scope": None}
REDIRECT = "http://127.0.0.1:8080/callback"

REMOVED_METHODS = [
    "playlist_tracks",
    "user_playlist",
    "user_playlist_tracks",
    "user_playlist_change_details",
    "user_playlist_unfollow",
    "user_playlist_add_tracks",
    "user_playlist_add_episodes",
    "user_playlist_replace_tracks",
    "user_playlist_reorder_tracks",
    "user_playlist_remove_all_occurrences_of_tracks",
    "user_playlist_remove_specific_occurrences_of_tracks",
    "user_playlist_follow_playlist",
    "user_playlist_is_following",
]


class RemovedTest(unittest.TestCase):

    def test_alias_methods_are_gone(self):
        for name in REMOVED_METHODS:
            with self.subTest(name):
                self.assertFalse(hasattr(Spotify, name))

    def test_manager_keywords_are_gone(self):
        creds = SpotifyClientCredentials("i", "s", cache_handler=MemoryCacheHandler())
        for keyword in ("client_credentials_manager", "oauth_manager"):
            with self.subTest(keyword):
                with self.assertRaises(TypeError) as ctx:
                    Spotify(**{keyword: creds})
                self.assertEqual(
                    str(ctx.exception),
                    f"`{keyword}=` was removed in spotipy 3.0; use `auth_manager=` "
                    f"instead. Migration guide: {_deprecation.MIGRATION_GUIDE_URL}")

    def test_manager_slots_passed_positionally_raise(self):
        # 2.26: Spotify(auth, requests_session, client_credentials_manager,
        # oauth_manager, auth_manager, proxies, ...). The removed slots stay in
        # place, so a 2.x positional call raises instead of shifting arguments.
        creds = SpotifyClientCredentials("i", "s", cache_handler=MemoryCacheHandler())
        for args, keyword in (((None, True, creds), "client_credentials_manager"),
                              ((None, True, None, creds), "oauth_manager"),
                              ((None, True, creds, None, creds), "client_credentials_manager")):
            with self.subTest(args=args):
                with self.assertRaises(TypeError) as ctx:
                    Spotify(*args)
                self.assertIn(f"`{keyword}=` was removed in spotipy 3.0", str(ctx.exception))

    def test_implicit_grant_is_gone(self):
        self.assertFalse(hasattr(spotipy, "SpotifyImplicitGrant"))
        self.assertFalse(hasattr(spotipy.oauth2, "SpotifyImplicitGrant"))
        self.assertNotIn("SpotifyImplicitGrant", spotipy.oauth2.__all__)

    def test_prompt_for_user_token_is_gone(self):
        self.assertFalse(hasattr(util, "prompt_for_user_token"))
        self.assertNotIn("prompt_for_user_token", util.__all__)

    def test_auth_manager_cache_shortcuts_are_gone(self):
        for cls in (SpotifyOAuth, SpotifyPKCE):
            for name in ("get_cached_token", "_save_token_info"):
                with self.subTest(cls=cls.__name__, method=name):
                    self.assertFalse(hasattr(cls, name))


class KeptTest(unittest.TestCase):

    def test_auth_keyword_and_set_auth(self):  # D2: auth= is not renamed
        sp = Spotify(auth="T")
        self.assertEqual(sp._auth_headers(), {"Authorization": "Bearer T"})
        sp.set_auth("U")
        self.assertEqual(sp._auth_headers(), {"Authorization": "Bearer U"})

    def test_auth_manager_stays_a_property(self):  # D2b
        self.assertIsInstance(inspect.getattr_static(Spotify, "auth_manager"), property)
        manager = SpotifyClientCredentials("i", "s", cache_handler=MemoryCacheHandler())
        self.assertIs(Spotify(auth_manager=manager).auth_manager, manager)

    def test_none_in_the_removed_slots_is_accepted(self):
        # 2.x code commonly passes None there, by keyword or positionally.
        manager = SpotifyClientCredentials("i", "s", cache_handler=MemoryCacheHandler())
        self.assertIsNone(Spotify(client_credentials_manager=None,
                                  oauth_manager=None).auth_manager)
        self.assertIs(Spotify(None, True, None, None, manager).auth_manager, manager)
        self.assertIs(Spotify(client_credentials_manager=None, oauth_manager=None,
                              auth_manager=manager).auth_manager, manager)

    def test_auth_manager_keyword(self):
        manager = SpotifyClientCredentials("i", "s", cache_handler=MemoryCacheHandler())
        self.assertIs(Spotify(auth_manager=manager).auth_manager, manager)

    def test_later_positional_arguments_do_not_shift(self):
        # The removed slots keep their 2.26 positions (3rd and 4th), so
        # auth_manager stays 5th and proxies 6th, ... for positional callers.
        manager = SpotifyClientCredentials("i", "s", cache_handler=MemoryCacheHandler())
        sp = Spotify(None, True, None, None, manager, {"https": "p"}, 7)
        self.assertIs(sp.auth_manager, manager)
        self.assertEqual(sp.proxies, {"https": "p"})
        self.assertEqual(sp.requests_timeout, 7)

    def test_as_dict_stays(self):  # D22-7
        manager = SpotifyOAuth("i", "s", REDIRECT, cache_handler=MemoryCacheHandler(dict(TOKEN)))
        self.assertEqual(manager.get_access_token(as_dict=True)["access_token"], "A")
        self.assertEqual(manager.get_access_token(as_dict=False), "A")
        creds = SpotifyClientCredentials("i", "s", cache_handler=MemoryCacheHandler(dict(TOKEN)))
        self.assertEqual(creds.get_access_token(as_dict=False), "A")

    def test_signatures_keep_their_order(self):  # positional callers keep working
        expected = {
            Spotify: ["auth", "requests_session", "client_credentials_manager",
                      "oauth_manager", "auth_manager", "proxies",
                      "requests_timeout", "status_forcelist", "retries", "status_retries",
                      "backoff_factor", "language", "max_retry_after"],
            SpotifyClientCredentials: ["client_id", "client_secret", "proxies",
                                       "requests_session", "requests_timeout",
                                       "cache_handler"],
            SpotifyOAuth: ["client_id", "client_secret", "redirect_uri", "state", "scope",
                           "cache_path", "username", "proxies", "show_dialog",
                           "requests_session", "requests_timeout", "open_browser",
                           "cache_handler", "auth_timeout"],
            SpotifyPKCE: ["client_id", "redirect_uri", "state", "scope", "cache_path",
                          "username", "proxies", "requests_timeout", "requests_session",
                          "open_browser", "cache_handler", "auth_timeout"],
        }
        for cls, names in expected.items():
            with self.subTest(cls.__name__):
                self.assertEqual(list(inspect.signature(cls.__init__).parameters)[1:], names)

    def test_cache_path_and_username_stay(self):  # D24
        for manager in (SpotifyOAuth("i", "s", REDIRECT, cache_path="/tmp/x"),
                        SpotifyPKCE("i", REDIRECT, cache_path="/tmp/x")):
            with self.subTest(type(manager).__name__):
                self.assertEqual(manager.cache_handler.cache_path, "/tmp/x")
        self.assertEqual(SpotifyOAuth("i", "s", REDIRECT, username="bob")
                         .cache_handler.cache_path, ".cache-bob")


if __name__ == "__main__":
    unittest.main()
