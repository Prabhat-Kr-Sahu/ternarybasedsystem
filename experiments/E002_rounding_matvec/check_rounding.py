"""E002. Integer-valued probes of finite floating-point precision, no underflow."""
from struct import pack, unpack


def fp32(n):
    # All exact intermediate integers here fit in the 53 bits of Python float.
    assert abs(n) < 2**53
    return int(unpack("f", pack("f", n))[0])


def ternary(n):
    """Round integer n to a balanced 16-trit coefficient and 4-trit exponent.

    Value = coefficient * 3**(exponent - 15). For integer inputs the finest
    needed spacing is one. Odd step sizes preclude ties on this input subset.
    """
    step = 1
    for exponent in range(15, 41):
        c = (abs(n) + step // 2) // step
        if c <= (3**16 - 1) // 2:
            return (-c if n < 0 else c) * step
        step *= 3
    raise OverflowError(n)


def dot(w, x, rnd):
    acc = 0
    for a, b in zip(w, x, strict=True):
        acc = rnd(acc + rnd(a * b))
    return acc


def check():
    a = 48_000_000
    x = (a, 1, a)
    high, low = (1, 0, -1), (0, 1, 0)
    w = tuple(3 * h + l for h, l in zip(high, low))
    assert ternary(21_523_360) == 21_523_360
    assert ternary(21_523_361) == 21_523_362
    assert ternary(-21_523_361) == -21_523_362
    assert fp32(2**24 + 1) == 2**24
    for rnd in (fp32, ternary, int):
        assert all(rnd(n) == n for n in (a, 3 * a, -a, -3 * a, 1))
        left = rnd(rnd(a - a) + 1)
        right = rnd(a + rnd(-a + 1))
        direct = dot(w, x, rnd)
        split = rnd(rnd(3 * dot(high, x, rnd)) + dot(low, x, rnd))
        assert (left, right, direct, split) == (
            (1, 1, 1, 1) if rnd is int else (1, 0, 0, 1)
        )
        print(rnd.__name__, "left/right", left, right, "direct/split", direct, split)


if __name__ == "__main__":
    check()
