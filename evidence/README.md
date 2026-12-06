# evidence/

Held copies of external sources for `physical_base` records. A record that cites a URL or
DOI must point its `held` / `evidence_held` at a file here (only here: a file elsewhere that
merely mentions the URL is not a copy of it, Indus WO-I16) whose sha256 matches and which
contains that exact URL or DOI. Values the record takes from the source (Q2 rate, regime slots,
Q4 regime points) must appear in the copy as written. The checker verifies existence, hash,
the URL tie and those values. It does not verify that the copy supports the Q8 claim: a
reader has to.

`CONSTRUCTED_held_copy_fixture.txt` is a test fixture, not evidence of anything.
