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


class ReviewFollowUpTest(unittest.TestCase):
    """Cases from the independent review of the clean-up warnings."""

    def test_get_access_token_warning_points_at_the_caller(self):
        manager = managers()[1]
        _, _, caught = v3_warnings(manager.get_access_token)
        v3 = [w for w in caught if w.category is SpotipyV3Warning]
        self.assertEqual(v3[0].filename, __file__)

    def test_warns_only_once_per_process(self):
        manager = managers()[1]
        saved = set(_deprecation._warned_keys)
        _deprecation._warned_keys.clear()
        self.addCleanup(_deprecation._warned_keys.update, saved)
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            manager.get_access_token()
            manager.get_access_token()
        self.assertEqual(len([w for w in caught if w.category is SpotipyV3Warning]), 1)

    def test_positional_as_dict(self):
        oauth, creds = managers()[1], managers()[0]
        result, msgs, _ = v3_warnings(oauth.get_access_token, None, True)
        self.assertEqual(result["access_token"], "A")
        self.assertIn("as_dict=True", msgs[0])
        result, msgs, _ = v3_warnings(creds.get_access_token, False)
        self.assertEqual((result, msgs), ("A", []))

    def test_subclass_calling_super_through_spotify_is_quiet(self):
        class MyOAuth(SpotifyOAuth):
            def get_access_token(self, code=None, as_dict=True, check_cache=True):
                return super().get_access_token(code, as_dict, check_cache)

        manager = MyOAuth("id", "secret", REDIRECT, cache_handler=MemoryCacheHandler(dict(TOKEN)))
        sp = spotipy.Spotify(auth_manager=manager)
        headers, msgs, _ = v3_warnings(sp._auth_headers)
        self.assertEqual(headers, {"Authorization": "Bearer A"})
        self.assertEqual(msgs, [])

    def test_legacy_manager_without_as_dict(self):
        class Legacy:
            def get_access_token(self):
                return "L"

        sp = spotipy.Spotify(auth_manager=Legacy())
        headers, msgs, _ = v3_warnings(sp._auth_headers)
        self.assertEqual(headers, {"Authorization": "Bearer L"})
        self.assertEqual(msgs, [])

    def test_pkce_through_spotify_is_quiet(self):
        pkce = SpotifyPKCE("id", REDIRECT, cache_handler=MemoryCacheHandler(dict(TOKEN)))
        headers, msgs, _ = v3_warnings(spotipy.Spotify(auth_manager=pkce)._auth_headers)
        self.assertEqual(headers, {"Authorization": "Bearer A"})
        self.assertEqual(msgs, [])

    def test_prompt_for_user_token_has_no_dict_warning(self):
        with mock.patch.object(SpotifyOAuth, "validate_token", return_value=None), \
                mock.patch.object(SpotifyOAuth, "get_auth_response", return_value="CODE"), \
                mock.patch.object(SpotifyOAuth, "_token_info", return_value=dict(TOKEN)):
            token, msgs, _ = v3_warnings(spotipy.util.prompt_for_user_token, "u", "scope",
                                         client_id="id", client_secret="s",
                                         redirect_uri=REDIRECT)
        self.assertEqual(token, "A")
        self.assertFalse([m for m in msgs if "get_token_info" in m], msgs)

    def test_current_user_uses_an_overridden_me(self):
        class MySpotify(spotipy.Spotify):
            def me(self):
                return {"id": "overridden"}

        result, msgs, _ = v3_warnings(MySpotify(auth="T").current_user)
        self.assertEqual(result, {"id": "overridden"})
        self.assertEqual(msgs, [])

    def test_exception_code_setter_pickle_and_copy_are_quiet(self):
        import copy
        import pickle

        def roundtrips():
            error = SpotifyException(404, -1, "nf")
            error.code = 7
            return (pickle.loads(pickle.dumps(error))._code, copy.copy(error)._code,
                    copy.deepcopy(error)._code, str(error))

        result, msgs, _ = v3_warnings(roundtrips)
        self.assertEqual(result[:3], (7, 7, 7))
        self.assertIn("code: 7", result[3])
        self.assertEqual(msgs, [])

    def test_rate_limit_error_code_warns(self):
        _, msgs, _ = v3_warnings(getattr, SpotifyRateLimitError(retry_after=5), "code")
        self.assertEqual(len(msgs), 1)
        self.assertIn("`http_status`", msgs[0])

    def test_current_user_uses_a_mocked_me(self):
        sp = spotipy.Spotify(auth="T")
        with mock.patch.object(sp, "me", return_value={"id": "instance-mock"}):
            self.assertEqual(sp.current_user(), {"id": "instance-mock"})
        with mock.patch.object(spotipy.Spotify, "me", return_value={"id": "class-mock"}):
            self.assertEqual(sp.current_user(), {"id": "class-mock"})

    def test_current_user_uses_a_class_patch_of_me_with_autospec_or_new(self):
        sp = spotipy.Spotify(auth="T")
        with mock.patch.object(spotipy.Spotify, "me", autospec=True,
                               return_value={"id": "autospec"}):
            self.assertEqual(sp.current_user(), {"id": "autospec"})
        with mock.patch.object(spotipy.Spotify, "me", new=lambda self: {"id": "new"}):
            self.assertEqual(sp.current_user(), {"id": "new"})

    def test_user_playlist_tracks_uses_an_overridden_playlist_tracks(self):
        class MySpotify(spotipy.Spotify):
            def playlist_tracks(self, playlist_id, **kwargs):
                return {"from": "override", "id": playlist_id}

        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            result = MySpotify(auth="T").user_playlist_tracks(playlist_id="P")
        self.assertEqual(result, {"from": "override", "id": "P"})

    def test_pkce_uses_an_overridden_handshake(self):
        class FixedVerifier(SpotifyPKCE):
            def get_pkce_handshake_parameters(self):
                self.code_verifier = "v" * 43
                self.code_challenge = "fixed-challenge"

        auth = FixedVerifier(client_id="C", redirect_uri=REDIRECT,
                             cache_handler=MemoryCacheHandler())
        _, msgs, _ = v3_warnings(auth.get_authorize_url)
        self.assertIn("code_challenge=fixed-challenge", auth.get_authorize_url())
        self.assertEqual(auth.code_verifier, "v" * 43)
        self.assertEqual(msgs, [])  # the override doesn't call the removed method

    def test_pkce_without_override_does_not_warn(self):
        auth = SpotifyPKCE(client_id="C", redirect_uri=REDIRECT,
                           cache_handler=MemoryCacheHandler())
        url, msgs, _ = v3_warnings(auth.get_authorize_url)
        self.assertIn("code_challenge=", url)
        self.assertEqual(msgs, [])
