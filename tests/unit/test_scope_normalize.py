"""normalize_scope after niko's 2024 changes (77b2bd9, 5c16cc2)."""

import unittest

from spotipy.oauth2 import SpotifyOAuth
from spotipy.util import normalize_scope


class NormalizeScopeTest(unittest.TestCase):

    def test_comma_string_list_and_tuple_as_in_2_x(self):
        for scope in ("b,a", ["b", "a"], ("b", "a")):
            with self.subTest(scope=scope):
                self.assertEqual(normalize_scope(scope), "a b")

    def test_any_iterable_is_accepted(self):
        self.assertEqual(normalize_scope({"user-read-email", "playlist-read-private"}),
                         "playlist-read-private user-read-email")
        self.assertEqual(normalize_scope(s for s in ("b", "a")), "a b")

    def test_empty_scope_is_none(self):
        for scope in (None, "", [], (), set(), (s for s in ())):
            with self.subTest(scope=scope):
                self.assertIsNone(normalize_scope(scope))

    def test_unsupported_type_raises_type_error(self):
        with self.assertRaises(TypeError):
            normalize_scope(42)

    def test_auth_manager_uses_it(self):
        manager = SpotifyOAuth("i", "s", "http://127.0.0.1:8080/callback",
                               scope={"b", "a"})
        self.assertEqual(manager.scope, "a b")


if __name__ == "__main__":
    unittest.main()
