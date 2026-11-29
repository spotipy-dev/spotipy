import threading
import unittest
import warnings
from http.server import BaseHTTPRequestHandler, HTTPServer

from spotipy import Spotify, SpotipyV3Warning, _deprecation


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

    def test_get_retry_on_5xx_does_not_warn(self):
        _Handler.script = [(500, {}), (200, {})]
        self.assertEqual(self.v3(self.spotify().track, "4u7EnebtmKWzUH433cf5Qv"), [])
        self.assertEqual(_Handler.seen, ["GET", "GET"])

    def test_429_retry_on_post_does_not_warn(self):
        _Handler.script = [(429, {"Retry-After": "0"}), (200, {})]
        self.assertEqual(self.v3(self.spotify()._post, "me/playlists", payload={}), [])
