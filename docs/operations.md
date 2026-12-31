# Operations

The test gate, the release path, and how to keep the fork current with
core. Design rationale is in `design.md`.

## Test gate

The gate is the same on a workstation and in CI: `ruff check .`, `mypy
--config-file mypy.ini custom_components/music_assistant`, `pytest -ra
--strict-markers tests/`, then `python scripts/build_release_artifacts.py
--validate-only`. Pins are in `requirements-dev.txt`. The harness is
`pytest-homeassistant`, which core keeps in its `packages/pytest-homeassistant`
folder and releases under core's version number; 2026.12.3 pins core
2026.12.3 itself, so no separate core pin file is needed, and it needs
Python 3.14.2 or later. Before linting, CI checks that pip installed
`homeassistant` 2026.12.3 and `pytest-homeassistant` 2026.12.3 on Python
3.14.2 or later; the literals in `test.yml` move with the pin.
`pytest-cov` has its own pin because the harness does not install it. The
harness imports core's `runner` module, which needs `fcntl`, so on Windows
the suite runs under WSL (a venv at `~/mavenv` was used for the first
pass). Coverage is measured with `pytest --cov=custom_components/music_assistant`
and was 97 percent at the first release.

Snapshot tests use the harness's own `snapshot` fixture, which applies the
Home Assistant serializer, and the files live in `tests/snapshots`.

## Release path

A merge to `main` is the only release path. Nobody edits the manifest
version or pushes a tag by hand.

1. `Release` runs on every push to `main`. It calls the Test and Validate
   workflows, reads the version from `custom_components/music_assistant/manifest.json`
   through `.release.json`, and stops if a published release for that
   version exists. Otherwise it builds `music_assistant.zip` (the Marketplace
   installs it because `hacs.json` sets `zip_release`), an SPDX SBOM, `SHA256SUMS`,
   provenance and SBOM attestations, creates the `v<version>` tag on the
   exact commit, drafts the release, attaches the assets, and publishes it.
   The archive holds only the component folder, so that folder keeps
   byte-identical copies of the root LICENSE and NOTICE.md; the build script
   fails when a copy is missing or stale. After editing either root file,
   copy it over the one in `custom_components/music_assistant/`.
2. `Prepare release` runs after every successful `Release` on `main`. When
   the manifest version equals the latest published release and
   `custom_components/music_assistant` changed since that tag, it runs
   `scripts/set_version.py --next-from-tags`, pushes the bump to
   `automation/calver-release` with a GitHub App token, opens a PR, and arms
   squash auto-merge. Docs, tests, and workflow changes do not bump the
   version.
3. Without the GitHub App credentials (`RELEASE_AUTOMATION_CLIENT_ID`
   variable and `RELEASE_AUTOMATION_PRIVATE_KEY` secret) the second step
   stops at its credential check. The repository still releases: run
   `python scripts/set_version.py --next-from-tags` on a branch, open the
   PR, and the merge publishes.

Versions are `YYYY.MM.DD.N` in `America/Chicago`.

## Branch and protection settings

`main` is the only long-lived branch. Work happens on short-lived branches
that end in a squash-merged PR and are deleted on merge. Branch protection
requires the job display names `pytest (Python 3.14)`, `HACS validation`,
`hassfest (manifest sanity)`, `CodeQL (python)`, and `Python static security
checks`, with strict up-to-date checks, enforced for administrators, no
force pushes, no deletions, and no required approvals.

## Keeping current with core

Core's copy moves every month. To fold a core release in:

1. `git -C ~/repos/ha-core-reference` at the new tag; diff
   `homeassistant/components/music_assistant` against the previous tag.
2. Apply the upstream hunks to `custom_components/music_assistant`,
   keeping the fork's changes (listed in `upstream_findings.md`); the
   upstream comments are left in place for exactly this reason.
3. Copy the upstream tests and fixtures over `tests/`, re-run the import
   rewrite from `decisions.md` (2026-09-13; core 2026.12.0's tests already
   import `pytest_homeassistant`, so only the
   `homeassistant.components.music_assistant` paths change), and run the
   gate. The 22 entity snapshots must still pass unchanged unless core
   changed an entity on purpose or a harness release changed the serializer
   (2026.12.0 did, see `decisions.md`).
4. Re-copy `tests/core_fixtures.py`, `tests/hassio_common.py` and
   `tests/tts_common.py` from core's `tests/components` when a ported test
   asks for a fixture they lack, and keep the `hassio`, `tts` and `ffmpeg`
   requirements in `requirements-dev.txt` at the versions in those
   integrations' manifests.
5. Raise `homeassistant` in `hacs.json`, the harness pin in
   `requirements-dev.txt`, and the version literals in `test.yml` together.

## Line endings

`.gitattributes` pins every text file to LF so a Windows checkout and a WSL
test run see the same bytes.
