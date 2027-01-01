# When would ternary training be worth the cost?

[Dashboard](../README.md) · [Methodology](methodology.md) · [Reading plan](reading-plan.md)

**Current decision** — Continue small controlled tests. [E002](../experiments/E002_rounding_matvec/README.md) checks rounding and times a fixed-weight CPU projection. Training cost and model quality remain unmeasured.

## Exact check

A trit plane collects one digit position from each weight. For a two-trit integer, the left digit counts threes and the right digit counts units. If H contains the left digits and L the right digits, **W = 3H + L**. By distributivity, **Wx = 3(Hx) + Lx**.

For one row of the earlier example, use inputs 5 and 2 and weights 4 and −2.

| Calculation | Working | Result |
| --- | --- | ---: |
| Direct | 4 × 5 − 2 × 2 | 16 |
| Threes | 4 has one three and −2 has one negative three, so 5 − 2 | 3 |
| Units | Both weights have one positive unit, so 5 + 2 | 7 |
| Combine | 3 × 3 + 7 | 16 |

Each plane uses signed sums. For a group sharing a scale, combine the sums before applying the scale. Unrelated exponents or scales need alignment or separate groups. Rounding between planes, clipping an intermediate sum or overflowing the accumulator can break equality.

**Formal proof.** [TritPlanes.lean](../proofs/TritPlanes.lean) defines each trit as negative, zero or positive. The theorem `digit_mul` justifies subtracting, skipping or adding the input. The theorem `combine` proves by induction that the two sums can be regrouped. Then `splitDot` establishes the identity for every length and `split4096` specializes it to 4,096 inputs. Apply the result to each output row and input column. The statement concerns exact integer codes. It leaves the approximation of real weights, finite accumulator widths and performance open.

Checked with Lean 4.12.0 using only `Init`. From the repository root run `lean proofs/TritPlanes.lean`. The axiom checks for both dot-product theorems report only `propext` and `Quot.sound`.

**Finite example check, 2026-12-30.** Python integer arithmetic, no rounding, no overflow, scale 1. Enumerate every two-by-two weight matrix and length-two input vector with entries from −4 through +4. Require zero mismatches.

```python
from itertools import product

digits = {3*h + l: (h, l) for h, l in product((-1, 0, 1), repeat=2)}
assert sorted(digits) == list(range(-4, 5))
vectors = list(product(digits, repeat=2))
cases = active = 0
for a, b, c, d in product(digits, repeat=4):
    (ah, al), (bh, bl), (ch, cl), (dh, dl) = map(digits.get, (a, b, c, d))
    active += sum(t != 0 for w in (a, b, c, d) for t in digits[w])
    for x, y in vectors:
        direct = (a*x + b*y, c*x + d*y)
        split = (3*(ah*x + bh*y) + al*x + bl*y, 3*(ch*x + dh*y) + cl*x + dl*y)
        assert direct == split
        cases += 1
assert cases == 531441 and active == 34992
```

**Observed** — All 531,441 products matched. Across 6,561 matrices, 34,992 nonzero digits give 5⅓ active terms per matrix, assuming zeros can be skipped. A direct dense implementation has four weight-input products. These counts measure different operations. The test does not model runtime or a learned weight distribution.

## Published evidence

These three preprints test different parts of [H1](#h1) and [H2](#h2). All measurements below come from the authors. Each comparison uses the baseline in the same experiment.

### PTQTP

**Question.** Can a pretrained model retain useful predictive quality after conversion to two ternary planes without retraining?

**Findings.** On Llama 2 7B the authors report 149.35 versus 32.2 tokens/s for FP16 on one RTX 3090, batch one, 512 prompt and 512 generated tokens. See [Table 5](https://arxiv.org/pdf/2509.16989v3#page=8).

**Unresolved quality discrepancy.** Both v3 tables label the model Llama 2 7B and use groups of 128. Lower perplexity is better.

| Source | WikiText-2 FP16 | WikiText-2 PTQTP | C4 FP16 | C4 PTQTP |
| --- | ---: | ---: | ---: | ---: |
| [v3 Table 1](https://arxiv.org/pdf/2509.16989v3#page=5) | 5.47 | 6.30 | 7.26 | 6.76 |
| [v3 Table 8](https://arxiv.org/pdf/2509.16989v3#page=15) | 5.47 | 6.32 | 7.26 | 8.41 |
| [v2 Table 9](https://arxiv.org/pdf/2509.16989v2#page=20) | 5.47 | 6.32 | 7.26 | 8.41 |

The [appendix discussion](https://arxiv.org/pdf/2509.16989v3#page=14) does not reconcile the rows. Leave the direction of the C4 change unresolved until reproduced on identical checkpoint, tokenizer, text windows, context length and scoring code. Never combine the generation result with an assumed quality improvement.

**Method.** [Equations 1–2](https://arxiv.org/pdf/2509.16989v3#page=3) and [Algorithm 1](https://arxiv.org/pdf/2509.16989v3#page=4) approximate a group of weights by a × H + b × L. Alternate between fitting the two scales by regularized least squares and selecting ternary digit pairs to minimize reconstruction error. The [CUDA implementation](https://arxiv.org/pdf/2509.16989v3#page=8) builds lookup tables of signed sums for the current activations and reuses them across weight patterns.

**H1** gains an inference implementation to test. Its unconstrained scales need not have the 3-to-1 ratio in the proof. **H2** gains a checkpoint conversion baseline. This experiment begins after learning is complete.

### Tied Trit-Planes

**Question.** Does fixing the two scales in a 3-to-1 ratio make disk-streamed expert weights cheaper to serve at acceptable quality?

**Findings.** For DeepSeek-V4-Flash-0731 on a 64 GB M1 Max, decoding was 6.7% faster than Q4_K. Files shrank from 153.3 to 139.2 GiB and disk reads per 32-token round fell from 33.89 to 30.31 GB. At a 2,048-token prefix the tied format had worse perplexity than Q4_K (3.72 versus 3.20). Their four stable output checks agreed. See [§4.4 and Table 3](https://arxiv.org/pdf/2608.08910v1#page=8) and [Table 1](https://arxiv.org/pdf/2608.08910v1#page=6).

**Method.** [§§2.1–2.2](https://arxiv.org/pdf/2608.08910v1#page=3) fit s × (3H + L). Each code from −4 to +4 fits in four bits. One FP16 scale per 256 codes brings storage to 4.0625 bits per weight. The [serving implementation](https://arxiv.org/pdf/2608.08910v1#page=4) keeps the combined codes on disk and in memory, computes one integer dot product per block and applies the scale.

**H1** has an exact match for the integer representation. The measured path folds the digits together before execution. A direct comparison with two separate sums on identical data is still needed. **H2** gains a warning about component sensitivity. Extending the format beyond routed experts affected quality in [Table 2](https://arxiv.org/pdf/2608.08910v1#page=7), with several components changing together. This was post-training conversion.

### DUET

**Question.** Can a model learn with discrete weights after removing the high-precision copy of each weight that usually collects small updates?

**Findings.** [Table 6](https://arxiv.org/pdf/2612.18371v1#page=12) reports Gemma-1B training from random initialization on 20 billion C4 tokens with uncompressed optimizer states. Validation perplexity was 19.93 with DUET, 20.66 with STE, 22.32 with ECO and 38.11 with DQT. All four used ternary weights. In a separate 30M model, DUET beat STE at 16- and 8-bit activations. At 4 bits its validation loss was slightly higher (3.7328 versus 3.7197). See [Table 13](https://arxiv.org/pdf/2612.18371v1#page=21).

Separate Qwen3-32B fine-tuning on four H200 GPUs used 136.7 GiB per GPU with master weights and uncompressed states, 105.2 without masters alone, 57.4 with optimizer compression and direct gradient accumulation alone, and 26.0 with both changes. One epoch took 108 minutes for DUET versus 102 for STE. See [Table 15](https://arxiv.org/pdf/2612.18371v1#page=22) and [Table 16](https://arxiv.org/pdf/2612.18371v1#page=23).

**Method.** [§3.1](https://arxiv.org/pdf/2612.18371v1#page=6) divides the sum of absolute eligible target updates in a row by the distance between adjacent weight levels. Stochastically round this count, move the highest-magnitude candidates by one level in their intended directions and clear their momentum. This preserves total absolute movement in expectation. Individual updates can be biased. [§3.3, Eq. 14](https://arxiv.org/pdf/2612.18371v1#page=7) bounds expected squared update error against independent stochastic rounding for the same eligible updates and expected count. The optional [§3.2](https://arxiv.org/pdf/2612.18371v1#page=7) compression uses MXINT8 first moments, FP32 row and column statistics for second moments and direct gradient accumulation.

**H1** gains evidence on training memory and update overhead, without a comparison of multi-trit kernels. **H2** gains evidence for learning from scratch with discrete weights. The experiments leave open the quality and cost of extending balanced ternary to all numerical operations. The fine-tuning memory ratio cannot be assigned to the Gemma run.

## Representation selection

Keep the design open. The Lean theorem checks one candidate. Compare free scales, tied positional digits, shared-exponent formats and conventional low-bit controls at equal storage including metadata. Consider new designs after identifying gaps in these baselines.

1. **Post-training quantization.** Hold the checkpoint fixed. Vary one component at a time and compare quality, packed size and inference time. Recheck promising combinations for interactions.
2. **Training from scratch.** Test the same candidates under matched data and budgets. Let the model adapt. Vary the precision of gradients, optimizer states and updates independently and record cost to target. A post-training sensitivity ranking may change during training.

## H1

**Can multi-trit operations reduce the cost of a training step?** During stage 2, compare separate trit planes, folded integer codes and a direct integer implementation with identical weights and inputs. Also time the best supported conventional mixed-precision operation. Compare numerical outputs before timing. Record shapes, batch size, device, thread settings, software versions, warm-up and repeated synchronized timings. Include both cached and changing weights.

Measure forward projection, input gradient, weight gradient and the time to update and repack weights separately and together. A weight gradient multiplies activations and output gradients. A ternary weight alone cannot simplify that product. If both operands are split into p and q planes, straightforward expansion gives p × q plane pairs. Include lookup construction, conversion, scaling, memory traffic and temporary storage.

**Decision** — Record whether any advantage survives the complete step, or whether a smaller footprint enables an otherwise infeasible run. If an advantage disappears after repacking, limit that claim to fixed-weight inference. Report ambiguous timing differences as inconclusive.

## H2

**Does ternary arithmetic throughout help learning under a fixed budget?** At stages 3–4 first verify learning and audit the numerical path. Include attention, normalization, loss, backward operations, optimizer states and updates. Then train small models from random initialization on the same text with paired seeds. Compare conventional mixed precision, a ternary-weight model with a conventional training path, and the all-ternary candidate. Include a similarly sized low-bit binary control where supported.

Before running, record the validation target, acceptable quality gap, memory cap, maximum time, tuning budget and how many repetitions are affordable. Compare time and money to target as well as quality at the cap. Include failed runs. Check selected models on held-out data. Report any hybrid computation separately. Validate inference cost independently.

## Decision

**Two different purchasing decisions.** When a suitable checkpoint is already available, compare its acquisition, conversion, calibration, evaluation and serving costs against the full cost of creating a new model. When training a new model is necessary, compare both training routes from scratch, including any later conversion. Count costs once. Do not charge an existing checkpoint's historical pretraining to a new user.

Use one currency and the same quality, latency and workload requirements. Let F be the incremental upfront cost including engineering and failed trials, r the measured cost per million tokens served, and V the forecast number of millions of tokens. Freeze the prompt and generation mix. Use a common unit such as requests or bytes if tokenizers differ.

**Total cost = F + r × V.** For rented hardware use billed device-hours times the relevant price. For owned hardware record measured electricity and any incremental hardware costs. Separate cash expenditure from time estimates. No prices are assumed here.

If ternary training costs more upfront but serving is cheaper, break-even volume in millions is **extra upfront cost ÷ saving per million tokens**. If serving costs the same or more, there is no volume-based payback for a positive upfront premium. Compare low, expected and high usage estimates. Apply the formula only where unit costs are reasonably stable.

**Scale** if matched runs meet quality and resource constraints and the advantage survives plausible cost and volume changes. **Revise or stop** if quality fails or no benefit survives a fair comparison. **Keep investigating at small scale** when confidence intervals overlap or costs are unknown. If both options deploy the same format at the same cost, the training benefit must come from cost to quality, capacity or a capability unavailable from the checkpoint.
