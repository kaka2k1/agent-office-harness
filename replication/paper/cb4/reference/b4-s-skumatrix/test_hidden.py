import pytest

from skumatrix import count_skus, generate_skus, make_code, parse_sku

OPTS = {"color": ["Red", "Navy Blue"], "size": ["S", "M", "XL"]}


def test_make_code():
    assert make_code("Red") == "RED"
    assert make_code("Navy Blue") == "NAV"
    assert make_code("x-large") == "XLA"
    assert make_code("2XL") == "2XL"
    assert make_code("s") == "S"
    assert make_code("  a b c d") == "ABC"
    assert make_code(42) == "42"


@pytest.mark.parametrize("bad", ["", "---", "  ", "!!"])
def test_make_code_needs_alphanumeric(bad):
    with pytest.raises(ValueError):
        make_code(bad)


def test_generate_order_last_option_varies_fastest():
    got = generate_skus("TSH", OPTS)
    assert [g["sku"] for g in got] == [
        "TSH-RED-S", "TSH-RED-M", "TSH-RED-XL", "TSH-NAV-S", "TSH-NAV-M", "TSH-NAV-XL",
    ]
    assert got[3]["options"] == {"color": "Navy Blue", "size": "S"}


def test_generate_option_order_follows_dict_order():
    got = generate_skus("B", {"size": ["S", "M"], "color": ["Red"]})
    assert [g["sku"] for g in got] == ["B-S-RED", "B-M-RED"]


def test_single_option():
    assert [g["sku"] for g in generate_skus("P", {"v": ["a", "b"]})] == ["P-A", "P-B"]


def test_exclude_rules_partial_match():
    got = generate_skus("TSH", OPTS, exclude=[{"color": "Navy Blue", "size": "S"}])
    assert [g["sku"] for g in got] == ["TSH-RED-S", "TSH-RED-M", "TSH-RED-XL", "TSH-NAV-M", "TSH-NAV-XL"]
    got = generate_skus("TSH", OPTS, exclude=[{"size": "XL"}])
    assert [g["sku"] for g in got] == ["TSH-RED-S", "TSH-RED-M", "TSH-NAV-S", "TSH-NAV-M"]


def test_multiple_overlapping_rules_exclude_union_without_double_counting():
    rules = [{"size": "XL"}, {"color": "Red", "size": "XL"}, {"color": "Red"}]
    got = generate_skus("T", OPTS, exclude=rules)
    assert [g["sku"] for g in got] == ["T-NAV-S", "T-NAV-M"]
    assert count_skus(OPTS, rules) == 2


def test_exclude_everything_gives_empty_list():
    assert generate_skus("T", OPTS, exclude=[{"color": "Red"}, {"color": "Navy Blue"}]) == []
    assert count_skus(OPTS, [{"color": "Red"}, {"color": "Navy Blue"}]) == 0


def test_count_skus():
    assert count_skus(OPTS) == 6
    assert count_skus({"a": ["1", "2", "3"], "b": ["x", "y"], "c": ["p", "q"]}) == 12
    assert count_skus(OPTS, exclude=[]) == 6


def test_invalid_options_raise():
    with pytest.raises(ValueError):
        generate_skus("T", {})
    with pytest.raises(ValueError):
        generate_skus("T", {"color": []})
    with pytest.raises(ValueError):
        generate_skus("T", {"color": ["Red", "Red"]})
    with pytest.raises(ValueError):
        count_skus({"color": []})


def test_code_collision_inside_one_option_raises():
    # "Navy" and "Navigator" both become NAV
    with pytest.raises(ValueError):
        generate_skus("T", {"color": ["Navy", "Navigator"]})
    # same code in DIFFERENT options is fine
    got = generate_skus("T", {"a": ["Red"], "b": ["Reddish"]})
    assert got[0]["sku"] == "T-RED-RED"


def test_invalid_rules_raise():
    for rule in [{}, {"weight": "S"}, {"size": "XXL"}, {"color": "Red", "size": "XXL"}]:
        with pytest.raises(ValueError):
            generate_skus("T", OPTS, exclude=[rule])
        with pytest.raises(ValueError):
            count_skus(OPTS, [rule])


def test_parse_sku_roundtrip():
    for item in generate_skus("TSH", OPTS):
        assert parse_sku(item["sku"], "TSH", OPTS) == item["options"]


def test_parse_sku_with_dashed_base_and_errors():
    assert parse_sku("MUG-BIG-BLU", "MUG-BIG", {"color": ["Blue", "Green"]}) == {"color": "Blue"}
    for bad in ["TSH-RED", "TSH-RED-S-X", "XXX-RED-S", "TSH-GRN-S", "TSH-RED-L", "tsh-red-s"]:
        with pytest.raises(ValueError):
            parse_sku(bad, "TSH", OPTS)


def test_parse_sku_does_not_check_exclusions():
    assert parse_sku("TSH-NAV-S", "TSH", OPTS) == {"color": "Navy Blue", "size": "S"}
