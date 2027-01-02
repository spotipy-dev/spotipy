import unittest
import unittest.mock as mock
import warnings

from spotipy import SpotipyV3Warning
from spotipy.cache_handler import MemoryCacheHandler
from spotipy.oauth2 import SpotifyOAuth, SpotifyPKCE


def v3_warnings(func, *args, **kwargs):
    """Call func and return the SpotipyV3Warnings it emitted."""
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        func(*args, **kwargs)
    return [w for w in caught if issubclass(w.category, SpotipyV3Warning)]


class RedirectUriTest(unittest.TestCase):

    def managers(self, uri):
        return [lambda: SpotifyOAuth("id", "secret", uri, cache_handler=MemoryCacheHandler()),
                lambda: SpotifyPKCE("id", uri, cache_handler=MemoryCacheHandler())]

    def test_localhost_warns(self):
        for make in self.managers("http://localhost:8080/callback"):
            caught = v3_warnings(make)
            self.assertEqual(len(caught), 1)
            self.assertIn("http://127.0.0.1:<port>/", str(caught[0].message))
            self.assertEqual(caught[0].filename, __file__)

    def test_http_on_a_public_host_warns(self):
        for make in self.managers("http://example.com/callback"):
            caught = v3_warnings(make)
            self.assertEqual(len(caught), 1)
            self.assertIn("not a loopback address", str(caught[0].message))

    def test_good_uris_do_not_warn(self):
        for uri in ("http://127.0.0.1:8080/callback", "http://[::1]:8080/callback",
                    "https://example.com/callback", "myapp://callback"):
            for make in self.managers(uri):
                self.assertEqual(v3_warnings(make), [], uri)

    def test_no_more_log_lines_at_login(self):
        with self.assertWarns(SpotipyV3Warning):
            oauth = SpotifyOAuth("id", "secret", "http://example.com/cb", open_browser=False,
                                 cache_handler=MemoryCacheHandler())
        with mock.patch.object(SpotifyOAuth, "_get_auth_response_interactive",
                               return_value="code"), \
                mock.patch("spotipy.oauth2.logger.warning") as log:
            oauth.get_auth_response()
        log.assert_not_called()
