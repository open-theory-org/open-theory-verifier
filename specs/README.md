# specs/: the verification standard (what a claim means and how it is checked)

> **Boundary in OpenTheory:** **`open-theory/atlas/`** holds general math (assumptions, theorems, Bridge, open problems); **`specs/`** (here, in `open-theory-verifier`) is the **standard** defining verifiable claim semantics (`Spec`, `Sound`), allowed assumption IDs, and certificate wire formats; **`catalog/`** (here) lists concrete code implementations and their assurance ratings. See [systematic-atlas-and-specs.md](https://github.com/open-theory-org/open-theory/blob/main/docs/proposals/systematic-atlas-and-specs.md).

| Folder | Contents |
| --- | --- |
| [claims/](claims/) | Verifiable claim types, their Lean `Spec.Target` / `Sound` statements, and atlas links |
| [models/](models/) | Model-family cards referenced by claim specifications |
| [properties/](properties/) | Observables (`property` / `quantity`) a claim can ask about |
| [domains/](domains/) | Evaluation domains (`region`, `pool`, `distribution`, pairs) |
| [assumptions/](assumptions/) | Every assumption a certificate may rely on, by id and kind (`region`, `protocol`, `binding`) |
| [evidence/](evidence/) | What evidence each claim needs and who may produce it |
| [certificates/](certificates/) | Certificate wire format ([schema.json](certificates/schema.json)) |
| [protocols/](protocols/) | [Assurance levels](protocols/assurance-levels.md) and [verification steps](protocols/verification.md) |

Specs are versioned and independent of any particular producer script. A claim type is only `verified` once its Lean `Sound` guarantee exists in `open-theory: formal/core/Specs/` and a `catalog/` method implements it with conformance tests.
[coverage.md](coverage.md) enumerates every cell of the specification space (observable kind × domain
kind × aggregate), its checkability/access status, model coverage, and Lean `n/a` proofs ([docs/specs.md](https://github.com/open-theory-org/open-theory/blob/main/docs/specs.md)).
