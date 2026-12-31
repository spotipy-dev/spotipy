import contextlib
import io
import json
import os
import tempfile
import unittest
import unittest.mock as mock
import urllib.parse as urllibparse

from spotipy import (SpotifyImplicitGrant, SpotifyOAuth, SpotifyPKCE,
                     SpotipyV3Warning)
from spotipy.cache_handler import MemoryCacheHandler
from spotipy.oauth2 import (SpotifyClientCredentials, SpotifyOauthError,
                            SpotifyStateError)

patch = mock.patch
DEFAULT = mock.DEFAULT


def _make_fake_token(expires_at, expires_in, scope):
    return dict(
        expires_at=expires_at,
        expires_in=expires_in,
        scope=scope,
        token_type="Bearer",
        refresh_token="REFRESH",
        access_token="ACCESS")


def _fake_file():
    return mock.Mock(spec_set=io.FileIO)


def _token_file(token):
    fi = _fake_file()
    fi.read.return_value = token
    return fi


def _make_oauth(*args, **kwargs):
    return SpotifyOAuth("CLID", "CLISEC", "REDIR", "STATE", *args, **kwargs)


def _make_implicitgrantauth(*args, **kwargs):
    return SpotifyImplicitGrant("CLID", "REDIR", "STATE", *args, **kwargs)


def _make_pkceauth(*args, **kwargs):
    return SpotifyPKCE("CLID", "REDIR", "STATE", *args, **kwargs)


class _TmpCache:
    """Real cache files in a temp dir instead of mocking ``open``."""

    def setUp(self):
        super().setUp()
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = os.path.join(tmp.name, ".cache-username")

    def write_cache(self, token):
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(token, f)
        os.chmod(self.path, 0o600)

    def read_cache(self):
        with open(self.path, encoding="utf-8") as f:
            return json.load(f)


class OAuthCacheTest(_TmpCache, unittest.TestCase):

    @patch.multiple(SpotifyOAuth,
                    is_token_expired=DEFAULT, refresh_access_token=DEFAULT)
    def test_gets_from_cache_path(self, is_token_expired, refresh_access_token):
        """Test that the token is retrieved from the cache path."""
        scope = "playlist-modify-private"
        tok = _make_fake_token(1, 1, scope)
        self.write_cache(tok)
        is_token_expired.return_value = False

        spot = _make_oauth(scope, self.path)
        cached_tok = spot.validate_token(spot.cache_handler.get_cached_token())
        with self.assertWarns(SpotipyV3Warning):
            cached_tok_legacy = spot.get_cached_token()

        self.assertEqual(cached_tok, tok)
        self.assertIsNotNone(cached_tok_legacy)
        self.assertEqual(refresh_access_token.call_count, 0)

    @patch.multiple(SpotifyOAuth,
                    is_token_expired=DEFAULT, refresh_access_token=DEFAULT)
    def test_expired_token_refreshes(self, is_token_expired, refresh_access_token):
        """Test that an expired token is refreshed."""
        scope = "playlist-modify-private"
        expired_tok = _make_fake_token(0, None, scope)
        fresh_tok = _make_fake_token(1, 1, scope)
        self.write_cache(expired_tok)
        refresh_access_token.return_value = fresh_tok

        spot = _make_oauth(scope, self.path)
        spot.validate_token(spot.cache_handler.get_cached_token())

        is_token_expired.assert_called_with(expired_tok)
        refresh_access_token.assert_called_with(expired_tok['refresh_token'])

    @patch.multiple(SpotifyOAuth,
                    is_token_expired=DEFAULT, refresh_access_token=DEFAULT)
    def test_badly_scoped_token_bails(self, is_token_expired, refresh_access_token):
        tok = _make_fake_token(1, 1, "playlist-modify-public")
        self.write_cache(tok)
        is_token_expired.return_value = False

        spot = _make_oauth("playlist-modify-private", self.path)
        cached_tok = spot.validate_token(spot.cache_handler.get_cached_token())

        self.assertIsNone(cached_tok)
        self.assertEqual(refresh_access_token.call_count, 0)

    def _refresh(self, scope, response_scope):
        response = dict(access_token="NEW", token_type="Bearer", expires_in=3600)
        response.update(response_scope)
        spot = _make_oauth(scope, cache_handler=MemoryCacheHandler())
        spot._session = mock.Mock()
        spot._session.post.return_value.json.return_value = response
        return spot.refresh_access_token("REFRESH")

    def test_refresh_keeps_granted_scopes(self):
        """A refresh by an app that needs fewer scopes must not hide the others."""
        granted = "playlist-modify-private user-library-read"
        token = self._refresh("user-library-read", {"scope": granted})

        other_app = _make_oauth("playlist-modify-private", cache_handler=MemoryCacheHandler())
        self.assertEqual(other_app.validate_token(token), token)

    def test_refresh_without_reported_scope(self):
        token = self._refresh("user-library-read", {})
        self.assertEqual(token["scope"], "user-library-read")

    def test_saves_to_cache_path(self):
        """Test that the token is saved to the cache path."""
        tok = _make_fake_token(1, 1, "playlist-modify-private")
        spot = SpotifyOAuth("CLID", "CLISEC", "REDIR", "STATE",
                            "playlist-modify-private", self.path)
        spot.cache_handler.save_token_to_cache(tok)
        self.assertEqual(self.read_cache(), tok)

    def test_saves_to_cache_path_legacy(self):
        tok = _make_fake_token(1, 1, "playlist-modify-private")
        spot = SpotifyOAuth("CLID", "CLISEC", "REDIR", "STATE",
                            "playlist-modify-private", self.path)
        with self.assertWarns(SpotipyV3Warning):
            spot._save_token_info(tok)
        self.assertEqual(self.read_cache(), tok)

    def test_cache_handler(self):
        scope = "playlist-modify-private"
        tok = _make_fake_token(1, 1, scope)

        spot = _make_oauth(scope, cache_handler=MemoryCacheHandler())
        spot.cache_handler.save_token_to_cache(tok)
        cached_tok = spot.cache_handler.get_cached_token()

        self.assertEqual(tok, cached_tok)


class TestSpotifyOAuthGetAuthorizeUrl(unittest.TestCase):

    def test_get_authorize_url_doesnt_pass_state_by_default(self):
        oauth = SpotifyOAuth("CLID", "CLISEC", "REDIR")

        url = oauth.get_authorize_url()

        parsed_url = urllibparse.urlparse(url)
        parsed_qs = urllibparse.parse_qs(parsed_url.query)
        self.assertNotIn('state', parsed_qs)

    def test_get_authorize_url_passes_state_from_constructor(self):
        state = "STATE"
        oauth = SpotifyOAuth("CLID", "CLISEC", "REDIR", state)

        url = oauth.get_authorize_url()

        parsed_url = urllibparse.urlparse(url)
        parsed_qs = urllibparse.parse_qs(parsed_url.query)
        self.assertEqual(parsed_qs['state'][0], state)

    def test_get_authorize_url_passes_state_from_func_call(self):
        state = "STATE"
        oauth = SpotifyOAuth("CLID", "CLISEC", "REDIR", "NOT STATE")

        url = oauth.get_authorize_url(state=state)

        parsed_url = urllibparse.urlparse(url)
        parsed_qs = urllibparse.parse_qs(parsed_url.query)
        self.assertEqual(parsed_qs['state'][0], state)

    def test_get_authorize_url_does_not_show_dialog_by_default(self):
        oauth = SpotifyOAuth("CLID", "CLISEC", "REDIR")

        url = oauth.get_authorize_url()

        parsed_url = urllibparse.urlparse(url)
        parsed_qs = urllibparse.parse_qs(parsed_url.query)
        self.assertNotIn('show_dialog', parsed_qs)

    def test_get_authorize_url_shows_dialog_when_requested(self):
        oauth = SpotifyOAuth("CLID", "CLISEC", "REDIR", show_dialog=True)

        url = oauth.get_authorize_url()

        parsed_url = urllibparse.urlparse(url)
        parsed_qs = urllibparse.parse_qs(parsed_url.query)
        self.assertTrue(parsed_qs['show_dialog'])


class TestSpotifyOAuthGetAuthResponseInteractive(unittest.TestCase):

    def setUp(self):
        # The login prints the redirect URI to stderr; keep it out of the output.
        redirect = contextlib.redirect_stderr(io.StringIO())
        redirect.__enter__()
        self.addCleanup(redirect.__exit__, None, None, None)

    @patch('spotipy.oauth2.secrets.token_urlsafe', return_value="generated")
    @patch('spotipy.oauth2.webbrowser')
    @patch(
        'spotipy.oauth2.SpotifyOAuth._get_user_input',
        return_value="redir.io?code=abcde&state=generated"
    )
    def test_get_auth_response_without_state(self, get_user_input_mock, webbrowser_mock,
                                             token_mock):
        # No state given: spotipy generates one for its own login and checks it.
        oauth = SpotifyOAuth("CLID", "CLISEC", "redir.io")
        code = oauth.get_auth_response()
        self.assertEqual(code, "abcde")
        self.assertIn("state=generated", webbrowser_mock.open.call_args[0][0])
        self.assertIsNone(oauth.state)

    @patch('spotipy.oauth2.webbrowser')
    @patch(
        'spotipy.oauth2.SpotifyOAuth._get_user_input',
        return_value="redir.io?code=abcde&state=wxyz"
    )
    def test_get_auth_response_with_consistent_state(self, webbrowser_mock, get_user_input_mock):
        oauth = SpotifyOAuth("CLID", "CLISEC", "redir.io", state='wxyz')
        code = oauth.get_auth_response()
        self.assertEqual(code, "abcde")

    @patch('spotipy.oauth2.webbrowser')
    @patch(
        'spotipy.oauth2.SpotifyOAuth._get_user_input',
        return_value="redir.io?code=abcde&state=someotherstate"
    )
    def test_get_auth_response_with_inconsistent_state(self, webbrowser_mock, get_user_input_mock):
        oauth = SpotifyOAuth("CLID", "CLISEC", "redir.io", state='wxyz')

        with self.assertRaises(SpotifyStateError):
            oauth.get_auth_response()


class TestPastedRedirectStateCompat(unittest.TestCase):
    """A pasted redirect URL without a state still works in 2.x, with a warning."""

    def setUp(self):
        redirect = contextlib.redirect_stderr(io.StringIO())
        redirect.__enter__()
        self.addCleanup(redirect.__exit__, None, None, None)

    def _login(self, auth_class, pasted, **kwargs):
        if auth_class is SpotifyOAuth:
            auth = auth_class("CLID", "CLISEC", "redir.io", **kwargs)
            login = auth.get_auth_response
        else:
            auth = auth_class("CLID", "redir.io", **kwargs)
            login = auth._get_auth_response
        with patch('spotipy.oauth2.webbrowser'), \
                patch.object(auth_class, "_get_user_input", return_value=pasted):
            return login(open_browser=False)

    def test_missing_state_is_accepted_with_a_warning(self):
        for auth_class in (SpotifyOAuth, SpotifyPKCE):
            with self.subTest(auth_class=auth_class.__name__):
                with self.assertWarns(SpotipyV3Warning) as warned:
                    code = self._login(auth_class, "redir.io?code=abcde")
                self.assertEqual(code, "abcde")
                self.assertIn("no `state`", str(warned.warning))

    def test_wrong_state_still_raises(self):
        for auth_class in (SpotifyOAuth, SpotifyPKCE):
            with self.subTest(auth_class=auth_class.__name__):
                with self.assertRaises(SpotifyStateError):
                    self._login(auth_class, "redir.io?code=abcde&state=forged")

    def test_missing_state_raises_when_caller_set_one(self):
        # 2.26 behaviour: an explicit state= must come back.
        for auth_class in (SpotifyOAuth, SpotifyPKCE):
            with self.subTest(auth_class=auth_class.__name__):
                with self.assertRaises(SpotifyStateError):
                    self._login(auth_class, "redir.io?code=abcde", state="wxyz")


class TestSpotifyClientCredentials(unittest.TestCase):

    def test_spotify_client_credentials_get_access_token(self):
        oauth = SpotifyClientCredentials(client_id='ID', client_secret='SECRET')
        with self.assertRaises(SpotifyOauthError) as error:
            oauth.get_access_token(check_cache=False)
        self.assertEqual(error.exception.error, 'invalid_client')


class ImplicitGrantCacheTest(_TmpCache, unittest.TestCase):

    @patch.object(SpotifyImplicitGrant, "is_token_expired", DEFAULT)
    def test_gets_from_cache_path(self, is_token_expired):
        scope = "playlist-modify-private"
        tok = _make_fake_token(1, 1, scope)
        self.write_cache(tok)
        is_token_expired.return_value = False

        with self.assertWarns(SpotipyV3Warning):
            spot = _make_implicitgrantauth(scope, self.path)
        self.assertEqual(spot.cache_handler.get_cached_token(), tok)
        with self.assertWarns(SpotipyV3Warning):
            self.assertIsNotNone(spot.get_cached_token())

    @patch.object(SpotifyImplicitGrant, "is_token_expired", DEFAULT)
    def test_expired_token_returns_none(self, is_token_expired):
        """Test that an expired token returns None."""
        scope = "playlist-modify-private"
        expired_tok = _make_fake_token(0, None, scope)
        self.write_cache(expired_tok)

        with self.assertWarns(SpotipyV3Warning):
            spot = _make_implicitgrantauth(scope, self.path)
        cached_tok = spot.validate_token(spot.cache_handler.get_cached_token())

        is_token_expired.assert_called_with(expired_tok)
        self.assertIsNone(cached_tok)

    @patch.object(SpotifyImplicitGrant, "is_token_expired", DEFAULT)
    def test_badly_scoped_token_bails(self, is_token_expired):
        self.write_cache(_make_fake_token(1, 1, "playlist-modify-public"))
        is_token_expired.return_value = False

        with self.assertWarns(SpotipyV3Warning):
            spot = _make_implicitgrantauth("playlist-modify-private", self.path)
        self.assertIsNone(spot.validate_token(spot.cache_handler.get_cached_token()))

    def test_saves_to_cache_path(self):
        tok = _make_fake_token(1, 1, "playlist-modify-private")
        with self.assertWarns(SpotipyV3Warning):
            spot = SpotifyImplicitGrant("CLID", "REDIR", "STATE",
                                        "playlist-modify-private", self.path)
        spot.cache_handler.save_token_to_cache(tok)
        self.assertEqual(self.read_cache(), tok)

    def test_saves_to_cache_path_legacy(self):
        tok = _make_fake_token(1, 1, "playlist-modify-private")
        with self.assertWarns(SpotipyV3Warning):
            spot = SpotifyImplicitGrant("CLID", "REDIR", "STATE",
                                        "playlist-modify-private", self.path)
        with self.assertWarns(SpotipyV3Warning):
            spot._save_token_info(tok)
        self.assertEqual(self.read_cache(), tok)


class TestSpotifyImplicitGrant(unittest.TestCase):

    def test_get_authorize_url_doesnt_pass_state_by_default(self):
        with self.assertWarns(SpotipyV3Warning):
            auth = SpotifyImplicitGrant("CLID", "REDIR")

        url = auth.get_authorize_url()

        parsed_url = urllibparse.urlparse(url)
        parsed_qs = urllibparse.parse_qs(parsed_url.query)
        self.assertNotIn('state', parsed_qs)

    def test_get_authorize_url_passes_state_from_constructor(self):
        state = "STATE"
        with self.assertWarns(SpotipyV3Warning):
            auth = SpotifyImplicitGrant("CLID", "REDIR", state)

        url = auth.get_authorize_url()

        parsed_url = urllibparse.urlparse(url)
        parsed_qs = urllibparse.parse_qs(parsed_url.query)
        self.assertEqual(parsed_qs['state'][0], state)

    def test_get_authorize_url_passes_state_from_func_call(self):
        state = "STATE"
        with self.assertWarns(SpotipyV3Warning):
            auth = SpotifyImplicitGrant("CLID", "REDIR", "NOT STATE")

        url = auth.get_authorize_url(state=state)

        parsed_url = urllibparse.urlparse(url)
        parsed_qs = urllibparse.parse_qs(parsed_url.query)
        self.assertEqual(parsed_qs['state'][0], state)

    def test_get_authorize_url_does_not_show_dialog_by_default(self):
        with self.assertWarns(SpotipyV3Warning):
            auth = SpotifyImplicitGrant("CLID", "REDIR")

        url = auth.get_authorize_url()

        parsed_url = urllibparse.urlparse(url)
        parsed_qs = urllibparse.parse_qs(parsed_url.query)
        self.assertNotIn('show_dialog', parsed_qs)

    def test_get_authorize_url_shows_dialog_when_requested(self):
        with self.assertWarns(SpotipyV3Warning):
            auth = SpotifyImplicitGrant("CLID", "REDIR", show_dialog=True)

        url = auth.get_authorize_url()

        parsed_url = urllibparse.urlparse(url)
        parsed_qs = urllibparse.parse_qs(parsed_url.query)
        self.assertTrue(parsed_qs['show_dialog'])


class SpotifyPKCECacheTest(_TmpCache, unittest.TestCase):
    def test_cached_token_without_scope(self):
        token = _make_fake_token(1, 3600, None)
        del token["scope"]
        cache = MemoryCacheHandler(token)
        auth = _make_pkceauth(cache_handler=cache)
        with patch.object(auth, "is_token_expired", return_value=False):
            self.assertEqual(auth.validate_token(cache.get_cached_token()), token)

        scoped = _make_pkceauth(scope="playlist-read-private")
        self.assertIsNone(scoped.validate_token(token))

    @patch.multiple(SpotifyPKCE,
                    is_token_expired=DEFAULT, refresh_access_token=DEFAULT)
    def test_gets_from_cache_path(self, is_token_expired, refresh_access_token):
        scope = "playlist-modify-private"
        tok = _make_fake_token(1, 1, scope)
        self.write_cache(tok)
        is_token_expired.return_value = False

        spot = _make_pkceauth(scope, self.path)
        self.assertEqual(spot.cache_handler.get_cached_token(), tok)
        with self.assertWarns(SpotipyV3Warning):
            self.assertIsNotNone(spot.get_cached_token())
        self.assertEqual(refresh_access_token.call_count, 0)

    @patch.multiple(SpotifyPKCE,
                    is_token_expired=DEFAULT, refresh_access_token=DEFAULT)
    def test_expired_token_refreshes(self, is_token_expired, refresh_access_token):
        scope = "playlist-modify-private"
        expired_tok = _make_fake_token(0, None, scope)
        self.write_cache(expired_tok)
        refresh_access_token.return_value = _make_fake_token(1, 1, scope)

        spot = _make_pkceauth(scope, self.path)
        spot.validate_token(spot.cache_handler.get_cached_token())

        is_token_expired.assert_called_with(expired_tok)
        refresh_access_token.assert_called_with(expired_tok['refresh_token'])

    @patch.multiple(SpotifyPKCE,
                    is_token_expired=DEFAULT, refresh_access_token=DEFAULT)
    def test_badly_scoped_token_bails(self, is_token_expired, refresh_access_token):
        self.write_cache(_make_fake_token(1, 1, "playlist-modify-public"))
        is_token_expired.return_value = False

        spot = _make_pkceauth("playlist-modify-private", self.path)
        self.assertIsNone(spot.validate_token(spot.cache_handler.get_cached_token()))
        self.assertEqual(refresh_access_token.call_count, 0)

    def test_saves_to_cache_path(self):
        tok = _make_fake_token(1, 1, "playlist-modify-private")
        spot = SpotifyPKCE("CLID", "REDIR", "STATE", "playlist-modify-private", self.path)
        spot.cache_handler.save_token_to_cache(tok)
        self.assertEqual(self.read_cache(), tok)

    def test_saves_to_cache_path_legacy(self):
        tok = _make_fake_token(1, 1, "playlist-modify-private")
        spot = SpotifyPKCE("CLID", "REDIR", "STATE", "playlist-modify-private", self.path)
        with self.assertWarns(SpotipyV3Warning):
            spot._save_token_info(tok)
        self.assertEqual(self.read_cache(), tok)


class TestSpotifyPKCE(unittest.TestCase):

    def test_generate_code_verifier_for_pkce(self):
        auth = SpotifyPKCE("CLID", "REDIR")
        auth.get_pkce_handshake_parameters()
        self.assertTrue(auth.code_verifier)

    def test_generate_code_challenge_for_pkce(self):
        auth = SpotifyPKCE("CLID", "REDIR")
        auth.get_pkce_handshake_parameters()
        self.assertTrue(auth.code_challenge)

    def test_code_verifier_and_code_challenge_are_correct(self):
        import base64
        import hashlib
        auth = SpotifyPKCE("CLID", "REDIR")
        auth.get_pkce_handshake_parameters()
        self.assertEqual(auth.code_challenge,
                         base64.urlsafe_b64encode(
                             hashlib.sha256(auth.code_verifier.encode('utf-8'))
                             .digest())
                         .decode('utf-8')
                         .replace('=', ''))

    def test_get_authorize_url_doesnt_pass_state_by_default(self):
        auth = SpotifyPKCE("CLID", "REDIR")

        url = auth.get_authorize_url()

        parsed_url = urllibparse.urlparse(url)
        parsed_qs = urllibparse.parse_qs(parsed_url.query)
        self.assertNotIn('state', parsed_qs)

    def test_get_authorize_url_passes_state_from_constructor(self):
        state = "STATE"
        auth = SpotifyPKCE("CLID", "REDIR", state)

        url = auth.get_authorize_url()

        parsed_url = urllibparse.urlparse(url)
        parsed_qs = urllibparse.parse_qs(parsed_url.query)
        self.assertEqual(parsed_qs['state'][0], state)

    def test_get_authorize_url_passes_state_from_func_call(self):
        state = "STATE"
        auth = SpotifyPKCE("CLID", "REDIR")

        url = auth.get_authorize_url(state=state)

        parsed_url = urllibparse.urlparse(url)
        parsed_qs = urllibparse.parse_qs(parsed_url.query)
        self.assertEqual(parsed_qs['state'][0], state)
