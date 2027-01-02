# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## Unreleased
Add your changes below.

2.27 prepares for 3.0. Nothing is removed; a few behaviours change, listed under "Behaviour changes". See the [3.0 migration guide](https://spotipy.readthedocs.io/en/latest/migrating-to-v3.html).
Run your code with warnings shown: every `SpotipyV3Warning` names what to use instead.

### Added
- `get_token_info()` on `SpotifyClientCredentials`, `SpotifyOAuth` and `SpotifyPKCE`: returns the token dict. In 3.0, `get_access_token()` returns only the token string.
- `SpotifyOAuthError`, the same class as `SpotifyOauthError`, spelled like `SpotifyOAuth`. Both names keep working.
- Docs: "Endpoints and app tiers", listing which methods Spotify refuses on Personal-tier apps (tested live) and which fields newer Personal apps don't receive.
- `spotipy.SpotipyV3Warning` (a `FutureWarning`, so shown by default): emitted for almost everything that changes or is removed in spotipy 3.0. It points at your line and names the replacement.
- A one-time "spotipy 3.0 is coming" notice, logged at WARNING (not a Python warning) when the first `Spotify` client is created. Set `SPOTIPY_NO_V3_NOTICE=1` to hide it.
- `SpotifyOAuth` and `SpotifyPKCE` default to the redirect URI `http://127.0.0.1:8080/callback` when neither `redirect_uri=` nor `SPOTIPY_REDIRECT_URI` is set (before, this raised). An empty `SPOTIPY_REDIRECT_URI` is not replaced by the default.
- Before a login opens the browser, spotipy prints the exact redirect URI to stderr and where to register it. If the port is busy, the error says how to pick another (keeping your path, and never a port above 65535).
- `auth_timeout=` on `SpotifyOAuth` and `SpotifyPKCE`: stop waiting for the browser login after that many seconds. The default, `None`, waits forever as before.
- When `state` isn't given, the logins spotipy runs itself (local server, pasted URL) send and check a random `state`, masked in spotipy's log lines (`SpotifyImplicitGrant` masks it too). Web apps that call `get_access_token(code=...)` are unaffected.
- `Spotify(max_retry_after=...)`: on a 429 whose `Retry-After` is longer, raise the new `SpotifyRateLimitError` (a `SpotifyException` with `.retry_after`) instead of sleeping. The default, `None`, keeps sleeping as before.
- `market=` on `artist_albums()` and `artist_top_tracks()`, replacing `country=` (appended last, so positional calls are unchanged). Passing both raises `TypeError`.
- `get_token_info(login=False)` on `SpotifyOAuth` and `SpotifyPKCE`: returns the cached token (refreshed if expired), or `None` when the user isn't logged in (or removed the app's access), without opening a browser. `SpotifyClientCredentials.get_token_info()` accepts `login=` too.
- `search(include_external="audio")`, Spotify's parameter for externally hosted audio (from Niko's `feature/refresh-endpoints` branch).

### Changed
- `SpotipyV3Warning` for the 3.0 clean-ups: `get_access_token()` relying on its dict return (use `get_token_info()`, or `as_dict=False`), `me()` (use `current_user()`), `search_markets()` (use `search(..., market=...)`), reading `SpotifyException.code` (use `http_status`), and `SpotifyPKCE.get_pkce_handshake_parameters()` (not needed).
- `artist_top_tracks`, `user`, `user_playlists`, `new_releases`, `category` and `categories` no longer warn "deprecated by Spotify": Spotify doesn't deprecate them, it limits them to Business-tier apps and to Personal apps created before Feb 2026. The methods are unchanged. The 8 endpoints Spotify does deprecate keep their warning. See the new "Endpoints and app tiers" docs page.
- The local login server wakes up every second, so Ctrl+C works on Windows (#957), and it keeps waiting through stray requests such as `/favicon.ico`.
- The local login server drops a silent connection after 5 s instead of blocking on it.
- Warnings for Spotify-deprecated endpoints (`audio_features`, `recommendations`, `featured_playlists`, ...) stay `DeprecationWarning` and now say "deprecated by Spotify and may stop working; this method remains available in spotipy 3.0".
- Every warning spotipy raises itself (`SpotipyV3Warning`, and the deprecated-by-Spotify `DeprecationWarning`) now points at your code (correct `stacklevel`) instead of into spotipy.
- `Spotify(client_credentials_manager=...)` and `Spotify(oauth_manager=...)` emit `SpotipyV3Warning`: use `auth_manager=`.
- `country=` on `artist_albums()`/`artist_top_tracks()` and `artist_albums(album_type=...)` emit `SpotipyV3Warning`.
- The 12 alias methods (`playlist_tracks` and the `user_playlist*` aliases), `user_playlist_create`, `user_playlist(user)` without a playlist ID and `user_playlist_remove_specific_occurrences_of_tracks` emit `SpotipyV3Warning` naming the replacement.
- `SpotifyImplicitGrant(...)`, `util.prompt_for_user_token()` and `get_cached_token()`/`_save_token_info()` on auth managers emit `SpotipyV3Warning`.
- A `localhost` or non-loopback `http://` redirect URI emits `SpotipyV3Warning` when `SpotifyOAuth`/`SpotifyPKCE` is created (it used to be a log line at login).
- A URI of another type passed to a method that sends URIs (for example an album URI to `current_user_saved_tracks_add()`) emits `SpotipyV3Warning`: it is still sent in 2.x, and refused in 3.0. Tracks and episodes stay interchangeable in the playlist item methods and `add_to_queue()`.
- `SpotifyClientCredentials` writing its default cache file emits `SpotipyV3Warning` once per process: 3.0 keeps these tokens in memory (pass `cache_handler=MemoryCacheHandler()` to switch now).
- `SpotipyV3Warning` when `get_access_token(code)` or `get_token_info(code)` ignores the `code` because a token is cached. In an app with several users that token can belong to someone else, so 3.0 always exchanges the `code`; pass `check_cache=False` to do that now.
- `SpotipyV3Warning` for more 3.0 clean-ups: `current_user_playing_track()` (use `currently_playing()`, the same endpoint), `current_user_saved_items()` skipping an item that isn't a URI and `playlist_change_details()` ignoring a value of the wrong type (3.0 raises), and `audio_features()`, which returns Spotify's `{"audio_features": [...]}` in 3.0, like `tracks()`.
- Removed stale warnings: `cache_path=`/`username=` on the auth managers (they stay in 3.0).
- Retrying a POST/PUT/DELETE after a 5xx emits `SpotipyV3Warning` once per process: 3.0 retries 5xx for GET only.
- Invalid player arguments (`start_playback`, `seek_track`, `repeat`, `volume`, `shuffle`) are still ignored, and now emit `SpotipyV3Warning` (in place of the log line): 3.0 raises `ValueError`.
- Sleeping more than 60 s for a `Retry-After` on a 429 emits `SpotipyV3Warning` once per process: 3.0 raises `SpotifyRateLimitError` instead.
- The "Retry will occur after" log line appears only when a retry really happens, not when `SpotifyRateLimitError` is raised or the retries are used up.
- A `CacheHandler` subclass that doesn't implement both `get_cached_token` and `save_token_to_cache` emits `SpotipyV3Warning` when the class is defined, and so do `RedisCacheHandler`/`MemcacheCacheHandler` without `key=`.

### Behaviour changes
- `artist_top_tracks(country=None)` (an explicit `None`, which sent no market before) now sends `US`, like the default.
- `SpotifyOAuth()` and `SpotifyPKCE()` without any redirect URI (no `redirect_uri=`, no `SPOTIPY_REDIRECT_URI`) no longer raise: they use `http://127.0.0.1:8080/callback`.
- The logins spotipy runs itself (local server, pasted URL) now send a random `state` and check it when the browser comes back, unless you passed your own `state`. A login that comes back with no `state` at all (a pasted URL, or the local callback after you opened your own `get_authorize_url()`) is still accepted, with a `SpotipyV3Warning` (3.0 refuses it); a different `state` raises `SpotifyStateError`.
- A login now prints the redirect URI, the login URL and a "Waiting for authentication..." line to stderr. The login URL in the logs has its `state` masked, so use the printed one.
- `DeprecationWarning`s for Spotify-deprecated endpoints now point at your code instead of into spotipy, so Python shows them in plain scripts (it hides `DeprecationWarning`s raised outside `__main__`).
- A subclass that overrides `get_authorize_url()` or `_open_auth_url()` without a `state` parameter keeps the 2.26 login (no generated `state`) and gets a `SpotipyV3Warning`: spotipy 3.0 passes `state` to both, so the override must accept it.
- If you subclass `SpotifyOAuth`/`SpotifyPKCE`/`SpotifyImplicitGrant` and override `get_authorize_url` or `_open_auth_url` with a `state` parameter, forward it (for example to `super()`): the logins spotipy runs itself now pass a generated `state` and check it on the callback, so an override that drops it makes the login fail with `SpotifyStateError`. Test mocks of these methods now receive the `state` argument too.

### Fixed
- `get_access_token(code)` and `get_token_info(code)` exchange the `code` when the cached refresh token was revoked, instead of raising `invalid_grant` (#711).
- `additional_types=` accepts a string as well as a list in `playlist()`, `playlist_items()`, `current_playback()` and `currently_playing()`. A string such as `"episode"` was sent as `e,p,i,s,o,d,e`, and a list given to the last two was sent as repeated parameters. `include_groups=` on `artist_albums()` and `type=` on `search()` and `search_markets()` accept a list too.
- Docs import from `spotipy` directly (`from spotipy import SpotifyOAuth`), which works in 2.x and 3.0. The `spotipy.oauth2` and `spotipy.cache_handler` modules are removed in 3.0.
- `current_user_unfollow_playlist()` and `current_user_saved_episodes_contains()` now use the `/me/library` endpoints, like the other library methods since 2.26.0.
- `playlist_add_items()`, `playlist_replace_items()`, `playlist_remove_all_occurrences_of_items()` and `playlist_remove_specific_occurrences_of_items()` accept episode URLs instead of raising "Unexpected Spotify URL type." (#1258)
- Legacy `spotify:user:<username>:playlist:<id>` URIs are accepted where a playlist ID is expected (#1256), also when the username contains `.`, `-` or `_`. Methods that send URIs send them as `spotify:playlist:<id>`.
- `add_to_queue()` accepts episode URLs (a bare ID is still taken as a track).
- `current_user_following_users()`, `user_follow_users()` and `user_unfollow_users()` accept `spotify:user:` URIs, as documented, and usernames with `.`, `-` or `_` (older accounts) in every form.
- `SpotifyOAuth` stores the scopes that Spotify reports for a token, as `SpotifyPKCE` does, instead of the scopes that the current app asked for. Before, when an app that needs fewer scopes refreshed a shared cached token, the other apps had to log in again (#1260).
- `album_tracks()`, `show_episodes()`, `me()` and `current_user()` no longer add a trailing slash to the URL (#1263).

## [2.26.1] - 2026-12-28

### Security

- The token cache file is now written atomically with 0600 permissions from the start (no window where it is readable by others), and writes never follow a planted symlink: the symlink is replaced by a regular file. Reading still works through a symlinked or foreign-owned cache, with a warning; both will be refused in spotipy 3.0. Reads refuse non-regular files and foreign-owned files that are writable by others, and a cache we own that others can read or write is restricted to 0600. See GHSA-8792-vxc9-gpgv. If you deliberately symlinked your cache file, pass the real path as `cache_path`. The cache file should be owned by the user running spotipy (for example, when running with `sudo` or as root in Docker against a user's cache file, fix the ownership or point `cache_path` at a file that user owns).

### Behaviour changes

- `artist_top_tracks()` now really sends its default `market=US`, so results may differ.
- `artist_albums(country=...)` results are now filtered to that market and no longer include `available_markets`.

### Added
- Added regression tests for artist album pagination defaults and overrides

### Fixed
- DEBUG logging no longer includes bearer tokens, the client-secret Basic header, authorization codes, refresh tokens or PKCE verifiers.
- `SpotifyOauthError` no longer crashes when given extra keyword arguments, and `SpotifyStateError` no longer crashes when a state is missing and now sets `error`/`error_description`.
- `SpotifyStateError` and `SpotifyOauthError` messages are now just the message: `str(e)` and `e.args` no longer include the error/description tuple.
- `playlist_is_following()` no longer raises `TypeError` on every call (#1211).
- `artist_albums(country=...)` and `artist_top_tracks(country=...)` now send `market=` to Spotify. Spotify silently ignored `country`, so the filter never applied.
- Token requests (client credentials, authorization code and PKCE) no longer force `verify=True`, so a custom `requests_session.verify` (e.g. a corporate CA bundle) is respected (#1222).
- `artist_albums()` default `limit` is now 10, Spotify's maximum since February 2026 (#1232).
- `python_requires` now accepts Python 3.8.0 (`>=3.8` instead of `>3.8`).
- User ids are now URL-encoded as a single path segment in `user`, `user_playlist` (without a playlist id), `user_playlists`, `user_playlist_create` and `user_playlist_remove_specific_occurrences_of_tracks`, and `""`, `"."` and `".."` raise `SpotifyException` (400). Before, a value such as `"../me"` could reach a different endpoint. Thanks to Nuryudi BREAKDOWN (bakayaroww) for the report.
- Tutorial: mention that the Web API requires a Premium subscription (#1233).
- `SpotifyPKCE` reuses a cached token without a scope field when no scopes were requested, instead of asking to log in every time (#864).
- When retries run out, the final HTTP status and Spotify's error message are kept, instead of a generic 429 (#805).
- `RedisCacheHandler` and `MemcacheCacheHandler` treat a cached value that isn't valid JSON as a cache miss instead of crashing (#1245).

## [2.26.0] - 2026-03-03

### Added
- Created generic methods to get user saved items

### Fixed
- Updated `/tracks` endpoints to `/items`
- Switching IDs to URIs to use `/me/library` endpoint
- Fixed playlist limit to 50 (according to API)
- Added warnings for deprecated methods

### Removed

## [2.25.2] - 2025-11-26

### Added

- Adds `additional_types` parameter to retrieve currently playing episode
- Add deprecation warnings to documentation

### Fixed

- Fixed dead link in README.md
- Corrected Spotify/Spotipy typo in documentation
- Sanitize HTML error message output for OAuth flow: https://github.com/spotipy-dev/spotipy/security/advisories/GHSA-r77h-rpp9-w2xm

## [2.25.1] - 2025-02-27

### Added

- Added examples for audiobooks, shows and episodes methods to examples directory

### Fixed

- Fixed scripts in examples directory that didn't run correctly
- Updated documentation for `Client.current_user_top_artists` to indicate maximum number of artists limit
- Set auth cache file permissions to `600`: https://github.com/spotipy-dev/spotipy/security/advisories/GHSA-pwhh-q4h6-w599
- Fixed `__del__` methods by preventing garbage collection for `requests.Session`
- Improved retry warning by using `logger` instead of `logging` and making sure that `retry_header` is an int

### Changed

- Updated get_cached_token and save_token_to_cache methods to utilize Python's Context Management Protocol
- Added except clause to get_cached_token method to handle json decode errors
- Added warnings and updated docs due to Spotify's deprecation of HTTP and "localhost" redirect URIs
- Use newer string formatters (<https://pyformat.info>)
- Marked `recommendation_genre_seeds` as deprecated

## [2.25.0] - 2025-03-01

### Added

- Added unit tests for queue functions
- Added detailed function docstrings to 'util.py', including descriptions and special sections that lists arguments, returns, and raises.
- Updated order of instructions for Python and pip package manager installation in TUTORIAL.md
- Updated TUTORIAL.md instructions to match current layout of Spotify Developer Dashboard
- Added test_artist_id, test_artist_url, and test_artists_mixed_ids to non_user_endpoints test.py
- Added rate/request limit to FAQ
- Added custom `urllib3.Retry` class for printing a warning when a rate/request limit is reached.
- Added `personalized_playlist.py`, `track_recommendations.py`, and `audio_features_analysis.py` to `/examples`.
- Discord badge in README
- Added `SpotifyBaseException` and moved all exceptions to `exceptions.py`
- Marked the following methods as deprecated:
  - artist_related_artists
  - recommendations
  - audio_features
  - audio_analysis
  - featured_playlists
  - category_playlists
- Added FAQ entry for inaccessible playlists
- Workflow to check for f-strings

### Changed

- Split test and lint workflows
- Updated get_cached_token and save_token_to_cache methods to utilize Python's Context Management Protocol
- Added except clause to get_cached_token method to handle json decode errors

### Fixed

- Audiobook integration tests
- Edited docstrings for certain functions in client.py for functions that are no longer in use and have been replaced.
- `current_user_unfollow_playlist()` now supports playlist IDs, URLs, and URIs rather than previously where it only supported playlist IDs.

### Removed

- `mock` no longer listed as a test dependency. Only built-in `unittest.mock` is actually used.

## [2.24.0] - 2024-05-30

### Added

- Added `MemcacheCacheHandler`, a cache handler that stores the token info using pymemcache.
- Added support for audiobook endpoints: `get_audiobook`, `get_audiobooks`, and `get_audiobook_chapters`.
- Added integration tests for audiobook endpoints.
- Added `update` field to `current_user_follow_playlist`.

### Changed

- Updated get_cached_token and save_token_to_cache methods to utilize Python's Context Management Protocol
- Added except clause to get_cached_token method to handle json decode errors

- Fixed error obfuscation when Spotify class is being inherited and an error is raised in the Child's `__init__`
- Replaced `artist_albums(album_type=...)` with `artist_albums(include_groups=...)` due to an API change.
- Updated `_regex_spotify_url` to ignore `/intl-<countrycode>` in Spotify links
- Improved README, docs and examples

### Fixed

- Readthedocs build
- Split `test_current_user_save_and_usave_tracks` unit test

### Removed

- Drop support for EOL Python 3.7

## [2.23.0] - 2023-04-07

### Added

- Added optional `encoder_cls` argument to `CacheFileHandler`, which overwrite default encoder for token before writing to disk
- Integration tests for searching multiple types in multiple markets (non-user endpoints)
- Publish to PyPI action

### Fixed

- Fixed the regex for matching playlist URIs with the format spotify:user:USERNAME:playlist:PLAYLISTID.
- `search_markets` now factors the counts of all types in the `total` rather than just the first type ([#534](https://github.com/spotipy-dev/spotipy/issues/534))

## [2.22.1] - 2023-01-23

### Added

- Add alternative module installation instruction to README
- Added Comment to README - Getting Started for user to add URI to app in Spotify Developer Dashboard.
- Added playlist_add_tracks.py to example folder

### Changed

- Modified docstring for playlist_add_items() to accept "only URIs or URLs",
  with intended deprecation for IDs in v3

### Fixed

- Path traversal vulnerability that may lead to type confusion in URI handling code
- Update contributing.md

## [2.22.0] - 2022-12-10

### Added

- Integration tests via GHA (non-user endpoints)
- Unit tests for new releases, passing limit parameter with minimum and maximum values of 1 and 50
- Unit tests for categories, omitting country code to test global releases
- Added `CODE_OF_CONDUCT.md`

### Fixed

- Incorrect `category_id` input for test_category
- Assertion value for `test_categories_limit_low` and `test_categories_limit_high`
- Pin GitHub Actions Runner to Ubuntu 20 for Py27
- Fixed potential error where `found` variable in `test_artist_related_artists` is undefined if for loop never evaluates to true
- Fixed false positive test `test_new_releases` which looks up the wrong property of the JSON response object and always evaluates to true

## [2.21.0] - 2022-09-26

### Added

- Added `market` parameter to `album` and `albums` to address ([#753](https://github.com/plamere/spotipy/issues/753)
- Added `show_featured_artists.py` to `/examples`.
- Expanded contribution and license sections of the documentation.
- Added `FlaskSessionCacheHandler`, a cache handler that stores the token info in a flask session.
- Added Python 3.10 in GitHub Actions

### Fixed

- Updated the documentation to specify ISO-639-1 language codes.
- Fix `AttributeError` for `text` attribute of the `Response` object
- Require redis v3 if python2.7 (fixes readthedocs)

## [2.20.0] - 2022-06-18

### Added

- Added `RedisCacheHandler`, a cache handler that stores the token info in Redis.
- Changed URI handling in `client.Spotify._get_id()` to remove queries if provided by error.
- Added a new parameter to `RedisCacheHandler` to allow custom keys (instead of the default `token_info` key)
- Simplify check for existing token in `RedisCacheHandler`

### Changed

- Removed Python 3.5 and added Python 3.9 in GitHub Action

## [2.19.0] - 2021-08-12

### Added

- Added `MemoryCacheHandler`, a cache handler that simply stores the token info in memory as an instance attribute of this class.
- If a network request returns an error status code but the response body cannot be decoded into JSON, then fall back on decoding the body into a string.
- Added `DjangoSessionCacheHandler`, a cache handler that stores the token in the session framework provided by Django. Web apps using spotipy with Django can directly use this for cache handling.

### Fixed

- Fixed a bug in `CacheFileHandler.__init__`: The documentation says that the username will be retrieved from the environment, but it wasn't.
- Fixed a bug in the initializers for the auth managers that produced a spurious warning message if you provide a cache handler, and you set a value for the "SPOTIPY_CLIENT_USERNAME" environment variable.
- Use generated MIT license and fix license type in `pip show`

## [2.18.0] - 2021-04-13

### Added

- Enabled using both short and long IDs for playlist_change_details
- Added a cache handler to `SpotifyClientCredentials`
- Added the following endpoints
  - `Spotify.current_user_saved_episodes`
  - `Spotify.current_user_saved_episodes_add`
  - `Spotify.current_user_saved_episodes_delete`
  - `Spotify.current_user_saved_episodes_contains`
  - `Spotify.available_markets`

### Changed

- Add support for a list of scopes rather than just a comma separated string of scopes

### Fixed

- Fixed the bugs in `SpotifyOAuth.refresh_access_token` and `SpotifyPKCE.refresh_access_token` which raised the incorrect exception upon receiving an error response from the server. This addresses #645.
- Fixed a bug in `RequestHandler.do_GET` in which the non-existent `state` attribute of `SpotifyOauthError` is accessed. This bug occurs when the user clicks "cancel" in the permissions dialog that opens in the browser.
- Cleaned up the documentation for `SpotifyClientCredentials.__init__`, `SpotifyOAuth.__init__`, and `SpotifyPKCE.__init__`.

## [2.17.1] - 2021-02-28

### Fixed

- `allowed_methods` requires urllib3>=1.26.0

## [2.17.0] - 2021-02-28

### Changed

- moved os.remove(session_cache_path()) inside try block to avoid TypeError on app.py example file
- A warning will no longer be emitted when the cache file does not exist at the specified path
- The docs for the `auth` parameter of `Spotify.init` use the term "access token" instead of "authorization token"
- Changed docs for `search` to mention that you can provide multiple types to search for
- The query parameters of requests are now logged
- Deprecate specifying `cache_path` or `username` directly to `SpotifyOAuth`, `SpotifyPKCE`, and `SpotifyImplicitGrant` constructors, instead directing users to use the `CacheFileHandler` cache handler
- Removed requirement for examples/app.py to specify port multiple times (only SPOTIPY_REDIRECT_URI needs to contain the port)

### Added

- Added log messages for when the access and refresh tokens are retrieved and when they are refreshed
- Support `market` optional parameter in `track`
- Added CacheHandler abstraction to allow users to cache tokens in any way they see fit

### Fixed

- Fixed Spotify.user_playlist_reorder_tracks calling Spotify.playlist_reorder_tracks with an incorrect parameter order
- Fixed deprecated Urllib3 `Retry(method_whitelist=...)` in favor of `Retry(allowed_methods=...)`

## [2.16.1] - 2020-10-24

### Fixed

- playlist_tracks example code no longer prints extra characters on final loop iteration
- SpotifyException now thrown when a request fails & has no response ([#571](https://github.com/plamere/spotipy/issues/571), [#581](https://github.com/plamere/spotipy/issues/581))
- Added scope, `playlist-read-private`, to examples that access user playlists using the spotipy api: current_user_playlists() ([#591](https://github.com/plamere/spotipy/issues/591))
- Enable retries for POST, DELETE, PUT ([#577](https://github.com/plamere/spotipy/issues/577))

### Changed

- both inline and starting import lists are sorted using `isort` module
- changed Max Retries exception code from 599 to 429

## [2.16.0] - 2020-09-16

### Added

- `open_browser` can be passed to the constructors of `SpotifyOAuth` and `SpotifyPKCE` to make it easier to authorize in browserless environments

## [2.15.0] - 2020-09-08

### Added

- `SpotifyPKCE.parse_auth_response_url`, mirroring that method in
  `SpotifyOAuth`

### Changed

- Specifying a cache_path or username is now optional

### Fixed

- Using `SpotifyPKCE.get_authorization_url` will now generate a code
  challenge if needed

## [2.14.0] - 2020-08-29

### Added

- (experimental) Support to search multiple/all markets at once.
- Support to test whether the current user is following certain
  users or artists
- Proper replacements for all deprecated playlist endpoints
  (See https://developer.spotify.com/community/news/2018/06/12/changes-to-playlist-uris/ and below)
- Allow for OAuth 2.0 authorization by instructing the user to open the URL in a browser instead of opening the browser.
- Reason for 403 error in SpotifyException
- Support for the PKCE Auth Flow
- Support to advertise different language to Spotify
- Added 'collaborative' parameter to user_playlist_create method.
- Enforce CHANGELOG update on PR
- Adds `additional_types` parameter to retrieve currently playing podcast episode
- Support to get info about a single category

### Deprecated

- `user_playlist_change_details` in favor of `playlist_change_details`
- `user_playlist_unfollow` in favor of `current_user_unfollow_playlist`
- `user_playlist_add_tracks` in favor of `playlist_add_items`
- `user_playlist_replace_tracks` in favor of `playlist_replace_items`
- `user_playlist_reorder_tracks` in favor of `playlist_reorder_items`
- `user_playlist_remove_all_occurrences_of_tracks` in favor of
  `playlist_remove_all_occurrences_of_items`
- `user_playlist_remove_specific_occurrences_of_tracks` in favor of
  `playlist_remove_specific_occurrences_of_items`
- `user_playlist_follow_playlist` in favor of
  `current_user_follow_playlist`
- `user_playlist_is_following` in favor of `playlist_is_following`
- `playlist_tracks` in favor of `playlist_items`

### Fixed

- fixed issue where episode URIs were being converted to track URIs in playlist calls

## [2.13.0] - 2020-06-25

### Added

- Added `SpotifyImplicitGrant` as an auth manager option. It provides
  user authentication without a client secret but sacrifices the ability
  to refresh the token without user input. (However, read the class
  docstring for security advisory.)
- Added built-in verification of the `state` query parameter
- Added two new attributes: error and error_description to `SpotifyOauthError` exception class to show
  authorization/authentication web api errors details.
- Added `SpotifyStateError` subclass of `SpotifyOauthError`
- Allow extending `SpotifyClientCredentials` and `SpotifyOAuth`
- Added the market parameter to `album_tracks`

### Deprecated

- Deprecated `util.prompt_for_user_token` in favor of `spotipy.Spotify(auth_manager=SpotifyOAuth())`

## [2.12.0] - 2020-04-26

### Added

- Added a method to update the auth token.

### Fixed

- Logging regression due to the addition of `logging.basicConfig()` which was unneeded.

## [2.11.2] - 2020-04-19

### Changed

- Updated the documentation to give more details on the authorization process and reflect
  2020 Spotify Application jargon and practices.

- The local webserver is only started for localhost redirect_uri which specify a port,
  i.e. it is started for `http://localhost:8080` or `http://127.0.0.1:8080`, not for `http://localhost`.

### Fixed

- Issue where using `http://localhost` as redirect_uri would cause the authorization process to hang.

## [2.11.1] - 2020-04-11

### Fixed

- Fixed miscellaneous issues with parsing of callback URL

## [2.11.0] - 2020-04-11

### Added

- Support for shows/podcasts and episodes
- Added CONTRIBUTING.md

### Changed

- Client retry logic has changed as it now uses urllib3's `Retry` in conjunction with requests `Session`
- The session is customizable as it allows for:
  - status_forcelist
  - retries
  - status_retries
  - backoff_factor
- Spin up a local webserver to autofill authentication URL
- Use session in SpotifyAuthBase
- Logging used instead of print statements

### Fixed

- Close session when Spotipy object is unloaded
- Propagate refresh token error

## [2.10.0] - 2020-03-18

### Added

- Support for `add_to_queue`
  - **Parameters:**
    - track uri, id, or url
    - device id. If None, then the active device is used.
- Add CHANGELOG and LICENSE to released package

## [2.9.0] - 2020-02-15

### Added

- Support `position_ms` optional parameter in `start_playback`
- Add `requests_timeout` parameter to authentication methods
- Make cache optional in `get_access_token`

## [2.8.0] - 2020-02-12

### Added

- Support for `playlist_cover_image`
- Support `after` and `before` parameter in `current_user_recently_played`
- CI for unit tests
- Automatic `token` refresh
- `auth_manager` and `oauth_manager` optional parameters added to `Spotify`'s init.
- Optional `username` parameter to be passed to `SpotifyOAuth`, to infer a `cache_path` automatically
- Optional `as_dict` parameter to control `SpotifyOAuth`'s `get_access_token` output type. However, this is going to be deprecated in the future, and the method will always return a token string
- Optional `show_dialog` parameter to be passed to `SpotifyOAuth`

### Changed

- Both `SpotifyClientCredentials` and `SpotifyOAuth` inherit from a common `SpotifyAuthBase` which handles common parameters and logics.

## [2.7.1] - 2020-01-20

### Changed

- PyPi release mistake without pulling last merge first

## [2.7.0] - 2020-01-20

### Added

- Support for `playlist_tracks`
- Support for `playlist_upload_cover_image`

### Changed

- `user_playlist_tracks` doesn't require a user anymore (accepts `None`)

### Deprecated

- Deprecated `user_playlist` and `user_playlist_tracks`

## [2.6.3] - 2020-01-16

### Fixed

- Fixed broken doc in 2.6.2

## [2.6.2] - 2020-01-16

### Fixed

- Fixed broken examples in README, examples and doc

### Changed

- Allow session keepalive
- Bump requests to 2.20.0

## [2.6.1] - 2020-01-13

### Fixed

- Fixed inconsistent behaviour with some API methods when
  a full HTTP URL is passed.
- Fixed invalid calls to logging warn method

### Removed

- `mock` no longer needed for install. Only used in `tox`.

## [2.6.0] - 2020-01-12

### Added

- Support for `playlist` to get a playlist without specifying a user
- Support for `current_user_saved_albums_delete`
- Support for `current_user_saved_albums_contains`
- Support for `user_unfollow_artists`
- Support for `user_unfollow_users`
- Lint with flake8 using GitHub action

### Changed

- Fix typos in doc
- Start following [SemVer](https://semver.org) properly

### Changed

- Made instructions in the CONTRIBUTING.md file more clear such that it is easier to onboard and there are no conflicts with TUTORIAL.md

## [2.5.0] - 2020-01-11

Added follow and player endpoints

## [2.4.4] - 2017-01-04

Python 3 fix

## [2.4.3] - 2017-01-02

Fixed proxy issue in standard auth flow

## [2.4.2] - 2017-01-02

Support getting audio features for a single track

## [2.4.1] - 2017-01-02

Incorporated proxy support

## [2.4.0] - 2016-12-31

Incorporated a number of PRs

## [2.3.8] - 2016-03-31

Added recs, audio features, user top lists

## [2.3.7] - 2015-08-10

Added current_user_followed_artists

## [2.3.6] - 2015-06-03

Support for offset/limit with album_tracks API

## [2.3.5] - 2015-04-28

Fixed bug in auto retry logic

## [2.3.3] - 2015-04-01

Added client credential flow

## [2.3.2] - 2015-03-31

Added auto retry logic

## [2.3.0] - 2015-01-05

Added session support added by akx.

## [2.2.0] - 2014-11-15

Added support for user_playlist_tracks

## [2.1.0] - 2014-10-25

Added support for new_releases and featured_playlists

## [2.0.2] - 2014-08-25

Moved to spotipy at pypi

## [1.2.0] - 2014-08-22

Upgraded APIs and docs to make it be a real library

## [1.310.0] - 2014-08-20

Added playlist replace and remove methods. Added auth tests. Improved API docs

## [1.301.0] - 2014-08-19

Upgraded version number to take precedence over previously botched release (sigh)

## [1.50.0] - 2014-08-14

Refactored util out of examples and into the main package

## [1.49.0] - 2014-07-23

Support for "Your Music" tracks (add, delete, get), with examples

## [1.45.0] - 2014-07-07

Support for related artists' endpoint. Don't use cache auth codes when scope changes

## [1.44.0] - 2014-07-03

Added show tracks.py example

## [1.43.0] - 2014-06-27

Fixed JSON handling issue

## [1.42.0] - 2014-06-19

Removed dependency on simplejson

## [1.40.0] - 2014-06-12

Initial public release.

## [1.4.2] - 2014-06-21

Added support for retrieving starred playlists

## [1.1.0] - 2014-06-17

Updates to match released API

## [1.1.0] - 2014-05-18

Repackaged for saner imports

## [1.0.0] - 2017-04-05

Initial release
