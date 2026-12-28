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
from spotipy.oauth2 import (SpotifyImplicitGrant, SpotifyOAuth, SpotifyPKCE,
                            _ignores_login_state)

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
                # A wrong state raises (a missing one only warns, for 2.26 compatibility).
                with mock.patch("spotipy.oauth2.webbrowser.open"), \
                        mock.patch("spotipy.oauth2.start_local_http_server",
                                   return_value=FakeServer("forged")):
                    with self.assertRaises(SpotifyStateError):
                        manager._get_auth_response_local_server(8080)

    def test_overrides_that_accept_state_keep_the_generated_state(self):
        class WithState(SpotifyOAuth):
            def get_authorize_url(self, state=None):
                return SpotifyOAuth.get_authorize_url(self, state)

        manager = _instance(WithState)
        # The generated state is still checked: a wrong one raises.
        with mock.patch("spotipy.oauth2.webbrowser.open"), \
                mock.patch("spotipy.oauth2.start_local_http_server",
                           return_value=FakeServer("forged")), \
                warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            with self.assertRaises(SpotifyStateError):
                manager._get_auth_response_local_server(8080)
        self.assertEqual(_v3(caught), [])


class QuietWarningsTestCase(unittest.TestCase):

    def setUp(self):
        stderr = mock.patch("spotipy.oauth2.sys.stderr", io.StringIO())
        stderr.start()
        self.addCleanup(stderr.stop)
        keys = set(_deprecation._warned_keys)
        self.addCleanup(lambda: _deprecation._warned_keys.intersection_update(keys))
        caught = warnings.catch_warnings(record=True)
        self.caught = caught.__enter__()
        self.addCleanup(caught.__exit__, None, None, None)
        warnings.simplefilter("always")


class PatchedInstanceTest(QuietWarningsTestCase):
    """N1: a method patched on one instance doesn't decide for its whole class."""

    def _local_server_url(self, manager):
        with mock.patch("spotipy.oauth2.secrets.token_urlsafe", return_value="generated"), \
                mock.patch("spotipy.oauth2.webbrowser.open") as browser, \
                mock.patch("spotipy.oauth2.start_local_http_server",
                           return_value=FakeServer("generated")):
            self.assertEqual(manager._get_auth_response_local_server(8080), "CODE")
        return browser.call_args[0][0]

    def _paste_with_patched_url(self, manager):
        manager.get_authorize_url = lambda: "https://example.com/patched"
        with mock.patch.object(type(manager), "_get_user_input",
                               return_value=f"{REDIRECT}?code=CODE") as paste:
            self.assertEqual(manager._get_auth_response_interactive(), "CODE")
        self.assertIn("https://example.com/patched", paste.call_args[0][0])
        self.assertTrue(_ignores_login_state(manager))

    def test_patched_instance_first_leaves_later_instances_alone(self):
        for base in (SpotifyOAuth, SpotifyPKCE):
            with self.subTest(base.__name__):
                cls = type("Plain", (base,), {})
                self._paste_with_patched_url(_instance(cls, open_browser=False))
                later = _instance(cls)
                self.assertFalse(_ignores_login_state(later))
                self.assertEqual(_query(self._local_server_url(later))["state"], "generated")

    def test_normal_instance_first_leaves_the_patched_one_on_the_2_26_login(self):
        for base in (SpotifyOAuth, SpotifyPKCE):
            with self.subTest(base.__name__):
                cls = type("Plain", (base,), {})
                first = _instance(cls)
                self.assertEqual(_query(self._local_server_url(first))["state"], "generated")
                self._paste_with_patched_url(_instance(cls, open_browser=False))
                self.assertFalse(_ignores_login_state(first))


class RequiredStateParameterTest(QuietWarningsTestCase):
    """N2: 2.26 passed ``None`` to these overrides; they must not lose it."""

    def test_implicit_grant_get_auth_response_without_state(self):
        class Implicit(SpotifyImplicitGrant):
            def get_authorize_url(self, state):
                self.seen = state
                return SpotifyImplicitGrant.get_authorize_url(self, state)

        manager = Implicit("id", REDIRECT, cache_handler=MemoryCacheHandler())
        fragment = "#access_token=T&token_type=Bearer&expires_in=3600"
        with mock.patch("spotipy.oauth2.webbrowser.open"), \
                mock.patch.object(SpotifyImplicitGrant, "_get_user_input",
                                  return_value=REDIRECT + fragment):
            token = manager.get_auth_response()
        self.assertEqual(token["access_token"], "T")
        self.assertIsNone(manager.seen)

    def test_direct_open_auth_url_without_state(self):
        def implicit(cls):
            return cls("id", REDIRECT, cache_handler=MemoryCacheHandler())

        def named_state(self, state):
            self.seen = state
            return "https://example.com/authorize"

        def other_name(self, s):
            self.seen = s
            return "https://example.com/authorize"

        for base, make in ((SpotifyImplicitGrant, implicit), (SpotifyPKCE, _instance)):
            for method in (named_state, other_name):
                with self.subTest(base.__name__, override=method.__name__):
                    cls = type("Required", (base,), {"get_authorize_url": method})
                    manager = make(cls)
                    with mock.patch("spotipy.oauth2.webbrowser.open") as browser:
                        manager._open_auth_url()
                    self.assertIsNone(manager.seen)
                    browser.assert_called_once_with("https://example.com/authorize")


class OtherParameterTest(QuietWarningsTestCase):
    """N4: a ``state`` never lands in another parameter, such as ``show_dialog``."""

    def _classes(self):
        classes = []
        for base in (SpotifyOAuth, SpotifyPKCE):
            def only_show_dialog(self, show_dialog=False, _base=base):
                self.seen = show_dialog
                return _base.get_authorize_url(self)

            def show_dialog_then_state(self, show_dialog=False, state=None, _base=base):
                self.seen = show_dialog
                return _base.get_authorize_url(self, state)

            classes.append((type("OnlyShowDialog", (base,),
                                 {"get_authorize_url": only_show_dialog}), False))
            classes.append((type("ShowDialogThenState", (base,),
                                 {"get_authorize_url": show_dialog_then_state}), True))
        return classes

    def test_show_dialog_is_never_set_by_spotipy(self):
        for cls, takes_state in self._classes():
            for flow in ("paste", "browser", "local server"):
                with self.subTest(cls.__name__, base=cls.__mro__[1].__name__, flow=flow):
                    manager = _instance(cls, open_browser=False)
                    with mock.patch("spotipy.oauth2.secrets.token_urlsafe",
                                    return_value="generated"), \
                            mock.patch("spotipy.oauth2.webbrowser.open") as browser, \
                            mock.patch("spotipy.oauth2.start_local_http_server",
                                       return_value=FakeServer(
                                           "generated" if takes_state else None)), \
                            mock.patch.object(cls, "_get_user_input") as paste:
                        back = "&state=generated" if takes_state else ""
                        paste.return_value = f"{REDIRECT}?code=CODE{back}"
                        if flow == "local server":
                            manager._get_auth_response_local_server(8080)
                        else:
                            manager._get_auth_response_interactive(
                                open_browser=flow == "browser")
                    self.assertIs(manager.seen, False)
                    url = (browser.call_args[0][0] if browser.called else
                           paste.call_args[0][0].split("URL: ")[1].split("\n")[0])
                    self.assertEqual(_query(url).get("state"),
                                     "generated" if takes_state else None)
                    self.assertEqual(_ignores_login_state(manager), not takes_state)


if __name__ == "__main__":
    unittest.main()
