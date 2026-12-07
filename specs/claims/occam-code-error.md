+++
id = "occam-code-error"
observable = "wrong"
domain = "distribution"
aggregate = "meanLe"
models = ["quantized-mlp"]
lean = ["OpenTheory.QuantizedMLP.selected_code_certificate"]
sound = ["OpenTheory.occamCode_sound", "OpenTheory.occamCode_sound_setting"]
methods = ["occam-code-certificate"]
checks = []
assumptions = ["A1-iid", "A4-labels"]
region = ["iid"]
region_lean = "statement"
atlas = ["occam-binomial"]
references = [{ key = "blumer1987occam", relation = "implements" }]
+++
# Claim: Occam error bound (`occam-code-error`)

**Statement.** For a model selected from a finite code family using the training data, the
population error is at most the training error plus `ε`, with probability at least `1 − δ`.

**Atlas.** Region [`iid`](../../atlas/assumptions/sampling/iid.md), stated on `Assumptions.Setting` by `OpenTheory.occamCode_sound_setting` (`formal/core/Specs/Regions.lean`); atlas theorem [`occam-binomial`](../../atlas/theorems/occam-binomial.md).
