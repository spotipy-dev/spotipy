"""2.27 warnings for the 3.0 clean-ups accepted on 28 Dec 2026, and the new names."""
import unittest
import unittest.mock as mock
import warnings

import spotipy
from spotipy import (SpotifyClientCredentials, SpotifyException, SpotifyOAuth,
                     SpotifyOAuthError, SpotifyOauthError, SpotifyPKCE,
                     SpotifyRateLimitError, SpotifyStateError,
                     SpotipyV3Warning, _deprecation)
from spotipy.cache_handler import MemoryCacheHandler

TOKEN = {"access_token": "A", "token_type": "Bearer", "expires_in": 3600,
         "expires_at": 9999999999, "refresh_token": "R", "scope": None}
REDIRECT = "http://127.0.0.1:8080/callback"


def v3_warnings(func, *args, **kwargs):
    """Call ``func``; return (result, [SpotipyV3Warning messages]), warn_once keys reset."""
    saved = set(_deprecation._warned_keys)
    _deprecation._warned_keys.clear()
    try:
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            result = func(*args, **kwargs)
    finally:
        _deprecation._warned_keys.clear()
        _deprecation._warned_keys.update(saved)
    return result, [str(w.message) for w in caught if w.category is SpotipyV3Warning], caught


def managers():
    return [
        SpotifyClientCredentials("id", "secret", cache_handler=MemoryCacheHandler(dict(TOKEN))),
        SpotifyOAuth("id", "secret", REDIRECT, cache_handler=MemoryCacheHandler(dict(TOKEN))),
    ]


class GetAccessTokenTest(unittest.TestCase):

    def test_default_returns_the_dict_and_warns(self):
        for manager in managers():
            with self.subTest(type(manager).__name__):
                result, msgs, _ = v3_warnings(manager.get_access_token)
                self.assertEqual(result["access_token"], "A")
                self.assertEqual(len(msgs), 1)
                self.assertIn("get_token_info()", msgs[0])
                self.assertIn("token string in spotipy 3.0", msgs[0])

    def test_as_dict_true_warns(self):
        for manager in managers():
            with self.subTest(type(manager).__name__):
                result, msgs, _ = v3_warnings(manager.get_access_token, as_dict=True)
                self.assertEqual(result["access_token"], "A")
                self.assertEqual(len(msgs), 1)
                self.assertIn("as_dict=True", msgs[0])

    def test_as_dict_false_returns_the_string_quietly(self):
        for manager in managers():
            with self.subTest(type(manager).__name__):
                result, msgs, _ = v3_warnings(manager.get_access_token, as_dict=False)
                self.assertEqual(result, "A")
                self.assertEqual(msgs, [])

    def test_get_token_info_returns_the_dict_quietly(self):
        for manager in managers():
            with self.subTest(type(manager).__name__):
                result, msgs, _ = v3_warnings(manager.get_token_info)
                self.assertEqual(result, TOKEN)
                self.assertEqual(msgs, [])

    def test_pkce_get_token_info(self):
        pkce = SpotifyPKCE("id", REDIRECT, cache_handler=MemoryCacheHandler(dict(TOKEN)))
        result, msgs, _ = v3_warnings(pkce.get_token_info)
        self.assertEqual(result, TOKEN)
        self.assertEqual(pkce.get_access_token(), "A")
        self.assertEqual(msgs, [])

    def test_spotify_requests_do_not_warn(self):
        for manager in managers():
            with self.subTest(type(manager).__name__):
                sp = spotipy.Spotify(auth_manager=manager)
                with mock.patch.object(sp._session, "request") as request:
                    request.return_value.json.return_value = {}
                    request.return_value.status_code = 200
                    request.return_value.text = "{}"
                    _, msgs, _ = v3_warnings(sp.track, "4u7EnebtmKWzUH433cf5Qv")
                self.assertEqual(msgs, [])


class RemovedInV3Test(unittest.TestCase):

    def setUp(self):
        self.sp = spotipy.Spotify(auth="T")
        patcher = mock.patch.object(spotipy.Spotify, "_internal_call", return_value={"ok": 1})
        patcher.start()
        self.addCleanup(patcher.stop)

    def assert_one_warning_at_this_line(self, caught, name, replacement):
        v3 = [w for w in caught if w.category is SpotipyV3Warning]
        self.assertEqual(len(v3), 1, [str(w.message) for w in caught])
        self.assertIn(name, str(v3[0].message))
        self.assertIn(replacement, str(v3[0].message))
        self.assertEqual(v3[0].filename, __file__)

    def test_me(self):
        result, _, caught = v3_warnings(self.sp.me)
        self.assertEqual(result, {"ok": 1})
        self.assert_one_warning_at_this_line(caught, "`me()`", "`current_user()`")

    def test_current_user_does_not_warn(self):
        result, msgs, _ = v3_warnings(self.sp.current_user)
        self.assertEqual(result, {"ok": 1})
        self.assertEqual(msgs, [])

    def test_search_markets(self):
        empty = {"tracks": {"items": [], "total": 0, "next": None}}
        with mock.patch.object(spotipy.Spotify, "_internal_call", return_value=empty):
            _, _, caught = v3_warnings(self.sp.search_markets, "q", markets=["US"])
        self.assert_one_warning_at_this_line(caught, "`search_markets()`", "market=")

    def test_exception_code(self):
        error = SpotifyException(404, -1, "not found")
        _, _, caught = v3_warnings(getattr, error, "code")
        self.assert_one_warning_at_this_line(caught, "`SpotifyException.code`", "`http_status`")
        self.assertEqual(error._code, -1)

    def test_printing_an_exception_does_not_warn(self):
        for error in (SpotifyException(404, -1, "not found"),
                      SpotifyRateLimitError(retry_after=5)):
            with self.subTest(type(error).__name__):
                text, msgs, _ = v3_warnings(str, error)
                self.assertIn("code: -1", text)
                self.assertEqual(msgs, [])

    def test_pkce_handshake_parameters(self):
        pkce = SpotifyPKCE("id", REDIRECT, cache_handler=MemoryCacheHandler())
        result, _, caught = v3_warnings(pkce.get_pkce_handshake_parameters)
        self.assert_one_warning_at_this_line(caught, "`get_pkce_handshake_parameters()`",
                                             "spotipy builds the PKCE parameters itself")
        self.assertIsNotNone(pkce.code_verifier)

    def test_pkce_login_url_does_not_warn(self):
        pkce = SpotifyPKCE("id", REDIRECT, cache_handler=MemoryCacheHandler())
        url, msgs, _ = v3_warnings(pkce.get_authorize_url)
        self.assertIn("code_challenge=", url)
        self.assertEqual(msgs, [])


class OAuthErrorAliasTest(unittest.TestCase):

    def test_both_names_are_the_same_class(self):
        self.assertIs(SpotifyOAuthError, SpotifyOauthError)
        self.assertIs(spotipy.oauth2.SpotifyOAuthError, SpotifyOauthError)
        self.assertIs(spotipy.exceptions.SpotifyOAuthError, SpotifyOauthError)

    def test_new_name_catches_state_errors(self):
        with self.assertRaises(SpotifyOAuthError):
            raise SpotifyStateError("expected", "received")
