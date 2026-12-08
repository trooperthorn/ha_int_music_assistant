# Notices

Music Assistant for Home Assistant (Platinum rework)
Copyright 2026 trooperthorn

This project is licensed under the Apache License 2.0. See LICENSE for the full
text. Copies of LICENSE and this file also ship inside
`custom_components/music_assistant/`, because HACS and the Marketplace install
only that folder and the licence and these notices must travel with every
installed copy.

This project contains code and files derived from the works listed below.

## Home Assistant Core

The integration and its test suite are derived from Home Assistant Core
(https://github.com/home-assistant/core) at tag 2026.9.1. Home Assistant Core
is licensed under the Apache License 2.0 and publishes no NOTICE file. The
copyright in that code belongs to the Home Assistant Core contributors,
including the code owners of the `music_assistant` integration at that tag,
@music-assistant and @arturpragacz.

- `custom_components/music_assistant/`, except `brand/`, `diagnostics.py`,
  `intent.py`, `LICENSE` and `NOTICE.md`, derives from
  `homeassistant/components/music_assistant/`. `translations/en.json` derives
  from that integration's `strings.json`.
- `custom_components/music_assistant/intent.py` adapts the
  `HassMediaSearchAndPlay` intent handler in
  `homeassistant/components/media_player/intent.py` at the same tag. The code
  owner of the `media_player` integration is @home-assistant/core.
- `tests/__init__.py`, `tests/common.py`, `tests/conftest.py`,
  `tests/test_button.py`, `tests/test_config_flow.py`, `tests/test_init.py`,
  `tests/test_media_browser.py`, `tests/test_media_player.py`,
  `tests/test_number.py`, `tests/test_select.py`, `tests/test_services.py`,
  `tests/test_switch.py`, `tests/test_text.py`, `tests/fixtures/` and
  `tests/snapshots/` derive from `tests/components/music_assistant/`. Some
  snapshots were regenerated when the test suite moved to Home Assistant Core
  2026.12.0.
- `pytest.ini` follows the configuration recommended in
  `packages/pytest-homeassistant/README.md` of Home Assistant Core 2026.12.0.

## Music Assistant client

The provider-filtered `music/search` call in
`custom_components/music_assistant/services.py` follows `Music.search` in
`music_assistant_client/music.py` of the Music Assistant client
(https://github.com/music-assistant/client) at tag v1.5.1. The client is
licensed under the Apache License 2.0. Its LICENSE carries no copyright line
of its own and it publishes no NOTICE file. Its package metadata names its
authors as The Music Assistant Authors.

## Brand images

`custom_components/music_assistant/brand/icon.png` and
`custom_components/music_assistant/brand/logo.png` are the Music Assistant
logo, copied unchanged from `core_integrations/music_assistant/` in the Home
Assistant brands repository (https://github.com/home-assistant/brands). That
repository publishes no licence. It states that the trademarks in its images
are the property of their respective owners and that the images are used for
identification only. The images are included here for the same purpose: they
identify the Music Assistant product this integration connects to. They
remain the trademarks and property of their owner, and they are not licensed
under the Apache License 2.0 by this project.

## Modifications

Each derived file that can carry a comment states at its top that it was
modified in this repository. JSON files and test snapshots cannot carry
comments, so this notice covers them. The changes against Home Assistant Core
are described in README.md, docs/upstream_findings.md, docs/design.md and
docs/decisions.md, and the git history records every change.
