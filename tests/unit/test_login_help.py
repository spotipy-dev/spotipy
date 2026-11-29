import errno
import inspect
import io
import os
import socket
import time
import unittest
import unittest.mock as mock
import warnings
import webbrowser

from spotipy import SpotipyV3Warning
from spotipy.cache_handler import MemoryCacheHandler
from spotipy.exceptions import SpotifyOauthError
from spotipy.oauth2 import (DEFAULT_REDIRECT_URI, RequestHandler,
                            SpotifyImplicitGrant, SpotifyOAuth, SpotifyPKCE)


def _oauth(**kwargs):
    return SpotifyOAuth("id", "secret", cache_handler=MemoryCacheHandler(), **kwargs)


def _pkce(**kwargs):
    return SpotifyPKCE("id", cache_handler=MemoryCacheHandler(), **kwargs)


class DefaultRedirectUriTest(unittest.TestCase):

    def setUp(self):
        env = mock.patch.dict(os.environ)
        env.start()
        self.addCleanup(env.stop)
        os.environ.pop("SPOTIPY_REDIRECT_URI", None)

    def test_default_when_nothing_is_set(self):
        self.assertEqual(DEFAULT_REDIRECT_URI, "http://127.0.0.1:8080/callback")
        for make in (_oauth, _pkce):
            self.assertEqual(make().redirect_uri, DEFAULT_REDIRECT_URI)

    def test_env_var_still_wins(self):
        os.environ["SPOTIPY_REDIRECT_URI"] = "http://127.0.0.1:9090/cb"
        for make in (_oauth, _pkce):
            self.assertEqual(make().redirect_uri, "http://127.0.0.1:9090/cb")

    def test_argument_still_wins(self):
        os.environ["SPOTIPY_REDIRECT_URI"] = "http://127.0.0.1:9090/cb"
        for make in (_oauth, _pkce):
            self.assertEqual(make(redirect_uri="https://example.com/cb").redirect_uri,
                             "https://example.com/cb")

    def test_empty_env_var_is_not_replaced_by_the_default(self):
        os.environ["SPOTIPY_REDIRECT_URI"] = ""
        for make in (_oauth, _pkce):
            with self.subTest(make.__name__):
                self.assertEqual(make().redirect_uri, "")  # 2.26: kept as is

    def test_implicit_grant_still_requires_one(self):
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            with self.assertRaises(SpotifyOauthError):
                SpotifyImplicitGrant("id", cache_handler=MemoryCacheHandler())
        self.assertTrue([w for w in caught if issubclass(w.category, SpotipyV3Warning)])


REDIRECT = "http://127.0.0.1:8080/callback"


class ScriptedServer:
    """Fake local callback server. Each handle_request() pops one outcome.

    An outcome is None (a poll that timed out, or a favicon request), a code
    string, or an exception (Spotify redirected with ?error=...).
    """

    def __init__(self, outcomes, state="S", delay=0.0):
        self.outcomes = list(outcomes)
        self.state, self.delay = state, delay
        self.auth_code = self.error = self.timeout = None
        self.polls = 0
        self.closed = False

    def handle_request(self):
        self.polls += 1
        time.sleep(self.delay)
        outcome = self.outcomes.pop(0) if self.outcomes else None
        if isinstance(outcome, Exception):
            self.error = outcome
        elif outcome is not None:
            self.auth_code = outcome

    def server_close(self):
        self.closed = True


class LocalLoginTest(unittest.TestCase):

    def run_login(self, manager, server):
        stderr = io.StringIO()
        order = []
        with mock.patch("spotipy.oauth2.start_local_http_server", return_value=server), \
                mock.patch("spotipy.oauth2.sys.stderr", stderr), \
                mock.patch.object(type(manager), "_open_auth_url",
                                  side_effect=lambda state=None: order.append(
                                      stderr.getvalue())):
            try:
                return manager._get_auth_response_local_server(8080), stderr.getvalue(), order
            finally:
                self.assertTrue(server.closed)

    def managers(self, **kwargs):
        return [SpotifyOAuth("id", "secret", REDIRECT, state="S",
                             cache_handler=MemoryCacheHandler(), **kwargs),
                SpotifyPKCE("id", REDIRECT, state="S",
                            cache_handler=MemoryCacheHandler(), **kwargs)]

    def test_keeps_polling_every_second_until_a_code_arrives(self):
        for manager in self.managers():
            with self.subTest(type(manager).__name__):
                server = ScriptedServer([None] * 50 + ["CODE"])
                code, _, _ = self.run_login(manager, server)
                self.assertEqual(code, "CODE")
                self.assertEqual(server.polls, 51)  # auth_timeout=None: never gives up
                self.assertEqual(server.timeout, 1.0)  # lets Ctrl+C through on Windows

    def test_stops_on_an_error_redirect(self):
        for manager in self.managers():
            with self.subTest(type(manager).__name__):
                server = ScriptedServer([None, SpotifyOauthError("access_denied")])
                with self.assertRaises(SpotifyOauthError) as raised:
                    self.run_login(manager, server)
                self.assertIn("access_denied", str(raised.exception))
                self.assertEqual(server.polls, 2)

    def test_auth_timeout_raises_naming_the_causes(self):
        for manager in self.managers(auth_timeout=0.05):
            with self.subTest(type(manager).__name__):
                server = ScriptedServer([], delay=0.02)
                with self.assertRaises(SpotifyOauthError) as raised:
                    self.run_login(manager, server)
                message = str(raised.exception)
                for part in ("client_id", REDIRECT, "registered", "auth_timeout="):
                    self.assertIn(part, message)

    def test_prints_redirect_uri_before_opening_the_browser(self):
        for manager in self.managers():
            with self.subTest(type(manager).__name__):
                _, stderr, order = self.run_login(manager, ScriptedServer(["CODE"]))
                before_browser = order[0]
                self.assertIn(REDIRECT, before_browser)
                self.assertIn("Spotify dashboard > your app > Settings > Redirect URIs",
                              before_browser)
                self.assertIn("Waiting for authentication in your browser... If nothing "
                              "happens, check your client_id and that "
                              f"{REDIRECT} is registered for your app.", stderr)

    def test_paste_flow_prints_redirect_uri_before_the_url(self):
        manager = SpotifyOAuth("id", "secret", REDIRECT, state="S", open_browser=False,
                               cache_handler=MemoryCacheHandler())
        stderr = io.StringIO()
        seen = []
        with mock.patch("spotipy.oauth2.sys.stderr", stderr), \
                mock.patch.object(SpotifyOAuth, "_get_user_input",
                                  side_effect=lambda prompt: seen.append(stderr.getvalue())
                                  or f"{REDIRECT}?code=CODE&state=S"):
            self.assertEqual(manager.get_auth_response(open_browser=False), "CODE")
        self.assertIn("Redirect URIs", seen[0])

    def test_port_in_use_names_the_fix(self):
        busy = OSError(errno.EADDRINUSE, "Address already in use")
        for manager in self.managers():
            with self.subTest(type(manager).__name__):
                with mock.patch("spotipy.oauth2.start_local_http_server", side_effect=busy):
                    with self.assertRaises(OSError) as raised:
                        manager._get_auth_response_local_server(8080)
                self.assertEqual(raised.exception.errno, errno.EADDRINUSE)
                message = str(raised.exception)
                self.assertIn("Port 8080 is already in use", message)
                self.assertIn("Pass redirect_uri= with a free port", message)
                self.assertIn("Redirect URIs", message)

    @unittest.skipIf(os.name == "nt", "Windows SO_REUSEADDR lets a second bind succeed")
    def test_port_in_use_with_a_real_socket(self):
        blocker = socket.socket()
        self.addCleanup(blocker.close)
        blocker.bind(("127.0.0.1", 0))
        blocker.listen(1)
        port = blocker.getsockname()[1]
        manager = SpotifyOAuth("id", "secret", f"http://127.0.0.1:{port}/callback",
                               cache_handler=MemoryCacheHandler())
        with self.assertRaises(OSError) as raised:
            manager._get_auth_response_local_server(port)
        self.assertIn("redirect_uri=", str(raised.exception))

    def test_port_in_use_never_suggests_a_port_above_65535(self):
        busy = OSError(errno.EADDRINUSE, "Address already in use")
        manager = SpotifyOAuth("id", "secret", "http://127.0.0.1:65535/callback",
                               cache_handler=MemoryCacheHandler())
        with mock.patch("spotipy.oauth2.start_local_http_server", side_effect=busy):
            with self.assertRaises(OSError) as raised:
                manager._get_auth_response_local_server(65535)
        message = str(raised.exception)
        self.assertNotIn("65536", message)
        self.assertIn("http://127.0.0.1:65534/callback", message)

    def test_port_in_use_hint_keeps_the_users_path(self):
        busy = OSError(errno.EADDRINUSE, "Address already in use")
        manager = SpotifyOAuth("id", "secret", "http://127.0.0.1:9090/spotify/done",
                               cache_handler=MemoryCacheHandler())
        with mock.patch("spotipy.oauth2.start_local_http_server", side_effect=busy):
            with self.assertRaises(OSError) as raised:
                manager._get_auth_response_local_server(9090)
        self.assertIn("http://127.0.0.1:9091/spotify/done)", str(raised.exception))

    def test_request_handler_has_a_socket_timeout(self):
        # a silent pre-connect must not block the 1 s polling loop
        self.assertEqual(RequestHandler.timeout, 5)

    def test_ctrl_c_closes_the_server(self):
        class Interrupted(ScriptedServer):
            def handle_request(self):
                raise KeyboardInterrupt

        for manager in self.managers():
            with self.subTest(type(manager).__name__):
                server = Interrupted([])
                with self.assertRaises(KeyboardInterrupt):
                    self.run_login(manager, server)  # run_login asserts server.closed

    def test_implicit_grant_log_lines_mask_the_state(self):
        with self.assertWarns(SpotipyV3Warning):
            manager = SpotifyImplicitGrant("id", "http://127.0.0.1:8080/callback",
                                           state="SECRETSTATE",
                                           cache_handler=MemoryCacheHandler())
        for opener in (mock.Mock(), mock.Mock(side_effect=webbrowser.Error)):
            with mock.patch("spotipy.oauth2.webbrowser.open", opener), \
                    self.assertLogs("spotipy.oauth2", level="INFO") as logs:
                manager._open_auth_url("SECRETSTATE")
            self.assertNotIn("SECRETSTATE", "\n".join(logs.output))

    def test_other_os_errors_are_unchanged(self):
        denied = OSError(errno.EACCES, "Permission denied")
        manager = self.managers()[0]
        with mock.patch("spotipy.oauth2.start_local_http_server", side_effect=denied):
            with self.assertRaises(OSError) as raised:
                manager._get_auth_response_local_server(80)
        self.assertIs(raised.exception, denied)

    def test_auth_timeout_is_appended_last_and_defaults_to_none(self):
        for cls in (SpotifyOAuth, SpotifyPKCE):
            self.assertEqual(list(inspect.signature(cls.__init__).parameters)[-1],
                             "auth_timeout")
        for manager in self.managers():
            self.assertIsNone(manager.auth_timeout)
