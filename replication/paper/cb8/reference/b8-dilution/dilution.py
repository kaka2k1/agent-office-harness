def _pos(*vals):
    for v in vals:
        if not v > 0:
            raise ValueError("value must be > 0")


def dilute_volume(c_stock, c_target, v_final):
    _pos(c_stock, c_target, v_final)
    if c_target > c_stock:
        raise ValueError("target is more concentrated than stock")
    v_stock = c_target * v_final / c_stock
    return round(v_stock, 6), round(v_final - v_stock, 6)


def serial_plan(c0, factor, steps, tube_volume):
    _pos(c0, tube_volume)
    if not factor > 1:
        raise ValueError("factor must be > 1")
    if not isinstance(steps, int) or steps < 1:
        raise ValueError("steps must be an int >= 1")
    transfer = tube_volume / factor
    plan = []
    for k in range(1, steps + 1):
        plan.append({
            "step": k,
            "conc": round(c0 / factor ** k, 6),
            "transfer": round(transfer, 6),
            "diluent": round(tube_volume - transfer, 6),
        })
    return plan


def stock_needed(plan):
    if not plan:
        raise ValueError("empty plan")
    return plan[0]["transfer"]


def tube_prep(plan):
    out = []
    for i, row in enumerate(plan):
        volume = row["transfer"] + row["diluent"]
        if i < len(plan) - 1:
            volume += plan[i + 1]["transfer"]
        out.append(round(volume, 6))
    return out


def steps_to_reach(c0, target, factor):
    _pos(c0, target)
    if not factor > 1:
        raise ValueError("factor must be > 1")
    k = 0
    c = c0
    while c > target:
        c = c / factor
        k += 1
    return k


def mix_two(c1, v1, c2, v2):
    if c1 < 0 or c2 < 0 or v1 < 0 or v2 < 0 or v1 + v2 <= 0:
        raise ValueError("invalid mixture")
    return round((c1 * v1 + c2 * v2) / (v1 + v2), 6)


def ppm_to_molar(ppm, molar_mass):
    if ppm < 0 or not molar_mass > 0:
        raise ValueError("invalid input")
    return round(ppm / 1000.0 / molar_mass, 9)


def molar_to_ppm(molarity, molar_mass):
    if molarity < 0 or not molar_mass > 0:
        raise ValueError("invalid input")
    return round(molarity * molar_mass * 1000.0, 6)
