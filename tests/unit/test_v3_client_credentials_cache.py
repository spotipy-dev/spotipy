import os
import tempfile
import unittest
import unittest.mock as mock
import warnings

import requests

from spotipy import Spotify, SpotipyV3Warning, _deprecation
from spotipy.cache_handler import CacheFileHandler, MemoryCacheHandler
from spotipy.oauth2 import SpotifyClientCredentials


def v3_warnings(func, *args, **kwargs):
    """Call func and return the SpotipyV3Warnings it emitted."""
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        func(*args, **kwargs)
    return [w for w in caught if issubclass(w.category, SpotipyV3Warning)]


def _token_session():
    session = mock.Mock(spec=requests.Session)
    response = mock.Mock()
    response.raise_for_status.return_value = None
    response.json.side_effect = lambda: {"access_token": "A", "expires_in": 3600,
                                         "token_type": "Bearer"}
    session.post.return_value = response
    return session


class ClientCredentialsFileCacheTest(unittest.TestCase):

    def setUp(self):
        _deprecation._warned_keys.clear()
        self.addCleanup(_deprecation._warned_keys.clear)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        cwd = os.getcwd()
        os.chdir(tmp.name)  # the default CacheFileHandler writes ./.cache
        self.addCleanup(os.chdir, cwd)

    def test_default_file_cache_warns_once_per_process(self):
        def two_managers_two_tokens():
            for _ in range(2):
                creds = SpotifyClientCredentials("id", "secret",
                                                 requests_session=_token_session())
                creds.get_access_token(as_dict=False, check_cache=False)
                creds.get_access_token(as_dict=False, check_cache=False)
        caught = v3_warnings(two_managers_two_tokens)
        self.assertEqual(len(caught), 1)
        self.assertIn("cache_handler=CacheFileHandler(...)", str(caught[0].message))
        self.assertIn("cache_handler=MemoryCacheHandler()", str(caught[0].message))
        self.assertEqual(caught[0].filename, __file__)
        self.assertTrue(os.path.exists(".cache"))  # still written, as in 2.26

    def test_explicit_cache_handler_does_not_warn(self):
        for handler in (MemoryCacheHandler(), CacheFileHandler(cache_path=".cache")):
            creds = SpotifyClientCredentials("id", "secret", requests_session=_token_session(),
                                             cache_handler=handler)
            self.assertEqual(
                v3_warnings(creds.get_access_token, as_dict=False, check_cache=False), [])

    def test_through_spotify_points_at_the_api_call(self):
        sp = Spotify(auth_manager=SpotifyClientCredentials(
            "id", "secret", requests_session=_token_session()))
        with mock.patch.object(sp._session, "request") as request:
            request.return_value.json.return_value = {}
            caught = v3_warnings(sp.track, "4u7EnebtmKWzUH433cf5Qv")
        self.assertEqual(len(caught), 1)
        self.assertEqual(caught[0].filename, __file__)
