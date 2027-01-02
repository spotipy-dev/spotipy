"""Guard for replaying the old v3 branch onto the 3.0 line.

The old branch forked before the Feb 2026 Web API migration (#1228), #1232,
#1193, the 2.26.1 security fixes and the 2.27 warnings. A cherry-pick whose
conflict is resolved towards the old side reverts them without any other test
noticing (that happened in the trial replay). This file pins them. It must pass
after every commit of the replay; no cherry-pick touches it.
"""

import ast
import errno
import inspect
import json
import os
import pathlib
import stat
import tempfile
import threading
import unittest
import unittest.mock as mock
import warnings

from spotipy import Spotify, _deprecation
from spotipy.cache_handler import CacheFileHandler, MemoryCacheHandler
from spotipy.exceptions import (SpotifyException, SpotifyOauthError,
                                SpotifyRateLimitError, SpotifyStateError,
                                SpotipyV3Warning)
from spotipy.oauth2 import SpotifyOAuth

SPOTIPY_DIR = pathlib.Path(__file__).resolve().parents[2] / "spotipy"

PL = "37i9dQZF1DXcBWIGoYBM5M"
AL = "4aawyAB9vmqN3uQ7FjRGTy"
TR = "6rqhFgbbKwnb9MLmUQDhG6"
EP = "512ojhOuo1ktJprKbVcKyQ"
SH = "38bS44xjbVVZ3No3ByF1dJ"
AR = "0OdUWJ0sBjDrqHygGUXeCF"
US = "plamere"

# (method, args, kwargs, HTTP verb, path, payload, params): recorded on
# p1-heads-up (2.27). #1228 = /items and /me/library, #1232 = artist_albums
# limit 10, #1193 = additional_types on current_user_playing_track.
WIRE = [
    ("playlist_items", (PL,), {}, "GET", f"playlists/{PL}/items", None,
     {"limit": 50, "offset": 0, "fields": None, "market": None,
      "additional_types": "track,episode"}),
    ("current_user_unfollow_playlist", (PL,), {}, "DELETE", "me/library", None,
     {"uris": f"spotify:playlist:{PL}"}),
    ("current_user_follow_playlist", (PL,), {}, "PUT", "me/library", None,
     {"uris": f"spotify:playlist:{PL}"}),
    ("playlist_add_items", (PL, [TR]), {}, "POST", f"playlists/{PL}/items",
     [f"spotify:track:{TR}"], {"position": None}),
    ("playlist_replace_items", (PL, [TR]), {}, "PUT", f"playlists/{PL}/items",
     {"uris": [f"spotify:track:{TR}"]}, {}),
    ("playlist_reorder_items", (PL, 0, 2), {}, "PUT", f"playlists/{PL}/items",
     {"range_start": 0, "range_length": 1, "insert_before": 2}, {}),
    ("playlist_remove_all_occurrences_of_items", (PL, [TR]), {}, "DELETE",
     f"playlists/{PL}/items", {"items": [{"uri": f"spotify:track:{TR}"}]}, {}),
    ("playlist_remove_specific_occurrences_of_items",
     (PL, [{"uri": TR, "positions": [0]}]), {}, "DELETE", f"playlists/{PL}/items",
     {"items": [{"uri": f"spotify:track:{TR}", "positions": [0]}]}, {}),
    ("current_user_saved_items", ([f"spotify:track:{TR}"],), {}, "GET",
     "me/library/contains", None, {"uris": f"spotify:track:{TR}"}),
    ("current_user_saved_albums_add", ([AL],), {}, "PUT", "me/library", None,
     {"uris": f"spotify:album:{AL}"}),
    ("current_user_saved_albums_delete", ([AL],), {}, "DELETE", "me/library", None,
     {"uris": f"spotify:album:{AL}"}),
    ("current_user_saved_albums_contains", ([AL],), {}, "GET", "me/library/contains",
     None, {"uris": f"spotify:album:{AL}"}),
    ("current_user_saved_tracks_add", ([TR],), {}, "PUT", "me/library", None,
     {"uris": f"spotify:track:{TR}"}),
    ("current_user_saved_tracks_delete", ([TR],), {}, "DELETE", "me/library", None,
     {"uris": f"spotify:track:{TR}"}),
    ("current_user_saved_tracks_contains", ([TR],), {}, "GET", "me/library/contains",
     None, {"uris": f"spotify:track:{TR}"}),
    ("current_user_saved_episodes_add", ([EP],), {}, "PUT", "me/library", None,
     {"uris": f"spotify:episode:{EP}"}),
    ("current_user_saved_episodes_delete", ([EP],), {}, "DELETE", "me/library", None,
     {"uris": f"spotify:episode:{EP}"}),
    ("current_user_saved_episodes_contains", ([EP],), {}, "GET", "me/library/contains",
     None, {"uris": f"spotify:episode:{EP}"}),
    ("current_user_saved_shows_add", ([SH],), {}, "PUT", "me/library", None,
     {"uris": f"spotify:show:{SH}"}),
    ("current_user_saved_shows_delete", ([SH],), {}, "DELETE", "me/library", None,
     {"uris": f"spotify:show:{SH}"}),
    ("current_user_saved_shows_contains", ([SH],), {}, "GET", "me/library/contains",
     None, {"uris": f"spotify:show:{SH}"}),
    ("current_user_following_artists", ([AR],), {}, "GET", "me/library/contains", None,
     {"uris": f"spotify:artist:{AR}"}),
    ("current_user_following_users", ([US],), {}, "GET", "me/library/contains", None,
     {"uris": f"spotify:user:{US}"}),
    ("user_follow_artists", ([AR],), {}, "PUT", "me/library", None,
     {"uris": f"spotify:artist:{AR}"}),
    ("user_follow_users", ([US],), {}, "PUT", "me/library", None,
     {"uris": f"spotify:user:{US}"}),
    ("user_unfollow_artists", ([AR],), {}, "DELETE", "me/library", None,
     {"uris": f"spotify:artist:{AR}"}),
    ("user_unfollow_users", ([US],), {}, "DELETE", "me/library", None,
     {"uris": f"spotify:user:{US}"}),
    ("artist_albums", (AR,), {}, "GET", f"artists/{AR}/albums", None,
     {"include_groups": None, "market": None, "limit": 10, "offset": 0}),
    ("current_user_playing_track", (), {}, "GET", "me/player/currently-playing", None,
     {"market": None, "additional_types": "track"}),
    ("current_user_playing_track", (), {"additional_types": ("track", "episode")}, "GET",
     "me/player/currently-playing", None,
     {"market": None, "additional_types": "track,episode"}),
    # market reaches the wire, and the removed country= maps onto it
    ("artist_albums", (AR,), {"market": "JP"}, "GET", f"artists/{AR}/albums", None,
     {"include_groups": None, "market": "JP", "limit": 10, "offset": 0}),
    ("artist_albums", (AR,), {"country": "JP"}, "GET", f"artists/{AR}/albums", None,
     {"include_groups": None, "market": "JP", "limit": 10, "offset": 0}),
    ("artist_top_tracks", (AR,), {"market": "JP"}, "GET", f"artists/{AR}/top-tracks", None,
     {"market": "JP"}),
    ("artist_top_tracks", (AR,), {"country": "JP"}, "GET", f"artists/{AR}/top-tracks", None,
     {"market": "JP"}),
    # paths, recorded on the base
    ("playlist", (PL,), {}, "GET", f"playlists/{PL}", None,
     {"fields": None, "market": None, "additional_types": "track"}),
    ("current_user_playlist_create", ("n",), {}, "POST", "me/playlists",
     {"name": "n", "public": True, "collaborative": False, "description": ""}, {}),
    ("user_playlist_create", ("u", "n"), {}, "POST", "users/u/playlists",
     {"name": "n", "public": True, "collaborative": False, "description": ""}, {}),
    ("playlist_is_following", (PL, [US, "x"]), {}, "GET",
     f"playlists/{PL}/followers/contains?ids={US},x", None, {}),
]

# (method, args, kwargs, warning category name, start of the message): the
# #1202/#1228 "deprecated by Spotify" warnings and the 2.27 warnings that the
# replay keeps. 2.27 (88d4dfa, D70) dropped the warning from the 6 Business-tier
# methods (artist_top_tracks, user, user_playlists, new_releases, category,
# categories); test_spotify_deprecated.py checks they stay silent.
WARNS = [
    ("artist_related_artists", (AR,), {}, "DeprecationWarning", "`artist_related_artists(...)` is deprecated by Spotify"),  # noqa: E501
    ("playlist_is_following", (PL, [US]), {}, "DeprecationWarning", "`playlist_is_following(..., user_ids=...)` is deprecated by Spotify"),  # noqa: E501
    ("featured_playlists", (), {}, "DeprecationWarning", "`featured_playlists(...)` is deprecated by Spotify"),  # noqa: E501
    ("category_playlists", ("party",), {}, "DeprecationWarning", "`category_playlists(...)` is deprecated by Spotify"),  # noqa: E501
    ("recommendations", (), {"seed_artists": [AR]}, "DeprecationWarning", "`recommendations(...)` is deprecated by Spotify"),  # noqa: E501
    ("recommendation_genre_seeds", (), {}, "DeprecationWarning", "`recommendation_genre_seeds(...)` is deprecated by Spotify"),  # noqa: E501
    ("audio_analysis", (TR,), {}, "DeprecationWarning", "`audio_analysis(...)` is deprecated by Spotify"),  # noqa: E501
    ("audio_features", ([TR],), {}, "DeprecationWarning", "`audio_features(...)` is deprecated by Spotify"),  # noqa: E501
    ("artist_albums", (AR,), {"country": "JP"}, "SpotipyV3Warning", "artist_albums(country=...) is removed in spotipy 3.0"),  # noqa: E501
    ("artist_albums", (AR,), {"album_type": "single"}, "SpotipyV3Warning", "artist_albums(album_type=...) is removed in spotipy 3.0"),  # noqa: E501
    ("artist_top_tracks", (AR,), {"country": "JP"}, "SpotipyV3Warning", "artist_top_tracks(country=...) is removed in spotipy 3.0"),  # noqa: E501
    ("volume", (101,), {}, "SpotipyV3Warning", "volume(): volume_percent must be between 0 and 100"),  # noqa: E501
    ("seek_track", ("x",), {}, "SpotipyV3Warning", "seek_track(): position_ms must be an integer"),
    ("repeat", ("bogus",), {}, "SpotipyV3Warning", "repeat(): state must be 'track', 'context' or 'off'"),  # noqa: E501
    ("shuffle", ("yes",), {}, "SpotipyV3Warning", "shuffle(): state must be a boolean"),
]


class ClientWireGuard(unittest.TestCase):

    def setUp(self):
        self.sp = Spotify(auth="TOKEN")
        patcher = mock.patch.object(Spotify, "_internal_call",
                                    return_value={"audio_features": []})
        self.call = patcher.start()
        self.addCleanup(patcher.stop)

    def test_requests_match_2_27(self):
        for name, args, kwargs, verb, path, payload, params in WIRE:
            with self.subTest(method=name, kwargs=kwargs):
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    getattr(self.sp, name)(*args, **kwargs)
                self.assertEqual(self.call.call_args[0], (verb, path, payload, params))

    def test_warnings_match_2_27(self):
        for name, args, kwargs, category, start in WARNS:
            with self.subTest(method=name, kwargs=kwargs):
                with warnings.catch_warnings(record=True) as caught:
                    warnings.simplefilter("always")
                    getattr(self.sp, name)(*args, **kwargs)
                found = [str(w.message) for w in caught
                         if w.category.__name__ == category]
                self.assertTrue(any(m.startswith(start) for m in found),
                                f"no {category} starting {start!r}; got {found}")

    def test_warnings_point_at_the_caller(self):
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            self.sp.featured_playlists()
        self.assertTrue(caught, "featured_playlists() raised no warning")
        self.assertEqual(caught[0].filename, __file__)

    def test_me_library_literal_count(self):  # #1228: 14 call sites in client.py
        tree = ast.parse((SPOTIPY_DIR / "client.py").read_text(encoding="utf-8"))
        count = sum(1 for n in ast.walk(tree)
                    if isinstance(n, ast.Constant) and n.value == "me/library")
        self.assertEqual(count, 14)


class CacheSecurityGuard(unittest.TestCase):
    """2.26.1 (GHSA-8792, CVE-2025-27154 follow-up): 0600, atomic, no symlink writes."""

    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.path = os.path.join(self.dir.name, ".cache")
        self.token = {"access_token": "A", "refresh_token": "R", "expires_at": 1}

    @unittest.skipUnless(os.name == "posix", "file modes are POSIX-only")
    def test_cache_file_is_0600_with_open_umask(self):
        old = os.umask(0)
        try:
            CacheFileHandler(cache_path=self.path).save_token_to_cache(self.token)
        finally:
            os.umask(old)
        self.assertEqual(stat.S_IMODE(os.stat(self.path).st_mode), 0o600)

    @unittest.skipUnless(hasattr(os, "symlink") and os.name == "posix", "needs symlinks")
    def test_write_never_follows_a_planted_symlink(self):
        target = os.path.join(self.dir.name, "victim")
        pathlib.Path(target).write_text("keep")
        os.symlink(target, self.path)
        CacheFileHandler(cache_path=self.path).save_token_to_cache(self.token)
        self.assertEqual(pathlib.Path(target).read_text(), "keep")
        self.assertFalse(os.path.islink(self.path))


@unittest.skipUnless(os.name == "posix", "file modes are POSIX-only")
class CacheReadGuard(unittest.TestCase):
    """2.26.1 read side and the in-place write fallback."""

    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.path = os.path.join(self.dir.name, ".cache")
        self.token = {"access_token": "A", "refresh_token": "R", "expires_at": 1}

    def _write(self, mode=0o600):
        with open(self.path, "w") as f:
            json.dump(self.token, f)
        os.chmod(self.path, mode)

    def test_fifo_cache_returns_none_without_hanging(self):
        os.mkfifo(self.path)
        result = []
        t = threading.Thread(
            target=lambda: result.append(
                CacheFileHandler(cache_path=self.path).get_cached_token()),
            daemon=True)
        t.start()
        t.join(5)
        if t.is_alive():
            self.fail("reading a FIFO cache path hung")
        self.assertEqual(result, [None])

    def test_foreign_owned_group_writable_cache_is_refused(self):
        self._write()
        fake = os.stat_result((stat.S_IFREG | 0o664, 0, 0, 1,
                               os.geteuid() + 1, 0, 10, 0, 0, 0))
        with mock.patch("spotipy.cache_handler.os.fstat", return_value=fake):
            with self.assertLogs("spotipy.cache_handler", level="WARNING"):
                self.assertIsNone(CacheFileHandler(cache_path=self.path).get_cached_token())

    def test_own_group_writable_cache_is_repaired_to_0600(self):
        self._write(0o664)
        with self.assertLogs("spotipy.cache_handler", level="WARNING"):
            self.assertEqual(CacheFileHandler(cache_path=self.path).get_cached_token(),
                             self.token)
        self.assertEqual(stat.S_IMODE(os.stat(self.path).st_mode), 0o600)

    def test_in_place_fallback_never_writes_through_a_symlink(self):
        target = os.path.join(self.dir.name, "victim")
        pathlib.Path(target).write_text("keep")
        os.symlink(target, self.path)
        busy = OSError(errno.EBUSY, "Device or resource busy")
        with mock.patch("spotipy.cache_handler.os.replace", side_effect=busy):
            with self.assertLogs("spotipy.cache_handler", level="WARNING"):
                CacheFileHandler(cache_path=self.path).save_token_to_cache(self.token)
        self.assertEqual(pathlib.Path(target).read_text(), "keep")


class RedactionGuard(unittest.TestCase):
    """2.26.1: secrets stay out of logs."""

    def _calls(self, module, name):
        tree = ast.parse((SPOTIPY_DIR / module).read_text(encoding="utf-8"))
        return sum(1 for n in ast.walk(tree)
                   if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)
                   and n.func.id == name)

    def test_redact_call_counts(self):
        self.assertEqual(self._calls("oauth2.py", "redact"), 10)
        # 1: every login URL is logged by _open_in_browser()
        self.assertEqual(self._calls("oauth2.py", "redact_state"), 1)
        self.assertEqual(self._calls("client.py", "redact"), 1)

    def test_no_verify_keyword_on_oauth_posts(self):  # 2.26.1
        tree = ast.parse((SPOTIPY_DIR / "oauth2.py").read_text(encoding="utf-8"))
        posts = [n for n in ast.walk(tree)
                 if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
                 and n.func.attr == "post"]
        self.assertGreaterEqual(len(posts), 5)
        for call in posts:
            self.assertNotIn("verify", [k.arg for k in call.keywords])

    def _oauth(self):
        session = mock.Mock()
        session.post.return_value.json.return_value = {
            "access_token": "NEWACCESS", "expires_in": 3600}
        oauth = SpotifyOAuth("CID", "CLIENTSECRET", "http://127.0.0.1:9090/cb",
                             cache_handler=MemoryCacheHandler())
        oauth._session = session
        return oauth

    def test_token_request_log_has_no_secrets(self):
        oauth = self._oauth()
        with self.assertLogs("spotipy.oauth2", level="DEBUG") as logs:
            oauth.refresh_access_token("REFRESHSECRET")
            oauth.get_access_token(code="AUTHCODE", check_cache=False)
        text = "\n".join(logs.output)
        self.assertIn("Sending POST request", text)
        for secret in ("REFRESHSECRET", "AUTHCODE", "CLIENTSECRET",
                       "Q0lEOkNMSUVOVFNFQ1JFVA"):  # base64 of CID:CLIENTSECRET
            self.assertNotIn(secret, text)

    def test_login_url_log_redacts_state(self):
        oauth = self._oauth()
        with mock.patch("spotipy.oauth2.webbrowser.open"):
            with self.assertLogs("spotipy.oauth2", level="INFO") as logs:
                oauth._open_auth_url(state="SECRETSTATE")
        text = "\n".join(logs.output)
        self.assertIn("state=<redacted>", text)
        self.assertNotIn("SECRETSTATE", text)


class ExceptionGuard(unittest.TestCase):

    def test_signatures(self):
        self.assertIn("headers", inspect.signature(SpotifyException).parameters)
        self.assertIn("headers", vars(SpotifyException(400, -1, "m", headers={"a": "b"})))
        self.assertIn("error_description",
                      inspect.signature(SpotifyOauthError).parameters)
        self.assertIn("error", inspect.signature(SpotifyOauthError).parameters)
        for name in ("local_state", "remote_state", "message"):
            self.assertIn(name, inspect.signature(SpotifyStateError).parameters)
        self.assertTrue(issubclass(SpotifyStateError, SpotifyOauthError))

    def test_rate_limit_error(self):
        self.assertTrue(issubclass(SpotifyRateLimitError, SpotifyException))
        self.assertIn("retry_after", inspect.signature(SpotifyRateLimitError).parameters)
        self.assertEqual(SpotifyRateLimitError(retry_after=7).retry_after, 7)


class Behaviour227Guard(unittest.TestCase):

    def test_localhost_redirect_uri_warns(self):
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            SpotifyOAuth("CID", "SECRET", "http://localhost:8080/cb")
        self.assertTrue(any(issubclass(w.category, SpotipyV3Warning)
                            and "localhost" in str(w.message) for w in caught))

    def test_v3_notice_logs_once(self):
        saved = _deprecation._notice_shown
        _deprecation._notice_shown = False
        self.addCleanup(setattr, _deprecation, "_notice_shown", saved)
        with mock.patch.dict(os.environ, {"SPOTIPY_NO_V3_NOTICE": ""}):
            with self.assertLogs("spotipy", level="WARNING") as logs:
                Spotify(auth="T")
                Spotify(auth="T")
        self.assertEqual(sum("spotipy 3.0 is coming" in o for o in logs.output), 1)

    def test_warn_once_dedups(self):
        self.addCleanup(_deprecation._warned_keys.discard, "guard-key")
        _deprecation._warned_keys.discard("guard-key")
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            _deprecation.warn_once("guard-key", "once")
            _deprecation.warn_once("guard-key", "once")
        self.assertEqual(len(caught), 1)

    def test_login_state_shim_exists(self):
        names = SourceGuard._names(self, "oauth2.py")
        for name in ("_call_with_state", "_ignores_login_state", "_warn_on_redirect_uri"):
            self.assertIn(name, names)


class SourceGuard(unittest.TestCase):
    """Fixes with no cheap behavioural test, pinned by name."""

    def _names(self, module):
        tree = ast.parse((SPOTIPY_DIR / module).read_text(encoding="utf-8"))
        return {node.id for node in ast.walk(tree) if isinstance(node, ast.Name)} | {
            node.attr for node in ast.walk(tree) if isinstance(node, ast.Attribute)}

    def test_callback_page_escapes_the_error(self):  # CVE-2025-66040
        self.assertIn("escape", self._names("oauth2.py"))

    def test_logs_are_redacted(self):  # 2.26.1
        self.assertIn("redact", self._names("client.py"))
        self.assertIn("redact", self._names("oauth2.py"))

    def test_cache_writes_are_atomic_and_nofollow(self):  # 2.26.1
        names = self._names("cache_handler.py")
        for name in ("_NOFOLLOW", "_replace_with_retry", "mkstemp", "fsync"):
            self.assertIn(name, names)

    def test_requests_session_import_survives(self):  # #1189, lost in the trial replay
        import spotipy.util
        self.assertTrue(hasattr(spotipy.util, "REQUESTS_SESSION"))


if __name__ == "__main__":
    unittest.main()
