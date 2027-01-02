"""Types from #1153 (JackDyre), as the 3.0 plan adjusts them."""

import pathlib
import subprocess
import sys
import unittest
import unittest.mock as mock

from spotipy.cache_handler import RedisCacheHandler, TokenInfo

REPO = pathlib.Path(__file__).resolve().parents[2]


class TokenInfoTest(unittest.TestCase):

    def test_scope_and_refresh_token_are_not_required(self):
        # Client-credentials tokens have no refresh_token, and Spotify may omit scope.
        self.assertEqual(TokenInfo.__required_keys__,
                         frozenset({"access_token", "token_type", "expires_in", "expires_at"}))
        self.assertEqual(TokenInfo.__optional_keys__, frozenset({"scope", "refresh_token"}))


class RedisKeywordTest(unittest.TestCase):

    def test_redis_keyword_keeps_its_2_x_name(self):  # D2b: no cosmetic renames
        client = mock.Mock()
        self.assertIs(RedisCacheHandler(redis=client, key="k").redis, client)

    def test_empty_redis_value_is_a_cache_miss(self):
        for value in (b"", "", None):
            with self.subTest(value=value):
                client = mock.Mock()
                client.get.return_value = value
                self.assertIsNone(RedisCacheHandler(redis=client, key="k").get_cached_token())

    def test_importing_spotipy_does_not_import_redis(self):
        code = "import sys, spotipy; print('redis' in sys.modules)"
        result = subprocess.run([sys.executable, "-c", code], cwd=REPO,
                                capture_output=True, text=True)
        self.assertEqual(result.stdout.strip(), "False", result.stderr)


if __name__ == "__main__":
    unittest.main()
