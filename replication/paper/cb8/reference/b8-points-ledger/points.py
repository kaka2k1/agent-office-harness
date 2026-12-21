"""So diem tich luy khach hang than thiet: tich diem, het han theo lo, doi diem."""
import calendar
from datetime import date

CATEGORY_PCT = {"standard": 100, "premium": 200}


def _d(text):
    return date.fromisoformat(text)


def add_months(d, months):
    """Cong thang, ngay bi kep ve cuoi thang neu thang dich ngan hon."""
    index = d.month - 1 + months
    year = d.year + index // 12
    month = index % 12 + 1
    return date(year, month, min(d.day, calendar.monthrange(year, month)[1]))


class PointsLedger:
    def __init__(self, expiry_months=12):
        if expiry_months < 1:
            raise ValueError("expiry_months must be >= 1")
        self.expiry_months = expiry_months
        self.lots = []
        self._next_id = 1
        self._last = None

    def _check_day(self, day):
        d = _d(day)
        if self._last is not None and d < self._last:
            raise ValueError("date goes backwards")
        return d

    @staticmethod
    def _valid(lot, d):
        return lot["left"] > 0 and d < lot["expires"]

    def earn(self, day, amount_cents, category="standard"):
        """1 diem / 100 xu, nhan he so hang muc roi moi lam tron xuong. Tra ve (lot_id, diem)."""
        if amount_cents < 0:
            raise ValueError("negative amount")
        if category not in CATEGORY_PCT:
            raise ValueError("unknown category")
        d = self._check_day(day)
        self._last = d
        points = amount_cents * CATEGORY_PCT[category] // 10000
        if points == 0:
            return None, 0
        lot = {"id": self._next_id, "earned": d, "expires": add_months(d, self.expiry_months),
               "points": points, "left": points}
        self._next_id += 1
        self.lots.append(lot)
        return lot["id"], points

    def balance(self, day):
        d = self._check_day(day)
        return sum(l["left"] for l in self.lots if self._valid(l, d))

    def lapsed(self, day):
        """Tong diem con lai da het han (expires <= day)."""
        d = self._check_day(day)
        return sum(l["left"] for l in self.lots if l["left"] > 0 and l["expires"] <= d)

    def redeem(self, day, points):
        """Tru diem tu lo het han som nhat (cung ngay het han: lo cu hon truoc). Tra ve [(lot_id, da_tru)]."""
        if points < 1:
            raise ValueError("points must be >= 1")
        d = self._check_day(day)
        usable = sorted((l for l in self.lots if self._valid(l, d)), key=lambda l: (l["expires"], l["id"]))
        if sum(l["left"] for l in usable) < points:
            raise ValueError("insufficient points")
        self._last = d
        remaining = points
        taken = []
        for lot in usable:
            if remaining == 0:
                break
            use = min(lot["left"], remaining)
            lot["left"] -= use
            remaining -= use
            taken.append((lot["id"], use))
        return taken

    def expiring(self, day, within_days):
        """[(ngay_het_han_iso, diem)] cho cac lo het han trong (day, day + within_days]."""
        if within_days < 0:
            raise ValueError("within_days must be >= 0")
        d = self._check_day(day)
        by_date = {}
        for l in self.lots:
            if l["left"] > 0 and d < l["expires"] and (l["expires"] - d).days <= within_days:
                key = l["expires"].isoformat()
                by_date[key] = by_date.get(key, 0) + l["left"]
        return sorted(by_date.items())

    def summary(self, day):
        soon = self.expiring(day, 30)
        return {"balance": self.balance(day),
                "expiring_30": sum(p for _, p in soon),
                "next_expiry": soon[0][0] if soon else None}
