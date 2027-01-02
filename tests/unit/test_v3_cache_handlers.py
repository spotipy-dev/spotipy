import importlib
import sys
import unittest
import unittest.mock as mock
import warnings

import spotipy
from spotipy import SpotipyV3Warning
from spotipy.cache_handler import (CacheFileHandler, CacheHandler,
                                   DjangoSessionCacheHandler,
                                   FlaskSessionCacheHandler,
                                   MemcacheCacheHandler, MemoryCacheHandler,
                                   RedisCacheHandler)


def v3_warnings(func, *args, **kwargs):
    """Call func and return the SpotipyV3Warnings it emitted."""
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        func(*args, **kwargs)
    return [w for w in caught if issubclass(w.category, SpotipyV3Warning)]


class CacheHandlerSubclassTest(unittest.TestCase):

    def test_subclass_missing_a_method_cannot_be_instantiated(self):
        class OnlyReads(CacheHandler):
            def get_cached_token(self):
                return None
        with self.assertRaises(TypeError) as ctx:
            OnlyReads()
        self.assertIn("save_token_to_cache", str(ctx.exception))

    def test_delete_cached_token_has_a_default(self):
        class Complete(CacheHandler):
            def get_cached_token(self):
                return {"access_token": "A"}

            def save_token_to_cache(self, token_info):
                raise AssertionError("delete must not write")
        handler = Complete()
        self.assertIsNone(handler.delete_cached_token())
        self.assertEqual(handler.get_cached_token(), {"access_token": "A"})

    def test_complete_subclass_does_not_warn(self):
        def define():
            class Complete(CacheHandler):
                def get_cached_token(self):
                    return None

                def save_token_to_cache(self, token_info):
                    pass

            class Child(Complete):  # inherits both from a complete parent
                pass
        self.assertEqual(v3_warnings(define), [])

    def test_spotipy_handlers_are_complete(self):
        for handler in (CacheFileHandler, MemoryCacheHandler, RedisCacheHandler,
                        MemcacheCacheHandler, DjangoSessionCacheHandler,
                        FlaskSessionCacheHandler):
            for name in ("get_cached_token", "save_token_to_cache"):
                self.assertIsNot(getattr(handler, name), getattr(CacheHandler, name))

    def test_defining_spotipy_handlers_does_not_warn(self):
        # Re-execute the module in a throwaway copy so the classes defined by
        # the rest of the test run stay untouched.
        original = sys.modules.pop("spotipy.cache_handler")
        original_attr = spotipy.cache_handler
        try:
            with warnings.catch_warnings(record=True) as caught:
                warnings.simplefilter("always")
                importlib.import_module("spotipy.cache_handler")
        finally:
            sys.modules["spotipy.cache_handler"] = original
            spotipy.cache_handler = original_attr
        self.assertEqual(
            [w for w in caught if issubclass(w.category, SpotipyV3Warning)], [])
        self.assertIs(spotipy.cache_handler, original)
        self.assertIs(spotipy.cache_handler.CacheHandler, original.CacheHandler)


class SharedKeyCacheTest(unittest.TestCase):

    def test_redis_without_key_warns(self):
        caught = v3_warnings(RedisCacheHandler, mock.Mock())
        self.assertEqual(len(caught), 1)
        self.assertIn("multi-user app must pass key=", str(caught[0].message))
        self.assertIn("still reads the legacy 'token_info' key", str(caught[0].message))
        self.assertEqual(caught[0].filename, __file__)

    def test_memcache_without_key_warns(self):
        caught = v3_warnings(MemcacheCacheHandler, mock.Mock())
        self.assertEqual(len(caught), 1)
        self.assertIn("MemcacheCacheHandler with no key=", str(caught[0].message))
        self.assertEqual(caught[0].filename, __file__)

    def test_with_key_does_not_warn_and_key_is_unchanged(self):
        self.assertEqual(v3_warnings(RedisCacheHandler, mock.Mock(), key="u1"), [])
        self.assertEqual(v3_warnings(MemcacheCacheHandler, mock.Mock(), key="u1"), [])
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", SpotipyV3Warning)
            self.assertEqual(RedisCacheHandler(mock.Mock()).key, "token_info")
