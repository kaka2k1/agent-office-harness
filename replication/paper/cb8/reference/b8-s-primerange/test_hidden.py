import pytest

from primerange import goldbach, is_prime, next_prime, nth_prime, prev_prime, prime_factors, primes_between, twin_primes


def slow_is_prime(n):
    if n < 2:
        return False
    i = 2
    while i * i <= n:
        if n % i == 0:
            return False
        i += 1
    return True


def test_primes_between_inclusive_bounds():
    assert primes_between(2, 30) == [2, 3, 5, 7, 11, 13, 17, 19, 23, 29]
    assert primes_between(11, 13) == [11, 13]
    assert primes_between(14, 16) == []
    assert primes_between(7, 7) == [7] and primes_between(8, 8) == []
    assert primes_between(90, 100) == [97]


def test_primes_between_low_bound_below_two_and_empty_ranges():
    assert primes_between(-50, 10) == [2, 3, 5, 7]
    assert primes_between(0, 2) == [2]
    assert primes_between(1, 1) == [] and primes_between(0, 1) == [] and primes_between(-5, -1) == []
    assert primes_between(10, 5) == [] and primes_between(100, 99) == []


def test_primes_between_matches_trial_division_on_odd_windows():
    for lo, hi in [(1, 500), (997, 1009), (4000, 4200), (65500, 65600), (10 ** 6 - 50, 10 ** 6 + 50)]:
        assert primes_between(lo, hi) == [n for n in range(lo, hi + 1) if slow_is_prime(n)]


def test_primes_between_large_values_narrow_window():
    got = primes_between(10 ** 12, 10 ** 12 + 200)
    assert got[:4] == [1000000000039, 1000000000061, 1000000000063, 1000000000091]
    assert got == [n for n in range(10 ** 12, 10 ** 12 + 201) if slow_is_prime(n)]
    assert len(primes_between(1, 100000)) == 9592


def test_is_prime():
    assert [n for n in range(-5, 60) if is_prime(n)] == [2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53, 59]
    assert is_prime(2 ** 61 - 1) and is_prime(1000000007) and is_prime(999999999989)
    for composite in (561, 1105, 1729, 3215031751, 2 ** 61 + 1, 1000000007 * 998244353, 25326001, 3825123056546413051):
        assert not is_prime(composite)
    assert is_prime(2 ** 89 - 1)


def test_next_and_prev_are_strict():
    assert next_prime(7) == 11 and next_prime(8) == 11 and next_prime(2) == 3
    assert next_prime(1) == 2 and next_prime(0) == 2 and next_prime(-100) == 2
    assert next_prime(10 ** 12) == 1000000000039
    assert prev_prime(7) == 5 and prev_prime(8) == 7 and prev_prime(3) == 2
    assert prev_prime(2) is None and prev_prime(1) is None and prev_prime(-5) is None
    assert prev_prime(10 ** 12) == 999999999989


def test_prime_factors():
    assert prime_factors(1) == {}
    assert prime_factors(2) == {2: 1}
    assert prime_factors(360) == {2: 3, 3: 2, 5: 1}
    assert list(prime_factors(360)) == [2, 3, 5]
    assert prime_factors(97) == {97: 1}
    assert prime_factors(600851475143) == {71: 1, 839: 1, 1471: 1, 6857: 1}
    assert prime_factors(2 ** 40) == {2: 40}
    assert prime_factors(999999999989) == {999999999989: 1}
    assert prime_factors(49 * 25 * 8) == {2: 3, 5: 2, 7: 2}


def test_prime_factors_product_property():
    for n in (12, 100, 1001, 65536, 123456, 999999, 1234567890):
        f = prime_factors(n)
        prod = 1
        for p, e in f.items():
            assert slow_is_prime(p) and e >= 1
            prod *= p ** e
        assert prod == n
        assert list(f) == sorted(f)


def test_twin_primes_both_members_inside_range():
    assert twin_primes(1, 50) == [(3, 5), (5, 7), (11, 13), (17, 19), (29, 31), (41, 43)]
    assert twin_primes(3, 5) == [(3, 5)]
    assert twin_primes(4, 5) == []              # 3 is outside the range
    assert twin_primes(3, 6) == [(3, 5)]
    assert twin_primes(12, 14) == []            # 11 outside
    assert twin_primes(11, 13) == [(11, 13)]
    assert twin_primes(-10, 2) == []
    assert twin_primes(20, 10) == []
    assert twin_primes(10 ** 12, 10 ** 12 + 100) == [(1000000000061, 1000000000063)]


def test_goldbach_smallest_first_prime():
    assert goldbach(4) == (2, 2)
    assert goldbach(6) == (3, 3)
    assert goldbach(10) == (3, 7)
    assert goldbach(100) == (3, 97)
    assert goldbach(98) == (19, 79)
    assert goldbach(1000) == (3, 997)
    assert goldbach(1000000) == (17, 999983)
    for bad in (2, 0, -4, 7, 9, 5):
        with pytest.raises(ValueError):
            goldbach(bad)


def test_nth_prime():
    assert [nth_prime(k) for k in range(1, 11)] == [2, 3, 5, 7, 11, 13, 17, 19, 23, 29]
    assert nth_prime(25) == 97 and nth_prime(100) == 541 and nth_prime(1000) == 7919
    assert nth_prime(10001) == 104743 and nth_prime(100000) == 1299709
    with pytest.raises(ValueError):
        nth_prime(0)
    with pytest.raises(ValueError):
        nth_prime(-3)


def test_type_and_domain_errors():
    for fn in (is_prime, next_prime, prev_prime, prime_factors, nth_prime, goldbach):
        for bad in (2.0, "7", None, True):
            with pytest.raises(TypeError):
                fn(bad)
    for bad in ((1.5, 10), (1, "10"), (None, 3), (True, 5)):
        with pytest.raises(TypeError):
            primes_between(*bad)
        with pytest.raises(TypeError):
            twin_primes(*bad)
    for n in (0, -1, -12):
        with pytest.raises(ValueError):
            prime_factors(n)
