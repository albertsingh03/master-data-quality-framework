import sys, unittest
sys.path.insert(0, "src")
from gen import build
from quality import run_rules, PARTY_RULES, MATERIAL_RULES, normalise, similarity, find_duplicates, score_pairs, reconcile, scorecard


class Rules(unittest.TestCase):
    def test_each_rule_flags_its_own_defect(self):
        good = {"id": "1", "tax_id": "12345678901", "postcode": "2000", "phone": "0412345678"}
        self.assertEqual(run_rules([good], PARTY_RULES), {})
        for field, val in (("tax_id", ""), ("tax_id", "123"), ("postcode", "20A0"), ("phone", "041234567")):
            bad = {**good, field: val}
            self.assertIn("1", run_rules([bad], PARTY_RULES), (field, val))

    def test_material_rules(self):
        ok = {"id": "m", "unit": "KG", "group": "VEG", "shelf_days": 7}
        self.assertEqual(run_rules([ok], MATERIAL_RULES), {})
        self.assertIn("m", run_rules([{**ok, "group": "veg"}], MATERIAL_RULES))
        self.assertIn("m", run_rules([{**ok, "shelf_days": -1}], MATERIAL_RULES))


class Dups(unittest.TestCase):
    def test_normalise_ignores_case_spacing_suffix_and_order(self):
        self.assertEqual(normalise("Green Valley Foods Pty Ltd"), normalise("FOODS  VALLEY GREEN P/L"))

    def test_different_companies_with_same_name_but_different_ids_not_matched(self):
        a = {"id": "a", "name": "Green Foods Ltd", "tax_id": "1" * 11, "phone": "0411111111", "postcode": "2000"}
        b = {**a, "id": "b", "tax_id": "2" * 11, "phone": "0422222222"}
        self.assertEqual(find_duplicates([a, b]), [])

    def test_same_company_typo_is_matched(self):
        a = {"id": "a", "name": "Green Valley Foods Pty Ltd", "tax_id": "1" * 11, "phone": "0411111111", "postcode": "2000"}
        b = {**a, "id": "b", "name": "Green Valey Foods Pty Ltd"}
        self.assertEqual(find_duplicates([a, b]), [("a", "b")])

    def test_score_pairs(self):
        s = score_pairs([("a", "b"), ("c", "d")], [("b", "a"), ("e", "f")])
        self.assertEqual((s["precision"], s["recall"]), (0.5, 0.5))


class Recon(unittest.TestCase):
    def test_reconcile_finds_missing_changed_and_total_diff(self):
        src = [{"id": "1", "open_balance": 10.0}, {"id": "2", "open_balance": 20.0}, {"id": "3", "open_balance": 30.0}]
        tgt = [{"id": "1", "open_balance": 10.0}, {"id": "3", "open_balance": 35.0}]
        r = reconcile(src, tgt)
        self.assertEqual((r["missing_in_target"], r["changed"]), (["2"], ["3"]))
        self.assertEqual(r["control_total_diff"], -15.0)

    def test_clean_load_reconciles(self):
        src = [{"id": "1", "open_balance": 1.0}]
        r = reconcile(src, list(src))
        self.assertEqual((r["missing_in_target"], r["changed"], r["control_total_diff"]), ([], [], 0))


class Scored(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.D = build()

    def test_planted_defects_are_all_found_by_rules(self):
        bad = run_rules(self.D["customers"], PARTY_RULES)
        t = self.D["truth"]["customers"]
        self.assertTrue((t["missing"] | t["bad_format"]) <= set(bad))

    def test_no_false_rule_flags_on_clean_records(self):
        bad = run_rules(self.D["customers"], PARTY_RULES)
        t = self.D["truth"]["customers"]
        self.assertEqual(set(bad) - (t["missing"] | t["bad_format"]), set())

    def test_duplicate_detection_quality(self):
        s = score_pairs(find_duplicates(self.D["customers"]), self.D["truth"]["customers"]["duplicates"])
        self.assertGreater(s["precision"], 0.8)
        self.assertGreater(s["recall"], 0.85)

    def test_migration_errors_are_all_caught(self):
        r = reconcile(self.D["customers"], self.D["customers_target"])
        m = self.D["migration_truth"]
        self.assertEqual(set(r["missing_in_target"]), m["dropped"])
        self.assertEqual(set(r["changed"]), m["altered"])

    def test_scorecard_between_zero_and_one(self):
        s = scorecard(self.D["materials"], MATERIAL_RULES)
        self.assertTrue(all(0 <= s[k] <= 1 for k in ("completeness", "validity", "uniqueness")))

    def test_deterministic(self):
        self.assertEqual(build()["customers"], build()["customers"])


if __name__ == "__main__":
    unittest.main()
