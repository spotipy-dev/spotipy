import contextlib
import inspect
import io
import threading
import unittest
import unittest.mock as mock
import warnings
from http.server import BaseHTTPRequestHandler, HTTPServer

from spotipy import (Spotify, SpotifyException, SpotifyRateLimitError,
                     SpotipyV3Warning, _deprecation)


class _Handler(BaseHTTPRequestHandler):
    # Each test sets `script`: a list of (status, headers) answered in order.
    script = []
    seen = []

    def _answer(self):
        type(self).seen.append(self.command)
        status, headers = type(self).script.pop(0) if type(self).script else (200, {})
        self.send_response(status)
        for key, value in headers.items():
            self.send_header(key, value)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", "2")
        self.end_headers()
        self.wfile.write(b"{}")

    do_GET = do_POST = do_PUT = do_DELETE = _answer

    def log_message(self, *args):
        pass


class LocalApiTest(unittest.TestCase):
    """Runs real requests through spotipy's session against a local server."""

    def setUp(self):
        _deprecation._warned_keys.clear()
        self.addCleanup(_deprecation._warned_keys.clear)
        # spotipy logs retries and "Max Retries reached"; tests that care use
        # assertLogs, the rest keep those lines out of the output.
        redirect = contextlib.redirect_stderr(io.StringIO())
        redirect.__enter__()
        self.addCleanup(redirect.__exit__, None, None, None)
        self.server = HTTPServer(("127.0.0.1", 0), _Handler)
        thread = threading.Thread(target=self.server.serve_forever,
                                  kwargs={"poll_interval": 0.05}, daemon=True)
        thread.start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        _Handler.script, _Handler.seen = [], []

    def spotify(self, **kwargs):
        sp = Spotify(auth="T", backoff_factor=0, **kwargs)
        sp.prefix = f"http://127.0.0.1:{self.server.server_port}/"
        return sp

    def v3(self, func, *args, **kwargs):
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            func(*args, **kwargs)
        return [w for w in caught if issubclass(w.category, SpotipyV3Warning)]


class FiveHundredRetryTest(LocalApiTest):

    def test_post_retry_on_5xx_warns_once_at_the_callers_line(self):
        _Handler.script = [(502, {}), (200, {}), (503, {}), (200, {})]
        sp = self.spotify()
        caught = self.v3(lambda: [sp._post("me/playlists", payload={}) for _ in range(2)])
        self.assertEqual(_Handler.seen, ["POST"] * 4)  # still retried, as in 2.26
        self.assertEqual(len(caught), 1)
        self.assertIn("retries 5xx errors for GET only", str(caught[0].message))
        self.assertEqual(caught[0].filename, __file__)

    def test_put_and_delete_retry_on_5xx_warn(self):
        for method, call in [("PUT", lambda sp: sp._put("me/player/pause")),
                             ("DELETE", lambda sp: sp._delete("me/playlists/x"))]:
            with self.subTest(method):
                _deprecation._warned_keys.clear()
                _Handler.script, _Handler.seen = [(503, {}), (200, {})], []
                caught = self.v3(call, self.spotify())
                self.assertEqual(_Handler.seen, [method] * 2)
                self.assertEqual(len(caught), 1)
                self.assertIn("retries 5xx errors for GET only", str(caught[0].message))
                self.assertIn(f"retried a {method} request", str(caught[0].message))

    def test_post_5xx_that_exhausts_retries_does_not_warn(self):
        # No retry is left to happen, so there is nothing to warn about.
        _Handler.script = [(500, {})] * 10
        sp = self.spotify(retries=0)
        caught = []
        with warnings.catch_warnings(record=True) as record:
            warnings.simplefilter("always")
            with self.assertRaises(SpotifyException):
                sp._post("me/playlists", payload={})
            caught = [w for w in record if issubclass(w.category, SpotipyV3Warning)]
        self.assertEqual(caught, [])
        self.assertEqual(_Handler.seen, ["POST"])

    def test_get_retry_on_5xx_does_not_warn(self):
        _Handler.script = [(500, {}), (200, {})]
        self.assertEqual(self.v3(self.spotify().track, "4u7EnebtmKWzUH433cf5Qv"), [])
        self.assertEqual(_Handler.seen, ["GET", "GET"])

    def test_429_retry_on_post_does_not_warn(self):
        _Handler.script = [(429, {"Retry-After": "0"}), (200, {})]
        self.assertEqual(self.v3(self.spotify()._post, "me/playlists", payload={}), [])
        self.assertEqual(_Handler.seen, ["POST", "POST"])


class MaxRetryAfterTest(LocalApiTest):

    def test_long_retry_after_raises_rate_limit_error(self):
        _Handler.script = [(429, {"Retry-After": "120"})]
        sp = self.spotify(max_retry_after=60)
        with self.assertRaises(SpotifyRateLimitError) as raised:
            sp.track("4u7EnebtmKWzUH433cf5Qv")
        error = raised.exception
        self.assertIsInstance(error, SpotifyException)
        self.assertEqual((error.http_status, error.retry_after), (429, 120))
        self.assertIn("max_retry_after=60", str(error))
        self.assertEqual(_Handler.seen, ["GET"])  # no sleep, no second request

    def test_no_retry_log_line_when_the_rate_limit_error_is_raised(self):
        _Handler.script = [(429, {"Retry-After": "120"})]
        sp = self.spotify(max_retry_after=60)
        with mock.patch("spotipy.util.logger") as logger:
            with self.assertRaises(SpotifyRateLimitError):
                sp.track("4u7EnebtmKWzUH433cf5Qv")
        logged = [str(call) for call in logger.mock_calls]
        self.assertFalse([line for line in logged if "Retry will occur" in line], logged)

    def test_long_retry_after_on_a_503_sleeps_instead_of_raising(self):
        # Only a 429 means "rate limited"; a 503 keeps the 2.x behaviour.
        _Handler.script = [(503, {"Retry-After": "120"}), (200, {})]
        sp = self.spotify(max_retry_after=60)
        with mock.patch("time.sleep") as sleep:
            sp.track("4u7EnebtmKWzUH433cf5Qv")
        sleep.assert_called_with(120)
        self.assertEqual(_Handler.seen, ["GET", "GET"])

    def test_short_retry_after_is_slept_through(self):
        _Handler.script = [(429, {"Retry-After": "1"}), (200, {})]
        sp = self.spotify(max_retry_after=60)
        with mock.patch("time.sleep") as sleep, \
                self.assertLogs("spotipy.util", level="WARNING") as logs:
            sp.track("4u7EnebtmKWzUH433cf5Qv")
        sleep.assert_called_with(1)
        self.assertEqual(len(logs.output), 1)
        self.assertIn("Retry will occur after: 1 s", logs.output[0])
        self.assertEqual(_Handler.seen, ["GET", "GET"])

    def test_setting_survives_urllib3_rebuilding_the_retry(self):
        sp = self.spotify(max_retry_after=5)
        retry = sp._session.get_adapter("https://").max_retries
        self.assertEqual(retry.new(total=1).max_retry_after, 5)

    def test_default_none_sleeps_and_warns_once_over_60s(self):
        _Handler.script = [(429, {"Retry-After": "120"}), (200, {}),
                           (429, {"Retry-After": "90"}), (200, {})]
        sp = self.spotify()
        with mock.patch("time.sleep") as sleep:
            caught = self.v3(lambda: [sp.track("4u7EnebtmKWzUH433cf5Qv") for _ in range(2)])
        self.assertEqual([c.args[0] for c in sleep.call_args_list], [120, 90])
        self.assertEqual(len(caught), 1)
        self.assertIn("raises SpotifyRateLimitError for waits over 60 s",
                      str(caught[0].message))
        self.assertEqual(caught[0].filename, __file__)

    def test_default_none_503_long_wait_sleeps_without_warning(self):
        _Handler.script = [(503, {"Retry-After": "120"}), (200, {})]
        sp = self.spotify()
        with mock.patch("time.sleep") as sleep:
            caught = self.v3(sp.track, "4u7EnebtmKWzUH433cf5Qv")
        sleep.assert_called_with(120)
        self.assertEqual(caught, [])
        # ...and it did not use up the once-per-process key for real 429s.
        _Handler.script = [(429, {"Retry-After": "120"}), (200, {})]
        with mock.patch("time.sleep"):
            caught = self.v3(sp.track, "4u7EnebtmKWzUH433cf5Qv")
        self.assertEqual(len(caught), 1)

    def test_default_none_short_wait_does_not_warn(self):
        _Handler.script = [(429, {"Retry-After": "30"}), (200, {})]
        with mock.patch("time.sleep"):
            self.assertEqual(self.v3(self.spotify().track, "4u7EnebtmKWzUH433cf5Qv"), [])

    def test_max_retry_after_is_appended_last(self):
        # Positional calls to Spotify(...) written for 2.26 must not shift.
        names = list(inspect.signature(Spotify.__init__).parameters)
        self.assertEqual(names[-2:], ["language", "max_retry_after"])
