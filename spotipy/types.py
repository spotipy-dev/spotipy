"""
Typed response models derived from `fixed-spotify-open-api.yml` in
https://github.com/sonallux/spotify-web-api.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, TypedDict, Union

__all__ = [
    'AlbumBase',
    'AlbumObject',
    'AlbumRestrictionObject',
    'ArtistDiscographyAlbumObject',
    'ArtistObject',
    'AudioAnalysisObject',
    'AudioAnalysisObjectMetaObject',
    'AudioAnalysisObjectTrackObject',
    'AudioFeaturesObject',
    'AudiobookBase',
    'AudiobookObject',
    'AuthorObject',
    'BadRequest',
    'CategoryObject',
    'ChapterBase',
    'ChapterObject',
    'ChapterRestrictionObject',
    'ContextObject',
    'CopyrightObject',
    'CurrentlyPlayingContextObject',
    'CurrentlyPlayingContextObjectActionsObject',
    'CurrentlyPlayingItemObject',
    'CurrentlyPlayingItemObjectActionsObject',
    'CurrentlyPlayingObject',
    'CursorObject',
    'CursorPagedArtists',
    'CursorPagingObject',
    'CursorPagingPlayHistoryObject',
    'CursorPagingSimplifiedArtistObject',
    'DeviceObject',
    'DisallowsObject',
    'EpisodeBase',
    'EpisodeObject',
    'EpisodeRestrictionObject',
    'ErrorObject',
    'ExplicitContentSettingsObject',
    'ExternalIdObject',
    'ExternalUrlObject',
    'FollowersObject',
    'Forbidden',
    'ImageObject',
    'LinkedTrackObject',
    'ManyAlbums',
    'ManyArtists',
    'ManyAudioFeatures',
    'ManyAudiobooks',
    'ManyChapters',
    'ManyDevices',
    'ManyEpisodes',
    'ManyGenres',
    'ManySimplifiedShows',
    'ManyTracks',
    'Markets',
    'NarratorObject',
    'NotFound',
    'PagedAlbums',
    'PagedCategories',
    'PagingArtistDiscographyAlbumObject',
    'PagingArtistObject',
    'PagingFeaturedPlaylistObject',
    'PagingObject',
    'PagingPlaylistObject',
    'PagingPlaylistTrackObject',
    'PagingSavedAlbumObject',
    'PagingSavedAudiobookObject',
    'PagingSavedEpisodeObject',
    'PagingSavedShowObject',
    'PagingSavedTrackObject',
    'PagingSimplifiedAlbumObject',
    'PagingSimplifiedAudiobookObject',
    'PagingSimplifiedChapterObject',
    'PagingSimplifiedEpisodeObject',
    'PagingSimplifiedShowObject',
    'PagingSimplifiedTrackObject',
    'PagingTrackObject',
    'PlayHistoryObject',
    'PlaylistObject',
    'PlaylistOwnerObject',
    'PlaylistSnapshotId',
    'PlaylistTrackObject',
    'PlaylistTracksRefObject',
    'PlaylistUserObject',
    'PrivateUserObject',
    'PublicUserObject',
    'QueueObject',
    'RecommendationSeedObject',
    'RecommendationsObject',
    'ResumePointObject',
    'SavedAlbumObject',
    'SavedAudiobookObject',
    'SavedEpisodeObject',
    'SavedShowObject',
    'SavedTrackObject',
    'SearchItems',
    'SectionObject',
    'SegmentObject',
    'ShowBase',
    'ShowObject',
    'SimplifiedAlbumObject',
    'SimplifiedArtistObject',
    'SimplifiedAudiobookObject',
    'SimplifiedChapterObject',
    'SimplifiedEpisodeObject',
    'SimplifiedPlaylistObject',
    'SimplifiedShowObject',
    'SimplifiedTrackObject',
    'TimeIntervalObject',
    'TooManyRequests',
    'TrackObject',
    'TrackRestrictionObject',
    'Unauthorized',
    'UnavailableBatchItem',
]


class _AlbumBaseOptionalFields(TypedDict, total=False):
    available_markets: List[str]
    (
        'The markets in which the album is available: [ISO 3166-1 alpha-2 country '
        'codes](http://en.wikipedia.org/wiki/ISO_3166-1_alpha-2). _**NOTE**: an album is '
        'considered available in a market when at least 1 of its tracks is available in that '
        'market._ This field may be omitted when the request includes a `market` filter.'
    )
    restrictions: AlbumRestrictionObject
    'Included in the response when a content restriction is applied.'


class AlbumBase(_AlbumBaseOptionalFields):
    album_type: str
    'The type of the album.'
    total_tracks: int
    'The number of tracks in the album.'
    external_urls: ExternalUrlObject
    'Known external URLs for this album.'
    href: str
    'A link to the Web API endpoint providing full details of the album.'
    id: str
    'The [Spotify ID](/documentation/web-api/concepts/spotify-uris-ids) for the album.'
    images: List[ImageObject]
    'The cover art for the album in various sizes, widest first.'
    name: str
    'The name of the album. In case of an album takedown, the value may be an empty string.'
    release_date: str
    'The date the album was first released.'
    release_date_precision: str
    'The precision with which `release_date` value is known.'
    type: str
    'The object type.'
    uri: str
    'The [Spotify URI](/documentation/web-api/concepts/spotify-uris-ids) for the album.'


class _AlbumObjectOptionalFields(TypedDict, total=False):
    available_markets: List[str]
    (
        'The markets in which the album is available: [ISO 3166-1 alpha-2 country '
        'codes](http://en.wikipedia.org/wiki/ISO_3166-1_alpha-2). _**NOTE**: an album is '
        'considered available in a market when at least 1 of its tracks is available in that '
        'market._ This field may be omitted when the request includes a `market` filter.'
    )
    restrictions: AlbumRestrictionObject
    'Included in the response when a content restriction is applied.'


class AlbumObject(_AlbumObjectOptionalFields):
    album_type: str
    'The type of the album.'
    total_tracks: int
    'The number of tracks in the album.'
    external_urls: ExternalUrlObject
    'Known external URLs for this album.'
    href: str
    'A link to the Web API endpoint providing full details of the album.'
    id: str
    'The [Spotify ID](/documentation/web-api/concepts/spotify-uris-ids) for the album.'
    images: List[ImageObject]
    'The cover art for the album in various sizes, widest first.'
    name: str
    'The name of the album. In case of an album takedown, the value may be an empty string.'
    release_date: str
    'The date the album was first released.'
    release_date_precision: str
    'The precision with which `release_date` value is known.'
    type: str
    'The object type.'
    uri: str
    'The [Spotify URI](/documentation/web-api/concepts/spotify-uris-ids) for the album.'
    artists: List[SimplifiedArtistObject]
    (
        'The artists of the album. Each artist object includes a link in `href` to more detailed '
        'information about the artist.'
    )
    tracks: PagingSimplifiedTrackObject
    'The tracks of the album.'
    copyrights: List[CopyrightObject]
    'The copyright statements of the album.'
    external_ids: ExternalIdObject
    'Known external IDs for the album.'
    genres: List[str]
    '**Deprecated** The array is always empty.'
    label: str
    'The label associated with the album.'
    popularity: int
    (
        'The popularity of the album. The value will be between 0 and 100, with 100 being the '
        'most popular.'
    )


class AlbumRestrictionObject(TypedDict, total=False):
    reason: str
    (
        'Albums may be restricted by market, subscription type, or explicit-content settings. '
        '`age_verification_required` means age verification is needed; `payment_required` means '
        'payment is needed to play the album. Additional reasons may be added in the future.'
    )


class _ArtistDiscographyAlbumObjectOptionalFields(TypedDict, total=False):
    available_markets: List[str]
    (
        'The markets in which the album is available: [ISO 3166-1 alpha-2 country '
        'codes](http://en.wikipedia.org/wiki/ISO_3166-1_alpha-2). _**NOTE**: an album is '
        'considered available in a market when at least 1 of its tracks is available in that '
        'market._ This field may be omitted when the request includes a `market` filter.'
    )
    restrictions: AlbumRestrictionObject
    'Included in the response when a content restriction is applied.'


class ArtistDiscographyAlbumObject(_ArtistDiscographyAlbumObjectOptionalFields):
    album_type: str
    'The type of the album.'
    total_tracks: int
    'The number of tracks in the album.'
    external_urls: ExternalUrlObject
    'Known external URLs for this album.'
    href: str
    'A link to the Web API endpoint providing full details of the album.'
    id: str
    'The [Spotify ID](/documentation/web-api/concepts/spotify-uris-ids) for the album.'
    images: List[ImageObject]
    'The cover art for the album in various sizes, widest first.'
    name: str
    'The name of the album. In case of an album takedown, the value may be an empty string.'
    release_date: str
    'The date the album was first released.'
    release_date_precision: str
    'The precision with which `release_date` value is known.'
    type: str
    'The object type.'
    uri: str
    'The [Spotify URI](/documentation/web-api/concepts/spotify-uris-ids) for the album.'
    artists: List[SimplifiedArtistObject]
    (
        'The artists of the album. Each artist object includes a link in `href` to more detailed '
        'information about the artist.'
    )
    album_group: str
    'This field describes the relationship between the artist and the album.'


class ArtistObject(TypedDict, total=False):
    external_urls: ExternalUrlObject
    'Known external URLs for this artist.'
    followers: FollowersObject
    'Information about the followers of the artist.'
    genres: List[str]
    (
        'A list of the genres the artist is associated with. If not yet classified, the array is '
        'empty.'
    )
    href: str
    'A link to the Web API endpoint providing full details of the artist.'
    id: str
    'The [Spotify ID](/documentation/web-api/concepts/spotify-uris-ids) for the artist.'
    images: List[ImageObject]
    'Images of the artist in various sizes, widest first.'
    name: str
    'The name of the artist.'
    popularity: int
    (
        'The popularity of the artist. The value will be between 0 and 100, with 100 being the '
        "most popular. The artist's popularity is calculated from the popularity of all the "
        "artist's tracks."
    )
    type: str
    'The object type.'
    uri: str
    'The [Spotify URI](/documentation/web-api/concepts/spotify-uris-ids) for the artist.'


class AudioAnalysisObject(TypedDict, total=False):
    meta: AudioAnalysisObjectMetaObject
    track: AudioAnalysisObjectTrackObject
    bars: List[TimeIntervalObject]
    (
        'The time intervals of the bars throughout the track. A bar (or measure) is a segment of '
        'time defined as a given number of beats.'
    )
    beats: List[TimeIntervalObject]
    (
        'The time intervals of beats throughout the track. A beat is the basic time unit of a '
        'piece of music; for example, each tick of a metronome. Beats are typically multiples of '
        'tatums.'
    )
    sections: List[SectionObject]
    (
        'Sections are defined by large variations in rhythm or timbre, e.g. chorus, verse, '
        'bridge, guitar solo, etc. Each section contains its own descriptions of tempo, key, '
        'mode, time_signature, and loudness.'
    )
    segments: List[SegmentObject]
    'Each segment contains a roughly conisistent sound throughout its duration.'
    tatums: List[TimeIntervalObject]
    (
        'A tatum represents the lowest regular pulse train that a listener intuitively infers '
        'from the timing of perceived musical events (segments).'
    )


class AudioAnalysisObjectMetaObject(TypedDict, total=False):
    analyzer_version: str
    'The version of the Analyzer used to analyze this track.'
    platform: str
    "The platform used to read the track's audio data."
    detailed_status: str
    (
        'A detailed status code for this track. If analysis data is missing, this code may '
        'explain why.'
    )
    status_code: int
    'The return code of the analyzer process. 0 if successful, 1 if any errors occurred.'
    timestamp: int
    'The Unix timestamp (in seconds) at which this track was analyzed.'
    analysis_time: float
    'The amount of time taken to analyze this track.'
    input_process: str
    "The method used to read the track's audio data."


class AudioAnalysisObjectTrackObject(TypedDict, total=False):
    num_samples: int
    'The exact number of audio samples analyzed from this track. See also `analysis_sample_rate`.'
    duration: float
    'Length of the track in seconds.'
    sample_md5: str
    'This field will always contain the empty string.'
    offset_seconds: int
    (
        'An offset to the start of the region of the track that was analyzed. (As the entire '
        'track is analyzed, this should always be 0.)'
    )
    window_seconds: int
    (
        'The length of the region of the track was analyzed, if a subset of the track was '
        'analyzed. (As the entire track is analyzed, this should always be 0.)'
    )
    analysis_sample_rate: int
    (
        'The sample rate used to decode and analyze this track. May differ from the actual sample '
        'rate of this track available on Spotify.'
    )
    analysis_channels: int
    (
        'The number of channels used for analysis. If 1, all channels are summed together to mono '
        'before analysis.'
    )
    end_of_fade_in: float
    (
        "The time, in seconds, at which the track's fade-in period ends. If the track has no "
        'fade-in, this will be 0.0.'
    )
    start_of_fade_out: float
    (
        "The time, in seconds, at which the track's fade-out period starts. If the track has no "
        "fade-out, this should match the track's length."
    )
    loudness: float
    tempo: float
    tempo_confidence: float
    'The confidence, from 0.0 to 1.0, of the reliability of the `tempo`.'
    time_signature: int
    time_signature_confidence: float
    'The confidence, from 0.0 to 1.0, of the reliability of the `time_signature`.'
    key: int
    key_confidence: float
    'The confidence, from 0.0 to 1.0, of the reliability of the `key`.'
    mode: int
    mode_confidence: float
    'The confidence, from 0.0 to 1.0, of the reliability of the `mode`.'
    codestring: str
    (
        'An [Echo Nest Musical Fingerprint '
        '(ENMFP)](https://academiccommons.columbia.edu/doi/10.7916/D8Q248M4) codestring for this '
        'track.'
    )
    code_version: float
    'A version number for the Echo Nest Musical Fingerprint format used in the codestring field.'
    echoprintstring: str
    'An [EchoPrint](https://github.com/spotify/echoprint-codegen) codestring for this track.'
    echoprint_version: float
    'A version number for the EchoPrint format used in the echoprintstring field.'
    synchstring: str
    'A [Synchstring](https://github.com/echonest/synchdata) for this track.'
    synch_version: float
    'A version number for the Synchstring used in the synchstring field.'
    rhythmstring: str
    'A Rhythmstring for this track. The format of this string is similar to the Synchstring.'
    rhythm_version: float
    'A version number for the Rhythmstring used in the rhythmstring field.'


class AudioFeaturesObject(TypedDict, total=False):
    acousticness: float
    (
        'A confidence measure from 0.0 to 1.0 of whether the track is acoustic. 1.0 represents '
        'high confidence the track is acoustic.'
    )
    analysis_url: str
    (
        'A URL to access the full audio analysis of this track. An access token is required to '
        'access this data.'
    )
    danceability: float
    (
        'Danceability describes how suitable a track is for dancing based on a combination of '
        'musical elements including tempo, rhythm stability, beat strength, and overall '
        'regularity. A value of 0.0 is least danceable and 1.0 is most danceable.'
    )
    duration_ms: int
    'The duration of the track in milliseconds.'
    energy: float
    (
        'Energy is a measure from 0.0 to 1.0 and represents a perceptual measure of intensity and '
        'activity. Typically, energetic tracks feel fast, loud, and noisy. For example, death '
        'metal has high energy, while a Bach prelude scores low on the scale. Perceptual features '
        'contributing to this attribute include dynamic range, perceived loudness, timbre, onset '
        'rate, and general entropy.'
    )
    id: str
    'The Spotify ID for the track.'
    instrumentalness: float
    (
        'Predicts whether a track contains no vocals. "Ooh" and "aah" sounds are treated as '
        'instrumental in this context. Rap or spoken word tracks are clearly "vocal". The closer '
        'the instrumentalness value is to 1.0, the greater likelihood the track contains no vocal '
        'content. Values above 0.5 are intended to represent instrumental tracks, but confidence '
        'is higher as the value approaches 1.0.'
    )
    key: int
    liveness: float
    (
        'Detects the presence of an audience in the recording. Higher liveness values represent '
        'an increased probability that the track was performed live. A value above 0.8 provides '
        'strong likelihood that the track is live.'
    )
    loudness: float
    mode: int
    speechiness: float
    (
        'Speechiness detects the presence of spoken words in a track. The more exclusively '
        'speech-like the recording (e.g. talk show, audio book, poetry), the closer to 1.0 the '
        'attribute value. Values above 0.66 describe tracks that are probably made entirely of '
        'spoken words. Values between 0.33 and 0.66 describe tracks that may contain both music '
        'and speech, either in sections or layered, including such cases as rap music. Values '
        'below 0.33 most likely represent music and other non-speech-like tracks.'
    )
    tempo: float
    time_signature: int
    track_href: str
    'A link to the Web API endpoint providing full details of the track.'
    type: str
    'The object type.'
    uri: str
    'The Spotify URI for the track.'
    valence: float
    (
        'A measure from 0.0 to 1.0 describing the musical positiveness conveyed by a track. '
        'Tracks with high valence sound more positive (e.g. happy, cheerful, euphoric), while '
        'tracks with low valence sound more negative (e.g. sad, depressed, angry).'
    )


class _AudiobookBaseOptionalFields(TypedDict, total=False):
    available_markets: List[str]
    (
        'A list of the countries in which the audiobook can be played, identified by their [ISO '
        '3166-1 alpha-2](http://en.wikipedia.org/wiki/ISO_3166-1_alpha-2) code. This field may be '
        'omitted when the request includes a `market` filter.'
    )
    edition: str
    'The edition of the audiobook.'


class AudiobookBase(_AudiobookBaseOptionalFields):
    authors: List[AuthorObject]
    'The author(s) for the audiobook.'
    copyrights: List[CopyrightObject]
    'The copyright statements of the audiobook.'
    description: str
    (
        'A description of the audiobook. HTML tags are stripped away from this field, use '
        '`html_description` field in case HTML tags are needed.'
    )
    html_description: str
    'A description of the audiobook. This field may contain HTML tags.'
    explicit: bool
    (
        'Whether or not the audiobook has explicit content (true = yes it does; false = no it '
        'does not OR unknown).'
    )
    external_urls: ExternalUrlObject
    'External URLs for this audiobook.'
    href: str
    'A link to the Web API endpoint providing full details of the audiobook.'
    id: str
    'The [Spotify ID](/documentation/web-api/concepts/spotify-uris-ids) for the audiobook.'
    images: List[ImageObject]
    'The cover art for the audiobook in various sizes, widest first.'
    languages: List[str]
    (
        'A list of the languages used in the audiobook, identified by their [ISO '
        '639](https://en.wikipedia.org/wiki/ISO_639) code.'
    )
    media_type: str
    'The media type of the audiobook.'
    name: str
    'The name of the audiobook.'
    narrators: List[NarratorObject]
    'The narrator(s) for the audiobook.'
    publisher: str
    'The publisher of the audiobook.'
    type: str
    'The object type.'
    uri: str
    'The [Spotify URI](/documentation/web-api/concepts/spotify-uris-ids) for the audiobook.'
    total_chapters: int
    'The number of chapters in this audiobook.'


class _AudiobookObjectOptionalFields(TypedDict, total=False):
    available_markets: List[str]
    (
        'A list of the countries in which the audiobook can be played, identified by their [ISO '
        '3166-1 alpha-2](http://en.wikipedia.org/wiki/ISO_3166-1_alpha-2) code. This field may be '
        'omitted when the request includes a `market` filter.'
    )
    edition: str
    'The edition of the audiobook.'


class AudiobookObject(_AudiobookObjectOptionalFields):
    authors: List[AuthorObject]
    'The author(s) for the audiobook.'
    copyrights: List[CopyrightObject]
    'The copyright statements of the audiobook.'
    description: str
    (
        'A description of the audiobook. HTML tags are stripped away from this field, use '
        '`html_description` field in case HTML tags are needed.'
    )
    html_description: str
    'A description of the audiobook. This field may contain HTML tags.'
    explicit: bool
    (
        'Whether or not the audiobook has explicit content (true = yes it does; false = no it '
        'does not OR unknown).'
    )
    external_urls: ExternalUrlObject
    'External URLs for this audiobook.'
    href: str
    'A link to the Web API endpoint providing full details of the audiobook.'
    id: str
    'The [Spotify ID](/documentation/web-api/concepts/spotify-uris-ids) for the audiobook.'
    images: List[ImageObject]
    'The cover art for the audiobook in various sizes, widest first.'
    languages: List[str]
    (
        'A list of the languages used in the audiobook, identified by their [ISO '
        '639](https://en.wikipedia.org/wiki/ISO_639) code.'
    )
    media_type: str
    'The media type of the audiobook.'
    name: str
    'The name of the audiobook.'
    narrators: List[NarratorObject]
    'The narrator(s) for the audiobook.'
    publisher: str
    'The publisher of the audiobook.'
    type: str
    'The object type.'
    uri: str
    'The [Spotify URI](/documentation/web-api/concepts/spotify-uris-ids) for the audiobook.'
    total_chapters: int
    'The number of chapters in this audiobook.'
    chapters: PagingSimplifiedChapterObject
    'The chapters of the audiobook.'


class AuthorObject(TypedDict, total=False):
    name: str
    'The name of the author.'


class BadRequest(TypedDict):
    'The request contains malformed data in path, query parameters, or body.'
    error: ErrorObject


class CategoryObject(TypedDict):
    href: str
    'A link to the Web API endpoint returning full details of the category.'
    icons: List[ImageObject]
    'The category icon, in various sizes.'
    id: str
    'The [Spotify category ID](/documentation/web-api/concepts/spotify-uris-ids) of the category.'
    name: str
    'The name of the category.'


class _ChapterBaseOptionalFields(TypedDict, total=False):
    available_markets: List[str]
    (
        'A list of the countries in which the chapter can be played, identified by their [ISO '
        '3166-1 alpha-2](http://en.wikipedia.org/wiki/ISO_3166-1_alpha-2) code.'
    )
    resume_point: ResumePointObject
    (
        "The user's most recent position in the chapter. Set if the supplied access token is a "
        "user token and has the scope 'user-read-playback-position'."
    )
    restrictions: ChapterRestrictionObject
    'Included in the response when a content restriction is applied.'


class ChapterBase(_ChapterBaseOptionalFields):
    audio_preview_url: Optional[str]
    'A URL to a 30 second preview (MP3 format) of the chapter. `null` if not available.'
    chapter_number: int
    'The number of the chapter'
    description: str
    (
        'A description of the chapter. HTML tags are stripped away from this field, use '
        '`html_description` field in case HTML tags are needed.'
    )
    html_description: str
    'A description of the chapter. This field may contain HTML tags.'
    duration_ms: int
    'The chapter length in milliseconds.'
    explicit: bool
    (
        'Whether or not the chapter has explicit content (true = yes it does; false = no it does '
        'not OR unknown).'
    )
    external_urls: ExternalUrlObject
    'External URLs for this chapter.'
    href: str
    'A link to the Web API endpoint providing full details of the chapter.'
    id: str
    'The [Spotify ID](/documentation/web-api/concepts/spotify-uris-ids) for the chapter.'
    images: List[ImageObject]
    'The cover art for the chapter in various sizes, widest first.'
    is_playable: bool
    'True if the chapter is playable in the given market. Otherwise false.'
    languages: List[str]
    (
        'A list of the languages used in the chapter, identified by their [ISO '
        '639-1](https://en.wikipedia.org/wiki/ISO_639) code.'
    )
    name: str
    'The name of the chapter.'
    release_date: str
    (
        'The date the chapter was first released, for example `"1981-12-15"`. Depending on the '
        'precision, it might be shown as `"1981"` or `"1981-12"`.'
    )
    release_date_precision: str
    'The precision with which `release_date` value is known.'
    type: str
    'The object type.'
    uri: str
    'The [Spotify URI](/documentation/web-api/concepts/spotify-uris-ids) for the chapter.'


class _ChapterObjectOptionalFields(TypedDict, total=False):
    available_markets: List[str]
    (
        'A list of the countries in which the chapter can be played, identified by their [ISO '
        '3166-1 alpha-2](http://en.wikipedia.org/wiki/ISO_3166-1_alpha-2) code.'
    )
    resume_point: ResumePointObject
    (
        "The user's most recent position in the chapter. Set if the supplied access token is a "
        "user token and has the scope 'user-read-playback-position'."
    )
    restrictions: ChapterRestrictionObject
    'Included in the response when a content restriction is applied.'


class ChapterObject(_ChapterObjectOptionalFields):
    audio_preview_url: Optional[str]
    'A URL to a 30 second preview (MP3 format) of the chapter. `null` if not available.'
    chapter_number: int
    'The number of the chapter'
    description: str
    (
        'A description of the chapter. HTML tags are stripped away from this field, use '
        '`html_description` field in case HTML tags are needed.'
    )
    html_description: str
    'A description of the chapter. This field may contain HTML tags.'
    duration_ms: int
    'The chapter length in milliseconds.'
    explicit: bool
    (
        'Whether or not the chapter has explicit content (true = yes it does; false = no it does '
        'not OR unknown).'
    )
    external_urls: ExternalUrlObject
    'External URLs for this chapter.'
    href: str
    'A link to the Web API endpoint providing full details of the chapter.'
    id: str
    'The [Spotify ID](/documentation/web-api/concepts/spotify-uris-ids) for the chapter.'
    images: List[ImageObject]
    'The cover art for the chapter in various sizes, widest first.'
    is_playable: bool
    'True if the chapter is playable in the given market. Otherwise false.'
    languages: List[str]
    (
        'A list of the languages used in the chapter, identified by their [ISO '
        '639-1](https://en.wikipedia.org/wiki/ISO_639) code.'
    )
    name: str
    'The name of the chapter.'
    release_date: str
    (
        'The date the chapter was first released, for example `"1981-12-15"`. Depending on the '
        'precision, it might be shown as `"1981"` or `"1981-12"`.'
    )
    release_date_precision: str
    'The precision with which `release_date` value is known.'
    type: str
    'The object type.'
    uri: str
    'The [Spotify URI](/documentation/web-api/concepts/spotify-uris-ids) for the chapter.'
    audiobook: SimplifiedAudiobookObject
    'The audiobook for which the chapter belongs.'


class ChapterRestrictionObject(TypedDict, total=False):
    reason: str
    (
        'The reason for the restriction. Supported values: - `market` - The content item is not '
        'available in the given market. - `product` - The content item is not available for the '
        "user's subscription type. - `explicit` - The content item is explicit and the user's "
        'account is set to not play explicit content. - `payment_required` - Payment is required '
        'to play the content item. Additional reasons may be added in the future. **Note**: If '
        'you use this field, make sure that your application safely handles unknown values.'
    )


class ContextObject(TypedDict, total=False):
    type: str
    'The object type, e.g. "artist", "playlist", "album", "show".'
    href: str
    'A link to the Web API endpoint providing full details of the track.'
    external_urls: ExternalUrlObject
    'External URLs for this context.'
    uri: str
    'The [Spotify URI](/documentation/web-api/concepts/spotify-uris-ids) for the context.'


class CopyrightObject(TypedDict, total=False):
    text: str
    'The copyright text for this content.'
    type: str
    (
        'The type of copyright: `C` = the copyright, `P` = the sound recording (performance) '
        'copyright.'
    )


class CurrentlyPlayingContextObject(TypedDict, total=False):
    context: Union[ContextObject, Optional[Dict[str, Any]]]
    'A Context Object. Can be `null`.'
    timestamp: int
    (
        'Unix Millisecond Timestamp when playback state was last changed (play, pause, skip, '
        'scrub, new song, etc.).'
    )
    progress_ms: Optional[int]
    'Progress into the currently playing track or episode. Can be `null`.'
    is_playing: bool
    'If something is currently playing, return `true`.'
    item: Union[TrackObject, EpisodeObject, Optional[Dict[str, Any]]]
    'The currently playing track or episode. Can be `null`.'
    currently_playing_type: str
    (
        'The object type of the currently playing item. Can be one of `track`, `episode`, `ad` or '
        '`unknown`.'
    )
    actions: CurrentlyPlayingContextObjectActionsObject
    (
        'Allows to update the user interface based on which playback actions are available within '
        'the current context.'
    )
    device: DeviceObject
    'The device that is currently active.'
    repeat_state: str
    'off, track, context'
    shuffle_state: bool
    'If shuffle is on or off.'
    smart_shuffle: bool
    'Whether Smart Shuffle is on.'


class CurrentlyPlayingContextObjectActionsObject(TypedDict, total=False):
    (
        'Allows to update the user interface based on which playback actions are '
        'available within the current context.'
    )
    disallows: DisallowsObject


class CurrentlyPlayingItemObject(TypedDict, total=False):
    context: Union[ContextObject, Optional[Dict[str, Any]]]
    'A Context Object. Can be `null`.'
    timestamp: int
    (
        'Unix Millisecond Timestamp when playback state was last changed (play, pause, skip, '
        'scrub, new song, etc.).'
    )
    progress_ms: Optional[int]
    'Progress into the currently playing track or episode. Can be `null`.'
    is_playing: bool
    'If something is currently playing, return `true`.'
    item: Union[TrackObject, EpisodeObject, Optional[Dict[str, Any]]]
    'The currently playing track or episode. Can be `null`.'
    currently_playing_type: str
    (
        'The object type of the currently playing item. Can be one of `track`, `episode`, `ad` or '
        '`unknown`.'
    )
    actions: CurrentlyPlayingItemObjectActionsObject
    (
        'Allows to update the user interface based on which playback actions are available within '
        'the current context.'
    )


class CurrentlyPlayingItemObjectActionsObject(TypedDict, total=False):
    (
        'Allows to update the user interface based on which playback actions are '
        'available within the current context.'
    )
    disallows: DisallowsObject


class CurrentlyPlayingObject(TypedDict, total=False):
    context: ContextObject
    'A Context Object. Can be `null`.'
    timestamp: int
    'Unix Millisecond Timestamp when data was fetched'
    progress_ms: int
    'Progress into the currently playing track or episode. Can be `null`.'
    is_playing: bool
    'If something is currently playing, return `true`.'
    item: Union[TrackObject, EpisodeObject]
    'The currently playing track or episode. Can be `null`.'
    currently_playing_type: str
    (
        'The object type of the currently playing item. Can be one of `track`, `episode`, `ad` or '
        '`unknown`.'
    )
    actions: DisallowsObject
    (
        'Allows to update the user interface based on which playback actions are available within '
        'the current context.'
    )


class CursorObject(TypedDict, total=False):
    after: str
    'The cursor to use as key to find the next page of items.'
    before: str
    'The cursor to use as key to find the previous page of items.'


class CursorPagedArtists(TypedDict):
    'A paged set of artists'
    artists: CursorPagingSimplifiedArtistObject


class CursorPagingObject(TypedDict, total=False):
    href: str
    'A link to the Web API endpoint returning the full result of the request.'
    limit: int
    'The maximum number of items in the response (as set in the query or by default).'
    next: str
    'URL to the next page of items. ( `null` if none)'
    cursors: CursorObject
    'The cursors used to find the next set of items.'
    total: int
    'The total number of items available to return.'


class CursorPagingPlayHistoryObject(TypedDict, total=False):
    href: str
    'A link to the Web API endpoint returning the full result of the request.'
    limit: int
    'The maximum number of items in the response (as set in the query or by default).'
    next: str
    'URL to the next page of items. ( `null` if none)'
    cursors: CursorObject
    'The cursors used to find the next set of items.'
    total: int
    'The total number of items available to return.'
    items: List[PlayHistoryObject]


class CursorPagingSimplifiedArtistObject(TypedDict, total=False):
    href: str
    'A link to the Web API endpoint returning the full result of the request.'
    limit: int
    'The maximum number of items in the response (as set in the query or by default).'
    next: str
    'URL to the next page of items. ( `null` if none)'
    cursors: CursorObject
    'The cursors used to find the next set of items.'
    total: int
    'The total number of items available to return.'
    items: List[ArtistObject]


class DeviceObject(TypedDict, total=False):
    id: Optional[str]
    (
        'The device ID. This ID is unique and persistent to some extent. However, this is not '
        'guaranteed and any cached `device_id` should periodically be cleared out and refetched '
        'as necessary.'
    )
    is_active: bool
    'If this device is the currently active device.'
    is_private_session: bool
    'If this device is currently in a private session.'
    is_restricted: bool
    (
        'Whether controlling this device is restricted. At present if this is "true" then no Web '
        'API commands will be accepted by this device.'
    )
    name: str
    (
        'A human-readable name for the device. Some devices have a name that the user can '
        'configure (e.g. \\"Loudest speaker\\") and some devices have a generic name associated '
        'with the manufacturer or device model.'
    )
    type: str
    'Device type, such as "computer", "smartphone" or "speaker".'
    volume_percent: Optional[int]
    'The current volume in percent.'
    supports_volume: bool
    'If this device can be used to set the volume.'


class DisallowsObject(TypedDict, total=False):
    interrupting_playback: bool
    'Interrupting playback. Optional field.'
    pausing: bool
    'Pausing. Optional field.'
    resuming: bool
    'Resuming. Optional field.'
    seeking: bool
    'Seeking playback location. Optional field.'
    skipping_next: bool
    'Skipping to the next context. Optional field.'
    skipping_prev: bool
    'Skipping to the previous context. Optional field.'
    toggling_repeat_context: bool
    'Toggling repeat context flag. Optional field.'
    toggling_shuffle: bool
    'Toggling shuffle flag. Optional field.'
    toggling_repeat_track: bool
    'Toggling repeat track flag. Optional field.'
    transferring_playback: bool
    'Transfering playback between devices. Optional field.'


class _EpisodeBaseOptionalFields(TypedDict, total=False):
    language: str
    (
        'The language used in the episode, identified by a [ISO '
        '639](https://en.wikipedia.org/wiki/ISO_639) code. This field is deprecated and might be '
        'removed in the future. Please use the `languages` field instead.'
    )
    resume_point: ResumePointObject
    (
        "The user's most recent position in the episode. Set if the supplied access token is a "
        "user token and has the scope 'user-read-playback-position'."
    )
    restrictions: EpisodeRestrictionObject
    'Included in the response when a content restriction is applied.'


class EpisodeBase(_EpisodeBaseOptionalFields):
    audio_preview_url: Optional[str]
    'A URL to a 30 second preview (MP3 format) of the episode. `null` if not available.'
    description: str
    (
        'A description of the episode. HTML tags are stripped away from this field, use '
        '`html_description` field in case HTML tags are needed.'
    )
    html_description: str
    'A description of the episode. This field may contain HTML tags.'
    duration_ms: int
    'The episode length in milliseconds.'
    explicit: bool
    (
        'Whether or not the episode has explicit content (true = yes it does; false = no it does '
        'not OR unknown).'
    )
    external_urls: ExternalUrlObject
    'External URLs for this episode.'
    href: str
    'A link to the Web API endpoint providing full details of the episode.'
    id: str
    'The [Spotify ID](/documentation/web-api/concepts/spotify-uris-ids) for the episode.'
    images: List[ImageObject]
    'The cover art for the episode in various sizes, widest first.'
    is_externally_hosted: bool
    "True if the episode is hosted outside of Spotify's CDN."
    is_playable: bool
    'True if the episode is playable in the given market. Otherwise false.'
    languages: List[str]
    (
        'A list of the languages used in the episode, identified by their [ISO '
        '639-1](https://en.wikipedia.org/wiki/ISO_639) code.'
    )
    name: str
    'The name of the episode.'
    release_date: str
    (
        'The date the episode was first released, for example `"1981-12-15"`. Depending on the '
        'precision, it might be shown as `"1981"` or `"1981-12"`.'
    )
    release_date_precision: str
    'The precision with which `release_date` value is known.'
    type: str
    'The object type.'
    uri: str
    'The [Spotify URI](/documentation/web-api/concepts/spotify-uris-ids) for the episode.'


class _EpisodeObjectOptionalFields(TypedDict, total=False):
    language: str
    (
        'The language used in the episode, identified by a [ISO '
        '639](https://en.wikipedia.org/wiki/ISO_639) code. This field is deprecated and might be '
        'removed in the future. Please use the `languages` field instead.'
    )
    resume_point: ResumePointObject
    (
        "The user's most recent position in the episode. Set if the supplied access token is a "
        "user token and has the scope 'user-read-playback-position'."
    )
    restrictions: EpisodeRestrictionObject
    'Included in the response when a content restriction is applied.'


class EpisodeObject(_EpisodeObjectOptionalFields):
    audio_preview_url: Optional[str]
    'A URL to a 30 second preview (MP3 format) of the episode. `null` if not available.'
    description: str
    (
        'A description of the episode. HTML tags are stripped away from this field, use '
        '`html_description` field in case HTML tags are needed.'
    )
    html_description: str
    'A description of the episode. This field may contain HTML tags.'
    duration_ms: int
    'The episode length in milliseconds.'
    explicit: bool
    (
        'Whether or not the episode has explicit content (true = yes it does; false = no it does '
        'not OR unknown).'
    )
    external_urls: ExternalUrlObject
    'External URLs for this episode.'
    href: str
    'A link to the Web API endpoint providing full details of the episode.'
    id: str
    'The [Spotify ID](/documentation/web-api/concepts/spotify-uris-ids) for the episode.'
    images: List[ImageObject]
    'The cover art for the episode in various sizes, widest first.'
    is_externally_hosted: bool
    "True if the episode is hosted outside of Spotify's CDN."
    is_playable: bool
    'True if the episode is playable in the given market. Otherwise false.'
    languages: List[str]
    (
        'A list of the languages used in the episode, identified by their [ISO '
        '639-1](https://en.wikipedia.org/wiki/ISO_639) code.'
    )
    name: str
    'The name of the episode.'
    release_date: str
    (
        'The date the episode was first released, for example `"1981-12-15"`. Depending on the '
        'precision, it might be shown as `"1981"` or `"1981-12"`.'
    )
    release_date_precision: str
    'The precision with which `release_date` value is known.'
    type: str
    'The object type.'
    uri: str
    'The [Spotify URI](/documentation/web-api/concepts/spotify-uris-ids) for the episode.'
    show: SimplifiedShowObject
    'The show on which the episode belongs.'


class EpisodeRestrictionObject(TypedDict, total=False):
    reason: str
    (
        'The reason for the restriction. Supported values: - `market` - The content item is not '
        'available in the given market. - `product` - The content item is not available for the '
        "user's subscription type. - `explicit` - The content item is explicit and the user's "
        'account is set to not play explicit content. Additional reasons may be added in the '
        'future. **Note**: If you use this field, make sure that your application safely handles '
        'unknown values.'
    )


class ErrorObject(TypedDict):
    status: int
    (
        'The HTTP status code (also returned in the response header; see [Response Status '
        'Codes](/documentation/web-api/concepts/api-calls#response-status-codes) for more '
        'information).'
    )
    message: str
    'A short description of the cause of the error.'


class ExplicitContentSettingsObject(TypedDict, total=False):
    filter_enabled: bool
    'When `true`, indicates that explicit content should not be played.'
    filter_locked: bool
    (
        "When `true`, indicates that the explicit content setting is locked and can't be changed "
        'by the user.'
    )


class ExternalIdObject(TypedDict, total=False):
    isrc: str
    (
        '[International Standard Recording '
        'Code](http://en.wikipedia.org/wiki/International_Standard_Recording_Code)'
    )
    ean: str
    (
        '[International Article '
        'Number](http://en.wikipedia.org/wiki/International_Article_Number_%28EAN%29)'
    )
    upc: str
    '[Universal Product Code](http://en.wikipedia.org/wiki/Universal_Product_Code)'


class ExternalUrlObject(TypedDict, total=False):
    spotify: str
    'The [Spotify URL](/documentation/web-api/concepts/spotify-uris-ids) for the object.'


class FollowersObject(TypedDict, total=False):
    href: Optional[str]
    'This will always be set to null, as the Web API does not support it at the moment.'
    total: int
    'The total number of followers.'


class Forbidden(TypedDict):
    (
        'Bad OAuth request (wrong consumer key, bad nonce, expired timestamp...). '
        "Unfortunately, re-authenticating the user won't help here."
    )
    error: ErrorObject


class ImageObject(TypedDict):
    'An image associated with a playlist.'
    url: str
    'The source URL of the image.'
    height: Optional[int]
    'The image height in pixels.'
    width: Optional[int]
    'The image width in pixels.'


class LinkedTrackObject(TypedDict, total=False):
    external_urls: ExternalUrlObject
    'Known external URLs for this track.'
    href: str
    'A link to the Web API endpoint providing full details of the track.'
    id: str
    'The [Spotify ID](/documentation/web-api/concepts/spotify-uris-ids) for the track.'
    type: str
    'The object type: "track".'
    uri: str
    'The [Spotify URI](/documentation/web-api/concepts/spotify-uris-ids) for the track.'


class ManyAlbums(TypedDict):
    (
        'One item per requested ID, in request order. Duplicate IDs have separate '
        'slots. An unavailable item is `null` in its original slot.'
    )
    albums: List[Union[AlbumObject, UnavailableBatchItem]]


class ManyArtists(TypedDict):
    (
        'One item per requested ID, in request order. Duplicate IDs have separate '
        'slots. An unavailable item is `null` in its original slot.'
    )
    artists: List[Union[ArtistObject, UnavailableBatchItem]]


class ManyAudioFeatures(TypedDict):
    'A set of audio features'
    audio_features: List[AudioFeaturesObject]


class ManyAudiobooks(TypedDict):
    (
        'One item per requested ID, in request order. Duplicate IDs have separate '
        'slots. An unavailable item is `null` in its original slot.'
    )
    audiobooks: List[Union[AudiobookObject, UnavailableBatchItem]]


class ManyChapters(TypedDict):
    (
        'One item per requested ID, in request order. Duplicate IDs have separate '
        'slots. An unavailable item is `null` in its original slot.'
    )
    chapters: List[Union[ChapterObject, UnavailableBatchItem]]


class ManyDevices(TypedDict):
    'A set of devices'
    devices: List[DeviceObject]


class ManyEpisodes(TypedDict):
    (
        'One item per requested ID, in request order. Duplicate IDs have separate '
        'slots. An unavailable item is `null` in its original slot.'
    )
    episodes: List[Union[EpisodeObject, UnavailableBatchItem]]


class ManyGenres(TypedDict):
    'A set of genres'
    genres: List[str]


class ManySimplifiedShows(TypedDict):
    (
        'One item per requested ID, in request order. Duplicate IDs have separate '
        'slots. An unavailable item is `null` in its original slot.'
    )
    shows: List[Union[SimplifiedShowObject, UnavailableBatchItem]]


class ManyTracks(TypedDict):
    (
        'One item per requested ID, in request order. Duplicate IDs have separate '
        'slots. An unavailable item is `null` in its original slot.'
    )
    tracks: List[Union[TrackObject, UnavailableBatchItem]]


class Markets(TypedDict, total=False):
    'A markets object with an array of country codes'
    markets: List[str]


class NarratorObject(TypedDict, total=False):
    name: str
    'The name of the Narrator.'


class NotFound(TypedDict):
    'The requested resource cannot be found.'
    error: ErrorObject


class PagedAlbums(TypedDict):
    'A paged set of albums'
    albums: PagingSimplifiedAlbumObject


class PagedCategories(TypedDict):
    'A paged set of categories'
    categories: PagingObject


class PagingArtistDiscographyAlbumObject(TypedDict):
    href: str
    'A link to the Web API endpoint returning the full result of the request'
    limit: int
    'The maximum number of items in the response (as set in the query or by default).'
    next: Optional[str]
    'URL to the next page of items. ( `null` if none)'
    offset: int
    'The offset of the items returned (as set in the query or by default)'
    previous: Optional[str]
    'URL to the previous page of items. ( `null` if none)'
    total: int
    'The total number of items available to return.'
    items: List[ArtistDiscographyAlbumObject]


class PagingArtistObject(TypedDict):
    href: str
    'A link to the Web API endpoint returning the full result of the request'
    limit: int
    'The maximum number of items in the response (as set in the query or by default).'
    next: Optional[str]
    'URL to the next page of items. ( `null` if none)'
    offset: int
    'The offset of the items returned (as set in the query or by default)'
    previous: Optional[str]
    'URL to the previous page of items. ( `null` if none)'
    total: int
    'The total number of items available to return.'
    items: List[ArtistObject]


class PagingFeaturedPlaylistObject(TypedDict, total=False):
    message: str
    'The localized message of a playlist.'
    playlists: PagingPlaylistObject


class PagingObject(TypedDict):
    href: str
    'A link to the Web API endpoint returning the full result of the request'
    limit: int
    'The maximum number of items in the response (as set in the query or by default).'
    next: Optional[str]
    'URL to the next page of items. ( `null` if none)'
    offset: int
    'The offset of the items returned (as set in the query or by default)'
    previous: Optional[str]
    'URL to the previous page of items. ( `null` if none)'
    total: int
    'The total number of items available to return.'


class PagingPlaylistObject(TypedDict):
    'A paged set of playlists.'
    href: str
    'A link to the Web API endpoint returning the full result of the request'
    limit: int
    'The maximum number of items in the response (as set in the query or by default).'
    next: Optional[str]
    'URL to the next page of items. ( `null` if none)'
    offset: int
    'The offset of the items returned (as set in the query or by default)'
    previous: Optional[str]
    'URL to the previous page of items. ( `null` if none)'
    total: int
    'The total number of items available to return.'
    items: List[SimplifiedPlaylistObject]


class PagingPlaylistTrackObject(TypedDict):
    href: str
    'A link to the Web API endpoint returning the full result of the request'
    limit: int
    'The maximum number of items in the response (as set in the query or by default).'
    next: Optional[str]
    'URL to the next page of items. ( `null` if none)'
    offset: int
    'The offset of the items returned (as set in the query or by default)'
    previous: Optional[str]
    'URL to the previous page of items. ( `null` if none)'
    total: int
    'The total number of items available to return.'
    items: List[PlaylistTrackObject]


class PagingSavedAlbumObject(TypedDict):
    href: str
    'A link to the Web API endpoint returning the full result of the request'
    limit: int
    'The maximum number of items in the response (as set in the query or by default).'
    next: Optional[str]
    'URL to the next page of items. ( `null` if none)'
    offset: int
    'The offset of the items returned (as set in the query or by default)'
    previous: Optional[str]
    'URL to the previous page of items. ( `null` if none)'
    total: int
    'The total number of items available to return.'
    items: List[SavedAlbumObject]


class PagingSavedAudiobookObject(TypedDict):
    href: str
    'A link to the Web API endpoint returning the full result of the request'
    limit: int
    'The maximum number of items in the response (as set in the query or by default).'
    next: Optional[str]
    'URL to the next page of items. ( `null` if none)'
    offset: int
    'The offset of the items returned (as set in the query or by default)'
    previous: Optional[str]
    'URL to the previous page of items. ( `null` if none)'
    total: int
    'The total number of items available to return.'
    items: List[SavedAudiobookObject]


class PagingSavedEpisodeObject(TypedDict):
    href: str
    'A link to the Web API endpoint returning the full result of the request'
    limit: int
    'The maximum number of items in the response (as set in the query or by default).'
    next: Optional[str]
    'URL to the next page of items. ( `null` if none)'
    offset: int
    'The offset of the items returned (as set in the query or by default)'
    previous: Optional[str]
    'URL to the previous page of items. ( `null` if none)'
    total: int
    'The total number of items available to return.'
    items: List[SavedEpisodeObject]


class PagingSavedShowObject(TypedDict):
    href: str
    'A link to the Web API endpoint returning the full result of the request'
    limit: int
    'The maximum number of items in the response (as set in the query or by default).'
    next: Optional[str]
    'URL to the next page of items. ( `null` if none)'
    offset: int
    'The offset of the items returned (as set in the query or by default)'
    previous: Optional[str]
    'URL to the previous page of items. ( `null` if none)'
    total: int
    'The total number of items available to return.'
    items: List[SavedShowObject]


class PagingSavedTrackObject(TypedDict):
    href: str
    'A link to the Web API endpoint returning the full result of the request'
    limit: int
    'The maximum number of items in the response (as set in the query or by default).'
    next: Optional[str]
    'URL to the next page of items. ( `null` if none)'
    offset: int
    'The offset of the items returned (as set in the query or by default)'
    previous: Optional[str]
    'URL to the previous page of items. ( `null` if none)'
    total: int
    'The total number of items available to return.'
    items: List[SavedTrackObject]


class PagingSimplifiedAlbumObject(TypedDict):
    href: str
    'A link to the Web API endpoint returning the full result of the request'
    limit: int
    'The maximum number of items in the response (as set in the query or by default).'
    next: Optional[str]
    'URL to the next page of items. ( `null` if none)'
    offset: int
    'The offset of the items returned (as set in the query or by default)'
    previous: Optional[str]
    'URL to the previous page of items. ( `null` if none)'
    total: int
    'The total number of items available to return.'
    items: List[SimplifiedAlbumObject]


class PagingSimplifiedAudiobookObject(TypedDict):
    href: str
    'A link to the Web API endpoint returning the full result of the request'
    limit: int
    'The maximum number of items in the response (as set in the query or by default).'
    next: Optional[str]
    'URL to the next page of items. ( `null` if none)'
    offset: int
    'The offset of the items returned (as set in the query or by default)'
    previous: Optional[str]
    'URL to the previous page of items. ( `null` if none)'
    total: int
    'The total number of items available to return.'
    items: List[SimplifiedAudiobookObject]


class PagingSimplifiedChapterObject(TypedDict):
    href: str
    'A link to the Web API endpoint returning the full result of the request'
    limit: int
    'The maximum number of items in the response (as set in the query or by default).'
    next: Optional[str]
    'URL to the next page of items. ( `null` if none)'
    offset: int
    'The offset of the items returned (as set in the query or by default)'
    previous: Optional[str]
    'URL to the previous page of items. ( `null` if none)'
    total: int
    'The total number of items available to return.'
    items: List[SimplifiedChapterObject]


class PagingSimplifiedEpisodeObject(TypedDict):
    href: str
    'A link to the Web API endpoint returning the full result of the request'
    limit: int
    'The maximum number of items in the response (as set in the query or by default).'
    next: Optional[str]
    'URL to the next page of items. ( `null` if none)'
    offset: int
    'The offset of the items returned (as set in the query or by default)'
    previous: Optional[str]
    'URL to the previous page of items. ( `null` if none)'
    total: int
    'The total number of items available to return.'
    items: List[SimplifiedEpisodeObject]


class PagingSimplifiedShowObject(TypedDict):
    href: str
    'A link to the Web API endpoint returning the full result of the request'
    limit: int
    'The maximum number of items in the response (as set in the query or by default).'
    next: Optional[str]
    'URL to the next page of items. ( `null` if none)'
    offset: int
    'The offset of the items returned (as set in the query or by default)'
    previous: Optional[str]
    'URL to the previous page of items. ( `null` if none)'
    total: int
    'The total number of items available to return.'
    items: List[SimplifiedShowObject]


class PagingSimplifiedTrackObject(TypedDict):
    href: str
    'A link to the Web API endpoint returning the full result of the request'
    limit: int
    'The maximum number of items in the response (as set in the query or by default).'
    next: Optional[str]
    'URL to the next page of items. ( `null` if none)'
    offset: int
    'The offset of the items returned (as set in the query or by default)'
    previous: Optional[str]
    'URL to the previous page of items. ( `null` if none)'
    total: int
    'The total number of items available to return.'
    items: List[SimplifiedTrackObject]


class PagingTrackObject(TypedDict):
    href: str
    'A link to the Web API endpoint returning the full result of the request'
    limit: int
    'The maximum number of items in the response (as set in the query or by default).'
    next: Optional[str]
    'URL to the next page of items. ( `null` if none)'
    offset: int
    'The offset of the items returned (as set in the query or by default)'
    previous: Optional[str]
    'URL to the previous page of items. ( `null` if none)'
    total: int
    'The total number of items available to return.'
    items: List[TrackObject]


class PlayHistoryObject(TypedDict, total=False):
    track: TrackObject
    'The track the user listened to.'
    played_at: str
    'The date and time the track was played.'
    context: ContextObject
    'The context the track was played from.'


class PlaylistObject(TypedDict, total=False):
    collaborative: bool
    '`true` if the owner allows other users to modify the playlist.'
    description: Optional[str]
    'The playlist description. _Only returned for modified, verified playlists, otherwise_ `null`.'
    external_urls: ExternalUrlObject
    'Known external URLs for this playlist.'
    href: str
    'A link to the Web API endpoint providing full details of the playlist.'
    id: str
    'The [Spotify ID](/documentation/web-api/concepts/spotify-uris-ids) for the playlist.'
    images: List[ImageObject]
    (
        'Images for the playlist. The array may be empty or contain up to three images. The '
        'images are returned by size in descending order. See [Working with '
        'Playlists](/documentation/web-api/concepts/playlists). _**Note**: If returned, the '
        'source URL for the image (`url`) is temporary and will expire in less than a day._'
    )
    name: str
    'The name of the playlist.'
    owner: PlaylistOwnerObject
    'The user who owns the playlist'
    public: bool
    (
        "The playlist's public/private status (if it is added to the user's profile): `true` the "
        'playlist is public, `false` the playlist is private, `null` the playlist status is not '
        'relevant. For more about public/private status, see [Working with '
        'Playlists](/documentation/web-api/concepts/playlists)'
    )
    snapshot_id: str
    (
        'The version identifier for the current playlist. Can be supplied in other requests to '
        'target a specific playlist version'
    )
    items: PagingPlaylistTrackObject
    (
        'The items of the playlist. _**Note**: This field is only available for playlists owned '
        'by the current user or playlists the user is a collaborator of._'
    )
    tracks: PagingPlaylistTrackObject
    '**Deprecated:** Use `items` instead. The tracks of the playlist.'
    type: str
    'The object type: "playlist"'
    uri: str
    'The [Spotify URI](/documentation/web-api/concepts/spotify-uris-ids) for the playlist.'
    followers: FollowersObject
    'Information about the followers of the playlist.'


class PlaylistOwnerObject(TypedDict, total=False):
    'The user who owns a playlist.'
    external_urls: ExternalUrlObject
    'Known public external URLs for this user.'
    href: str
    'A link to the Web API endpoint for this user.'
    id: str
    'The [Spotify user ID](/documentation/web-api/concepts/spotify-uris-ids) for this user.'
    type: str
    'The object type.'
    uri: str
    'The [Spotify URI](/documentation/web-api/concepts/spotify-uris-ids) for this user.'
    display_name: Optional[str]
    "The name displayed on the user's profile. `null` if not available."


class PlaylistSnapshotId(TypedDict, total=False):
    'A snapshot ID for the playlist'
    snapshot_id: str


class PlaylistTrackObject(TypedDict, total=False):
    added_at: str
    (
        'The date and time the track or episode was added. _**Note**: some very old playlists may '
        'return `null` in this field._'
    )
    added_by: PlaylistUserObject
    (
        'The Spotify user who added the track or episode. _**Note**: some very old playlists may '
        'return `null` in this field._'
    )
    is_local: bool
    (
        'Whether this track or episode is a [local '
        'file](/documentation/web-api/concepts/playlists/#local-files) or not.'
    )
    item: Union[TrackObject, EpisodeObject]
    'Information about the track or episode.'
    track: Union[TrackObject, EpisodeObject]
    '**Deprecated:** Use `item` instead. Information about the track or episode.'


class PlaylistTracksRefObject(TypedDict, total=False):
    'A link to playlist items and their total count.'
    href: str
    "A link to the Web API endpoint where full details of the playlist's tracks can be retrieved."
    total: int
    'Number of tracks in the playlist.'


class PlaylistUserObject(TypedDict, total=False):
    external_urls: ExternalUrlObject
    'Known public external URLs for this user.'
    href: str
    'A link to the Web API endpoint for this user.'
    id: str
    'The [Spotify user ID](/documentation/web-api/concepts/spotify-uris-ids) for this user.'
    type: str
    'The object type.'
    uri: str
    'The [Spotify URI](/documentation/web-api/concepts/spotify-uris-ids) for this user.'


class PrivateUserObject(TypedDict, total=False):
    account_id: str
    (
        "A public, immutable identifier for the user's account. Use this field rather than `id` "
        'for account linking.'
    )
    country: str
    (
        "The country of the user, as set in the user's account profile. An [ISO 3166-1 alpha-2 "
        'country code](http://en.wikipedia.org/wiki/ISO_3166-1_alpha-2). _This field is only '
        'available when the current user has granted access to the '
        '[user-read-private](/documentation/web-api/concepts/scopes/#list-of-scopes) scope._'
    )
    display_name: str
    "The name displayed on the user's profile. `null` if not available."
    email: str
    (
        "The user's email address, as entered by the user when creating their account. "
        '_**Important!** This email address is unverified; there is no proof that it actually '
        'belongs to the user._ _This field is only available when the current user has granted '
        'access to the [user-read-email](/documentation/web-api/concepts/scopes/#list-of-scopes) '
        'scope._'
    )
    explicit_content: ExplicitContentSettingsObject
    (
        "The user's explicit content settings. _This field is only available when the current "
        'user has granted access to the '
        '[user-read-private](/documentation/web-api/concepts/scopes/#list-of-scopes) scope._'
    )
    external_urls: ExternalUrlObject
    'Known external URLs for this user.'
    followers: FollowersObject
    'Information about the followers of the user.'
    href: str
    'A link to the Web API endpoint for this user.'
    id: str
    'The [Spotify user ID](/documentation/web-api/concepts/spotify-uris-ids) for the user.'
    images: List[ImageObject]
    "The user's profile image."
    product: str
    (
        'The user\'s Spotify subscription level: "premium", "free", etc. (The subscription level '
        '"open" can be considered the same as "free".) _This field is only available when the '
        'current user has granted access to the '
        '[user-read-private](/documentation/web-api/concepts/scopes/#list-of-scopes) scope._'
    )
    type: str
    'The object type: "user"'
    uri: str
    'The [Spotify URI](/documentation/web-api/concepts/spotify-uris-ids) for the user.'


class PublicUserObject(TypedDict, total=False):
    display_name: Optional[str]
    "The name displayed on the user's profile. `null` if not available."
    external_urls: ExternalUrlObject
    'Known public external URLs for this user.'
    followers: FollowersObject
    'Information about the followers of this user.'
    href: str
    'A link to the Web API endpoint for this user.'
    id: str
    'The [Spotify user ID](/documentation/web-api/concepts/spotify-uris-ids) for this user.'
    images: List[ImageObject]
    "The user's profile image."
    type: str
    'The object type.'
    uri: str
    'The [Spotify URI](/documentation/web-api/concepts/spotify-uris-ids) for this user.'


class QueueObject(TypedDict, total=False):
    currently_playing: Union[TrackObject, EpisodeObject]
    'The currently playing track or episode. Can be `null`.'
    queue: List[Union[TrackObject, EpisodeObject]]
    'The tracks or episodes in the queue. Can be empty.'


class RecommendationSeedObject(TypedDict, total=False):
    afterFilteringSize: int
    'The number of tracks available after min\\_\\* and max\\_\\* filters have been applied.'
    afterRelinkingSize: int
    'The number of tracks available after relinking for regional availability.'
    href: str
    (
        'A link to the full track or artist data for this seed. For tracks this will be a link to '
        'a Track Object. For artists a link to an Artist Object. For genre seeds, this value will '
        'be `null`.'
    )
    id: str
    (
        'The id used to select this seed. This will be the same as the string used in the '
        '`seed_artists`, `seed_tracks` or `seed_genres` parameter.'
    )
    initialPoolSize: int
    'The number of recommended tracks available for this seed.'
    type: str
    'The entity type of this seed. One of `artist`, `track` or `genre`.'


class RecommendationsObject(TypedDict):
    seeds: List[RecommendationSeedObject]
    'An array of recommendation seed objects.'
    tracks: List[TrackObject]
    'An array of track objects ordered according to the parameters supplied.'


class ResumePointObject(TypedDict, total=False):
    fully_played: bool
    'Whether or not the episode has been fully played by the user.'
    resume_position_ms: int
    "The user's most recent position in the episode in milliseconds."


class SavedAlbumObject(TypedDict, total=False):
    added_at: str
    (
        'The date and time the album was saved Timestamps are returned in ISO 8601 format as '
        'Coordinated Universal Time (UTC) with a zero offset: YYYY-MM-DDTHH:MM:SSZ. If the time '
        'is imprecise (for example, the date/time of an album release), an additional field '
        'indicates the precision; see for example, release_date in an album object.'
    )
    album: AlbumObject
    'Information about the album.'


class SavedAudiobookObject(TypedDict, total=False):
    added_at: str
    (
        'The date and time the audiobook was saved Timestamps are returned in ISO 8601 format as '
        'Coordinated Universal Time (UTC) with a zero offset: YYYY-MM-DDTHH:MM:SSZ. If the time '
        'is imprecise (for example, the date/time of an album release), an additional field '
        'indicates the precision; see for example, release_date in an album object.'
    )
    audiobook: AudiobookObject
    'Information about the audiobook.'


class SavedEpisodeObject(TypedDict, total=False):
    added_at: str
    (
        'The date and time the episode was saved. Timestamps are returned in ISO 8601 format as '
        'Coordinated Universal Time (UTC) with a zero offset: YYYY-MM-DDTHH:MM:SSZ.'
    )
    episode: EpisodeObject
    'Information about the episode.'


class SavedShowObject(TypedDict, total=False):
    added_at: str
    (
        'The date and time the show was saved. Timestamps are returned in ISO 8601 format as '
        'Coordinated Universal Time (UTC) with a zero offset: YYYY-MM-DDTHH:MM:SSZ. If the time '
        'is imprecise (for example, the date/time of an album release), an additional field '
        'indicates the precision; see for example, release_date in an album object.'
    )
    show: SimplifiedShowObject
    'Information about the show.'


class SavedTrackObject(TypedDict, total=False):
    added_at: str
    (
        'The date and time the track was saved. Timestamps are returned in ISO 8601 format as '
        'Coordinated Universal Time (UTC) with a zero offset: YYYY-MM-DDTHH:MM:SSZ. If the time '
        'is imprecise (for example, the date/time of an album release), an additional field '
        'indicates the precision; see for example, release_date in an album object.'
    )
    track: TrackObject
    'Information about the track.'


class SearchItems(TypedDict, total=False):
    'Search response'
    tracks: PagingTrackObject
    artists: PagingArtistObject
    albums: PagingSimplifiedAlbumObject
    playlists: PagingPlaylistObject
    shows: PagingSimplifiedShowObject
    episodes: PagingSimplifiedEpisodeObject
    audiobooks: PagingSimplifiedAudiobookObject


class SectionObject(TypedDict, total=False):
    start: float
    'The starting point (in seconds) of the section.'
    duration: float
    'The duration (in seconds) of the section.'
    confidence: float
    'The confidence, from 0.0 to 1.0, of the reliability of the section\'s "designation".'
    loudness: float
    (
        'The overall loudness of the section in decibels (dB). Loudness values are useful for '
        'comparing relative loudness of sections within tracks.'
    )
    tempo: float
    (
        'The overall estimated tempo of the section in beats per minute (BPM). In musical '
        'terminology, tempo is the speed or pace of a given piece and derives directly from the '
        'average beat duration.'
    )
    tempo_confidence: float
    (
        'The confidence, from 0.0 to 1.0, of the reliability of the tempo. Some tracks contain '
        "tempo changes or sounds which don't contain tempo (like pure speech) which would "
        'correspond to a low value in this field.'
    )
    key: int
    (
        'The estimated overall key of the section. The values in this field ranging from 0 to 11 '
        'mapping to pitches using standard Pitch Class notation (E.g. 0 = C, 1 = C♯/D♭, 2 = '
        'D, and so on). If no key was detected, the value is -1.'
    )
    key_confidence: float
    (
        'The confidence, from 0.0 to 1.0, of the reliability of the key. Songs with many key '
        'changes may correspond to low values in this field.'
    )
    mode: float
    (
        'Indicates the modality (major or minor) of a section, the type of scale from which its '
        'melodic content is derived. This field will contain a 0 for "minor", a 1 for "major", or '
        'a -1 for no result. Note that the major key (e.g. C major) could more likely be confused '
        'with the minor key at 3 semitones lower (e.g. A minor) as both keys carry the same '
        'pitches.'
    )
    mode_confidence: float
    'The confidence, from 0.0 to 1.0, of the reliability of the `mode`.'
    time_signature: int
    time_signature_confidence: float
    (
        'The confidence, from 0.0 to 1.0, of the reliability of the `time_signature`. Sections '
        'with time signature changes may correspond to low values in this field.'
    )


class SegmentObject(TypedDict, total=False):
    start: float
    'The starting point (in seconds) of the segment.'
    duration: float
    'The duration (in seconds) of the segment.'
    confidence: float
    (
        'The confidence, from 0.0 to 1.0, of the reliability of the segmentation. Segments of the '
        'song which are difficult to logically segment (e.g: noise) may correspond to low values '
        'in this field.'
    )
    loudness_start: float
    (
        'The onset loudness of the segment in decibels (dB). Combined with `loudness_max` and '
        '`loudness_max_time`, these components can be used to describe the "attack" of the '
        'segment.'
    )
    loudness_max: float
    (
        'The peak loudness of the segment in decibels (dB). Combined with `loudness_start` and '
        '`loudness_max_time`, these components can be used to describe the "attack" of the '
        'segment.'
    )
    loudness_max_time: float
    (
        'The segment-relative offset of the segment peak loudness in seconds. Combined with '
        '`loudness_start` and `loudness_max`, these components can be used to desctibe the '
        '"attack" of the segment.'
    )
    loudness_end: float
    (
        'The offset loudness of the segment in decibels (dB). This value should be equivalent to '
        'the loudness_start of the following segment.'
    )
    pitches: List[float]
    (
        'Pitch content is given by a “chroma” vector, corresponding to the 12 pitch classes '
        'C, C#, D to B, with values ranging from 0 to 1 that describe the relative dominance of '
        'every pitch in the chromatic scale. For example a C Major chord would likely be '
        'represented by large values of C, E and G (i.e. classes 0, 4, and 7). Vectors are '
        'normalized to 1 by their strongest dimension, therefore noisy sounds are likely '
        'represented by values that are all close to 1, while pure tones are described by one '
        'value at 1 (the pitch) and others near 0. As can be seen below, the 12 vector indices '
        'are a combination of low-power spectrum values at their respective pitch frequencies. '
        '![pitch vector](/assets/audio/Pitch_vector.png)'
    )
    timbre: List[float]
    (
        'Timbre is the quality of a musical note or sound that distinguishes different types of '
        'musical instruments, or voices. It is a complex notion also referred to as sound color, '
        'texture, or tone quality, and is derived from the shape of a segment’s '
        'spectro-temporal surface, independently of pitch and loudness. The timbre feature is a '
        'vector that includes 12 unbounded values roughly centered around 0. Those values are '
        'high level abstractions of the spectral surface, ordered by degree of importance. For '
        'completeness however, the first dimension represents the average loudness of the '
        'segment; second emphasizes brightness; third is more closely correlated to the flatness '
        'of a sound; fourth to sounds with a stronger attack; etc. See an image below '
        'representing the 12 basis functions (i.e. template segments). ![timbre basis '
        'functions](/assets/audio/Timbre_basis_functions.png) The actual timbre of the segment is '
        'best described as a linear combination of these 12 basis functions weighted by the '
        'coefficient values: timbre = c1 x b1 + c2 x b2 + ... + c12 x b12, where c1 to c12 '
        'represent the 12 coefficients and b1 to b12 the 12 basis functions as displayed below. '
        'Timbre vectors are best used in comparison with each other.'
    )


class _ShowBaseOptionalFields(TypedDict, total=False):
    available_markets: List[str]
    (
        'A list of the countries in which the show can be played, identified by their [ISO 3166-1 '
        'alpha-2](http://en.wikipedia.org/wiki/ISO_3166-1_alpha-2) code. This field may be '
        'omitted when the request includes a `market` filter.'
    )


class ShowBase(_ShowBaseOptionalFields):
    copyrights: List[CopyrightObject]
    'The copyright statements of the show.'
    description: str
    (
        'A description of the show. HTML tags are stripped away from this field, use '
        '`html_description` field in case HTML tags are needed.'
    )
    html_description: str
    'A description of the show. This field may contain HTML tags.'
    explicit: bool
    (
        'Whether or not the show has explicit content (true = yes it does; false = no it does not '
        'OR unknown).'
    )
    external_urls: ExternalUrlObject
    'External URLs for this show.'
    href: str
    'A link to the Web API endpoint providing full details of the show.'
    id: str
    'The [Spotify ID](/documentation/web-api/concepts/spotify-uris-ids) for the show.'
    images: List[ImageObject]
    'The cover art for the show in various sizes, widest first.'
    is_externally_hosted: bool
    (
        "True if all of the shows episodes are hosted outside of Spotify's CDN. This field might "
        'be `null` in some cases.'
    )
    languages: List[str]
    (
        'A list of the languages used in the show, identified by their [ISO '
        '639](https://en.wikipedia.org/wiki/ISO_639) code.'
    )
    media_type: str
    'The media type of the show.'
    name: str
    'The name of the episode.'
    publisher: str
    'The publisher of the show.'
    type: str
    'The object type.'
    uri: str
    'The [Spotify URI](/documentation/web-api/concepts/spotify-uris-ids) for the show.'
    total_episodes: int
    'The total number of episodes in the show.'


class _ShowObjectOptionalFields(TypedDict, total=False):
    available_markets: List[str]
    (
        'A list of the countries in which the show can be played, identified by their [ISO 3166-1 '
        'alpha-2](http://en.wikipedia.org/wiki/ISO_3166-1_alpha-2) code. This field may be '
        'omitted when the request includes a `market` filter.'
    )


class ShowObject(_ShowObjectOptionalFields):
    copyrights: List[CopyrightObject]
    'The copyright statements of the show.'
    description: str
    (
        'A description of the show. HTML tags are stripped away from this field, use '
        '`html_description` field in case HTML tags are needed.'
    )
    html_description: str
    'A description of the show. This field may contain HTML tags.'
    explicit: bool
    (
        'Whether or not the show has explicit content (true = yes it does; false = no it does not '
        'OR unknown).'
    )
    external_urls: ExternalUrlObject
    'External URLs for this show.'
    href: str
    'A link to the Web API endpoint providing full details of the show.'
    id: str
    'The [Spotify ID](/documentation/web-api/concepts/spotify-uris-ids) for the show.'
    images: List[ImageObject]
    'The cover art for the show in various sizes, widest first.'
    is_externally_hosted: bool
    (
        "True if all of the shows episodes are hosted outside of Spotify's CDN. This field might "
        'be `null` in some cases.'
    )
    languages: List[str]
    (
        'A list of the languages used in the show, identified by their [ISO '
        '639](https://en.wikipedia.org/wiki/ISO_639) code.'
    )
    media_type: str
    'The media type of the show.'
    name: str
    'The name of the episode.'
    publisher: str
    'The publisher of the show.'
    type: str
    'The object type.'
    uri: str
    'The [Spotify URI](/documentation/web-api/concepts/spotify-uris-ids) for the show.'
    total_episodes: int
    'The total number of episodes in the show.'
    episodes: PagingSimplifiedEpisodeObject
    'The episodes of the show.'


class _SimplifiedAlbumObjectOptionalFields(TypedDict, total=False):
    available_markets: List[str]
    (
        'The markets in which the album is available: [ISO 3166-1 alpha-2 country '
        'codes](http://en.wikipedia.org/wiki/ISO_3166-1_alpha-2). _**NOTE**: an album is '
        'considered available in a market when at least 1 of its tracks is available in that '
        'market._ This field may be omitted when the request includes a `market` filter.'
    )
    restrictions: AlbumRestrictionObject
    'Included in the response when a content restriction is applied.'


class SimplifiedAlbumObject(_SimplifiedAlbumObjectOptionalFields):
    album_type: str
    'The type of the album.'
    total_tracks: int
    'The number of tracks in the album.'
    external_urls: ExternalUrlObject
    'Known external URLs for this album.'
    href: str
    'A link to the Web API endpoint providing full details of the album.'
    id: str
    'The [Spotify ID](/documentation/web-api/concepts/spotify-uris-ids) for the album.'
    images: List[ImageObject]
    'The cover art for the album in various sizes, widest first.'
    name: str
    'The name of the album. In case of an album takedown, the value may be an empty string.'
    release_date: str
    'The date the album was first released.'
    release_date_precision: str
    'The precision with which `release_date` value is known.'
    type: str
    'The object type.'
    uri: str
    'The [Spotify URI](/documentation/web-api/concepts/spotify-uris-ids) for the album.'
    artists: List[SimplifiedArtistObject]
    (
        'The artists of the album. Each artist object includes a link in `href` to more detailed '
        'information about the artist.'
    )


class SimplifiedArtistObject(TypedDict, total=False):
    external_urls: ExternalUrlObject
    'Known external URLs for this artist.'
    href: str
    'A link to the Web API endpoint providing full details of the artist.'
    id: str
    'The [Spotify ID](/documentation/web-api/concepts/spotify-uris-ids) for the artist.'
    name: str
    'The name of the artist.'
    type: str
    'The object type.'
    uri: str
    'The [Spotify URI](/documentation/web-api/concepts/spotify-uris-ids) for the artist.'


class _SimplifiedAudiobookObjectOptionalFields(TypedDict, total=False):
    available_markets: List[str]
    (
        'A list of the countries in which the audiobook can be played, identified by their [ISO '
        '3166-1 alpha-2](http://en.wikipedia.org/wiki/ISO_3166-1_alpha-2) code. This field may be '
        'omitted when the request includes a `market` filter.'
    )
    edition: str
    'The edition of the audiobook.'


class SimplifiedAudiobookObject(_SimplifiedAudiobookObjectOptionalFields):
    authors: List[AuthorObject]
    'The author(s) for the audiobook.'
    copyrights: List[CopyrightObject]
    'The copyright statements of the audiobook.'
    description: str
    (
        'A description of the audiobook. HTML tags are stripped away from this field, use '
        '`html_description` field in case HTML tags are needed.'
    )
    html_description: str
    'A description of the audiobook. This field may contain HTML tags.'
    explicit: bool
    (
        'Whether or not the audiobook has explicit content (true = yes it does; false = no it '
        'does not OR unknown).'
    )
    external_urls: ExternalUrlObject
    'External URLs for this audiobook.'
    href: str
    'A link to the Web API endpoint providing full details of the audiobook.'
    id: str
    'The [Spotify ID](/documentation/web-api/concepts/spotify-uris-ids) for the audiobook.'
    images: List[ImageObject]
    'The cover art for the audiobook in various sizes, widest first.'
    languages: List[str]
    (
        'A list of the languages used in the audiobook, identified by their [ISO '
        '639](https://en.wikipedia.org/wiki/ISO_639) code.'
    )
    media_type: str
    'The media type of the audiobook.'
    name: str
    'The name of the audiobook.'
    narrators: List[NarratorObject]
    'The narrator(s) for the audiobook.'
    publisher: str
    'The publisher of the audiobook.'
    type: str
    'The object type.'
    uri: str
    'The [Spotify URI](/documentation/web-api/concepts/spotify-uris-ids) for the audiobook.'
    total_chapters: int
    'The number of chapters in this audiobook.'


class _SimplifiedChapterObjectOptionalFields(TypedDict, total=False):
    available_markets: List[str]
    (
        'A list of the countries in which the chapter can be played, identified by their [ISO '
        '3166-1 alpha-2](http://en.wikipedia.org/wiki/ISO_3166-1_alpha-2) code.'
    )
    resume_point: ResumePointObject
    (
        "The user's most recent position in the chapter. Set if the supplied access token is a "
        "user token and has the scope 'user-read-playback-position'."
    )
    restrictions: ChapterRestrictionObject
    'Included in the response when a content restriction is applied.'


class SimplifiedChapterObject(_SimplifiedChapterObjectOptionalFields):
    audio_preview_url: Optional[str]
    'A URL to a 30 second preview (MP3 format) of the chapter. `null` if not available.'
    chapter_number: int
    'The number of the chapter'
    description: str
    (
        'A description of the chapter. HTML tags are stripped away from this field, use '
        '`html_description` field in case HTML tags are needed.'
    )
    html_description: str
    'A description of the chapter. This field may contain HTML tags.'
    duration_ms: int
    'The chapter length in milliseconds.'
    explicit: bool
    (
        'Whether or not the chapter has explicit content (true = yes it does; false = no it does '
        'not OR unknown).'
    )
    external_urls: ExternalUrlObject
    'External URLs for this chapter.'
    href: str
    'A link to the Web API endpoint providing full details of the chapter.'
    id: str
    'The [Spotify ID](/documentation/web-api/concepts/spotify-uris-ids) for the chapter.'
    images: List[ImageObject]
    'The cover art for the chapter in various sizes, widest first.'
    is_playable: bool
    'True if the chapter is playable in the given market. Otherwise false.'
    languages: List[str]
    (
        'A list of the languages used in the chapter, identified by their [ISO '
        '639-1](https://en.wikipedia.org/wiki/ISO_639) code.'
    )
    name: str
    'The name of the chapter.'
    release_date: str
    (
        'The date the chapter was first released, for example `"1981-12-15"`. Depending on the '
        'precision, it might be shown as `"1981"` or `"1981-12"`.'
    )
    release_date_precision: str
    'The precision with which `release_date` value is known.'
    type: str
    'The object type.'
    uri: str
    'The [Spotify URI](/documentation/web-api/concepts/spotify-uris-ids) for the chapter.'


class _SimplifiedEpisodeObjectOptionalFields(TypedDict, total=False):
    language: str
    (
        'The language used in the episode, identified by a [ISO '
        '639](https://en.wikipedia.org/wiki/ISO_639) code. This field is deprecated and might be '
        'removed in the future. Please use the `languages` field instead.'
    )
    resume_point: ResumePointObject
    (
        "The user's most recent position in the episode. Set if the supplied access token is a "
        "user token and has the scope 'user-read-playback-position'."
    )
    restrictions: EpisodeRestrictionObject
    'Included in the response when a content restriction is applied.'


class SimplifiedEpisodeObject(_SimplifiedEpisodeObjectOptionalFields):
    audio_preview_url: Optional[str]
    'A URL to a 30 second preview (MP3 format) of the episode. `null` if not available.'
    description: str
    (
        'A description of the episode. HTML tags are stripped away from this field, use '
        '`html_description` field in case HTML tags are needed.'
    )
    html_description: str
    'A description of the episode. This field may contain HTML tags.'
    duration_ms: int
    'The episode length in milliseconds.'
    explicit: bool
    (
        'Whether or not the episode has explicit content (true = yes it does; false = no it does '
        'not OR unknown).'
    )
    external_urls: ExternalUrlObject
    'External URLs for this episode.'
    href: str
    'A link to the Web API endpoint providing full details of the episode.'
    id: str
    'The [Spotify ID](/documentation/web-api/concepts/spotify-uris-ids) for the episode.'
    images: List[ImageObject]
    'The cover art for the episode in various sizes, widest first.'
    is_externally_hosted: bool
    "True if the episode is hosted outside of Spotify's CDN."
    is_playable: bool
    'True if the episode is playable in the given market. Otherwise false.'
    languages: List[str]
    (
        'A list of the languages used in the episode, identified by their [ISO '
        '639-1](https://en.wikipedia.org/wiki/ISO_639) code.'
    )
    name: str
    'The name of the episode.'
    release_date: str
    (
        'The date the episode was first released, for example `"1981-12-15"`. Depending on the '
        'precision, it might be shown as `"1981"` or `"1981-12"`.'
    )
    release_date_precision: str
    'The precision with which `release_date` value is known.'
    type: str
    'The object type.'
    uri: str
    'The [Spotify URI](/documentation/web-api/concepts/spotify-uris-ids) for the episode.'


class SimplifiedPlaylistObject(TypedDict, total=False):
    'A simplified representation of a playlist.'
    collaborative: bool
    '`true` if the owner allows other users to modify the playlist.'
    description: str
    'The playlist description. _Only returned for modified, verified playlists, otherwise_ `null`.'
    external_urls: ExternalUrlObject
    'Known external URLs for this playlist.'
    href: str
    'A link to the Web API endpoint providing full details of the playlist.'
    id: str
    'The [Spotify ID](/documentation/web-api/concepts/spotify-uris-ids) for the playlist.'
    images: List[ImageObject]
    (
        'Images for the playlist. The array may be empty or contain up to three images. The '
        'images are returned by size in descending order. See [Working with '
        'Playlists](/documentation/web-api/concepts/playlists). _**Note**: If returned, the '
        'source URL for the image (`url`) is temporary and will expire in less than a day._'
    )
    name: str
    'The name of the playlist.'
    owner: PlaylistOwnerObject
    'The user who owns the playlist'
    public: bool
    (
        "The playlist's public/private status (if it is added to the user's profile): `true` the "
        'playlist is public, `false` the playlist is private, `null` the playlist status is not '
        'relevant. For more about public/private status, see [Working with '
        'Playlists](/documentation/web-api/concepts/playlists)'
    )
    snapshot_id: str
    (
        'The version identifier for the current playlist. Can be supplied in other requests to '
        'target a specific playlist version'
    )
    items: PlaylistTracksRefObject
    (
        'A collection containing a link ( `href` ) to the Web API endpoint where full details of '
        "the playlist's items can be retrieved, along with the `total` number of items in the "
        'playlist. Note, a track object may be `null`. This can happen if a track is no longer '
        'available.'
    )
    tracks: PlaylistTracksRefObject
    (
        '**Deprecated:** Use `items` instead. A collection containing a link ( `href` ) to the '
        "Web API endpoint where full details of the playlist's tracks can be retrieved, along "
        'with the `total` number of tracks in the playlist. Note, a track object may be `null`. '
        'This can happen if a track is no longer available.'
    )
    type: str
    'The object type: "playlist"'
    uri: str
    'The [Spotify URI](/documentation/web-api/concepts/spotify-uris-ids) for the playlist.'


class _SimplifiedShowObjectOptionalFields(TypedDict, total=False):
    available_markets: List[str]
    (
        'A list of the countries in which the show can be played, identified by their [ISO 3166-1 '
        'alpha-2](http://en.wikipedia.org/wiki/ISO_3166-1_alpha-2) code. This field may be '
        'omitted when the request includes a `market` filter.'
    )


class SimplifiedShowObject(_SimplifiedShowObjectOptionalFields):
    copyrights: List[CopyrightObject]
    'The copyright statements of the show.'
    description: str
    (
        'A description of the show. HTML tags are stripped away from this field, use '
        '`html_description` field in case HTML tags are needed.'
    )
    html_description: str
    'A description of the show. This field may contain HTML tags.'
    explicit: bool
    (
        'Whether or not the show has explicit content (true = yes it does; false = no it does not '
        'OR unknown).'
    )
    external_urls: ExternalUrlObject
    'External URLs for this show.'
    href: str
    'A link to the Web API endpoint providing full details of the show.'
    id: str
    'The [Spotify ID](/documentation/web-api/concepts/spotify-uris-ids) for the show.'
    images: List[ImageObject]
    'The cover art for the show in various sizes, widest first.'
    is_externally_hosted: bool
    (
        "True if all of the shows episodes are hosted outside of Spotify's CDN. This field might "
        'be `null` in some cases.'
    )
    languages: List[str]
    (
        'A list of the languages used in the show, identified by their [ISO '
        '639](https://en.wikipedia.org/wiki/ISO_639) code.'
    )
    media_type: str
    'The media type of the show.'
    name: str
    'The name of the episode.'
    publisher: str
    'The publisher of the show.'
    type: str
    'The object type.'
    uri: str
    'The [Spotify URI](/documentation/web-api/concepts/spotify-uris-ids) for the show.'
    total_episodes: int
    'The total number of episodes in the show.'


class SimplifiedTrackObject(TypedDict, total=False):
    artists: List[SimplifiedArtistObject]
    (
        'The artists who performed the track. Each artist object includes a link in `href` to '
        'more detailed information about the artist.'
    )
    available_markets: List[str]
    (
        'A list of the countries in which the track can be played, identified by their [ISO '
        '3166-1 alpha-2](http://en.wikipedia.org/wiki/ISO_3166-1_alpha-2) code.'
    )
    disc_number: int
    'The disc number (usually `1` unless the album consists of more than one disc).'
    duration_ms: int
    'The track length in milliseconds.'
    explicit: bool
    (
        'Whether or not the track has explicit lyrics ( `true` = yes it does; `false` = no it '
        'does not OR unknown).'
    )
    external_urls: ExternalUrlObject
    'External URLs for this track.'
    href: str
    'A link to the Web API endpoint providing full details of the track.'
    id: str
    'The [Spotify ID](/documentation/web-api/concepts/spotify-uris-ids) for the track.'
    is_playable: bool
    (
        'Part of the response when [Track '
        'Relinking](/documentation/web-api/concepts/track-relinking/) is applied. If `true`, the '
        'track is playable in the given market. Otherwise `false`.'
    )
    linked_from: LinkedTrackObject
    (
        'Part of the response when [Track '
        'Relinking](/documentation/web-api/concepts/track-relinking/) is applied and is only part '
        'of the response if the track linking, in fact, exists. The requested track has been '
        'replaced with a different track. The track in the `linked_from` object contains '
        'information about the originally requested track.'
    )
    restrictions: TrackRestrictionObject
    'Included in the response when a content restriction is applied.'
    name: str
    'The name of the track.'
    preview_url: Optional[str]
    'A URL to a 30 second preview (MP3 format) of the track.'
    track_number: int
    (
        'The number of the track. If an album has several discs, the track number is the number '
        'on the specified disc.'
    )
    type: str
    'The object type: "track".'
    uri: str
    'The [Spotify URI](/documentation/web-api/concepts/spotify-uris-ids) for the track.'
    is_local: bool
    'Whether or not the track is from a local file.'


class TimeIntervalObject(TypedDict, total=False):
    start: float
    'The starting point (in seconds) of the time interval.'
    duration: float
    'The duration (in seconds) of the time interval.'
    confidence: float
    'The confidence, from 0.0 to 1.0, of the reliability of the interval.'


class TooManyRequests(TypedDict):
    'The app has exceeded its rate limits.'
    error: ErrorObject


class TrackObject(TypedDict, total=False):
    album: SimplifiedAlbumObject
    (
        'The album on which the track appears. The album object includes a link in `href` to full '
        'information about the album.'
    )
    artists: List[SimplifiedArtistObject]
    (
        'The artists who performed the track. Each artist object includes a link in `href` to '
        'more detailed information about the artist.'
    )
    available_markets: List[str]
    (
        'A list of the countries in which the track can be played, identified by their [ISO '
        '3166-1 alpha-2](http://en.wikipedia.org/wiki/ISO_3166-1_alpha-2) code.'
    )
    disc_number: int
    'The disc number (usually `1` unless the album consists of more than one disc).'
    duration_ms: int
    'The track length in milliseconds.'
    explicit: bool
    (
        'Whether or not the track has explicit lyrics ( `true` = yes it does; `false` = no it '
        'does not OR unknown).'
    )
    external_ids: ExternalIdObject
    'Known external IDs for the track.'
    external_urls: ExternalUrlObject
    'Known external URLs for this track.'
    href: str
    'A link to the Web API endpoint providing full details of the track.'
    id: str
    'The [Spotify ID](/documentation/web-api/concepts/spotify-uris-ids) for the track.'
    is_playable: bool
    (
        'Part of the response when [Track '
        'Relinking](/documentation/web-api/concepts/track-relinking) is applied. If `true`, the '
        'track is playable in the given market. Otherwise `false`.'
    )
    linked_from: LinkedTrackObject
    (
        'Part of the response when [Track '
        'Relinking](/documentation/web-api/concepts/track-relinking) is applied, and the '
        'requested track has been replaced with different track. The track in the `linked_from` '
        'object contains information about the originally requested track.'
    )
    restrictions: TrackRestrictionObject
    'Included in the response when a content restriction is applied.'
    name: str
    'The name of the track.'
    popularity: int
    (
        'The popularity of the track. The value will be between 0 and 100, with 100 being the '
        'most popular.<br/>The popularity of a track is a value between 0 and 100, with 100 being '
        'the most popular. The popularity is calculated by algorithm and is based, in the most '
        'part, on the total number of plays the track has had and how recent those plays '
        'are.<br/>Generally speaking, songs that are being played a lot now will have a higher '
        'popularity than songs that were played a lot in the past. Duplicate tracks (e.g. the '
        'same track from a single and an album) are rated independently. Artist and album '
        'popularity is derived mathematically from track popularity. _**Note**: the popularity '
        'value may lag actual popularity by a few days: the value is not updated in real time._'
    )
    preview_url: Optional[str]
    'A link to a 30 second preview (MP3 format) of the track. Can be `null`'
    track_number: int
    (
        'The number of the track. If an album has several discs, the track number is the number '
        'on the specified disc.'
    )
    type: str
    'The object type: "track".'
    uri: str
    'The [Spotify URI](/documentation/web-api/concepts/spotify-uris-ids) for the track.'
    is_local: bool
    'Whether or not the track is from a local file.'


class TrackRestrictionObject(TypedDict, total=False):
    reason: str
    (
        'The reason for the restriction. Supported values: - `market` - The content item is not '
        'available in the given market. - `product` - The content item is not available for the '
        "user's subscription type. - `explicit` - The content item is explicit and the user's "
        'account is set to not play explicit content. Additional reasons may be added in the '
        'future. **Note**: If you use this field, make sure that your application safely handles '
        'unknown values.'
    )


class Unauthorized(TypedDict):
    (
        'Bad or expired token. This can happen if the user revoked a token or the '
        'access token has expired. You should re-authenticate the user.'
    )
    error: ErrorObject


class UnavailableBatchItem(TypedDict, total=False):
    pass
