"""Primes: segmented sieve ranges, primality, neighbours, factorisation, twin primes, Goldbach."""
import math

_SMALL = (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37)


def _int(n):
    if isinstance(n, bool) or not isinstance(n, int):
        raise TypeError("int required")


def _simple_sieve(limit):
    if limit < 2:
        return []
    s = bytearray([1]) * (limit + 1)
    s[0] = s[1] = 0
    for i in range(2, math.isqrt(limit) + 1):
        if s[i]:
            s[i * i::i] = bytearray(len(range(i * i, limit + 1, i)))
    return [i for i in range(limit + 1) if s[i]]


def primes_between(lo, hi):
    _int(lo)
    _int(hi)
    lo = max(lo, 2)
    if hi < lo:
        return []
    base = _simple_sieve(math.isqrt(hi))
    size = hi - lo + 1
    seg = bytearray([1]) * size
    for p in base:
        start = max(p * p, ((lo + p - 1) // p) * p)
        if start > hi:
            continue
        seg[start - lo::p] = bytearray(len(range(start - lo, size, p)))
    return [lo + i for i in range(size) if seg[i]]


def is_prime(n):
    _int(n)
    if n < 2:
        return False
    for p in _SMALL:
        if n % p == 0:
            return n == p
    d, r = n - 1, 0
    while d % 2 == 0:
        d //= 2
        r += 1
    for a in _SMALL:
        x = pow(a, d, n)
        if x in (1, n - 1):
            continue
        for _ in range(r - 1):
            x = x * x % n
            if x == n - 1:
                break
        else:
            return False
    return True


def next_prime(n):
    _int(n)
    c = max(n + 1, 2)
    while not is_prime(c):
        c += 1
    return c


def prev_prime(n):
    _int(n)
    c = n - 1
    while c >= 2:
        if is_prime(c):
            return c
        c -= 1
    return None


def prime_factors(n):
    _int(n)
    if n < 1:
        raise ValueError("n must be >= 1")
    out = {}
    for p in (2, 3):
        while n % p == 0:
            out[p] = out.get(p, 0) + 1
            n //= p
    f = 5
    while f * f <= n:
        for p in (f, f + 2):
            while n % p == 0:
                out[p] = out.get(p, 0) + 1
                n //= p
        f += 6
    if n > 1:
        out[n] = out.get(n, 0) + 1
    return dict(sorted(out.items()))


def twin_primes(lo, hi):
    ps = primes_between(lo, hi)
    s = set(ps)
    return [(p, p + 2) for p in ps if p + 2 in s]


def goldbach(n):
    _int(n)
    if n < 4 or n % 2:
        raise ValueError("n must be even and >= 4")
    for p in primes_between(2, n // 2):
        if is_prime(n - p):
            return (p, n - p)
    raise AssertionError("Goldbach counterexample")


def nth_prime(k):
    _int(k)
    if k < 1:
        raise ValueError("k must be >= 1")
    if k < 6:
        return (2, 3, 5, 7, 11)[k - 1]
    bound = int(k * (math.log(k) + math.log(math.log(k)))) + 10
    return _simple_sieve(bound)[k - 1]
