"""Test the actions that change favorites, the library and playlists."""

from typing import Any
from unittest.mock import AsyncMock, MagicMock

from homeassistant.const import ATTR_CONFIG_ENTRY_ID
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from music_assistant_models.enums import MediaType
from music_assistant_models.errors import MusicAssistantError
from music_assistant_models.media_items import Playlist, RecommendationFolder, Track
import pytest

from custom_components.music_assistant.const import DOMAIN
from custom_components.music_assistant.services import MusicAssistantService

from .common import setup_integration_from_fixtures

TRACK_URI = "spotify--abc://track/5xyz"
LIBRARY_TRACK_URI = "library://track/12"
LIBRARY_PLAYLIST_URI = "library://playlist/40"


def _item(item_id: str, name: str, provider: str = "spotify--abc") -> dict[str, Any]:
    return {
        "item_id": item_id,
        "provider": provider,
        "name": name,
        "provider_mappings": [
            {
                "item_id": item_id,
                "provider_domain": provider.split("--")[0],
                "provider_instance": provider,
            }
        ],
    }


def _track(item_id: str, name: str, provider: str = "spotify--abc") -> Track:
    return Track.from_dict(_item(item_id, name, provider))


async def _call(
    hass: HomeAssistant,
    client: MagicMock,
    action: MusicAssistantService,
    data: dict[str, Any],
    *,
    return_response: bool = False,
) -> Any:
    entry = await setup_integration_from_fixtures(hass, client)
    return await hass.services.async_call(
        DOMAIN,
        action,
        {ATTR_CONFIG_ENTRY_ID: entry.entry_id, **data},
        blocking=True,
        return_response=return_response,
    )


async def test_add_favorite(
    hass: HomeAssistant, music_assistant_client: MagicMock
) -> None:
    """A uri from any provider is added to the favorites."""
    music_assistant_client.music.add_item_to_favorites = AsyncMock()
    await _call(
        hass,
        music_assistant_client,
        MusicAssistantService.ADD_FAVORITE,
        {"uri": TRACK_URI},
    )
    music_assistant_client.music.add_item_to_favorites.assert_awaited_once_with(
        TRACK_URI
    )


async def test_remove_favorite(
    hass: HomeAssistant, music_assistant_client: MagicMock
) -> None:
    """A library uri is split into the media type and id the server expects."""
    music_assistant_client.music.remove_item_from_favorites = AsyncMock()
    await _call(
        hass,
        music_assistant_client,
        MusicAssistantService.REMOVE_FAVORITE,
        {"uri": LIBRARY_TRACK_URI},
    )
    music_assistant_client.music.remove_item_from_favorites.assert_awaited_once_with(
        MediaType.TRACK, "12"
    )


async def test_add_to_library(
    hass: HomeAssistant, music_assistant_client: MagicMock
) -> None:
    """Adding an item returns the library item with its library uri."""
    library_track = _track("12", "Tennessee Whiskey", "library")
    music_assistant_client.music.add_item_to_library = AsyncMock(
        return_value=library_track
    )
    response = await _call(
        hass,
        music_assistant_client,
        MusicAssistantService.ADD_TO_LIBRARY,
        {"uri": TRACK_URI},
        return_response=True,
    )
    music_assistant_client.music.add_item_to_library.assert_awaited_once_with(TRACK_URI)
    assert response["uri"] == LIBRARY_TRACK_URI
    assert response["name"] == "Tennessee Whiskey"


async def test_remove_from_library(
    hass: HomeAssistant, music_assistant_client: MagicMock
) -> None:
    """A library uri is removed from the library."""
    music_assistant_client.music.remove_item_from_library = AsyncMock()
    await _call(
        hass,
        music_assistant_client,
        MusicAssistantService.REMOVE_FROM_LIBRARY,
        {"uri": LIBRARY_TRACK_URI},
    )
    music_assistant_client.music.remove_item_from_library.assert_awaited_once_with(
        MediaType.TRACK, "12"
    )


@pytest.mark.parametrize(
    "action",
    [
        MusicAssistantService.REMOVE_FAVORITE,
        MusicAssistantService.REMOVE_FROM_LIBRARY,
    ],
)
async def test_remove_needs_a_library_uri(
    hass: HomeAssistant,
    music_assistant_client: MagicMock,
    action: MusicAssistantService,
) -> None:
    """A provider uri is refused before anything is sent to the server."""
    with pytest.raises(ServiceValidationError) as err:
        await _call(hass, music_assistant_client, action, {"uri": TRACK_URI})
    assert err.value.translation_key == "not_library_item"


@pytest.mark.parametrize("uri", ["not a uri", "library://track", "library://bogus/1"])
async def test_invalid_uri(
    hass: HomeAssistant, music_assistant_client: MagicMock, uri: str
) -> None:
    """Text that is not an item uri is refused."""
    with pytest.raises(ServiceValidationError) as err:
        await _call(
            hass,
            music_assistant_client,
            MusicAssistantService.REMOVE_FAVORITE,
            {"uri": uri},
        )
    assert err.value.translation_key == "invalid_uri"


async def test_create_playlist(
    hass: HomeAssistant, music_assistant_client: MagicMock
) -> None:
    """A new playlist is created and returned."""
    playlist = Playlist.from_dict(_item("40", "Road trip", "library"))
    music_assistant_client.music.create_playlist = AsyncMock(return_value=playlist)
    response = await _call(
        hass,
        music_assistant_client,
        MusicAssistantService.CREATE_PLAYLIST,
        {"name": "Road trip", "provider": "spotify--abc"},
        return_response=True,
    )
    music_assistant_client.music.create_playlist.assert_awaited_once_with(
        "Road trip", "spotify--abc"
    )
    assert response["uri"] == LIBRARY_PLAYLIST_URI
    assert response["name"] == "Road trip"


async def test_add_playlist_tracks(
    hass: HomeAssistant, music_assistant_client: MagicMock
) -> None:
    """Tracks are added to a library playlist; a single uri is accepted."""
    music_assistant_client.music.add_playlist_tracks = AsyncMock(return_value=None)
    await _call(
        hass,
        music_assistant_client,
        MusicAssistantService.ADD_PLAYLIST_TRACKS,
        {"playlist": LIBRARY_PLAYLIST_URI, "uri": TRACK_URI},
    )
    music_assistant_client.music.add_playlist_tracks.assert_awaited_once_with(
        "40", [TRACK_URI]
    )


async def test_remove_playlist_tracks(
    hass: HomeAssistant, music_assistant_client: MagicMock
) -> None:
    """Tracks are removed from a library playlist by position."""
    music_assistant_client.music.remove_playlist_tracks = AsyncMock(return_value=None)
    await _call(
        hass,
        music_assistant_client,
        MusicAssistantService.REMOVE_PLAYLIST_TRACKS,
        {"playlist": LIBRARY_PLAYLIST_URI, "positions": [1, 3]},
    )
    music_assistant_client.music.remove_playlist_tracks.assert_awaited_once_with(
        "40", (1, 3)
    )


async def test_playlist_actions_need_a_playlist(
    hass: HomeAssistant, music_assistant_client: MagicMock
) -> None:
    """A uri of another media type is refused as the playlist."""
    with pytest.raises(ServiceValidationError) as err:
        await _call(
            hass,
            music_assistant_client,
            MusicAssistantService.ADD_PLAYLIST_TRACKS,
            {"playlist": LIBRARY_TRACK_URI, "uri": TRACK_URI},
        )
    assert err.value.translation_key == "unsupported_media_type"


async def test_get_recommendations(
    hass: HomeAssistant, music_assistant_client: MagicMock
) -> None:
    """Recommendation lists are returned with their items, without sub-folders."""
    folder = RecommendationFolder.from_dict(
        {
            "item_id": "recent",
            "provider": "library",
            "name": "Recently played",
            "items": [
                _track("1", "One").to_dict(),
                {
                    "item_id": "more",
                    "provider": "library",
                    "name": "More",
                    "media_type": "folder",
                },
            ],
        }
    )
    music_assistant_client.music.recommendations = AsyncMock(return_value=[folder])
    response = await _call(
        hass,
        music_assistant_client,
        MusicAssistantService.GET_RECOMMENDATIONS,
        {},
        return_response=True,
    )
    assert len(response["recommendations"]) == 1
    recommendation = response["recommendations"][0]
    assert recommendation["name"] == "Recently played"
    assert [item["uri"] for item in recommendation["items"]] == [
        "spotify--abc://track/1"
    ]


async def test_get_similar_tracks(
    hass: HomeAssistant, music_assistant_client: MagicMock
) -> None:
    """Similar tracks are looked up from the track's own provider."""
    music_assistant_client.music.similar_tracks = AsyncMock(
        return_value=[_track("2", "Two")]
    )
    response = await _call(
        hass,
        music_assistant_client,
        MusicAssistantService.GET_SIMILAR_TRACKS,
        {"uri": TRACK_URI, "limit": 10},
        return_response=True,
    )
    music_assistant_client.music.similar_tracks.assert_awaited_once_with(
        "5xyz", "spotify--abc", limit=10
    )
    assert [item["uri"] for item in response["tracks"]] == ["spotify--abc://track/2"]


async def test_get_similar_tracks_needs_a_track(
    hass: HomeAssistant, music_assistant_client: MagicMock
) -> None:
    """A uri of another media type is refused."""
    with pytest.raises(ServiceValidationError) as err:
        await _call(
            hass,
            music_assistant_client,
            MusicAssistantService.GET_SIMILAR_TRACKS,
            {"uri": LIBRARY_PLAYLIST_URI},
            return_response=True,
        )
    assert err.value.translation_key == "unsupported_media_type"


async def test_server_error_is_translated(
    hass: HomeAssistant, music_assistant_client: MagicMock
) -> None:
    """A server error reaches the caller as a translated error."""
    music_assistant_client.music.add_item_to_favorites = AsyncMock(
        side_effect=MusicAssistantError("provider is read-only")
    )
    with pytest.raises(HomeAssistantError) as err:
        await _call(
            hass,
            music_assistant_client,
            MusicAssistantService.ADD_FAVORITE,
            {"uri": TRACK_URI},
        )
    assert err.value.translation_key == "server_error"
