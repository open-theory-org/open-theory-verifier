#!/usr/bin/env python3
"""Enforce the assurance levels of specs/protocols/assurance-levels.md on catalog/.

Checks every manifest's fields, that its Lean references exist in `open-theory`, that its
citations resolve in `open-theory/blueprint/src/references.bib`, and that no guarantee claims
more than its methods. Certifier methods live in other repositories (a method's `repository`):
where a checkout is at hand ($OPENTHEORY_CERTIFIER / $OPENTHEORY_RESEARCH, else a sibling of
this repository), also that the implementation paths exist and that every file in
open-theory-certifier's methods/ is covered by a manifest.
Sorry-freedom and axioms are enforced separately by `open-theory/tools/audit_axioms.lean`,
which audits every OpenTheory declaration.

  python3 tests/regression/check_catalog.py            # check
  python3 tests/regression/check_catalog.py --write    # also regenerate the table in catalog/README.md
"""
import importlib.util
import os
import re
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

LEVELS = ["experimental", "specified", "verified"]
MODES = {"verified-implementation", "verified-checker"}
RELATIONS = {"implements", "adapts", "formalizes", "background", "contrasts"}
METHOD_KEYS = {"id", "name", "level", "kind", "summary", "repository", "implementation", "assumptions", "trusted",
               "conformance"}
# Sibling repositories and the env var naming a local checkout (default: sibling of this repo).
REPOSITORIES = {"open-theory-org/open-theory-certifier": "OPENTHEORY_CERTIFIER",
                "open-theory-org/open-theory-research": "OPENTHEORY_RESEARCH"}
CORE_REPO = "open-theory-org/open-theory"
CERTIFIER_REPO = "open-theory-org/open-theory-certifier"
RESEARCH_REPO = "open-theory-org/open-theory-research"
ALL_CHECKOUTS = {**REPOSITORIES, CORE_REPO: "OPENTHEORY_CORE"}
# Legacy methods whose Lean proofs live in open-theory while their scripts await migration
# out of open-theory-research (see specs/protocols/assurance-levels.md, AUDIT.md B4).
LEGACY_RESEARCH_MIGRATION = {"packed-mlp-kernel-inference", "plateau-stopping-rule"}
GUARANTEE_KEYS = {"id", "name", "level", "claim", "uses", "assumptions"}
TABLE_START, TABLE_END = "<!-- catalog:start -->", "<!-- catalog:end -->"


def load(kind):
    return {p: tomllib.loads(p.read_text(encoding="utf-8")) for p in sorted((ROOT / "catalog" / kind).glob("*.toml"))}


def checkout(repo):
    """A local checkout of `repo`, or None."""
    env_var = ALL_CHECKOUTS[repo]
    env_val = os.environ.get(env_var)
    if not env_val and repo == CERTIFIER_REPO:
        env_val = os.environ.get("OPENTHEORY_METHODS")
    path = Path(env_val) if env_val else ROOT.parent / repo.split("/")[1]
    return path if path.is_dir() else None


def load_declared_names(core: Path | None) -> set[str] | None:
    if core is None:
        return None
    script = core / "tests/regression/check_lean_decls.py"
    if not script.is_file():
        return None
    spec = importlib.util.spec_from_file_location("ot_core_check_lean_decls", script)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.declared_names()


def load_bib_keys(core: Path | None) -> set[str] | None:
    if core is None:
        return None
    bib = core / "blueprint/src/references.bib"
    if not bib.is_file():
        return None
    return set(re.findall(r"^@\w+\{([^,\s]+),", bib.read_text(encoding="utf-8"), re.M))


def assumption_ids():
    return set(re.findall(r"^## (A\d+-[\w-]+)", (ROOT / "specs/assumptions/README.md").read_text(), re.M))


def check():
    errors = []
    core = checkout(CORE_REPO)
    names = load_declared_names(core)
    bib_keys = load_bib_keys(core)
    assumptions = assumption_ids()
    methods, guarantees = load("methods"), load("guarantees")

    def err(path, msg):
        errors.append(f"{path.relative_to(ROOT)}: {msg}")

    def check_lean(path, refs):
        if names is None:
            return
        for n in refs:
            if n not in names:
                err(path, f"Lean declaration not found in {CORE_REPO}: {n}")

    def check_refs(path, entry):
        refs = entry.get("references")
        if refs is None or bib_keys is None:
            return
        for ref in refs:
            key = ref.get("key", "")
            if key not in bib_keys:
                err(path, f"unknown reference '{key}' (not in {CORE_REPO}/blueprint/src/references.bib)")
            if ref.get("relation") not in RELATIONS:
                err(path, f"relation must be one of {sorted(RELATIONS)}, got {ref.get('relation')!r}")
            if ref.get("relation") == "adapts" and not ref.get("note"):
                err(path, f"'adapts' needs a note saying what changed ({key})")

    def check_common(path, m, keys):
        for k in sorted(keys - m.keys()):
            err(path, f"missing field '{k}'")
        if m.get("id") != path.stem:
            err(path, f"id '{m.get('id')}' must equal the file name")
        if m.get("level") not in LEVELS:
            err(path, f"level must be one of {LEVELS}")
        for a in m.get("assumptions", []):
            if a not in assumptions:
                err(path, f"unknown assumption '{a}' (see specs/assumptions/README.md)")
        check_refs(path, m)

    covered = set()
    unchecked = set()
    if core is None:
        unchecked.add(CORE_REPO)
    by_id = {}
    certifier = checkout(CERTIFIER_REPO)
    for path, m in methods.items():
        check_common(path, m, METHOD_KEYS)
        by_id[m.get("id")] = m
        lean = m.get("lean", {})
        repo = m.get("repository")
        if repo not in REPOSITORIES:
            err(path, f"repository must be one of {sorted(REPOSITORIES)}")
        elif (home := checkout(repo)) is None:
            unchecked.add(repo)
        else:
            for f in m.get("implementation", []):
                if not (home / f).exists():
                    err(path, f"path does not exist in {repo}: {f}")
            covered |= {(home / f).resolve() for f in m.get("implementation", [])}
        for f in m.get("conformance", []):
            if (ROOT / f).exists():
                continue
            if core is not None and (core / f).exists():
                continue
            if core is None:
                unchecked.add(CORE_REPO)
            else:
                err(path, f"path does not exist in open-theory-verifier or {CORE_REPO}: {f}")
        if m.get("kind") and certifier and not (certifier / "methods" / m["kind"]).is_dir():
            err(path, f"kind '{m['kind']}' has no methods/{m['kind']}/ folder in {CERTIFIER_REPO}")
        level = m.get("level")
        if repo == RESEARCH_REPO and level != "experimental" and m.get("id") not in LEGACY_RESEARCH_MIGRATION:
            err(path, f"methods in {RESEARCH_REPO} must be experimental (migrate to {CERTIFIER_REPO} for {level})")
        if level == "verified":
            if m.get("mode") not in MODES:
                err(path, f"verified methods need mode in {sorted(MODES)}")
            if not lean.get("spec") or not lean.get("correctness"):
                err(path, "verified methods need lean.spec and lean.correctness")
            if not m.get("conformance"):
                err(path, "verified methods need at least one conformance test")
        elif level == "specified":
            if not lean.get("spec"):
                err(path, "specified methods need lean.spec")
            if not m.get("not_verified_because"):
                err(path, "specified methods must say why they are not verified (not_verified_because)")
        elif level == "experimental" and lean.get("correctness"):
            err(path, "an experimental method with a correctness theorem should be specified or verified")
        check_lean(path, lean.get("spec", []) + lean.get("correctness", []))

    for path, g in guarantees.items():
        check_common(path, g, GUARANTEE_KEYS)
        uses = [by_id.get(u) for u in g.get("uses", [])]
        for u, m in zip(g.get("uses", []), uses):
            if m is None:
                err(path, f"unknown method '{u}'")
        known = [m for m in uses if m]
        if known and g.get("level") in LEVELS:
            floor = min(LEVELS.index(m["level"]) for m in known)
            if LEVELS.index(g["level"]) > floor:
                err(path, f"level '{g['level']}' exceeds its weakest method ('{LEVELS[floor]}')")
        needed = {a for m in known for a in m.get("assumptions", [])}
        for a in sorted(needed - set(g.get("assumptions", []))):
            err(path, f"assumption '{a}' of a used method is not declared")
        if not (ROOT / "specs/claims/README.md").read_text().count(f"`{g.get('claim')}`"):
            err(path, f"claim type '{g.get('claim')}' is not in specs/claims/README.md")
        check_lean(path, g.get("lean", {}).get("instances", []))

    for f in sorted((certifier / "methods").rglob("*") if certifier else []):
        if f.suffix in {".py", ".lean", ".ts", ".rs"} and f.resolve() not in covered:
            errors.append(f"{CERTIFIER_REPO}: {f.relative_to(certifier)}: not covered by any catalog/methods manifest "
                          "(every method needs a level)")
    return errors, methods, guarantees, unchecked


def table(methods, guarantees):
    rows = ["| Level | Method | Mode | Kind | Lean correctness |", "| --- | --- | --- | --- | --- |"]
    order = sorted(methods.items(), key=lambda kv: (-LEVELS.index(kv[1]["level"]), kv[1]["id"]))
    for path, m in order:
        thm = ", ".join(f"`{n.rsplit('.', 1)[-1]}`" for n in m.get("lean", {}).get("correctness", [])[:2]) or "none"
        rows.append(f"| **{m['level']}** | [{m['name']}](methods/{path.name}) | {m.get('mode', '-')} | {m['kind']} | {thm} |")
    rows += ["", "| Level | Guarantee | Uses | Assumptions |", "| --- | --- | --- | --- |"]
    for path, g in guarantees.items():
        rows.append(f"| **{g['level']}** | [{g['name']}](guarantees/{path.name}) | {', '.join(g['uses'])} | {', '.join(g['assumptions'])} |")
    return "\n".join(rows)


def main():
    errors, methods, guarantees, unchecked = check()
    readme = ROOT / "catalog/README.md"
    text = readme.read_text(encoding="utf-8")
    start, end = text.index(TABLE_START) + len(TABLE_START), text.index(TABLE_END)
    fresh = text[:start] + "\n" + table(methods, guarantees) + "\n" + text[end:]
    if "--write" in sys.argv:
        readme.write_text(fresh, encoding="utf-8")
    elif fresh != text:
        errors.append("catalog/README.md table is stale: run tests/regression/check_catalog.py --write")
    for e in errors:
        print(f"[FAIL] {e}")
    if errors:
        return 1
    for repo in sorted(unchecked):
        print(f"[SKIP] paths in {repo}: no checkout (set {ALL_CHECKOUTS[repo]})")
    counts = {lvl: sum(m["level"] == lvl for m in methods.values()) for lvl in reversed(LEVELS)}
    print(f"[OK] {len(methods)} methods ({counts}), {len(guarantees)} guarantees")
    return 0


if __name__ == "__main__":
    sys.exit(main())
