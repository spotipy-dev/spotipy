import json
import sys
import types
import unittest
from unittest import mock

from spotipy.cache_handler import MemcacheCacheHandler, RedisCacheHandler


class _FakeClient:
    """Minimal stand-in for a redis-py / pymemcache client."""

    def __init__(self, value):
        self.value = value

    def get(self, key):
        return self.value


def _fake_pymemcache():
    module = types.ModuleType("pymemcache")

    class MemcacheError(Exception):
        pass

    module.MemcacheError = MemcacheError
    return module


class RedisCacheHandlerTest(unittest.TestCase):
    def test_gets_valid_token(self):
        token = {"access_token": "ACCESS", "expires_at": 1}
        handler = RedisCacheHandler(_FakeClient(json.dumps(token).encode()))
        self.assertEqual(handler.get_cached_token(), token)

    def test_missing_token_returns_none(self):
        handler = RedisCacheHandler(_FakeClient(None))
        self.assertIsNone(handler.get_cached_token())

    def test_non_json_token_returns_none(self):
        # e.g. another app wrote to the shared default "token_info" key.
        # This should be a cache miss, as with CacheFileHandler, not a crash.
        handler = RedisCacheHandler(_FakeClient(b"not-json{"))
        self.assertIsNone(handler.get_cached_token())


class MemcacheCacheHandlerTest(unittest.TestCase):
    def test_gets_valid_token(self):
        token = {"access_token": "ACCESS", "expires_at": 1}
        handler = MemcacheCacheHandler(_FakeClient(json.dumps(token).encode()))
        with mock.patch.dict(sys.modules, {"pymemcache": _fake_pymemcache()}):
            self.assertEqual(handler.get_cached_token(), token)

    def test_non_json_token_returns_none(self):
        handler = MemcacheCacheHandler(_FakeClient(b"not-json{"))
        with mock.patch.dict(sys.modules, {"pymemcache": _fake_pymemcache()}):
            self.assertIsNone(handler.get_cached_token())


if __name__ == "__main__":
    unittest.main()
