"""Trie-based autocomplete with weights."""


class Autocomplete:
    def __init__(self):
        self._root = {}      # char -> node dict; node["$"] = weight marks a word end
        self._count = 0

    @staticmethod
    def _norm(word):
        if not isinstance(word, str) or word == "":
            raise ValueError("word must be a non-empty str")
        return word.lower()

    def add(self, word, weight=1):
        w = self._norm(word)
        if isinstance(weight, bool) or not isinstance(weight, int) or weight < 1:
            raise ValueError("weight must be an int >= 1")
        node = self._root
        for ch in w:
            node = node.setdefault(ch, {})
        if "$" in node:
            node["$"] += weight
        else:
            node["$"] = weight
            self._count += 1

    def _find(self, s):
        node = self._root
        for ch in s:
            node = node.get(ch)
            if node is None:
                return None
        return node

    def weight(self, word):
        node = self._find(self._norm(word))
        if node is None or "$" not in node:
            raise KeyError(word)
        return node["$"]

    def __contains__(self, word):
        if not isinstance(word, str) or word == "":
            return False
        node = self._find(word.lower())
        return node is not None and "$" in node

    def __len__(self):
        return self._count

    def remove(self, word):
        w = self._norm(word)
        path = [self._root]
        for ch in w:
            nxt = path[-1].get(ch)
            if nxt is None:
                return False
            path.append(nxt)
        if "$" not in path[-1]:
            return False
        del path[-1]["$"]
        self._count -= 1
        for i in range(len(w), 0, -1):
            if path[i]:
                break
            del path[i - 1][w[i - 1]]
        return True

    def record_selection(self, word):
        node = self._find(self._norm(word))
        if node is None or "$" not in node:
            raise KeyError(word)
        node["$"] += 1

    def _words_under(self, prefix):
        node = self._find(prefix)
        out = []
        if node is None:
            return out
        stack = [(node, prefix)]
        while stack:
            n, s = stack.pop()
            for ch, child in n.items():
                if ch == "$":
                    out.append((s, child))
                else:
                    stack.append((child, s + ch))
        return out

    def suggest(self, prefix, k=5):
        if not isinstance(prefix, str):
            raise ValueError("prefix must be a str")
        if isinstance(k, bool) or not isinstance(k, int) or k < 0:
            raise ValueError("k must be an int >= 0")
        items = self._words_under(prefix.lower())
        items.sort(key=lambda it: (-it[1], it[0]))
        return [w for w, _ in items[:k]]

    def common_prefix(self, prefix):
        if not isinstance(prefix, str):
            raise ValueError("prefix must be a str")
        p = prefix.lower()
        node = self._find(p)
        if node is None:
            return None
        s = p
        while True:
            keys = [c for c in node if c != "$"]
            if "$" in node or len(keys) != 1:
                break
            s += keys[0]
            node = node[keys[0]]
        # node has no words at all only if trie is empty at root
        if not self._words_under(p):
            return None
        return s
