import os
from math import gcd, isqrt

# Small primes for a cheap trial-division pass (sieve of Eratosthenes).
def _sieve(limit):
    flags = bytearray(b"\x01") * (limit + 1)
    flags[0:2] = b"\x00\x00"
    for i in range(2, isqrt(limit) + 1):
        if flags[i]:
            step = i
            start = i * i
            flags[start:limit + 1:step] = b"\x00" * ((limit - start) // step + 1)
    return [i for i in range(limit + 1) if flags[i]]

SMALL = _sieve(1000)

# Batch trial division: group the small primes into blocks whose product
# stays under 2^62, so one C-level gcd per block replaces dozens of
# Python-level mod operations. Only blocks sharing a factor with n are
# then scanned prime by prime.
_BLOCKS = []
_block = []
_block_prod = 1
for _p in SMALL:
    if _block_prod * _p >= (1 << 62):
        _BLOCKS.append((_block_prod, tuple(_block)))
        _block = []
        _block_prod = 1
    _block.append(_p)
    _block_prod *= _p
if _block:
    _BLOCKS.append((_block_prod, tuple(_block)))

# Deterministic Miller-Rabin bases: the first twelve primes are exact for
# n < 318,665,857,834,031,151,167,461, far beyond the 2^62-1 input cap.
BASES = (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37)


def is_prime(n):
    if n < 2:
        return False
    for p in BASES:
        if n % p == 0:
            return n == p
    d = n - 1
    s = 0
    while d % 2 == 0:
        d //= 2
        s += 1
    for a in BASES:
        x = pow(a, d, n)
        if x == 1 or x == n - 1:
            continue
        for _ in range(s - 1):
            x = (x * x) % n
            if x == n - 1:
                break
        else:
            return False
    return True


def pollard_brent(n):
    """Return a nontrivial factor of composite n (Brent's rho variant)."""
    if n % 2 == 0:
        return 2
    if n % 3 == 0:
        return 3
    y = 2
    c = 1
    m = 128
    g = 1
    r = 1
    q = 1
    while g == 1:
        x = y
        for _ in range(r):
            y = (y * y + c) % n
        k = 0
        while k < r and g == 1:
            ys = y
            for _ in range(min(m, r - k)):
                y = (y * y + c) % n
                q = q * abs(x - y) % n
            g = gcd(q, n)
            k += m
        r <<= 1
    if g == n:
        while True:
            ys = (ys * ys + c) % n
            g = gcd(abs(x - ys), n)
            if g > 1:
                break
    if g == n:
        # Rare degenerate polynomial; retry with a different constant.
        return pollard_brent_retry(n, c + 1)
    return g


def pollard_brent_retry(n, c):
    y = 2
    m = 128
    g = 1
    r = 1
    q = 1
    while g == 1:
        x = y
        for _ in range(r):
            y = (y * y + c) % n
        k = 0
        while k < r and g == 1:
            ys = y
            for _ in range(min(m, r - k)):
                y = (y * y + c) % n
                q = q * abs(x - y) % n
            g = gcd(q, n)
            k += m
        r <<= 1
        if r > (1 << 22):
            return pollard_brent_retry(n, c + 1)
    if g == n:
        while True:
            ys = (ys * ys + c) % n
            g = gcd(abs(x - ys), n)
            if g > 1:
                break
    if g == n:
        return pollard_brent_retry(n, c + 1)
    return g


def factor_into(n, out):
    if n == 1:
        return
    if is_prime(n):
        out.append(n)
        return
    root = isqrt(n)
    if root * root == n:
        factor_into(root, out)
        factor_into(root, out)
        return
    d = pollard_brent(n)
    factor_into(d, out)
    factor_into(n // d, out)


def sigma(x):
    """Sum of all positive divisors of x."""
    result = 1
    n = x
    for prod, primes in _BLOCKS:
        if primes[0] * primes[0] > n:
            break
        if gcd(n, prod) == 1:
            continue
        for p in primes:
            if p * p > n:
                break
            if n % p == 0:
                term = 1
                power = 1
                while n % p == 0:
                    n //= p
                    power *= p
                    term += power
                result *= term
                if n == 1:
                    return result
    if n == 1:
        return result
    factors = []
    factor_into(n, factors)
    factors.sort()
    i = 0
    while i < len(factors):
        p = factors[i]
        term = 1
        power = 1
        while i < len(factors) and factors[i] == p:
            power *= p
            term += power
            i += 1
        result *= term
    return result


def main():
    in_dir = "/input"
    names = os.listdir(in_dir)
    src = None
    for name in names:
        if name.endswith(".in"):
            src = os.path.join(in_dir, name)
            break
    if src is None and names:
        src = os.path.join(in_dir, names[0])
    with open(src, "rb") as fh:
        data = fh.read().split()
    if not data:
        return
    count = int(data[0])
    values = [int(tok) for tok in data[1:1 + count]]
    lines = [str(sigma(v)) for v in values]
    stem = os.path.splitext(os.path.basename(src))[0]
    os.makedirs("/output", exist_ok=True)
    with open(os.path.join("/output", stem + ".out"), "w") as fh:
        fh.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
