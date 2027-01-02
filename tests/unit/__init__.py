import os

# Keep test runs quiet: the "spotipy 3.0 is coming" notice is logged on the
# first Spotify() in the process. Tests that check it override this variable.
os.environ.setdefault("SPOTIPY_NO_V3_NOTICE", "1")
