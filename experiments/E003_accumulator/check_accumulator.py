"""E003. Directly test the E002 AVX2 kernels. Run on Windows x64 with AVX2."""
import numpy as np

from experiments.shared.kernel import compiled_kernel

K = 4096


def verify(kernel, weights, x):
    w = np.ascontiguousarray(weights, dtype=np.int8)
    x = np.ascontiguousarray(x, dtype=np.int8)
    assert w.ndim == 2 and w.shape[1] == K and x.shape == (K,)
    assert -4 <= w.min() and w.max() <= 4 and -40 <= x.min() and x.max() <= 40
    h = (w + 1) // 3
    l = w - 3 * h
    assert np.max(np.abs(h)) <= 1 and np.max(np.abs(l)) <= 1
    expected = w.astype(np.int64) @ x.astype(np.int64)
    for primary, secondary in ((w, None), (h, l)):
        out = np.full(len(w), -999999, dtype=np.int32)
        kernel(len(w), primary.ctypes.data, None if secondary is None else secondary.ctypes.data,
               x.ctypes.data, out.ctypes.data)
        np.testing.assert_array_equal(out, expected)
    return expected


def run(kernel):
    # Every scalar input pair repeated across the whole row, including ±655360.
    codes = np.arange(-4, 5, dtype=np.int8)
    w = np.repeat(codes[:, None], K, axis=1)
    for v in range(-40, 41):
        y = verify(kernel, w, np.full(K, v))
        np.testing.assert_array_equal(y, codes.astype(np.int64) * v * K)
    count = 81 * len(codes)
    print("Uniform rows:", count, "including -655360 and +655360")

    # Hit the last representable sum and first rejected sum on each side.
    targets = [265720, 265721, -265720, -265721, 524287, 524288, -524288, -524289]
    x = np.full(K, 40, dtype=np.int8)
    x[-3:] = [10, 3, 1]
    w = np.zeros((len(targets), K), dtype=np.int8)
    for row, target in zip(w, targets):
        q, r = divmod(abs(target), 160)
        row[:q] = 4
        row[q], r = divmod(r, 40)
        row[-3], r = divmod(r, 10)
        row[-2], row[-1] = divmod(r, 3)
        if target < 0:
            row *= -1
    y = verify(kernel, w, x)
    np.testing.assert_array_equal(y, targets)
    for value in y:
        print(int(value), "fits 20-bit signed:", bool(-2**19 <= value < 2**19),
              "fits 12 trits:", bool(abs(value) <= (3**12 - 1) // 2))
    count += len(y)

    # Isolate every byte position at the start and end of the vector.
    x[:] = 40
    w = np.zeros((64, K), dtype=np.int8)
    w[np.arange(64), np.r_[0:32, K-32:K]] = 4
    y = verify(kernel, w, x)
    np.testing.assert_array_equal(y, np.full(64, 160))
    count += len(y)
    print("Single nonzero positions:", len(y))

    # Alternating pairs through to opposing half-rows. Large intermediate
    # magnitudes can occur even when the exact final answer is zero.
    indexes = np.arange(K)
    w = np.array([np.where((indexes // (2**i)) % 2, -4, 4) for i in range(12)])
    y = verify(kernel, w, x)
    np.testing.assert_array_equal(y, np.zeros(12, dtype=np.int64))
    count += len(y)
    print("Cancellation rows:", len(y))
    print("PASS:", count, "dot products per layout,", 2 * count, "kernel outputs checked")


if __name__ == "__main__":
    with compiled_kernel() as fn:
        run(fn)
