"""OpenTheory Python SDK: `verify(bundle)` returns a Report (see opentheory_verifier.engine).

Certifier producers (`open-theory-org/open-theory-certifier`) are never importable from here.
"""
from opentheory_verifier.engine import Report, core_root, spec_root, verify

__all__ = ["verify", "Report", "core_root", "spec_root"]
