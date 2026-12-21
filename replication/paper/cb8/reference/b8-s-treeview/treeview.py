"""ASCII tree rendering, outline parsing and path folding for nested dicts."""


def _children(node):
    return node if node else {}


def _order(d, sort):
    names = list(d)
    if sort:
        names.sort(key=lambda s: (s.lower(), s))
    return names


def count(tree):
    total = 0
    stack = [tree]
    while stack:
        d = _children(stack.pop())
        total += len(d)
        stack.extend(d.values())
    return total


def depth(tree):
    best = 0
    stack = [(tree, 0)]
    while stack:
        d, lvl = stack.pop()
        d = _children(d)
        if d:
            best = max(best, lvl + 1)
        for v in d.values():
            stack.append((v, lvl + 1))
    return best


def _descendants(node):
    return count(_children(node))


def render(tree, sort=True, max_depth=None):
    if max_depth is not None and (isinstance(max_depth, bool) or not isinstance(max_depth, int) or max_depth < 1):
        raise ValueError("max_depth must be an int >= 1")
    lines = []

    def label(name, node, level):
        hidden = _descendants(node) if max_depth is not None and level == max_depth else 0
        return name + (" (+%d)" % hidden if hidden else "")

    # iterative: stack of (name, node, prefix_for_children, connector, level)
    top = _order(_children(tree), sort)
    stack = []
    for name in reversed(top):
        stack.append((name, _children(tree)[name], "", None, 1))
    while stack:
        name, node, prefix, connector, level = stack.pop()
        lines.append(label(name, node, level) if connector is None else prefix + connector + label(name, node, level))
        if max_depth is not None and level >= max_depth:
            continue
        kids = _children(node)
        names = _order(kids, sort)
        if connector is None:
            child_prefix = ""
        else:
            child_prefix = prefix + ("    " if connector == "└── " else "│   ")
        for i in range(len(names) - 1, -1, -1):
            last = i == len(names) - 1
            stack.append((names[i], kids[names[i]], child_prefix, "└── " if last else "├── ",
                          level + 1))
    return "\n".join(lines)


def parse_indented(text, indent=2):
    if isinstance(indent, bool) or not isinstance(indent, int) or indent < 1:
        raise ValueError("bad indent")
    if not isinstance(text, str):
        raise ValueError("text must be a str")
    root = {}
    stack = [root]          # stack[i] = dict that holds nodes of level i
    prev_level = -1
    for raw in text.split("\n"):
        line = raw.rstrip()
        if not line.strip():
            continue
        if "\t" in line:
            raise ValueError("tabs are not allowed")
        spaces = len(line) - len(line.lstrip(" "))
        if spaces % indent:
            raise ValueError("indentation is not a multiple of indent")
        level = spaces // indent
        if level > prev_level + 1 or (prev_level == -1 and level != 0):
            raise ValueError("indentation jumps too deep")
        name = line.lstrip(" ")
        del stack[level + 1:]
        parent = stack[level]
        if name in parent:
            raise ValueError("duplicate sibling %r" % name)
        parent[name] = {}
        stack.append(parent[name])
        prev_level = level
    return root


def from_paths(paths, sep="/"):
    if not isinstance(sep, str) or not sep:
        raise ValueError("bad separator")
    root = {}
    for p in paths:
        node = root
        for part in p.split(sep):
            if part == "":
                continue
            node = node.setdefault(part, {})
    return root
