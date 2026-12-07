#!/usr/bin/env python3
"""The registries in specs/ are consistent, linked to atlas/, and specs/coverage.md is generated.

Every card (specs/{models,properties,domains,claims}/*.md) starts with a TOML header between `+++`
lines. A claim is an observable (a property or a quantity) × a domain × an aggregate
(docs/specs.md); its card links them, the models, the Lean template and the bridge theorem(s) that
give the generic guarantee `Sound` (`formal/core/Specs/`), the fast checks of
`Checks/Registry.lean`, the catalog methods, the assumptions (`specs/assumptions/README.md`, each
typed as `region`, `protocol` or `binding`), the atlas primitives (`region`, `region_lean`), any
matching atlas theorem cards (`atlas`), and the references.

`specs/coverage.md` enumerates the full product space of observable kinds (property, quantity) ×
domain kinds (region, pool, distribution, the three population pairs, and pair with a region) ×
the six aggregates: every cell holds its claims, `open`, or `n/a` backed by a proved lemma in
`formal/core/Specs/Cells.lean`. This script fails on any broken link, bad assumption kind,
mismatched claim region or atlas link, missing `Cells.lean` lemma, claim in an `n/a` cell, omitted
domain assumption, or stale coverage file.

    uv run --python 3.12 --no-project python tests/regression/check_specs.py           # check
    uv run --python 3.12 --no-project python tests/regression/check_specs.py --write   # regenerate specs/coverage.md
"""
from __future__ import annotations

import importlib.util
import os
import re
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CORE = Path(os.environ.get("OPENTHEORY_CORE") or ROOT.parent / "open-theory").resolve()
CORE_BLOB = "https://github.com/open-theory-org/open-theory/blob/main"
SPECS = ROOT / "specs"
ATLAS = CORE / "atlas"
COVERAGE = SPECS / "coverage.md"
LEVELS = ["experimental", "specified", "verified"]
RELATIONS = {"implements", "adapts", "formalizes", "background", "contrasts"}
ASSUMPTION_KINDS = {"region", "protocol", "binding"}
REGION_LEAN = {"statement", "informal"}
FIELDS = {
    "models": {"id", "family", "lean", "references"},
    "properties": {"id", "kind", "object", "test", "lean", "references"},
    "domains": {"id", "kind", "randomness", "assumptions", "lean", "references"},
    "claims": {
        "id", "observable", "domain", "aggregate", "models", "lean", "sound", "checks",
        "methods", "assumptions", "region", "region_lean", "atlas", "references",
    },
}
OBSERVABLE_KINDS = ["property", "quantity"]
SINGLE_DOMAIN_KINDS = ["region", "pool", "distribution"]
DOMAIN_KINDS = [
    "region",
    "pool",
    "distribution",
    "pool × pool",
    "distribution × distribution",
    "pool × distribution",
    "pair with a region",
]
PAIR_POPULATIONS = {"pool × pool", "distribution × distribution", "pool × distribution"}
# `OpenTheory.Aggregate`, and the domain kinds each one has a meaning on (`Spec.Target`)
AGGREGATES = {
    "all": set(DOMAIN_KINDS),
    "meanLe": {"pool", "distribution"},
    "meanGe": {"pool", "distribution"},
    "quantileLe": {"pool", "distribution"},
    "gapLe": set(PAIR_POPULATIONS),
    "ratioGe": set(PAIR_POPULATIONS),
}


def module(path: Path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def cards(kind: str) -> dict[str, tuple[Path, dict | None]]:
    out = {}
    for path in sorted((SPECS / kind).glob("*.md")):
        if path.name == "README.md":
            continue
        text = path.read_text(encoding="utf-8")
        m = re.match(r"\+\+\+\n(.*?)\n\+\+\+\n", text, re.S)
        out[path.stem] = (path, tomllib.loads(m.group(1)) if m else None)
    return out


def parse_assumptions(
    text: str, atlas_prims: dict, errors: list[str]
) -> dict[str, tuple[str | None, list[str]]]:
    """Parse `## A...` sections of specs/assumptions/README.md -> {id: (kind, region_ids)}."""
    where = "specs/assumptions/README.md"
    out: dict[str, tuple[str | None, list[str]]] = {}
    for m in re.finditer(r"^## (A\d+-[\w-]+).*$", text, re.M):
        aid = m.group(1)
        next_h2 = re.search(r"^## ", text[m.end():], re.M)
        body = text[m.end():m.end() + next_h2.start()] if next_h2 else text[m.end():]
        km = re.search(r"^\*\*Kind\.\*\*\s*([A-Za-z0-9_-]+)(.*)$", body, re.M)
        if not km:
            errors.append(f"{where}: {aid} has no `**Kind.**` line")
            out[aid] = (None, [])
            continue
        kind, rest = km.group(1), km.group(2)
        if kind not in ASSUMPTION_KINDS:
            errors.append(
                f"{where}: {aid} has unknown kind {kind!r} "
                f"(expected one of {sorted(ASSUMPTION_KINDS)})"
            )
            out[aid] = (None, [])
            continue
        rids = re.findall(r"`([^`]+)`", rest)
        if kind == "region":
            if not rids:
                errors.append(f"{where}: {aid} has kind 'region' but lists no atlas primitive")
            for r in rids:
                if r not in atlas_prims or atlas_prims[r][1] is None:
                    errors.append(f"{where}: {aid} names unknown atlas primitive {r!r}")
        elif rids:
            errors.append(
                f"{where}: {aid} has kind {kind!r} and must not list atlas primitives {rids}"
            )
        out[aid] = (kind, rids)
    return out


def pair_domain_kind(k1: str, k2: str) -> str:
    """Classify an unordered pair of single domain kinds into the four pair kinds."""
    pair = {k1, k2}
    if "region" in pair:
        return "pair with a region"
    if pair == {"pool"}:
        return "pool × pool"
    if pair == {"distribution"}:
        return "distribution × distribution"
    return "pool × distribution"


def domain_kind(c: dict, reg: dict) -> str | None:
    raw = c.get("domain")
    names = raw if isinstance(raw, list) else [raw]
    if len(names) not in (1, 2):
        return None
    doms = [reg["domains"].get(n, (None, None))[1] if isinstance(n, str) else None for n in names]
    if any(d is None or d.get("kind") not in SINGLE_DOMAIN_KINDS for d in doms):
        return None
    if len(doms) == 1:
        return doms[0]["kind"]
    return pair_domain_kind(doms[0]["kind"], doms[1]["kind"])


def na_lemmas(agg: str, dkind: str) -> list[str]:
    """Lean lemma(s) in `formal/core/Specs/Cells.lean` proving `Spec.Target` is `False`, or `[]`."""
    if dkind in AGGREGATES[agg]:
        return []
    if agg in ("meanLe", "meanGe", "quantileLe"):
        if dkind == "region":
            return [f"Spec.not_target_{agg}_region"]
        return [f"Spec.not_target_{agg}_pair"]
    if agg in ("gapLe", "ratioGe"):
        if dkind in SINGLE_DOMAIN_KINDS:
            return [f"Spec.not_target_{agg}_{dkind}"]
        if dkind == "pair with a region":
            return [
                f"Spec.not_target_{agg}_pair_region_left",
                f"Spec.not_target_{agg}_pair_region_right",
            ]
    raise ValueError(f"unexpected n/a cell ({agg!r}, {dkind!r})")


def sample_impossible_lemmas(ok: str, dk: str, agg: str) -> list[str]:
    """Lean lemma(s) in `formal/core/Specs/Cells.lean` proving finite-sample untestability, or `[]`."""
    if dk == "distribution" and agg == "all":
        if ok == "property":
            return ["Spec.distribution_all_sample_untestable_property"]
        if ok == "quantity":
            return ["Spec.distribution_all_sample_untestable_quantity"]
    return []


def cell_access(ok: str, dk: str, agg: str) -> str:
    """Checkability/access classification for a meaningful cell."""
    if sample_impossible_lemmas(ok, dk, agg):
        return "white-box; sample-impossible"
    if "region" in dk:
        return "white-box"
    if agg == "all":
        if "distribution" in dk:
            return "white-box"
        return "white-box / enum"
    return "black-box"


def main() -> int:
    if not (CORE / "formal").is_dir() or not (CORE / "atlas").is_dir():
        print(f"[ERROR] open-theory checkout not found at {CORE} (set OPENTHEORY_CORE or clone ../open-theory)")
        return 2
    errors: list[str] = []
    declared = module(CORE / "tests/regression/check_lean_decls.py").declared_names()
    atlas_mod = module(CORE / "tests/regression/check_atlas.py")
    atlas_prims = atlas_mod.cards(ATLAS / "assumptions")
    atlas_thms = atlas_mod.cards(ATLAS / "theorems")
    index = atlas_mod.lean_index()

    bib = set(re.findall(
        r"^@\w+\{([^,\s]+),",
        (CORE / "blueprint/src/references.bib").read_text(encoding="utf-8"),
        re.M,
    ))
    assumptions = parse_assumptions(
        (SPECS / "assumptions/README.md").read_text(encoding="utf-8"), atlas_prims, errors
    )
    registry = set(re.findall(
        r'cli := "([^"]+)"',
        (CORE / "formal/core/Checks/Registry.lean").read_text(encoding="utf-8"),
    ))
    methods = {}
    for p in (ROOT / "catalog/methods").glob("*.toml"):
        m = tomllib.loads(p.read_text(encoding="utf-8"))
        methods[m["id"]] = m

    # Every n/a cell's impossibility lemma must be declared in Lean (`formal/core/Specs/Cells.lean`).
    checked_na: set[str] = set()
    for agg in AGGREGATES:
        for dk in DOMAIN_KINDS:
            for lemma in na_lemmas(agg, dk):
                if lemma not in checked_na:
                    checked_na.add(lemma)
                    if f"OpenTheory.{lemma}" not in declared:
                        errors.append(
                            f"formal/core/Specs/Cells.lean: missing n/a lemma "
                            f"OpenTheory.{lemma} for ({agg}, {dk})"
                        )

    # Every sample-impossible cell's lemma must also be declared in Lean (`formal/core/Specs/Cells.lean`).
    checked_imp: set[str] = set()
    for ok in OBSERVABLE_KINDS:
        for dk in DOMAIN_KINDS:
            for agg in AGGREGATES:
                for lemma in sample_impossible_lemmas(ok, dk, agg):
                    if lemma not in checked_imp:
                        checked_imp.add(lemma)
                        if f"OpenTheory.{lemma}" not in declared:
                            errors.append(
                                f"formal/core/Specs/Cells.lean: missing sample-impossibility lemma "
                                f"OpenTheory.{lemma} for ({ok}, {dk}, {agg})"
                            )

    reg = {kind: cards(kind) for kind in FIELDS}
    for kind, entries in reg.items():
        for cid, (path, card) in entries.items():
            where = str(path.relative_to(ROOT))
            if card is None:
                errors.append(f"{where}: no `+++` TOML header")
                continue
            missing = FIELDS[kind] - card.keys()
            if missing:
                errors.append(f"{where}: missing fields {sorted(missing)}")
            if card.get("id") != cid:
                errors.append(f"{where}: id {card.get('id')!r} must match the file name {cid!r}")
            for name in card.get("lean", []) + card.get("sound", []):
                if name not in declared:
                    errors.append(f"{where}: unknown Lean declaration {name}")
            for ref in card.get("references", []):
                if ref.get("key") not in bib:
                    errors.append(f"{where}: unknown reference {ref.get('key')!r}")
                if ref.get("relation") not in RELATIONS:
                    errors.append(f"{where}: relation must be one of {sorted(RELATIONS)}")
                if ref.get("relation") == "adapts" and not ref.get("note"):
                    errors.append(f"{where}: 'adapts' needs a note saying what changed")
            for a in card.get("assumptions", []):
                if a not in assumptions:
                    errors.append(
                        f"{where}: unknown assumption {a} (see specs/assumptions/README.md)"
                    )
            if kind == "domains" and card.get("kind") not in SINGLE_DOMAIN_KINDS:
                errors.append(f"{where}: kind must be one of {SINGLE_DOMAIN_KINDS}")
            if kind == "properties" and card.get("kind") not in OBSERVABLE_KINDS:
                errors.append(f"{where}: kind must be one of {OBSERVABLE_KINDS}")

    for cid, (path, c) in reg["claims"].items():
        if c is None:
            continue
        where = str(path.relative_to(ROOT))
        if c.get("observable") not in reg["properties"]:
            errors.append(f"{where}: unknown observable {c.get('observable')!r}")
        # a domain is one card, or a pair of two cards
        raw_dom = c.get("domain")
        names = raw_dom if isinstance(raw_dom, list) else [raw_dom]
        doms = [
            reg["domains"].get(n, (None, None))[1] if isinstance(n, str) else None
            for n in names
        ]
        if len(names) not in (1, 2) or any(d is None for d in doms):
            errors.append(f"{where}: domain must be one or two domain cards, got {raw_dom!r}")
        else:
            dk = domain_kind(c, reg)
            agg = c.get("aggregate")
            if agg not in AGGREGATES:
                errors.append(f"{where}: aggregate must be one of {list(AGGREGATES)}")
            elif dk is None:
                errors.append(f"{where}: invalid domain kind for {raw_dom!r}")
            elif dk not in AGGREGATES[agg]:
                lemmas = ", ".join(na_lemmas(agg, dk))
                errors.append(f"{where}: aggregate {agg} is n/a on {dk!r} ({lemmas})")
            needed = {a for d in doms for a in d.get("assumptions", [])}
            for a in sorted(needed - set(c.get("assumptions", []))):
                errors.append(f"{where}: omits assumption {a} of its domain")
        for m in c.get("models", []):
            if m not in reg["models"]:
                errors.append(f"{where}: unknown model {m!r}")
        for chk in c.get("checks", []):
            if chk not in registry:
                errors.append(f"{where}: check {chk!r} is not in formal/core/Checks/Registry.lean")
        for m in c.get("methods", []):
            if m not in methods:
                errors.append(f"{where}: unknown catalog method {m!r}")

        # Atlas link: region, region_lean, atlas theorem cards.
        region = c.get("region")
        expected_region = sorted({
            r
            for a in c.get("assumptions", [])
            if a in assumptions and assumptions[a][0] == "region"
            for r in assumptions[a][1]
        })
        if not isinstance(region, list) or region != expected_region:
            errors.append(
                f"{where}: region {region!r} must equal sorted union of region-kind assumptions "
                f"{expected_region!r}"
            )
        if isinstance(region, list):
            for p in region:
                if p not in atlas_prims or atlas_prims[p][1] is None:
                    errors.append(f"{where}: unknown atlas primitive {p!r} in region")
        region_lean = c.get("region_lean")
        if region_lean not in REGION_LEAN:
            errors.append(f"{where}: region_lean {region_lean!r} must be one of {sorted(REGION_LEAN)}")
        if isinstance(region, list) and not region and region_lean != "statement":
            errors.append(f"{where}: empty region must have region_lean = 'statement'")
        if region_lean == "statement" and isinstance(region, list) and region:
            stmts = [atlas_mod.statement(index.get(n, ("", ""))[1]) for n in c.get("sound", [])]
            for p in region:
                pcard = atlas_prims.get(p, (None, None, None, None))[1]
                if pcard is None:
                    continue
                pnames = [n.split(".")[-1] for n in pcard.get("lean", [])]
                if not pnames or not any(
                    re.search(rf"\b{re.escape(n)}\b", st) for st in stmts for n in pnames
                ):
                    errors.append(
                        f"{where}: region_lean is 'statement', but no `sound` statement of "
                        f"{c.get('sound', [])} mentions {pnames or [p]} for primitive {p!r}"
                    )
        atlas_ids = c.get("atlas")
        if not isinstance(atlas_ids, list):
            errors.append(f"{where}: atlas must be a list of atlas/theorems/ card ids")
        else:
            for tid in atlas_ids:
                if tid not in atlas_thms or atlas_thms[tid][1] is None:
                    errors.append(f"{where}: unknown atlas theorem {tid!r} (not in atlas/theorems/)")
                    continue
                tregion = set(atlas_thms[tid][1].get("region", []))
                if isinstance(region, list):
                    missing_p = sorted(set(region) - tregion)
                    if missing_p:
                        errors.append(
                            f"{where}: atlas theorem {tid!r} has region {sorted(tregion)}, "
                            f"missing claim region primitive(s) {missing_p}"
                        )

    for p in (ROOT / "catalog/guarantees").glob("*.toml"):
        g = tomllib.loads(p.read_text(encoding="utf-8"))
        if g.get("claim") not in reg["claims"]:
            errors.append(f"{p.relative_to(ROOT)}: claim {g.get('claim')!r} has no card in specs/claims/")

    if errors:
        for e in errors:
            print(f"[FAIL] {e}")
        return 1

    fresh = coverage(reg, methods, atlas_prims, atlas_thms)
    if "--write" in sys.argv:
        COVERAGE.write_text(fresh, encoding="utf-8")
    elif not COVERAGE.exists() or COVERAGE.read_text(encoding="utf-8") != fresh:
        print("[FAIL] specs/coverage.md is stale: run tests/regression/check_specs.py --write")
        return 1

    counts = {k: len(v) for k, v in reg.items()}
    print(f"[OK] specs registries consistent: {counts}")
    return 0


def status(claim: dict, methods: dict) -> str:
    """Best level among the claim's methods; otherwise how far its Lean side goes."""
    levels = [methods[m]["level"] for m in claim.get("methods", []) if m in methods]
    if levels:
        best = max(levels, key=LEVELS.index)
        return f"**{best}**" + ("" if claim.get("sound") else ", no `Sound` bridge yet")
    return "theorem" if claim.get("sound") else "statement"


def coverage(reg: dict, methods: dict, atlas_prims: dict, atlas_thms: dict) -> str:
    claims = sorted((c for _, c in reg["claims"].values() if c), key=lambda c: c["id"])
    aggs = list(AGGREGATES)
    grid: dict[tuple[str, str, str], list[dict]] = {}
    by_model: dict[str, dict[tuple[str, str, str], list[str]]] = {m: {} for m in sorted(reg["models"])}
    for c in claims:
        ok = reg["properties"][c["observable"]][1]["kind"]
        dk = domain_kind(c, reg)
        cell = (ok, dk, c["aggregate"])
        grid.setdefault(cell, []).append(c)
        for m in c["models"]:
            by_model.setdefault(m, {}).setdefault(cell, []).append(c["id"])

    lines = [
        "# Coverage",
        "",
        "Generated by `tests/regression/check_specs.py --write` from the cards in `specs/` and the",
        "levels in `catalog/`. Do not edit by hand. A claim is an observable × a domain × an aggregate",
        "(`docs/specs.md`).",
        "",
        "| Observable | Domain | " + " | ".join(aggs) + " |",
        "| --- | --- | " + " | ".join("---" for _ in aggs) + " |",
    ]
    n_meaningful = n_claimed = n_open = n_na = n_sample_imp = 0
    open_by_obs: dict[str, list[tuple[str, str, str]]] = {ok: [] for ok in OBSERVABLE_KINDS}
    for ok in OBSERVABLE_KINDS:
        for dk in DOMAIN_KINDS:
            row = []
            for agg in aggs:
                lemmas = na_lemmas(agg, dk)
                if lemmas:
                    n_na += 1
                    row.append("n/a")
                else:
                    n_meaningful += 1
                    here = grid.get((ok, dk, agg), [])
                    if here:
                        n_claimed += 1
                        row.append("<br>".join(
                            f"[`{c['id']}`](claims/{c['id']}.md) ({status(c, methods)})"
                            for c in here
                        ))
                    else:
                        n_open += 1
                        access = cell_access(ok, dk, agg)
                        if sample_impossible_lemmas(ok, dk, agg):
                            n_sample_imp += 1
                        open_by_obs[ok].append((dk, agg, access))
                        row.append(f"open ({access})")
            lines.append(f"| {ok} | {dk} | " + " | ".join(row) + " |")

    lines += [
        "",
        f"meaningful cells: {n_meaningful} ({n_claimed} with a claim, {n_open} open "
        f"[of which {n_sample_imp} are sample-impossible from finite IID data alone]); "
        f"n/a: {n_na}, each proved in `formal/core/Specs/Cells.lean`.",
        "",
        f"Open cells ({n_open}):",
        "",
    ]
    for ok in OBSERVABLE_KINDS:
        items = ", ".join(f"`({dk}, {agg})` [{acc}]" for dk, agg, acc in open_by_obs[ok]) or "none"
        lines.append(f"- **{ok}** ({len(open_by_obs[ok])}): {items}.")
    lines += [
        "",
        "Statistically impossible from finite IID samples alone (proved in "
        f"[`formal/core/Specs/Cells.lean`]({CORE_BLOB}/formal/core/Specs/Cells.lean); reachable only via "
        "white-box proofs over `supp(D)`):",
        "",
        "| Observable | Domain | Aggregate | Lemma |",
        "| --- | --- | --- | --- |",
    ]
    for ok in OBSERVABLE_KINDS:
        for dk in DOMAIN_KINDS:
            for agg in aggs:
                imp_lemmas = sample_impossible_lemmas(ok, dk, agg)
                if imp_lemmas:
                    lines.append(
                        f"| {ok} | {dk} | {agg} | "
                        + ", ".join(f"`{l.removeprefix('OpenTheory.')}`" for l in imp_lemmas)
                        + " |"
                    )
    lines += [
        "",
        "Why each n/a cell is empty: its target is `False` for every observable, proved in",
        f"[`formal/core/Specs/Cells.lean`]({CORE_BLOB}/formal/core/Specs/Cells.lean).",
        "",
        "| Aggregate | Domain | Lemma |",
        "| --- | --- | --- |",
    ]
    for agg in aggs:
        for dk in DOMAIN_KINDS:
            lemmas = na_lemmas(agg, dk)
            if lemmas:
                lines.append(f"| {agg} | {dk} | " + ", ".join(f"`{l.removeprefix('OpenTheory.')}`" for l in lemmas) + " |")

    cell_order = {
        (ok, dk, agg): (i, j, k)
        for i, ok in enumerate(OBSERVABLE_KINDS)
        for j, dk in enumerate(DOMAIN_KINDS)
        for k, agg in enumerate(aggs)
    }
    lines += ["", "By model (`ModelFamily × Key Spec Cells`):", ""]
    key_cells = [
        ("property", "region", "all"),
        ("property", "pool", "meanLe"),
        ("property", "distribution", "meanLe"),
        ("property", "pool × pool", "gapLe"),
        ("property", "pool × pool", "ratioGe"),
        ("quantity", "pool", "meanLe"),
        ("quantity", "pool", "quantileLe"),
    ]
    lines.append("| Model | " + " | ".join(f"`({ok}, {dk}, {agg})`" for ok, dk, agg in key_cells) + " |")
    lines.append("| --- | " + " | ".join("---" for _ in key_cells) + " |")
    for m in sorted(by_model):
        cells_str = []
        for cell in key_cells:
            cids = sorted(by_model[m].get(cell, []))
            cells_str.append(", ".join(f"`{cid}`" for cid in cids) if cids else "open")
        lines.append(f"| [`{m}`](models/{m}.md) | " + " | ".join(cells_str) + " |")

    lines += [
        "",
        "Status: the best level of the claim's catalog methods; `theorem`: the bridge to the generic",
        "guarantee `Sound` is proved but no method uses it yet; `statement`: the template exists only.",
        "",
        "| Claim | Observable | Domain | Aggregate | Region | Atlas theorem | "
        "Guarantee (`formal/core/Specs/`) | Fast checks | Methods | Assumptions |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for c in claims:
        dom = " × ".join(c["domain"]) if isinstance(c["domain"], list) else c["domain"]
        reg_links = ", ".join(
            f"[`{p}`]({CORE_BLOB}/{atlas_prims[p][0].relative_to(CORE).as_posix()})"
            for p in c["region"]
        )
        if reg_links and c["region_lean"] != "statement":
            reg_links += " *(informal)*"
        atlas_links = ", ".join(
            f"[`{t}`]({CORE_BLOB}/{atlas_thms[t][0].relative_to(CORE).as_posix()})"
            for t in c["atlas"]
        )
        lines.append(
            f"| [`{c['id']}`](claims/{c['id']}.md) | {c['observable']} | {dom} | {c['aggregate']} | "
            f"{reg_links or '—'} | {atlas_links or '—'} | "
            f"{', '.join('`' + s.rsplit('.', 1)[-1] + '`' for s in c['sound']) or 'open'} | "
            f"{', '.join('`' + x + '`' for x in c['checks']) or '—'} | "
            f"{', '.join(c['methods']) or '—'} | {', '.join(c['assumptions']) or '—'} |"
        )
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    sys.exit(main())
