## 0.4.9
- Add a persistent XMLTV cache in Home Assistant storage, shared by integration entries using the same URL.
- Limit Open-EPG download attempts to once per 24 hours per URL, including across Home Assistant restarts.
- Reuse the last successful guide when a refresh fails or Open-EPG returns HTTP 429.
- Check the cache hourly without repeatedly downloading the guide.

## 0.4.8
- Hide programs whose scheduled end time has passed.
- Continue showing currently airing and upcoming programs with existing rule/label filters.

## 0.4.7
- Determine live/upcoming state from each programme's start and end timestamps at card render time.
- Keep live styling, ON NOW status, and Watch Now behavior synchronized as a programme starts, without waiting for the XMLTV coordinator refresh.

## 0.4.6
- Removed upcoming-program countdown from the title row; only live programs show the ON NOW indicator there.
- Added a clock icon beside the countdown below the Watch Now button in the 10-minute pre-show window.

# Changelog

## 0.4.5
- Simplify live-program actions by removing redundant availability text beneath Watch Now.
- Hide the Watch Now button entirely for programs more than 10 minutes away and show the countdown in the action column instead.
- For programs starting within 10 minutes, show an enabled Watch Now button with the remaining countdown beneath it.


## 0.4.4
- Added XMLTV programme descriptions to cards with compact 100-character previews and per-program Show more/Show less controls.
- Reworked program cards into a responsive information/action layout.
- Added a clear Watch Now button; it is disabled until a program is live or within 10 minutes of its scheduled start.
- Refreshes the card periodically so the pre-start watch action becomes available at the 10-minute threshold without requiring a guide update.

- Add a small target-TV subtitle beneath the card title using the selected media player's friendly name.
- Add visual status cues: red live indicator, clock icons for upcoming/time information, and TV icons for channel and target-player context.
- Give currently airing programs a subtle theme-aware green background and border.

## 0.4.2
- Replace comma-separated rule and label ID text fields with friendly multi-select checkbox lists.
- Populate rule choices from the selected programs sensor's exposed rules, displaying rule names while saving stable IDs.
- Populate label choices from Home Assistant's label registry, with a fallback to labels attached to configured rules.
- Preserve the existing stable-ID filtering behavior while making filter configuration less error-prone.

## 0.4.1
- Fix automatic Lovelace resource registration for current Home Assistant resource-mode API.
- Explicitly load the lazy resource collection before reading or creating entries.

# Changelog

## 0.4.0
- Automatically register the bundled Lovelace card in Storage-mode dashboards.
- Update the registered resource URL when the integration version changes.
- Remove duplicate resource entries owned by this integration.
- Declare frontend and HTTP dependencies for reliable startup ordering.
- Retain manual resource instructions for YAML resource mode.

## 0.3.1
- Fix multi-select Home Assistant label handling in the rule editor.

## 0.3.0
- Add form-based rule management, Home Assistant labels, stable rule IDs, and bundled dashboard card.
