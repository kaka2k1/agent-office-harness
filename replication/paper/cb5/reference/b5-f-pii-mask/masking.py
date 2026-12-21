"""Mask personal data (emails, card numbers, phones) before records are exported or logged."""

KINDS = ("email", "card", "phone", "full")


def _check(mask_char, keep_last=0):
    if not isinstance(mask_char, str) or len(mask_char) != 1:
        raise ValueError("mask_char must be a single character")
    if keep_last < 0:
        raise ValueError("keep_last must be >= 0")


def mask_email(text, mask_char="*"):
    """'john.doe@example.com' -> 'j******e@example.com' (first/last char of the local part kept)."""
    _check(mask_char)
    local, sep, domain = text.rpartition("@")
    if not sep or not local or not domain:
        raise ValueError("not an email: %r" % (text,))
    if len(local) <= 2:
        masked = mask_char * len(local)
    else:
        masked = local[0] + mask_char * (len(local) - 2) + local[-1]
    return masked + "@" + domain


def _mask_digits(text, mask_char, keep_last):
    total = sum(ch.isdigit() for ch in text)
    seen = 0
    out = []
    for ch in text:
        if ch.isdigit():
            seen += 1
            out.append(ch if seen > total - keep_last else mask_char)
        else:
            out.append(ch)
    return "".join(out)


def mask_card(text, mask_char="*", keep_last=4):
    """Keep the last 4 digits; other digits become '*'; separators are kept. Fewer than 8 digits -> ValueError."""
    _check(mask_char, keep_last)
    if sum(ch.isdigit() for ch in text) < 8:
        raise ValueError("too few digits for a card number")
    return _mask_digits(text, mask_char, keep_last)


def mask_phone(text, mask_char="*", keep_last=3):
    """Keep the last 3 digits; other digits become '*'; non-digits are kept."""
    _check(mask_char, keep_last)
    return _mask_digits(text, mask_char, keep_last)


def mask_full(text, mask_char="*", keep_last=0):
    _check(mask_char, keep_last)
    cut = max(0, len(text) - keep_last)
    return mask_char * cut + text[cut:]


_MASKERS = {"email": mask_email, "card": mask_card, "phone": mask_phone, "full": mask_full}


def mask_record(record, rules, mask_char="*", keep_last=None):
    """Return a copy of `record` with the fields named in `rules` (field -> kind) masked.

    None values stay None; non-string values are converted with str() first; fields missing from the
    record are ignored. An unknown kind raises ValueError."""
    for kind in rules.values():
        if kind not in KINDS:
            raise ValueError("unknown rule %r" % (kind,))
    _check(mask_char, keep_last or 0)
    out = dict(record)
    for field, kind in rules.items():
        if field in out and out[field] is not None:
            text = str(out[field])
            if kind == "email":
                out[field] = mask_email(text, mask_char)
            elif keep_last is None:
                out[field] = _MASKERS[kind](text, mask_char)
            else:
                out[field] = _MASKERS[kind](text, mask_char, keep_last)
    return out


def mask_records(records, rules, mask_char="*", keep_last=None):
    return [mask_record(r, rules, mask_char, keep_last) for r in records]
