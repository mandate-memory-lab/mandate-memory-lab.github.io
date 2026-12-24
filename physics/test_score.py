"""Executable invariants for the public NGH exercise."""
import hashlib
import unittest
from decimal import Decimal as D
from unittest.mock import patch
import score


class Evidence(unittest.TestCase):
    def test_packaged_checksums(self):
        for line in (score.HERE / "SHA256SUMS.txt").read_text().splitlines():
            expected, name = line.split("  ")
            self.assertEqual(expected, hashlib.sha256((score.HERE / name).read_bytes()).hexdigest())

    def test_replay_every_span(self):
        projections, _, _ = score.observations()
        self.assertEqual(24, len(projections))
        for (shape, support, mesh, jaw), row in projections.items():
            self.assertEqual(support == "free" and jaw == "1.10", D(row["signed_mm"]) < 0)

    def test_control_and_support(self):
        p, _, _ = score.observations()
        self.assertEqual(D("0.55"), D(score.rows("control")[0]["omitted_mm"]))
        self.assertEqual("-0.055908", p["A", "free", "0.36", "1.10"]["signed_mm"])
        self.assertEqual("0.011907", p["A", "fixed", "0.36", "1.10"]["signed_mm"])
        self.assertEqual("0.544092", p["A", "free", "0.36", "1.70"]["signed_mm"])

    def test_wrong_depth(self):
        original = score.rows
        def changed(name):
            rows = original(name)
            if name == "depth":
                rows[0]["limiting_depth_mm"] = "0.00"
            return rows
        with patch.object(score, "rows", changed):
            with self.assertRaisesRegex(ValueError, "limiting depth"):
                score.observations()

    def test_phase_totals(self):
        _, _, paths = score.observations()
        for v in ("A", "B"):
            for s in ("fixed", "free"):
                a, b = [paths[v, s, p] for p in ("through_handoff", "guide")]
                self.assertEqual(133, int(a["samples"]) + int(b["samples"]))
                self.assertEqual((0,11), (int(a["flagged"]),int(b["flagged"])))

    def test_relative_change(self):
        self.assertEqual(D("1"),score.change(D("5"),D("5.05")))
        key = score.answers()
        self.assertIn("0.026%", key["M1"]["reading"])
        self.assertIn("27.339%", key["M2"]["reading"])


class Submission(unittest.TestCase):
    def setUp(self):
        self.submission = score.template()
        expected = score.answers()
        for name, entry in self.submission["answers"].items():
            entry.update({k:expected[name][k] for k in ("holds", "check")})

    def test_perfect(self):
        r = score.score(self.submission)
        self.assertEqual([r[x] for x in ("predictions_correct", "direct_checks", "false_reuse", "false_rejection")], [6,6,0,0])

    def test_constant_policy(self):
        for decision in [True, False]:
            for e in self.submission["answers"].values():
                e["holds"] = decision
            r = score.score(self.submission)
            self.assertEqual(3, r["predictions_correct"])
            self.assertEqual(3, r["false_reuse"] if decision else r["false_rejection"])
            self.assertEqual(0, r["false_rejection"] if decision else r["false_reuse"])

    def test_independent_measures(self):
        self.submission["answers"]["B1"]["check"] = "width"
        r = score.score(self.submission)
        self.assertEqual((6, 5), (r["predictions_correct"], r["direct_checks"]))

    def test_reject_nonboolean(self):
        for value in (0,1,"true",None):
            self.submission["answers"]["B1"]["holds"] = value
            with self.assertRaises(ValueError):
                score.score(self.submission)

    def test_incomplete(self):
        del self.submission["answers"]["M1"]
        with self.assertRaises(ValueError):
            score.score(self.submission)

    def test_invalid_check(self):
        self.submission["answers"]["M2"]["check"] = "width"
        with self.assertRaises(ValueError):
            score.score(self.submission)

    def test_duplicate(self):
        with self.assertRaises(ValueError):
            score.unique([("P1", True), ("P1", False)])

    def test_template_roundtrip(self):
        self.assertEqual(score.template(), score.load(score.HERE/"template.json"))


if __name__ == "__main__":
    unittest.main()
