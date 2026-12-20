# PromInc Live TV Launcher

A Home Assistant integration that reads an XMLTV guide, matches programs against
user-defined rules, and provides dashboard buttons to tune compatible media
players (Roku OTA tuning is the initial tested target).

## Version 0.4.1

### New
- Form-based rule manager: add, edit, and delete rules without pipe-delimited text.
- Home Assistant label selector on each rule.
- Stable rule IDs and label IDs exposed with matched programs.
- Bundled Lovelace custom card served by the integration.
- Card supports selecting a program sensor and target media player, displaying
  matching programs, countdowns, and tapping to tune.

### Upgrade from 0.2.x
Replace the existing integration folder with this release and restart Home
Assistant. Existing pipe-delimited rules are converted when the options flow is
opened; save the options to persist the structured representation. Your XMLTV
source URL is retained.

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

The integration bundles and serves its Lovelace card, and automatically registers
the JavaScript module in Home Assistant's Storage-mode dashboard resource list.
After installing/upgrading the integration and restarting Home Assistant, refresh
the browser and add **PromInc Live TV Launcher** from the dashboard card picker.
No separate card installation or manual resource registration is needed in the
default Storage-mode setup.

For YAML resource mode, Home Assistant makes resources read-only. Add this to
your dashboard resources configuration instead:

```yaml
resources:
  - url: /prominc_live_tv_launcher/prominc-live-tv-card.js
    type: module
```

Example card configuration:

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

The card editor provides selectors for the program sensor and media player.
Rule IDs and label IDs can be used for filtering; leave them empty to show all
matched programs. Rule IDs and labels are exposed in the sensor program attributes.

## Compatibility and media players

Tuning uses the integration's `tune_channel` action, which delegates to Home
Assistant's native `media_player.play_media` with content type `channel`.
Roku OTA tuning is the tested target. Other media players may work if their
Home Assistant integration implements channel playback. Cable boxes, streaming
apps, and devices that do not support channel playback are not guaranteed.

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

## Known limitations of 0.4.1

- Automatic resource registration is supported for Storage-mode dashboards.
  YAML resource mode still requires a manual resource entry.
- Card filtering uses rule IDs and label IDs. The initial editor does not yet
  offer a dynamic multi-select of rule names/labels.
- Countdown refreshes when the card rerenders; Home Assistant state updates
  trigger rerender, but a dedicated per-minute timer is a future refinement.
- Channel selection depends on the target media player's support for the
  Home Assistant `channel` media type.


### Dashboard card filters (0.4.2)

The card editor provides multi-select checkboxes for configured program rules and Home Assistant labels. Rule names are shown to users while stable rule IDs are stored in the dashboard configuration. Leave all rules or labels unchecked to omit that filter.
