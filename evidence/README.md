# evidence/

Held copies of external sources for `physical_base` records. A record that cites a URL or
DOI must point its `held` / `evidence_held` at a file here (or elsewhere in the repo, outside
`physical_base/` and `tests/`) whose sha256 matches and which contains that exact URL or DOI.
The checker verifies existence, hash and the URL tie. It does not verify that the copy says
what the record claims: a reader has to.

`CONSTRUCTED_held_copy_fixture.txt` is a test fixture, not evidence of anything.
