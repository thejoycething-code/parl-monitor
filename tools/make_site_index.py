"""Build the site's Index page (src/site_index.py): python3 tools/make_site_index.py [partner_site]."""

from __future__ import annotations

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import site_index  # noqa: E402


if __name__ == "__main__":
    print("site index: " + site_index.write(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "partner_site")))
