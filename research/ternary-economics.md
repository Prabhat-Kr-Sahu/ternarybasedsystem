# When would ternary training be worth the cost?

[Dashboard](../README.md) · [Methodology](methodology.md) · [Reading plan](reading-plan.md)

**Current decision** — Continue the literature review and plan small controlled tests. The evidence does not yet justify a large training run. No hardware benchmark, model training or paid run has taken place here.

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

**Reproduction, 2026-12-30.** Python integer arithmetic, no rounding, no overflow, scale 1. Enumerate every two-by-two weight matrix and length-two input vector with entries from −4 through +4. Require zero mismatches.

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

These are focused checks of the relevant sections of three preprints. Their workloads differ.

- **He Xiao et al., PTQTP v3** — [§2, dual planes](https://arxiv.org/pdf/2509.16989v3#page=3) fits a pretrained matrix using two ternary matrices with independent scales. The scales need not be powers of three. [Table 5](https://arxiv.org/pdf/2509.16989v3#page=8) reports a lookup-table implementation for Llama 2 7B at batch one on an RTX 3090. Generation reached 149.35 tokens/s against 32.2 for FP16. The ratio concerns generation, with no optimizer steps. Check lookup construction and reuse when the training batch changes.
- **Matteo Grella, Tied Trit-Planes v1** — [§§2.1–2.2](https://arxiv.org/pdf/2608.08910v1#page=3) ties scales in a 3-to-1 ratio. It stores the combined integer from −4 through +4 in four bits and uses an integer dot product followed by block scaling. Four blocks of 256 weights in 520 bytes cost 4.0625 bits per weight including scales. [Table 3 and §4.4](https://arxiv.org/pdf/2608.08910v1#page=8) report 6.7% faster decoding than q4_k on an M1 Max with disk-streamed experts. Fewer disk reads and more experts fitting in RAM matter here. The result cannot isolate an arithmetic speedup.
- **Seung-gyeom Kim and Sukmin Yun, DUET v1** — [§5.1 and Table 6](https://arxiv.org/pdf/2612.18371v1#page=12) report ternary Gemma-1B pretraining from scratch on 20 billion tokens without full-precision master weights. Optimizer states remained uncompressed in that experiment. Separately, [Tables 15–16](https://arxiv.org/pdf/2612.18371v1#page=22) report Qwen3-32B fine-tuning on four H200s. Removing master weights and compressing optimizer state together reduced peak memory per GPU from 136.7 to 26.0 GiB, while DUET took 108 minutes versus 102 for STE. Multiple changes contributed. No end-to-end base-3 training cost follows from this result.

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
