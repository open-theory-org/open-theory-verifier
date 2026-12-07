# OpenTheory Verifier

Independent certificate verifier, verification standard (`specs/`), certified method directory
(`catalog/`), CLI (`ot`), and Python SDK for **OpenTheory** verifiable AI claims.

The trusted mathematical core is the **Lean 4 kernel** and the formal library in
[open-theory](https://github.com/open-theory-org/open-theory). This repository holds the
verification standard (`specs/`), the method/guarantee assurance catalog (`catalog/`), the thin
end-user verification engine, cryptographic attestation checks (drand, RFC 3161), CLI, Python SDK,
and verifier conformance tests — cleanly separated from both the Lean mathematics/atlas
(`open-theory`) and untrusted evidence producers
([open-theory-certifier](https://github.com/open-theory-org/open-theory-certifier)).

## Layout

```text
specs/                          verification standard: claim types, assumptions, evidence,
                                certificate wire format (schema.json), assurance levels, coverage
catalog/                        method and guarantee manifests with CI-enforced assurance levels
bin/ot                          convenience CLI entry point (works without installing)
src/opentheory/                 public Python SDK (`opentheory.verify`) and CLI (`ot`)
src/opentheory_verifier/        verification engine (`heldout-error`, `pool-rate`, `judged-rate`,
                                `rate-gap`, `rate-ratio`), RFC 9162 Merkle checks, attestations
backends/                       placeholders for future non-Lean verifier backends (zk, neural, runtime, statistical)
tests/                          registry checks (specs/catalog), CLI regression, conformance suites
```

## Install

Requires Python 3.11+ and a built checkout of [open-theory](https://github.com/open-theory-org/open-theory)
(located automatically at `../open-theory`, or via `$OPENTHEORY_CORE` / `--core`).

```bash
pip install -e .
# Optional (required for pool-rate / judged-rate / rate-gap drand BLS signature checks):
pip install -e ".[bls]"        # native py_arkworks_bls12381 (~3 ms)
# or: pip install -e ".[bls-pure]"   # pure-Python py_ecc (~0.4 s)
```

You can also run directly from a checkout without installing via `./bin/ot`.

## Usage

```bash
# Check a certificate bundle (exit 0 accepted, 1 rejected, 2 could not run / never a verdict)
ot verify /path/to/bundle
ot verify /path/to/bundle --json

# Run compiled decision procedures instead of the Lean kernel (faster, NOT labelled `verified`)
ot verify /path/to/bundle --compiled

# Produce a certificate using untrusted producers in ../open-theory-certifier (or $OPENTHEORY_CERTIFIER)
ot certify heldout ../open-theory-certifier/examples/certified_accuracy/model/pacbayes_digits64.json --out /tmp/cert
ot verify /tmp/cert
```

Python SDK:

```python
import opentheory

report = opentheory.verify("/path/to/bundle")
assert report.accepted
print(report.level, report.claim)
```

## Trust model

- **Trusted:** the Lean 4 kernel, the theorem statements in `open-theory` (`formal/core/Specs/`, `formal/core/Checks/`), `ot_kernel` (`open-theory: tools/kernel/kernel_check.lean`), this verifier's `specs/`, `catalog/`, and JSON/Merkle/attestation checks, and whatever RFC 3161 TSA roots the verifier operator places in `src/opentheory_verifier/attestations/tsa_roots/` (or `$OT_TSA_ROOTS`).
- **Untrusted:** all producers in `open-theory-certifier` and every file inside a certificate bundle (data only, never Lean source). `opentheory` never puts producers on `sys.path` during `verify`.
- **Assurance levels:** claim types with a registered `Bool` decision procedure run in the Lean kernel (`ot_kernel`, level from `catalog/`). `--compiled` runs `ot_check` (trusts the Lean compiler) and is never labelled `verified`.

## Tests

```bash
python3 tests/regression/check_catalog.py
python3 tests/regression/check_specs.py
python3 -m unittest discover -s tests/regression
python3 tests/conformance/heldout_verify.py
python3 tests/conformance/pool_rate_verify.py
python3 tests/conformance/judged_rate_verify.py
python3 tests/conformance/rate_gap_verify.py
```
