"""News coverage of the bills on the board (src/news_coverage.py).

    python3 tools/news_coverage.py [--db PATH] [--briefing PATH] [--gdelt] [--out site/coverage.html]
                              [--json PATH]

Read-only on the store. --gdelt adds GDELT's DOC API (keyless), fetched and
archived through src/http.py; a bill GDELT fails for is reported, not zeroed.
"""

import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import news_coverage as coverage  # noqa: E402
from src.partner import to_html  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--briefing", help="breakfast-briefing folder (default: found)")
    ap.add_argument("--gdelt", action="store_true", help="add GDELT's last 30 days")
    ap.add_argument("--out")
    ap.add_argument("--json")
    args = ap.parse_args(argv)
    root = coverage.briefing_root(args.briefing)
    if not root:
        print("No breakfast-briefing archive found; set --briefing or BREAKFAST_BRIEFING.",
              file=sys.stderr)
        return 2
    conn = coverage.connect_ro(args.db)
    articles = coverage.load_sweeps(root)
    gaps = []
    if args.gdelt:
        os.environ.setdefault("PM_PACE_HOSTS", coverage.GDELT_PACE)
        from src.http import FetchError, HttpClient
        client = HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"))
        bills = coverage.board_bills(conn)
        aliases = coverage.bill_aliases({b["bill_id"]: b["title"] for b in bills})
        for bid, al in sorted(aliases.items()):
            try:
                articles += coverage.gdelt_articles(client, bid, al)
            except FetchError as exc:
                gaps.append(bid)
                print("[gap] gdelt bill %s: %s" % (bid, exc), file=sys.stderr)
    result = coverage.run(conn, articles, gaps=gaps)
    md = coverage.to_markdown(result)
    if args.json:
        with open(args.json, "w", encoding="utf-8") as fh:
            json.dump(result, fh, indent=1, default=str)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(to_html(md, "News coverage"))
    else:
        print(md)
    return 0


if __name__ == "__main__":
    sys.exit(main())
