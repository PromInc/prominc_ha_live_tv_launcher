# PromInc Live TV Launcher

A Home Assistant integration that reads an XMLTV guide, matches programs against
user-defined rules, and provides dashboard buttons to tune compatible media
players (Roku OTA tuning is the initial tested target).

## Version 0.4.9

### Features
- Form-based rule manager: add, edit, and delete rules without pipe-delimited text.
- Home Assistant label selector on each rule.
- Stable rule IDs and label IDs exposed with matched programs.
- Bundled Lovelace custom card, automatically registered for Storage-mode dashboards.
- Card supports selecting a program sensor and target media player, displaying
  matching programs, descriptions, countdowns, and tuning actions.
- Persistent XMLTV caching with a 24-hour per-URL download limit.

## XMLTV downloads and caching

The integration stores the last successfully downloaded XMLTV document in
Home Assistant's `.storage` directory. Entries configured with the same URL
share this cache. The integration checks the cache hourly but makes no more than
one network download attempt per 24 hours for that URL, including across
Home Assistant restarts. A failed request (including HTTP 429) leaves the last
known-good guide available. The 24-hour window is measured from the last
download attempt; a successful response updates the cache timestamp.

The initial setup flow validates the URL by fetching it, which also populates
the shared cache. The subsequent coordinator startup reuses that cache rather
than downloading the same file again.

## Configure rules

Settings → Devices & Services → PromInc Live TV Launcher → Configure.

Use Add rule, Edit rule, and Delete rule. Each rule has:
- Name
- Search pattern
- Search in: title, description, or both
- Match: contains or regular expression
- Look-ahead: 1–336 hours
- Optional Home Assistant labels

## Dashboard card

After installing/upgrading and restarting Home Assistant, refresh the browser
and add **PromInc Live TV Launcher** from the dashboard card picker.
No separate card installation or manual resource registration is needed for
Storage-mode dashboards.

For YAML resource mode, add:

```yaml
resources:
  - url: /prominc_live_tv_launcher/prominc-live-tv-card.js
    type: module
```

Example card:

```yaml
type: custom:prominc-live-tv-launcher
entity: sensor.xmltv_guide_live_tv_programs
media_player: media_player.living_room_tv
title: Live TV
rule_ids: []
labels: []
show_live: true
show_upcoming: true
```

## Compatibility

Tuning uses `media_player.play_media` with content type `channel`.
Roku OTA tuning is the tested target. Other media players may work if their
Home Assistant integration supports channel playback.

## Existing actions

```yaml
action: prominc_live_tv_launcher.search_program
data:
  title: NFL
  regex: false
  hours_ahead: 48
```

```yaml
action: prominc_live_tv_launcher.tune_channel
data:
  entity_id: media_player.living_room_tv
  channel: "4.1"
```

