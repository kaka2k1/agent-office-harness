"""Build the recipient list of an email campaign from a raw subscriber export."""


def normalize_email(email):
    """Strip + lowercase. Returns None if it is not a plausible address (exactly one '@', non-empty
    local part, domain containing a '.' that is neither first nor last character)."""
    if not isinstance(email, str):
        return None
    e = email.strip().lower()
    if e.count("@") != 1:
        return None
    local, domain = e.split("@")
    if not local or "." not in domain or domain.startswith(".") or domain.endswith("."):
        return None
    return e


def dedupe(subscribers):
    """Drop invalid addresses and duplicates (first occurrence wins, case-insensitive).

    Returns new dicts (input untouched) whose "email" is normalized, in input order."""
    seen = set()
    out = []
    for s in subscribers:
        e = normalize_email(s.get("email"))
        if e is None or e in seen:
            continue
        seen.add(e)
        item = dict(s)
        item["email"] = e
        out.append(item)
    return out


def _pipeline(subscribers, include_tags, exclude_tags, country, any_tags, suppress, max_per_domain):
    """Return (final_list, suppressed_count, capped_count)."""
    if max_per_domain is not None and max_per_domain < 1:
        raise ValueError("max_per_domain must be >= 1")
    blocked_domains, blocked_emails = set(), set()
    for entry in suppress or ():
        e = str(entry).strip().lower()
        if e.startswith("@"):
            blocked_domains.add(e[1:])
        else:
            blocked_emails.add(e)
    survivors = []
    for s in dedupe(subscribers):
        tags = set(s.get("tags", ()))
        if not set(include_tags) <= tags:
            continue
        if any_tags and not tags & set(any_tags):
            continue
        if tags & set(exclude_tags):
            continue
        if country is not None and str(s.get("country", "")).upper() != country.upper():
            continue
        survivors.append(s)
    unsuppressed = [s for s in survivors
                    if s["email"] not in blocked_emails and s["email"].split("@")[1] not in blocked_domains]
    if max_per_domain is None:
        return unsuppressed, len(survivors) - len(unsuppressed), 0
    per_domain = {}
    final = []
    for s in unsuppressed:
        d = s["email"].split("@")[1]
        if per_domain.get(d, 0) < max_per_domain:
            per_domain[d] = per_domain.get(d, 0) + 1
            final.append(s)
    return final, len(survivors) - len(unsuppressed), len(unsuppressed) - len(final)


def segment(subscribers, include_tags=(), exclude_tags=(), country=None, any_tags=(), suppress=None,
            max_per_domain=None):
    """Deduped subscribers having ALL include_tags, none of exclude_tags, and (if given) the country
    (case-insensitive); see the extra filters any_tags / suppress / max_per_domain."""
    return _pipeline(subscribers, include_tags, exclude_tags, country, any_tags, suppress, max_per_domain)[0]


def send_list(subscribers, include_tags=(), exclude_tags=(), country=None, any_tags=(), suppress=None,
              max_per_domain=None):
    return [s["email"] for s in segment(subscribers, include_tags, exclude_tags, country, any_tags, suppress,
                                        max_per_domain)]


def audience_stats(subscribers, include_tags=(), exclude_tags=(), country=None, any_tags=(), suppress=None,
                   max_per_domain=None):
    valid = [e for e in (normalize_email(s.get("email")) for s in subscribers) if e is not None]
    unique = len(dedupe(subscribers))
    final, suppressed, capped = _pipeline(subscribers, include_tags, exclude_tags, country, any_tags, suppress,
                                          max_per_domain)
    return {
        "rows": len(subscribers),
        "invalid": len(subscribers) - len(valid),
        "duplicates": len(valid) - unique,
        "matched": len(final),
        "suppressed": suppressed,
        "capped": capped,
    }
