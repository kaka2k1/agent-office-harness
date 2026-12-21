"""Battery state-of-charge estimation by coulomb counting."""


class Battery:
    def __init__(self, capacity_mah, soc_pct=100.0, charge_eff=1.0):
        if not capacity_mah > 0:
            raise ValueError("capacity_mah must be > 0")
        if not 0 <= soc_pct <= 100:
            raise ValueError("soc_pct must be within 0..100")
        if not 0 < charge_eff <= 1:
            raise ValueError("charge_eff must be within (0, 1]")
        self.capacity_mah = capacity_mah
        self.soc = float(soc_pct)
        self.charge_eff = charge_eff

    def apply(self, current_ma, seconds):
        if seconds < 0:
            raise ValueError("seconds must be >= 0")
        mah = current_ma * seconds / 3600.0
        if mah > 0:
            self.soc -= mah / self.capacity_mah * 100.0
        elif mah < 0:
            self.soc += (-mah) * self.charge_eff / self.capacity_mah * 100.0
        self.soc = min(100.0, max(0.0, self.soc))
        return self.soc

    def remaining_hours(self, load_ma):
        if load_ma <= 0:
            return None
        return self.soc / 100.0 * self.capacity_mah / load_ma

    def time_to_full_hours(self, charge_ma):
        if charge_ma <= 0:
            return None
        return (100.0 - self.soc) / 100.0 * self.capacity_mah / (charge_ma * self.charge_eff)

    def replay(self, samples):
        samples = list(samples)
        for prev, cur in zip(samples, samples[1:]):
            if cur[0] < prev[0]:
                raise ValueError("timestamps must be non-decreasing")
        if not samples:
            return []
        trace = [self.soc]
        for i in range(1, len(samples)):
            t0, current = samples[i - 1]
            self.apply(current, samples[i][0] - t0)
            trace.append(self.soc)
        return trace
