"""P1 "Done when": every 2.27 table row raises under an error filter for
SpotipyV3Warning, and normal 2.x usage raises nothing at all.

Two table rows are deliberately NOT SpotipyV3Warnings (ruled earlier, pinned below):
- `redis` becoming an optional extra is changelog-only: RedisCacheHandler(r, key="k")
  raises no warning.
- Reading a symlinked or foreign-owned cache file is a logged WARNING from the 2.26.1
  security fix (mentioning 3.0), not a Python warning.
"""

import json
import os
import pathlib
import re
import tempfile
import unittest
import unittest.mock as mock
import warnings

import requests
import urllib3

import spotipy
from spotipy import Spotify, SpotipyV3Warning, _deprecation, util
from spotipy.cache_handler import (CacheFileHandler, CacheHandler,
                                   MemcacheCacheHandler, MemoryCacheHandler,
                                   RedisCacheHandler)
from spotipy.oauth2 import (SpotifyClientCredentials, SpotifyImplicitGrant,
                            SpotifyOAuth, SpotifyPKCE)
from spotipy.util import Retry

try:
    from _helpers import ignore_spotify_deprecated
except ImportError:  # collected as tests.unit.*
    from ._helpers import ignore_spotify_deprecated

A = "0OdUWJ0sBjDrqHygGUXeCF"
P = "37i9dQZF1DXcBWIGoYBM5M"
T = "4u7EnebtmKWzUH433cf5Qv"
LOOPBACK = "http://127.0.0.1:8080/callback"
TOKEN = {"access_token": "A", "token_type": "Bearer", "expires_in": 3600,
         "expires_at": 9999999999, "refresh_token": "R", "scope": None}


def _mem():
    return MemoryCacheHandler(dict(TOKEN))


def _token_session():
    session = mock.Mock(spec=requests.Session)
    session.post.return_value.json.side_effect = lambda: {
        "access_token": "A", "expires_in": 3600, "token_type": "Bearer"}
    return session


def _incomplete_cache_handler():
    class OnlyReads(CacheHandler):
        def get_cached_token(self):
            return None


def _cc_default_file_cache():
    creds = SpotifyClientCredentials("id", "secret", requests_session=_token_session())
    creds.get_access_token(as_dict=False)


def _post_5xx_retry():
    retry = Retry(total=3, status=3, status_forcelist=(502,),
                  allowed_methods=frozenset(["POST"]))
    retry.increment("POST", "/v1/me/playlists",
                    response=urllib3.HTTPResponse(status=502, headers={}))


def _long_retry_after():
    retry = Retry(total=3)
    with mock.patch("time.sleep"):
        retry.sleep_for_retry(urllib3.HTTPResponse(status=429, headers={"Retry-After": "120"}))


def rows(sp):
    """One trigger per row of the spec's 2.27 table that has a warning."""
    return {
        "client_credentials_manager=": lambda: Spotify(
            client_credentials_manager=SpotifyClientCredentials("i", "s", cache_handler=_mem())),
        "oauth_manager=": lambda: Spotify(oauth_manager=SpotifyClientCredentials(
            "i", "s", cache_handler=_mem())),
        "artist_albums(country=)": lambda: sp.artist_albums(A, country="JP"),
        "artist_top_tracks(country=)": lambda: sp.artist_top_tracks(A, country="JP"),
        "artist_albums(album_type=)": lambda: sp.artist_albums(A, album_type="single"),
        "playlist_tracks": lambda: sp.playlist_tracks(P),
        "user_playlist": lambda: sp.user_playlist("u", P),
        "user_playlist_tracks": lambda: sp.user_playlist_tracks("u", P),
        "user_playlist_change_details": lambda: sp.user_playlist_change_details("u", P, "n"),
        "user_playlist_unfollow": lambda: sp.user_playlist_unfollow("u", P),
        "user_playlist_add_tracks": lambda: sp.user_playlist_add_tracks("u", P, [T]),
        "user_playlist_add_episodes": lambda: sp.user_playlist_add_episodes("u", P, [T]),
        "user_playlist_replace_tracks": lambda: sp.user_playlist_replace_tracks("u", P, [T]),
        "user_playlist_reorder_tracks": lambda: sp.user_playlist_reorder_tracks("u", P, 0, 1),
        "user_playlist_remove_all_occurrences_of_tracks":
            lambda: sp.user_playlist_remove_all_occurrences_of_tracks("u", P, [T]),
        "user_playlist_follow_playlist": lambda: sp.user_playlist_follow_playlist("u", P),
        "user_playlist_is_following": lambda: sp.user_playlist_is_following("u", P, ["u"]),
        "user_playlist_create": lambda: sp.user_playlist_create("u", "n"),
        "user_playlist(user) without an ID": lambda: sp.user_playlist("u"),
        "user_playlist_remove_specific_occurrences_of_tracks":
            lambda: sp.user_playlist_remove_specific_occurrences_of_tracks(
                "u", P, [{"uri": T, "positions": [0]}]),
        "SpotifyImplicitGrant": lambda: SpotifyImplicitGrant("i", LOOPBACK, cache_handler=_mem()),
        "util.prompt_for_user_token": lambda: util.prompt_for_user_token(
            oauth_manager=SpotifyOAuth("i", "s", LOOPBACK, cache_handler=_mem())),
        "get_cached_token()": lambda: SpotifyOAuth(
            "i", "s", LOOPBACK, cache_handler=_mem()).get_cached_token(),
        "_save_token_info()": lambda: SpotifyPKCE(
            "i", LOOPBACK, cache_handler=_mem())._save_token_info(dict(TOKEN)),
        "localhost redirect URI": lambda: SpotifyOAuth(
            "i", "s", "http://localhost:8080/callback", cache_handler=_mem()),
        "non-loopback http redirect URI": lambda: SpotifyPKCE(
            "i", "http://example.com/callback", cache_handler=_mem()),
        "client credentials cache file": _cc_default_file_cache,
        "5xx retry of a POST": _post_5xx_retry,
        "Retry-After over 60 s": _long_retry_after,
        "volume() bad argument": lambda: sp.volume(101),
        "seek_track() bad argument": lambda: sp.seek_track("10"),
        "repeat() bad argument": lambda: sp.repeat("all"),
        "shuffle() bad argument": lambda: sp.shuffle("yes"),
        "start_playback() bad arguments": lambda: sp.start_playback(context_uri="x", uris=["y"]),
        "CacheHandler subclass missing a method": _incomplete_cache_handler,
        "RedisCacheHandler without key=": lambda: RedisCacheHandler(mock.Mock()),
        "MemcacheCacheHandler without key=": lambda: MemcacheCacheHandler(mock.Mock()),
        "code ignored for a cached token": lambda: SpotifyOAuth(
            "i", "s", LOOPBACK, cache_handler=_mem()).get_token_info(code="CODE"),
        "validate_token()": lambda: SpotifyOAuth(
            "i", "s", LOOPBACK, cache_handler=_mem()).validate_token(None),
        "current_user_playing_track()": lambda: sp.current_user_playing_track(),
        "current_user_saved_items() non-URI": lambda: sp.current_user_saved_items([A]),
        "playlist_change_details() wrong type": lambda: sp.playlist_change_details(
            P, public="yes"),
        "audio_features() shape": lambda: sp.audio_features([T]),
    }


# Per row: what the message must name besides "3.0" (the replacement, where there is one).
PHRASES = {
    "client_credentials_manager=": ("auth_manager=",),
    "oauth_manager=": ("auth_manager=",),
    "artist_albums(country=)": ("market=",),
    "artist_top_tracks(country=)": ("market=",),
    "artist_albums(album_type=)": ("include_groups=",),
    "playlist_tracks": ("playlist_items(",),
    "user_playlist": ("playlist(playlist_id)",),
    "user_playlist_tracks": ("playlist_items(",),
    "user_playlist_change_details": ("playlist_change_details(",),
    "user_playlist_unfollow": ("current_user_unfollow_playlist(",),
    "user_playlist_add_tracks": ("playlist_add_items(",),
    "user_playlist_add_episodes": ("playlist_add_items(",),
    "user_playlist_replace_tracks": ("playlist_replace_items(",),
    "user_playlist_reorder_tracks": ("playlist_reorder_items(",),
    "user_playlist_remove_all_occurrences_of_tracks":
        ("playlist_remove_all_occurrences_of_items(",),
    "user_playlist_follow_playlist": ("current_user_follow_playlist(",),
    "user_playlist_is_following": ("current_user_saved_items([playlist_uri])",),
    "user_playlist_create": ("current_user_playlist_create(",),
    "user_playlist(user) without an ID": ("playlist(playlist_id)",),
    "user_playlist_remove_specific_occurrences_of_tracks":
        ("playlist_remove_specific_occurrences_of_items(",),
    "SpotifyImplicitGrant": ("SpotifyPKCE",),
    "util.prompt_for_user_token": ("auth_manager=SpotifyOAuth",),
    "get_cached_token()": ("get_token_info(login=False)",),
    "_save_token_info()": ("cache_handler.save_token_to_cache(",),
    "localhost redirect URI": ("127.0.0.1",),
    "non-loopback http redirect URI": ("https://",),
    "client credentials cache file": ("in memory", "cache_handler="),
    "5xx retry of a POST": ("GET only",),
    "Retry-After over 60 s": ("SpotifyRateLimitError", "max_retry_after="),
    "volume() bad argument": ("ValueError",),
    "seek_track() bad argument": ("ValueError",),
    "repeat() bad argument": ("ValueError",),
    "shuffle() bad argument": ("ValueError",),
    "start_playback() bad arguments": ("ValueError",),
    "CacheHandler subclass missing a method": ("abstract base class", "save_token_to_cache"),
    "RedisCacheHandler without key=": ("key=",),
    "MemcacheCacheHandler without key=": ("key=",),
    "code ignored for a cached token": ("check_cache=False", "someone else"),
    "validate_token()": ("get_token_info(login=False)",),
    "current_user_playing_track()": ("currently_playing()",),
    "current_user_saved_items() non-URI": ("ValueError", "spotify:artist:"),
    "playlist_change_details() wrong type": ("TypeError", "bool"),
    "audio_features() shape": ('result["audio_features"]',),
}


class DoneWhenTest(unittest.TestCase):

    def setUp(self):
        _deprecation._warned_keys.clear()
        self.addCleanup(_deprecation._warned_keys.clear)
        patcher = mock.patch.object(Spotify, "_internal_call", return_value={})
        patcher.start()
        self.addCleanup(patcher.stop)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        cwd = os.getcwd()
        os.chdir(tmp.name)
        self.addCleanup(os.chdir, cwd)
        self.sp = Spotify(auth="T")  # warns about nothing

    def test_every_row_raises_spotipy_v3_warning(self):
        table = rows(self.sp)
        self.assertEqual(len(table), 43)
        for name, trigger in table.items():
            with self.subTest(name):
                _deprecation._warned_keys.clear()
                with ignore_spotify_deprecated():
                    warnings.simplefilter("error", SpotipyV3Warning)
                    with self.assertRaises(SpotipyV3Warning) as caught:
                        trigger()
                message = str(caught.exception)
                self.assertIn("3.0", message)
                for phrase in PHRASES[name]:
                    self.assertIn(phrase, message)

    def test_normal_usage_raises_nothing(self):
        with warnings.catch_warnings():
            warnings.simplefilter("error")  # every warning category, not just V3
            sp = Spotify(auth_manager=SpotifyClientCredentials("i", "s", cache_handler=_mem()))
            Spotify(auth_manager=SpotifyOAuth("i", "s", LOOPBACK, cache_handler=_mem()))
            Spotify(auth_manager=SpotifyPKCE("i", LOOPBACK, cache_handler=_mem()))
            Spotify(auth_manager=SpotifyOAuth("i", "s", "https://example.com/cb",
                                              cache_handler=_mem()))
            Spotify(auth="T")
            # the DEFAULT file cache (.cache in the temp cwd)
            Spotify(auth_manager=SpotifyOAuth("i", "s", LOOPBACK))
            sp.track(T)
            sp.search("q", include_external="audio")
            sp.artist_albums(A, include_groups="single", market="JP")
            sp.playlist_items(P)
            sp.current_user_playlist_create("n")
            sp.playlist_add_items(P, [T])
            sp.current_user_unfollow_playlist(P)
            sp.volume(50)
            sp.seek_track(1000)
            sp.repeat("off")
            sp.shuffle(True)
            sp.start_playback(uris=["spotify:track:" + T])
            RedisCacheHandler(mock.Mock(), key="spotipy:u1")
            MemcacheCacheHandler(mock.Mock(), key="spotipy:u1")
            manager = SpotifyOAuth("i", "s", LOOPBACK, cache_handler=_mem())
            manager.get_token_info()
            manager.get_access_token(as_dict=False)
            manager.get_token_info(login=False)

    def test_every_warning_goes_through_the_helper(self):
        # A raw warnings.warn() has no user-facing stacklevel: route it via
        # spotipy._deprecation so it points at the caller's line.
        package = pathlib.Path(spotipy.__file__).parent
        for path in package.glob("*.py"):
            if path.name == "_deprecation.py":
                continue
            with self.subTest(path.name):
                self.assertIsNone(re.search(r"\bwarnings\.warn\(", path.read_text("utf-8")))

    def test_redis_with_key_raises_no_warning(self):
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            RedisCacheHandler(mock.Mock(), key="k")

    @unittest.skipUnless(os.name == "posix", "symlinks need POSIX in CI")
    def test_symlinked_cache_is_a_log_warning_not_a_python_warning(self):
        with open("real.json", "w") as f:
            json.dump(TOKEN, f)
        os.chmod("real.json", 0o600)
        os.symlink("real.json", ".cache-link")
        handler = CacheFileHandler(cache_path=".cache-link")
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            with self.assertLogs("spotipy.cache_handler", level="WARNING") as logs:
                handler.get_cached_token()
        self.assertEqual(len(logs.records), 1)
        self.assertIn("3.0", logs.output[0])
