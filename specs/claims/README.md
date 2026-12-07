# Claim types

Each implemented claim card (`specs/claims/<id>.md`) begins with a `+++` TOML header checked by
`tests/regression/check_specs.py`. It names the specification (`observable`, `domain`, `aggregate`),
`models`, Lean templates (`lean`), `Sound` guarantees (`sound`), registered fast checks (`checks`),
catalog `methods`, `assumptions` ([`specs/assumptions/README.md`](../assumptions/README.md)), and
its link to the research map (`atlas/`):

- `region`: sorted union of the atlas primitive ids of the claim's `region`-kind assumptions.
- `region_lean`: `"statement"` when a `sound` theorem states those primitives directly (or `region`
  is empty), else `"informal"`.
- `atlas`: matching theorem card ids in `atlas/theorems/` whose own `region` contains the claim's
  `region`.

The generated matrix over the full observable × domain × aggregate space is
[../coverage.md](../coverage.md).

| Id | Claim | Lean statement | Region | Atlas | Status |
| --- | --- | --- | --- | --- | --- |
| `heldout-error` | With probability ≥ 1 − δ over n IID held-out examples, population error ≤ p | template `OpenTheory.HeldOut.Claim`; `Sound` via `OpenTheory.heldOut_sound`, `OpenTheory.heldOut_sound_setting` | [`iid`](../../atlas/assumptions/sampling/iid.md) | [`demo-heldout-certificate`](../../atlas/theorems/demo-heldout-certificate.md) | verified, checked by `ot verify` ([held-out error](heldout-error.md)) |
| `occam-code-error` | Same, for a model selected from a finite code family using the training data | `OpenTheory.QuantizedMLP.selected_code_certificate` | [`iid`](../../atlas/assumptions/sampling/iid.md) *(informal)* | [`occam-binomial`](../../atlas/theorems/occam-binomial.md) | verified ([occam-code-error](occam-code-error.md)) |
| `pacbayes-error` | Catoni PAC-Bayes bound for a posterior over a finite code space | `OpenTheory.PACBayes.catoni_pacBayes` | [`iid`](../../atlas/assumptions/sampling/iid.md) *(informal)* | [`catoni-pac-bayes`](../../atlas/theorems/catoni-pac-bayes.md) | verified ([pacbayes-error](pacbayes-error.md)) |
| `pool-rate` | Fraction of a committed pool failing a committed procedure, sample chosen by a public beacon after commitment; no distributional assumption | template `OpenTheory.PoolRate.Claim`, meaning `OpenTheory.DesignSampling.rate_sound`, `OpenTheory.poolRate_sound` | [`design-based`](../../atlas/assumptions/sampling/design-based.md) *(informal)* | — | verified, checked by `ot verify` ([pool rate](pool-rate.md)) |
| `judged-rate` | Fraction of a committed pool failing against gold labels, from a committed AI judge (or the issuer's labels) on a large beacon sample and gold labels on a small prefix: exact finite-sample prediction-powered inference | template `OpenTheory.JudgedRate.Claim`, meaning `JudgedRate.Claim.sound`, `Claim.sound_alarms`, `JudgedRate.bad_frac` | [`design-based`](../../atlas/assumptions/sampling/design-based.md) *(informal)* | — | verified, checked by `ot verify` ([judged rate](judged-rate.md)) |
| `rate-gap` | Gap between the rates of a committed output in two committed pools (demographic parity difference), one beacon round | `OpenTheory.RateGap.gap_sound` | [`design-based`](../../atlas/assumptions/sampling/design-based.md) *(informal)* | — | verified, checked by `ot verify` ([rate gap](rate-gap.md)) |
| `rate-ratio` | Ratio of those rates (four-fifths rule) | `OpenTheory.RateGap.ratio_sound` | [`design-based`](../../atlas/assumptions/sampling/design-based.md) *(informal)* | — | verified, checked by `ot verify` ([rate ratio](rate-ratio.md)) |
| `mlp-exact` | Exact integer forward pass of a ReLU MLP on an input | `OpenTheory.Checks.MLP.check` | — | — | experimental ([mlp-exact](mlp-exact.md)) |
| `robust-region` | ReLU MLP predicts class `c` on every real input of an integer box | `OpenTheory.OnRegion.certify_sound`, `OpenTheory.onRegion_sound` | — | — | theorem ([robust-region](robust-region.md)) |
| `robust-accuracy` | Fraction of inputs whose prediction is constant on an ε-ball | none yet | — | — | planned (plan C2–C3) |
| `rate` | Population rate of any per-example checkable event (monitor fires, circuit faithful, policy violated) | `OpenTheory.BinomialTail.count_testSet_bound` | — | — | template planned |

`count_testSet_bound` holds for **any** measurable per-example event, so every per-example
check (white-box or behavioural) becomes a population claim through the same theorem.
