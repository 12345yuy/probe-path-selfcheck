import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.selfcheck import (classify_observation, summarize, trust_verdict,
                           verify_path)

VERIFIED = {"via_expected_channel": True,
            "observed_marker": "m1", "expected_marker": "m1"}


class VerifyPathTests(unittest.TestCase):
    def test_bypass_flag(self):
        self.assertEqual(verify_path({"bypass_flag": True})["status"],
                         "bypassed")

    def test_not_via_channel(self):
        self.assertEqual(
            verify_path({"via_expected_channel": False})["status"],
            "bypassed")

    def test_marker_mismatch(self):
        ev = {"via_expected_channel": True,
              "observed_marker": "a", "expected_marker": "b"}
        self.assertEqual(verify_path(ev)["status"], "bypassed")

    def test_verified_with_marker(self):
        self.assertEqual(verify_path(VERIFIED)["status"], "verified")

    def test_verified_channel_only(self):
        self.assertEqual(
            verify_path({"via_expected_channel": True})["status"],
            "verified")

    def test_no_evidence_unverified(self):
        self.assertEqual(verify_path({})["status"], "unverified")
        self.assertEqual(verify_path(None)["status"], "unverified")

    def test_marker_alone_not_verified(self):
        ev = {"observed_marker": "m1", "expected_marker": "m1"}
        self.assertEqual(verify_path(ev)["status"], "unverified")


class TrustTests(unittest.TestCase):
    def test_trusted_only_when_verified(self):
        v = trust_verdict({"value": 1, "path_evidence": VERIFIED})
        self.assertEqual(v["trust"], "trusted")
        self.assertTrue(v["may_conclude"])

    def test_unverified_untrusted(self):
        v = trust_verdict({"value": 1, "path_evidence": {}})
        self.assertEqual(v["trust"], "untrusted")
        self.assertFalse(v["may_conclude"])

    def test_bypassed_untrusted(self):
        v = trust_verdict({"value": 1,
                           "path_evidence": {"bypass_flag": True}})
        self.assertEqual(v["path_status"], "bypassed")
        self.assertFalse(v["may_conclude"])


class ClassifyTests(unittest.TestCase):
    def test_accept_trusted(self):
        out = classify_observation("old", {"value": "new",
                                           "path_evidence": VERIFIED})
        self.assertEqual(out, {"action": "accept", "value": "new",
                               "trust": "trusted"})

    def test_hold_previous_on_untrusted(self):
        out = classify_observation("old", {"value": "new",
                                           "path_evidence": {}})
        self.assertEqual(out["action"], "hold_previous")
        self.assertEqual(out["value"], "old")

    def test_inconclusive_without_previous(self):
        out = classify_observation(None, {"value": "new",
                                          "path_evidence": {}})
        self.assertEqual(out["action"], "inconclusive")
        self.assertIsNone(out["value"])

    def test_summarize(self):
        results = [{"value": 1, "path_evidence": VERIFIED},
                   {"value": 2, "path_evidence": {}},
                   {"value": 3, "path_evidence": {"bypass_flag": True}}]
        self.assertEqual(summarize(results),
                         {"trusted": 1, "untrusted": 2,
                          "may_conclude_any": True})
        self.assertFalse(summarize([])["may_conclude_any"])


class CliTests(unittest.TestCase):
    def _run(self, payload):
        root = Path(__file__).resolve().parent.parent
        with tempfile.NamedTemporaryFile(
                "w", suffix=".json", delete=False) as f:
            json.dump(payload, f)
            name = f.name
        proc = subprocess.run(
            [sys.executable, "-m", "src.cli", name],
            cwd=root, capture_output=True, text=True)
        return proc.returncode, json.loads(proc.stdout)

    def test_cli_trusted_exit_0(self):
        code, out = self._run({"previous_trusted_value": "a",
                               "result": {"value": "b",
                                          "path_evidence": VERIFIED}})
        self.assertEqual(code, 0)
        self.assertEqual(out["action"], "accept")

    def test_cli_untrusted_exit_2(self):
        code, out = self._run({"previous_trusted_value": "a",
                               "result": {"value": "b",
                                          "path_evidence": {}}})
        self.assertEqual(code, 2)
        self.assertEqual(out["action"], "hold_previous")


if __name__ == "__main__":
    unittest.main()
