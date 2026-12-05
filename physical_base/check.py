"""physical_base/check.py -- branch 6. Co-authored. CC0. Stdlib only.

Status: PROPOSED. Passes its own tests within tested scope. Not established:
that the nine questions are the complete set, that a PASS here makes a claim
true, or that the frame list catches every way money gets assumed.

What it checks
--------------
A money term (a price, cost, budget, "it costs X", "funding") is treated as an
unresolved node, not as a unit. It is accepted only after it is re-expressed
in physical units and the questions below are answered. Unanswered = VOID.
Money is never accepted as its own re-expression.

  Q1 physical_flow   which physical flows it stands for: quantity + unit; every
                     unit must resolve in unitaudit's table (energy J, mass kg,
                     time s, area m^2, count 1 ...). A currency unit = FAIL
                     (money re-expressed in money is circular).
  Q2 conversion      currency -> physical rate with place, date and source.
                     Money's value changes with place, date and leverage, so a
                     rate without all three is a frozen equation: VOID.
  Q3 boundary        what is inside / outside the count, and cut_sensitivity:
                     HOLDS / FLIPS / UNTESTED. FLIPS = FAIL (the cut, not the
                     data, decides the result). UNTESTED = VOID.
  Q4 spread          how far the rate moves across places or dates: across +
                     range. Without it, one number stands for many: VOID.
  Q5 supply          physical_supply_exists true / false and who supplies it.
                     Money is a claim on an existing supply, not a substitute
                     for it: false while the claim relies on buying = FAIL.
  Q6 dependencies    the dependency chain counted (single-source parts,
                     maintenance, compute, financing). An empty list must say
                     so with none_found_how; null = VOID.
  Q7 interest        who gains if the term stays unexamined. Declared, not
                     judged. null = VOID.
  Q8 reexpression    the claim restated with no money term, and holds
                     true / false. false = FAIL (the claim does not survive in
                     physical units). null = VOID.
  Q9 without_money   how the same physical result could be produced with no
                     money step. A text answer; "none found" is allowed if it
                     says what was tried. null = VOID.

Frame statements ("money is a coordination system", "a lubricant", "a claim on
labor", "store of value", "it's the best / all we have") are listed as
UNRESOLVED_FRAME: a shared corpus prior repeated across model families, not
evidence. They need Q8 answered with holds true before they carry any weight.

Verdicts per term: FAIL if any FAIL; else VOID if any VOID; else PASS.
PASS means every question was answered in physical units; it does not mean the
claim is true. Exit (CLI): 0 all PASS | 1 any FAIL | 3 VOID, no FAIL | 2 usage.
"""
import re
from pathlib import Path

from unitaudit import UnknownUnit, unit_dim

SCHEMA = "formula-audit/physical_base/1"
STATUS = {"OBSERVED", "DERIVED", "PROPOSED"}
CUT = {"HOLDS", "FLIPS", "UNTESTED"}
CURRENCY = re.compile(
    r"^(USD|EUR|GBP|JPY|CNY|RMB|INR|CAD|AUD|CHF|\$|€|£|¥|dollars?|euros?|yen|yuan|"
    r"credits?|tokens?|points?)$", re.I)
FRAMES = (
    ("coordination", re.compile(r"coordinat\w*\s+(system|tool|mechanism|device)", re.I)),
    ("lubricant", re.compile(r"lubric", re.I)),
    ("claim on labor", re.compile(r"claim\s+on\s+(labou?r|work|resources?)", re.I)),
    ("store of value", re.compile(r"store\s+of\s+value", re.I)),
    ("best/all we have", re.compile(r"\b(best|all|only thing)\s+(that\s+)?we\s+have\b", re.I)),
)

QUESTIONS = ("Q1_physical_flow", "Q2_conversion", "Q3_boundary", "Q4_spread",
             "Q5_supply", "Q6_dependencies", "Q7_interest", "Q8_reexpression",
             "Q9_without_money")


def _missing(obj, keys):
    if not isinstance(obj, dict):
        return list(keys)
    return [k for k in keys if obj.get(k) in (None, "")]


def check_term(t):
    """One money term -> record with verdict PASS / FAIL / VOID and reasons."""
    q = t.get("questions") or {}
    fail, void = [], []

    # Q1 physical flows, every unit physical
    flows = (q.get("Q1_physical_flow") or {}).get("flows") if isinstance(
        q.get("Q1_physical_flow"), dict) else None
    if not flows:
        void.append("Q1 no physical flow named")
    else:
        for f in flows:
            unit = (f or {}).get("unit")
            if not (f or {}).get("quantity"):
                void.append("Q1 flow without a quantity name")
            if isinstance(unit, str) and CURRENCY.match(unit.strip()):
                fail.append(f"Q1 unit {unit!r} is money: circular re-expression")
                continue
            try:
                unit_dim(unit)
            except UnknownUnit as e:
                void.append(f"Q1 unit {unit!r} not in unitaudit's table ({e})")

    m = _missing(q.get("Q2_conversion"), ("rate", "unit", "place", "date", "source"))
    if m:
        void.append(f"Q2 conversion missing {m} (frozen without place/date/source)")

    b = q.get("Q3_boundary")
    m = _missing(b, ("inside", "outside", "cut_sensitivity"))
    if m:
        void.append(f"Q3 boundary missing {m}")
    else:
        cs = b["cut_sensitivity"]
        if cs not in CUT:
            fail.append(f"Q3 cut_sensitivity {cs!r} not in {sorted(CUT)}")
        elif cs == "FLIPS":
            fail.append("Q3 result FLIPS when the boundary moves: the cut decides it")
        elif cs == "UNTESTED":
            void.append("Q3 cut sensitivity UNTESTED")

    m = _missing(q.get("Q4_spread"), ("across", "range"))
    if m:
        void.append(f"Q4 spread missing {m} (one number standing for many)")

    s = q.get("Q5_supply")
    if not isinstance(s, dict) or s.get("physical_supply_exists") is None:
        void.append("Q5 physical supply not established")
    else:
        if s["physical_supply_exists"] is False and t.get("relies_on_purchase", True):
            fail.append("Q5 no physical supply, but the claim relies on buying it")
        if not s.get("supplier"):
            void.append("Q5 supplier not named")

    d = q.get("Q6_dependencies")
    if d is None:
        void.append("Q6 dependency chain not counted")
    elif isinstance(d, dict) and not d.get("chain") and not d.get("none_found_how"):
        void.append("Q6 empty chain without none_found_how")

    if not q.get("Q7_interest"):
        void.append("Q7 who gains if unexamined: not declared")

    r = q.get("Q8_reexpression")
    if not isinstance(r, dict) or not r.get("claim_in_physical_units") \
            or r.get("holds") is None:
        void.append("Q8 claim not restated without money / holds not tested")
    elif r["holds"] is False:
        fail.append("Q8 the claim does not hold once money is removed")

    if not q.get("Q9_without_money"):
        void.append("Q9 no-money route not considered")

    frames = [name for name, rx in FRAMES if rx.search(t.get("claim", ""))]
    frame_ok = isinstance(r, dict) and r.get("holds") is True
    unresolved = [f"UNRESOLVED_FRAME: {name}" for name in frames if not frame_ok]
    void += unresolved

    if t.get("status") not in STATUS:
        void.append(f"status {t.get('status')!r} not in {sorted(STATUS)}")

    verdict = "FAIL" if fail else "VOID" if void else "PASS"
    return {"id": t.get("id"), "claim": t.get("claim"), "money_term": t.get("money_term"),
            "status": t.get("status"), "constructed": bool(t.get("constructed")),
            "verdict": verdict, "fail": fail, "void": void, "frames": frames}


def check_all(data, source="<input>"):
    if data.get("schema") != SCHEMA:
        raise ValueError(f"{source}: schema {data.get('schema')!r} is not {SCHEMA!r}")
    records = [check_term(t) for t in data.get("terms", [])]
    counts = {v: sum(r["verdict"] == v for r in records) for v in ("PASS", "FAIL", "VOID")}
    return {"source": str(Path(source)), "schema": SCHEMA, "counts": counts,
            "records": records}


def exit_code(report):
    c = report["counts"]
    return 1 if c["FAIL"] else 3 if c["VOID"] else 0
