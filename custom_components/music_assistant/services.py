# This file is derived from
# homeassistant/components/music_assistant/services.py in Home Assistant Core
# 2026.12.3 (https://github.com/home-assistant/core), which is licensed under
# the Apache License 2.0. It was modified in this repository. See NOTICE.md.
"""Custom actions (previously known as services) for the Music Assistant integration."""

from enum import StrEnum
from typing import TYPE_CHECKING

from homeassistant.components.media_player.const import (
    DOMAIN as MEDIA_PLAYER_DOMAIN,
    MediaPlayerDeviceClass,
)
from homeassistant.components.tts import DOMAIN as TTS_DOMAIN
from homeassistant.const import ATTR_NAME, CommonServiceArgument
from homeassistant.core import (
    HomeAssistant,
    ServiceCall,
    ServiceResponse,
    SupportsResponse,
    callback,
)
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv, service
from music_assistant_models.enums import AlbumType, MediaType, QueueOption
from music_assistant_models.media_items import BrowseFolder
import probatio

from .const import (
    ATTR_ALBUMS,
    ATTR_ARTISTS,
    ATTR_AUDIOBOOKS,
    ATTR_AVAILABLE,
    ATTR_DOMAIN,
    ATTR_INSTANCE_ID,
    ATTR_IS_STREAMING_PROVIDER,
    ATTR_ITEMS,
    ATTR_LIMIT,
    ATTR_MEDIA_TYPE,
    ATTR_OFFSET,
    ATTR_ORDER_BY,
    ATTR_PLAYLISTS,
    ATTR_PODCASTS,
    ATTR_PROVIDERS,
    ATTR_RADIO,
    ATTR_RECOMMENDATIONS,
    ATTR_TRACKS,
    ATTR_TYPE,
    DOMAIN,
)
from .helpers import (
    catch_musicassistant_error,
    catch_user_not_found,
    get_music_assistant_client,
    user_from_context,
)
from .schemas import (
    LIBRARY_RESULTS_SCHEMA,
    MEDIA_ITEM_SCHEMA,
    PROVIDERS_SCHEMA,
    RECOMMENDATIONS_SCHEMA,
    SEARCH_RESULT_SCHEMA,
    SIMILAR_TRACKS_SCHEMA,
    media_item_dict_from_mass_item,
)

if TYPE_CHECKING:
    from music_assistant_models.media_items import (
        Album,
        Artist,
        Audiobook,
        Playlist,
        Podcast,
        Radio,
        Track,
    )


DEFAULT_OFFSET = 0
DEFAULT_LIMIT = 25
DEFAULT_SORT_ORDER = "name"

# player-only entity services; dashboard display entities don't implement them
LIBRARY_PROVIDER = "library"
PLAYER_ENTITY_DEVICE_CLASSES = [MediaPlayerDeviceClass.SPEAKER]


class MusicAssistantService(StrEnum):
    """Store keys for Music Assistant services."""

    PLAY_MEDIA = "play_media"
    PLAY_ANNOUNCEMENT = "play_announcement"
    TRANSFER_QUEUE = "transfer_queue"
    GET_QUEUE = "get_queue"
    SEARCH = "search"
    GET_LIBRARY = "get_library"
    GET_PROVIDERS = "get_providers"
    SYNC_LIBRARY = "sync_library"
    ADD_FAVORITE = "add_favorite"
    REMOVE_FAVORITE = "remove_favorite"
    ADD_TO_LIBRARY = "add_to_library"
    REMOVE_FROM_LIBRARY = "remove_from_library"
    CREATE_PLAYLIST = "create_playlist"
    ADD_PLAYLIST_TRACKS = "add_playlist_tracks"
    REMOVE_PLAYLIST_TRACKS = "remove_playlist_tracks"
    GET_RECOMMENDATIONS = "get_recommendations"
    GET_SIMILAR_TRACKS = "get_similar_tracks"


class MusicAssistantServiceArgument(StrEnum):
    """Store keys for Music Assistant service arguments."""

    MEDIA_ID = "media_id"
    MEDIA_TYPE = "media_type"
    ARTIST = "artist"
    ALBUM = "album"
    ENQUEUE = "enqueue"
    RADIO_MODE = "radio_mode"
    SHUFFLE = "shuffle"
    START_ITEM = "start_item"
    USERNAME = "username"
    MESSAGE = "message"
    TTS_ENTITY_ID = "tts_entity_id"
    URL = "url"
    USE_PRE_ANNOUNCE = "use_pre_announce"
    PRE_ANNOUNCE_URL = "pre_announce_url"
    ANNOUNCE_VOLUME = "announce_volume"
    SOURCE_PLAYER = "source_player"
    AUTO_PLAY = "auto_play"
    NAME = "name"
    LIMIT = "limit"
    LIBRARY_ONLY = "library_only"
    FAVORITE = "favorite"
    SEARCH = "search"
    OFFSET = "offset"
    ORDER_BY = "order_by"
    ALBUM_TYPE = "album_type"
    ALBUM_ARTISTS_ONLY = "album_artists_only"
    PROVIDERS = "providers"
    MEDIA_TYPES = "media_types"
    URI = "uri"
    PROVIDER = "provider"
    PLAYLIST = "playlist"
    POSITIONS = "positions"


@callback
def async_setup_services(hass: HomeAssistant) -> None:
    """Register custom actions."""
    hass.services.async_register(
        DOMAIN,
        MusicAssistantService.SEARCH,
        handle_search,
        schema=probatio.Schema(
            {
                probatio.Required(CommonServiceArgument.CONFIG_ENTRY_ID): str,
                probatio.Required(MusicAssistantServiceArgument.NAME): cv.string,
                probatio.Optional(
                    MusicAssistantServiceArgument.MEDIA_TYPE
                ): probatio.All(probatio.EnsureList(), [probatio.Coerce(MediaType)]),
                probatio.Optional(MusicAssistantServiceArgument.ARTIST): cv.string,
                probatio.Optional(MusicAssistantServiceArgument.ALBUM): cv.string,
                probatio.Optional(
                    MusicAssistantServiceArgument.LIMIT, default=5
                ): probatio.Coerce(int),
                probatio.Optional(
                    MusicAssistantServiceArgument.LIBRARY_ONLY, default=False
                ): cv.boolean,
                probatio.Optional(
                    MusicAssistantServiceArgument.PROVIDERS
                ): probatio.All(probatio.EnsureList(), [cv.string]),
                probatio.Optional(MusicAssistantServiceArgument.USERNAME): cv.string,
            }
        ),
        supports_response=SupportsResponse.ONLY,
    )
    hass.services.async_register(
        DOMAIN,
        MusicAssistantService.GET_PROVIDERS,
        handle_get_providers,
        schema=probatio.Schema(
            {probatio.Required(CommonServiceArgument.CONFIG_ENTRY_ID): str}
        ),
        supports_response=SupportsResponse.ONLY,
    )
    hass.services.async_register(
        DOMAIN,
        MusicAssistantService.SYNC_LIBRARY,
        handle_sync_library,
        schema=probatio.Schema(
            {
                probatio.Required(CommonServiceArgument.CONFIG_ENTRY_ID): str,
                probatio.Optional(
                    MusicAssistantServiceArgument.MEDIA_TYPES
                ): probatio.All(probatio.EnsureList(), [probatio.Coerce(MediaType)]),
                probatio.Optional(
                    MusicAssistantServiceArgument.PROVIDERS
                ): probatio.All(probatio.EnsureList(), [cv.string]),
            }
        ),
    )
    hass.services.async_register(
        DOMAIN,
        MusicAssistantService.GET_LIBRARY,
        handle_get_library,
        schema=probatio.Schema(
            {
                probatio.Required(CommonServiceArgument.CONFIG_ENTRY_ID): str,
                probatio.Required(
                    MusicAssistantServiceArgument.MEDIA_TYPE
                ): probatio.Coerce(MediaType),
                probatio.Optional(MusicAssistantServiceArgument.FAVORITE): cv.boolean,
                probatio.Optional(MusicAssistantServiceArgument.SEARCH): cv.string,
                probatio.Optional(MusicAssistantServiceArgument.LIMIT): cv.positive_int,
                probatio.Optional(MusicAssistantServiceArgument.OFFSET): int,
                probatio.Optional(MusicAssistantServiceArgument.ORDER_BY): cv.string,
                probatio.Optional(
                    MusicAssistantServiceArgument.ALBUM_TYPE
                ): probatio.All(
                    probatio.EnsureList(),
                    [probatio.In([album_type.value for album_type in AlbumType])],
                ),
                probatio.Optional(
                    MusicAssistantServiceArgument.ALBUM_ARTISTS_ONLY
                ): cv.boolean,
                probatio.Optional(MusicAssistantServiceArgument.USERNAME): cv.string,
            }
        ),
        supports_response=SupportsResponse.ONLY,
    )
    hass.services.async_register(
        DOMAIN,
        MusicAssistantService.ADD_FAVORITE,
        handle_add_favorite,
        schema=probatio.Schema(
            {
                probatio.Required(CommonServiceArgument.CONFIG_ENTRY_ID): str,
                probatio.Required(MusicAssistantServiceArgument.URI): cv.string,
            }
        ),
    )
    hass.services.async_register(
        DOMAIN,
        MusicAssistantService.REMOVE_FAVORITE,
        handle_remove_favorite,
        schema=probatio.Schema(
            {
                probatio.Required(CommonServiceArgument.CONFIG_ENTRY_ID): str,
                probatio.Required(MusicAssistantServiceArgument.URI): cv.string,
            }
        ),
    )
    hass.services.async_register(
        DOMAIN,
        MusicAssistantService.ADD_TO_LIBRARY,
        handle_add_to_library,
        schema=probatio.Schema(
            {
                probatio.Required(CommonServiceArgument.CONFIG_ENTRY_ID): str,
                probatio.Required(MusicAssistantServiceArgument.URI): cv.string,
            }
        ),
        supports_response=SupportsResponse.OPTIONAL,
    )
    hass.services.async_register(
        DOMAIN,
        MusicAssistantService.REMOVE_FROM_LIBRARY,
        handle_remove_from_library,
        schema=probatio.Schema(
            {
                probatio.Required(CommonServiceArgument.CONFIG_ENTRY_ID): str,
                probatio.Required(MusicAssistantServiceArgument.URI): cv.string,
            }
        ),
    )
    hass.services.async_register(
        DOMAIN,
        MusicAssistantService.CREATE_PLAYLIST,
        handle_create_playlist,
        schema=probatio.Schema(
            {
                probatio.Required(CommonServiceArgument.CONFIG_ENTRY_ID): str,
                probatio.Required(MusicAssistantServiceArgument.NAME): cv.string,
                probatio.Optional(MusicAssistantServiceArgument.PROVIDER): cv.string,
            }
        ),
        supports_response=SupportsResponse.OPTIONAL,
    )
    hass.services.async_register(
        DOMAIN,
        MusicAssistantService.ADD_PLAYLIST_TRACKS,
        handle_add_playlist_tracks,
        schema=probatio.Schema(
            {
                probatio.Required(CommonServiceArgument.CONFIG_ENTRY_ID): str,
                probatio.Required(MusicAssistantServiceArgument.PLAYLIST): cv.string,
                probatio.Required(MusicAssistantServiceArgument.URI): probatio.All(
                    probatio.EnsureList(), [cv.string], probatio.Length(min=1)
                ),
            }
        ),
    )
    hass.services.async_register(
        DOMAIN,
        MusicAssistantService.REMOVE_PLAYLIST_TRACKS,
        handle_remove_playlist_tracks,
        schema=probatio.Schema(
            {
                probatio.Required(CommonServiceArgument.CONFIG_ENTRY_ID): str,
                probatio.Required(MusicAssistantServiceArgument.PLAYLIST): cv.string,
                probatio.Required(
                    MusicAssistantServiceArgument.POSITIONS
                ): probatio.All(
                    probatio.EnsureList(), [cv.positive_int], probatio.Length(min=1)
                ),
            }
        ),
    )
    hass.services.async_register(
        DOMAIN,
        MusicAssistantService.GET_RECOMMENDATIONS,
        handle_get_recommendations,
        schema=probatio.Schema(
            {
                probatio.Required(CommonServiceArgument.CONFIG_ENTRY_ID): str,
            }
        ),
        supports_response=SupportsResponse.ONLY,
    )
    hass.services.async_register(
        DOMAIN,
        MusicAssistantService.GET_SIMILAR_TRACKS,
        handle_get_similar_tracks,
        schema=probatio.Schema(
            {
                probatio.Required(CommonServiceArgument.CONFIG_ENTRY_ID): str,
                probatio.Required(MusicAssistantServiceArgument.URI): cv.string,
                probatio.Optional(
                    MusicAssistantServiceArgument.LIMIT, default=DEFAULT_LIMIT
                ): cv.positive_int,
            }
        ),
        supports_response=SupportsResponse.ONLY,
    )

    # Platform entity services
    service.async_register_platform_entity_service(
        hass,
        DOMAIN,
        MusicAssistantService.PLAY_MEDIA,
        entity_domain=MEDIA_PLAYER_DOMAIN,
        entity_device_classes=PLAYER_ENTITY_DEVICE_CLASSES,
        schema={
            probatio.Required(MusicAssistantServiceArgument.MEDIA_ID): probatio.All(
                probatio.EnsureList(), [cv.string]
            ),
            probatio.Optional(
                MusicAssistantServiceArgument.MEDIA_TYPE
            ): probatio.Coerce(MediaType),
            probatio.Optional(MusicAssistantServiceArgument.ENQUEUE): probatio.Coerce(
                QueueOption
            ),
            probatio.Optional(MusicAssistantServiceArgument.ARTIST): cv.string,
            probatio.Optional(MusicAssistantServiceArgument.ALBUM): cv.string,
            probatio.Optional(MusicAssistantServiceArgument.RADIO_MODE): cv.boolean,
            probatio.Optional(MusicAssistantServiceArgument.SHUFFLE): cv.boolean,
            probatio.Optional(MusicAssistantServiceArgument.START_ITEM): cv.string,
            probatio.Optional(MusicAssistantServiceArgument.USERNAME): cv.string,
        },
        func="_async_handle_play_media",
    )
    service.async_register_platform_entity_service(
        hass,
        DOMAIN,
        MusicAssistantService.PLAY_ANNOUNCEMENT,
        entity_domain=MEDIA_PLAYER_DOMAIN,
        entity_device_classes=PLAYER_ENTITY_DEVICE_CLASSES,
        schema=probatio.All(
            cv.make_entity_service_schema(
                {
                    probatio.Optional(MusicAssistantServiceArgument.URL): cv.string,
                    probatio.Inclusive(
                        MusicAssistantServiceArgument.MESSAGE, "spoken_announcement"
                    ): cv.string,
                    probatio.Inclusive(
                        MusicAssistantServiceArgument.TTS_ENTITY_ID,
                        "spoken_announcement",
                    ): probatio.All(cv.entity_id, cv.entity_domain(TTS_DOMAIN)),
                    probatio.Optional(
                        MusicAssistantServiceArgument.USE_PRE_ANNOUNCE
                    ): cv.boolean,
                    probatio.Optional(
                        MusicAssistantServiceArgument.PRE_ANNOUNCE_URL
                    ): cv.string,
                    probatio.Optional(
                        MusicAssistantServiceArgument.ANNOUNCE_VOLUME
                    ): probatio.Coerce(int),
                }
            ),
            probatio.AtLeastOne(
                MusicAssistantServiceArgument.URL, MusicAssistantServiceArgument.MESSAGE
            ),
            probatio.AtMostOne(
                MusicAssistantServiceArgument.URL, MusicAssistantServiceArgument.MESSAGE
            ),
        ),
        func="_async_handle_play_announcement",
    )
    service.async_register_platform_entity_service(
        hass,
        DOMAIN,
        MusicAssistantService.TRANSFER_QUEUE,
        entity_domain=MEDIA_PLAYER_DOMAIN,
        entity_device_classes=PLAYER_ENTITY_DEVICE_CLASSES,
        schema={
            probatio.Optional(
                MusicAssistantServiceArgument.SOURCE_PLAYER
            ): cv.entity_id,
            probatio.Optional(MusicAssistantServiceArgument.AUTO_PLAY): cv.boolean,
        },
        func="_async_handle_transfer_queue",
    )
    service.async_register_platform_entity_service(
        hass,
        DOMAIN,
        MusicAssistantService.GET_QUEUE,
        entity_domain=MEDIA_PLAYER_DOMAIN,
        entity_device_classes=PLAYER_ENTITY_DEVICE_CLASSES,
        schema={
            probatio.Optional(
                MusicAssistantServiceArgument.LIMIT, default=0
            ): cv.positive_int,
            probatio.Optional(
                MusicAssistantServiceArgument.OFFSET, default=DEFAULT_OFFSET
            ): cv.positive_int,
            probatio.Optional(MusicAssistantServiceArgument.USERNAME): cv.string,
        },
        func="_async_handle_get_queue",
        supports_response=SupportsResponse.ONLY,
    )


async def handle_search(call: ServiceCall) -> ServiceResponse:
    """Handle queue_command action."""
    mass = get_music_assistant_client(
        call.hass, call.data[CommonServiceArgument.CONFIG_ENTRY_ID]
    )
    search_name = call.data[MusicAssistantServiceArgument.NAME]
    search_artist = call.data.get(MusicAssistantServiceArgument.ARTIST)
    search_album = call.data.get(MusicAssistantServiceArgument.ALBUM)
    search_username = call.data.get(MusicAssistantServiceArgument.USERNAME)
    if search_album and search_artist:
        search_name = f"{search_artist} - {search_album} - {search_name}"
    elif search_album:
        search_name = f"{search_album} - {search_name}"
    elif search_artist:
        search_name = f"{search_artist} - {search_name}"
    with catch_user_not_found(search_username):
        search_results = await mass.music.search(
            search_query=search_name,
            media_types=call.data.get(
                MusicAssistantServiceArgument.MEDIA_TYPE, MediaType.ALL
            ),
            limit=call.data[MusicAssistantServiceArgument.LIMIT],
            library_only=call.data[MusicAssistantServiceArgument.LIBRARY_ONLY],
            user=search_username
            if search_username is not None
            else user_from_context(call.context),
            providers=call.data.get(MusicAssistantServiceArgument.PROVIDERS),
        )
    response: ServiceResponse = SEARCH_RESULT_SCHEMA(
        {
            ATTR_ARTISTS: [
                media_item_dict_from_mass_item(mass, item)
                for item in search_results.artists
            ],
            ATTR_ALBUMS: [
                media_item_dict_from_mass_item(mass, item)
                for item in search_results.albums
            ],
            ATTR_TRACKS: [
                media_item_dict_from_mass_item(mass, item)
                for item in search_results.tracks
            ],
            ATTR_PLAYLISTS: [
                media_item_dict_from_mass_item(mass, item)
                for item in search_results.playlists
            ],
            ATTR_RADIO: [
                media_item_dict_from_mass_item(mass, item)
                for item in search_results.radio
            ],
            ATTR_AUDIOBOOKS: [
                media_item_dict_from_mass_item(mass, item)
                for item in search_results.audiobooks
            ],
            ATTR_PODCASTS: [
                media_item_dict_from_mass_item(mass, item)
                for item in search_results.podcasts
            ],
        }
    )
    return response


async def handle_get_providers(call: ServiceCall) -> ServiceResponse:
    """Return the providers configured on the server."""
    mass = get_music_assistant_client(
        call.hass, call.data[CommonServiceArgument.CONFIG_ENTRY_ID]
    )
    response: ServiceResponse = PROVIDERS_SCHEMA(
        {
            ATTR_PROVIDERS: [
                {
                    ATTR_INSTANCE_ID: provider.instance_id,
                    ATTR_DOMAIN: provider.domain,
                    ATTR_NAME: provider.name,
                    ATTR_TYPE: provider.type.value,
                    ATTR_AVAILABLE: provider.available,
                    ATTR_IS_STREAMING_PROVIDER: provider.is_streaming_provider,
                }
                for provider in mass.providers
            ]
        }
    )
    return response


async def handle_sync_library(call: ServiceCall) -> None:
    """Start a library sync on the server."""
    mass = get_music_assistant_client(
        call.hass, call.data[CommonServiceArgument.CONFIG_ENTRY_ID]
    )
    await mass.music.start_sync(
        media_types=call.data.get(MusicAssistantServiceArgument.MEDIA_TYPES),
        providers=call.data.get(MusicAssistantServiceArgument.PROVIDERS),
    )


async def handle_get_library(call: ServiceCall) -> ServiceResponse:
    """Handle get_library action."""
    mass = get_music_assistant_client(
        call.hass, call.data[CommonServiceArgument.CONFIG_ENTRY_ID]
    )
    media_type = call.data[MusicAssistantServiceArgument.MEDIA_TYPE]
    limit = call.data.get(MusicAssistantServiceArgument.LIMIT, DEFAULT_LIMIT)
    offset = call.data.get(MusicAssistantServiceArgument.OFFSET, DEFAULT_OFFSET)
    order_by = call.data.get(MusicAssistantServiceArgument.ORDER_BY, DEFAULT_SORT_ORDER)
    username = call.data.get(MusicAssistantServiceArgument.USERNAME)
    base_params = {
        "favorite": call.data.get(MusicAssistantServiceArgument.FAVORITE),
        "search": call.data.get(MusicAssistantServiceArgument.SEARCH),
        "limit": limit,
        "offset": offset,
        "order_by": order_by,
        "user": username,
    }
    library_result: (
        list[Album]
        | list[Artist]
        | list[Track]
        | list[Radio]
        | list[Playlist]
        | list[Audiobook]
        | list[Podcast]
    )
    with catch_user_not_found(username):
        if media_type == MediaType.ALBUM:
            library_result = await mass.music.get_library_albums(
                **base_params,
                album_types=call.data.get(MusicAssistantServiceArgument.ALBUM_TYPE),
            )
        elif media_type == MediaType.ARTIST:
            library_result = await mass.music.get_library_artists(
                **base_params,
                album_artists_only=bool(
                    call.data.get(MusicAssistantServiceArgument.ALBUM_ARTISTS_ONLY)
                ),
            )
        elif media_type == MediaType.TRACK:
            library_result = await mass.music.get_library_tracks(
                **base_params,
            )
        elif media_type == MediaType.RADIO:
            library_result = await mass.music.get_library_radios(
                **base_params,
            )
        elif media_type == MediaType.PLAYLIST:
            library_result = await mass.music.get_library_playlists(
                **base_params,
            )
        elif media_type == MediaType.AUDIOBOOK:
            library_result = await mass.music.get_library_audiobooks(
                **base_params,
            )
        elif media_type == MediaType.PODCAST:
            library_result = await mass.music.get_library_podcasts(
                **base_params,
            )
        else:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="unsupported_media_type",
                translation_placeholders={"media_type": str(media_type)},
            )

    response: ServiceResponse = LIBRARY_RESULTS_SCHEMA(
        {
            ATTR_ITEMS: [
                media_item_dict_from_mass_item(mass, item) for item in library_result
            ],
            ATTR_LIMIT: limit,
            ATTR_OFFSET: offset,
            ATTR_ORDER_BY: order_by,
            ATTR_MEDIA_TYPE: media_type,
        }
    )
    return response


def _split_uri(uri: str) -> tuple[str, MediaType, str]:
    """Split an item uri into provider, media type and item id."""
    provider, _, path = uri.partition("://")
    media_type, _, item_id = path.partition("/")
    if not provider or not item_id or media_type not in MediaType:
        raise ServiceValidationError(
            translation_domain=DOMAIN,
            translation_key="invalid_uri",
            translation_placeholders={"uri": uri},
        )
    return provider, MediaType(media_type), item_id


def _split_library_uri(
    uri: str, expected_media_type: MediaType | None = None
) -> tuple[MediaType, str]:
    """Split the uri of a library item into media type and library item id."""
    provider, media_type, item_id = _split_uri(uri)
    if expected_media_type is not None and media_type is not expected_media_type:
        raise ServiceValidationError(
            translation_domain=DOMAIN,
            translation_key="unsupported_media_type",
            translation_placeholders={"media_type": media_type.value},
        )
    if provider != LIBRARY_PROVIDER:
        raise ServiceValidationError(
            translation_domain=DOMAIN,
            translation_key="not_library_item",
            translation_placeholders={"uri": uri},
        )
    return media_type, item_id


@catch_musicassistant_error
async def handle_add_favorite(call: ServiceCall) -> None:
    """Add an item to the favorites."""
    mass = get_music_assistant_client(
        call.hass, call.data[CommonServiceArgument.CONFIG_ENTRY_ID]
    )
    await mass.music.add_item_to_favorites(call.data[MusicAssistantServiceArgument.URI])


@catch_musicassistant_error
async def handle_remove_favorite(call: ServiceCall) -> None:
    """Remove a library item from the favorites."""
    mass = get_music_assistant_client(
        call.hass, call.data[CommonServiceArgument.CONFIG_ENTRY_ID]
    )
    media_type, item_id = _split_library_uri(
        call.data[MusicAssistantServiceArgument.URI]
    )
    await mass.music.remove_item_from_favorites(media_type, item_id)


@catch_musicassistant_error
async def handle_add_to_library(call: ServiceCall) -> ServiceResponse:
    """Add an item to the library."""
    mass = get_music_assistant_client(
        call.hass, call.data[CommonServiceArgument.CONFIG_ENTRY_ID]
    )
    item = await mass.music.add_item_to_library(
        call.data[MusicAssistantServiceArgument.URI]
    )
    if not call.return_response:
        return None
    response: ServiceResponse = MEDIA_ITEM_SCHEMA(
        media_item_dict_from_mass_item(mass, item)
    )
    return response


@catch_musicassistant_error
async def handle_remove_from_library(call: ServiceCall) -> None:
    """Remove an item from the library."""
    mass = get_music_assistant_client(
        call.hass, call.data[CommonServiceArgument.CONFIG_ENTRY_ID]
    )
    media_type, item_id = _split_library_uri(
        call.data[MusicAssistantServiceArgument.URI]
    )
    await mass.music.remove_item_from_library(media_type, item_id)


@catch_musicassistant_error
async def handle_create_playlist(call: ServiceCall) -> ServiceResponse:
    """Create a playlist."""
    mass = get_music_assistant_client(
        call.hass, call.data[CommonServiceArgument.CONFIG_ENTRY_ID]
    )
    playlist = await mass.music.create_playlist(
        call.data[MusicAssistantServiceArgument.NAME],
        call.data.get(MusicAssistantServiceArgument.PROVIDER),
    )
    if not call.return_response:
        return None
    response: ServiceResponse = MEDIA_ITEM_SCHEMA(
        media_item_dict_from_mass_item(mass, playlist)
    )
    return response


@catch_musicassistant_error
async def handle_add_playlist_tracks(call: ServiceCall) -> None:
    """Add tracks to a library playlist."""
    mass = get_music_assistant_client(
        call.hass, call.data[CommonServiceArgument.CONFIG_ENTRY_ID]
    )
    _, playlist_id = _split_library_uri(
        call.data[MusicAssistantServiceArgument.PLAYLIST], MediaType.PLAYLIST
    )
    await mass.music.add_playlist_tracks(
        playlist_id, call.data[MusicAssistantServiceArgument.URI]
    )


@catch_musicassistant_error
async def handle_remove_playlist_tracks(call: ServiceCall) -> None:
    """Remove tracks from a library playlist by position."""
    mass = get_music_assistant_client(
        call.hass, call.data[CommonServiceArgument.CONFIG_ENTRY_ID]
    )
    _, playlist_id = _split_library_uri(
        call.data[MusicAssistantServiceArgument.PLAYLIST], MediaType.PLAYLIST
    )
    await mass.music.remove_playlist_tracks(
        playlist_id, tuple(call.data[MusicAssistantServiceArgument.POSITIONS])
    )


@catch_musicassistant_error
async def handle_get_recommendations(call: ServiceCall) -> ServiceResponse:
    """Return the recommendations of the server and its providers."""
    mass = get_music_assistant_client(
        call.hass, call.data[CommonServiceArgument.CONFIG_ENTRY_ID]
    )
    folders = await mass.music.recommendations(user=user_from_context(call.context))
    response: ServiceResponse = RECOMMENDATIONS_SCHEMA(
        {
            ATTR_RECOMMENDATIONS: [
                {
                    ATTR_NAME: folder.name,
                    ATTR_ITEMS: [
                        media_item_dict_from_mass_item(mass, item)
                        for item in folder.items
                        if not isinstance(item, BrowseFolder)
                    ],
                }
                for folder in folders
            ]
        }
    )
    return response


@catch_musicassistant_error
async def handle_get_similar_tracks(call: ServiceCall) -> ServiceResponse:
    """Return tracks similar to the given track."""
    mass = get_music_assistant_client(
        call.hass, call.data[CommonServiceArgument.CONFIG_ENTRY_ID]
    )
    provider, media_type, item_id = _split_uri(
        call.data[MusicAssistantServiceArgument.URI]
    )
    if media_type is not MediaType.TRACK:
        raise ServiceValidationError(
            translation_domain=DOMAIN,
            translation_key="unsupported_media_type",
            translation_placeholders={"media_type": media_type.value},
        )
    tracks = await mass.music.similar_tracks(
        item_id, provider, limit=call.data[MusicAssistantServiceArgument.LIMIT]
    )
    response: ServiceResponse = SIMILAR_TRACKS_SCHEMA(
        {ATTR_TRACKS: [media_item_dict_from_mass_item(mass, track) for track in tracks]}
    )
    return response
