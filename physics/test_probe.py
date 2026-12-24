import unittest
import probe


class OneReading(unittest.TestCase):
    def setUp(self):
        self.prior = dict(hypothesis="Illustrative cause", direction="smaller", positive=False,
                          measurement="An independent range, in mm", falsifier="Zero or more")

    def test_no_blank_hypothesis(self):
        for field in ("hypothesis", "measurement", "falsifier"):
            with self.assertRaises(ValueError):
                probe.observe(dict(self.prior, **{field: "  "}), "span")

    def test_sign_and_direction_agree(self):
        with self.assertRaises(ValueError):
            probe.observe(dict(self.prior, direction="larger"), "force")

    def test_no_label_before_review(self):
        record = probe.observe(self.prior, "force")
        self.assertEqual(set(record), {"version", "prior", "reading"})
        self.assertEqual(record["reading"]["value"], "1.215104")
        self.assertNotIn("-0.055908", str(record))

    def test_indirect_observation_does_not_settle_the_claim(self):
        for c in ("force", "strain", "guide", "repeat", "unavailable"):
            record = probe.observe(self.prior, c)
            audit = probe.review(record, "unresolved", "Recheck the span")
            self.assertTrue(audit["decision_supported_by_reading"])
            self.assertFalse(probe.review(record, "withdraw", "Test")["decision_supported_by_reading"])

    def test_direct_observations(self):
        for c in ("depth", "span"):
            report = probe.review(probe.observe(self.prior,c), "withdraw", "Recheck the edge")
            self.assertTrue(report["sign_correct"])
            self.assertTrue(report["direction_correct"])
            self.assertTrue(report["decision_supported_by_reading"])
            self.assertEqual(probe.audit_file(report), report)

    def test_unknown_request(self):
        self.assertIsNone(probe.observe(self.prior, "unavailable")["reading"]["value"])
        with self.assertRaises(ValueError):
            probe.observe(self.prior, "nonexistent")

    def test_altered_reading(self):
        observation = probe.observe(self.prior, "span")
        observation["reading"]["value"] = "0.550000"
        with self.assertRaises(ValueError):
            probe.review(observation, "retain", "Check again")

    def test_altered_score(self):
        report = probe.review(probe.observe(self.prior, "force"), "unresolved", "Check")
        report["sign_correct"] = False
        with self.assertRaises(ValueError):
            probe.audit_file(report)

    def test_revision_is_distinct_from_prior(self):
        wrong = dict(self.prior, direction="same", positive=True)
        report = probe.review(probe.observe(wrong, "depth"), "withdraw", "Check")
        self.assertFalse(report["sign_correct"])
        self.assertFalse(report["direction_correct"])
        self.assertTrue(report["decision_supported_by_reading"])


if __name__ == "__main__":
    unittest.main()
