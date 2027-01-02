Migrating to spotipy 3.0
========================

spotipy 3.0 is coming. Version 2.27 removes nothing: it warns about almost
everything that changes or is removed in 3.0, and each warning names what to use instead.

- The warnings are ``spotipy.SpotipyV3Warning``, a ``FutureWarning``, so Python
  shows them by default. Each one points at the line of your code that
  triggers it.
- To find them all, run your code or your test suite with
  ``python -W error::FutureWarning``: every warning becomes an error with a
  traceback. (``-W`` only accepts built-in warning classes; in code or pytest
  settings you can filter on ``spotipy.SpotipyV3Warning`` itself.) A few warnings
  are only shown once per run, so repeat until none are left.
- To stay on 2.x for now, pin ``spotipy<3``. Python 3.8, 3.9 and 3.10 stay on 2.x:
  spotipy 3.0 needs Python 3.11 or newer.
- When the first ``Spotify`` client is created, spotipy logs a one-time
  "spotipy 3.0 is coming" notice. Set ``SPOTIPY_NO_V3_NOTICE=1`` to hide it.

This page is a short list for now. A full guide comes with 3.0.

What changes in 3.0
-------------------

.. list-table::
   :header-rows: 1
   :widths: 40 25 35

   * - 3.0 change
     - 2.27 warns when...
     - Use instead
   * - The ``spotipy.oauth2`` and ``spotipy.cache_handler`` modules are removed
     - (no warning: 2.x uses these modules itself)
     - ``from spotipy import SpotifyOAuth, CacheFileHandler, ...``, which works
       in 2.x too
   * - ``Spotify(client_credentials_manager=...)`` and
       ``Spotify(oauth_manager=...)`` are removed
     - passed
     - ``Spotify(auth_manager=...)``
   * - ``country=`` is removed on ``artist_albums()`` and ``artist_top_tracks()``
     - passed
     - ``market=`` (accepted from 2.27)
   * - ``artist_albums(album_type=...)`` is removed
     - passed
     - ``include_groups=``
   * - ``playlist_tracks()`` is removed
     - called
     - ``playlist_items(playlist_id, additional_types=('track',))``; its default
       ``limit`` is 50, not 100
   * - ``user_playlist(user, playlist_id)`` is removed
     - called
     - ``playlist(playlist_id)``
   * - ``user_playlist_tracks()`` is removed
     - called
     - ``playlist_items(playlist_id, additional_types=('track',))``; its default
       ``limit`` is 50, not 100
   * - ``user_playlist_change_details()`` is removed
     - called
     - ``playlist_change_details(playlist_id, ...)``
   * - ``user_playlist_unfollow()`` is removed
     - called
     - ``current_user_unfollow_playlist(playlist_id)``
   * - ``user_playlist_add_tracks()`` and ``user_playlist_add_episodes()`` are removed
     - called
     - ``playlist_add_items(playlist_id, items)``; give episodes as URIs or URLs,
       because a bare ID is taken as a track
   * - ``user_playlist_replace_tracks()`` is removed
     - called
     - ``playlist_replace_items(playlist_id, items)``
   * - ``user_playlist_reorder_tracks()`` is removed
     - called
     - ``playlist_reorder_items(playlist_id, ...)``
   * - ``user_playlist_remove_all_occurrences_of_tracks()`` is removed
     - called
     - ``playlist_remove_all_occurrences_of_items(playlist_id, items)``
   * - ``user_playlist_follow_playlist()`` is removed
     - called
     - ``current_user_follow_playlist(playlist_id)``
   * - ``user_playlist_is_following()`` is removed
     - called
     - ``current_user_saved_items([playlist_uri])``, which only checks the
       current user
   * - ``user_playlist_create()``, ``user_playlist(user)`` without a playlist ID and
       ``user_playlist_remove_specific_occurrences_of_tracks()`` are removed
       (Spotify removed their endpoints)
     - called
     - ``current_user_playlist_create()``, ``playlist(playlist_id)``, and
       ``playlist_remove_all_occurrences_of_items()``, which removes every copy of
       a track (Spotify ignores positions now); add back the copies to keep with
       ``playlist_add_items(..., position=...)``
   * - ``SpotifyImplicitGrant`` is removed
     - constructed
     - ``SpotifyPKCE``
   * - ``util.prompt_for_user_token()`` is removed
     - called
     - ``Spotify(auth_manager=SpotifyOAuth(username=..., scope=...))``; keep
       ``username=`` if you passed one, so each user keeps their own cache file
   * - ``get_cached_token()`` and ``_save_token_info()`` on auth managers are removed
     - called
     - ``auth_manager.get_token_info(login=False)`` (from 2.27) /
       ``auth_manager.cache_handler.save_token_to_cache()``
   * - A ``localhost`` or non-loopback ``http://`` redirect URI raises
     - ``SpotifyOAuth``/``SpotifyPKCE`` is created with one
     - ``http://127.0.0.1:<port>/...`` (register it in the Spotify dashboard)
   * - ``SpotifyClientCredentials`` no longer writes a cache file; tokens stay in
       memory
     - the default cache file is written
     - ``cache_handler=MemoryCacheHandler()`` to switch now, or
       ``cache_handler=CacheFileHandler(...)`` to keep a file
   * - A 5xx error is retried for GET only, not POST/PUT/DELETE
     - such a retry happens
     - retry writes in your own code
   * - A ``Retry-After`` over 60 s on a 429 raises ``SpotifyRateLimitError``
       instead of sleeping
     - such a wait happens
     - catch ``SpotifyRateLimitError``; ``Spotify(max_retry_after=...)`` (from
       2.27) sets the limit
   * - Invalid player arguments raise ``ValueError`` (``start_playback``,
       ``seek_track``, ``repeat``, ``volume``, ``shuffle``)
     - passed (2.x ignores the call)
     - valid arguments
   * - A login spotipy runs itself passes ``state`` to ``get_authorize_url()`` and
       ``_open_auth_url()``; an override without a ``state`` parameter fails
     - a subclass's override has no ``state`` parameter (2.27 then runs that
       login without the random ``state`` check, as in 2.26)
     - add a ``state=None`` parameter to the override and forward it (for
       example to ``super()``), otherwise the login fails with
       ``SpotifyStateError``; test mocks of these methods receive ``state`` too
   * - A login that comes back without a ``state`` is refused
     - such a login happens
     - open the login URL spotipy prints or opens, or pass your own ``state=`` to
       the auth manager
   * - A browser login is given up after 300 s (``auth_timeout=``)
     - (no warning)
     - ``auth_timeout=None`` to wait forever, as in 2.x
   * - ``CacheHandler`` becomes an abstract base class
     - a subclass doesn't implement both ``get_cached_token`` and
       ``save_token_to_cache``
     - implement both
   * - ``RedisCacheHandler``/``MemcacheCacheHandler`` change their default key
       (the legacy ``'token_info'`` key is still read)
     - created without ``key=``
     - ``key=`` with a value unique to each user
   * - A symlinked or foreign-owned token cache file is refused on read
     - such a cache is read (a logged warning)
     - pass the real path as ``cache_path``, or fix the file's owner
   * - ``redis`` becomes an optional extra
     - (no warning: anyone using ``RedisCacheHandler`` already has it)
     - ``pip install "spotipy[redis]"``
   * - ``get_access_token()`` returns the token string, not the dict (``as_dict``
       is removed)
     - called without ``as_dict``, or with ``as_dict=True``
     - ``get_token_info()`` for the dict (from 2.27), or
       ``get_access_token(as_dict=False)`` for the string
   * - ``me()`` is removed
     - called
     - ``current_user()``
   * - ``search_markets()`` is removed
     - called
     - ``search(..., market=...)`` for each market
   * - A URI of another type is refused where a URI is sent (for example
       ``current_user_saved_tracks_add(["spotify:album:..."])``, which saves the
       album in 2.x); tracks and episodes stay interchangeable in the playlist
       item methods and ``add_to_queue()``
     - called with such a URI
     - the method for that type (``current_user_saved_albums_add()``)
   * - ``SpotifyException.code`` is removed (it was always ``-1``)
     - read
     - ``http_status``
   * - ``SpotifyPKCE.get_pkce_handshake_parameters()`` becomes private
     - called
     - nothing: spotipy builds the PKCE parameters itself
   * - A ``code`` passed to ``get_access_token()`` or ``get_token_info()`` is
       always exchanged (2.x ignores it when a token is cached, which in an app
       with several users can return another user's token)
     - a ``code`` is ignored
     - ``check_cache=False`` to exchange the ``code`` now, or no ``code`` to use
       the cached token
   * - ``current_user_playing_track()`` is removed (same endpoint as
       ``currently_playing()``)
     - called
     - ``currently_playing()``
   * - ``current_user_saved_items()`` raises ``ValueError`` for an item that is
       not a URI (2.x skips it, so the answers don't line up)
     - an item is skipped
     - Spotify URIs, such as ``spotify:artist:<id>``
   * - ``playlist_change_details()`` raises ``TypeError`` for a value of the
       wrong type (2.x ignores it)
     - a value is ignored
     - a ``str`` for ``name``/``description``, a ``bool`` for
       ``public``/``collaborative``
   * - ``audio_features()`` returns Spotify's ``{"audio_features": [...]}``,
       like ``tracks()`` returns ``{"tracks": [...]}``
     - called
     - ``result["audio_features"]`` in 3.0; for both versions,
       ``result["audio_features"] if isinstance(result, dict) else result``

Methods that Spotify deprecated (``audio_features``, ``recommendations``,
``featured_playlists`` and others) emit a ``DeprecationWarning``: they
may stop working at Spotify's end, but they remain available in spotipy 3.0.
