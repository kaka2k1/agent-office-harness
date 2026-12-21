import re


def tokenize(text):
    return re.findall(r"[a-z0-9]+", text.lower())


class Index:
    def __init__(self):
        self._docs = {}  # doc_id -> token list

    def add(self, doc_id, text):
        if not isinstance(doc_id, str) or not doc_id:
            raise ValueError("bad doc id")
        if not isinstance(text, str):
            raise ValueError("text must be str")
        self._docs[doc_id] = tokenize(text)

    def remove(self, doc_id):
        if doc_id not in self._docs:
            raise KeyError(doc_id)
        del self._docs[doc_id]

    def count(self):
        return len(self._docs)

    def df(self, term):
        toks = tokenize(term)
        if len(toks) != 1:
            raise ValueError("df needs exactly one token")
        return sum(1 for t in self._docs.values() if toks[0] in t)

    @staticmethod
    def _has_phrase(tokens, phrase):
        n = len(phrase)
        if n == 1:
            return phrase[0] in tokens
        return any(tokens[i:i + n] == phrase for i in range(len(tokens) - n + 1))

    def _parse(self, query):
        if not isinstance(query, str):
            raise ValueError("query must be str")
        if query.count('"') % 2:
            raise ValueError("unbalanced quote")
        words = re.findall(r'-?"[^"]*"|\S+', query)
        if not words:
            raise ValueError("empty query")
        groups = [[]]
        for w in words:
            if w == "OR":
                groups.append([])
                continue
            neg = w.startswith("-")
            body = w[1:] if neg else w
            if body.startswith('"'):
                body = body[1:-1]
            toks = tokenize(body)
            if not toks:
                raise ValueError("term without tokens: %r" % w)
            groups[-1].append((neg, toks))
        if any(not g for g in groups):
            raise ValueError("empty OR branch")
        return groups

    def search(self, query):
        groups = self._parse(query)
        result = set()
        for g in groups:
            for doc_id, tokens in self._docs.items():
                if doc_id in result:
                    continue
                ok = True
                for neg, phrase in g:
                    if self._has_phrase(tokens, phrase) == neg:
                        ok = False
                        break
                if ok:
                    result.add(doc_id)
        return sorted(result)
