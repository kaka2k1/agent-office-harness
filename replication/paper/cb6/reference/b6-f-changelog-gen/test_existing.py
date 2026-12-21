import pytest

from changelog import counts, group, parse_commit, render

LINES = [
    "feat(api): add paging",
    "fix: handle empty input",
    "chore!: drop python 3.8",
    "feat!: new auth flow",
    "docs: update readme",
    "Merge branch 'main'",
    "feat(ui): dark mode",
    "fix(api): timeout",
]


def test_parse_commit():
    assert parse_commit("feat(api): add paging") == {"type": "feat", "scope": "api", "breaking": False, "subject": "add paging"}
    assert parse_commit("fix!: x")["breaking"] is True
    assert parse_commit("Merge branch 'main'") is None
    assert parse_commit("feat(): x") is None
    assert parse_commit("feat:no space") is None


def test_group_order_and_validation():
    g = group(LINES)
    assert list(g) == ["feat", "fix"]
    assert [c["subject"] for c in g["feat"]] == ["add paging", "new auth flow", "dark mode"]
    assert list(group(LINES, ("docs", "fix"))) == ["docs", "fix"]
    with pytest.raises(ValueError):
        group(LINES, ("feat", "wat"))


def test_render():
    assert render(LINES, "1.0.0", "2024-05-01") == [
        "## 1.0.0 (2024-05-01)",
        "### BREAKING CHANGES",
        "- drop python 3.8",
        "- new auth flow",
        "### Features",
        "- **api:** add paging",
        "- new auth flow",
        "- **ui:** dark mode",
        "### Bug Fixes",
        "- handle empty input",
        "- **api:** timeout",
    ]
    assert render([], "0.1.0", "2024-01-01") == ["## 0.1.0 (2024-01-01)", "No notable changes."]
    assert render(["docs: x"], "0.1.0", "d") == ["## 0.1.0 (d)", "No notable changes."]


def test_counts():
    assert counts(LINES) == {"feat": 3, "fix": 2, "breaking": 2}
    assert counts([]) == {"breaking": 0}
    assert counts(LINES, ("docs",)) == {"docs": 1, "breaking": 2}
