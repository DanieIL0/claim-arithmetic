"""Command-line interface for local JSON evidence."""
import json
import sys
from pathlib import Path

from . import DEMO, check


def _unique(items):
    mapping = {}
    for k, v in items:
        if k in mapping:
            raise ValueError(f"duplicate property: {k}")
        mapping[k] = v
    return mapping


def _invalid(_):
    raise ValueError("non-finite number")


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    usage = "Usage: claim-arithmetic demo | example | check FILE.json"
    if args in (["-h"], ["--help"]):
        print(usage)
        return 0
    try:
        if args == ["example"]:
            print(json.dumps(DEMO, indent=2, allow_nan=False))
            return 0
        if args == ["demo"]:
            result = check(DEMO)
        elif len(args) == 2 and args[0] == "check":
            with Path(args[1]).open(encoding="utf-8-sig") as f:
                data = json.load(f, object_pairs_hook=_unique, parse_constant=_invalid)
            result = check(data)
        else:
            raise ValueError(usage)
        print(json.dumps(result, indent=2, allow_nan=False))
        return 0 if args == ["demo"] or result["ok"] else 1
    except (ValueError, OSError, OverflowError, RecursionError) as exc:
        print(json.dumps({"ok": False, "error": str(exc), "findings": []}))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
