"""Area helpers left from the issue pages, which were removed from the UK and
every country edition on 23 October 2026 (Christopher): their old addresses
redirect to the edition's home (partner.ISSUE_REDIRECTS). The tracker and the
country editions still use slug() and _areas().
"""

from __future__ import annotations

import json
import re



def slug(name):
    return re.sub(r"[^a-z0-9]+", "-", (name or "").lower()).strip("-")


def _areas(raw):
    """Area numbers from either shape the store uses: the ledger's JSON list
    ('[2, 6]') or the bills board's comma-separated string ('2,6')."""
    if raw is None or raw == "":
        return []
    if isinstance(raw, int):
        return [raw]
    text = str(raw).strip()
    try:
        parsed = json.loads(text)
        if isinstance(parsed, list):
            return [int(a) for a in parsed]
        if isinstance(parsed, int):
            return [parsed]
    except (ValueError, TypeError):
        pass
    return [int(a) for a in re.findall(r"\d+", text)]
