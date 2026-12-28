"""Log the integration-test user in once and print the token cache for CI.

Run it locally with the test app's credentials, log in as the TEST account in
the browser, then store the printed JSON as the SPOTIPY_TOKEN_CACHE secret.
Refresh tokens expire after 180 days, so repeat this about twice a year.

    SPOTIPY_CLIENT_ID=... SPOTIPY_CLIENT_SECRET=... \\
    SPOTIPY_REDIRECT_URI=http://127.0.0.1:8080/callback \\
    SPOTIPY_CLIENT_USERNAME=<test user id> python tools/seed_test_login.py
"""
import json
import os

from spotipy.oauth2 import SpotifyOAuth

# Every scope tests/integration/user_endpoints asks for.
SCOPES = (
    "playlist-modify-public playlist-read-private ugc-image-upload "
    "user-follow-modify user-follow-read user-library-modify user-library-read "
    "user-read-playback-state user-read-private user-read-recently-played user-top-read"
)

username = os.environ["SPOTIPY_CLIENT_USERNAME"]
cache_path = f".cache-{username}"
auth = SpotifyOAuth(scope=SCOPES, cache_path=cache_path, show_dialog=True)
auth.get_access_token(as_dict=False)
with open(cache_path) as f:
    print(json.dumps(json.load(f)))
print(f"\nStore the line above as the SPOTIPY_TOKEN_CACHE secret. Local copy: {cache_path}")
