import unicodedata


def normalize(word):
    folded = unicodedata.normalize("NFKD", word.casefold())
    letters = [c for c in folded if not unicodedata.combining(c) and c.isalnum()]
    return "".join(sorted(letters))


def is_anagram(a, b):
    if a.casefold() == b.casefold():
        return False
    ka = normalize(a)
    return ka != "" and ka == normalize(b)


def anagram_groups(words, min_size=2):
    groups = {}
    for w in words:
        k = normalize(w)
        if not k:
            continue
        g = groups.setdefault(k, [])
        if w not in g:
            g.append(w)
    out = [g for g in groups.values() if len(g) >= min_size]
    out.sort(key=lambda g: -len(g))  # stable: ties keep first-appearance order
    return out


def largest_group(words):
    groups = anagram_groups(words, min_size=1)
    return groups[0] if groups else []
