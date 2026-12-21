"""Gift card book: each load of value is a bucket with its own expiry date."""
from datetime import date, timedelta


class InsufficientFunds(ValueError):
    """Raised when a redemption is larger than the usable balance."""


def _day(text):
    return date.fromisoformat(text)


class GiftCardBook:
    def __init__(self):
        self._cards = {}
        self._seq = 0

    def _bucket(self, amount, on, valid_days):
        if amount <= 0:
            raise ValueError("amount must be positive")
        if valid_days < 0:
            raise ValueError("valid_days must be >= 0")
        self._seq += 1
        return [_day(on) + timedelta(days=valid_days), amount, self._seq]

    def issue(self, card_id, amount, issued_on, valid_days=365):
        if card_id in self._cards:
            raise ValueError("card already exists: %s" % card_id)
        self._cards[card_id] = [self._bucket(amount, issued_on, valid_days)]

    def top_up(self, card_id, amount, on, valid_days=365):
        buckets = self._cards[card_id]
        buckets.append(self._bucket(amount, on, valid_days))

    def _live(self, card_id, on):
        today = _day(on)
        return [b for b in self._cards[card_id] if b[1] > 0 and b[0] >= today]

    def balance(self, card_id, on):
        return sum(b[1] for b in self._live(card_id, on))

    def redeem(self, card_id, amount, on):
        if amount <= 0:
            raise ValueError("amount must be positive")
        live = sorted(self._live(card_id, on), key=lambda b: (b[0], b[2]))
        if sum(b[1] for b in live) < amount:
            raise InsufficientFunds("balance too low")
        taken = []
        left = amount
        for b in live:
            if left == 0:
                break
            part = min(b[1], left)
            b[1] -= part
            left -= part
            taken.append((b[0].isoformat(), part))
        return taken

    def expiring(self, on, within_days):
        today = _day(on)
        limit = today + timedelta(days=within_days)
        out = {}
        for card_id, buckets in self._cards.items():
            total = sum(b[1] for b in buckets if b[1] > 0 and today <= b[0] <= limit)
            if total:
                out[card_id] = total
        return out

    def purge_expired(self, on):
        today = _day(on)
        lost = 0
        for buckets in self._cards.values():
            for b in buckets:
                if b[0] < today and b[1] > 0:
                    lost += b[1]
                    b[1] = 0
        return lost
