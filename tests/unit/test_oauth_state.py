import io
import unittest
import unittest.mock as mock
import urllib.parse as urllibparse
import webbrowser

import requests

from spotipy.cache_handler import MemoryCacheHandler
from spotipy.exceptions import (SpotifyOauthError, SpotifyStateError,
                                SpotipyV3Warning)
from spotipy.oauth2 import SpotifyOAuth, SpotifyPKCE

REDIRECT = "http://127.0.0.1:8080/callback"


def _session():
    session = mock.Mock(spec=requests.Session)
    response = mock.Mock()
    response.raise_for_status.return_value = None
    response.json.side_effect = lambda: {"access_token": "A", "expires_in": 3600,
                                         "token_type": "Bearer", "scope": "",
                                         "refresh_token": "R"}
    session.post.return_value = response
    return session


def _managers(**kwargs):
    return [
        SpotifyOAuth("id", "secret", REDIRECT, requests_session=_session(),
                     cache_handler=MemoryCacheHandler(), **kwargs),
        SpotifyPKCE("id", REDIRECT, requests_session=_session(),
                    cache_handler=MemoryCacheHandler(), **kwargs),
    ]


def _query(url):
    return dict(urllibparse.parse_qsl(urllibparse.urlparse(url).query))


class FakeServer:
    """Stands in for the local callback server: one redirect, then done."""

    def __init__(self, state, code="CODE", error=None):
        self.state, self.code, self.error_ = state, code, error
        self.auth_code = self.error = None
        self.timeout = None

    def handle_request(self):
        self.auth_code, self.error = self.code, self.error_

    def server_close(self):
        pass


class QuietTestCase(unittest.TestCase):
    """Keeps the login hints spotipy prints to stderr out of the test output."""

    def setUp(self):
        stderr = mock.patch("spotipy.oauth2.sys.stderr", io.StringIO())
        stderr.start()
        self.addCleanup(stderr.stop)


class DefaultStateTest(QuietTestCase):

    def test_paste_flow_sends_a_random_state_and_accepts_it_back(self):
        for manager in _managers(open_browser=False):
            with self.subTest(type(manager).__name__):
                sent = []

                def paste(prompt):
                    url = prompt.split("Go to the following URL: ")[1].split("\n")[0]
                    sent.append(_query(url)["state"])
                    return f"{REDIRECT}?code=CODE&state={sent[0]}"

                with mock.patch.object(type(manager), "_get_user_input", side_effect=paste):
                    self.assertEqual(manager._get_auth_response_interactive(), "CODE")
                self.assertGreaterEqual(len(sent[0]), 16)
                self.assertIsNone(manager.state)  # web-app paths stay state-free

    def test_paste_flow_rejects_a_foreign_state(self):
        for manager in _managers(open_browser=False):
            with self.subTest(type(manager).__name__), \
                    mock.patch.object(type(manager), "_get_user_input",
                                      return_value=f"{REDIRECT}?code=CODE&state=forged"):
                with self.assertRaises(SpotifyStateError):
                    manager._get_auth_response_interactive()

    def test_paste_flow_accepts_a_missing_state_with_a_warning(self):
        # 2.26 accepted a pasted URL without a state; 2.27 keeps that, with a
        # warning, and 3.0 refuses it. A wrong state still raises (test above).
        for manager in _managers(open_browser=False):
            with self.subTest(type(manager).__name__), \
                    mock.patch.object(type(manager), "_get_user_input",
                                      return_value=f"{REDIRECT}?code=CODE"):
                with self.assertWarns(SpotipyV3Warning):
                    self.assertEqual(manager._get_auth_response_interactive(), "CODE")

    def test_each_login_gets_a_new_state(self):
        manager = _managers()[0]
        self.assertNotEqual(manager._login_state(), manager._login_state())

    def test_local_server_checks_the_generated_state(self):
        for manager in _managers():
            with self.subTest(type(manager).__name__):
                with mock.patch("spotipy.oauth2.secrets.token_urlsafe",
                                return_value="generated"), \
                        mock.patch.object(type(manager), "_open_auth_url") as open_url, \
                        mock.patch("spotipy.oauth2.start_local_http_server",
                                   return_value=FakeServer("generated")):
                    self.assertEqual(manager._get_auth_response_local_server(8080), "CODE")
                open_url.assert_called_once_with("generated")
                with mock.patch.object(type(manager), "_open_auth_url"), \
                        mock.patch("spotipy.oauth2.start_local_http_server",
                                   return_value=FakeServer("forged")):
                    with self.assertRaises(SpotifyStateError):
                        manager._get_auth_response_local_server(8080)

    def test_local_server_accepts_a_missing_state_with_a_warning(self):
        # 2.26 accepted a callback without a state (e.g. after the caller opened
        # their own get_authorize_url()); 2.27 keeps that with a warning.
        for manager in _managers():
            with self.subTest(type(manager).__name__), \
                    mock.patch.object(type(manager), "_open_auth_url"), \
                    mock.patch("spotipy.oauth2.start_local_http_server",
                               return_value=FakeServer(None)):
                with self.assertWarns(SpotipyV3Warning) as warned:
                    self.assertEqual(manager._get_auth_response_local_server(8080), "CODE")
                self.assertIn("login callback", str(warned.warning))

    def test_local_server_missing_state_raises_when_caller_set_one(self):
        for manager in _managers(state="wxyz"):
            with self.subTest(type(manager).__name__), \
                    mock.patch.object(type(manager), "_open_auth_url"), \
                    mock.patch("spotipy.oauth2.start_local_http_server",
                               return_value=FakeServer(None)):
                with self.assertRaises(SpotifyStateError):
                    manager._get_auth_response_local_server(8080)

    def test_local_server_reports_an_oauth_error_before_the_state_check(self):
        for manager in _managers():
            with self.subTest(type(manager).__name__), \
                    mock.patch.object(type(manager), "_open_auth_url"), \
                    mock.patch("spotipy.oauth2.start_local_http_server",
                               return_value=FakeServer(
                                   None, error=SpotifyOauthError("access_denied"))):
                with self.assertRaises(SpotifyOauthError) as raised:
                    manager._get_auth_response_local_server(8080)
                self.assertNotIsInstance(raised.exception, SpotifyStateError)
                self.assertIn("access_denied", str(raised.exception))

    def test_user_state_is_still_used_as_is(self):
        for manager in _managers(state="mine"):
            self.assertEqual(manager._login_state(), "mine")


class StateNotLoggedTest(QuietTestCase):
    """The live state is a CSRF token: log lines mask it, the paste prompt keeps it."""

    def test_the_printed_url_works_and_the_logs_mask_the_state(self):
        # webbrowser.open() returns False or raises when there is no browser.
        for effect in ({"return_value": True}, {"return_value": False},
                       {"side_effect": webbrowser.Error("no browser")}):
            for manager in _managers():
                with self.subTest(type(manager).__name__, effect=effect), \
                        mock.patch("spotipy.oauth2.sys.stderr", io.StringIO()) as stderr, \
                        mock.patch("spotipy.oauth2.webbrowser.open", **effect), \
                        self.assertLogs("spotipy.oauth2", "INFO") as logs:
                    manager._open_auth_url("live-state-123")
                    self.assertIn("state=live-state-123", stderr.getvalue())
                    text = "\n".join(logs.output)
                    self.assertNotIn("live-state-123", text)
                    self.assertIn("Opened" if effect.get("return_value")
                                  else "Couldn't open a browser", text)

    def test_browser_gets_the_full_url(self):
        for manager in _managers():
            with mock.patch("spotipy.oauth2.webbrowser.open") as browser_open:
                manager._open_auth_url("live-state-123")
            self.assertEqual(_query(browser_open.call_args.args[0])["state"],
                             "live-state-123")

    def test_paste_prompt_keeps_the_full_url(self):
        for manager in _managers(open_browser=False):
            with self.subTest(type(manager).__name__):
                prompts = []
                with mock.patch.object(type(manager), "_get_user_input",
                                       side_effect=lambda prompt: prompts.append(prompt)
                                       or f"{REDIRECT}?code=CODE&state=mine"), \
                        mock.patch.object(type(manager), "_login_state",
                                          return_value="mine"):
                    manager._get_auth_response_interactive()
                self.assertIn("state=mine", prompts[0])
                self.assertNotIn("<redacted>", prompts[0])


class WebAppsUnaffectedTest(unittest.TestCase):
    """Web apps build the authorize URL themselves and exchange the code."""

    def test_get_authorize_url_has_no_state_by_default(self):
        for manager in _managers():
            self.assertNotIn("state", _query(manager.get_authorize_url()))
            self.assertIsNone(manager.state)

    def test_get_access_token_with_code_does_not_check_state(self):
        for manager in _managers():
            with self.subTest(type(manager).__name__):
                if isinstance(manager, SpotifyPKCE):
                    manager.code_verifier = "verifier"
                    token = manager.get_access_token(code="CODE", check_cache=False)
                else:
                    token = manager.get_access_token(code="CODE", as_dict=False,
                                                     check_cache=False)
                self.assertEqual(token, "A")
                data = manager._session.post.call_args.kwargs["data"]
                self.assertEqual(data["code"], "CODE")
                self.assertNotIn("state", data)
