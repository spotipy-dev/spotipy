"""redis is an optional extra in 3.0 (#869): spotipy imports without it."""

import pathlib
import subprocess
import sys
import unittest
import unittest.mock as mock

from spotipy.cache_handler import RedisCacheHandler

REPO = pathlib.Path(__file__).resolve().parents[2]


class RedisOptionalTest(unittest.TestCase):

    def test_spotipy_imports_without_redis(self):
        code = ("import sys; sys.modules['redis'] = None; "
                "import spotipy; print(spotipy.RedisCacheHandler.__name__)")
        result = subprocess.run([sys.executable, "-c", code], cwd=REPO,
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "RedisCacheHandler")

    def test_handler_without_redis_names_the_extra(self):
        with mock.patch.dict(sys.modules, {"redis": None}):
            with self.assertRaises(ImportError) as ctx:
                RedisCacheHandler(mock.Mock(), key="k")
        self.assertIn('pip install "spotipy[redis]"', str(ctx.exception))

    def test_install_requires_does_not_list_redis(self):
        setup_py = (REPO / "setup.py").read_text(encoding="utf-8")
        install_requires = setup_py.split("install_requires=[", 1)[1].split("]", 1)[0]
        self.assertNotIn("redis", install_requires)
        self.assertIn("'redis': redis_reqs", setup_py)


if __name__ == "__main__":
    unittest.main()
