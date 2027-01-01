# E002 — Does regrouping preserve results, and when does it save time?

[Checklist](../../README.md) · [H1 and H2](../../research/ternary-economics.md#h1) · [Raw observations](results.txt)

**Status** — Exploratory CPU test, 2026-12-31, starting revision d962b8a with local research notes. Two separate experiments. No model training.

## 1. Rounding before performance

The [integer proof](../../proofs/TritPlanes.lean) assumes exact sums. Test whether it survives rounding after every addition and multiplication. One counterexample suffices to disprove unconditional equality.

Use A = 48,000,000. FP32 has spacing 4 here. The candidate ternary float represents c × 3^(e − 15) with a signed balanced 16-trit coefficient and a 4-trit exponent. At A its spacing is 3. Both can represent A and 3A exactly. Round to nearest, with FP32 ties to even. There are no ternary ties for the integer inputs in this probe. The [script](check_rounding.py) handles this integer subset only.

| Calculation | Exact | FP32 | Candidate ternary float |
| --- | ---: | ---: | ---: |
| (A − A) + 1 | 1 | 1 | 1 |
| A + (−A + 1) | 1 | 0 | 0 |
| Direct dot product (3A + 1) − 3A | 1 | 0 | 0 |
| Separate planes 3 × (A − A) + 1 | 1 | 1 | 1 |

The dot product uses weights [3, 1, −3] and input [A, 1, A]. The two trit planes put the large cancelling terms in one accumulator and the unit in another. Here regrouping helps. It gives no universal ordering of error. Fused operations and parallel reductions can have different rounding points. See [NVIDIA on IEEE arithmetic](https://docs.nvidia.com/cuda/floating-point/index.html).

## 2. Fixed-weight projection

Compare three precomputed forms of the same integer matrix and vector. Every output must match an int64 reference before timing. Weights are sampled uniformly from −4 through 4 (two trits), inputs from −40 through 40 (four trits), scale one. Any partial sum is bounded by 4096 × 4 × 40 = 655,360, within exact FP32 integer precision. The [AVX2 code](../shared/trit_matvec.cpp) documents narrower lane bounds. No saturation or overflow is needed.

| One CPU thread, median µs per vector | Weight bytes per entry | 256 × 4096 | 4096 × 4096 |
| --- | ---: | ---: | ---: |
| FP32 OpenBLAS | 4 | 58.02 | 2205.00 |
| One signed byte per combined code | 1 | 23.13 | 861.35 |
| Two signed bytes, one per trit plane | 2 | 26.68 | 1088.38 |

All 4,352 outputs per method matched. Both integer paths use signed byte activations. The separate planes select signs with AVX2 and use vector multiply-add instructions with unit coefficients for summation. The combined path uses integer products. These times include the Python dispatch for each call. They exclude encoding, scaling, packing, gradient computation and weight changes. The working sets and libraries differ. A smaller working set can improve cache use and reduce traffic.

**Interpretation** — Both integer paths beat this FP32 implementation in this run. Combining the trits was faster than separate planes. This leaves the benefit specific to radix three unresolved. The candidate ternary floating point in part 1 was never timed. No result here predicts GPU throughput or training speed.

## Reproduction

Windows x64, Ryzen 7 6800H, Python 3.12.7, NumPy 2.0.2, OpenBLAS 0.3.27 single thread via threadpoolctl, MinGW g++ 15.2.0 with AVX2 and -O3. Seed 20261231. Five warmups per method, then 21 shuffled rounds. Each timed sample averages 16 calls for 256 rows or four calls for 4096 rows. The [runner](bench_matvec.py) checks rounding first and builds a temporary DLL.

```powershell
python -B -m experiments.E002_rounding_matvec.bench_matvec
```

**Next test** — Match storage and compare separate and combined codes with changing weights. Include conversion costs. Test batched forward and backward operations against an optimized mixed-precision baseline before drawing conclusions about training.
