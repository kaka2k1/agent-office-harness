import pytest

from schemalite import is_valid, validate


def test_types_basic():
    assert validate("x", {"type": "string"}) == []
    assert validate(1, {"type": "string"}) == [("$", "type")]
    assert validate(3, {"type": "integer"}) == []
    assert validate(3.0, {"type": "integer"}) == [("$", "type")]
    assert validate(3, {"type": "number"}) == []
    assert validate(3.5, {"type": "number"}) == []
    assert validate(None, {"type": "null"}) == []
    assert validate([], {"type": "array"}) == [] and validate({}, {"type": "object"}) == []
    assert validate({}, {}) == []                    # empty schema accepts anything
    assert validate(None, {"unknown_keyword": 1}) == []


def test_bool_is_not_a_number():
    assert validate(True, {"type": "integer"}) == [("$", "type")]
    assert validate(False, {"type": "number"}) == [("$", "type")]
    assert validate(1, {"type": "boolean"}) == [("$", "type")]
    assert validate(True, {"type": "boolean"}) == []


def test_type_list():
    s = {"type": ["string", "null"]}
    assert validate("a", s) == [] and validate(None, s) == []
    assert validate(5, s) == [("$", "type")]


def test_type_error_stops_other_checks():
    assert validate("abc", {"type": "integer", "minimum": 10, "enum": [1]}) == [("$", "type")]
    assert validate(5, {"type": "string", "minLength": 10}) == [("$", "type")]


def test_enum_is_type_strict():
    s = {"enum": [1, "a", None]}
    assert validate(1, s) == [] and validate("a", s) == [] and validate(None, s) == []
    assert validate(True, s) == [("$", "enum")]      # True != 1 here
    assert validate(0, {"enum": [False]}) == [("$", "enum")]
    assert validate(2, s) == [("$", "enum")]
    assert validate([1, True], {"enum": [[1, True]]}) == []
    assert validate([1, True], {"enum": [[1, 1]]}) == [("$", "enum")]


def test_number_and_string_limits():
    assert validate(5, {"minimum": 5, "maximum": 5}) == []
    assert validate(4, {"minimum": 5}) == [("$", "minimum")]
    assert validate(6, {"maximum": 5}) == [("$", "maximum")]
    assert validate(5, {"exclusiveMinimum": 5}) == [("$", "exclusiveMinimum")]
    assert validate(5, {"exclusiveMaximum": 5}) == [("$", "exclusiveMaximum")]
    assert validate(5.5, {"exclusiveMinimum": 5, "exclusiveMaximum": 6}) == []
    assert validate("ab", {"minLength": 3}) == [("$", "minLength")]
    assert validate("abcd", {"maxLength": 3}) == [("$", "maxLength")]
    assert validate("abc", {"minLength": 3, "maxLength": 3}) == []
    assert validate("a1", {"pattern": r"\d"}) == []          # re.search, not full match
    assert validate("ab", {"pattern": r"^\d+$"}) == [("$", "pattern")]
    # limits do not apply to the wrong kind of value
    assert validate("abc", {"minimum": 100}) == []
    assert validate(5, {"minLength": 100}) == []


def test_arrays():
    s = {"type": "array", "items": {"type": "integer"}, "minItems": 1, "maxItems": 3}
    assert validate([1, 2], s) == []
    assert validate([], s) == [("$", "minItems")]
    assert validate([1, 2, 3, 4], s) == [("$", "maxItems")]
    assert validate([1, "x", 2.5], s) == [("$[1]", "type"), ("$[2]", "type")]
    u = {"uniqueItems": True}
    assert validate([1, 2, 1], u) == [("$", "uniqueItems")]
    assert validate([1, True, "1"], u) == []          # 1, True and "1" are all different
    assert validate([[1], [1]], u) == [("$", "uniqueItems")]
    assert validate([1, 1], {"uniqueItems": False}) == []


def test_objects():
    s = {"type": "object", "required": ["id", "name"],
         "properties": {"id": {"type": "integer"}, "name": {"type": "string", "minLength": 1}},
         "additionalProperties": False}
    assert validate({"id": 1, "name": "x"}, s) == []
    assert validate({"id": 1}, s) == [("$.name", "required")]
    assert validate({"id": "1", "name": "", "zzz": 1}, s) == [
        ("$.id", "type"), ("$.name", "minLength"), ("$.zzz", "additional")]
    assert validate({"id": 1, "name": "x", "extra": 1}, {"properties": {"id": {}}}) == []
    assert validate({}, {"required": ["b", "a"]}) == [("$.a", "required"), ("$.b", "required")]


def test_nested_paths_and_sorting():
    s = {"type": "object", "properties": {
        "rows": {"type": "array", "items": {"type": "object", "required": ["v"],
                                            "properties": {"v": {"type": "number", "minimum": 0}}}}}}
    doc = {"rows": [{"v": 1}, {}, {"v": -1}, {"v": "x"}]}
    assert validate(doc, s) == [("$.rows[1].v", "required"), ("$.rows[2].v", "minimum"), ("$.rows[3].v", "type")]


def test_errors_sorted_as_plain_strings():
    s = {"type": "array", "items": {"type": "string"}}
    doc = list(range(12))
    paths = [p for p, _ in validate(doc, s)]
    assert paths == sorted("$[%d]" % i for i in range(12))
    assert paths[:3] == ["$[0]", "$[10]", "$[11]"]      # "$[10]" sorts before "$[1]"
    # several codes on the same path are sorted by code
    assert validate("a", {"enum": ["b"], "minLength": 3, "pattern": "z"}) == [
        ("$", "enum"), ("$", "minLength"), ("$", "pattern")]


def test_is_valid_and_bad_schema():
    assert is_valid(1, {"type": "integer"}) is True
    assert is_valid("1", {"type": "integer"}) is False
    with pytest.raises(ValueError):
        validate(1, "integer")
    with pytest.raises(ValueError):
        validate(1, {"type": "bogus"})
    with pytest.raises(ValueError):
        validate({"a": 1}, {"properties": {"a": []}})
