import pytest

from handover import open_items, parse_handover, summarize

DOC = """\
# handover from the night shift
SHIFT: Night 2026-03-04
operator: Lan Pham

[OPEN] pump-3 vibration high | owner=Minh | prio=2
[done] replaced filter F12 | owner=Hoa
[BLOCKED] valve V7 waiting for spare part | owner=Minh | prio=1 | ticket=T=42
[Open] clean strainer
- the boiler room door sticks
-   second note   
"""


def test_header_fields():
    p = parse_handover(DOC)
    assert p["shift"] == "night"
    assert p["date"] == "2026-03-04"
    assert p["operator"] == "Lan Pham"


def test_items_parsed_with_status_fields_and_line_numbers():
    p = parse_handover(DOC)
    assert [i["status"] for i in p["items"]] == ["OPEN", "DONE", "BLOCKED", "OPEN"]
    assert p["items"][0] == {"status": "OPEN", "text": "pump-3 vibration high",
                             "fields": {"owner": "Minh", "prio": "2"}, "line": 5}
    assert p["items"][1]["fields"] == {"owner": "Hoa"}
    assert p["items"][3] == {"status": "OPEN", "text": "clean strainer", "fields": {}, "line": 8}


def test_field_value_split_on_first_equals_only():
    p = parse_handover(DOC)
    assert p["items"][2]["fields"] == {"owner": "Minh", "prio": "1", "ticket": "T=42"}


def test_notes_are_stripped():
    p = parse_handover(DOC)
    assert p["notes"] == ["the boiler room door sticks", "second note"]


def test_comments_and_blank_lines_ignored_but_counted_in_line_numbers():
    p = parse_handover("# c\n\nSHIFT: day 2026-01-02\n  # indented comment\n[OPEN] x")
    assert p["items"][0]["line"] == 5
    assert p["operator"] is None
    assert p["notes"] == []


def test_hash_inside_text_is_kept():
    p = parse_handover("SHIFT: day 2026-01-02\n[OPEN] check tank #4 level | owner=Bo")
    assert p["items"][0]["text"] == "check tank #4 level"


def test_field_keys_lowercased_last_duplicate_wins():
    p = parse_handover("SHIFT: day 2026-01-02\n[OPEN] a | Owner = Ann | OWNER=Bob")
    assert p["items"][0]["fields"] == {"owner": "Bob"}


def test_open_items_sorted_by_priority_stable():
    p = parse_handover(DOC)
    got = [i["text"] for i in open_items(p)]
    # prio 1 (BLOCKED), prio 2, then the item without prio (=9); DONE excluded
    assert got == ["valve V7 waiting for spare part", "pump-3 vibration high", "clean strainer"]


def test_open_items_non_numeric_priority_counts_as_9_and_is_stable():
    text = ("SHIFT: day 2026-01-02\n[OPEN] first | prio=high\n[OPEN] second | prio=9\n[OPEN] third | prio=\n"
            "[OPEN] zero | prio=0\n[OPEN] neg | prio=-1\n")
    got = [i["text"] for i in open_items(parse_handover(text))]
    assert got == ["zero", "first", "second", "third", "neg"]


def test_summarize():
    s = summarize(parse_handover(DOC))
    assert s == {"OPEN": 2, "DONE": 1, "BLOCKED": 1, "notes": 2, "owners": ["Minh"]}


def test_summarize_all_keys_present_when_empty():
    s = summarize(parse_handover("SHIFT: evening 2026-12-31"))
    assert s == {"OPEN": 0, "DONE": 0, "BLOCKED": 0, "notes": 0, "owners": []}


@pytest.mark.parametrize("text,lineno", [
    ("SHIFT: day 2026-01-02\n[WAITING] x", 2),
    ("SHIFT: day 2026-01-02\n[OPEN]   | owner=a", 2),
    ("SHIFT: day 2026-01-02\n\n[OPEN] x | broken", 3),
    ("SHIFT: day 2026-01-02\nrandom text", 2),
    ("SHIFT: day 2026-01-02\nSHIFT: night 2026-01-02", 2),
    ("SHIFT: day 2026-02-30", 1),
    ("SHIFT: day", 1),
    ("SHIFT: day 2026-1-2", 1),
])
def test_errors_mention_line_number(text, lineno):
    with pytest.raises(ValueError) as e:
        parse_handover(text)
    assert "line %d" % lineno in str(e.value)


def test_missing_shift_raises():
    with pytest.raises(ValueError):
        parse_handover("OPERATOR: x\n[OPEN] y")
    with pytest.raises(ValueError):
        parse_handover("")
