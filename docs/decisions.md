# Decisions

Dated decisions with the alternative rejected and why.

## 2026-12-31, rebased onto core 2026.12.3

The fork was three months behind core. The live system runs core's own
copy at 2026.12, which had gained per-queue crossfade and autoplay switches,
dashboard display players, spoken announcements, the app install flow and a
client pin of 1.8.1; installing the fork as it stood would have orphaned 50
switch entities, 2 dashboard players and 4 devices. Every file was merged
three ways (base core 2026.9.1, the fork, core 2026.12.3) and the tests were
ported again. Player and favorite-button unique ids and device identifiers
are the same in the fork and in core, and all entity snapshots equal core
2026.12.3's byte for byte.

What gave way to core:

- `services.py` is core's file with the fork's additions put back. Core
  replaced the `SERVICE_*` and `ATTR_*` module constants with the
  `MusicAssistantService` and `MusicAssistantServiceArgument` enums.
- An unknown or unloaded config entry id in an action now raises core's own
  `service_config_entry_not_found` and `service_config_entry_not_loaded`
  errors (from `service.async_get_config_entry`), so the fork's
  `entry_not_found` and `entry_not_loaded` strings are gone.
- The provider filter of `search` goes through the client, which accepts
  `providers` since 1.8.1. The raw `music/search` command and its notice
  are removed.
- Play media is sent to the picked player only on servers with schema 107
  or later, as core does; older servers still get the active queue, because
  they do not route the request themselves.
- The invalid server version repair issue has one id per config entry.
- Player entities are always the speaker device class. Core limits its
  entity actions to speakers so that they skip the new dashboard display
  players, so a player mapped to the TV class by its icon would have lost
  `play_media`, `play_announcement`, `transfer_queue` and `get_queue`.
  Rejected: adding the TV class to the action filter, which would route
  those actions to dashboard displays that cannot handle them.

What the fork keeps: certificate verification (`verify_ssl`, also stored by
the new app flow), the reconfigure flow that tries the stored token (core's
own reconfigure step is not used), the connection-loss logging, the MAC
based player identity migration, the translated errors, the intents,
`get_providers`, `sync_library` and its diagnostics. The new entity classes
(`MusicAssistantQueueSwitch`, `MusicAssistantDashboardEntity`,
`MusicAssistantDashboardPlayer`) opt in to in-place entity id changes like
the others.

The harness does not ship core's Supervisor, TTS and ffmpeg test fixtures,
so the three files that hold them are copied into `tests/` and the
requirements of `hassio`, `tts` and `ffmpeg` are pinned in
`requirements-dev.txt`. The manifest requirement is
`music-assistant-client>=1.8.1`, still a range for the reason given under
2026-10 below. The minimum Home Assistant is 2026.12.3, the release the
tests run on.

The MAC connection on player devices cannot attach a player to another
integration's device: since core 2026.8 a connection is unique per config
entry, not globally (`DeviceRegistryItems.get_entry` in
`helpers/device_registry.py`, developer blog 2026-07-21).

## 2026-12-31, actions for favorites, library, playlists and recommendations

Nine actions wrap client methods the server already offers:
`add_favorite`, `remove_favorite`, `add_to_library`, `remove_from_library`,
`create_playlist`, `add_playlist_tracks`, `remove_playlist_tracks`,
`get_recommendations` and `get_similar_tracks`. They take the item URI that
`search` and `get_library` return, because that is the only identifier
those actions give an automation; the integration splits it into the media
type and item id the server commands want. Removing a favorite or a library
item and editing a playlist need a `library://` URI, since the server
addresses those by library id, and anything else is refused before a
command is sent. Sub-folders inside a recommendation list are left out of
the response because they are not playable items. Rejected: separate
`media_type` and `item_id` fields, which no other action returns.

## 2026-12-07, the project is licensed under Apache-2.0, not MIT

The integration and its tests are derived from Home Assistant Core's
`music_assistant` integration at 2026.9.1, `intent.py` adapts core's
`HassMediaSearchAndPlay` handler, and the provider-filtered search follows
the Music Assistant client v1.5.1. All three are Apache-2.0, and most of each
derived file is still core's code, so the repository could not offer that
code under MIT. LICENSE is now the standard Apache License 2.0 text with
trooperthorn as the holder of this project's own changes, NOTICE.md credits
each upstream, the README gains a Credits section, and every derived file
that can carry a comment states at its top where it came from and that it
was modified here (section 4(b)). The only other author on `main` is the
release automation bot, so no contributor's consent was needed.

HACS and the Marketplace install only `custom_components/music_assistant`
from `music_assistant.zip`, so byte-identical copies of LICENSE and NOTICE.md
live in that folder; section 4(a) requires the licence to travel with every
distributed copy. `scripts/build_release_artifacts.py` refuses to validate
or build when a copy is missing or differs from the root file, and
`tests/test_release_archive.py` builds the archive and checks both are in it.

The brand images in `brand/` are the Music Assistant logo from the Home
Assistant brands repository, which publishes no licence. NOTICE.md carves
them out as their owner's trademarks, used only to identify the product,
and not licensed under Apache-2.0 by this project.

Rejected: keeping MIT, which misstates the terms of the core-derived code;
removing `brand/`, which fails the HACS brands check; and replacing the logo
with original artwork, which would no longer identify the product.

## 2026-12-07, minimum Home Assistant is 2026.12.0, tests run on pytest-homeassistant

The community harness `pytest-homeassistant-custom-component` has had no
release since 0.13.375 (2026-10-25), which pins core 2026.10.4. The suite
now runs on `pytest-homeassistant` 2026.12.0, the harness core releases from
its own `packages/pytest-homeassistant`, which pins core 2026.12.0 and needs
Python 3.14.2 or later. Test imports moved from
`pytest_homeassistant_custom_component` to `pytest_homeassistant`; core
2026.12.0's own tests import the same modules, so the 2026-09-13 import
rewrite now only changes the `homeassistant.components.music_assistant`
paths. `conftest.py` lost the autouse fixture that requested
`enable_custom_integrations` and its `snapshot` override: the harness's
`hass` fixture loads custom integrations by default, and the harness's own
`snapshot` fixture applies the Home Assistant serializer. That serializer
now writes a registry entry's `device_id` as the device's identifiers and
keeps an empty `config_subentry_id` as `None`, where the old one wrote
`<ANY>` for both, so the 11 registry entry snapshots were regenerated. No
other snapshot line changed, and the 22 entity snapshots now equal core
2026.12.0's. `pytest.ini` takes the harness's recommended settings,
including `-p no:respx` so core installs its httpx alias before respx is
imported. `pytest-cov` gets its own pin because the new harness does not
install it. CI fails unless pip installed `homeassistant` and
`pytest-homeassistant` 2026.12.0 on Python 3.14.2 or later, and `hacs.json`
follows the tested core. `homeassistant-stubs` stays at 2026.10.0, its last
release, which is an empty package marked deprecated because core ships its
own type information. The Security job pins bandit 1.9.4: under Python 3.14,
1.8.6 logged an exception for every file and still exited 0, so the weekly
run on 2026-11-30 (run 46505232552) checked nothing.

Rejected: staying on the community harness, which stops at core 2026.10.4,
and keeping the `snapshot` override, which only repeats the harness fixture.

## 2026-12-07, device info fields are set as attributes

`DeviceInfo` is a dataclass since core 2026.11, and from 2026.12 every
dict-style use logs a warning; it stops working in 2027.12 (developer blog
2026-11-19, "Dict-style access to device info is deprecated").
`player_device_info` now sets the model id, firmware version, MAC
connection, and serial number as attributes, and only when the server
reports them, so a field the server leaves out stays unset (`Undefined`) as
it did when the key was absent. Rejected: passing all four to the
constructor with `None` for missing values, because `None` is a value for
the device registry, not "not given".

## 2026-12-07, entity_id changes apply in place

Since core 2026.11 an `entity_id` change is applied in place, but a custom
integration's class that implements `async_added_to_hass` is still removed
and added again until it implements `async_entity_id_changed`; core removes
that fallback in 2027.11 (developer blog 2026-10-12, "New entity lifecycle
hooks"; core `helpers/entity.py`). The opt-in counts per class, so
`MusicAssistantEntity`, `MusicAssistantPlayerOptionEntity`, and
`MusicAssistantPlayer` each implement the hook and call `super()`. The
server subscriptions are keyed on the player id, so the first two have
nothing to re-key. The media player's `group_members` lists entity ids,
which can include its own when it is in a sync group, so the hook replaces
the old id with the new one before core writes the state. Other players
that list the renamed one pick up the new id at their next server update,
as they did when the entity was re-added. Rejected: dispatching a signal so
every player rebuilds its members at once, which adds wiring for an
attribute the next update corrects anyway.

## 2026-12-07, Marketplace categories and connectivity

The manifest declares the values core 2026.12.0 gives its own copy:
`categories` `media_entertainment.music_radio_services`, because the
integration plays music and radio from a library server, and `connectivity`
`network`, because it talks only to the Music Assistant server over its
WebSocket and HTTP API on the local network (found through zeroconf or the
app's discovery). Rejected: `cloud`, because the streaming providers sit
behind the server and the integration never calls them, and `host`, which
core describes as the machine Home Assistant runs on.

## 2026-10-08: Minimum Home Assistant is 2026.10.0, schemas use probatio

Core 2026.10 types flow, service and websocket schemas as probatio, so the
voluptuous schemas failed mypy (developer blog 2026-09-30, "Probatio is our
validation engine"). The integration now imports `probatio` directly, as core
does; runtime behavior is unchanged because core has validated with probatio
since 2026.9. The suite runs on core 2026.10.0 and `hacs.json` follows the
tested core. Media player names are imported from the submodules that define
them (`media_player.const`, `.browse_media`, `.errors`), because the 2026.10
package no longer re-exports them and mypy runs strict. The manifest declares
`music-assistant-client>=1.5.1`: core depends on the client, and hassfest
rejects an exact pin of a core dependency (main's Validate run had failed on it
since 2026-10-05). Rejected: aliasing `probatio as vol`, which core's lint
config bans.

## 2026-09-13, keep the `music_assistant` domain and override core

The fork keeps core's domain so a HACS download replaces the built-in copy
in place: no entity id, unique id, device, action, or discovery changes, and
uninstalling returns the user to core. Rejected: a new domain such as
`music_assistant_lm`. It would avoid the HACS override warning but would
create a second set of entities for the same players, break the app's
hassio discovery (which targets the `music_assistant` domain), and force
every dashboard and automation to be edited. The override warning is
accurate and the README says so.

## 2026-09-13, upstream comments stay, new code explains itself in docs

House rule is that code carries only what a reader needs at the point of
reading. Core's copy carries longer comments (the addon port explanation in
the hassio step, the pause-feature rationale, the username impersonation
note). They are left as they are, because the value of a small diff against
core when folding in the next monthly release outweighs the density rule,
which yamaha_ynca already applies to upstream code. Everything the fork
added explains itself in `design.md`, `security.md`, and this file.

## 2026-09-13, `verify_ssl` defaults differ for new and existing entries

Core connects with `verify_ssl=False` for everyone. Making verification the
default for existing entries would break every HTTPS setup with a
self-signed certificate on upgrade, with a config entry error and no clear
path. New entries default to on; entries without the key are treated as off
and can be switched on through reconfigure. Rejected: a repair issue for
every entry without the key. Most installations use plain HTTP or the app,
where the flag does nothing, so the issue would be noise for the majority.

## 2026-09-13, reconfigure tries the existing token first

A moved server (new IP, new port, HTTPS turned on) almost always keeps its
token store, so the reconfigure step tests the stored token against the new
address and only sends the user through the login steps when the server
rejects it. Rejected: always re-authenticating on reconfigure, which is
simpler but makes the common case (an address change) a full login.

## 2026-09-13, connection loss bookkeeping lives in `hass.data[DOMAIN]`

The Silver rule asks for one log line when the connection is lost and one
when it returns. `entry.runtime_data` is recreated on every setup attempt,
so it cannot remember that a loss was already logged across the retries
`ConfigEntryNotReady` triggers. A set of entry ids in `hass.data[DOMAIN]` is
the smallest cross-attempt state; it is cleared by `async_remove_entry`.
Rejected: relying on core's own "retrying setup" warning, which is logged
once by core but never marks the return.

## 2026-09-13, `PARALLEL_UPDATES = 0` everywhere

The integration never polls; all state arrives by event, and the server
serializes commands per player itself. Zero is the honest declaration.
Rejected: `1` on the action platforms, which would queue Home Assistant
side commands behind each other for no benefit.

## 2026-09-13, entity ids given to join and transfer must be this integration's

Core forwarded any entity's unique id to the server. Rejected: silently
skipping foreign entities, which hides a user mistake; the translated
validation error names the entity instead.

## 2026-09-13, bare media type names still browse

Only the tests pass `artist`, `album`, or `playlist` as a bare
`media_content_id`; the browse tree always emits full uris. The fallback
costs one enum lookup and keeps core's tests passing unchanged, which is
what proves the routing rewrite did not change the reachable behaviour.

## 2026-09-13, how the core tests were ported

`tests.common` and `tests.typing` become the harness modules of the same
name; `homeassistant.components.music_assistant` becomes
`custom_components.music_assistant` in imports and patch targets; fixture
loads drop the integration argument because the harness resolves
`tests/fixtures` from the calling test file (and `async_load_fixture` cannot
be used, because it resolves the path from an executor thread); the harness
snapshot extension is applied in `conftest.py`. Recorded so the next core
merge can repeat it mechanically.

## 2026-09-13, scanner findings that do not apply

`check_stale.py` flags `async_update_reload_and_abort` under the 2026.12
"update listener plus reload" rule; this integration registers no update
listener, so the reload-in-flow stays. The `hacs` minimum-version key is
documented in hacs-documentation `publish/start.md` and stays.

## 2026-09-14, play media goes to the player's own queue

Core resolved a play on a grouped member to the group leader's queue on the
Home Assistant side, which made the server's "Play Media overrides active
group" setting unreachable from Home Assistant (core#179724). The server's
`players/cmd/play_media` already implements both behaviours behind that
setting, so the integration now names the player it was asked to play on
and leaves the choice to the server. Rejected: reading the setting through
the config API and resolving in the integration, which duplicates server
logic and races config changes.

## 2026-09-14, identity migration by MAC address only

The mitigation for core#181304 renames a device and its entities to a new
player id only when the new player carries the same MAC address and the
old id is no longer a live player on the server. Both conditions are
needed: WiiM devices expose two live players (AirPlay and native) with one
MAC while both protocols are enabled, and merging those would collapse two
real players. Rejected: matching on name, which users change freely, and
matching on the serial number alone, which fewer providers publish.

## 2026-09-14, radio stations as channels

Home Assistant has no radio media class. Core used `music` for the radio
listing and then had to exclude radio from `music` searches so voice
requests for music would not return stations (core#173602), leaving no way
to ask for a station. `channel` is the class Home Assistant uses for
broadcast sources, so stations are listed and searched under it. Rejected:
reintroducing radio under `music`, which reopens core#173602.

## 2026-09-14, provider filter through the raw search command

Client 1.5.1 does not pass `providers` to `music/search` although the
server accepts it (and marks `library_only` deprecated). When the field is
set the integration sends the command itself and parses the result with
the models package; otherwise it keeps using the client method so the
existing tests and behaviour stay untouched. Revisit when the client pin
moves.
