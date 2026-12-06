"""Branch 6, physical_base: each question fails closed; money never re-expresses money.
Co-authored. Stdlib only."""
import copy
import hashlib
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



def access_all(state, gate="CONSTRUCTED: walk to it", gates=None):
    from physical_base.check import NEEDS
    g = gates or (["NONE"] if state == "YES" else ["FEE"])
    return {n: {"without_money": state, "gate": gate, "gates": list(g)} for n in NEEDS}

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

    def test_frame_clears_only_when_q8_tests_that_frame_with_evidence(self):
        t = full()
        t["claim"] = "Money is a coordination system for this shop."
        r = check_term(t)
        self.assertIn("UNRESOLVED_FRAME: coordination", r["void"])
        t["questions"]["Q8_reexpression"]["frame_tested"] = "money as a coordination system"
        self.assertEqual(check_term(t)["verdict"], "PASS")
        t["questions"]["Q8_reexpression"]["holds"] = None
        self.assertIn("UNRESOLVED_FRAME: coordination", check_term(t)["void"])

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


class BypassesFromWOI14(unittest.TestCase):
    """Indus WO-I14 (2026-12-05) got three money terms past the nine questions at 13cb849."""

    def test_f1_whitespace_answers_are_missing(self):
        t = full()
        t["constructed"] = False
        q = t["questions"]
        q["Q2_conversion"] = {k: " " for k in ("rate", "unit", "place", "date", "source")}
        q["Q7_interest"] = " "
        q["Q9_without_money"] = " "
        q["Q8_reexpression"] = {"claim_in_physical_units": " ", "holds": True, "evidence": " "}
        r = check_term(t)
        self.assertEqual(r["verdict"], "VOID")
        for tag in ("Q2", "Q7", "Q8", "Q9"):
            self.assertTrue(any(x.startswith(tag) for x in r["void"]), tag)

    def test_d2_frame_with_unrelated_q8_stays_unresolved(self):
        t = full()
        t["claim"] = "Money is a store of value and the best we have."
        t["questions"]["Q8_reexpression"] = {
            "claim_in_physical_units": "the item needs N joules and M kg", "holds": True,
            "evidence": "physical_base_cases.json"}
        r = check_term(t)
        self.assertIn("UNRESOLVED_FRAME: store of value", r["void"])
        self.assertIn("UNRESOLVED_FRAME: best/all we have", r["void"])

    def test_e1_asserted_pass_without_locators_is_void(self):
        t = full()
        t["constructed"] = False
        t["claim"] = "Worth 12 million a year."
        t["questions"]["Q2_conversion"]["source"] = "industry knowledge"
        t["questions"]["Q8_reexpression"]["evidence"] = "everyone knows"
        r = check_term(t)
        self.assertEqual(r["verdict"], "VOID")
        self.assertTrue(any("Q2 source not held" in x for x in r["void"]))
        self.assertTrue(any("holds asserted without held evidence" in x for x in r["void"]))

    def test_holds_true_without_evidence_is_void(self):
        t = full()
        t["questions"]["Q8_reexpression"].pop("evidence")
        self.assertEqual(check_term(t)["verdict"], "VOID")

    def test_compound_and_symbol_currencies_fail(self):
        for unit in ("INR/kg", "₹", "Rs", "₩", "BTC", "sats", "USD/MWh", "J/USD"):
            t = full()
            t["questions"]["Q1_physical_flow"]["flows"][0]["unit"] = unit
            r = check_term(t)
            self.assertEqual(r["verdict"], "FAIL", unit)
            self.assertTrue(any("circular" in x for x in r["fail"]), unit)

    def test_locator_forms(self):
        from physical_base.check import _has_locator
        for ok in ("physical_base_cases.json", "evidence/README.md"):
            self.assertTrue(_has_locator(ok), ok)
        for bad in (" ", "industry knowledge", None, "everyone knows",
                    "see physical_base/check.py", "tests/test_physical_base.py",
                    "gr7_nonexistent_source.json", "runs/copper_seed0.json",
                    "https://example.org/x", "doi:10.1000/182", "10.1016/j.x.2016.01.001"):
            self.assertFalse(_has_locator(bad), bad)


class BreaksFromWOGR7(unittest.TestCase):
    """GPT-6.2 WO-GR7 (2026-12-05) at 28aeafc."""

    def test_bare_list_q6_is_void(self):
        for d in ([], ["lathe"]):
            t = full()
            t["questions"]["Q6_dependencies"] = d
            self.assertEqual(check_term(t)["verdict"], "VOID", d)
        t = full()
        t["questions"]["Q6_dependencies"] = {"chain": [], "none_found_how": " "}
        self.assertEqual(check_term(t)["verdict"], "VOID")

    def test_invented_repo_paths_are_void(self):
        t = full()
        t["constructed"] = False
        t["questions"]["Q2_conversion"]["source"] = "gr7_nonexistent_source_28aeafc.json"
        t["questions"]["Q8_reexpression"]["evidence"] = "gr7_nonexistent_evidence_28aeafc.json"
        r = check_term(t)
        self.assertEqual(r["verdict"], "VOID")
        self.assertTrue(any("Q2 source not held" in x for x in r["void"]))


class SelfGradingFrames(unittest.TestCase):
    def test_self_grading_phrases_are_unresolved(self):
        for text, name in (("Retain monetary coordination where it works.", "where it works"),
                           ("Money makes unlike goods commensurable.", "commensurable"),
                           ("Divergence is expected between the two.", "divergence is expected"),
                           ("Markets reach allocative efficiency.", "allocative efficiency"),
                           ("The price signal will fix the shortage.", "price signal"),
                           ("Market discipline keeps firms honest.", "market discipline")):
            t = full()
            t["claim"] = text
            self.assertIn(f"UNRESOLVED_FRAME: {name}", check_term(t)["void"], text)


class ClassesFromWOGR8(unittest.TestCase):
    """Indus WO-GR8 (2026-12-05) at 46d9b20: the fixes had closed instances, not classes."""

    HELD = {"path": "evidence/CONSTRUCTED_held_copy_fixture.txt",
            "sha256": hashlib.sha256(
                (ROOT / "evidence/CONSTRUCTED_held_copy_fixture.txt").read_bytes()).hexdigest()}

    def url_term(self, held=None, ev_held=None):
        t = full()
        t["constructed"] = False
        t["questions"]["Q2_conversion"]["source"] = "https://example.invalid/rates-2026-12-06"
        t["questions"]["Q8_reexpression"]["evidence"] = "https://example.invalid/bracket-evidence"
        if held is not None:
            t["questions"]["Q2_conversion"]["held"] = held
        if ev_held is not None:
            t["questions"]["Q8_reexpression"]["evidence_held"] = ev_held
        return t

    def test_n1_url_without_held_copy_is_void(self):
        r = check_term(self.url_term())
        self.assertEqual(r["verdict"], "VOID")
        self.assertTrue(any("Q2 source not held" in x for x in r["void"]))
        self.assertTrue(any("Q8 holds asserted without held evidence" in x for x in r["void"]))

    def test_url_with_held_copy_counts(self):
        self.assertEqual(check_term(self.url_term(self.HELD, self.HELD))["verdict"], "PASS")

    def test_held_copy_must_exist_and_match(self):
        wrong = dict(self.HELD, sha256="0" * 64)
        missing = dict(self.HELD, path="nope/not_here.json")
        for h in (wrong, missing, {"path": " ", "sha256": " "}):
            self.assertEqual(check_term(self.url_term(h, h))["verdict"], "VOID", h)

    def test_n2_zero_width_and_punctuation_are_blank(self):
        for junk in ("\u200b", "\u200b\u200c\ufeff", "\u00a0", "...", "-", "\u3000"):
            t = full()
            q = t["questions"]
            q["Q4_spread"] = {"across": junk, "range": junk}
            q["Q7_interest"] = junk
            q["Q8_reexpression"]["claim_in_physical_units"] = junk
            q["Q9_without_money"] = junk
            r = check_term(t)
            self.assertEqual(r["verdict"], "VOID", repr(junk))
            for tag in ("Q4", "Q7", "Q8", "Q9"):
                self.assertTrue(any(x.startswith(tag) for x in r["void"]), (tag, repr(junk)))

    def test_real_answers_in_any_script_count(self):
        from physical_base.check import _blank
        for ok in ("none", "0", "水", "лом", "40 kg"):  # _blank: any letter/digit; prose uses _no_text
            self.assertFalse(_blank(ok), ok)


class ShapesFromGrokWOGR8(unittest.TestCase):
    """Grok WO-GR8 (2026-12-05) at 46d9b20: Q6 chain None / string passed. Closed as a
    class: every structured slot is type-checked."""

    def q6(self, d):
        t = full()
        t["questions"]["Q6_dependencies"] = d
        return check_term(t)

    def test_q6_chain_must_be_a_list_of_text(self):
        for d in ({"chain": None, "none_found_how": "walked the floor"},
                  {"chain": "lathe maintenance", "none_found_how": "n/a"},
                  {"chain": [" "]}, {"chain": [3]}, {"chain": [None]}):
            self.assertEqual(self.q6(d)["verdict"], "VOID", d)
        self.assertEqual(self.q6({"chain": [], "none_found_how": "walked the shop"})["verdict"], "PASS")

    def test_other_slot_types(self):
        cases = [
            ("Q8_reexpression", "holds", "true"),
            ("Q8_reexpression", "holds", 1),
            ("Q5_supply", "physical_supply_exists", "yes"),
        ]
        for slot, key, val in cases:
            t = full()
            t["questions"][slot][key] = val
            self.assertEqual(check_term(t)["verdict"], "VOID", (slot, key, val))
        t = full()
        t["questions"]["Q1_physical_flow"]["flows"] = {"quantity": "energy", "unit": "J"}
        self.assertEqual(check_term(t)["verdict"], "VOID")
        t = full()
        t["questions"] = [1, 2, 3]
        self.assertEqual(check_term(t)["verdict"], "VOID")


class RelationsFromWOI15(unittest.TestCase):
    """Indus WO-I15 (2026-12-05) at 343b518: N1b held copy unrelated to its URL; N2b "0" answers."""

    def url_term(self, held):
        t = full()
        t["constructed"] = False
        t["questions"]["Q2_conversion"]["source"] = "https://example.invalid/rates-2026-12-06"
        t["questions"]["Q2_conversion"]["held"] = held
        return t

    def sha(self, rel):
        return hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()

    def test_n1b_held_copy_must_contain_its_url(self):
        unrelated = {"path": "physical_base_cases.json", "sha256": self.sha("physical_base_cases.json")}
        r = check_term(self.url_term(unrelated))
        self.assertTrue(any("Q2 source not held" in x for x in r["void"]))

    def test_checker_files_are_not_evidence(self):
        for rel in ("physical_base/check.py", "tests/test_physical_base.py"):
            r = check_term(self.url_term({"path": rel, "sha256": self.sha(rel)}))
            self.assertTrue(any("Q2 source not held" in x for x in r["void"]), rel)

    def test_tied_copy_counts(self):
        rel = "evidence/CONSTRUCTED_held_copy_fixture.txt"
        r = check_term(self.url_term({"path": rel, "sha256": self.sha(rel)}))
        self.assertFalse(any(x.startswith("Q2") for x in r["void"]))

    def test_n2b_digit_answers_are_not_prose(self):
        for junk in ("0", "7", "42", "x", "水"):
            t = full()
            q = t["questions"]
            q["Q4_spread"]["across"] = junk
            q["Q7_interest"] = junk
            q["Q8_reexpression"]["claim_in_physical_units"] = junk
            q["Q9_without_money"] = junk
            r = check_term(t)
            self.assertEqual(r["verdict"], "VOID", junk)
            for tag in ("Q4", "Q7", "Q8", "Q9"):
                self.assertTrue(any(x.startswith(tag) for x in r["void"]), (tag, junk))

    def test_numeric_slots_still_take_numbers(self):
        t = full()
        t["questions"]["Q4_spread"]["range"] = "2.1-2.8"
        self.assertEqual(check_term(t)["verdict"], "PASS")


class RegimeRule(unittest.TestCase):
    """Owner's rule (2026-12-05): monetary, exchange-rate, accounting, banking and governance
    rules change what a currency unit means; a money figure carries its regime."""

    def test_q2_without_regime_is_void(self):
        t = full()
        t["questions"]["Q2_conversion"].pop("regime")
        r = check_term(t)
        self.assertTrue(any("Q2 regime not declared" in x for x in r["void"]))

    def test_undeclared_regime_slot_is_listed(self):
        t = full()
        t["questions"]["Q2_conversion"]["regime"]["accounting"] = "UNDECLARED"
        r = check_term(t)
        self.assertTrue(any("accounting" in x for x in r["void"] if "regime" in x))

    def regs(self, a, b, bridge=None):
        t = full()
        base = dict(t["questions"]["Q2_conversion"]["regime"])
        r1, r2 = dict(base), dict(base)
        r1.update(a)
        r2.update(b)
        t["questions"]["Q4_spread"]["regimes"] = [r1, r2]
        if bridge is not None:
            t["questions"]["Q4_spread"]["bridge"] = bridge
        return check_term(t)

    def test_regime_change_across_dates_needs_a_bridge(self):
        r = self.regs({"exchange_rate": "Bretton Woods peg, 1960"},
                      {"exchange_rate": "floating, 1980"})
        self.assertTrue(any("regime changed across the spread" in x for x in r["void"]))
        r = self.regs({"exchange_rate": "Bretton Woods peg, 1960"},
                      {"exchange_rate": "floating, 1980"},
                      bridge="both re-expressed as tonnes of copper delivered at the same port")
        self.assertFalse(any("regime changed" in x for x in r["void"]))

    def test_same_regime_needs_no_bridge(self):
        r = self.regs({}, {})
        self.assertFalse(any("regime" in x for x in r["void"]))


class TypesFromWOGR10(unittest.TestCase):
    """GPT-6.2 WO-GR10 (2026-12-05): a boolean in a prose slot passed; regimes [] passed."""

    def test_non_string_prose_is_void(self):
        for v in (False, True, 0, 3.5, [], {}, ["x"], {"a": "b"}):
            t = full()
            t["questions"]["Q8_reexpression"]["claim_in_physical_units"] = v
            t["questions"]["Q9_without_money"] = v
            r = check_term(t)
            self.assertEqual(r["verdict"], "VOID", repr(v))

    def test_q7_list_needs_words_in_every_item(self):
        for v in ([], ["0"], ["owners", " "], [False]):
            t = full()
            t["questions"]["Q7_interest"] = v
            self.assertEqual(check_term(t)["verdict"], "VOID", repr(v))
        t = full()
        t["questions"]["Q7_interest"] = ["shop owner", "steel supplier"]
        self.assertEqual(check_term(t)["verdict"], "PASS")

    def test_regimes_need_at_least_two_points(self):
        base = full()["questions"]["Q2_conversion"]["regime"]
        for regs in ([], [dict(base)]):
            t = full()
            t["questions"]["Q4_spread"]["regimes"] = regs
            r = check_term(t)
            self.assertTrue(any("at least two regime objects" in x for x in r["void"]), regs)


class ContentFromWOI16(unittest.TestCase):
    """Indus WO-I16 (2026-12-06) at 1d0ac11: every rule tested a value's shape. N1 five
    two-letter regime strings passed; N2 README.md, which mentions a URL, was accepted as
    the held copy of it. Closed as a class: values taken from a source must be found in
    the held copy, and a held copy of a URL is filed in evidence/."""

    FIX = "evidence/CONSTRUCTED_held_copy_fixture.txt"
    URL = "https://example.invalid/rates-2026-12-06"

    def sha(self, rel):
        return hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()

    def sourced(self):
        t = full()
        t["constructed"] = False
        q2 = t["questions"]["Q2_conversion"]
        q2["source"] = self.URL
        q2["held"] = {"path": self.FIX, "sha256": self.sha(self.FIX)}
        return t

    def test_sourced_values_found_in_copy_pass(self):
        self.assertFalse(any(x.startswith("Q2") for x in check_term(self.sourced())["void"]))

    def test_n1_regime_strings_not_in_copy_are_void(self):
        t = self.sourced()
        t["questions"]["Q2_conversion"]["regime"] = {k: "ab" for k in
            ("monetary_policy", "exchange_rate", "accounting", "banking_regulation", "governance")}
        r = check_term(t)
        self.assertTrue(any("Q2 values not found" in x and "governance" in x for x in r["void"]))

    def test_rate_not_in_copy_is_void(self):
        t = self.sourced()
        t["questions"]["Q2_conversion"]["rate"] = "3.6e6"
        r = check_term(t)
        self.assertTrue(any("Q2 values not found" in x and "rate" in x for x in r["void"]))

    def test_n2_file_that_mentions_a_url_is_not_its_copy(self):
        t = self.sourced()
        url = "https://github.com/JinnZ2/JinnZ2/blob/main/AUDIT_PROTOCOL.md"
        self.assertIn(url, (ROOT / "README.md").read_text(encoding="utf-8"))
        t["questions"]["Q2_conversion"]["source"] = url
        t["questions"]["Q2_conversion"]["held"] = {"path": "README.md", "sha256": self.sha("README.md")}
        t["questions"]["Q8_reexpression"]["evidence"] = url
        t["questions"]["Q8_reexpression"]["evidence_held"] = {"path": "README.md",
                                                              "sha256": self.sha("README.md")}
        r = check_term(t)
        self.assertTrue(any("Q2 source not held" in x for x in r["void"]))
        self.assertTrue(any("Q8 holds asserted without held evidence" in x for x in r["void"]))

    def test_q4_regime_points_need_held_sources(self):
        t = self.sourced()
        base = dict(t["questions"]["Q2_conversion"]["regime"])
        t["questions"]["Q4_spread"]["regimes"] = [dict(base), dict(base)]
        r = check_term(t)
        self.assertTrue(any("Q4 regime points [0, 1]" in x for x in r["void"]))
        held = {"source": self.URL, "held": {"path": self.FIX, "sha256": self.sha(self.FIX)},
                "access": access_all("YES")}
        t["questions"]["Q4_spread"]["regimes"] = [dict(base, **held), dict(base, **held)]
        self.assertFalse(any(x.startswith("Q4") for x in check_term(t)["void"]))

    def test_constructed_terms_are_held_to_no_source(self):
        t = full()
        t["questions"]["Q2_conversion"]["regime"] = {k: "ab" for k in
            ("monetary_policy", "exchange_rate", "accounting", "banking_regulation", "governance")}
        r = check_term(t)
        self.assertEqual(r["verdict"], "PASS")
        self.assertTrue(r["constructed"])


class IdentityFromWOGR11(unittest.TestCase):
    """GPT-6.2 WO-GR11 (2026-12-06) at f2d6e27: a file the record's author wrote, filed in
    evidence/ with the URL and the invented values in it, PASSED. Code cannot tell a
    retrieved copy from a written one. Not closed: made visible. Every held source on a
    sourced record is listed UNVERIFIED, and the CLI tags the PASS."""

    def test_fabricated_copy_passes_but_is_listed_unverified(self):
        rel = "evidence/_test_gr11_fabricated.txt"
        f = ROOT / rel
        url = "https://example.invalid/gr11-source"
        f.write_text(f"NOT A COPY. {url}\nrate 987654321.12345\nlabel GR11 synthetic\n",
                     encoding="utf-8")
        try:
            t = full()
            t["constructed"] = False
            q2 = t["questions"]["Q2_conversion"]
            q2.update(rate="987654321.12345", source=url,
                      held={"path": rel, "sha256": hashlib.sha256(f.read_bytes()).hexdigest()},
                      regime={k: "GR11 synthetic" for k in q2["regime"]})
            r = check_term(t)
            self.assertEqual(r["verdict"], "PASS")
            self.assertTrue(any(x.startswith("Q2: " + rel) and "not authenticated" in x
                                for x in r["unverified"]))
            with tempfile.TemporaryDirectory() as d:
                inp = Path(d) / "in.json"
                inp.write_text(json.dumps({"schema": CASES["schema"], "terms": [t]}),
                               encoding="utf-8")
                out = subprocess.run([sys.executable, "-m", "physical_base", "check", str(inp)],
                                     cwd=ROOT, capture_output=True, text=True).stdout
            self.assertIn("[SOURCES UNVERIFIED]", out)
            self.assertIn("UNVERIFIED Q2: " + rel, out)
        finally:
            f.unlink()

    def test_constructed_records_list_nothing(self):
        self.assertEqual(check_term(full())["unverified"], [])


class BreaksLedger(unittest.TestCase):
    """physical_base/breaks.json: one entry per named break (Indus, 2026-12-06). Every
    test it names exists; every commit it names is in this repo's history (when git is
    available); ids are unique; status is CLOSED or LISTED_UNVERIFIED."""

    LEDGER = json.loads((ROOT / "physical_base" / "breaks.json").read_text(encoding="utf-8"))

    def test_entries_are_well_formed(self):
        ids = [b["id"] for b in self.LEDGER["breaks"]]
        self.assertEqual(len(ids), len(set(ids)))
        for b in self.LEDGER["breaks"]:
            self.assertIn(b["status"], {"CLOSED", "LISTED_UNVERIFIED"}, b["id"])
            for k in ("round", "found_by", "input", "class", "fixed_at"):
                self.assertTrue(b.get(k), (b["id"], k))

    def test_named_tests_exist(self):
        for b in self.LEDGER["breaks"]:
            if b["test"] is None:
                continue
            cls, meth = b["test"].split("::")[1].split(".")
            self.assertTrue(hasattr(globals()[cls], meth), b["id"])

    def test_named_commits_exist(self):
        sh = subprocess.run(["git", "rev-parse", "--is-shallow-repository"], cwd=ROOT,
                            capture_output=True, text=True)
        if sh.returncode != 0:
            self.skipTest("not a git checkout")
        if sh.stdout.strip() == "true":
            # CI checks out with fetch-depth 1: older commits are absent, not wrong
            self.skipTest("shallow clone: history not present")
        for b in self.LEDGER["breaks"]:
            r = subprocess.run(["git", "cat-file", "-e", b["fixed_at"] + "^{commit}"],
                               cwd=ROOT, capture_output=True)
            if r.returncode not in (0, 128):
                self.skipTest("git not usable here")
            if r.returncode == 128 and b"not a git repository" in r.stderr:
                self.skipTest("not a git checkout")
            self.assertEqual(r.returncode, 0, b["id"])


class GatedNeeds(unittest.TestCase):
    """Owner's rule (2026-12-06): a comparison across dates or places declares, per point and
    per need (water, sanitation, food, shelter_or_land, warmth, mobility), whether the need
    was reachable without money and what gates it; needs that moved need an access_bridge.
    Her cases: homestead land (free to 1970s, now bought), toilets (no law in 1950, citations
    now), church meals walked to vs a food shelf reached by car, fuel and insurance."""

    def spread(self, a, b, bridge=None):
        t = full()
        base = dict(t["questions"]["Q2_conversion"]["regime"])
        t["questions"]["Q4_spread"]["regimes"] = [dict(base, access=a), dict(base, access=b)]
        if bridge is not None:
            t["questions"]["Q4_spread"]["access_bridge"] = bridge
        return [x for x in check_term(t)["void"] if "access" in x or "needs" in x]

    def test_undeclared_access_is_void(self):
        v = self.spread(None, access_all("YES"))
        self.assertTrue(any("access to needs not declared" in x and "0:water" in x for x in v))

    def test_blank_gate_is_void(self):
        a = access_all("YES"); a["food"]["gate"] = " "
        self.assertTrue(any("0:food" in x for x in self.spread(a, access_all("YES"))))

    def test_needs_moved_behind_money_need_a_bridge(self):
        old = access_all("YES", "CONSTRUCTED: homestead claim; church meal on foot")
        new = access_all("YES")
        new["shelter_or_land"] = {"without_money": "NO", "gate": "CONSTRUCTED: purchase only",
                                  "gates": ["FEE", "PROPERTY"]}
        new["food"] = {"without_money": "PARTIAL", "gate": "CONSTRUCTED: food shelf, needs a car",
                       "gates": ["VEHICLE", "FUEL", "INSURANCE"]}
        v = self.spread(old, new)
        self.assertTrue(any("moved" in x and "shelter_or_land" in x and "food" in x for x in v))
        self.assertEqual(self.spread(old, new, bridge="CONSTRUCTED: counted as added cost per month"), [])

    def test_same_access_needs_no_bridge(self):
        self.assertEqual(self.spread(access_all("NO", "CONSTRUCTED: fee"),
                                     access_all("NO", "CONSTRUCTED: fee")), [])


class FromWOX5Review(unittest.TestCase):
    """Review of PR #22 at cf36cca (2026-12-06; runner not stated in the paste). Three ways
    past the gated-needs rule: the walk-to-drive move kept YES and changed only the gate;
    a cross-date spread with no regimes list was never asked; a gate of two letters."""

    def spread(self, a, b, bridge=None):
        t = full()
        base = dict(t["questions"]["Q2_conversion"]["regime"])
        t["questions"]["Q4_spread"]["regimes"] = [dict(base, access=a), dict(base, access=b)]
        if bridge is not None:
            t["questions"]["Q4_spread"]["access_bridge"] = bridge
        return [x for x in check_term(t)["void"] if "access" in x or "needs" in x]

    def test_walk_to_drive_moves_food_even_with_yes_both_times(self):
        old = access_all("YES", "CONSTRUCTED: walked to the church meal", ["DISTANCE"])
        new = access_all("YES", "CONSTRUCTED: drove to the food shelf",
                         ["VEHICLE", "FUEL", "INSURANCE"])
        v = self.spread(old, new)
        self.assertTrue(any("moved" in x and "food" in x for x in v))
        self.assertEqual(self.spread(old, new, bridge="CONSTRUCTED: car cost counted"), [])

    def test_cross_date_spread_without_regimes_is_void(self):
        t = full()
        t["questions"]["Q4_spread"] = {"across": "CONSTRUCTED: 1900 and 2020, same place",
                                       "range": "CONSTRUCTED"}
        self.assertTrue(any("crosses dates ['1900', '2020']" in x for x in check_term(t)["void"]))
        t["questions"]["Q4_spread"]["across"] = "CONSTRUCTED: two shops, one date"
        self.assertFalse(any("crosses dates" in x for x in check_term(t)["void"]))

    def test_gates_come_from_the_closed_set(self):
        for bad in (["ab"], [], None, ["NONE", "FEE"], "FEE"):
            a = access_all("YES"); a["water"]["gates"] = bad
            self.assertTrue(any("0:water" in x for x in self.spread(a, access_all("YES"))), bad)


if __name__ == "__main__":
    unittest.main()
