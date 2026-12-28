import base64

import requests


def get_spotify_playlist(spotify_object, playlist_name, username):
    # GET /users/{id}/playlists is gone for Personal-tier apps; the test user
    # is the current user, so list their playlists through /me/playlists.
    playlists = spotify_object.current_user_playlists()
    while playlists:
        for item in playlists['items']:
            if item['name'] == playlist_name:
                return item
        playlists = spotify_object.next(playlists)


def get_as_base64(url):
    return base64.b64encode(requests.get(url).content).decode("utf-8")
