import errno
import json
import os
import signal
import stat
import tempfile
import unittest
import unittest.mock as mock

from spotipy.cache_handler import CacheFileHandler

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
    def test_read_ignores_symlinked_cache(self):
        target = os.path.join(self.dir.name, "planted.json")
        with open(target, "w") as f:
            json.dump(TOKEN, f)
        os.chmod(target, 0o600)
        os.symlink(target, self.path)
        with self.assertLogs("spotipy.cache_handler", level="WARNING"):
            self.assertIsNone(CacheFileHandler(cache_path=self.path).get_cached_token())

    @unittest.skipUnless(POSIX, "ownership is POSIX-only")
    def test_read_ignores_file_owned_by_someone_else(self):
        with open(self.path, "w") as f:
            json.dump(TOKEN, f)
        fake_stat = os.stat_result((stat.S_IFREG | 0o600, 0, 0, 1,
                                    os.geteuid() + 1, 0, 10, 0, 0, 0))
        with mock.patch("spotipy.cache_handler.os.fstat", return_value=fake_stat):
            with self.assertLogs("spotipy.cache_handler", level="WARNING"):
                self.assertIsNone(CacheFileHandler(cache_path=self.path).get_cached_token())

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
