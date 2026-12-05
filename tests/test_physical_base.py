"""Branch 6, physical_base: each question fails closed; money never re-expresses money.
Co-authored. Stdlib only."""
import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from physical_base import check_all, check_term, scan  # noqa: E402

CASES = json.loads((ROOT / "physical_base_cases.json").read_text(encoding="utf-8"))
K = {t["id"]: t for t in CASES["terms"]}


def full():
    return copy.deepcopy(K["K3-constructed"])


class Worked(unittest.TestCase):
    def test_cases_verdicts(self):
        rep = check_all(CASES)
        got = {r["id"]: r["verdict"] for r in rep["records"]}
        self.assertEqual(got, {"K1-copper": "VOID", "K2-frame": "VOID",
                               "K3-constructed": "PASS"})

    def test_copper_has_flows_but_nothing_else_answered(self):
        r = check_term(K["K1-copper"])
        self.assertFalse(any(x.startswith("Q1") for x in r["void"]))
        self.assertTrue(any(x.startswith("Q8") for x in r["void"]))

    def test_frame_is_unresolved(self):
        r = check_term(K["K2-frame"])
        self.assertIn("UNRESOLVED_FRAME: coordination", r["void"])
        self.assertIn("UNRESOLVED_FRAME: best/all we have", r["void"])

    def test_constructed_is_marked(self):
        self.assertTrue(check_term(K["K3-constructed"])["constructed"])


class Rules(unittest.TestCase):
    def test_money_as_physical_unit_is_circular(self):
        t = full()
        t["questions"]["Q1_physical_flow"]["flows"][0]["unit"] = "USD"
        r = check_term(t)
        self.assertEqual(r["verdict"], "FAIL")
        self.assertTrue(any("circular" in x for x in r["fail"]))

    def test_unknown_unit_is_void_not_pass(self):
        t = full()
        t["questions"]["Q1_physical_flow"]["flows"][0]["unit"] = "kWh"
        r = check_term(t)
        self.assertEqual(r["verdict"], "VOID")

    def test_conversion_without_place_is_frozen(self):
        t = full()
        t["questions"]["Q2_conversion"]["place"] = None
        self.assertTrue(any("place" in x for x in check_term(t)["void"]))

    def test_cut_that_flips_fails(self):
        t = full()
        t["questions"]["Q3_boundary"]["cut_sensitivity"] = "FLIPS"
        self.assertEqual(check_term(t)["verdict"], "FAIL")

    def test_cut_untested_is_void(self):
        t = full()
        t["questions"]["Q3_boundary"]["cut_sensitivity"] = "UNTESTED"
        self.assertEqual(check_term(t)["verdict"], "VOID")

    def test_no_supply_while_buying_fails(self):
        t = full()
        t["relies_on_purchase"] = True
        t["questions"]["Q5_supply"]["physical_supply_exists"] = False
        self.assertTrue(any("no physical supply" in x for x in check_term(t)["fail"]))

    def test_empty_dependency_chain_needs_how(self):
        t = full()
        t["questions"]["Q6_dependencies"] = {"chain": []}
        self.assertEqual(check_term(t)["verdict"], "VOID")
        t["questions"]["Q6_dependencies"] = {"chain": [], "none_found_how": "walked the shop"}
        self.assertEqual(check_term(t)["verdict"], "PASS")

    def test_claim_that_does_not_survive_reexpression_fails(self):
        t = full()
        t["questions"]["Q8_reexpression"]["holds"] = False
        self.assertEqual(check_term(t)["verdict"], "FAIL")

    def test_frame_clears_only_with_q8_holding(self):
        t = full()
        t["claim"] = "Money is a coordination system for this shop."
        self.assertEqual(check_term(t)["verdict"], "PASS")
        t["questions"]["Q8_reexpression"]["holds"] = None
        r = check_term(t)
        self.assertIn("UNRESOLVED_FRAME: coordination", r["void"])

    def test_each_question_missing_is_void(self):
        for q in K["K3-constructed"]["questions"]:
            t = full()
            t["questions"][q] = None
            self.assertEqual(check_term(t)["verdict"], "VOID", q)

    def test_wrong_schema_refused(self):
        with self.assertRaises(ValueError):
            check_all({"schema": "x", "terms": []})


class Scan(unittest.TestCase):
    def test_scan_finds_money_and_frames(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "note.md"
            p.write_text("It costs $40k.\nMoney is a coordination system.\nplain line\n")
            draft = scan(d)
        self.assertEqual([t["where"]["line"] for t in draft["terms"]], [1, 2])
        self.assertTrue(all(v is None for v in draft["terms"][0]["questions"].values()))
        rep = check_all(draft)
        self.assertEqual(rep["counts"]["VOID"], 2)


class Cli(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run([sys.executable, "-m", "physical_base", *args], cwd=ROOT,
                              capture_output=True, text=True).returncode

    def test_exit_codes(self):
        self.assertEqual(self.run_cli("check", "physical_base_cases.json"), 3)
        self.assertEqual(self.run_cli("bogus"), 2)
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "c.json"
            t = full()
            f.write_text(json.dumps({"schema": CASES["schema"], "terms": [t]}))
            self.assertEqual(self.run_cli("check", str(f)), 0)
            t["questions"]["Q8_reexpression"]["holds"] = False
            f.write_text(json.dumps({"schema": CASES["schema"], "terms": [t]}))
            self.assertEqual(self.run_cli("check", str(f)), 1)


if __name__ == "__main__":
    unittest.main()
