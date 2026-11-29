"""Subclasses that override get_authorize_url/_open_auth_url without ``state``.

2.26 called ``self.get_authorize_url()`` and ``self._open_auth_url()`` with no
argument, so such overrides worked. 2.27 keeps that path for them (no generated
state, no state check) and warns once per class that 3.0 passes ``state``.
"""

import io
import unittest
import unittest.mock as mock
import warnings

from spotipy import _deprecation
from spotipy.cache_handler import MemoryCacheHandler
from spotipy.exceptions import SpotifyStateError, SpotipyV3Warning
from spotipy.oauth2 import SpotifyOAuth, SpotifyPKCE

try:
    from test_oauth_state import (REDIRECT, FakeServer, _managers, _query,
                                  _session)
except ImportError:
    from .test_oauth_state import (REDIRECT, FakeServer, _managers, _query,
                                   _session)


def _legacy_classes():
    """Fresh classes per test, so the once-per-class warning fires each time."""

    class OAuthNoStateUrl(SpotifyOAuth):
        def get_authorize_url(self):
            return SpotifyOAuth.get_authorize_url(self)

    class PKCENoStateUrl(SpotifyPKCE):
        def get_authorize_url(self):
            return SpotifyPKCE.get_authorize_url(self)

    class OAuthNoStateOpen(SpotifyOAuth):
        def _open_auth_url(self):
            self.opened = self.get_authorize_url()

    class PKCENoStateOpen(SpotifyPKCE):
        def _open_auth_url(self):
            self.opened = self.get_authorize_url()

    return [OAuthNoStateUrl, PKCENoStateUrl, OAuthNoStateOpen, PKCENoStateOpen]


def _instance(cls, **kwargs):
    common = dict(requests_session=_session(), cache_handler=MemoryCacheHandler(), **kwargs)
    if issubclass(cls, SpotifyPKCE):
        return cls("id", REDIRECT, **common)
    return cls("id", "secret", REDIRECT, **common)


def _v3(caught):
    return [w for w in caught if issubclass(w.category, SpotipyV3Warning)]


class LegacyOverrideTest(unittest.TestCase):

    def setUp(self):
        stderr = mock.patch("spotipy.oauth2.sys.stderr", io.StringIO())
        stderr.start()
        self.addCleanup(stderr.stop)
        keys = set(_deprecation._warned_keys)
        self.addCleanup(lambda: _deprecation._warned_keys.intersection_update(keys))

    def test_paste_flow_runs_as_in_2_26_and_warns_once(self):
        for cls in _legacy_classes():
            with self.subTest(cls.__name__):
                manager = _instance(cls, open_browser=False)
                prompts = []

                def paste(prompt):
                    prompts.append(prompt)
                    return f"{REDIRECT}?code=CODE"

                with mock.patch.object(cls, "_get_user_input", side_effect=paste), \
                        warnings.catch_warnings(record=True) as caught:
                    warnings.simplefilter("always")
                    self.assertEqual(manager._get_auth_response_interactive(), "CODE")
                    self.assertEqual(manager._get_auth_response_interactive(), "CODE")
                url = prompts[0].split("Go to the following URL: ")[1].split("\n")[0]
                self.assertNotIn("state", _query(url))
                v3 = _v3(caught)
                self.assertEqual(len(v3), 1, [str(w.message) for w in caught])
                message = str(v3[0].message)
                self.assertIn(cls.__name__, message)
                self.assertIn("state", message)
                self.assertIn("spotipy 3.0", message)
                self.assertEqual(v3[0].filename, __file__)

    def test_paste_flow_with_browser_runs_as_in_2_26(self):
        for cls in _legacy_classes():
            with self.subTest(cls.__name__):
                manager = _instance(cls, open_browser=True)
                with mock.patch.object(cls, "_get_user_input",
                                       return_value=f"{REDIRECT}?code=CODE"), \
                        mock.patch("spotipy.oauth2.webbrowser.open") as browser, \
                        warnings.catch_warnings(record=True):
                    warnings.simplefilter("always")
                    self.assertEqual(
                        manager._get_auth_response_interactive(open_browser=True), "CODE")
                opened = browser.call_args[0][0] if browser.called else manager.opened
                self.assertNotIn("state", _query(opened))

    def test_local_server_flow_runs_as_in_2_26_and_warns_once(self):
        for cls in _legacy_classes():
            with self.subTest(cls.__name__):
                manager = _instance(cls)
                with mock.patch("spotipy.oauth2.start_local_http_server",
                                side_effect=lambda port: FakeServer(None)), \
                        mock.patch("spotipy.oauth2.webbrowser.open") as browser, \
                        warnings.catch_warnings(record=True) as caught:
                    warnings.simplefilter("always")
                    self.assertEqual(manager._get_auth_response_local_server(8080), "CODE")
                    self.assertEqual(manager._get_auth_response_local_server(8080), "CODE")
                opened = browser.call_args[0][0] if browser.called else manager.opened
                self.assertNotIn("state", _query(opened))
                self.assertEqual(len(_v3(caught)), 1, [str(w.message) for w in caught])

    def test_a_state_the_user_gave_is_still_checked_as_in_2_26(self):
        for cls in _legacy_classes():
            with self.subTest(cls.__name__):
                manager = _instance(cls, state="mine")
                with mock.patch("spotipy.oauth2.start_local_http_server",
                                return_value=FakeServer("forged")), \
                        mock.patch("spotipy.oauth2.webbrowser.open"), \
                        warnings.catch_warnings(record=True):
                    warnings.simplefilter("always")
                    with self.assertRaises(SpotifyStateError):
                        manager._get_auth_response_local_server(8080)


class NormalInstancesUnchangedTest(unittest.TestCase):

    def setUp(self):
        stderr = mock.patch("spotipy.oauth2.sys.stderr", io.StringIO())
        stderr.start()
        self.addCleanup(stderr.stop)

    def test_generated_state_is_still_sent_and_checked_without_a_warning(self):
        for manager in _managers():
            with self.subTest(type(manager).__name__):
                with mock.patch("spotipy.oauth2.secrets.token_urlsafe",
                                return_value="generated"), \
                        mock.patch("spotipy.oauth2.webbrowser.open") as browser, \
                        mock.patch("spotipy.oauth2.start_local_http_server",
                                   return_value=FakeServer("generated")), \
                        warnings.catch_warnings(record=True) as caught:
                    warnings.simplefilter("always")
                    self.assertEqual(manager._get_auth_response_local_server(8080), "CODE")
                self.assertEqual(_query(browser.call_args[0][0])["state"], "generated")
                self.assertEqual(_v3(caught), [])
                with mock.patch("spotipy.oauth2.webbrowser.open"), \
                        mock.patch("spotipy.oauth2.start_local_http_server",
                                   return_value=FakeServer(None)):
                    with self.assertRaises(SpotifyStateError):
                        manager._get_auth_response_local_server(8080)

    def test_overrides_that_accept_state_keep_the_generated_state(self):
        class WithState(SpotifyOAuth):
            def get_authorize_url(self, state=None):
                return SpotifyOAuth.get_authorize_url(self, state)

        manager = _instance(WithState)
        with mock.patch("spotipy.oauth2.webbrowser.open"), \
                mock.patch("spotipy.oauth2.start_local_http_server",
                           return_value=FakeServer(None)), \
                warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            with self.assertRaises(SpotifyStateError):
                manager._get_auth_response_local_server(8080)
        self.assertEqual(_v3(caught), [])


if __name__ == "__main__":
    unittest.main()
