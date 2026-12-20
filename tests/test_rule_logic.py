"""Basic rule parser/matcher checks (requires Home Assistant test environment)."""
from custom_components.prominc_live_tv_launcher import parse_rules, _matches


def test_parse_rules():
    rules = parse_rules("NFL|title|contains|NFL Football|48\nShows|both|regex|CSI|24\n# comment\n")
    assert len(rules) == 2
    assert rules[0]["hours_ahead"] == 48


def test_contains_case_insensitive():
    rule = parse_rules("NFL|title|contains|nfl football|48")[0]
    assert _matches({"title": "NFL Football", "description": ""}, rule)


def test_description_match():
    rule = parse_rules("Vikings|description|contains|Minnesota|24")[0]
    assert _matches({"title": "Football", "description": "Minnesota hosts"}, rule)


def test_regex_match_both_fields():
    rule = parse_rules("Team|both|regex|vikings|24")[0]
    assert _matches({"title": "Football", "description": "Vikings game"}, rule)
