"""P1 "Done when": every 2.27 table row raises under an error filter for
SpotipyV3Warning, and normal 2.x usage raises nothing at all."""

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
from spotipy.cache_handler import (CacheHandler, MemcacheCacheHandler,
                                   MemoryCacheHandler, RedisCacheHandler)
from spotipy.oauth2 import (SpotifyClientCredentials, SpotifyImplicitGrant,
                            SpotifyOAuth, SpotifyPKCE)
from spotipy.util import Retry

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
    creds.get_access_token(as_dict=False, check_cache=False)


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
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            self.sp = Spotify(auth="T")

    def test_every_row_raises_spotipy_v3_warning(self):
        table = rows(self.sp)
        self.assertEqual(len(table), 37)
        for name, trigger in table.items():
            with self.subTest(name):
                _deprecation._warned_keys.clear()
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore", DeprecationWarning)  # Spotify-deprecated
                    warnings.simplefilter("error", SpotipyV3Warning)
                    with self.assertRaises(SpotipyV3Warning):
                        trigger()

    def test_normal_usage_raises_nothing(self):
        with warnings.catch_warnings():
            warnings.simplefilter("error")  # every warning category, not just V3
            sp = Spotify(auth_manager=SpotifyClientCredentials("i", "s", cache_handler=_mem()))
            Spotify(auth_manager=SpotifyOAuth("i", "s", LOOPBACK, cache_handler=_mem()))
            Spotify(auth_manager=SpotifyPKCE("i", LOOPBACK, cache_handler=_mem()))
            Spotify(auth_manager=SpotifyOAuth("i", "s", "https://example.com/cb",
                                              cache_handler=_mem()))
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
            manager.get_access_token(as_dict=True)
            manager.validate_token(manager.cache_handler.get_cached_token())

    def test_every_warning_goes_through_the_helper(self):
        # A raw warnings.warn() has no user-facing stacklevel: route it via
        # spotipy._deprecation so it points at the caller's line.
        package = pathlib.Path(spotipy.__file__).parent
        for path in package.glob("*.py"):
            if path.name == "_deprecation.py":
                continue
            with self.subTest(path.name):
                self.assertIsNone(re.search(r"\bwarnings\.warn\(", path.read_text("utf-8")))
