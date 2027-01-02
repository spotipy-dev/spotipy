import os
import sys
import unittest
import unittest.mock as mock
import warnings

from spotipy import Spotify, _deprecation


class V3NoticeTest(unittest.TestCase):

    def setUp(self):
        self._saved = _deprecation._notice_shown
        _deprecation._notice_shown = False
        self.addCleanup(setattr, _deprecation, "_notice_shown", self._saved)

    def test_logged_once_on_first_spotify(self):
        with mock.patch.dict(os.environ, {"SPOTIPY_NO_V3_NOTICE": ""}):
            with self.assertLogs("spotipy", level="WARNING") as logs:
                Spotify(auth="T")
                Spotify(auth="T")
        notices = [r for r in logs.output if "spotipy 3.0 is coming" in r]
        self.assertEqual(len(notices), 1)
        if sys.version_info >= (3, 11):
            self.assertIn("pin `spotipy<3`", notices[0])
        else:
            self.assertNotIn("pin `spotipy<3`", notices[0])
        self.assertIn(_deprecation.MIGRATION_GUIDE_URL, notices[0])

    def test_is_not_a_warning(self):
        # Suites that run with -W error must not fail on the notice.
        with mock.patch.dict(os.environ, {"SPOTIPY_NO_V3_NOTICE": ""}):
            with warnings.catch_warnings():
                warnings.simplefilter("error")
                with self.assertLogs("spotipy", level="WARNING"):
                    Spotify(auth="T")

    def test_silenced_by_env_var(self):
        with mock.patch.dict(os.environ, {"SPOTIPY_NO_V3_NOTICE": "1"}):
            with mock.patch.object(_deprecation.logger, "warning") as log:
                Spotify(auth="T")
        log.assert_not_called()

    def test_old_python_is_told_it_stays_on_2x(self):
        with mock.patch.dict(os.environ, {"SPOTIPY_NO_V3_NOTICE": ""}), \
                mock.patch.object(sys, "version_info", (3, 9, 18)):
            with self.assertLogs("spotipy", level="WARNING") as logs:
                Spotify(auth="T")
        self.assertIn("Python 3.9 stays on spotipy 2.x", logs.output[0])
        self.assertNotIn("pin `spotipy<3`", logs.output[0])
