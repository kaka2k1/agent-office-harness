"""Leitner-box flashcard scheduler for a study group. Days are plain integers."""

INTERVALS = (1, 2, 4, 8, 16)       # default days until the next review, by box 1..5


class Deck:
    def __init__(self, intervals=INTERVALS, lapse="reset", leech_threshold=None):
        if not intervals or any(not isinstance(i, int) or i < 1 for i in intervals):
            raise ValueError("intervals must be a non-empty sequence of ints >= 1")
        if lapse not in ("reset", "drop"):
            raise ValueError("lapse must be 'reset' or 'drop'")
        if leech_threshold is not None and (not isinstance(leech_threshold, int) or leech_threshold < 1):
            raise ValueError("leech_threshold must be None or an int >= 1")
        self.intervals = tuple(intervals)
        self.lapse = lapse
        self.leech_threshold = leech_threshold
        self._cards = {}            # id -> {"box", "due", "lapses", "suspended"}

    def __len__(self):
        return len(self._cards)

    def add(self, card_id, day=0):
        """A new card starts in box 1 and is due the day it is added."""
        if card_id in self._cards:
            raise ValueError("duplicate card: %s" % card_id)
        self._cards[card_id] = {"box": 1, "due": day, "lapses": 0, "suspended": False}

    def review(self, card_id, correct, day):
        """Record a review on `day`; returns the card's new box. Right: one box up (stays in the top box);
        wrong: back to box 1 (lapse="reset") or one box down (lapse="drop"). The next review is due `day` + the
        interval of the new box."""
        if card_id not in self._cards:
            raise ValueError("unknown card: %s" % card_id)
        card = self._cards[card_id]
        if card["suspended"]:
            raise ValueError("card is suspended: %s" % card_id)
        if correct:
            card["box"] = min(card["box"] + 1, len(self.intervals))
        else:
            card["box"] = 1 if self.lapse == "reset" else max(1, card["box"] - 1)
            card["lapses"] += 1
            if self.leech_threshold is not None and card["lapses"] >= self.leech_threshold:
                card["suspended"] = True
        card["due"] = day + self.intervals[card["box"] - 1]
        return card["box"]

    def due_cards(self, day, limit=None):
        """Ids of the active cards due on or before `day`, ordered by box, then due day, then id; at most `limit`."""
        if limit is not None and limit < 0:
            raise ValueError("limit must be >= 0")
        due = [(c["box"], c["due"], cid) for cid, c in self._cards.items()
               if c["due"] <= day and not c["suspended"]]
        ids = [cid for _, _, cid in sorted(due)]
        return ids if limit is None else ids[:limit]

    def box_counts(self):
        """{box: number of active cards} for every box (zeros included)."""
        counts = {b: 0 for b in range(1, len(self.intervals) + 1)}
        for c in self._cards.values():
            if not c["suspended"]:
                counts[c["box"]] += 1
        return counts

    def mastered(self):
        """Sorted ids of the active cards in the top box."""
        return sorted(cid for cid, c in self._cards.items()
                      if c["box"] == len(self.intervals) and not c["suspended"])

    def leeches(self):
        """Sorted ids of the suspended cards."""
        return sorted(cid for cid, c in self._cards.items() if c["suspended"])

    def unsuspend(self, card_id, day):
        """Bring a suspended card back: box 1, no lapses, due on `day`."""
        card = self._cards.get(card_id)
        if card is None or not card["suspended"]:
            raise ValueError("not a suspended card: %s" % card_id)
        card.update(box=1, due=day, lapses=0, suspended=False)
