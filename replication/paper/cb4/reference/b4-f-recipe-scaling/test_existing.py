import pytest

from recipe import label, per_serving, recipe_totals, shopping_list, top_contributor

DB = {
    "rice": {"kcal": 130, "protein": 3, "carbs": 28, "fat": 0},
    "chicken": {"kcal": 165, "protein": 31, "carbs": 0, "fat": 4},
    "oil": {"kcal": 900, "protein": 0, "carbs": 0, "fat": 100},
}
R = {"name": "Bowl", "servings": 4, "ingredients": [
    {"food": "rice", "grams": 300}, {"food": "chicken", "grams": 400},
    {"food": "oil", "grams": 20}, {"food": "rice", "grams": 100}]}


def test_totals():
    assert recipe_totals(R, DB) == {"kcal": 1360.0, "protein": 136.0, "carbs": 112.0, "fat": 36.0}


def test_per_serving():
    assert per_serving(R, DB) == {"kcal": 340.0, "protein": 34.0, "carbs": 28.0, "fat": 9.0}


def test_shopping_list_merges_and_sorts():
    s = shopping_list(R)
    assert s == {"chicken": 400, "oil": 20, "rice": 400}
    assert list(s) == ["chicken", "oil", "rice"]


def test_top_contributor():
    assert top_contributor(R, DB) == "chicken"
    assert top_contributor(R, DB, "carbs") == "rice"
    assert top_contributor(R, DB, "fat") == "oil"
    assert top_contributor({"name": "x", "servings": 1, "ingredients": []}, DB) is None


def test_errors():
    with pytest.raises(KeyError):
        recipe_totals({"name": "x", "servings": 1, "ingredients": [{"food": "zzz", "grams": 1}]}, DB)
    with pytest.raises(ValueError):
        recipe_totals({"name": "x", "servings": 1, "ingredients": [{"food": "rice", "grams": -1}]}, DB)
    with pytest.raises(ValueError):
        per_serving({"name": "x", "servings": 0, "ingredients": []}, DB)


def test_label():
    assert label(R, DB) == [
        "Bowl (4 servings)",
        "Total: 1360.0 kcal, 136.0 g protein, 112.0 g carbs, 36.0 g fat",
        "Per serving: 340.0 kcal, 34.0 g protein, 28.0 g carbs, 9.0 g fat",
    ]
