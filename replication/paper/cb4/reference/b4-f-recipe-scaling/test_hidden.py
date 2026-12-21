import copy

import pytest

import recipe
from recipe import label, per_serving, recipe_totals, shopping_list

DB = {
    "rice": {"kcal": 130, "protein": 3, "carbs": 28, "fat": 0},
    "chicken": {"kcal": 165, "protein": 31, "carbs": 0, "fat": 4},
    "oil": {"kcal": 900, "protein": 0, "carbs": 0, "fat": 100},
    "egg": {"kcal": 150, "protein": 12, "carbs": 1, "fat": 10},
}
R = {"name": "Bowl", "servings": 4, "ingredients": [
    {"food": "rice", "grams": 300}, {"food": "chicken", "grams": 400},
    {"food": "oil", "grams": 20}, {"food": "rice", "grams": 100}]}
EGGS = {"name": "Eggs", "servings": 3, "ingredients": [{"food": "egg", "grams": 100}]}


def test_default_unchanged():
    assert recipe_totals(R, DB) == {"kcal": 1360.0, "protein": 136.0, "carbs": 112.0, "fat": 36.0}
    assert recipe_totals(R, DB, None) == recipe_totals(R, DB, servings=4)
    assert per_serving(R, DB) == {"kcal": 340.0, "protein": 34.0, "carbs": 28.0, "fat": 9.0}
    assert shopping_list(R) == {"chicken": 400, "oil": 20, "rice": 400}


def test_totals_scale_with_servings():
    assert recipe_totals(R, DB, servings=6) == {"kcal": 2040.0, "protein": 204.0, "carbs": 168.0, "fat": 54.0}
    assert recipe_totals(R, DB, servings=3) == {"kcal": 1020.0, "protein": 102.0, "carbs": 84.0, "fat": 27.0}
    assert recipe_totals(R, DB, servings=1) == {"kcal": 340.0, "protein": 34.0, "carbs": 28.0, "fat": 9.0}


def test_per_serving_unchanged_by_scaling():
    base = per_serving(R, DB)
    for s in (1, 2, 3, 6, 10):
        assert per_serving(R, DB, servings=s) == base
    assert per_serving(EGGS, DB, servings=7) == per_serving(EGGS, DB)
    assert per_serving(EGGS, DB) == {"kcal": 50.0, "protein": 4.0, "carbs": 0.3, "fat": 3.3}


def test_shopping_list_scaled_and_merged():
    s = shopping_list(R, servings=6)
    assert s == {"chicken": 600, "oil": 30, "rice": 600}
    assert list(s) == ["chicken", "oil", "rice"]
    assert shopping_list(R, servings=1) == {"chicken": 100, "oil": 5, "rice": 100}
    assert shopping_list(R, servings=2) == {"chicken": 200, "oil": 10, "rice": 200}


def test_shopping_list_rounds_up_after_merging():
    assert shopping_list(EGGS, servings=2) == {"egg": 67}
    split = {"name": "x", "servings": 3, "ingredients": [{"food": "egg", "grams": 50}, {"food": "egg", "grams": 50}]}
    assert shopping_list(split, servings=2) == {"egg": 67}       # merged 100 g -> 66.67 -> 67, not 34 + 34
    assert shopping_list(EGGS, servings=3) == {"egg": 100}
    assert shopping_list(EGGS, servings=4) == {"egg": 134}
    assert shopping_list(EGGS, servings=1) == {"egg": 34}


def test_scaled_recipe_values_and_no_mutation():
    before = copy.deepcopy(R)
    s = recipe.scaled_recipe(R, 6)
    assert R == before
    assert s["servings"] == 6 and s["name"] == "Bowl"
    assert [i["food"] for i in s["ingredients"]] == ["rice", "chicken", "oil", "rice"]
    assert [i["grams"] for i in s["ingredients"]] == [450, 600, 30, 150]
    assert all(isinstance(i["grams"], int) for i in s["ingredients"])
    s["ingredients"][0]["grams"] = 1
    assert R["ingredients"][0]["grams"] == 300
    e = recipe.scaled_recipe(EGGS, 2)
    assert e["ingredients"][0]["grams"] == pytest.approx(200 / 3)
    d = recipe.scaled_recipe(R)
    assert d == R and d is not R and d["ingredients"] is not R["ingredients"]


def test_totals_for_fractional_scaling():
    assert recipe_totals(EGGS, DB, servings=2) == {"kcal": 100.0, "protein": 8.0, "carbs": 0.7, "fat": 6.7}
    assert recipe_totals(EGGS, DB) == {"kcal": 150.0, "protein": 12.0, "carbs": 1.0, "fat": 10.0}


def test_invalid_servings():
    for bad in (0, -2, 1.5, "3"):
        with pytest.raises(ValueError):
            recipe_totals(R, DB, servings=bad)
        with pytest.raises(ValueError):
            per_serving(R, DB, servings=bad)
        with pytest.raises(ValueError):
            shopping_list(R, servings=bad)
        with pytest.raises(ValueError):
            label(R, DB, servings=bad)
    with pytest.raises(ValueError):
        recipe.scaled_recipe(R, 0)
    with pytest.raises(ValueError):
        recipe_totals({"name": "x", "servings": 0, "ingredients": []}, DB, servings=2)
    with pytest.raises(KeyError):
        recipe_totals({"name": "x", "servings": 1, "ingredients": [{"food": "zzz", "grams": 1}]}, DB, servings=2)


def test_label_scaled():
    assert label(R, DB, servings=6) == [
        "Bowl (6 servings)",
        "Total: 2040.0 kcal, 204.0 g protein, 168.0 g carbs, 54.0 g fat",
        "Per serving: 340.0 kcal, 34.0 g protein, 28.0 g carbs, 9.0 g fat",
    ]
    assert label(R, DB)[0] == "Bowl (4 servings)"
    assert label(EGGS, DB, servings=2)[1] == "Total: 100.0 kcal, 8.0 g protein, 0.7 g carbs, 6.7 g fat"


def test_top_contributor_untouched():
    assert recipe.top_contributor(R, DB) == "chicken"
    assert recipe.top_contributor(R, DB, "carbs") == "rice"
