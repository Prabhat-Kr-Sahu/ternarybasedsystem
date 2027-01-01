# E003 — How wide must the running sum be?

[Checklist](../../README.md) · [Lean source](../../proofs/Accumulator.lean) · [CPU tests](check_accumulator.py) · [Raw results](results.txt)

**Passed for the E002 integer domain.** The mathematical minimum for a final signed sum is 21 binary bits or 13 balanced trits. The actual [CPU implementation](../shared/trit_matvec.cpp) uses 32-bit final sums. Reducing their physical storage or improving throughput would require separate tests.

## 1. Where the two layouts come from

[PTQTP §2.1](https://arxiv.org/pdf/2509.16989v3#page=3) fits two ternary planes with independent scales. [Tied Trit-Planes §2.1](https://arxiv.org/pdf/2608.08910v1#page=3) fixes their ratio to three, giving a scaled integer s × (3H + L). Its [§2.2 implementation](https://arxiv.org/pdf/2608.08910v1#page=4) packs two four-bit codes per byte and stores one FP16 scale per 256 weights. E002 uses s = 1. Both of our [byte layouts](../E002_rounding_matvec/bench_matvec.py) are local experimental choices.

| Combined weight w | −4 | −3 | −2 | −1 | 0 | 1 | 2 | 3 | 4 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| High trit H | −1 | −1 | −1 | 0 | 0 | 0 | 1 | 1 | 1 |
| Low trit L | −1 | 0 | 1 | −1 | 0 | 1 | −1 | 0 | 1 |

For the row [4, −2] and input [5, 2], combined INT8 reads one byte per weight and computes 4 × 5 − 2 × 2 = 16. Separate planes store [1, −1] and [1, 1] in two arrays, each using one byte per digit. The two signed sums are 5 − 2 = 3 and 5 + 2 = 7. Recombine as 3 × 3 + 7 = 16. For a matrix each array has the same shape as the original matrix.

## 2. What must fit?

Start at zero and add at most 4,096 integer products. Weights range from −4 to 4 and inputs from −40 to 40. There is no bias, scale conversion or intermediate rounding. We need enough room for every running sum, including those that later cancel.

[Open the compiled equations and results for sections 3–9](derivation.html)

## 3. Derive the largest possible sum

Let K be the number of products in a row. Each weight is paired with one input. Their dot product is

$$
Y=\sum_{i=1}^{K}w_i x_i.
$$

Let A bound each weight's magnitude and B bound each input's magnitude. After n terms, the accumulator holds

$$
S_n=\sum_{i=1}^{n}w_i x_i,\qquad 0\le n\le K.
$$

The magnitude of one product cannot exceed the product of the two bounds.

$$
|w_i|\le A,\qquad |x_i|\le B
$$

$$
|w_i x_i|=|w_i|\,|x_i|\le AB.
$$

The triangle inequality says that adding magnitudes gives an upper bound even if some terms cancel.

$$
|S_n|\le \sum_{i=1}^{n}|w_i x_i|\le nAB\le KAB.
$$

For the full row, substitute K = 4,096, A = 4 and B = 40.

$$
\boxed{|Y|\le 4096\cdot 4\cdot 40=655{,}360}
$$

Every weight can equal +4 at the same time as every input equals +40. That row attains the bound. Negating every weight gives −655,360. This proves that a narrower range would lose a legal result.

## 4. Find the smallest safe width

For a signed two's-complement accumulator with b bits, the positive endpoint determines whether the entire symmetric range fits.

$$
2^{b-1}-1\ge 655{,}360
$$

$$
b_{\min}=1+\lceil\log_2(655{,}361)\rceil=21.
$$

Balanced ternary has t digits in the set {−1, 0, +1}. Its largest value has every digit equal to +1.

$$
\sum_{j=0}^{t-1}3^j=\frac{3^t-1}{2}\ge 655{,}360
$$

$$
t_{\min}=\lceil\log_3(1{,}310{,}721)\rceil=13.
$$

| Format | Largest positive value | Safe for every row? |
| --- | ---: | --- |
| 20 signed bits | 524,287 | No |
| 21 signed bits | 1,048,575 | Yes |
| 12 balanced trits | 265,720 | No |
| 13 balanced trits | 797,161 | Yes |

Encoding an arbitrary 13-trit value in a standalone binary field still takes 21 bits.

$$
\lceil13\log_2 3\rceil=\lceil20.6045\ldots\rceil=21.
$$

## 5. What Lean verified

The [general theorem](../../proofs/Accumulator.lean#L20) bounds any partial sum by induction. The [sharp bound](../../proofs/Accumulator.lean#L43) supplies the row attaining the maximum. The [binary](../../proofs/Accumulator.lean#L56) and [ternary](../../proofs/Accumulator.lean#L70) theorems show that the width thresholds are both necessary and sufficient. The [lane proofs](../../proofs/Accumulator.lean#L86) check intermediate arithmetic given the corresponding term counts.

## 6. Why the two planes need smaller intermediate sums

Write each weight as a high trit H and a low trit L. Each digit contributes at most one input magnitude.

$$
w_i=3H_i+L_i,\qquad Y=3S_H+S_L
$$

$$
|S_H|,\ |S_L|\le4096\cdot40=163{,}840.
$$

Each separate sum requires 19 signed bits. Tripling the high sum requires 20, and adding the low sum brings the requirement back to 21.

$$
|Y|\le 3\cdot163{,}840+163{,}840=655{,}360.
$$

One SIMD lane is a separate running sum inside a vector register. E002 reads 32 positions per iteration, with 128 iterations per row. Each split lane collects two terms per iteration. Each combined lane collects four after widening.

| Stage | Maximum magnitude | CPU storage |
| --- | ---: | --- |
| Sign-selected input | 40 | int8 |
| Combined adjacent pair | 320 | int16 |
| Separate adjacent pair | 80 | int16 |
| Separate lane, 256 terms | 10,240 | int16 |
| Combined lane, 512 terms | 81,920 | int32 |
| Complete single plane | 163,840 | int32 |
| High plane times three | 491,520 | int32 |
| Final sum | 655,360 | int32 |

Lean checks integer bounds given those term counts. The correspondence between the AVX2 instructions and these counts was checked by reading the kernel. The theorem does not verify compiler output, memory accesses, or machine instructions. A different inner dimension, scaling rule, initial bias or activation range requires rechecking the bounds.

## 7. CPU boundary tests

We compared both CPU layouts with an independent 64-bit integer dot product. The acceptance criterion was zero mismatches.

| Case | Rows per layout |
| --- | ---: |
| Every combination of 9 weights and 81 inputs repeated over a full row | 729 |
| Last in-range and first out-of-range results on both sides of 20-bit and 12-trit storage | 8 |
| Isolated nonzero byte at each position in first and last vector | 64 |
| Opposing signs in groups of 1 through 2,048 terms, powers of two | 12 |
| **Total** | **813** |

All 1,626 outputs agreed. The first positive values outside the narrower ranges were 265,721 for 12 trits and 524,288 for 20 signed bits. These are comparisons with exact results. We did not emulate narrow registers or sample internal registers.

## 8. What the result establishes

For this workload, both layouts produced exact tested outputs. The 16-bit lanes in the separate path hold fewer terms than the complete row. They widen before the final reduction. The 32-bit final accumulator in both kernels is sufficient. This result establishes no timing or storage advantage for ternary.

## 9. Next comparison

Compare a combined four-bit code against two two-bit digit fields. Both store four bits per weight before metadata. First prove that encoding and decoding preserve every valid weight. Then test unused codes, padding and partial blocks before measuring speed with the same inputs.

## Reproduce

Tested on 2026-12-31 using base revision d962b8a plus local E002 and E003 sources, Windows x64 Ryzen 7 6800H, MinGW g++ 15.2.0, AVX2, Python 3.12.7 and NumPy 2.0.2. Lean 4.12.0 checked both files. The theorems use only standard Lean axioms.

Run from the repository root with Lean 4.12.0 on PATH. In a fresh PowerShell session build the local import in a temporary directory.

```powershell
$env:LEAN_PATH = (New-Item -ItemType Directory -Path (Join-Path $env:TEMP ([guid]::NewGuid().ToString()))).FullName
lean -o "$env:LEAN_PATH\TritPlanes.olean" proofs/TritPlanes.lean
lean proofs/Accumulator.lean
python -B -m experiments.E003_accumulator.check_accumulator
```

The CPU check requires Windows x64, AVX2, MinGW g++, NumPy and threadpoolctl.
