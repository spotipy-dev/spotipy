import unittest

from spotipy.exceptions import SpotifyOauthError, SpotifyStateError


class OauthErrorTest(unittest.TestCase):

    def test_extra_kwargs_become_attributes_without_crashing(self):
        err = SpotifyOauthError("boom", error="invalid_grant",
                                error_description="expired", status=400)
        self.assertEqual(str(err), "boom")
        self.assertEqual(err.error, "invalid_grant")
        self.assertEqual(err.status, 400)


class StateErrorTest(unittest.TestCase):

    def test_missing_states_do_not_crash(self):
        err = SpotifyStateError(None, None)
        self.assertEqual(str(err), "Expected None but received None")

    def test_sets_parent_attributes(self):
        err = SpotifyStateError("a", "b")
        self.assertEqual(str(err), "Expected a but received b")
        self.assertIsNone(err.error)
        self.assertIsNone(err.error_description)
        self.assertEqual((err.local_state, err.remote_state), ("a", "b"))

    def test_is_still_an_oauth_error(self):
        self.assertIsInstance(SpotifyStateError("a", "b"), SpotifyOauthError)
