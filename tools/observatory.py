"""Run the observatory over the store and write its page (src/observatory.py).

    python3 tools/observatory.py --db data/parl-monitor.db --out site/observatory.html [--json PATH]

Read-only on the store. Prints the markdown when --out is not given.
"""

import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import observatory  # noqa: E402
from src.partner import to_html  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--out", help="write the HTML page here")
    ap.add_argument("--json", help="also write the findings as JSON")
    args = ap.parse_args(argv)
    conn = observatory.connect_ro(args.db)
    result = observatory.run(conn)
    md = observatory.to_markdown(result)
    if args.json:
        with open(args.json, "w", encoding="utf-8") as fh:
            json.dump(result, fh, indent=1, default=str)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(to_html(md, "Observatory"))
    else:
        print(md)
    for w in result["withheld"]:
        print("withheld %s: %s" % (w["key"], w["why"]), file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
