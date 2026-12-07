# tests/

| Folder | What | Run |
| --- | --- | --- |
| [regression/](regression/) | Catalog assurance levels, specs coverage & atlas alignment, CLI isolation, exit-code contract | `python3 tests/regression/check_catalog.py`, `python3 tests/regression/check_specs.py`, `python3 -m unittest discover -s tests/regression` |
| [conformance/](conformance/) | `heldout-error`: 1 honest accepted, 14 forgeries rejected | `python3 tests/conformance/heldout_verify.py` (~3 min) |
| [conformance/](conformance/) | `pool-rate`: honest variants accepted, forgeries rejected (kernel + compiled) | `python3 tests/conformance/pool_rate_verify.py` (needs `py_arkworks_bls12381` or `py_ecc`) |
| [conformance/](conformance/) | `judged-rate`: judge + gold audit conformance | `python3 tests/conformance/judged_rate_verify.py` |
| [conformance/](conformance/) | `rate-gap` / `rate-ratio`: two committed pools | `python3 tests/conformance/rate_gap_verify.py` |
| [adversarial/](adversarial/) | Attack checklist against the verifier | see its README |

Registry checks and conformance tests need a checkout of [open-theory](https://github.com/open-theory-org/open-theory)
(`$OPENTHEORY_CORE`, else `../open-theory`), and conformance tests also use
[open-theory-certifier](https://github.com/open-theory-org/open-theory-certifier)
(`$OPENTHEORY_CERTIFIER`, else `../open-theory-certifier`).
