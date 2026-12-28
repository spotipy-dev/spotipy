import errno
import json
import os
import signal
import stat
import sys
import tempfile
import types
import unittest
import unittest.mock as mock

from spotipy.cache_handler import (CacheFileHandler, MemcacheCacheHandler,
                                   RedisCacheHandler)

POSIX = os.name == "posix"
TOKEN = {"access_token": "ACCESS", "refresh_token": "REFRESH", "expires_at": 1}


class CacheFileHandlerTest(unittest.TestCase):

    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.dir.name, ".cache")

    def tearDown(self):
        self.dir.cleanup()

    def test_round_trip(self):
        handler = CacheFileHandler(cache_path=self.path)
        handler.save_token_to_cache(TOKEN)
        self.assertEqual(handler.get_cached_token(), TOKEN)

    @unittest.skipUnless(POSIX, "file modes are POSIX-only")
    def test_new_file_is_0600_even_with_permissive_umask(self):
        old = os.umask(0o000)
        try:
            CacheFileHandler(cache_path=self.path).save_token_to_cache(TOKEN)
        finally:
            os.umask(old)
        self.assertEqual(stat.S_IMODE(os.stat(self.path).st_mode), 0o600)

    def test_no_temp_files_left_behind(self):
        CacheFileHandler(cache_path=self.path).save_token_to_cache(TOKEN)
        self.assertEqual(os.listdir(self.dir.name), [".cache"])

    @unittest.skipUnless(POSIX, "symlinks need POSIX in CI")
    def test_write_replaces_planted_symlink_instead_of_following_it(self):
        target = os.path.join(self.dir.name, "victim.txt")
        with open(target, "w") as f:
            f.write("original")
        os.symlink(target, self.path)
        CacheFileHandler(cache_path=self.path).save_token_to_cache(TOKEN)
        with open(target) as f:
            self.assertEqual(f.read(), "original")
        self.assertFalse(os.path.islink(self.path))

    @unittest.skipUnless(POSIX, "symlinks need POSIX in CI")
    def test_read_follows_symlinked_cache_with_one_warning(self):
        target = os.path.join(self.dir.name, "real.json")
        with open(target, "w") as f:
            json.dump(TOKEN, f)
        os.chmod(target, 0o600)
        os.symlink(target, self.path)
        handler = CacheFileHandler(cache_path=self.path)
        with self.assertLogs("spotipy.cache_handler", level="WARNING") as logs:
            self.assertEqual(handler.get_cached_token(), TOKEN)
        self.assertEqual(len(logs.records), 1)
        self.assertIn(self.path, logs.output[0])
        self.assertIn("symlink", logs.output[0])
        self.assertIn("3.0", logs.output[0])
        self.assertIn("cache_path", logs.output[0])

    @unittest.skipUnless(POSIX, "symlinks need POSIX in CI")
    def test_save_after_reading_symlink_leaves_target_untouched(self):
        target = os.path.join(self.dir.name, "real.json")
        with open(target, "w") as f:
            json.dump(TOKEN, f)
        os.chmod(target, 0o600)
        os.symlink(target, self.path)
        handler = CacheFileHandler(cache_path=self.path)
        with self.assertLogs("spotipy.cache_handler", level="WARNING"):
            handler.get_cached_token()
        handler.save_token_to_cache({"access_token": "NEW"})
        with open(target) as f:
            self.assertEqual(json.load(f), TOKEN)
        self.assertFalse(os.path.islink(self.path))
        self.assertEqual(handler.get_cached_token(), {"access_token": "NEW"})

    @unittest.skipUnless(POSIX, "ownership is POSIX-only")
    def test_read_uses_foreign_owned_file_with_warning(self):
        with open(self.path, "w") as f:
            json.dump(TOKEN, f)
        fake_stat = os.stat_result((stat.S_IFREG | 0o600, 0, 0, 1,
                                    os.geteuid() + 1, 0, 10, 0, 0, 0))
        with mock.patch("spotipy.cache_handler.os.fstat", return_value=fake_stat):
            with mock.patch("spotipy.cache_handler.os.fchmod") as fchmod:
                with self.assertLogs("spotipy.cache_handler", level="WARNING") as logs:
                    token = CacheFileHandler(cache_path=self.path).get_cached_token()
        self.assertEqual(token, TOKEN)
        fchmod.assert_not_called()
        self.assertEqual(len(logs.records), 1)
        self.assertIn(self.path, logs.output[0])
        self.assertIn("3.0", logs.output[0])

    @unittest.skipUnless(POSIX, "ownership is POSIX-only")
    def test_read_refuses_foreign_owned_group_writable_file(self):
        with open(self.path, "w") as f:
            json.dump(TOKEN, f)
        fake_stat = os.stat_result((stat.S_IFREG | 0o664, 0, 0, 1,
                                    os.geteuid() + 1, 0, 10, 0, 0, 0))
        with mock.patch("spotipy.cache_handler.os.fstat", return_value=fake_stat):
            with self.assertLogs("spotipy.cache_handler", level="WARNING") as logs:
                self.assertIsNone(CacheFileHandler(cache_path=self.path).get_cached_token())
        self.assertIn(self.path, logs.output[0])
        self.assertIn("owned by the user running spotipy", logs.output[0])

    @unittest.skipUnless(POSIX, "ownership is POSIX-only")
    def test_in_place_write_refuses_foreign_owned_file(self):
        with open(self.path, "w") as f:
            f.write("original")
        fake_stat = os.stat_result((stat.S_IFREG | 0o600, 0, 0, 1,
                                    os.geteuid() + 1, 0, 10, 0, 0, 0))
        busy = OSError(errno.EBUSY, "Device or resource busy")
        with mock.patch("spotipy.cache_handler.os.replace", side_effect=busy), \
                mock.patch("spotipy.cache_handler.os.fstat", return_value=fake_stat):
            with self.assertLogs("spotipy.cache_handler", level="WARNING") as logs:
                CacheFileHandler(cache_path=self.path).save_token_to_cache(TOKEN)
        with open(self.path) as f:
            self.assertEqual(f.read(), "original")
        self.assertIn("owned by another user", logs.output[0])
        self.assertIn(self.path, logs.output[0])

    def _planted_symlink(self):
        target = os.path.join(self.dir.name, "victim.txt")
        with open(target, "w") as f:
            f.write("original")
        os.symlink(target, self.path)
        return target

    @unittest.skipUnless(POSIX, "symlinks need POSIX in CI")
    def test_ebusy_fallback_never_writes_through_symlink(self):
        target = self._planted_symlink()
        busy = OSError(errno.EBUSY, "Device or resource busy")
        handler = CacheFileHandler(cache_path=self.path)
        with mock.patch("spotipy.cache_handler.os.replace", side_effect=busy):
            with self.assertLogs("spotipy.cache_handler", level="WARNING") as logs:
                handler.save_token_to_cache(TOKEN)
                handler.save_token_to_cache(TOKEN)
        with open(target) as f:
            self.assertEqual(f.read(), "original")
        self.assertEqual(len(logs.records), 1)
        self.assertIn("symlink", logs.output[0])
        self.assertIn(self.path, logs.output[0])
        self.assertIn("cache_path", logs.output[0])
        self.assertNotIn("Couldn't write", logs.output[0])

    @unittest.skipUnless(POSIX, "symlinks need POSIX in CI")
    def test_eacces_fallback_never_writes_through_symlink(self):
        target = self._planted_symlink()
        denied = OSError(errno.EACCES, "Permission denied")
        with mock.patch("spotipy.cache_handler.tempfile.mkstemp", side_effect=denied):
            with self.assertLogs("spotipy.cache_handler", level="WARNING") as logs:
                CacheFileHandler(cache_path=self.path).save_token_to_cache(TOKEN)
        with open(target) as f:
            self.assertEqual(f.read(), "original")
        self.assertEqual(len(logs.records), 1)
        self.assertIn("symlink", logs.output[0])
        self.assertNotIn("Couldn't write", logs.output[0])

    @unittest.skipUnless(POSIX, "file modes are POSIX-only")
    def test_group_writable_cache_is_fixed_and_used(self):
        with open(self.path, "w") as f:
            json.dump(TOKEN, f)
        os.chmod(self.path, 0o664)
        with self.assertLogs("spotipy.cache_handler", level="WARNING"):
            self.assertEqual(CacheFileHandler(cache_path=self.path).get_cached_token(), TOKEN)
        self.assertEqual(stat.S_IMODE(os.stat(self.path).st_mode), 0o600)

    @unittest.skipUnless(POSIX, "file modes are POSIX-only")
    def test_chmod_refused_still_returns_token_with_warning(self):
        with open(self.path, "w") as f:
            json.dump(TOKEN, f)
        os.chmod(self.path, 0o664)
        refused = OSError(errno.EPERM, "Operation not permitted")
        with mock.patch("spotipy.cache_handler.os.fchmod", side_effect=refused):
            with self.assertLogs("spotipy.cache_handler", level="WARNING"):
                self.assertEqual(
                    CacheFileHandler(cache_path=self.path).get_cached_token(), TOKEN)

    @unittest.skipUnless(POSIX, "FIFOs are POSIX-only")
    def test_read_ignores_fifo_without_hanging(self):
        os.mkfifo(self.path)
        self._alarm()
        with self.assertLogs("spotipy.cache_handler", level="WARNING"):
            self.assertIsNone(CacheFileHandler(cache_path=self.path).get_cached_token())

    @unittest.skipUnless(POSIX, "FIFOs are POSIX-only")
    def test_in_place_write_to_fifo_does_not_hang_or_raise(self):
        os.mkfifo(self.path)
        self._alarm()
        busy = OSError(errno.EBUSY, "Device or resource busy")
        with mock.patch("spotipy.cache_handler.os.replace", side_effect=busy):
            with self.assertLogs("spotipy.cache_handler", level="WARNING"):
                CacheFileHandler(cache_path=self.path).save_token_to_cache(TOKEN)

    def _alarm(self):
        def boom(*_):
            raise AssertionError("blocked on FIFO")
        old = signal.signal(signal.SIGALRM, boom)
        signal.alarm(5)
        self.addCleanup(signal.signal, signal.SIGALRM, old)
        self.addCleanup(signal.alarm, 0)

    def test_bind_mounted_file_written_in_place(self):
        handler = CacheFileHandler(cache_path=self.path)
        handler.save_token_to_cache({"access_token": "OLD"})
        busy = OSError(errno.EBUSY, "Device or resource busy")
        with mock.patch("spotipy.cache_handler.os.replace", side_effect=busy):
            handler.save_token_to_cache(TOKEN)
        self.assertEqual(handler.get_cached_token(), TOKEN)
        self.assertEqual(os.listdir(self.dir.name), [".cache"])

    def test_unwritable_directory_updates_existing_file_in_place(self):
        handler = CacheFileHandler(cache_path=self.path)
        handler.save_token_to_cache({"access_token": "OLD"})
        denied = OSError(errno.EACCES, "denied")
        with mock.patch("spotipy.cache_handler.tempfile.mkstemp", side_effect=denied):
            handler.save_token_to_cache(TOKEN)
        self.assertEqual(handler.get_cached_token(), TOKEN)

    def test_unwritable_directory_without_file_warns(self):
        denied = OSError(errno.EACCES, "denied")
        with mock.patch("spotipy.cache_handler.tempfile.mkstemp", side_effect=denied):
            with self.assertLogs("spotipy.cache_handler", level="WARNING"):
                CacheFileHandler(cache_path=self.path).save_token_to_cache(TOKEN)
        self.assertFalse(os.path.exists(self.path))

    def test_missing_directory_warns_and_does_not_raise(self):
        path = os.path.join(self.dir.name, "missing", ".cache")
        with self.assertLogs("spotipy.cache_handler", level="WARNING"):
            CacheFileHandler(cache_path=path).save_token_to_cache(TOKEN)

    def test_missing_file_returns_none_without_warning(self):
        with self.assertNoLogs("spotipy.cache_handler", level="WARNING") \
                if hasattr(self, "assertNoLogs") else _nullcontext():
            self.assertIsNone(CacheFileHandler(cache_path=self.path).get_cached_token())

    def test_corrupt_json_returns_none(self):
        with open(self.path, "w") as f:
            f.write("{not json")
        if POSIX:
            os.chmod(self.path, 0o600)
        with self.assertLogs("spotipy.cache_handler", level="WARNING"):
            self.assertIsNone(CacheFileHandler(cache_path=self.path).get_cached_token())


class _nullcontext:
    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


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
