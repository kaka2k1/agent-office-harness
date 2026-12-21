"""Barcode helpers: EAN-8/EAN-13/UPC-A and ISBN-10/ISBN-13 check digits."""


def _norm(code):
    return code.replace("-", "").replace(" ", "")


def ean_check_digit(body):
    if not body.isdigit() or len(body) not in (7, 12):
        raise ValueError("body must be 7 or 12 digits")
    total = 0
    for i, ch in enumerate(reversed(body)):
        weight = 3 if i % 2 == 0 else 1
        total += int(ch) * weight
    return (10 - total % 10) % 10


def is_valid_ean(code):
    c = _norm(code)
    if len(c) not in (8, 13) or not c.isdigit():
        return False
    return int(c[-1]) == ean_check_digit(c[:-1])


def isbn10_check_char(body):
    if len(body) != 9 or not body.isdigit():
        raise ValueError("body must be 9 digits")
    total = sum(int(ch) * (10 - i) for i, ch in enumerate(body))
    val = (11 - total % 11) % 11
    return "X" if val == 10 else str(val)


def is_valid_isbn10(code):
    c = _norm(code)
    if len(c) != 10 or not c[:9].isdigit():
        return False
    if not (c[9].isdigit() or c[9] in "Xx"):
        return False
    return c[9].upper() == isbn10_check_char(c[:9])


def isbn10_to_isbn13(code):
    if not is_valid_isbn10(code):
        raise ValueError("not a valid ISBN-10")
    body = "978" + _norm(code)[:9]
    return body + str(ean_check_digit(body))


def classify(code):
    c = _norm(code)
    if len(c) == 10 and is_valid_isbn10(c):
        return "ISBN-10"
    if len(c) == 13 and is_valid_ean(c):
        return "ISBN-13" if c[:3] in ("978", "979") else "EAN-13"
    if len(c) == 8 and is_valid_ean(c):
        return "EAN-8"
    if len(c) == 12 and c.isdigit() and is_valid_ean("0" + c):
        return "UPC-A"
    return None
