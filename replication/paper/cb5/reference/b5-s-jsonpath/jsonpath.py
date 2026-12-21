import re

_KEY = re.compile(r"[A-Za-z0-9_-]+")
_IDX = re.compile(r"\[(-?[0-9]+)\]")
_QKEY = re.compile(r"\[(?:'([^']*)'|\"([^\"]*)\")\]")
_MISSING = object()


def parse_path(path):
    if not isinstance(path, str) or not path:
        raise ValueError("empty path")
    n = len(path)
    i = 0
    segs = []
    if path[0] == "$":
        i = 1
        if i == n:
            return []
        if path[i] not in ".[":
            raise ValueError("bad path")
    elif path[0] == ".":
        raise ValueError("bad path")
    elif path[0] != "[":
        m = _KEY.match(path, 0)
        if not m:
            raise ValueError("bad path")
        segs.append(m.group(0))
        i = m.end()
    while i < n:
        c = path[i]
        if c == ".":
            m = _KEY.match(path, i + 1)
            if not m:
                raise ValueError("bad path")
            segs.append(m.group(0))
        elif c == "[":
            m = _IDX.match(path, i)
            if m:
                segs.append(int(m.group(1)))
            else:
                m = _QKEY.match(path, i)
                if not m:
                    raise ValueError("bad path")
                segs.append(m.group(1) if m.group(1) is not None else m.group(2))
        else:
            raise ValueError("bad path")
        i = m.end()
    if not segs:
        raise ValueError("bad path")
    return segs


def _step(node, seg):
    if isinstance(seg, int):
        if isinstance(node, list) and -len(node) <= seg < len(node):
            return node[seg]
        return _MISSING
    if isinstance(node, dict) and seg in node:
        return node[seg]
    return _MISSING


def get(doc, path, default=None):
    node = doc
    for seg in parse_path(path):
        node = _step(node, seg)
        if node is _MISSING:
            return default
    return node


def set_value(doc, path, value):
    segs = parse_path(path)
    if not segs:
        raise ValueError("cannot replace the root")
    if not isinstance(doc, list if isinstance(segs[0], int) else dict):
        raise TypeError("root container type mismatch")
    node = doc
    for k, seg in enumerate(segs):
        last = k == len(segs) - 1
        if isinstance(seg, int):
            if seg < 0:
                if seg < -len(node):
                    raise IndexError(seg)
                seg += len(node)
            elif seg >= len(node):
                node.extend([None] * (seg + 1 - len(node)))
            if last:
                node[seg] = value
                break
            child = node[seg]
        else:
            if last:
                node[seg] = value
                break
            child = node.get(seg)
        want = list if isinstance(segs[k + 1], int) else dict
        if child is None:
            child = want()
            node[seg] = child
        elif not isinstance(child, want):
            raise TypeError("container type mismatch")
        node = child
    return doc


def delete(doc, path):
    segs = parse_path(path)
    if not segs:
        raise ValueError("cannot delete the root")
    node = doc
    for seg in segs[:-1]:
        node = _step(node, seg)
        if node is _MISSING:
            return False
    seg = segs[-1]
    if isinstance(seg, int):
        if isinstance(node, list) and -len(node) <= seg < len(node):
            del node[seg]
            return True
        return False
    if isinstance(node, dict) and seg in node:
        del node[seg]
        return True
    return False
