"""Sinh changelog tu commit message kieu Conventional Commits (message co the nhieu dong)."""
import re

TITLES = {"feat": "Features", "fix": "Bug Fixes", "perf": "Performance", "docs": "Documentation",
          "refactor": "Refactoring", "test": "Tests", "chore": "Chores"}
DEFAULT_TYPES = ("feat", "fix", "perf")

_HEADER = re.compile(r"^(?P<type>[a-z]+)(?:\((?P<scope>[^)]+)\))?(?P<bang>!)?: (?P<subject>.+)$")
_FOOTER = re.compile(r"^BREAKING[ -]CHANGE: (?P<note>.+)$")


def parse_commit(message):
    """dict {"type","scope","breaking","subject"} (+ "note" khi co footer BREAKING CHANGE) hoac None."""
    lines = message.split("\n")
    m = _HEADER.match(lines[0].strip())
    if not m:
        return None
    commit = {"type": m.group("type"), "scope": m.group("scope"),
              "breaking": m.group("bang") is not None, "subject": m.group("subject").strip()}
    for line in lines[1:]:
        f = _FOOTER.match(line.strip())
        if f:
            commit["breaking"] = True
            commit["note"] = f.group("note").strip()
            break
    return commit


def _entry(c, text):
    return "- **%s:** %s" % (c["scope"], text) if c["scope"] else "- %s" % text


def _parsed(lines, scopes):
    wanted = None if scopes is None else set(scopes)
    out = []
    for l in lines:
        c = parse_commit(l)
        if c and (wanted is None or c["scope"] in wanted):
            out.append(c)
    return out


def group(lines, types=DEFAULT_TYPES, scopes=None):
    """type -> list commit da parse (thu tu dau vao), chi cac type trong `types`, theo thu tu `types`, bo type rong."""
    for t in types:
        if t not in TITLES:
            raise ValueError("unknown type %r" % (t,))
    scopes = None if scopes is None else set(scopes)
    commits = _parsed(lines, scopes)
    out = {}
    for t in types:
        items = [c for c in commits if c["type"] == t]
        if items:
            out[t] = items
    return out


def breaking_notes(lines, scopes=None):
    """Noi dung muc BREAKING cua tung commit breaking: note neu co, khong thi subject."""
    return [c.get("note", c["subject"]) for c in _parsed(lines, scopes) if c["breaking"]]


def _section(items, by_scope):
    if not by_scope:
        return [_entry(c, c["subject"]) for c in items]
    out = ["- %s" % c["subject"] for c in items if not c["scope"]]
    for scope in sorted({c["scope"] for c in items if c["scope"]}):
        out.append("- **%s**" % scope)
        out.extend("  - %s" % c["subject"] for c in items if c["scope"] == scope)
    return out


def render(lines, version, date, types=DEFAULT_TYPES, scopes=None, group_by_scope=False):
    """List dong changelog. Commit breaking luon vao muc BREAKING CHANGES (ke ca type khong hien thi)."""
    scopes = None if scopes is None else set(scopes)
    commits = _parsed(lines, scopes)
    out = ["## %s (%s)" % (version, date)]
    body = []
    breaking = [c for c in commits if c["breaking"]]
    if breaking:
        body.append("### BREAKING CHANGES")
        body.extend(_entry(c, c.get("note", c["subject"])) for c in breaking)
    for t, items in group(lines, types, scopes).items():
        body.append("### %s" % TITLES[t])
        body.extend(_section(items, group_by_scope))
    return out + (body or ["No notable changes."])


def counts(lines, types=DEFAULT_TYPES, scopes=None):
    """{type: so commit (chi type co commit), ..., "breaking": so commit breaking}."""
    scopes = None if scopes is None else set(scopes)
    commits = _parsed(lines, scopes)
    res = {t: len(items) for t, items in group(lines, types, scopes).items()}
    res["breaking"] = sum(1 for c in commits if c["breaking"])
    return res
