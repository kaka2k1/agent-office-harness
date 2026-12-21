"""Limit order book with price-time priority."""


class OrderBook:
    def __init__(self):
        self._bids = {}    # price -> [[order_id, qty], ...] oldest first
        self._asks = {}
        self._where = {}   # resting order_id -> (side, price)

    def _validate(self, order_id, side, price, qty):
        if side not in ("buy", "sell"):
            raise ValueError("bad side %r" % (side,))
        if not isinstance(qty, int) or qty <= 0:
            raise ValueError("qty must be a positive int")
        if price is not None and (not isinstance(price, int) or price <= 0):
            raise ValueError("price must be a positive int or None (market)")
        if order_id in self._where:
            raise ValueError("duplicate order id %r" % (order_id,))

    def submit(self, order_id, side, price, qty):
        """Match against the opposite side, rest any remainder of a limit order. Returns the trades."""
        self._validate(order_id, side, price, qty)
        trades = []
        opp = self._asks if side == "buy" else self._bids
        while qty > 0 and opp:
            best = min(opp) if side == "buy" else max(opp)
            if price is not None:
                if (side == "buy" and best > price) or (side == "sell" and best < price):
                    break
            queue = opp[best]
            while qty > 0 and queue:
                rest_id, rest_qty = queue[0]
                fill = min(qty, rest_qty)
                buy_id, sell_id = (order_id, rest_id) if side == "buy" else (rest_id, order_id)
                trades.append({"buy_id": buy_id, "sell_id": sell_id, "price": best, "qty": fill})
                qty -= fill
                if fill == rest_qty:
                    queue.pop(0)
                    del self._where[rest_id]
                else:
                    queue[0][1] -= fill
            if not queue:
                del opp[best]
        if qty > 0 and price is not None:
            own = self._bids if side == "buy" else self._asks
            own.setdefault(price, []).append([order_id, qty])
            self._where[order_id] = (side, price)
        return trades

    def cancel(self, order_id):
        """Remove a resting order. True if it was resting, False otherwise."""
        if order_id not in self._where:
            return False
        side, price = self._where.pop(order_id)
        book = self._bids if side == "buy" else self._asks
        book[price] = [o for o in book[price] if o[0] != order_id]
        if not book[price]:
            del book[price]
        return True

    def best_bid(self):
        return max(self._bids) if self._bids else None

    def best_ask(self):
        return min(self._asks) if self._asks else None

    def depth(self, side):
        """[(price, total_qty)] best price first: bids descending, asks ascending."""
        if side not in ("buy", "sell"):
            raise ValueError("bad side %r" % (side,))
        book = self._bids if side == "buy" else self._asks
        return [(p, sum(q for _, q in book[p])) for p in sorted(book, reverse=(side == "buy"))]
