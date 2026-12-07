# Assumptions

A certificate lists the ids it relies on. Nothing else may be assumed.
`tests/regression/check_catalog.py` reads the `## A…` headings below, and
`tests/regression/check_specs.py` parses each assumption's `**Kind.**` line.

Every assumption has one of three kinds:

- **`region`**: a mathematical condition on the learning problem, linked to its primitive(s) in
  `atlas/assumptions/` (the union of a claim's `region`-kind assumptions is the claim's `region`).
- **`protocol`**: how the evidence was produced (independence, timestamping, issuer accounting).
- **`binding`**: semantic fidelity — that the formal object in Lean matches the deployed system,
  labels, logs, or groups.

## A1-iid: held-out examples are IID draws from the target distribution

**Kind.** region: [`iid`](../../atlas/assumptions/sampling/iid.md).

Mathematical: `sampleLaw P.law n` in Lean. Not checkable from the data. The certificate is about
the distribution the examples were drawn from, not about a shifted one.

## A2-heldout-independent: the held-out set did not influence the model

**Kind.** protocol.

The model was fixed before the held-out rows were seen. Protocol: commit the hash of the
held-out set before training, and draw the selection from a public randomness beacon. Not provable in Lean.

## A3-model-binding: the certified function is the deployed model

**Kind.** binding.

The certificate is about the exact integer function in the Lean file, for example
`QuantizedMLP.errorCountOfWeights` on the listed codes. That this is what runs in production
requires a hash binding (open weights) or attestation (served models). See `../evidence/`.

## A4-labels: held-out labels are the ground truth

**Kind.** binding.

The error count is relative to the labels provided. Wrong labels give a bound on disagreement with them, not on true error.

## A5-beacon: the beacon round is unpredictable, and its expansion is uniform

**Kind.** region: [`design-based`](../../atlas/assumptions/sampling/design-based.md).

The drand round used as the seed could not be predicted before it was published. Its SHA-256
expansion into `n` blocks is modelled as uniform on `(Fin 2²⁵⁶)ⁿ` (random-oracle model). Used by
`pool-rate`. drand is a threshold network: this fails only if enough of its members collude.

## A6-timestamp: the ordering evidence is honest

**Kind.** protocol.

The log checkpoint or RFC 3161 token that shows the commitment existed before the beacon round
was not backdated. Used by `pool-rate`.

## A7-issuer-identity: all attempts are made under one issuer key

**Kind.** protocol.

Attempt accounting sums `δ` over the commitments the issuer declares for a round. Undeclared
commitments and attempts under other identities are not counted; a transparency log (planned)
makes undeclared commitments detectable. Used by `pool-rate`.

## A8-log-complete: the pool is all of the period's traffic

**Kind.** binding.

Needed only to read a `pool-rate` claim as a rate on traffic rather than on the committed pool.
Made auditable by giving users signed receipts with inclusion proofs.

## A9-gold-labels: the audit's gold labels define failure

**Kind.** binding.

`judged-rate` bounds the rate of failures against gold labels, supplied after sampling for the
audited items by a labeller independent of the issuer. The bound holds if they are the labels that a
rule fixed before the round would give. Used by `judged-rate`.

## A10-group-membership: each item's pool is its group

**Kind.** binding.

`rate-gap` and `rate-ratio` compare two committed pools, one per group. The claim is about the
groups as recorded or inferred when the pools were committed: protected attributes are often
missing in credit data and inferred (for example by a proxy model), and the claim is then about the
inferred groups. Used by `rate-gap`, `rate-ratio`.

