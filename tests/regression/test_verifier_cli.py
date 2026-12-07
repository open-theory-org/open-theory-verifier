"""`ot` keeps untrusted code off the verifier's import path and never reports a crash as a verdict."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OT = ROOT / "bin/ot"


def ot(*args, env=None):
    return subprocess.run([sys.executable, str(OT), *args], capture_output=True, text=True, env=env)


class VerifierIsolation(unittest.TestCase):
    def test_sdk_does_not_put_producers_on_path(self):
        code = ("import sys; sys.path.insert(0, %r); import opentheory; "
                "print(any(('methods' in p or 'certifier' in p) for p in sys.path), "
                "'pool_rate_certificate' in sys.modules)"
                % str(ROOT / "src"))
        out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True).stdout
        self.assertEqual(out.split(), ["False", "False"])

    def test_specs_and_catalog_resolve_locally(self):
        sys.path.insert(0, str(ROOT / "src"))
        from opentheory_verifier.engine import assumption_texts, guarantee, spec_root
        self.assertEqual(spec_root(), ROOT)
        texts = assumption_texts()
        self.assertIn("A1-iid", texts)
        g = guarantee("heldout-accuracy-quantized-classifier")
        self.assertEqual(g["level"], "verified")


class ExitCodes(unittest.TestCase):
    def test_missing_bundle_is_a_rejection(self):
        self.assertEqual(ot("verify", "/nonexistent").returncode, 1)

    def test_non_object_certificate_is_a_rejection(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "certificate.json").write_text(json.dumps([1, 2]))
            r = ot("verify", d, "--json")
            self.assertEqual(r.returncode, 1)
            self.assertIn("JSON object", json.loads(r.stdout)["reason"])

    def test_missing_core_is_not_a_verdict(self):
        with tempfile.TemporaryDirectory() as d:
            cert = {
                "format": "opentheory-certificate/0.1",
                "claim": {"type": "heldout-error"},
                "pins": {"lean_toolchain": "leanprover/lean4:v4.35.0"},
            }
            (Path(d) / "certificate.json").write_text(json.dumps(cert))
            env = {**os.environ, "OPENTHEORY_CORE": str(Path(d) / "no-such-core")}
            r = ot("verify", d, env=env)
            self.assertEqual(r.returncode, 2)
            self.assertIn("not a verdict", r.stderr)

    def test_usage_error_is_not_a_verdict(self):
        self.assertEqual(ot("verify").returncode, 2)


if __name__ == "__main__":
    unittest.main()
