"""E002. Windows x64, AVX2, MinGW g++, NumPy and threadpoolctl."""
from random import Random
from statistics import median
from time import perf_counter_ns

import numpy as np
from threadpoolctl import threadpool_info, threadpool_limits

from experiments.shared.kernel import compiled_kernel
from .check_rounding import check


def measure(kernel, rows):
    rng = np.random.default_rng(20261231)
    w = rng.integers(-4, 5, (rows, 4096), dtype=np.int8)
    x = rng.integers(-40, 41, 4096, dtype=np.int8)
    h = (w + 1) // 3
    l = w - 3 * h
    assert np.max(np.abs(l)) == 1 and np.max(np.abs(h)) == 1
    ref = w.astype(np.int64) @ x.astype(np.int64)
    wf, xf = w.astype(np.float32), x.astype(np.float32)
    yf = np.empty(rows, np.float32)
    yi = np.empty(rows, np.int32)
    args = (x.ctypes.data, yi.ctypes.data)
    wp, hp, lp = w.ctypes.data, h.ctypes.data, l.ctypes.data
    cases = {
        "fp32": (lambda: np.dot(wf, xf, out=yf), yf),
        "folded_i8": (lambda: kernel(rows, wp, None, *args), yi),
        "split_i8": (lambda: kernel(rows, hp, lp, *args), yi),
    }
    for fn, y in cases.values():
        for _ in range(5):
            fn()
        np.testing.assert_array_equal(y, ref)
    print(rows, "rows, exact matches for all methods")
    samples = {k: [] for k in cases}
    order = list(cases)
    shuffler = Random(20261231)
    reps = 16 if rows == 256 else 4
    for _ in range(21):
        shuffler.shuffle(order)
        for name in order:
            fn, y = cases[name]
            start = perf_counter_ns()
            for _ in range(reps):
                fn()
            samples[name].append((perf_counter_ns() - start) / (1000 * reps))
    for name, times in samples.items():
        print(name, "median_us", round(median(times), 2), "samples_us", *times)


if __name__ == "__main__":
    check()
    with threadpool_limits(limits=1, user_api="blas"), compiled_kernel() as kernel:
        print(np.__version__, [(b["internal_api"], b["version"], b["num_threads"])
                               for b in threadpool_info()])
        for size in (256, 4096):
            measure(kernel, size)
