from fractions import Fraction as F

import pytest

from recipe import (format_quantity, normalize_unit, parse_quantity, scale_ingredient,
                    scale_recipe)


def test_parse_quantity_valid():
    assert parse_quantity("2") == F(2)
    assert parse_quantity("2.5") == F(5, 2)
    assert parse_quantity("0.125") == F(1, 8)
    assert parse_quantity("3/4") == F(3, 4)
    assert parse_quantity("1 1/2") == F(3, 2)
    assert parse_quantity("  2 3/8 ") == F(19, 8)
    assert parse_quantity("0") == 0
    assert parse_quantity("6/4") == F(3, 2)


@pytest.mark.parametrize("bad", ["", "  ", "-1", "1/0", "a", "1 1", "1/2 1", "1.5.2", "1e3", "1 1.5", "1/-2", "2,5", "1  1/2"])
def test_parse_quantity_invalid(bad):
    with pytest.raises(ValueError):
        parse_quantity(bad)


@pytest.mark.parametrize("q,text", [
    (F(3, 2), "1 1/2"), (F(1, 4), "1/4"), (F(2), "2"), (F(0), "0"),
    (F(5, 16), "3/8"), (F(3, 16), "1/4"), (F(9, 16), "5/8"), (F(7, 16), "1/2"),
    (F(1, 3), "3/8"), (F(2, 3), "5/8"), (F(15, 16), "1"), (F(35, 16), "2 1/4"),
    (F(5, 2), "2 1/2"), (F(10), "10"),
])
def test_format_quantity(q, text):
    assert format_quantity(q) == text


@pytest.mark.parametrize("q", [F(1, 16), F(1, 20), F(1, 32), F(1, 1000)])
def test_format_quantity_minimum_is_one_eighth(q):
    assert format_quantity(q) == "1/8"


def test_format_quantity_rounding_just_below_half_step():
    assert format_quantity(F(3, 16) - F(1, 1000)) == "1/8"
    assert format_quantity(F(1, 32) * 3 + F(1, 100000)) == "1/8"


def test_normalize_promotion():
    assert normalize_unit(F(3), "tsp") == (F(1), "tbsp")
    assert normalize_unit(F(5, 2), "tsp") == (F(5, 2), "tsp")
    assert normalize_unit(F(4), "tbsp") == (F(1, 4), "cup")
    assert normalize_unit(F(12), "tsp") == (F(1, 4), "cup")
    assert normalize_unit(F(6), "tbsp") == (F(3, 8), "cup")
    assert normalize_unit(F(3), "tbsp") == (F(3), "tbsp")


def test_normalize_demotion():
    assert normalize_unit(F(1, 8), "cup") == (F(2), "tbsp")
    assert normalize_unit(F(1, 2), "tbsp") == (F(3, 2), "tsp")
    assert normalize_unit(F(1, 32), "cup") == (F(3, 2), "tsp")
    assert normalize_unit(F(1, 4), "cup") == (F(1, 4), "cup")
    assert normalize_unit(F(1, 16), "cup") == (F(1), "tbsp")


def test_normalize_metric_and_other():
    assert normalize_unit(F(1500), "g") == (F(3, 2), "kg")
    assert normalize_unit(F(999), "g") == (F(999), "g")
    assert normalize_unit(F(1, 2), "kg") == (F(500), "g")
    assert normalize_unit(F(2500), "ml") == (F(5, 2), "l")
    assert normalize_unit(F(1, 4), "l") == (F(250), "ml")
    assert normalize_unit(F(1000), "ml") == (F(1), "l")
    assert normalize_unit(F(7), "") == (F(7), "")
    assert normalize_unit(F(1, 100), "pinch") == (F(1, 100), "pinch")
    assert normalize_unit(F(0), "tbsp") == (F(0), "tbsp")
    assert normalize_unit(F(0), "cup") == (F(0), "cup")


def test_scale_ingredient():
    ing = {"name": "salt", "qty": "1/2", "unit": "tsp"}
    assert scale_ingredient(ing, F(6)) == {"name": "salt", "qty": "1", "unit": "tbsp"}
    assert ing == {"name": "salt", "qty": "1/2", "unit": "tsp"}
    assert scale_ingredient({"name": "egg", "qty": "1", "unit": ""}, F(3, 2)) == {"name": "egg", "qty": "1 1/2", "unit": ""}


BREAD = {
    "servings": 4,
    "ingredients": [
        {"name": "flour", "qty": "2", "unit": "cup"},
        {"name": "sugar", "qty": "1/4", "unit": "cup"},
        {"name": "baking powder", "qty": "2", "unit": "tsp"},
        {"name": "egg", "qty": "1", "unit": ""},
        {"name": "butter", "qty": "100", "unit": "g"},
        {"name": "salt", "qty": "1/8", "unit": "tsp"},
    ],
}


def as_rows(rows):
    return [(r["name"], r["qty"], r["unit"]) for r in rows]


def test_scale_recipe_up():
    assert as_rows(scale_recipe(BREAD, 12)) == [
        ("flour", "6", "cup"), ("sugar", "3/4", "cup"), ("baking powder", "2", "tbsp"),
        ("egg", "3", ""), ("butter", "300", "g"), ("salt", "3/8", "tsp"),
    ]


def test_scale_recipe_down():
    assert as_rows(scale_recipe(BREAD, 2)) == [
        ("flour", "1", "cup"), ("sugar", "2", "tbsp"), ("baking powder", "1", "tsp"),
        ("egg", "1/2", ""), ("butter", "50", "g"), ("salt", "1/8", "tsp"),
    ]


def test_scale_recipe_big_batch_promotes_units():
    assert as_rows(scale_recipe(BREAD, 40)) == [
        ("flour", "20", "cup"), ("sugar", "2 1/2", "cup"), ("baking powder", "3/8", "cup"),
        ("egg", "10", ""), ("butter", "1", "kg"), ("salt", "1 1/4", "tsp"),
    ]


def test_scale_recipe_same_servings_and_validation():
    assert as_rows(scale_recipe(BREAD, 4))[0] == ("flour", "2", "cup")
    with pytest.raises(ValueError):
        scale_recipe(BREAD, 0)
    with pytest.raises(ValueError):
        scale_recipe(BREAD, 2.5)
    with pytest.raises(ValueError):
        scale_recipe({"servings": 0, "ingredients": []}, 2)
    assert scale_recipe({"servings": 3, "ingredients": []}, 9) == []
