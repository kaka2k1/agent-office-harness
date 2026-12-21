import re

ATOMIC = {"H": 1.008, "C": 12.011, "N": 14.007, "O": 15.999, "Na": 22.990,
          "Mg": 24.305, "Al": 26.982, "S": 32.06, "Cl": 35.45, "K": 39.098,
          "Ca": 40.078, "Fe": 55.845, "Cu": 63.546, "Zn": 65.38}

_TOKEN = re.compile(r"([A-Z][a-z]?)(\d*)|([(\[])|([)\]])(\d*)")
_PAIR = {")": "(", "]": "["}


def _parse_group(body):
    stack = [{}]
    openers = []
    pos = 0
    while pos < len(body):
        m = _TOKEN.match(body, pos)
        if not m or m.end() == pos:
            raise ValueError("bad formula near %r" % body[pos:])
        pos = m.end()
        if m.group(1):
            if m.group(1) not in ATOMIC:
                raise ValueError("unknown element %s" % m.group(1))
            n = int(m.group(2)) if m.group(2) else 1
            if n == 0:
                raise ValueError("zero subscript")
            stack[-1][m.group(1)] = stack[-1].get(m.group(1), 0) + n
        elif m.group(3):
            openers.append(m.group(3))
            stack.append({})
        else:
            if not openers or openers.pop() != _PAIR[m.group(4)]:
                raise ValueError("unbalanced brackets")
            n = int(m.group(5)) if m.group(5) else 1
            if n == 0:
                raise ValueError("zero subscript")
            inner = stack.pop()
            for el, c in inner.items():
                stack[-1][el] = stack[-1].get(el, 0) + c * n
    if openers:
        raise ValueError("unbalanced brackets")
    return stack[0]


def parse_formula(formula):
    f = formula.strip()
    if not f:
        raise ValueError("empty formula")
    total = {}
    for part in re.split(r"[.·]", f):
        part = part.strip()
        m = re.match(r"(\d*)(.*)$", part)
        k = int(m.group(1)) if m.group(1) else 1
        body = m.group(2)
        if k == 0 or not body:
            raise ValueError("bad hydrate part %r" % part)
        for el, c in _parse_group(body).items():
            total[el] = total.get(el, 0) + c * k
    return total


def molar_mass(formula):
    return round(sum(ATOMIC[el] * c for el, c in parse_formula(formula).items()), 3)


def _side(text):
    terms = []
    for raw in re.split(r"\s+\+\s+", text.strip()):
        m = re.match(r"(?:(\d+)\s*)?(\S.*)$", raw.strip())
        if not m:
            raise ValueError("empty term")
        coef = int(m.group(1)) if m.group(1) else 1
        if coef <= 0:
            raise ValueError("coefficient must be positive")
        terms.append((coef, m.group(2).strip()))
    return terms


def parse_equation(text):
    if "->" not in text:
        raise ValueError("missing arrow")
    left, right = text.split("->", 1)
    if not left.strip() or not right.strip():
        raise ValueError("empty side")
    return _side(left), _side(right)


def _atoms(side):
    total = {}
    for coef, f in side:
        for el, c in parse_formula(f).items():
            total[el] = total.get(el, 0) + c * coef
    return total


def is_balanced(text):
    left, right = parse_equation(text)
    return _atoms(left) == _atoms(right)


def _reaction(text, grams):
    left, right = parse_equation(text)
    best = None
    for coef, f in left:
        if f not in grams:
            raise ValueError("missing grams for %s" % f)
        if grams[f] < 0:
            raise ValueError("negative grams")
        extent = grams[f] / molar_mass(f) / coef
        if best is None or extent < best[0]:
            best = (extent, f)
    return left, right, best


def limiting_reagent(text, grams):
    left, _right, (extent, name) = _reaction(text, grams)
    leftover = {}
    for coef, f in left:
        leftover[f] = round(grams[f] - extent * coef * molar_mass(f), 3)
    leftover[name] = 0.0
    return {"limiting": name, "extent": round(extent, 6), "leftover_g": leftover}


def theoretical_yield(text, grams, product):
    _left, right, (extent, _name) = _reaction(text, grams)
    for coef, f in right:
        if f == product:
            return round(extent * coef * molar_mass(f), 3)
    raise ValueError("product not in equation")
