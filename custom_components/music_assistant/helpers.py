# This file is derived from homeassistant/components/music_assistant/helpers.py
# in Home Assistant Core 2026.12.3 (https://github.com/home-assistant/core),
# which is licensed under the Apache License 2.0. It was modified in this
# repository. See NOTICE.md.
"""Helpers for the Music Assistant integration."""

from collections.abc import Callable, Coroutine, Generator
from contextlib import contextmanager
import functools
from typing import TYPE_CHECKING, Any

from homeassistant.core import Context, HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import entity_registry as er, service
from music_assistant_client.exceptions import InvalidServerVersion
from music_assistant_client.helpers import LinkedUser
from music_assistant_models.auth import AuthProviderType
from music_assistant_models.errors import MusicAssistantError, UserNotFoundError

from .const import DASHBOARD_ID_PREFIX, DOMAIN

if TYPE_CHECKING:
    from music_assistant_client import MusicAssistantClient

    from . import MusicAssistantConfigEntry


def dashboard_identifier(dashboard_id: str) -> str:
    """Return the device identifier and entity unique id of a dashboard display."""
    return f"{DASHBOARD_ID_PREFIX}{dashboard_id}"


def catch_musicassistant_error[**P, R](
    func: Callable[P, Coroutine[Any, Any, R]],
) -> Callable[P, Coroutine[Any, Any, R]]:
    """Convert a Music Assistant server error into a translated HA error."""

    @functools.wraps(func)
    async def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
        """Catch Music Assistant errors and convert to Home Assistant error."""
        try:
            return await func(*args, **kwargs)
        except InvalidServerVersion as err:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="server_too_old",
            ) from err
        except MusicAssistantError as err:
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="server_error",
                translation_placeholders={"error": str(err) or err.__class__.__name__},
            ) from err

    return wrapper


@contextmanager
def catch_user_not_found(username: str | None) -> Generator[None]:
    """Convert a server UserNotFoundError into a translated invalid_username error."""
    if username is None:
        yield
        return
    try:
        yield
    except UserNotFoundError as err:
        raise ServiceValidationError(
            translation_domain=DOMAIN,
            translation_key="invalid_username",
            translation_placeholders={"username": username},
        ) from err


def user_from_context(context: Context | None) -> LinkedUser | None:
    """Return the Music Assistant user to act as for the Home Assistant caller."""
    if context is None or context.user_id is None:
        return None
    # required=False: fall back to the default account if the user has no link
    return LinkedUser(
        provider=AuthProviderType.HOME_ASSISTANT,
        user_id=context.user_id,
        required=False,
    )


@callback
def get_music_assistant_client(
    hass: HomeAssistant, config_entry_id: str
) -> MusicAssistantClient:
    """Get the Music Assistant client for the given config entry."""
    entry: MusicAssistantConfigEntry = service.async_get_config_entry(
        hass, DOMAIN, config_entry_id
    )
    return entry.runtime_data.mass


@callback
def get_player_id_for_entity(hass: HomeAssistant, entity_id: str) -> str:
    """Resolve a Music Assistant media_player entity id to its player id.

    The unique id of every media_player entity this integration creates is
    the Music Assistant player id; entities of any other integration are
    rejected instead of having their unrelated unique id passed to the server.
    """
    entity_registry = er.async_get(hass)
    entry = entity_registry.async_get(entity_id)
    if entry is None or entry.platform != DOMAIN:
        raise ServiceValidationError(
            translation_domain=DOMAIN,
            translation_key="entity_not_music_assistant",
            translation_placeholders={"entity_id": entity_id},
        )
    return entry.unique_id
