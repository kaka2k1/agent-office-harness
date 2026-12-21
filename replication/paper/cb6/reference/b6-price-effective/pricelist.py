"""Effective-dated price list with channel-specific overrides (ISO date strings)."""


class PriceList:
    def __init__(self):
        self._entries = {}

    def add(self, sku, price, start, end=None, channel=None):
        if price < 0:
            raise ValueError("price must be >= 0")
        if end is not None and end <= start:
            raise ValueError("end must be after start")
        rows = self._entries.setdefault(sku, [])
        rows.append({"price": price, "start": start, "end": end, "channel": channel, "seq": len(rows)})

    def _applicable(self, sku, day, channel):
        best = None
        for e in self._entries.get(sku, ()):
            if not (e["start"] <= day and (e["end"] is None or day < e["end"])):
                continue
            if e["channel"] is not None and e["channel"] != channel:
                continue
            rank = (e["channel"] is not None, e["seq"])
            if best is None or rank > best[0]:
                best = (rank, e)
        return best[1] if best else None

    def price_on(self, sku, day, channel=None):
        e = self._applicable(sku, day, channel)
        return e["price"] if e else None

    def history(self, sku, channel=None):
        rows = self._entries.get(sku, ())
        points = sorted({e["start"] for e in rows} | {e["end"] for e in rows if e["end"] is not None})
        segs = []
        for i, p in enumerate(points):
            nxt = points[i + 1] if i + 1 < len(points) else None
            price = self.price_on(sku, p, channel)
            if price is None:
                continue
            if segs and segs[-1][1] == p and segs[-1][2] == price:
                segs[-1] = (segs[-1][0], nxt, price)
            else:
                segs.append((p, nxt, price))
        return segs

    def next_change(self, sku, day, channel=None):
        current = self.price_on(sku, day, channel)
        rows = self._entries.get(sku, ())
        points = sorted({e["start"] for e in rows} | {e["end"] for e in rows if e["end"] is not None})
        for p in points:
            if p > day and self.price_on(sku, p, channel) != current:
                return p
        return None
