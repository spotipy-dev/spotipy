"""2.27 parts of D75, D78 and D79: behaviour that 3.0 keeps or tidies."""

import unittest
import warnings
from unittest import mock

from spotipy import (MemoryCacheHandler, Spotify, SpotifyOAuth, SpotifyPKCE,
                     _deprecation)

LOOPBACK = "http://127.0.0.1:8080/callback"
VALID = {"access_token": "A", "refresh_token": "R", "expires_at": 9999999999,
         "expires_in": 3600, "scope": "", "token_type": "Bearer"}
EXPIRED = dict(VALID, expires_at=1)


class LoginFalseTest(unittest.TestCase):
    """get_token_info(login=False): "am I logged in?" without opening a browser."""

    def managers(self, token):
        return (SpotifyOAuth("i", "s", LOOPBACK, cache_handler=MemoryCacheHandler(token)),
                SpotifyPKCE("i", LOOPBACK, cache_handler=MemoryCacheHandler(token)))

    def test_no_token_returns_none_without_a_login(self):
        logins = {SpotifyOAuth: "get_auth_response", SpotifyPKCE: "_get_auth_response"}
        for manager in self.managers(None):
            with self.subTest(type(manager).__name__), \
                    mock.patch.object(type(manager), logins[type(manager)]) as login, \
                    mock.patch.object(manager._session, "post") as post:
                self.assertIsNone(manager.get_token_info(login=False))
                login.assert_not_called()
                post.assert_not_called()

    def test_valid_token_is_returned(self):
        for manager in self.managers(dict(VALID)):
            with self.subTest(type(manager).__name__):
                self.assertEqual(manager.get_token_info(login=False)["access_token"], "A")

    def test_expired_token_is_refreshed_silently(self):
        for manager in self.managers(dict(EXPIRED)):
            with self.subTest(type(manager).__name__), mock.patch.object(
                    type(manager), "refresh_access_token",
                    return_value=dict(VALID, access_token="NEW")) as refresh:
                self.assertEqual(manager.get_token_info(login=False)["access_token"], "NEW")
                refresh.assert_called_once_with("R")

    def test_internal_calls_do_not_warn_about_validate_token(self):
        manager = SpotifyOAuth("i", "s", LOOPBACK, cache_handler=MemoryCacheHandler(VALID))
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            manager.get_access_token(as_dict=False)
            manager.get_token_info(login=False)

    def test_a_validate_token_override_is_still_used(self):
        class Mine(SpotifyOAuth):
            def validate_token(self, token_info):
                return dict(VALID, access_token="MINE")
        manager = Mine("i", "s", LOOPBACK, cache_handler=MemoryCacheHandler(VALID))
        self.assertEqual(manager.get_token_info(login=False)["access_token"], "MINE")


class CommaListTest(unittest.TestCase):
    """additional_types takes a string or a list everywhere (D79-2)."""

    def setUp(self):
        self.sp = Spotify(auth="T")
        patcher = mock.patch.object(Spotify, "_internal_call", return_value={})
        self.call = patcher.start()
        self.addCleanup(patcher.stop)
        _deprecation._warned_keys.clear()

    def sent(self):
        return self.call.call_args[0][3]["additional_types"]

    def test_string_and_list(self):
        P = "37i9dQZF1DXcBWIGoYBM5M"
        calls = {
            "playlist": lambda v: self.sp.playlist(P, additional_types=v),
            "playlist_items": lambda v: self.sp.playlist_items(P, additional_types=v),
            "current_playback": lambda v: self.sp.current_playback(additional_types=v),
            "currently_playing": lambda v: self.sp.currently_playing(additional_types=v),
        }
        for name, call in calls.items():
            for value, expected in (("track", "track"), (["track", "episode"], "track,episode"),
                                    (("episode",), "episode")):
                with self.subTest(name, value=value):
                    call(value)
                    self.assertEqual(self.sent(), expected)


if __name__ == "__main__":
    unittest.main()
