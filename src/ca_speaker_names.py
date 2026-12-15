"""Federal speeches whose printed speaker the rosters do not resolve, given
their member from the reviewed list in config/ca_speaker_names.yaml
(15 December 2026: 806 speeches on our ground had no member; 369 of
them print a name one person answers to). Only a speech with NO member is
ever given one, and only an id the store's own roster holds. An entry for
the Senate never reaches a Commons speech, nor the reverse."""

from __future__ import annotations

import os
import re

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NAMES = os.path.join(ROOT, "config", "ca_speaker_names.yaml")


def load(path=NAMES):
    out = []
    with open(path, encoding="utf-8") as fh:
        for a in (yaml.safe_load(fh) or {}).get("speakers") or []:
            missing = [f for f in ("label", "person_id", "why") if not a.get(f)]
            if missing or bool(a.get("from")) != bool(a.get("to")):
                raise ValueError("ca_speaker_names entry {0!r} lacks {1}".format(
                    a.get("label"), ", ".join(missing) or "one of its two dates"))
            out.append((re.compile(a["label"]), str(a["person_id"]), a.get("chamber") or "commons",
                        str(a.get("from") or ""), str(a.get("to") or "9999")))
    return out


def apply(conn, entries=None, log=print):
    """Returns the number of speeches given their member."""
    entries = load() if entries is None else entries
    held = {r[0] for t in ("ca_members", "ca_senators") for r in conn.execute("SELECT person_id FROM " + t)}
    n = 0
    for speaker, chamber, date in conn.execute(
            "SELECT DISTINCT speaker, COALESCE(chamber, 'commons'), substr(date, 1, 10) FROM ca_speeches "
            "WHERE person_id IS NULL AND speaker IS NOT NULL").fetchall():
        hits = {pid for label, pid, where, first, last in entries
                if where == chamber and first <= (date or "") <= last and label.search(speaker) and pid in held}
        if len(hits) == 1:
            n += conn.execute("UPDATE ca_speeches SET person_id=? WHERE person_id IS NULL AND speaker=? "
                              "AND COALESCE(chamber, 'commons')=? AND substr(date, 1, 10)=?",
                              (hits.pop(), speaker, chamber, date)).rowcount
    conn.commit()
    if n:
        log("  {0} speech(es) given their member from config/ca_speaker_names.yaml".format(n))
    return n
