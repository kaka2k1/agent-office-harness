import pytest

from commission import commission, next_tier_gap, rep_commissions, validate_tiers

TIERS = [(0, 500), (100000, 800), (300000, 1200)]  # 5% / 8% / 12% (basis points), amounts in cents


def test_marginal_within_first_tier():
    assert commission(50000, TIERS) == 2500
    assert commission(100000, TIERS) == 5000


def test_marginal_spans_tiers():
    # 100000*5% + 50000*8% = 5000 + 4000
    assert commission(150000, TIERS) == 9000
    # 5000 + 200000*8% + 100000*12% = 5000 + 16000 + 12000
    assert commission(400000, TIERS) == 33000


def test_retro_uses_rate_of_highest_reached_tier_for_everything():
    assert commission(50000, TIERS, mode="retro") == 2500
    assert commission(150000, TIERS, mode="retro") == 12000
    assert commission(400000, TIERS, mode="retro") == 48000


def test_retro_threshold_is_inclusive():
    assert commission(100000, TIERS, mode="retro") == 8000
    assert commission(99999, TIERS, mode="retro") == 5000   # 4999.95 -> 5000
    assert commission(300000, TIERS, mode="retro") == 36000
    # while marginal is continuous at the threshold
    assert commission(100000, TIERS, mode="marginal") == 5000


def test_zero_and_negative_amount_give_zero():
    for mode in ("marginal", "retro"):
        assert commission(0, TIERS, mode) == 0
        assert commission(-5000, TIERS, mode) == 0


def test_rounding_half_up_once_at_the_end():
    one = [(0, 5000)]  # 50%
    assert commission(1, one) == 1          # 0.5 -> 1
    assert commission(3, one) == 2          # 1.5 -> 2
    assert commission(5, one) == 3          # 2.5 -> 3
    assert commission(1, [(0, 4999)]) == 0  # 0.4999 -> 0
    assert commission(1, one, mode="retro") == 1


def test_marginal_rounds_the_sum_not_each_slice():
    # slices: 1*50% (0.5) + 1*50% (0.5) = 1.0 exactly; per-slice half-up rounding would give 2
    tiers = [(0, 5000), (1, 5000)]
    assert commission(2, tiers) == 1
    # 3 slices of 0.3333.. each: total exactly 1
    tiers = [(0, 3333), (1, 3333), (2, 3334)]
    assert commission(3, tiers) == 1


def test_single_tier_flat_rate():
    assert commission(123456, [(0, 250)]) == 3086   # 3086.4 -> 3086
    assert commission(123456, [(0, 250)], mode="retro") == 3086


def test_unknown_mode():
    with pytest.raises(ValueError):
        commission(100, TIERS, mode="cliff")


@pytest.mark.parametrize("tiers", [
    [], [(100, 500)], [(0, 500), (0, 600)], [(0, 500), (200, 600), (100, 700)], [(0, -1)], [(0, 500), (10, -5)],
])
def test_validate_tiers_rejects(tiers):
    with pytest.raises(ValueError):
        validate_tiers(tiers)
    with pytest.raises(ValueError):
        commission(1000, tiers)


def test_validate_tiers_accepts_zero_rate_tier():
    validate_tiers([(0, 0), (1000, 500)])
    assert commission(2000, [(0, 0), (1000, 500)]) == 50


def test_rep_commissions_nets_refunds_per_rep_before_applying_tiers():
    sales = [("bao", 120000), ("an", 80000), ("bao", -30000), ("an", 40000), ("bao", 60000)]
    # bao nets 150000 -> 9000 ; an nets 120000 -> 5000 + 20000*8% = 6600
    got = rep_commissions(sales, TIERS)
    assert got == {"an": 6600, "bao": 9000}
    assert list(got) == ["an", "bao"]


def test_rep_commissions_negative_net_is_zero_and_rep_is_listed():
    got = rep_commissions([("c", 1000), ("c", -5000), ("d", 200000)], TIERS)
    assert got == {"c": 0, "d": 5000 + 8000}
    assert rep_commissions([], TIERS) == {}


def test_rep_commissions_retro_mode():
    got = rep_commissions([("a", 100000), ("b", 99999), ("a", 0)], TIERS, mode="retro")
    assert got == {"a": 8000, "b": 5000}


def test_next_tier_gap():
    assert next_tier_gap(0, TIERS) == 100000
    assert next_tier_gap(99999, TIERS) == 1
    # sitting exactly on a threshold -> the next threshold above is the target
    assert next_tier_gap(100000, TIERS) == 200000
    assert next_tier_gap(299999, TIERS) == 1
    assert next_tier_gap(300000, TIERS) is None
    assert next_tier_gap(10**9, TIERS) is None
