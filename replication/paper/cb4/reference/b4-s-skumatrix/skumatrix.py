"""Sinh ma SKU cho cac bien the san pham."""
import itertools
import re


def make_code(value):
    code = re.sub(r"[^A-Z0-9]", "", str(value).upper())[:3]
    if not code:
        raise ValueError("value has no alphanumeric characters: %r" % (value,))
    return code


def _codes(options):
    if not options:
        raise ValueError("no options")
    table = {}
    for name, values in options.items():
        if not values:
            raise ValueError("option %r has no values" % (name,))
        if len(set(values)) != len(values):
            raise ValueError("duplicate value in option %r" % (name,))
        codes = [make_code(v) for v in values]
        if len(set(codes)) != len(codes):
            raise ValueError("code collision in option %r" % (name,))
        table[name] = dict(zip(values, codes))
    return table


def _check_rules(options, exclude):
    for rule in exclude or []:
        if not rule:
            raise ValueError("empty rule")
        for name, value in rule.items():
            if name not in options or value not in options[name]:
                raise ValueError("rule refers to unknown option/value: %r=%r" % (name, value))


def generate_skus(base, options, exclude=None):
    table = _codes(options)
    _check_rules(options, exclude)
    names = list(options)
    out = []
    for combo in itertools.product(*(options[n] for n in names)):
        chosen = dict(zip(names, combo))
        if any(all(chosen[k] == v for k, v in rule.items()) for rule in exclude or []):
            continue
        sku = "-".join([base] + [table[n][chosen[n]] for n in names])
        out.append({"sku": sku, "options": chosen})
    return out


def count_skus(options, exclude=None):
    return len(generate_skus("X", options, exclude))


def parse_sku(sku, base, options):
    table = _codes(options)
    names = list(options)
    parts = sku.split("-")
    prefix = base.split("-")
    if parts[:len(prefix)] != prefix or len(parts) != len(prefix) + len(names):
        raise ValueError("sku does not match base/options")
    result = {}
    for name, code in zip(names, parts[len(prefix):]):
        rev = {c: v for v, c in table[name].items()}
        if code not in rev:
            raise ValueError("unknown code %r for option %r" % (code, name))
        result[name] = rev[code]
    return result
