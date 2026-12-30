# 0B · Evidence for the numerical design

[Dashboard](../README.md) · [FP32 comparison](precision-baseline.md) · [Decision process](methodology.md)

**Status** — [Focused checks on trit planes and training cost](ternary-economics.md#published-evidence) are available. Full reviews and synthesis remain pending.

## How to read each source

Create a note for each work and link it beside the title. A note should let someone check the conclusion without repeating the search.

- Record the authors, version, publication status and the question the work actually tests.
- Cite the section, equation, table or code revision behind each important claim. Reproduce one relevant calculation or trace one worked example.
- For model papers, identify the formats for weights, activations, accumulators, scaling factors, gradients, master weights and optimizer state. Mark omissions as unknown. Separate training from inference.
- Describe the baseline, workload, hardware and limitations. Distinguish measured results from projections.
- End with one design implication, one unresolved question and any change needed to the [FP32 comparison](precision-baseline.md).

## 1 · Numerical representation

| Reading | Question to resolve |
| --- | --- |
| [Third Base](https://web.williams.edu/Mathematics/sjmiller/public_html/105Sp10/addcomments/Hayes_ThirdBase.htm) | Which hardware cost assumption favors base three? |
| [On the Optimality of Ternary Arithmetic for Compactness and Hardware Design](https://arxiv.org/abs/1611.03715) | Which conclusions hold when storage is measured in packed binary bytes? |
| [Jones on ternary numbers](https://homepage.cs.uiowa.edu/~jones/ternary/numbers.shtml) and [ternary arithmetic](https://homepage.cs.uiowa.edu/~dwjones/ternary/arith.shtml) | How should signed digits, carries and rounding work? |
| [Tekum](https://arxiv.org/abs/2512.10964) | How does the format distribute precision across magnitudes? Compare it with the fixed-width examples in 0A. |
| [Rate–distortion theory, Stanford lecture notes](https://web.stanford.edu/class/ee376a/files/scribes/lecture16.pdf) | Which error measure would reflect the effect of a lost update? |

## 2 · Ternary models and mixed precision

| Reading | Question to resolve |
| --- | --- |
| [BitNet](https://arxiv.org/abs/2310.11453) | Which operations retain higher precision and why? |
| [BitNet b1.58](https://arxiv.org/abs/2402.17764) | How does a zero weight affect feature selection? What do the scaling factors cost? |
| [BitNet b1.58 2B4T technical report](https://arxiv.org/abs/2504.12285) | Which costs and accuracy results can we compare fairly with a small experiment? |
| [ParetoQ](https://arxiv.org/abs/2502.02631) | How does the trade-off change with training budget and model size? |
| [PTQTP](https://arxiv.org/abs/2509.16989) | How much work is needed to build and reuse the lookup tables for a training batch? |
| [Tied Trit-Planes](https://arxiv.org/abs/2608.08910) | Can the benefit of storing folded codes survive repeated weight updates? |
| [FTerViT](https://arxiv.org/abs/2605.21171) | Which components still require wider activations or intermediate values? |

## 3 · Learning and updates

| Reading | Question to resolve |
| --- | --- |
| [Mixed Precision Training](https://arxiv.org/abs/1710.03740) | Which updates would vanish without a wider weight copy? |
| [NITI](https://arxiv.org/abs/2009.13108) | How is rounding handled during backpropagation? |
| [Direct Quantized Training](https://arxiv.org/abs/2412.04787) | Can stochastic updates avoid a second weight copy at acceptable loss? |
| [DUET](https://arxiv.org/abs/2612.18371) | Which memory and time measurements concern fine-tuning, and which concern pretraining? |
| [Is Integer Arithmetic Enough for Deep Learning Training?](https://arxiv.org/abs/2207.08822) | Which training operations require wider intermediate results? |
| [Memory-Efficient Integer-Only Training of Deep Neural Networks](https://arxiv.org/abs/2610.16298) | What changes if shared power-of-two scales become powers of three? |

## 4 · Transformer operations

| Reading | Question to resolve |
| --- | --- |
| [Attention Is All You Need](https://arxiv.org/abs/1706.03762) | Where can errors change attention ranking and mixing? |
| [RoFormer](https://arxiv.org/abs/2104.09864) | What positional distinctions must a rotation preserve? |
| [RMSNorm](https://arxiv.org/abs/1910.07467) | How much range is needed for sums of squares and inverse roots? |
| [GLU Variants Improve Transformer](https://arxiv.org/abs/2002.05202) | Where does gating amplify rounding errors? |
| [KIVI](https://arxiv.org/abs/2402.02750) | Should we test keys and values separately? |

For **stage 5b**, revisit [Scaling Laws with Vocabulary, §2.2](https://arxiv.org/pdf/2407.13623#page=4) alongside [Attention Is All You Need, §3.4](https://arxiv.org/pdf/1706.03762#page=5). Separate vocabulary size, the number of tokens needed for the same text and the cost of scoring candidates.

## 5 · Implementation checks

Treat these as code references. Verify the relevant code path separately from claims made in documentation.

| Project | What to trace |
| --- | --- |
| [Tern](https://github.com/khalildh/ternary) | Follow one training step through the integer, ternary and master-weight representations. |
| [Integer-only MicroGPT](https://github.com/nmicic/int-llm) | Which parts of its fixed-point training procedure could transfer to base three? |
| [Balanced ternary ALU emulator](https://github.com/IvanMaksymov/Balanced-Ternary-Neural-Networks-and-ALU-Emulator-in-MATLAB) | Work through an addition and a multiplication, then locate the training and inference boundary. |
| [Microsoft model card](https://huggingface.co/microsoft/bitnet-b1.58-2B-4T) and [BitNet inference code](https://github.com/microsoft/BitNet) | Compare stored precision with the arithmetic the kernels execute. |

## Synthesis for the format decision

Compare fixed-point, floating-point, shared-exponent and tapered-precision candidates. For each, state the required range, likely rounding failures, storage overhead, evidence and remaining uncertainty. Link conflicting findings and explain whether the comparison conditions differ. Add any missing tests to 0A before selecting the first format in stage 1a.
