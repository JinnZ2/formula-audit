"""README claim register: concrete examples in README.md, bound to behaviour.

Status: a register of README sentences that state a concrete, runnable result,
each paired with a check of what the code does. It fails if a quoted sentence
leaves the README (the prose changed: update the register) or if the code no
longer does what the sentence says (the code or the prose is wrong). Not
established: that every concrete example in the README is registered. Run

    python3 tests/test_readme_claims.py --hunt

to list README lines that look like concrete examples and are not covered by
any registered quote. Those lines are UNCHECKED, not wrong. The hunt's
selection rule is a heuristic (PROPOSED); it can miss examples and flag prose.
Co-authored. Stdlib only.
"""
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from numcheck import check_point, read_json  # noqa: E402
from unitaudit import check_formula  # noqa: E402
from glyph import read_environment  # noqa: E402
from infer import rank, record_sha  # noqa: E402
from numcheck import check_all  # noqa: E402
from kernel.bridge import prove  # noqa: E402
from tests.test_glyph import World  # noqa: E402  (real branch 1 / 2b / 4 reports)

README = ROOT / "README.md"


def norm(text):
    """Collapse whitespace so wrapped README lines match a one-line quote."""
    return re.sub(r"\s+", " ", text).strip()


def val(value, unit="1"):
    return {"value": value, "unit": unit, "status": None}


def point(formula, tolerance, **values):
    return check_point({"formula": formula, "tolerance": tolerance, "values": values})


def units(formula, **symbols):
    return check_formula({"formula": formula, "symbols": symbols})["verdict"]


def cli(*args):
    return subprocess.run([sys.executable, "-m", *args], cwd=ROOT,
                          capture_output=True, text=True).returncode


def kernel_on(text):
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "t.mm"
        p.write_text(text)
        return cli("kernel", "check", str(p))


def tiers(r):
    return [t["predicted_verdict"] for t in r["tiers"][:2]]


def in_world(fn):
    """Run fn on a fresh World (temporary folder of real reports), then clean up."""
    w = World()
    try:
        return fn(w)
    finally:
        w.close()


def mixed_example():
    r = point("y = x", "0.1", y=val(0), x=val([0, 1]))
    b = r["bisection"]
    return (r["verdict"], bool(b["pieces_that_hold"]), bool(b["pieces_that_fail"]),
            "holds_elsewhere" in json.dumps(r))


def gain_missing(w):
    c = w.case("SOLVE", refs=[w.ref("2b", 0, 6, "1/2"), w.ref("4", 0, 6, "3")])
    del c["gain"]
    r = w.run(c)
    return r["verdict"], "gain undeclared" in r["void_reason"]


def analogy(w):
    refs = [w.ref("1", i, 1) for i in range(3)] + [w.ref("2b", 0, 2), w.ref("4", 0, 3)]
    shared = read_environment(refs, w.dir)["features"]["shared_dims"]
    c = w.case(refs=refs, energy_budget={"available": "30", "reserve": "1"},
               time_budget={"available": "30", "reserve": "1"})
    first = w.run(c)["log"][1]["chosen"]
    p = next(p for p in w.proposals()["proposals"]
             if p["glyph"]["tool"] == "dimensional_analogy")
    return len(shared), shared[0]["dimension"], first, (p["lhs"], p["rhs"]), p["status"]


def mixed_region(w):
    feats = lambda refs: read_environment(refs, w.dir)["features"]["mixed_region"]
    return (w.reports["2b"]["records"][0]["verdict"], len(feats([w.ref("2b", 0, 1)])),
            w.reports["2b"]["records"][1]["verdict"], len(feats([w.ref("2b", 1, 1)])))


def seam(w):
    ev = {"id": "e", "type": "direct", "hypothesis": "boundary_probe", "lr": "5",
          "provenance": "p", "shared_ancestry": [], "status": "OBSERVED"}
    w.run(w.case("SOLVE", evidence=[ev]))
    data = w.proposals()
    rep = prove(w.dir / "proposals.json")
    return (data["proposals"][0]["rhs"], rep["counts"]["VOID"],
            "no numeral" in rep["records"][0]["reason"],
            all(q["status"] == "PROPOSED" for q in data["questions"]),
            w.proposals()["proposals"][0]["status"])


def hyp(i, prior):
    return {"id": i, "prior": prior, "prior_source": "stated", "prior_flag": None}


def declared_check():
    ev = {"id": "e", "type": "direct", "hypothesis": "a", "lr": "4", "provenance": "p",
          "shared_ancestry": [], "status": "OBSERVED", "check": {"branch": "2b", "verdict": "HOLDS"}}
    h = rank({"hypotheses": [hyp("a", "1/2"), hyp("b", "1/2")], "evidence": [ev]})["hypotheses"][0]
    return h["status"], h["status_reason"].startswith("CHECK_UNVERIFIED")


def re_read_check():
    """A real rigorous 2b HOLDS record lifts; a FAILS record and a --fast HOLDS do not."""
    v = lambda x, u: {"value": x, "unit": u}  # noqa: E731
    rep = check_all([
        {"formula": "F = m*a", "values": {"F": v("7.5", "N"), "m": v("2.5", "kg"), "a": v(3, "m/s**2")}},
        {"formula": "F = m*a", "values": {"F": v("8", "N"), "m": v("2.5", "kg"), "a": v(3, "m/s**2")}},
        {"formula": "y = x", "tolerance": "0.5", "fast": True,
         "values": {"y": v("1.0", "m"), "x": v("1.1", "m")}}], "checks.json")
    out = []
    with tempfile.TemporaryDirectory() as d:
        (Path(d) / "r.json").write_text(json.dumps(rep))
        for i, rec in enumerate(rep["records"]):
            ref = {"branch": "2b", "file": "r.json", "record": i, "sha256": record_sha(rec)}
            ev = {"id": "e", "type": "direct", "hypothesis": "a", "lr": "4", "provenance": "p",
                  "shared_ancestry": [], "status": "OBSERVED", "check_ref": ref}
            h = rank({"hypotheses": [hyp("a", "1/2"), hyp("b", "1/2")], "evidence": [ev]},
                     base_dir=d)["hypotheses"][0]
            out.append((rec["verdict"], h["status"]))
    return out


def physical_base_exits():
    """Exercise all four exit codes (0 PASS, 1 FAIL, 3 VOID, 2 usage) via CLI."""
    cases = json.loads((ROOT / "physical_base_cases.json").read_text(encoding="utf-8"))
    k3 = next(t for t in cases["terms"] if t["id"] == "K3-constructed")
    bad = json.loads(json.dumps(k3))
    bad["questions"]["Q1_physical_flow"]["flows"][0]["unit"] = "USD"
    with tempfile.TemporaryDirectory() as d:
        pass_f = Path(d) / "pass.json"
        fail_f = Path(d) / "fail.json"
        pass_f.write_text(json.dumps({"schema": cases["schema"], "terms": [k3]}), encoding="utf-8")
        fail_f.write_text(json.dumps({"schema": cases["schema"], "terms": [bad]}), encoding="utf-8")
        return [cli("physical_base", "check", str(pass_f)),
                cli("physical_base", "check", str(fail_f)),
                cli("physical_base", "check", "physical_base_cases.json"),
                cli("physical_base")]


# Registered 2026-12-14: the 7 exit-code lines the 2026-12-08 hunt surfaced. Each
# helper runs the CLI the README line names and returns the exit codes it gave.
def kernel_check_exits():
    """0 PASS, 1 a located FAIL, 3 a theorem VOID, 3 a file VOID, 2 usage."""
    prop = (ROOT / "tests" / "data" / "prop.mm").read_text()
    fail = prop.replace("  wp wp ax-1\n", "  wp wq ax-1\n", 1)     # one wrong step
    void = prop.replace("mp mp $.", "mp ? $.")                       # a "?" step
    assert fail != prop and void != prop, "prop.mm changed: re-make the variants"
    out = [cli("kernel", "check", "tests/data/prop.mm")]
    for text in (fail, void, "$[ other.mm $]\n"):                   # include: file VOID
        out.append(kernel_on(text))
    return out + [cli("kernel")]


SEAM_CHECKS = [
    {"formula": "x*x = x**2", "tolerance": "0", "values": {"x": {"value": [0, 1], "unit": "m"}}},
    {"formula": "sqrt(x)**2 = x", "values": {"x": {"value": [1, 2], "unit": "m**2"}}}]


def numcheck_json(path, *extra):
    r = subprocess.run([sys.executable, "-m", "numcheck", "check", str(path), "--json", *extra],
                       cwd=ROOT, capture_output=True, text=True)
    return r.returncode, json.loads(r.stdout)


def proved_identity_stays_undecided():
    """numcheck x*x = x**2 on [0, 1] at tolerance 0, its candidate proved by the kernel,
    then numcheck again: the record reads UNDECIDED (exit 3) both times."""
    from kernel.bridge import entry_id
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        (d / "c.json").write_text(json.dumps(SEAM_CHECKS[:1]))
        rc1, rep1 = numcheck_json(d / "c.json", "--proposals", str(d / "proposals.json"))
        entry = json.loads((d / "proposals.json").read_text())["proposals"][0]
        (d / "proofs").mkdir()
        (d / "proofs" / f"{entry_id(entry)[0]}.mm").write_text(
            (ROOT / "tests" / "data" / "proofs" / "x_times_x.mm").read_text())
        cli("kernel", "prove", str(d / "proposals.json"))
        entry = json.loads((d / "proposals.json").read_text())["proposals"][0]
        rc2, rep2 = numcheck_json(d / "c.json")
        return (rc1, rep1["records"][0]["verdict"], entry["status"], entry["routes"],
                rc2, rep2["records"][0]["verdict"])


def kernel_prove_exits():
    """0 every entry DERIVED, 3 one still PROPOSED (NO_PROOF), 1 a wrong proof, 2 usage."""
    from kernel.bridge import entry_id
    proof = (ROOT / "tests" / "data" / "proofs" / "x_times_x.mm").read_text()
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        (d / "c.json").write_text(json.dumps(SEAM_CHECKS))
        cli("numcheck", "check", str(d / "c.json"), "--proposals", str(d / "proposals.json"))
        sq, sqrt = json.loads((d / "proposals.json").read_text())["proposals"]
        (d / "only_sq.json").write_text(json.dumps({"proposals": [sq]}))
        (d / "proofs").mkdir()
        (d / "proofs" / f"{entry_id(sq)[0]}.mm").write_text(proof)
        out = [cli("kernel", "prove", str(d / "only_sq.json"), "--proofs", str(d / "proofs"),
                   "--dry-run"),
               cli("kernel", "prove", str(d / "proposals.json"), "--dry-run")]
        (d / "proofs" / f"{entry_id(sqrt)[0]}.mm").write_text(proof)   # proves x*x, not sqrt
        out.append(cli("kernel", "prove", str(d / "proposals.json"), "--dry-run"))
    return out + [cli("kernel", "prove")]


def glyph_step_exits(w):
    """0 every step done; 3 a step VOID; 3 the case VOID before any step; 2 usage."""
    f = w.dir / "case.json"
    f.write_text(json.dumps(w.case()))
    out = [cli("glyph", "step", str(f), "--steps", "2", "--dry-run")]
    for missing in ("purpose", "now"):        # purpose: step 1 VOID; now: case VOID
        c = w.case()
        del c[missing]
        f.write_text(json.dumps(c))
        out.append(cli("glyph", "step", str(f), "--dry-run"))
    return out + [cli("glyph")]


def wordslots_exits():
    """0 PASS only; 3 DEGRADED / VOID / UNDECIDED, each without a FAIL; 1 claims.json
    as shipped (one FAIL among them); 2 usage."""
    room = {"text": "room standard", "value": ["298", "301"], "unit": "K", "is": "room"}
    cases = [
        {"word": "safe", "slots": {"x1": "the bridge", "x2": "collapse under a 3 t load",
                                   "x3": "pedestrians"},
         "evidential": "hearsay", "source_id": "a neighbour", "sense": "PROTECTED"},
        {"word": "safe", "slots": {"x1": "the bridge"}, "evidential": "opinion",
         "source_id": "example", "sense": "PROTECTED"},
        {"word": "cosy", "slots": {"x1": "the room"}},
        {"word": "warm", "slots": {"x1": "the room", "x2": room}, "evidential": "observed",
         "reading": "PHYSICAL", "source_id": "thermometer reading"}]
    out = []
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "c.json"
        for c in cases:
            f.write_text(json.dumps({"claims": [c]}))
            r = subprocess.run([sys.executable, "-m", "wordslots", "check", str(f), "--json"],
                               cwd=ROOT, capture_output=True, text=True)
            out.append((r.returncode, json.loads(r.stdout)["records"][0]["verdict"]))
    return out + [(cli("wordslots", "check", "claims.json"), None), (cli("wordslots"), None)]


def infer_rank_exits():
    """0 case_snow.json; 3 a VOID case (one rival); 3 a VOID evidence record; 2 usage."""
    rumour = {"id": "e", "type": "rumour", "hypothesis": "a", "lr": "2", "provenance": "p",
              "shared_ancestry": [], "status": "OBSERVED"}
    out = [cli("infer", "rank", "case_snow.json")]
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "c.json"
        for case in ({"hypotheses": [hyp("only", "1")]},
                     {"hypotheses": [hyp("a", "1/2"), hyp("b", "1/2")], "evidence": [rumour]}):
            f.write_text(json.dumps(case))
            out.append(cli("infer", "rank", str(f)))
        f.write_text("not json")
        out.append(cli("infer", "rank", str(f)))
    return out + [cli("infer")]


def infer_never_exits_1():
    """The codes infer gives over the runs above, and whether its CLI has a path to 1."""
    src = (ROOT / "infer" / "__main__.py").read_text()
    return sorted(set(infer_rank_exits())), bool(re.search(r"return\s+1\b|else 1\b", src))


# (id, quote from README.md, observed(), expected). The quote is matched after
# whitespace is collapsed, so it may span wrapped lines.
CLAIMS = [
    ("constant-fold",
     "so (1e16 + 1) - 1e16 = 1 is exact at every tier (HOLDS, rigorous; no prediction)",
     lambda: (lambda r: (r["verdict"], r["rigorous"], tiers(r)))(
         point("y = (1e16 + 1) - 1e16", "0", y=val(1))),
     ("HOLDS", True, [None, None])),
    ("float-mispredicts-with-symbols",
     "y = ((a + b) - a)*c with a = 1e16, b = 3, c = 1e10, y = 3e10 holds exactly, "
     "but binary64 reads (1e16 + 3) - 1e16 as 4 and the float tier predicts FAILS; "
     "Decimal predicts HOLDS, the interval tier confirms HOLDS",
     lambda: (lambda r: (r["verdict"], r["deciding_tier"], tiers(r)))(
         point("y = ((a + b) - a)*c", "1", y=val("3e10"), a=val("1e16"), b=val(3),
               c=val("1e10"))),
     ("HOLDS", "interval", ["FAILS", "HOLDS"])),
    ("guard-without-scale-factor",
     'without the factor c the guard reads (a + b) - a as "too close to call"',
     lambda: point("y = (a + b) - a", "0.25", y=val(1), a=val("1e16"), b=val(1))
     ["tiers"][0]["outcome"],
     "too close to call"),
    ("dependency-problem",
     "on interval inputs an identity still reads UNDECIDED: x*x = x**2 on "
     "x in [0, 1] is UNDECIDED at tolerance 0",
     lambda: point("x*x = x**2", "0", x=val([0, 1], "m"))["verdict"],
     "UNDECIDED"),
    ("dependency-problem-with-tolerance",
     "With a tolerance > 0 it reads HOLDS via bisection, if the depth allows.",
     lambda: point("x*x = x**2", "0.05", x=val([0, 1], "m"))["verdict"],
     "HOLDS"),
    ("decimals-read-exactly",
     "Numbers are read exactly as written: 0.1 is one tenth.",
     # JSON numbers, as in checks.json, read through read_json; a Python float
     # handed to check_point directly is refused (test_a_binary_float_is_refused)
     lambda: check_point(read_json(
         '{"formula": "c = a + b", "tolerance": 0, "values": {'
         '"a": {"value": 0.1, "unit": "m"}, "b": {"value": 0.2, "unit": "m"}, '
         '"c": {"value": 0.3, "unit": "m"}}}'))["verdict"],
     "HOLDS"),
    ("unknown-units-void-today",
     "km, eV and degC are not in the unit table, so a check using them comes back "
     "VOID (unknown unit), not PASS.",
     lambda: [units("x = y", x="km", y="m"), units("E = q", E="eV", q="J"),
              units("T = U", T="degC", U="K")],
     ["VOID", "VOID", "VOID"]),
    ("torque-reads-as-energy",
     "rad, torque and energy already read alike today.",
     lambda: units("E = F*r", E="J", F="N", r="m"),
     "PASS"),
    ("symbolic-exponent-void",
     "on a base with a dimension, k must be a literal number, else VOID",
     lambda: units("y = x**n", y="m", x="m", n="1"),
     "VOID"),
    ("exp-argument-dimensionless",
     "exp log sin cos tan (x) x dimensionless",
     lambda: [units("N = N0*exp(t)", N="1", N0="1", t="s"),
              units("N = N0*exp(t/tau)", N="1", N0="1", t="s", tau="s")],
     ["FAIL", "PASS"]),
    ("unitaudit-exit-codes",
     "exit 0 all PASS | 1 any FAIL | 3 VOID, no FAIL | 2 usage",
     lambda: [cli("unitaudit", "check", "formulas.json"), cli("unitaudit")],
     [1, 2]),
    ("numcheck-exit-codes",
     "# exit 0 all HOLDS / BOTH_HOLD | 1 any FAILS / ONE_FAILS | 3 MIXED, UNDECIDED or VOID, "
     "none failed | 2 usage",
     lambda: [cli("numcheck", "check", "checks.json"), cli("numcheck")],
     [1, 2]),
    ("kernel-include-void",
     "include statements ($[ $]): file-level VOID",
     lambda: kernel_on("$[ other.mm $]\n"),
     3),
    # Registered 2026-11-19. The first guards the drift that got past the register:
    # mixed results once carried bisection.holds_elsewhere; on main they read MIXED.
    ("mixed-both-kinds-listed",
     "pieces that HOLD and pieces that FAIL -> MIXED (both kinds listed)",
     mixed_example,
     ("MIXED", True, True, False)),
    ("branch1-three-verdicts",
     "unitaudit/ BUILT: dimension check, PASS / FAIL / VOID",
     lambda: [units("E = F*r", E="J", F="N", r="m"),
              units("N = N0*exp(t)", N="1", N0="1", t="s"),
              units("x = y", x="km", y="m")],
     ["PASS", "FAIL", "VOID"]),
    ("glyph-gain-undeclared",
     'No gain -> VOID ("gain undeclared").',
     lambda: in_world(gain_missing),
     ("VOID", True)),
    ("glyph-dimensional-analogy",
     "dimensional_analogy shared_dims: two branch-1 PASS records with rhs of one = rhs of the",
     lambda: in_world(analogy),
     (1, "L^2 M T^-2", "dimensional_analogy", ("m*c**2", "m*v**2/2"), "PROPOSED")),
    ("glyph-analogy-example-is-false",
     "m*c**2 = m*v**2/2 is what dimensional_analogy proposes from two energy formulas",
     lambda: in_world(analogy)[3],
     ("m*c**2", "m*v**2/2")),
    ("glyph-boundary-probe-needs-mixed",
     "boundary_probe mixed_region: a branch-2b record that is MIXED",
     lambda: in_world(mixed_region),
     ("MIXED", 1, "HOLDS", 0)),
    ("glyph-seam-49-10-void",
     "a candidate with bounds such as 49/10 is VOID at the 2b -> 2a seam "
     "(algebra.mm has numerals 0 to 9 only)",
     lambda: in_world(seam),
     ("1/2", 1, True, True, "PROPOSED")),
    ("infer-one-rival-void",
     "hypotheses (>= 2 rivals; one alone -> VOID)",
     lambda: (lambda r: (r["verdict"], "one alone" in r["void_reason"]))(
         rank({"hypotheses": [hyp("only", "1")], "evidence": []})),
     ("VOID", True)),
    ("infer-declared-check-unverified",
     "Anything else, a merely declared check included: PROPOSED, reason CHECK_UNVERIFIED.",
     declared_check,
     ("PROPOSED", True)),
    ("infer-check-ref-re-read",
     "HOLDS / BOTH_HOLD with rigorous true (2b).",
     re_read_check,
     [("HOLDS", "DERIVED"), ("FAILS", "PROPOSED"), ("HOLDS", "PROPOSED")]),
    # Registered 2026-12-08 alongside widening EXAMPLE to catch exit-code lines.
    ("physical-base-exit-codes",
     "python3 -m physical_base check physical_base_cases.json # exit 0 PASS | 1 FAIL | 3 VOID | 2 usage",
     physical_base_exits,
     [0, 1, 3, 2]),
    # Registered 2026-12-14: the 7 exit-code lines left UNCHECKED by the 2026-12-08 pass.
    ("kernel-check-exit-codes",
     "python3 -m kernel check file.mm [--json] [--limit N] [--until LABEL] [--seconds S] "
     "# exit 0 all read PASS | 1 any FAIL | 3 VOID (theorem or file), no FAIL | 2 usage",
     kernel_check_exits,
     [0, 1, 3, 3, 2]),
    ("proved-identity-still-undecided",
     "a proved identity does not change the check's verdict: the record still reads "
     "UNDECIDED (exit 3) beside a DERIVED proposal",
     proved_identity_stays_undecided,
     (3, "UNDECIDED", "DERIVED", ["polynomial_identity_by_points", "kernel"], 3, "UNDECIDED")),
    ("kernel-prove-exit-codes",
     "python3 -m kernel prove proposals.json [--proofs DIR] [--db FILE.mm] [--json] "
     "[--dry-run] # exit 0 every entry DERIVED, nothing failed or VOID | 1 a kernel FAIL "
     "# 3 no FAIL; a VOID, or an entry still PROPOSED (NO_PROOF) | 2 usage",
     kernel_prove_exits,
     [0, 3, 1, 2]),
    ("glyph-step-exit-codes",
     "# exit 0 every step done | 3 the case or a step is VOID | 2 usage",
     lambda: in_world(glyph_step_exits),
     [0, 3, 3, 2]),
    ("wordslots-exit-codes",
     "python3 -m wordslots check claims.json [--table places.json] [--json] "
     "# exit 0 all PASS | 1 any FAIL | 3 DEGRADED, VOID or UNDECIDED, no FAIL | 2 usage",
     wordslots_exits,
     [(0, "PASS"), (3, "DEGRADED"), (3, "VOID"), (3, "UNDECIDED"), (1, None), (2, None)]),
    ("infer-rank-exit-codes",
     "python3 -m infer rank case_snow.json [--json] [--log FILE] "
     "# exit 0 ranked, every evidence record usable | 3 case VOID or an evidence record "
     "VOID | 2 usage",
     infer_rank_exits,
     [0, 3, 3, 2, 2]),
    ("infer-no-exit-1",
     "exit code 1 not used: nothing in this branch FAILS",
     infer_never_exits_1,
     ([0, 2, 3], False)),
]


class TestReadmeClaims(unittest.TestCase):
    def test_every_quote_is_still_in_the_readme(self):
        text = norm(README.read_text())
        for cid, quote, _, _ in CLAIMS:
            with self.subTest(claim=cid):
                self.assertIn(norm(quote), text,
                              f"{cid}: quote no longer in README.md; the prose changed. "
                              "Re-check the behaviour and update the register.")

    def test_every_quote_matches_behaviour(self):
        for cid, quote, observed, expected in CLAIMS:
            with self.subTest(claim=cid):
                self.assertEqual(observed(), expected,
                                 f"{cid}: README says {quote!r}; the code does otherwise")


VERDICT = re.compile(r"\b(PASS|FAIL|FAILS|VOID|HOLDS|UNDECIDED|MIXED|BOTH_HOLD|ONE_FAILS)\b")
EXAMPLE = re.compile(r"\d.*[=*/+]|[=*/+].*\d|\bkm\b|\beV\b|\bdegC\b|\bexit(?:\s+code)?\s+\d")


def hunt():
    """README lines that look like concrete examples and no quote covers."""
    quotes = [norm(q) for _, q, _, _ in CLAIMS]
    out = []
    for n, line in enumerate(README.read_text().splitlines(), 1):
        body = norm(line)
        if not (VERDICT.search(body) and EXAMPLE.search(body)):
            continue
        if any(body in q or q in body for q in quotes):
            continue
        # a wrapped quote covers a line when a long run of the line is in it
        if any(len(body) > 20 and body[len(body) // 4: len(body) * 3 // 4] in q
               for q in quotes):
            continue
        out.append((n, line.strip()))
    return out


if __name__ == "__main__":
    if "--hunt" in sys.argv:
        rows = hunt()
        print(f"README claim hunt: {len(CLAIMS)} registered, {len(rows)} lines UNCHECKED "
              "(heuristic selection, PROPOSED; unchecked is not wrong)")
        for n, line in rows:
            print(f"  README.md:{n}: {line}")
    else:
        unittest.main()
