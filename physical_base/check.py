"""physical_base/check.py -- branch 6. Co-authored. CC0. Stdlib only.

Status: PROPOSED. Passes its own tests within tested scope. Not established:
that the nine questions are the complete set, that a PASS here makes a claim
true, or that the frame list catches every way money gets assumed.

THIS IS A LINTER, NOT A VALIDATOR (decided 2026-12-06, after Indus's notes on WO-I16).
Seven break rounds got through the same way: any check that tests the form of a value
is satisfied by a content-free value of the right form (whitespace, zero-width, "0",
"ab", a file that mentions a URL). Tightening form narrows the gap; it never closes it.
A PASS says the record is complete enough to audit. Whether it is answerable to the
world is decided by a reader with the source at full depth, never by this file.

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
evidence. A frame clears only when Q8 names it in `frame_tested`, holds is true and
Q8 carries `evidence` (URL, DOI or repo path); otherwise it stays UNRESOLVED_FRAME.

Form, not truth: an answer with no letter or digit counts as missing; holds:true
needs held evidence; a non-CONSTRUCTED term needs a held Q2 source. Held = an
existing repo path, or a URL/DOI plus a copy in evidence/ bound by sha256 that
contains the URL. Values taken from a source (Q2 rate and regime, each Q4 regime
point) must appear, as written, in the held copy. The checker cannot tell an invented
source from a real one, or whether a copy supports the Q8 claim. A reader has to follow
the locators. A CONSTRUCTED term is held to no source: its PASS shows a shape only.
A held copy's identity cannot be checked offline: its hash is supplied by the record's
author, so a written file and a retrieved copy look the same (GPT WO-GR11). Every held
source on a sourced record is listed UNVERIFIED and the CLI tags the line
[SOURCES UNVERIFIED]; that tag goes away only when a reader compares the copy.

Verdicts per term: FAIL if any FAIL; else VOID if any VOID; else PASS.
PASS means every question was answered in physical units and the answers point at
checkable sources; it does not mean the claim is true or that the sources say what is
claimed. Exit (CLI): 0 all PASS | 1 any FAIL | 3 VOID, no FAIL | 2 usage.
"""
import hashlib
import re
import unicodedata
from pathlib import Path

from unitaudit import UnknownUnit, unit_dim

SCHEMA = "formula-audit/physical_base/1"
STATUS = {"OBSERVED", "DERIVED", "PROPOSED"}
CUT = {"HOLDS", "FLIPS", "UNTESTED"}
CURRENCY = re.compile(
    r"^(USD|EUR|GBP|JPY|CNY|RMB|INR|CAD|AUD|CHF|KRW|BRL|MXN|ZAR|RUB|BTC|ETH|sats?|Rs|"
    r"\$|€|£|¥|₹|₩|₽|₿|dollars?|euros?|yen|yuan|rupees?|pesos?|credits?|tokens?|points?)$",
    re.I)
UNIT_SPLIT = re.compile(r"[\s/*·^()]+|\d+")


def _is_money_unit(unit):
    """True if the unit, or any factor of a compound unit (INR/kg), is a currency."""
    if not isinstance(unit, str):
        return False
    return any(CURRENCY.match(tok) for tok in UNIT_SPLIT.split(unit.strip()) if tok)
FRAMES = (
    ("coordination", re.compile(r"coordinat\w*\s+(system|tool|mechanism|device)", re.I)),
    ("lubricant", re.compile(r"lubric", re.I)),
    ("claim on labor", re.compile(r"claim\s+on\s+(labou?r|work|resources?)", re.I)),
    ("store of value", re.compile(r"store\s+of\s+value", re.I)),
    ("best/all we have", re.compile(r"\b(best|all|only thing)\s+(that\s+)?we\s+have\b", re.I)),
    # self-grading terms: success measured in the unit under test (owner + Kimi WO-K6 audit,
    # 2026-12-05). Each stays UNRESOLVED until scored in physical units against a
    # non-monetary control.
    ("where it works", re.compile(r"\bwhere\s+it\s+works\b", re.I)),
    ("commensurable", re.compile(r"\bcommensura", re.I)),
    ("divergence is expected", re.compile(r"divergence\s+is\s+expected", re.I)),
    ("allocative efficiency", re.compile(r"allocative\s+(efficiency|gains?)", re.I)),
    ("price signal", re.compile(r"price\s+signals?", re.I)),
    ("market discipline", re.compile(r"market\s+discipline", re.I)),
)

QUESTIONS = ("Q1_physical_flow", "Q2_conversion", "Q3_boundary", "Q4_spread",
             "Q5_supply", "Q6_dependencies", "Q7_interest", "Q8_reexpression",
             "Q9_without_money")


def _blank(v):
    """Unanswered = None, or text with no letter or digit in it.

    The class, not the instances: whitespace (Indus WO-I14), zero-width and other
    format characters (Indus WO-GR8, U+200B), punctuation-only answers. An answer
    must carry at least one letter or digit to count as an answer."""
    if v is None:
        return True
    if not isinstance(v, str):
        return False
    return not any(unicodedata.category(c)[0] in "LN" for c in v)


def _no_text(v):
    """A prose answer (who, where, how, what was tried) needs words, not a token.
    Fewer than two letters = not an answer (Indus WO-I15, N2b: "0" passed).
    Numeric slots (rate, range) are not held to this; they use _blank."""
    if not isinstance(v, str):
        # GPT WO-GR10: false / numbers / objects in a prose slot escaped the letter count
        return True
    return _blank(v) or sum(unicodedata.category(c)[0] == "L" for c in v) < 2


INSTRUMENT_DIRS = ("physical_base/", "tests/")

# The rules a money figure was measured under. A currency unit is a frozen equation:
# valid only under the regime that produced it (owner's rule, 2026-12-05). Every regime
# change resets what the unit means, so a figure carries its regime or it is not a measure.
# needs whose access without money a cross-date or cross-place comparison declares
NEEDS = ("water", "sanitation", "food", "shelter_or_land", "warmth", "mobility")
ACCESS = {"YES", "NO", "PARTIAL"}
# what stands between a person without money and the need (WO-X5 review: a free-text gate
# of two letters passed). NONE stands alone.
GATES = {"NONE", "FEE", "LAW", "PERMIT", "DISTANCE", "VEHICLE", "FUEL", "INSURANCE",
         "LICENCE", "ID", "PROPERTY", "MEMBERSHIP", "SCHEDULE"}


def _gates_ok(g):
    if not isinstance(g, list) or not g or not all(x in GATES for x in g):
        return False
    return g == ["NONE"] or "NONE" not in g
REGIME = ("monetary_policy", "exchange_rate", "accounting", "banking_regulation", "governance")


def _regime_gaps(reg):
    """Missing or undeclared regime slots. UNDECLARED is allowed as a value and listed."""
    if not isinstance(reg, dict):
        return list(REGIME)
    return [k for k in REGIME
            if _no_text(reg.get(k)) or str(reg.get(k)).strip().upper() == "UNDECLARED"]


def _missing(obj, keys):
    if not isinstance(obj, dict):
        return list(keys)
    return [k for k in keys if _blank(obj.get(k))]




ROOT = Path(__file__).resolve().parents[1]
URL_OR_DOI = re.compile(r"(https?://\S+|doi:\s*\S+|\b10\.\d{4,9}/\S+)", re.I)
PATH_LOC = re.compile(r"[\w./-]+\.(json|py|md|csv|txt|pdf)\b", re.I)


EVIDENCE_DIR = "evidence/"


def _held_text(held, base, locator=None):
    """A held copy: {"path": repo path, "sha256": hex}. It must exist, hash the same, sit
    in evidence/, and, when it stands for a URL/DOI, contain that exact locator text.
    Returns the copy's text, or None.

    evidence/ only (Indus WO-I16, N2: README.md mentions an AUDIT_PROTOCOL URL, so it was
    accepted as a held copy of that URL). A file that only mentions an address is not a
    copy of it; a copy is filed as one. Whether the copy SAYS what the record claims is
    checked only for the values the record takes from it (rate, regime): see _not_found."""
    if not isinstance(held, dict) or _blank(held.get("path")) or _blank(held.get("sha256")):
        return None
    rel = held["path"].strip().lstrip("./")
    if not rel.startswith(EVIDENCE_DIR) or ".." in Path(rel).parts:
        return None
    f = base / rel
    if not f.is_file():
        return None
    data = f.read_bytes()
    if hashlib.sha256(data).hexdigest() != held["sha256"].strip().lower():
        return None
    text = data.decode("utf-8", "replace")
    if locator is not None and locator.strip() not in text:
        return None
    return text


def _held_ok(held, base, locator=None):
    return _held_text(held, base, locator) is not None


def _source_text(text, held=None, root=None):
    """The text of a source a reader can check, offline, in this repo; None if not held.

    The class, not the instances: a locator counts only if what it points to is
    HELD here. A repo path must exist (GPT WO-GR7: invented file names). A URL or DOI
    cannot be resolved offline, so it counts only with a held copy {path, sha256} in
    evidence/ that exists, matches and contains the URL (Indus WO-GR8, WO-I15, WO-I16)."""
    if not isinstance(text, str):
        return None
    base = Path(root) if root else ROOT
    if URL_OR_DOI.search(text):
        return _held_text(held, base, locator=URL_OR_DOI.search(text).group(0))
    # a repo path counts if it exists and is not the checker's own code or tests
    for m in PATH_LOC.finditer(text):
        rel = m.group(0).lstrip("./")
        f = base / rel
        if f.is_file() and not rel.startswith(INSTRUMENT_DIRS):
            return f.read_bytes().decode("utf-8", "replace")
    return None


def _has_locator(text, held=None, root=None):
    return _source_text(text, held, root) is not None


def _norm(v):
    return " ".join(str(v).split()).casefold()


def _not_found(values, text):
    """Names of the values (dict name -> value) whose text does not appear in the held copy.

    The class, not the instances (Indus WO-I16): every rule so far tested the SHAPE of a
    value (has letters, is a list, is held). N1: five two-letter strings satisfied the
    regime rule; N2: a held copy vouched for a rate it does not contain. A value the record
    takes from a source must be found, as written, in the held copy of that source."""
    t = _norm(text)
    return [k for k, v in values.items() if _norm(v) not in t]


def check_term(t):
    """One money term -> record with verdict PASS / FAIL / VOID and reasons."""
    q = t.get("questions") or {}
    fail, void = [], []
    if not isinstance(q, dict):
        void.append(f"questions must be an object of Q1..Q9, got {type(q).__name__}")
        q = {}

    # Q1 physical flows, every unit physical
    flows = (q.get("Q1_physical_flow") or {}).get("flows") if isinstance(
        q.get("Q1_physical_flow"), dict) else None
    if flows is not None and not (isinstance(flows, list)
                                  and all(isinstance(f, dict) for f in flows)):
        void.append("Q1 flows must be a list of {quantity, unit}")
        flows = None
    elif not flows:
        void.append("Q1 no physical flow named")
    else:
        for f in flows:
            unit = (f or {}).get("unit")
            if _blank((f or {}).get("quantity")):
                void.append("Q1 flow without a quantity name")
            if _is_money_unit(unit):
                fail.append(f"Q1 unit {unit!r} is money: circular re-expression")
                continue
            try:
                unit_dim(unit)
            except UnknownUnit as e:
                void.append(f"Q1 unit {unit!r} not in unitaudit's table ({e})")

    m = _missing(q.get("Q2_conversion"), ("rate", "unit", "place", "date", "source"))
    if m:
        void.append(f"Q2 conversion missing {m} (frozen without place/date/source)")
    q2_text = None
    if not m and not t.get("constructed"):
        q2_text = _source_text(q["Q2_conversion"]["source"], q["Q2_conversion"].get("held"))
        if q2_text is None:
            void.append("Q2 source not held in the repo (an existing path, or a URL/DOI with "
                        "held {path, sha256} in evidence/)")
    if isinstance(q.get("Q2_conversion"), dict):
        reg = q["Q2_conversion"].get("regime")
        g = _regime_gaps(reg)
        if g:
            void.append(f"Q2 regime not declared: {g} (a money figure is valid only "
                        f"under the rules that produced it)")
        if q2_text is not None:
            vals = {"rate": q["Q2_conversion"]["rate"]}
            vals.update({k: reg[k] for k in REGIME if k not in g})
            nf = _not_found(vals, q2_text)
            if nf:
                void.append(f"Q2 values not found in the held source: {nf} (a held copy "
                            f"vouches only for what it contains)")

    b = q.get("Q3_boundary")
    m = _missing(b, ("inside", "outside", "cut_sensitivity"))
    if not m and (_no_text(b.get("inside")) or _no_text(b.get("outside"))):
        m = ["inside/outside need words"]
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
    if not m and _no_text(q["Q4_spread"].get("across")):
        m = ["across needs words"]
    if m:
        void.append(f"Q4 spread missing {m} (one number standing for many)")
    regs = (q.get("Q4_spread") or {}).get("regimes") if isinstance(q.get("Q4_spread"), dict) else None
    # WO-X5 review: a spread "across 1900 and 2020" with no regimes list was never asked about
    # regimes or access. Two or more distinct years named in `across` make it cross-date.
    if regs is None and isinstance(q.get("Q4_spread"), dict) \
            and isinstance(q["Q4_spread"].get("across"), str):
        years = set(re.findall(r"\b(1[5-9]\d\d|20\d\d)\b", q["Q4_spread"]["across"]))
        if len(years) >= 2:
            void.append(f"Q4 spread crosses dates {sorted(years)} with no regimes list: each "
                        f"point needs its regime and its access to needs")
    if regs is not None:
        if not isinstance(regs, list) or len(regs) < 2 \
                or not all(isinstance(x, dict) for x in regs):
            # GPT WO-GR10: [] passed (all() is vacuously true); a comparison needs >= 2 points
            void.append("Q4 regimes must be a list of at least two regime objects, one per "
                        "date/place compared")
        else:
            changed = [k for k in REGIME if len({_norm(x.get(k)) for x in regs}) > 1]
            undeclared = sorted({g for x in regs for g in _regime_gaps(x)})
            if undeclared:
                void.append(f"Q4 regime not declared across the spread: {undeclared}")
            if not t.get("constructed"):
                # each regime point is a figure taken from a source (Indus WO-I16, N1)
                unheld = []
                for i, x in enumerate(regs):
                    txt = _source_text(x.get("source"), x.get("held"))
                    vals = {k: x[k] for k in REGIME if k not in _regime_gaps(x)}
                    if txt is None or _not_found(vals, txt):
                        unheld.append(i)
                if unheld:
                    void.append(f"Q4 regime points {unheld} not found in a held source (each "
                                f"point needs source + held, its values in the copy)")
            if changed and _no_text(q["Q4_spread"].get("bridge")):
                void.append(f"Q4 regime changed across the spread ({changed}): not the same "
                            f"unit unless a bridge says how the figures were made comparable")
            # Owner's rule (2026-12-06): a price series counts what was bought, never the needs
            # that moved from free to paid (land by homestead, a toilet, food from a church
            # meal, walking to it). Each point declares, per need, whether it was reachable
            # without money there and then, and what gates it.
            gaps, moved = [], []
            for i, x in enumerate(regs):
                acc = x.get("access")
                for n in NEEDS:
                    a_ = acc.get(n) if isinstance(acc, dict) else None
                    if not isinstance(a_, dict) or a_.get("without_money") not in ACCESS \
                            or _no_text(a_.get("gate")) or not _gates_ok(a_.get("gates")):
                        gaps.append(f"{i}:{n}")
            if gaps:
                void.append(f"Q4 access to needs not declared {gaps} (per point and need: "
                            f"without_money YES/NO/PARTIAL, gates from {sorted(GATES)}, and "
                            f"the gate in words)")
            else:
                # WO-X5 review (2026-12-06): walk-to-church and drive-to-food-shelf were both
                # "YES"; the movement was in the gate. A need moved if its answer OR its
                # gates changed between points.
                moved = [n for n in NEEDS
                         if len({(x["access"][n]["without_money"],
                                  frozenset(x["access"][n]["gates"])) for x in regs}) > 1]
                if moved and _no_text(q["Q4_spread"].get("access_bridge")):
                    void.append(f"Q4 needs moved behind or out from money across the spread "
                                f"({moved}): the same figure buys a different share of living "
                                f"unless an access_bridge says how that was counted")

    s = q.get("Q5_supply")
    if isinstance(s, dict) and s.get("physical_supply_exists") is not None \
            and not isinstance(s.get("physical_supply_exists"), bool):
        void.append("Q5 physical_supply_exists must be true or false")
        s = None
    if not isinstance(s, dict) or s.get("physical_supply_exists") is None:
        void.append("Q5 physical supply not established")
    else:
        if s["physical_supply_exists"] is False and t.get("relies_on_purchase", True):
            fail.append("Q5 no physical supply, but the claim relies on buying it")
        if _no_text(s.get("supplier")):
            void.append("Q5 supplier not named")

    d = q.get("Q6_dependencies")
    if d is None:
        void.append("Q6 dependency chain not counted")
    elif not isinstance(d, dict):
        # a bare list (empty or not) has no slot for none_found_how (GPT WO-GR7)
        void.append("Q6 must be {chain: [...], none_found_how: ...}, got "
                    f"{type(d).__name__}")
    elif not isinstance(d.get("chain"), list):
        # Grok WO-GR8: chain=None and chain="a string" passed
        void.append(f"Q6 chain must be a list, got {type(d.get('chain')).__name__}")
    elif any(_blank(x) if isinstance(x, str) else True for x in d["chain"]):
        void.append("Q6 chain entries must be non-blank text")
    elif not d["chain"] and _no_text(d.get("none_found_how")):
        void.append("Q6 empty chain without none_found_how")

    q7 = q.get("Q7_interest")
    if (_no_text(q7) if not isinstance(q7, list)
            else (not q7 or any(_no_text(x) for x in q7))):
        void.append("Q7 who gains if unexamined: not declared")

    r = q.get("Q8_reexpression")
    if not isinstance(r, dict) or _no_text(r.get("claim_in_physical_units")) \
            or not isinstance(r.get("holds"), bool):
        void.append("Q8 claim not restated without money / holds not tested")
    elif r["holds"] is False:
        fail.append("Q8 the claim does not hold once money is removed")
    elif not _has_locator(r.get("evidence"), r.get("evidence_held")):
        # holds:true written by the author is an assertion, not a test (Indus WO-I14, D2/E1)
        void.append("Q8 holds asserted without held evidence (an existing repo path, or a "
                    "URL/DOI with evidence_held {path, sha256})")

    if _no_text(q.get("Q9_without_money")):
        void.append("Q9 no-money route not considered")

    frames = [name for name, rx in FRAMES if rx.search(t.get("claim", ""))]
    frame_ok = (isinstance(r, dict) and r.get("holds") is True
                and _has_locator(r.get("evidence"), r.get("evidence_held"))
                and any(rx.search(r.get("frame_tested", "") or "") for _, rx in FRAMES))
    unresolved = [f"UNRESOLVED_FRAME: {name}" for name in frames if not frame_ok]
    void += unresolved

    if t.get("status") not in STATUS:
        void.append(f"status {t.get('status')!r} not in {sorted(STATUS)}")

    # GPT WO-GR11: a file written by the record's author, filed in evidence/ with the URL and
    # the invented values in it, passed. Code cannot tell a retrieved copy from a written one
    # (the hash is self-supplied). So the gap is printed on every sourced record, not hidden
    # behind PASS: each held source is listed as UNVERIFIED until a reader compares it.
    unverified = []
    if not t.get("constructed"):
        srcs = []
        if isinstance(q.get("Q2_conversion"), dict):
            srcs.append(("Q2", q["Q2_conversion"].get("source"), q["Q2_conversion"].get("held")))
        if isinstance(r, dict):
            srcs.append(("Q8", r.get("evidence"), r.get("evidence_held")))
        if isinstance(regs, list):
            srcs += [(f"Q4 regime point {i}", x.get("source"), x.get("held"))
                     for i, x in enumerate(regs) if isinstance(x, dict)]
        for label, src, held in srcs:
            if _source_text(src, held) is not None:
                where = held.get("path") if isinstance(held, dict) and held.get("path") else src
                unverified.append(f"{label}: {where!s} is held, not authenticated (a reader "
                                  f"must compare it with the source)")

    verdict = "FAIL" if fail else "VOID" if void else "PASS"
    return {"id": t.get("id"), "claim": t.get("claim"), "money_term": t.get("money_term"),
            "status": t.get("status"), "constructed": bool(t.get("constructed")),
            "verdict": verdict, "fail": fail, "void": void, "frames": frames,
            "unverified": unverified}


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
