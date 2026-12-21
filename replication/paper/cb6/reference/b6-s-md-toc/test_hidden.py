from toc import build_toc, render_toc

DOC = """# Intro
text
## Setup
### Linux
### Windows
## Usage
# Appendix
"""


def test_numbering_basic():
    t = build_toc(DOC)
    assert [(e["level"], e["title"], e["number"]) for e in t] == [
        (1, "Intro", "1"), (2, "Setup", "1.1"), (3, "Linux", "1.1.1"),
        (3, "Windows", "1.1.2"), (2, "Usage", "1.2"), (1, "Appendix", "2"),
    ]


def test_deeper_counters_reset_on_shallower_heading():
    t = build_toc("# A\n## B\n### C\n## D\n### E\n# F\n## G\n")
    assert [e["number"] for e in t] == ["1", "1.1", "1.1.1", "1.2", "1.2.1", "2", "2.1"]


def test_skipped_levels_use_zero():
    t = build_toc("# A\n### B\n### C\n## D\n")
    assert [e["number"] for e in t] == ["1", "1.0.1", "1.0.2", "1.1"]
    t2 = build_toc("## X\n## Y\n# Z\n#### W\n")
    assert [e["number"] for e in t2] == ["0.1", "0.2", "1", "1.0.0.1"]


def test_heading_syntax_rules():
    md = "#NoSpace\n####### seven\n# \n#\n  # indented\n#\tTabbed\n# Closed ##\n# Ends with #hash\n# C# language\n"
    t = build_toc(md)
    assert [e["title"] for e in t] == ["Tabbed", "Closed", "Ends with #hash", "C# language"]


def test_closing_hashes_only_when_preceded_by_space():
    t = build_toc("## Title ###   \n## Foo#\n## ###\n")
    assert [e["title"] for e in t] == ["Title", "Foo#"]


def test_fenced_code_blocks_ignored():
    md = "# Real\n```python\n# comment\n## also comment\n```\n## After\n~~~\n# tilde\n~~~\n# Last\n"
    t = build_toc(md)
    assert [e["title"] for e in t] == ["Real", "After", "Last"]
    assert [e["number"] for e in t] == ["1", "1.1", "2"]


def test_fence_closes_only_with_same_char_and_unclosed_runs_to_end():
    md = "# A\n```\n# in\n~~~\n# still in\n```\n# B\n```\n# never closed\n"
    t = build_toc(md)
    assert [e["title"] for e in t] == ["A", "B"]


def test_anchors_slug_rules():
    t = build_toc("# Hello, World!\n# Cài đặt & Sử dụng\n# snake_case-Name\n#  Spaced   Out  \n")
    assert [e["anchor"] for e in t] == ["hello-world", "cài-đặt--sử-dụng", "snake_case-name", "spaced---out"]


def test_duplicate_anchors_get_numeric_suffix():
    t = build_toc("# Setup\n## Setup\n### Setup\n# Other\n")
    assert [e["anchor"] for e in t] == ["setup", "setup-1", "setup-2", "other"]


def test_render_toc():
    t = build_toc(DOC)
    assert render_toc(t) == (
        "- [1 Intro](#intro)\n"
        "  - [1.1 Setup](#setup)\n"
        "    - [1.1.1 Linux](#linux)\n"
        "    - [1.1.2 Windows](#windows)\n"
        "  - [1.2 Usage](#usage)\n"
        "- [2 Appendix](#appendix)"
    )


def test_render_max_level_and_relative_indent():
    t = build_toc(DOC)
    assert render_toc(t, max_level=2) == (
        "- [1 Intro](#intro)\n  - [1.1 Setup](#setup)\n  - [1.2 Usage](#usage)\n- [2 Appendix](#appendix)"
    )
    t2 = build_toc("## A\n### B\n")
    assert render_toc(t2) == "- [0.1 A](#a)\n  - [0.1.1 B](#b)"
    assert render_toc(t2, max_level=1) == ""
    assert render_toc([]) == ""
    assert build_toc("") == []
