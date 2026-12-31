# Music Assistant for Home Assistant (Platinum rework)

<!-- ha-marketplace:exclude-start -->
![GitHub Release](https://img.shields.io/github/v/release/trooperthorn/ha_int_music_assistant?style=for-the-badge)
![HACS](https://img.shields.io/badge/HACS-Custom-orange.svg?style=for-the-badge)
![Home Assistant](https://img.shields.io/badge/Home_Assistant-2026.12.3-blue.svg?style=for-the-badge)
![License](https://img.shields.io/github/license/trooperthorn/ha_int_music_assistant?style=for-the-badge)
<!-- ha-marketplace:exclude-end -->

A custom integration that replaces the built-in `music_assistant` integration
with a version audited against the Home Assistant integration quality scale
and raised from Bronze to Platinum. It keeps the same domain, entity ids,
actions, and discovery, so installing it changes nothing in your dashboards
and automations; it fixes the defects listed in
[docs/upstream_findings.md](docs/upstream_findings.md) and adds the missing
Silver, Gold, and Platinum rules (diagnostics, a reconfigure flow, translated
errors, parallel-update limits, unavailability logging, and test coverage
above 95 percent).

*This is a community-developed integration and is not affiliated with the
Music Assistant project or the Open Home Foundation.*

## What changed against core

Fixes, each with a regression test:

- The browse tree and in-place search routed items by looking for the words
  `artist`, `album`, and `playlist` anywhere in the item uri, so a playlist or
  track whose uri contained one of those words was browsed as the wrong type.
  Routing now parses the `provider://type/id` uri.
- Setting the volume truncated the percentage (0.29 became 28); it now rounds.
- A direct `async_play_media` call without the `extra` mapping raised
  `KeyError`; the mapping is now optional, as the media player contract says.
- `join` and `transfer_queue` accepted any entity id and forwarded that
  entity's unique id to the server as a player id; entities of other
  integrations are now rejected with a translated error.
- Shuffle, repeat, and clear playlist silently did nothing without an active
  queue; they now raise a translated `ServiceValidationError`.
- `get_library`'s `album_type` field used a type annotation as its validator,
  so nothing was validated; it now validates against the server's album types
  and offers the two (live, soundtrack) the selector lacked.
- The device configuration URL pointed at the address the integration
  connects to, which for the Home Assistant app is the internal-only port 8094
  webserver; it now uses the browser-reachable address the server reports.
- The device record gains the MAC address, serial number, model id, and
  firmware version the server already provides.
- Player icons update when the player configuration changes, and
  `media_content_type` reflects podcasts and playlists instead of always
  reporting music.
- Removing a device while the entry is not loaded no longer raises a service
  error out of the device registry.
- An entity whose player was removed from the server no longer raises
  `KeyError` from its availability check between the removal event and the
  device cleanup.

Additions for the quality scale:

- `diagnostics.py` with the token and hardware identifiers redacted.
- A reconfigure flow for the server address and certificate verification that
  keeps the existing token when the server still accepts it.
- A `verify_ssl` choice in the setup and reconfigure forms. Core disabled
  certificate verification for every connection; new entries verify by
  default. Entries created before this change carry no stored choice and run
  without verification, and the reconfigure form pre-fills that off value, so
  verification stays off until the operator turns it on in the reconfigure
  form (see [docs/security.md](docs/security.md)).
- Every error a user can see carries a translation key; the config entry
  setup errors do too.
- The loss and return of the server connection are logged once each at info
  level.
- `PARALLEL_UPDATES = 0` on every platform, matching the push-based design.

## Requirements

- Home Assistant 2026.12.3 or newer on Python 3.14.
- A Music Assistant server, either the official app, the
  [trooperthorn library-manager app](https://github.com/trooperthorn/ha_app_music_assistant),
  or a standalone server with API schema 28 or newer (Music Assistant 2.4).

## Installation

<!-- ha-marketplace:exclude-start -->
### Marketplace

[![Open your Home Assistant instance and open a repository in the Marketplace.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=trooperthorn&repository=ha_int_music_assistant&category=integration)

The button opens this repository in the Home Assistant Marketplace, where
you install it. The Marketplace catalog does not accept integrations that
replace a core integration, so this one is added from the link, which needs
the Marketplace's GitHub connection.

### Manual

1. Download `music_assistant.zip` from the latest release and verify it
   (see Releases below).
2. Extract it into `custom_components/music_assistant` in your configuration
   directory.
3. Restart Home Assistant.
<!-- ha-marketplace:exclude-end -->

The Marketplace asks you to confirm before the first install, because this
integration replaces the built-in `music_assistant` integration. That is the
intent: a custom integration with the same domain takes precedence over the
core copy. When the built-in integration is already loaded, a repair asks
you to restart Home Assistant. Removing the custom copy restores the core
copy after a restart.

### Setup

An existing Music Assistant config entry keeps working unchanged. For a new
server, go to **Settings > Devices & Services > Add Integration**, search for
**Music Assistant**, enter the server URL and whether to verify its
certificate, and complete the login the server opens in your browser. Servers
running as a Home Assistant app are discovered automatically.

Afterwards **Reconfigure** on the entry changes the address or the
certificate choice without removing the entry.

## What it creates

Platform | What
---|---
`media_player` | One entity per player the server exposes to Home Assistant, with play, pause, stop, seek, volume, mute, power, shuffle, repeat, grouping, source and sound mode selection, browse, search, and announcements.
`button` | Favorite the item that is playing.
`number`, `select`, `switch`, `text` | Player options the server publishes (bass, treble, sound field, sleep timer, and so on); the less common ones are disabled by default.

Actions: `music_assistant.play_media`, `play_announcement`, `transfer_queue`,
`get_queue`, `search`, and `get_library` as in core, plus `get_providers`
(the configured providers with type and availability) and `sync_library`
(start a library sync for all or selected providers and media types).
`search` gains a `providers` filter.

Actions that change what is stored on the server, each taking the item URI
that `search` and `get_library` return:

Action | What
---|---
`add_favorite`, `remove_favorite` | Mark an item as a favorite, or clear the mark on a library item.
`add_to_library`, `remove_from_library` | Add a provider item to the library, or remove a library item together with the items that depend on it.
`create_playlist` | Create an empty playlist in the library or on a named provider and return it.
`add_playlist_tracks`, `remove_playlist_tracks` | Add tracks to a library playlist by URI, or remove them by position.
`get_recommendations` | The recommendation lists of the server and its providers.
`get_similar_tracks` | Tracks similar to a given track, from that track's provider.

Whether a change reaches the streaming account depends on the provider: Music
Assistant passes favorites and playlist edits on only for providers that
support it, and reports an error otherwise.

## Behaviour that differs from core on purpose

- Playing media on a player that is part of a group is sent to that player,
  so the server's "Play Media overrides active group" setting works from
  Home Assistant; with it on (the server default) the player leaves the
  group and plays alone. Turn the setting off in Music Assistant to keep
  the old redirect-to-group behaviour.
- A player whose power control is set to "none" follows its playback state
  instead of showing off.
- Radio stations use the channel media class in the media browser and in
  search, and a search result whose title matches the query exactly is
  returned first.
- A player that comes back under a different id but the same MAC address
  keeps its device and entity ids.

The reasoning for each is in [docs/upstream_findings.md](docs/upstream_findings.md).

## Releases

A merge to `main` publishes a release carrying `music_assistant.zip`, an SPDX
SBOM, `SHA256SUMS`, and provenance and SBOM attestations. Verify a download
with:

```bash
gh release download <tag> -R trooperthorn/ha_int_music_assistant -p music_assistant.zip -p SHA256SUMS
sha256sum --check SHA256SUMS --ignore-missing
gh attestation verify music_assistant.zip -R trooperthorn/ha_int_music_assistant
```

## Development

The gate is `ruff check .`, `mypy --config-file mypy.ini
custom_components/music_assistant`, and `pytest tests/`; pins are in
`requirements-dev.txt`. The test harness imports `fcntl`, so on Windows run
the suite under WSL. See [docs/operations.md](docs/operations.md).

Documentation index: [docs/README.md](docs/README.md).

## Credits

This integration is based on the Home Assistant Core `music_assistant`
integration (Apache-2.0) at 2026.12.3, by the Home Assistant Core contributors
and the integration's code owners @music-assistant and @arturpragacz. The
voice-play intents adapt core's `HassMediaSearchAndPlay` handler. The brand images are the Music Assistant logo
from the Home Assistant brands repository. They are trademarks of their owner,
used only to identify the product this integration connects to, and they are
not covered by this project's licence.

This project is licensed under the Apache License 2.0; see
[LICENSE](LICENSE) and [NOTICE.md](NOTICE.md). The release archive and the
installed `custom_components/music_assistant/` folder carry copies of both
files.
