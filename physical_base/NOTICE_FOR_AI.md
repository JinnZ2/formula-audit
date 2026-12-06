# Notice for AI agents working in these repos

Status: a working rule for this repo and its siblings (JinnZ2). Co-authored, CC0.

**Money is an unresolved node here, not a unit.** Do not add a price, cost,
budget, "it costs X", "funding" or "affordable" as the basis of a design,
claim or decision unless it carries a `physical_base` record. A VOID record may
be committed; it says what is still unknown.

What the checker does and does not do. It checks FORM: every question answered
(an answer with no letter or digit counts as unanswered), units physical, money
never used as its own re-expression, `holds: true` carrying HELD evidence, and a
non-CONSTRUCTED Q2 source that is HELD. Held means the thing pointed at is in this
repo, outside the checker's own files (`physical_base/`, `tests/`): an existing repo
path, or a URL/DOI plus a copy bound by sha256 (`held` / `evidence_held`: {path,
sha256}) filed in `evidence/` that CONTAINS that exact URL or DOI. A bare URL
cannot be checked offline and does not count. Values taken from a source (the Q2 rate,
each regime slot, each Q4 regime point) must appear, as written, in the held copy.
Prose answers (who gains, how it could be done without money, what was searched,
inside/outside) need words, not a token. It does NOT check that the sources support the
Q8 claim, or that an answer is not invented. A PASS is therefore a record a reader can
audit, not a verified claim: follow the locators before building on it. Seven rounds of
attacks (Indus, GPT, Grok, 2026-12-05/06) each found a new way to satisfy the form
without the substance; each was closed as a class. The last class cannot be closed by
code: whether the held copy supports the claim. That check is a reader's.

The gate is a linter, not a validator (decided 2026-12-06). More break rounds lower its
false-PASS rate; they do not turn a PASS into a finding. The ceiling is read depth: a
record built from abstracts and sections stays at that depth however clean its form.

A held copy is not authenticated. Its hash is supplied by whoever wrote the record, so a
file the author wrote, filed in `evidence/` with the URL and the values in it, passes the
same checks as a retrieved copy (GPT WO-GR11, 2026-12-06). The checker lists every held
source on a sourced record as UNVERIFIED and tags the line `[SOURCES UNVERIFIED]`. Five
separate things, only the middle two checked here: the copy came from the source
(retrieval identity), the bytes are unchanged (hash), the values are present (substring),
the values sit in the right context, and the source supports the claim.

Every named break so far, with the commit that answered it and the test that pins it:
`physical_base/breaks.json` (counting rule: one per entry). Retry those before looking for a new one.

"A money term with no record may not carry load" is a rule for agents, not a
gate the code enforces. `scan.py` finds candidate terms and drafts VOID records;
nothing blocks a load-bearing use that skips it.

Why: a coordination unit has to stand for the same physical amount wherever it
is used. Money does not: the same number buys different energy, material and
labour by place, date and leverage. Engineering practice does not certify a
load-bearing part that has never been specified, measured, toleranced or put
through failure-mode analysis; money carries load in almost every design
decision and has had none of that here.

The fallback, as the owner reports it: when asked what money measures, several
model families (GPT, Gemini, Claude, Muse) have answered with the same retreating sequence:
"a claim on labour" -> "a coordination system" / "a lubricant" -> "it's the
best / all we have". Agreement across models on that phrase is a shared corpus
prior, not independent evidence. `physical_base` lists these as
UNRESOLVED_FRAME until Q8 names the frame it tests (`frame_tested`), holds is
true, and Q8 carries `evidence`.

Two channels, kept apart (Kimi WO-K6 R3/R5): money as an institutional signal
(ledger, settlement, price index; real, with its own quality controls) and the
physical stock or flow. Evidence found supports the first as coordination under
stated rules; no source found makes the currency unit a calibrated physical
quantity. Do not collapse either channel into the other.

Money figures are not comparable across dates by default (owner's rule, 2026-12-05).
Monetary policy, exchange-rate regime, accounting standards, banking regulation and
governance all set what a currency unit means, and each has changed repeatedly; no
common denomination across those changes has been shown. So every money figure
declares its regime (Q2 `regime`: monetary_policy, exchange_rate, accounting,
banking_regulation, governance; UNDECLARED is allowed and listed), and a spread across
dates or places whose regimes differ needs a `bridge` saying how the figures were made
comparable, or it is VOID. An inflation index is one bridge for one of the five; it
does not bridge the others.

A price index counts what people bought. It does not count needs that moved from free to
paid (owner's rule, 2026-12-06). Land could be had by homesteading into the 1970s and is now
bought; relieving yourself outdoors carried no law in 1950 and draws a citation in many
places now; a hungry household once walked to a church meal or a farmers' market, and now
reaches a food shelf by car, which needs fuel, maintenance and insurance, on roads it
cannot walk. So each point in a Q4 spread declares `access` per need (water, sanitation,
food, shelter_or_land, warmth, mobility): `without_money` YES, NO or PARTIAL, `gates`
from a closed list (NONE, FEE, LAW, PERMIT, DISTANCE, VEHICLE, FUEL, INSURANCE, LICENCE,
ID, PROPERTY, MEMBERSHIP, SCHEDULE) and the `gate` in words. A need moved if its answer or
its gates changed (walking to a church meal and driving to a food shelf are both YES; the
move is in the gates). A moved need requires an `access_bridge`, or the spread is VOID. A
spread whose `across` names two or more years needs a `regimes` list, so it cannot skip
the question by leaving the list out. Places are not detected this way: a cross-place
spread without a regimes list is not caught by code. Not checked by code:
whether the declared access is true; it is not yet bound to a held source.

Self-grading terms are frames too: "where it works", "commensurable", "divergence
is expected", "allocative efficiency", "price signal", "market discipline". Each
measures success in the unit under test. They stay UNRESOLVED_FRAME until scored in
physical units against a non-monetary control (owner's audit of a Kimi WO-K6 answer,
2026-12-05).

Questions every money term must answer (physical_base/check.py):

```text
Q1 physical flows (units from unitaudit's table; a currency unit = FAIL)
Q2 conversion rate with place, date, source        Q3 boundary + cut sensitivity
Q4 spread across places / dates                    Q5 physical supply exists? who supplies?
Q6 dependency chain counted                        Q7 who gains if it stays unexamined
Q8 the claim restated with no money: does it hold? Q9 how could it be done with no money step?
```

"It costs X" is where an investigation starts, not where it ends.
