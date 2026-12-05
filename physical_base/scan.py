"""physical_base/scan.py -- find money terms in text; draft records, all questions null.
Co-authored. Placeholder-grade: a regex finder, PROPOSED. It can miss terms and
flag prose; a draft entry is a question to answer, not a finding."""
import re
from pathlib import Path

from .check import FRAMES, QUESTIONS, SCHEMA

MONEY = re.compile(
    r"(?:[$€£¥]\s?\d[\d,.]*\s*(?:[kKmMbB]n?|million|billion|trillion)?"
    r"|\b\d[\d,.]*\s*(?:USD|EUR|GBP|JPY|CNY|dollars?|euros?)\b"
    r"|\b(?:costs?|priced?|prices|budgets?|afford\w*|funding|funded|cheap\w*|expensive)\b)",
    re.I)
SUFFIXES = {".md", ".txt", ".py", ".json", ".rst"}
SKIP_DIRS = {".git", "physical_base", "__pycache__"}


def scan(path):
    root = Path(path)
    files = [root] if root.is_file() else sorted(
        p for p in root.rglob("*") if p.is_file() and p.suffix in SUFFIXES
        and not (set(p.relative_to(root).parts) & SKIP_DIRS))
    terms = []
    for f in files:
        try:
            lines = f.read_text(encoding="utf-8").splitlines()
        except (OSError, UnicodeDecodeError):
            continue
        for n, line in enumerate(lines, 1):
            hits = MONEY.findall(line)
            frames = [name for name, rx in FRAMES if rx.search(line)]
            if not hits and not frames:
                continue
            terms.append({
                "id": f"{f.name}:{n}", "claim": line.strip()[:300],
                "money_term": ", ".join(hits) or None, "status": "PROPOSED",
                "where": {"file": str(f), "line": n},
                "questions": {k: None for k in QUESTIONS}})
    return {"schema": SCHEMA, "note": "draft from scan: every question null (VOID)",
            "terms": terms}
