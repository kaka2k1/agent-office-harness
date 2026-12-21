"""Level filtering of device logs with per-component thresholds."""
import re

LEVELS = {"TRACE": 0, "DEBUG": 1, "INFO": 2, "WARN": 3, "ERROR": 4, "FATAL": 5}
ALIASES = {"WARNING": "WARN", "ERR": "ERROR", "CRIT": "FATAL", "CRITICAL": "FATAL"}
_HEADER = re.compile(r"^(\S+) (\S+) ([^\s:]+): ?(.*)$")


def _canonical(name):
    key = str(name).strip().upper()
    key = ALIASES.get(key, key)
    if key not in LEVELS:
        raise ValueError("unknown level: %r" % (name,))
    return key


def level_value(name):
    return LEVELS[_canonical(name)]


def parse_records(text):
    records = []
    for line in text.split("\n"):
        if line.endswith("\r"):
            line = line[:-1]
        if not line.strip():
            continue
        m = _HEADER.match(line)
        level = None
        if m:
            try:
                level = _canonical(m.group(2))
            except ValueError:
                level = None
        if level is None:
            if records:
                records[-1]["raw"] += "\n" + line
            continue
        records.append({"ts": m.group(1), "level": level, "component": m.group(3),
                        "message": m.group(4), "raw": line})
    return records


def parse_rules(spec):
    default = None
    overrides = {}
    for item in spec.split(","):
        item = item.strip()
        if not item:
            continue
        if "=" in item:
            component, _, level = item.partition("=")
            component = component.strip()
            if not component:
                raise ValueError("empty component")
            overrides[component] = level_value(level)
        else:
            if default is not None:
                raise ValueError("more than one default level")
            default = level_value(item)
    if default is None:
        default = LEVELS["INFO"]
    return default, overrides


def effective_level(component, default_value, overrides):
    best = None
    for key in overrides:
        if component == key or component.startswith(key + "."):
            if best is None or len(key) > len(best):
                best = key
    return default_value if best is None else overrides[best]


def filter_records(text, spec):
    default, overrides = parse_rules(spec)
    return [r for r in parse_records(text)
            if LEVELS[r["level"]] >= effective_level(r["component"], default, overrides)]


def filter_text(text, spec):
    return "\n".join(r["raw"] for r in filter_records(text, spec))
