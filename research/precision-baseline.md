# 0A · How close can balanced ternary get to FP32?

[Dashboard](../README.md) · [Methodology](methodology.md) · [Next stage](reading-plan.md)

**Status** — Exploratory comparison using exact fractions. These layouts illustrate trade-offs. The format decision comes after the paper review.

## What are we trying to match?

FP32 is our reference because it is used in operations such as [BitNet's RMSNorm and attention softmax](https://github.com/huggingface/transformers/blob/main/src/transformers/models/bitnet/modeling_bitnet.py). Higher-precision formats exist. IEEE binary32 uses one sign bit, eight exponent bits and 23 stored fraction bits. Normal numbers have 24 bits of significand precision including the implicit leading bit. See [IEEE arithmetic, tables 2-2 and 2-3](https://docs.oracle.com/cd/E19957-01/806-3568/ncg_math.html).

Three different questions lead to different answers.

- **Capacity** — Can we label every FP32 bit pattern? Since $3^{20} < 2^{32} < 3^{21}$, we need 21 trits for a fixed-width index. Reconstructing the original FP32 bits would still require decoding that index.
- **Range** — How small and how large can nonzero values be before they underflow or overflow?
- **Precision** — How close are neighboring values at a particular magnitude? A finite base-3 fraction can express 1/3 exactly, while 1/2 requires repeating digits. Base 2 reverses that example. More trits alone cannot make every FP32 fraction exact in ordinary base 3.

## Worked comparison

Consider a simple family of balanced ternary numbers. Store an integer coefficient $m$ in $p$ trits and an exponent $e$ in five trits. Each trit is −1, 0 or +1. Define

$$
x=m\,3^{e-(p-1)},\quad |m|\le(3^p-1)/2,\quad -121\le e\le121.
$$

These examples allow duplicate encodings and reserve no special codes for infinities or invalid results. FP32 includes special values. The comparison below covers finite values only. For background see [Jones on ternary numbers](https://homepage.cs.uiowa.edu/~dwjones/ternary/numbers.shtml).

| Format | Minimum packed bits per independent word | Smallest positive value | Largest finite value | Gap from 1 to the next larger value |
| --- | ---: | ---: | ---: | ---: |
| FP32 | 32 | 1.401 × 10⁻⁴⁵ | 3.403 × 10³⁸ | 1.192 × 10⁻⁷ |
| 15 coefficient + 5 exponent trits | 32 | 3.878 × 10⁻⁶⁵ | 8.087 × 10⁵⁷ | 2.091 × 10⁻⁷ |
| 16 coefficient + 5 exponent trits | 34 | 1.293 × 10⁻⁶⁵ | 8.087 × 10⁵⁷ | 6.969 × 10⁻⁸ |

The storage column assumes a reversible packing of **all digit strings** using $\lceil n\log_2 3\rceil$ bits for $n$ trits. A 34-bit word needs five bytes if individually byte-aligned. Actual implementations may add padding or share metadata. The FP32 minimum includes subnormals. Its smallest positive normal is about $1.175\times10^{-38}$.

**How to reproduce the calculation.** For the ternary rows use $m=1,e=-121$ for the minimum and both positive maxima for the maximum. At 1 the finest usable exponent is zero, so the gap is $3^{1-p}$. FP32 has an upward gap of $2^{-23}$ at 1.

**Finding so far** — The four-byte example has about 1.75 times the upward gap of FP32 at 1 despite its wider range. The extra coefficient trit reduces the gap by a factor of three but exceeds four bytes. Neither observation establishes a winner across the full range.

## What happens at the same four-byte budget?

For a weight of 1, suppose the exact new value is 1.00000008. Round only when storing that value. In the table, the first digit count includes the sign through the balanced coefficient, and the second counts exponent trits. Four exponent trits give $-40\le e\le40$. Fixed point uses $e=0$.

| Format | Largest finite value | Gap upward at 1 | Stored result, rounded for display |
| --- | ---: | ---: | ---: |
| FP32 | 3.403 × 10³⁸ | 1.192 × 10⁻⁷ | 1.0000001192093 |
| 15 + 5 | 8.087 × 10⁵⁷ | 2.091 × 10⁻⁷ | 1.0000000000000 |
| 16 + 4 | 1.824 × 10¹⁹ | 6.969 × 10⁻⁸ | 1.0000000696917 |
| 20 fixed | Just below 1.5 | 8.604 × 10⁻¹⁰ | 1.0000000800164 |

At 1 the 15 + 5 format discards this change. Giving one exponent trit to the coefficient makes the gap three times smaller. Fixed point is finer here still, but cannot even store 2.

## What would matching FP32's rounding guarantee cost?

Use the standard rounding-to-nearest relative error bound $2^{-24}$ for magnitudes from the smallest normal FP32 number through the largest finite one. Below that range, use the absolute bound $2^{-150}$, half the subnormal spacing. Compare each format against the exact input. This criterion concerns one rounding operation, not an identical answer at every input. See [Goldberg on rounding and relative error](https://docs.oracle.com/cd/E19957-01/806-3568/ncg_goldberg.html).

For the five-exponent-trit family let $Q=3^{p-1}$. For any positive FP32 normal magnitude, pick $e$ so $y=x/3^e$ lies in $[1/2,3/2)$. The nearest coefficient to $Qy$ is within half a unit, so the relative error is at most $1/(2Qy)\le 1/Q$. The negative case follows by symmetry.

- **16 + 5 fails** even though the gap above 1 is smaller than FP32's. At $x=1/2+1/Q$ the two adjacent values are each $1/(2Q)$ away. The relative error is $1/(Q+2)\approx6.969\times10^{-8}$, above the target. Smaller coefficients give a subset of this grid.
- **17 + 5 passes** with $1/Q\approx2.323\times10^{-8}$. Below the FP32 normal threshold the same bound implies the required absolute error until the minimum ternary exponent is reached. There the half-step is $3^{-137}/2$, also below $2^{-150}$.

The minimum in this family is therefore **22 trits**. Four or fewer balanced exponent trits cannot reach FP32's maximum under the specified formula. Packing every 22-trit string independently takes 35 bits. Other encodings, shared scales or a smaller required range change the question.

## Exploratory checks

The following diagnostic uses exact rational inputs, with no model training. It was designed to expose boundaries, so these counts are not estimates of typical training behavior.

| Format | Inputs out of range, of 91 | Nonzero inputs rounded to zero | Positive updates lost, of 11 |
| --- | ---: | ---: | ---: |
| FP32 | 0 | 2 | 6 |
| 20 fixed | 26 | 8 | 0 |
| 16 + 4 | 2 | 8 | 3 |
| 15 + 5 | 0 | 0 | 9 |
| 16 + 5 | 0 | 0 | 3 |
| 17 + 5 | 0 | 0 | 1 |

**Reproduction.** Form a set of zero and both signs of all values below. Remove duplicates.

- $1/2$, $1/3$, $26/81$ from [E001](../experiments/E001_weight_update/README.md), and $1/2+3^{-15}$.
- $2^{-126}$, $(2^{24}-1)2^{104}$, $2^{-149}$, $2^{-150}$ and $2^{-126}-2^{-149}$.
- $b^j(1+k2^{-25})$ for bases 2 and 3, $j$ in {−10, −1, 0, 1, 10} and $k$ in {−1, 0, 1}.
- $1+n/10^9$ for $n$ in {10, 20, 30, 35, 40, 59, 60, 80, 104, 105, 120}. Count lost updates only for these eleven positive targets that round to 1.

Flag magnitudes above the finite maximum. Otherwise choose the nearest representable value across permitted exponents, retaining FP32 subnormals. Round ties to an even integer coefficient within a grid and prefer smaller magnitude for a tie between grids.

## Checklist for a follow-up comparison

1. **Freeze test inputs and rules.** Use zero, both signs, 1/2, 1/3, neighbors of powers of two and three, the FP32 range boundaries and the [small weight update](../experiments/E001_weight_update/README.md). Include updates just below and above a rounding threshold. Record tie handling and whether subnormals are retained.
2. **Compare at equal storage.** Within 32 bits per value, test different allocations between coefficient and exponent. Include fixed point over a declared interval. For any shared exponent, charge its cost to the group. Compare exact inputs with each independently rounded result, including FP32.
3. **Compare at equal accuracy.** Set range and error limits before testing widths. Report absolute error near zero, relative error away from zero, overflows and updates rounded away. Report FP32's results on the same inputs. Record the smallest tested layout meeting all limits, or state that none passed.
4. **Publish the boundaries of the result.** Attach inputs, derivations and a table of passing and failing cases. Call a candidate optimal only within the tested family, workload, constraints and cost measure. Record ties and trade-offs. Training quality and hardware efficiency require later experiments.
