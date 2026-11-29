import unittest
import unittest.mock as mock
import urllib.parse as urllibparse

import requests

from spotipy.cache_handler import MemoryCacheHandler
from spotipy.exceptions import SpotifyStateError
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


class DefaultStateTest(unittest.TestCase):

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
            with mock.patch.object(type(manager), "_get_user_input",
                                   return_value=f"{REDIRECT}?code=CODE&state=forged"):
                with self.assertRaises(SpotifyStateError):
                    manager._get_auth_response_interactive()

    def test_paste_flow_rejects_a_missing_state(self):
        for manager in _managers(open_browser=False):
            with mock.patch.object(type(manager), "_get_user_input",
                                   return_value=f"{REDIRECT}?code=CODE"):
                with self.assertRaises(SpotifyStateError):
                    manager._get_auth_response_interactive()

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

    def test_user_state_is_still_used_as_is(self):
        for manager in _managers(state="mine"):
            self.assertEqual(manager._login_state(), "mine")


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
