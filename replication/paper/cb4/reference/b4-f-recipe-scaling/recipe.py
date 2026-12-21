"""Recipe nutrition: totals, per serving, shopping list. Nutrition values are per 100 g."""
from fractions import Fraction

FIELDS = ("kcal", "protein", "carbs", "fat")


def _check(recipe):
    if recipe["servings"] <= 0:
        raise ValueError("servings must be > 0")


def _target(recipe, servings):
    _check(recipe)
    if servings is None:
        return recipe["servings"]
    if not isinstance(servings, int) or isinstance(servings, bool) or servings <= 0:
        raise ValueError("servings must be a positive integer")
    return servings


def _contribution(db, food, grams):
    if grams < 0:
        raise ValueError("negative grams")
    per100 = db[food]
    return {f: per100[f] * grams / 100 for f in FIELDS}


def scaled_recipe(recipe, servings=None):
    target = _target(recipe, servings)
    factor = Fraction(target, recipe["servings"])
    ingredients = []
    for ing in recipe["ingredients"]:
        grams = ing["grams"] * factor
        new = dict(ing)
        new["grams"] = int(grams) if grams.denominator == 1 else float(grams)
        ingredients.append(new)
    out = dict(recipe)
    out["servings"] = target
    out["ingredients"] = ingredients
    return out


def _raw_totals(recipe, db):
    _check(recipe)
    total = {f: 0.0 for f in FIELDS}
    for ing in recipe["ingredients"]:
        part = _contribution(db, ing["food"], ing["grams"])
        for f in FIELDS:
            total[f] += part[f]
    return total


def recipe_totals(recipe, db, servings=None):
    return {f: round(v, 1) for f, v in _raw_totals(scaled_recipe(recipe, servings), db).items()}


def per_serving(recipe, db, servings=None):
    _target(recipe, servings)
    raw = _raw_totals(recipe, db)
    return {f: round(v / recipe["servings"], 1) for f, v in raw.items()}


def shopping_list(recipe, servings=None):
    """{food: grams} merged by food, sorted by food name, grams rounded up."""
    target = _target(recipe, servings)
    sums = {}
    for ing in recipe["ingredients"]:
        sums[ing["food"]] = sums.get(ing["food"], 0) + ing["grams"]
    return {food: -(-(grams * target) // recipe["servings"]) for food, grams in sorted(sums.items())}


def top_contributor(recipe, db, field="kcal"):
    """Food contributing most of `field` (all its lines summed); ties -> first in the recipe."""
    per_food = {}
    for ing in recipe["ingredients"]:
        part = _contribution(db, ing["food"], ing["grams"])
        per_food[ing["food"]] = per_food.get(ing["food"], 0) + part[field]
    best = None
    for food, value in per_food.items():
        if best is None or value > best[1]:
            best = (food, value)
    return best[0] if best else None


def _fmt(values):
    return "%.1f kcal, %.1f g protein, %.1f g carbs, %.1f g fat" % tuple(values[f] for f in FIELDS)


def label(recipe, db, servings=None):
    target = _target(recipe, servings)
    return [
        "%s (%d servings)" % (recipe["name"], target),
        "Total: " + _fmt(recipe_totals(recipe, db, servings)),
        "Per serving: " + _fmt(per_serving(recipe, db, servings)),
    ]
