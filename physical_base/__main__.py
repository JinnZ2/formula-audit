"""python3 -m physical_base check cases.json [--json]
python3 -m physical_base scan PATH [-o draft.json]

Exit: 0 every term PASS | 1 at least one FAIL | 3 no FAIL, at least one VOID
      2 usage, unreadable input, or an output path that already exists
"""
import json
import sys
from pathlib import Path

from .check import check_all, exit_code
from .scan import scan


def main(argv):
    if len(argv) < 2 or argv[0] not in ("check", "scan"):
        print(__doc__, file=sys.stderr)
        return 2
    if argv[0] == "scan":
        draft = scan(argv[1])
        text = json.dumps(draft, indent=1, ensure_ascii=False)
        if "-o" in argv:
            out = Path(argv[argv.index("-o") + 1])
            if out.exists():
                print(f"refused: {out} exists", file=sys.stderr)
                return 2
            out.write_text(text + "\n", encoding="utf-8")
            print(f"{len(draft['terms'])} draft terms (PROPOSED, all VOID) -> {out}")
        else:
            print(text)
        return 0
    try:
        data = json.loads(Path(argv[1]).read_text(encoding="utf-8"))
        report = check_all(data, argv[1])
    except (OSError, ValueError) as e:
        print(f"cannot read {argv[1]}: {e}", file=sys.stderr)
        return 2
    if "--json" in argv:
        print(json.dumps(report, indent=1, ensure_ascii=False))
    else:
        for r in report["records"]:
            tag = (" [CONSTRUCTED]" if r["constructed"]
                   else " [SOURCES UNVERIFIED]" if r["unverified"] else "")
            print(f"{r['verdict']:4s} {r['id']}{tag}: {r['money_term']}")
            for x in r["unverified"]:
                print(f"     UNVERIFIED {x}")
            for x in r["fail"]:
                print(f"     FAIL {x}")
            for x in r["void"]:
                print(f"     VOID {x}")
        c = report["counts"]
        print(f"PASS {c['PASS']} · FAIL {c['FAIL']} · VOID {c['VOID']}")
    return exit_code(report)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
