import re

_TYPES = {"string", "integer", "number", "boolean", "array", "object", "null"}


def _type_ok(v, t):
    if t == "string":
        return isinstance(v, str)
    if t == "integer":
        return isinstance(v, int) and not isinstance(v, bool)
    if t == "number":
        return isinstance(v, (int, float)) and not isinstance(v, bool)
    if t == "boolean":
        return isinstance(v, bool)
    if t == "array":
        return isinstance(v, list)
    if t == "object":
        return isinstance(v, dict)
    if t == "null":
        return v is None
    raise ValueError("unknown type %r" % (t,))


def _same(a, b):
    if isinstance(a, bool) or isinstance(b, bool):
        return isinstance(a, bool) and isinstance(b, bool) and a == b
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(_same(x, y) for x, y in zip(a, b))
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(_same(a[k], b[k]) for k in a)
    if isinstance(a, (list, dict)) or isinstance(b, (list, dict)):
        return False
    return a == b


def _check(v, schema, path, errs):
    if not isinstance(schema, dict):
        raise ValueError("schema must be a dict")
    if "type" in schema:
        t = schema["type"]
        types = t if isinstance(t, list) else [t]
        if not any(_type_ok(v, x) for x in types):
            errs.append((path, "type"))
            return
    if "enum" in schema and not any(_same(v, e) for e in schema["enum"]):
        errs.append((path, "enum"))
    if isinstance(v, str):
        if "minLength" in schema and len(v) < schema["minLength"]:
            errs.append((path, "minLength"))
        if "maxLength" in schema and len(v) > schema["maxLength"]:
            errs.append((path, "maxLength"))
        if "pattern" in schema and not re.search(schema["pattern"], v):
            errs.append((path, "pattern"))
    elif isinstance(v, (int, float)) and not isinstance(v, bool):
        if "minimum" in schema and v < schema["minimum"]:
            errs.append((path, "minimum"))
        if "maximum" in schema and v > schema["maximum"]:
            errs.append((path, "maximum"))
        if "exclusiveMinimum" in schema and v <= schema["exclusiveMinimum"]:
            errs.append((path, "exclusiveMinimum"))
        if "exclusiveMaximum" in schema and v >= schema["exclusiveMaximum"]:
            errs.append((path, "exclusiveMaximum"))
    elif isinstance(v, list):
        if "minItems" in schema and len(v) < schema["minItems"]:
            errs.append((path, "minItems"))
        if "maxItems" in schema and len(v) > schema["maxItems"]:
            errs.append((path, "maxItems"))
        if schema.get("uniqueItems") is True:
            if any(_same(v[i], v[j]) for i in range(len(v)) for j in range(i + 1, len(v))):
                errs.append((path, "uniqueItems"))
        if "items" in schema:
            for i, item in enumerate(v):
                _check(item, schema["items"], "%s[%d]" % (path, i), errs)
    elif isinstance(v, dict):
        props = schema.get("properties", {})
        for name in schema.get("required", []):
            if name not in v:
                errs.append(("%s.%s" % (path, name), "required"))
        if schema.get("additionalProperties") is False:
            for k in v:
                if k not in props:
                    errs.append(("%s.%s" % (path, k), "additional"))
        for k, sub in props.items():
            if k in v:
                _check(v[k], sub, "%s.%s" % (path, k), errs)


def validate(value, schema):
    errs = []
    _check(value, schema, "$", errs)
    return sorted(errs)


def is_valid(value, schema):
    return not validate(value, schema)
