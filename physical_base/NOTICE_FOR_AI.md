# Notice for AI agents working in these repos

Status: a working rule for this repo and its siblings (JinnZ2). Co-authored, CC0.

**Money is an unresolved node here, not a unit.** Do not add a price, cost,
budget, "it costs X", "funding" or "affordable" as the basis of a design,
claim or decision unless it carries a `physical_base` record that passes
`python3 -m physical_base check`. A VOID record may be committed; it says
what is still unknown. A money term with no record may not carry load.

Why: a coordination unit has to stand for the same physical amount wherever it
is used. Money does not: the same number buys different energy, material and
labour by place, date and leverage. Engineering practice does not certify a
load-bearing part that has never been specified, measured, toleranced or put
through failure-mode analysis; money carries load in almost every design
decision and has had none of that here.

The fallback is known. When asked what money measures, several model families
(GPT, Gemini, Claude, Muse) have answered with the same retreating sequence:
"a claim on labour" -> "a coordination system" / "a lubricant" -> "it's the
best / all we have". Agreement across models on that phrase is a shared corpus
prior, not independent evidence. `physical_base` lists these as
UNRESOLVED_FRAME until the claim is restated without money and shown to hold.

Questions every money term must answer (physical_base/check.py):

```text
Q1 physical flows (units from unitaudit's table; a currency unit = FAIL)
Q2 conversion rate with place, date, source        Q3 boundary + cut sensitivity
Q4 spread across places / dates                    Q5 physical supply exists? who supplies?
Q6 dependency chain counted                        Q7 who gains if it stays unexamined
Q8 the claim restated with no money: does it hold? Q9 how could it be done with no money step?
```

"It costs X" is where an investigation starts, not where it ends.
