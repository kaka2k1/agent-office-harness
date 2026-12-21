"""Reorder point, safety stock and EOQ helpers for a single SKU."""
import math
from fractions import Fraction


def avg_daily(demand):
    if not demand:
        raise ValueError("no demand data")
    return sum(demand) / len(demand)


def safety_stock(max_daily, max_lead, avg_daily_demand, avg_lead):
    """ceil(max_daily*max_lead - avg_daily*avg_lead), never below 0."""
    raw = max_daily * max_lead - avg_daily_demand * avg_lead
    return max(0, math.ceil(raw))


def reorder_point(avg_daily_demand, lead_days, safety=0):
    """ceil(avg_daily * lead_days) + safety."""
    return math.ceil(avg_daily_demand * lead_days) + safety


def eoq(annual_demand, order_cost, holding_cost):
    """Economic order quantity: sqrt(2*D*S/H) rounded to the NEAREST integer (exact .5 -> up)."""
    if annual_demand < 0 or order_cost < 0 or holding_cost <= 0:
        raise ValueError("bad eoq inputs")
    x = Fraction(2 * annual_demand * order_cost, 1) / Fraction(holding_cost)
    n = math.isqrt(int(x // 1))
    if x >= n * n + n + Fraction(1, 4):
        n += 1
    return n


def order_plan(stock_on_hand, on_order, rop, order_qty, max_stock=None):
    """Units to order now. Inventory position = on hand + on order.
    Order only when position <= rop (at exactly the reorder point we DO order).
    If max_stock is given the order is capped so position + order <= max_stock (never negative)."""
    position = stock_on_hand + on_order
    if position > rop:
        return 0
    qty = order_qty
    if max_stock is not None:
        qty = min(qty, max_stock - position)
    return max(0, qty)


def days_of_cover(stock, avg_daily_demand):
    """How many days the stock lasts (float); None if there is no demand."""
    if avg_daily_demand <= 0:
        return None
    return stock / avg_daily_demand


def stockout_day(stock, demand_by_day):
    """1-based index of the first day whose cumulative demand exceeds stock, or None."""
    used = 0
    for i, d in enumerate(demand_by_day, start=1):
        used += d
        if used > stock:
            return i
    return None
