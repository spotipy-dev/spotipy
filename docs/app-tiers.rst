Endpoints and app tiers
=======================

Spotify decides which Web API endpoints an app may call from its **tier**,
shown in the `Spotify Developer Dashboard <https://developer.spotify.com/dashboard>`_:

- **Personal:** previously called Development Mode. The app owner needs
  Spotify Premium, and up to five other users can be added.
- **Business:** previously called Extended Quota. It requires a registered
  business and Spotify's approval.

spotipy works the same way with every tier: it sends the request, and
Spotify answers. When an endpoint isn't available to your app, Spotify
refuses the call with **403 Forbidden** or **404 Not Found**. Both happen,
depending on the endpoint. A Client ID alone doesn't tell spotipy which tier
an app is on, so spotipy can't warn you before the call.

This page lists the endpoints whose availability depends on the tier.
Last checked: 28 December 2026.

How we know
-----------

- **Personal apps:** tested live by the spotipy maintainers on two apps, one
  created before 11 February 2026 and one created after. Spotify
  `postponed <https://developer.spotify.com/blog/2026-02-06-update-on-developer-access-and-platform-security>`_
  its February 2026 restrictions for older Personal apps, so the two behave
  differently.
- **Business apps: not tested by us,** because we don't have one. That column
  comes from Spotify's own
  `Business-tier OpenAPI spec <https://developer.spotify.com/reference/web-api/open-api-schema-business.yaml>`_.
  If your Business app behaves differently, please open an issue.
- Spotify publishes a separate
  `Personal-tier spec <https://developer.spotify.com/reference/web-api/open-api-schema-personal.yaml>`_.
  It matches what new Personal apps can call exactly.

Methods that depend on the tier
-------------------------------

.. list-table::
   :header-rows: 1
   :widths: 40 15 15 30

   * - Method
     - New Personal [1]_
     - Older Personal [2]_
     - Business [3]_
   * - ``artist_top_tracks``
     - refused
     - works
     - listed
   * - ``user``
     - refused
     - works
     - listed
   * - ``user_playlists``
     - refused
     - works
     - listed
   * - ``new_releases``
     - refused
     - works
     - listed
   * - ``categories``, ``category``
     - refused
     - works
     - listed
   * - ``available_markets``
     - refused
     - works
     - listed
   * - ``playlist_is_following`` (with ``user_ids``)
     - refused
     - works [4]_
     - listed, deprecated
   * - ``audio_features``, ``audio_analysis``
     - refused
     - refused
     - listed, deprecated
   * - ``recommendations``, ``recommendation_genre_seeds``
     - refused
     - refused
     - listed, deprecated
   * - ``artist_related_artists``
     - refused
     - refused
     - listed, deprecated
   * - ``featured_playlists``, ``category_playlists``
     - refused
     - refused
     - listed, deprecated

.. [1] Personal app created since 11 February 2026. Tested live.
.. [2] Personal app created before 11 February 2026. Tested live.
.. [3] Business app: what Spotify's Business-tier spec lists. **Not tested by us.**
   "Deprecated" means Spotify marks the endpoint deprecated in that spec.
.. [4] With a user login; app-only access is refused.

"Refused" means Spotify answers 403 or 404. The last four rows are the endpoints Spotify
`restricted in November 2024 <https://developer.spotify.com/blog/2024-11-27-changes-to-the-web-api>`_.
Spotify says apps that already had extended access at the time keep them.
It doesn't say whether apps approved later get them, and we have no
confirmation that any app can still call them: every report we've seen is a
refusal. If your app can, please tell us in an issue.

Every other method in spotipy works on all tiers. To check whether the
current user follows a playlist on any tier, use
``current_user_saved_items(["spotify:playlist:<id>"])``.

Fields missing for newer Personal apps
--------------------------------------

Personal apps created since February 2026 receive fewer fields in some
responses. Read these fields with ``.get()``, so your code works on every tier:

.. list-table::
   :header-rows: 1
   :widths: 30 70

   * - Object
     - Fields not returned to newer Personal apps
   * - Track
     - ``popularity``, ``preview_url``, ``linked_from``
   * - Album
     - ``genres``, ``popularity``
   * - Artist
     - ``followers``, ``genres``, ``popularity``
   * - Current user (``current_user()``)
     - ``country``, ``email``, ``explicit_content``, ``followers``, ``product``
   * - Audiobook chapter
     - ``audio_preview_url``
   * - Playlist item
     - ``track``: use ``item`` instead, which every tier returns

For example::

    artist = sp.artist(artist_id)
    genres = artist.get("genres", [])   # not artist["genres"]
