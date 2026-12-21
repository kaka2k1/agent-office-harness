import pytest

import changelog as m
from changelog import counts, group, parse_commit, render

MSGS = [
    "feat(api): add paging\n\nAdds cursor paging.\n\nBREAKING CHANGE: page param renamed to cursor",
    "fix: handle empty input",
    "chore!: drop python 3.8",
    "feat!: new auth flow\n\nBREAKING-CHANGE:   sessions are invalidated  ",
    "feat(ui): dark mode",
    "feat(api): add filters",
    "fix(ui): contrast\nbreaking change: lower case does not count",
    "refactor: tidy\n\nBREAKING CHANGE: ",
    "not a commit\n\nBREAKING CHANGE: ignored because header is invalid",
    "feat: plain",
]


def test_parse_commit_footer_note_key_only_when_present():
    c = parse_commit(MSGS[0])
    assert c == {"type": "feat", "scope": "api", "breaking": True, "subject": "add paging",
                 "note": "page param renamed to cursor"}
    assert parse_commit("fix: handle empty input") == {"type": "fix", "scope": None, "breaking": False,
                                                       "subject": "handle empty input"}
    assert parse_commit(MSGS[3])["note"] == "sessions are invalidated"
    assert parse_commit(MSGS[3])["breaking"] is True
    assert parse_commit(MSGS[2]) == {"type": "chore", "scope": None, "breaking": True, "subject": "drop python 3.8"}


def test_footer_edge_cases():
    c = parse_commit(MSGS[6])
    assert c["breaking"] is False and "note" not in c
    c = parse_commit(MSGS[7])
    assert c["breaking"] is False and "note" not in c       # empty footer text does not count
    assert parse_commit(MSGS[8]) is None
    c = parse_commit("fix: x\nBREAKING CHANGE: first\nBREAKING CHANGE: second")
    assert c["note"] == "first"
    assert parse_commit("fix: x\n  BREAKING CHANGE: indented ok")["note"] == "indented ok"


def test_render_breaking_uses_note_but_type_section_uses_subject():
    out = render(MSGS, "2.0.0", "2024-06-01")
    assert out[0] == "## 2.0.0 (2024-06-01)"
    i = out.index("### BREAKING CHANGES")
    assert out[i + 1:i + 4] == ["- **api:** page param renamed to cursor", "- drop python 3.8",
                                "- sessions are invalidated"]
    j = out.index("### Features")
    assert out[j:j + 7] == ["### Features", "- **api:** add paging", "- new auth flow", "- **ui:** dark mode",
                            "- **api:** add filters", "- plain", "### Bug Fixes"]
    assert "- handle empty input" in out and "- **ui:** contrast" in out
    assert not any("tidy" in l for l in out)


def test_scopes_filter_applies_everywhere():
    out = render(MSGS, "1.0.0", "d", scopes=["api"])
    assert out == ["## 1.0.0 (d)", "### BREAKING CHANGES", "- **api:** page param renamed to cursor",
                   "### Features", "- **api:** add paging", "- **api:** add filters"]
    assert counts(MSGS, scopes={"api"}) == {"feat": 2, "breaking": 1}
    assert counts(MSGS, scopes=["nope"]) == {"breaking": 0}
    assert render(MSGS, "1", "d", scopes=[]) == ["## 1 (d)", "No notable changes."]
    assert list(group(MSGS, scopes=("ui",))) == ["feat", "fix"]
    assert counts(MSGS, scopes=iter(["ui"])) == {"feat": 1, "fix": 1, "breaking": 0}


def test_group_by_scope_format():
    out = render(MSGS, "1.0.0", "d", group_by_scope=True)
    j = out.index("### Features")
    assert out[j:j + 9] == ["### Features", "- new auth flow", "- plain", "- **api**", "  - add paging",
                            "  - add filters", "- **ui**", "  - dark mode", "### Bug Fixes"]
    assert out[j + 9:] == ["- handle empty input", "- **ui**", "  - contrast"]
    # breaking section is not grouped
    i = out.index("### BREAKING CHANGES")
    assert out[i + 1] == "- **api:** page param renamed to cursor"


def test_group_by_scope_scope_order_alphabetical_and_only_unscoped():
    msgs = ["feat(z): one", "feat(a): two", "feat(z): three", "feat: zero"]
    assert render(msgs, "1", "d", group_by_scope=True)[1:] == [
        "### Features", "- zero", "- **a**", "  - two", "- **z**", "  - one", "  - three"]
    assert render(["fix: a", "fix: b"], "1", "d", group_by_scope=True)[1:] == ["### Bug Fixes", "- a", "- b"]


def test_hidden_type_still_breaking_and_types_param():
    out = render(MSGS, "1", "d", types=("docs",))
    assert out == ["## 1 (d)", "### BREAKING CHANGES", "- **api:** page param renamed to cursor",
                   "- drop python 3.8", "- sessions are invalidated"]
    out = render(MSGS, "1", "d", types=("refactor", "fix"), scopes=None)
    assert out[out.index("### BREAKING CHANGES") + 4:] == ["### Refactoring", "- tidy", "### Bug Fixes",
                                                           "- handle empty input", "- **ui:** contrast"]
    with pytest.raises(ValueError):
        render(MSGS, "1", "d", types=("feat", "oops"))


def test_counts_with_footers():
    assert counts(MSGS) == {"feat": 5, "fix": 2, "breaking": 3}
    assert counts(MSGS, types=("chore", "fix")) == {"chore": 1, "fix": 2, "breaking": 3}
    assert counts([]) == {"breaking": 0}


def test_breaking_notes():
    assert m.breaking_notes(MSGS) == ["page param renamed to cursor", "drop python 3.8", "sessions are invalidated"]
    assert m.breaking_notes(MSGS, scopes=["api"]) == ["page param renamed to cursor"]
    assert m.breaking_notes([]) == []
    assert m.breaking_notes(["feat: a"]) == []
