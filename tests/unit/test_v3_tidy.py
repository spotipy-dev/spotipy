"""Tokens and list parameters: what 2.27 adds or fixes ahead of 3.0."""

import json
import unittest
import warnings
from unittest import mock

import requests

from spotipy import (MemoryCacheHandler, Spotify, SpotifyOAuth,
                     SpotifyOauthError, SpotifyPKCE, _deprecation, util)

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

    def test_reading_the_token_does_not_warn(self):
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
    """additional_types takes a string or a list everywhere."""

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

    def test_include_groups_and_search_type(self):
        for value in ("album,single", ["album", "single"], ("album", "single")):
            with self.subTest(value=value):
                self.sp.artist_albums("06HL4z0CvFAxyc27GXpf02", include_groups=value)
                self.assertEqual(self.call.call_args[0][3]["include_groups"], "album,single")
                self.sp.search("q", type=value)
                self.assertEqual(self.call.call_args[0][3]["type"], "album,single")

    def test_search_markets_type_list(self):
        self.call.return_value = {"tracks": {"items": []}, "albums": {"items": []}}
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            self.sp.search_markets("q", type=["track", "album"], markets=["GB"])
        self.assertEqual(self.call.call_args[0][3]["type"], "track,album")

    def test_saved_items_accepts_a_generator(self):
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            self.sp.current_user_saved_items(u for u in ["spotify:track:a", "spotify:track:b"])
        self.assertEqual(self.call.call_args[0][3]["uris"], "spotify:track:a,spotify:track:b")

    def test_deprecated_add_methods_take_tracks_and_episodes(self):
        for name in ("user_playlist_add_tracks", "user_playlist_add_episodes"):
            for uri in ("spotify:track:a", "spotify:episode:a"):
                with self.subTest(name, uri=uri), \
                        warnings.catch_warnings(record=True) as caught:
                    warnings.simplefilter("always")
                    getattr(self.sp, name)("u", "37i9dQZF1DXcBWIGoYBM5M", [uri])
                    self.assertEqual(len(caught), 1, [str(w.message) for w in caught])


def _response(status, body):
    response = requests.Response()
    response.status_code = status
    response._content = json.dumps(body).encode()
    return response


class CodeAndRevokedTokenTest(unittest.TestCase):

    def managers(self, token):
        return (SpotifyOAuth("i", "s", LOOPBACK, cache_handler=MemoryCacheHandler(token)),
                SpotifyPKCE("i", LOOPBACK, cache_handler=MemoryCacheHandler(token)))

    def test_an_empty_code_does_not_start_a_login(self):
        logins = {SpotifyOAuth: "get_auth_response", SpotifyPKCE: "_get_auth_response"}
        for manager in self.managers(None):
            with self.subTest(type(manager).__name__), \
                    mock.patch.object(type(manager), logins[type(manager)]) as login:
                self.assertIsNone(manager.get_token_info(code="", login=False))
                login.assert_not_called()

    def test_an_ignored_code_warns(self):
        for manager in self.managers(dict(VALID)):
            for call in (manager.get_token_info,
                         lambda code, m=manager: m.get_access_token(code)):
                with self.subTest(type(manager).__name__), \
                        warnings.catch_warnings(record=True) as caught:
                    warnings.simplefilter("always")
                    call("CODE")
                    messages = [str(w.message) for w in caught if "ignored" in str(w.message)]
                    self.assertEqual(len(messages), 1)
                    self.assertIn("check_cache=False", messages[0])

    def test_check_cache_false_exchanges_the_code_without_a_warning(self):
        body = {"access_token": "B", "refresh_token": "R", "expires_in": 3600, "scope": ""}
        for manager in self.managers(dict(VALID)):
            with self.subTest(type(manager).__name__), warnings.catch_warnings(), \
                    mock.patch.object(manager._session, "post",
                                      return_value=_response(200, body)) as post:
                warnings.simplefilter("error")
                token_info = manager.get_token_info("CODE", check_cache=False)
                self.assertEqual(token_info["access_token"], "B")
                self.assertEqual(post.call_args[1]["data"]["code"], "CODE")

    def test_a_revoked_refresh_token_is_not_logged_in(self):
        for manager in self.managers(dict(EXPIRED)):
            with self.subTest(type(manager).__name__), mock.patch.object(
                    manager._session, "post",
                    return_value=_response(400, {"error": "invalid_grant"})):
                self.assertIsNone(manager.get_token_info(login=False))
                with self.assertRaises(SpotifyOauthError):
                    manager.get_token_info()

    def test_a_fresh_code_replaces_a_revoked_token(self):
        def post(url, data, **_):
            if data["grant_type"] == "refresh_token":
                return _response(400, {"error": "invalid_grant"})
            return _response(200, {"access_token": "NEW", "refresh_token": "R2",
                                   "expires_in": 3600, "scope": ""})
        for login in (True, False):
            for manager in self.managers(dict(EXPIRED)):
                with self.subTest(type(manager).__name__, login=login), \
                        mock.patch.object(manager._session, "post", side_effect=post):
                    token_info = manager.get_token_info("CODE", login=login)
                    self.assertEqual(token_info["access_token"], "NEW")
                    self.assertEqual(manager.cache_handler.get_cached_token(), token_info)

    def test_other_refresh_errors_still_raise(self):
        for manager in self.managers(dict(EXPIRED)):
            for outcome, expected in (
                    ({"return_value": _response(400, {"error": "invalid_client"})},
                     SpotifyOauthError),
                    ({"side_effect": requests.ConnectionError()}, requests.ConnectionError)):
                with self.subTest(type(manager).__name__, expected=expected), \
                        mock.patch.object(manager._session, "post", **outcome), \
                        self.assertRaises(expected):
                    manager.get_token_info(login=False)

    def test_prompt_for_user_token_with_a_manager_of_ones_own(self):
        class Mine:
            cache_handler = MemoryCacheHandler(dict(VALID))

            def validate_token(self, token_info):
                return token_info
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            self.assertEqual(util.prompt_for_user_token(oauth_manager=Mine()), "A")


if __name__ == "__main__":
    unittest.main()
