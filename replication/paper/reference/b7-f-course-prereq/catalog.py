"""Course catalog: who may enroll in what, and what a student still has to take.

catalog = {"MATH201": {"credits": 4, "prereqs": ["MATH101"]}, ...}; "prereqs" is optional.
completed = a set of course codes the student has already passed.
"""


def _get(catalog, course):
    if course not in catalog:
        raise ValueError("unknown course: %s" % course)
    return catalog[course]


def _codes(entry):
    return [entry] if isinstance(entry, str) else list(entry)


def missing_prereqs(catalog, completed, course, concurrent=()):
    """Sorted list of the direct requirements of `course` that are not met."""
    info = _get(catalog, course)
    out = set()
    for entry in info.get("prereqs", []):
        codes = _codes(entry)
        if not any(c in completed for c in codes):
            out.add("|".join(sorted(set(codes))))
    for c in info.get("coreqs", []):
        if c not in completed and c not in concurrent:
            out.add(c)
    return sorted(out)


def can_enroll(catalog, completed, course, concurrent=()):
    if course in completed:
        return False
    return not missing_prereqs(catalog, completed, course, concurrent)


def eligible_courses(catalog, completed, concurrent=()):
    """Sorted list of every course the student may enroll in right now."""
    return sorted(c for c in catalog
                  if c not in concurrent and can_enroll(catalog, completed, c, concurrent))


def needed_courses(catalog, completed, target):
    """Sorted list of all not-completed courses in the requirement closure of target (target included)."""
    needed = set()

    def visit(course):
        if course in completed or course in needed:
            return
        info = _get(catalog, course)
        needed.add(course)
        for entry in info.get("prereqs", []):
            codes = sorted(set(_codes(entry)))
            if any(c in completed for c in codes):
                continue
            best = min(codes, key=lambda c: (credits_needed(catalog, completed, c), c))
            visit(best)
        for c in info.get("coreqs", []):
            visit(c)

    visit(target)
    return sorted(needed)


def credits_needed(catalog, completed, target):
    return sum(catalog[c]["credits"] for c in needed_courses(catalog, completed, target))
