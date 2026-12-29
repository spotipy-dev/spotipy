"""Every public method that takes a Spotify ID accepts every documented form of it.

The docstrings promise "URIs, URLs or IDs". This test calls each method with
each form (the HTTP call is mocked) and checks what would be sent.
"""
import unittest.mock as mock
import warnings

import pytest

from spotipy import Spotify, SpotifyException

ID = "6rqhFgbbKwnb9MLmUQDhG6"
USER = "spotipyuser"


def forms(type_, id_=ID):
    """The documented ways to name one item."""
    out = {
        "bare id": id_,
        "uri": f"spotify:{type_}:{id_}",
        "url": f"https://open.spotify.com/{type_}/{id_}",
        "url intl si": f"https://open.spotify.com/intl-de/{type_}/{id_}?si=abc123",
        "url no scheme": f"open.spotify.com/{type_}/{id_}",
    }
    if type_ == "playlist":
        out["legacy user uri"] = f"spotify:user:someone:playlist:{id_}"
        out["legacy user uri, dotted username"] = f"spotify:user:some.one_1-x:playlist:{id_}"
    if type_ == "user":
        # Older Spotify usernames can contain dots, dashes and underscores,
        # like the live-test account "spotipy-test-user".
        out["username with punctuation"] = "spotipy-test.user_1"
    return out


PLAYLIST_ITEM_METHODS = {"playlist_add_items", "playlist_replace_items",
                         "playlist_remove_all_occurrences_of_items"}


def known_bug(method, type_, form):
    """Cases that fail today, so the suite stays green and each one turns
    into an XPASS failure (strict) once it is fixed. None left for now."""
    return None


# (method, the argument that carries the ID, its type, is it a list,
#  sends a URI (True) or a bare ID (False), other required arguments)
CASES = [
    ("track", "track_id", "track", False, False, {}),
    ("tracks", "tracks", "track", True, False, {}),
    ("artist", "artist_id", "artist", False, False, {}),
    ("artists", "artists", "artist", True, False, {}),
    ("artist_albums", "artist_id", "artist", False, False, {}),
    ("artist_top_tracks", "artist_id", "artist", False, False, {}),
    ("album", "album_id", "album", False, False, {}),
    ("album_tracks", "album_id", "album", False, False, {}),
    ("albums", "albums", "album", True, False, {}),
    ("show", "show_id", "show", False, False, {}),
    ("shows", "shows", "show", True, False, {}),
    ("show_episodes", "show_id", "show", False, False, {}),
    ("episode", "episode_id", "episode", False, False, {}),
    ("episodes", "episodes", "episode", True, False, {}),
    ("get_audiobook", "id", "audiobook", False, False, {}),
    ("get_audiobooks", "ids", "audiobook", True, False, {}),
    ("get_audiobook_chapters", "id", "audiobook", False, False, {}),
    ("playlist", "playlist_id", "playlist", False, False, {}),
    ("playlist_items", "playlist_id", "playlist", False, False, {}),
    ("playlist_cover_image", "playlist_id", "playlist", False, False, {}),
    ("playlist_upload_cover_image", "playlist_id", "playlist", False, False,
     {"image_b64": "aGk="}),
    ("playlist_change_details", "playlist_id", "playlist", False, False, {"name": "x"}),
    ("playlist_reorder_items", "playlist_id", "playlist", False, False,
     {"range_start": 0, "insert_before": 1}),
    ("current_user_unfollow_playlist", "playlist_id", "playlist", False, False, {}),
    ("current_user_follow_playlist", "playlist_id", "playlist", False, True, {}),
    ("playlist_add_items", "items", "track", True, True, {"playlist_id": ID}),
    ("playlist_add_items", "items", "episode", True, True, {"playlist_id": ID}),
    ("playlist_replace_items", "items", "track", True, True, {"playlist_id": ID}),
    ("playlist_replace_items", "items", "episode", True, True, {"playlist_id": ID}),
    ("playlist_remove_all_occurrences_of_items", "items", "track", True, True,
     {"playlist_id": ID}),
    ("playlist_remove_all_occurrences_of_items", "items", "episode", True, True,
     {"playlist_id": ID}),
    ("current_user_saved_albums_add", "albums", "album", True, True, {}),
    ("current_user_saved_albums_delete", "albums", "album", True, True, {}),
    ("current_user_saved_albums_contains", "albums", "album", True, True, {}),
    ("current_user_saved_tracks_add", "tracks", "track", True, True, {}),
    ("current_user_saved_tracks_delete", "tracks", "track", True, True, {}),
    ("current_user_saved_tracks_contains", "tracks", "track", True, True, {}),
    ("current_user_saved_episodes_add", "episodes", "episode", True, True, {}),
    ("current_user_saved_episodes_delete", "episodes", "episode", True, True, {}),
    ("current_user_saved_episodes_contains", "episodes", "episode", True, True, {}),
    ("current_user_saved_shows_add", "shows", "show", True, True, {}),
    ("current_user_saved_shows_delete", "shows", "show", True, True, {}),
    ("current_user_saved_shows_contains", "shows", "show", True, True, {}),
    ("current_user_following_artists", "ids", "artist", True, True, {}),
    ("user_follow_artists", "ids", "artist", True, True, {}),
    ("user_unfollow_artists", "ids", "artist", True, True, {}),
    ("current_user_following_users", "ids", "user", True, True, {}),
    ("user_follow_users", "ids", "user", True, True, {}),
    ("user_unfollow_users", "ids", "user", True, True, {}),
    ("add_to_queue", "uri", "track", False, True, {}),
    ("add_to_queue", "uri", "episode", False, True, {}),
    ("audio_analysis", "track_id", "track", False, False, {}),
    ("audio_features", "tracks", "track", True, False, {}),
]


def param(case, form, value):
    reason = known_bug(case[0], case[2], form)
    marks = [pytest.mark.xfail(strict=True, reason=reason)] if reason else []
    return pytest.param(case, form, value, id=f"{case[0]}[{case[2]}]-{form}", marks=marks)


PARAMS = [
    param(case, form, value)
    for case in CASES
    for form, value in forms(case[2], USER if case[2] == "user" else ID).items()
    # A bare ID doesn't say it is an episode, so in methods that take both
    # tracks and episodes it is a track (by design).
    if not (case[2] == "episode" and case[4] and form == "bare id")
]


def call(method, arg, value, is_list, extra):
    sp = Spotify(auth="TOKEN")
    with mock.patch.object(Spotify, "_internal_call", return_value={}) as internal, \
            warnings.catch_warnings():
        warnings.simplefilter("ignore")
        getattr(sp, method)(**{arg: [value] if is_list else value}, **extra)
    return internal


@pytest.mark.parametrize("case,form,value", PARAMS)
def test_documented_forms_are_accepted(case, form, value):
    method, arg, type_, is_list, sends_uri, extra = case
    id_ = USER if type_ == "user" else ID
    if form == "username with punctuation":
        id_ = value
    internal = call(method, arg, value, is_list, extra)
    sent = str(internal.call_args)
    if sends_uri:
        assert f"spotify:{type_}:{id_}" in sent
    else:
        assert id_ in sent
    assert "open.spotify.com" not in sent
    assert ":playlist:" not in sent or f"spotify:playlist:{id_}" in sent
    assert "spotify:user:some" not in sent


WRONG_TYPE = {"track": "album", "episode": "show", "user": "artist"}


@pytest.mark.parametrize(
    "case", [pytest.param(c, id=f"{c[0]}[{c[2]}]") for c in CASES])
def test_a_url_of_another_type_is_refused(case):
    method, arg, type_, is_list, _, extra = case
    other = WRONG_TYPE.get(type_, "track")
    with pytest.raises(SpotifyException):
        call(method, arg, f"https://open.spotify.com/{other}/{ID}", is_list, extra)


def _uri_case(c):
    # Methods that send URIs pass any spotify: URI through unchanged, so
    # saved_tracks_add(["spotify:album:..."]) saves the album. Tracks and
    # episodes share the playlist item methods on purpose.
    marks = []
    if c[4]:
        marks = [pytest.mark.xfail(
            strict=True, reason="URI-sending methods accept a URI of any type")]
    return pytest.param(c, id=f"{c[0]}[{c[2]}]", marks=marks)


@pytest.mark.parametrize("case", [_uri_case(c) for c in CASES])
def test_a_uri_of_another_type_is_refused(case):
    method, arg, type_, is_list, _, extra = case
    other = WRONG_TYPE.get(type_, "track")
    with pytest.raises(SpotifyException):
        call(method, arg, f"spotify:{other}:{ID}", is_list, extra)
