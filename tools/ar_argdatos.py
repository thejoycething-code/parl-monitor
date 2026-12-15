#!/usr/bin/env python3
"""Diputados roll calls from ArgentinaDatos, the open copy of HCDN's actas.

    python3 tools/ar_argdatos.py                 # this year and last, plus any past year not finished
    python3 tools/ar_argdatos.py --since-year 2010
    python3 tools/ar_argdatos.py --dry-run       # list what a year holds, store nothing

WHY (27 November 2026). Every hcdn.gob.ar host has answered with a bot
challenge since 24 November (src/hcdn_hold.py) and access is requested (TE
516). Diputados roll calls were never collected: votaciones.hcdn.gob.ar refused
every client from October (docs/argentina-scope.md). ArgentinaDatos
(argentinadatos.com, an independent open-data project, "API pública, no
oficial") re-serves the Chamber's own actas, with every deputy's vote, from at
least 2010. Its terms (argentinadatos.com/docs/uso, 15 October 2026) allow
querying the API, keeping a local copy and publishing work based on the data,
provided the service is cited ("ArgentinaDatos https://argentinadatos.com"),
and recommend citing the original source too. Its robots.txt sets no rule.
They ask for no more than about one query per series every three hours: this
reader asks each year once a run, a week apart, and never asks a finished
past year again.

Read:
  GET https://api.argentinadatos.com/v1/diputados/diputados    the deputies, with HCDN ids
  GET https://api.argentinadatos.com/v1/diputados/actas/<year> every acta and its votos

Stored as tools/ar_hcdn_actas.py stores an HCDN acta (ar_divisions/ar_votes,
chamber 'diputados', key 'dip-acta-<HCDN acta id>', the same ids, so the two
routes can never double a vote). source_url is the Chamber's own acta PDF
(votaciones.hcdn.gob.ar/pdf/acta/<id>), the original source; ar_reads
'argdatos-year/<year>' records that the year came through ArgentinaDatos.

Deputies are matched by HCDN id through the roster (dip/HCDN<id>, the key the
datos.hcdn.gob.ar roster already uses), and votes by the printed name against
every deputy stored (tools/ar_hcdn_actas.roster_index): one match or none. A
vote whose name matches no one, or more than one, is dropped and counted,
never stored under a guessed key. Totals are counted from the votes (the
2010 records carry zero totals beside full vote lists).
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import ar_store, db  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402
from src.robots_guard import guard  # noqa: E402

FEED = "ar-argdatos"
SOURCE = "ArgentinaDatos"
CITE = "ArgentinaDatos https://argentinadatos.com"
API = "https://api.argentinadatos.com/v1/diputados"
ROSTER = API + "/diputados"
ACTAS = API + "/actas/{0}"
ACTA_PDF = "https://votaciones.hcdn.gob.ar/pdf/acta/{0}"
FIRST_YEAR = 2010
THROTTLE_S = 5.0
GAPS_EXIT = 3
AR_UTC_OFFSET = datetime.timedelta(hours=-3)   # Argentina keeps no summer time
POSITIONS = {"afirmativo": "AFIRMATIVO", "negativo": "NEGATIVO", "abstencion": "ABSTENCION",
             "abstención": "ABSTENCION", "ausente": "AUSENTE", "presidente": "PRESIDENTE"}
COUNTED = {"AFIRMATIVO": "ayes", "NEGATIVO": "noes", "ABSTENCION": "abstentions", "AUSENTE": "absent"}
# Bumped when matching improves, so every year is read once more and the votes
# the older matcher dropped are stored (2: the source's own roster names and
# given-name prefixes, 28 November 2026; 3: initials, a missing first given name and a lost Ñ
# with a shorter given name, 28 November 2026; 4: nicknames (Juanjo) and former deputies
# from votaciones-ar-datasets' own list, 2 December 2026).
MATCHER = 4
EXPEDIENTE = re.compile(r"\b0*(\d{1,5})-([A-Z]{1,3})-(\d{2,4})\b")


def _actas_tool():
    import ar_hcdn_actas
    return ar_hcdn_actas


def _rollcalls():
    import ar_rollcalls
    return ar_rollcalls


def local_when(fecha):
    """'2026-02-13T02:46:00.000Z' -> ('2026-02-12', '23:46'), Buenos Aires time.
    A date with no time is kept as it is."""
    if not fecha:
        return None, None
    text = str(fecha).strip()
    if len(text) <= 10:
        return text[:10], None
    try:
        when = datetime.datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return text[:10], None
    if when.tzinfo is not None:
        when = (when.astimezone(datetime.timezone.utc) + AR_UTC_OFFSET).replace(tzinfo=None)
    return when.date().isoformat(), when.strftime("%H:%M")


def store_roster(conn, rows, today):
    """Every deputy ArgentinaDatos lists, keyed as the HCDN roster keys them.
    Descriptive facts are dated by the bloc's start, so an old record never
    overwrites a newer one (store_member's as_of rule); `current` is left to
    the HCDN roster and the Wikipedia fallback. Returns the count stored."""
    arr = _rollcalls()
    n = 0
    for r in rows or []:
        hid = str(r.get("id") or "").strip()
        if not re.match(r"^HCDN\d+$", hid):
            continue
        name = ", ".join(p for p in ((r.get("apellido") or "").strip(), (r.get("nombre") or "").strip()) if p)
        mandato, spell = r.get("periodoMandato") or {}, r.get("periodoBloque") or {}
        as_of = (spell.get("inicio") or mandato.get("inicio") or "")[:10] or None
        arr.store_member(conn, "dip/" + hid, "diputados", today, name=name.upper() or None,
                         bloc=(r.get("bloque") or None), province=(r.get("provincia") or None),
                         term_start=(mandato.get("inicio") or "")[:10] or None,
                         term_end=(mandato.get("fin") or "")[:10] or None, as_of=as_of or "0000")
        n += 1
    return n


def source_index(rows):
    """{name key: [member_key]} from ArgentinaDatos' own roster, spelled as its
    votes spell names (the stored HCDN names lost some Ñ and Ü letters)."""
    A = _actas_tool()
    idx = {}
    for r in rows or []:
        hid = str(r.get("id") or "").strip()
        if not re.match(r"^HCDN\d+$", hid):
            continue
        name = ", ".join(p for p in ((r.get("apellido") or "").strip(), (r.get("nombre") or "").strip()) if p)
        key = A._name_key(name)
        if key and "dip/" + hid not in idx.setdefault(key, []):
            idx[key].append("dip/" + hid)
    return idx


def merge_index(*indexes):
    out = {}
    for idx in indexes:
        for k, keys in (idx or {}).items():
            for m in keys:
                if m not in out.setdefault(k, []):
                    out[k].append(m)
    return out


# Given-name nicknames the vote lists print for a deputy whose roster name is full.
NICKNAMES = {"JUANJO": "JUAN JOSE"}


def _expand(words):
    out = []
    for w in words:
        out.extend(NICKNAMES.get(w, w).split())
    return out


def _word_fits(a, b):
    """One given name against another: equal, or one is the other's initial ('W' and 'WALTER')."""
    return a == b or (len(a) == 1 and b.startswith(a)) or (len(b) == 1 and a.startswith(b))


def _given_fits(words, w2):
    """The shorter list of given names appears, in order, within the longer
    ('GABRIELA' in 'GABRIELA BEATRIZ', 'RODOLFO' in 'LUIS RODOLFO', 'HECTOR W'
    in 'HECTOR WALTER'); the first word of the shorter list must be a full
    name or an initial of one of the longer's."""
    words, w2 = _expand(words), _expand(w2)
    short, long_ = (words, w2) if len(words) <= len(w2) else (w2, words)
    if not short:
        return False
    i = 0
    for w in long_:
        if i < len(short) and _word_fits(short[i], w):
            i += 1
    return i == len(short)


def _match_key(key, roster):
    """Every member_key the key can stand for: the exact key's, else the
    same surname's whose given names fit."""
    keys = roster.get(key, [])
    if keys or "," not in key:
        return set(keys)
    surname, given = [p.strip() for p in key.split(",", 1)]
    words = given.split()
    if not surname or not words:
        return set()
    hits = set()
    for other, ks in roster.items():
        if "," not in other:
            continue
        s2, g2 = [p.strip() for p in other.split(",", 1)]
        if s2 == surname and _given_fits(words, g2.split()):
            hits.update(ks)
    return hits


def terms_index(conn):
    """{member_key: (term_start, term_end)} of the deputies ar_members holds."""
    return {k: (a or "", b or "") for k, a, b in conn.execute(
        "SELECT member_key, term_start, term_end FROM ar_members WHERE chamber='diputados'")}


def match_name(name, roster, dated=None, terms=None):
    """The one member_key a vote's printed name stands for, or None. The exact
    key first; then, under the same surname, given names that fit
    (_given_fits). A name that finds no one is tried once more without its Ñ
    and Ü, which some stored names lost ('NUEZ, JOSE' for 'Nuñez, José
    Carlos'). When several members fit, the one whose stored term covers the
    vote's date (`dated`, `terms`) is taken if he or she is the only one;
    otherwise the name is never guessed."""
    A = _actas_tool()
    hits = _match_key(A._name_key(name), roster)
    if not hits:
        hits = _match_key(A._name_key(re.sub(r"[ñÑüÜ]", "", name or "")), roster)
    if len(hits) == 1:
        return next(iter(hits))
    if len(hits) > 1 and dated and terms:
        sitting = [k for k in hits if k in terms and terms[k][0] and terms[k][0] <= dated
                   and (not terms[k][1] or dated <= terms[k][1])]
        if len(sitting) == 1:
            return sitting[0]
    return None


def positions_for(votos, roster, dated=None, terms=None):
    """([{member_key, name, position, bloc, province}], dropped names)."""
    A = _actas_tool()
    out, dropped, seen = [], [], set()
    for v in votos or []:
        name = (v.get("diputado") or "").strip()
        pos = POSITIONS.get(A._fold(v.get("tipoVoto") or "").lower().strip()) or \
            POSITIONS.get((v.get("tipoVoto") or "").lower().strip())
        hit = match_name(name, roster, dated, terms) if name else None
        keys = [hit] if hit else []
        if not name or not pos or len(keys) != 1 or keys[0] in seen:
            dropped.append(name or "?")
            continue
        seen.add(keys[0])
        out.append({"member_key": keys[0], "name": name, "position": pos,
                    "bloc": v.get("bloque") or None, "province": v.get("distrito") or None})
    return out, dropped


def acta_record(a):
    """(doc, header) for ar_hcdn_actas.store_division from one ArgentinaDatos acta."""
    arr = _rollcalls()
    ident = str(a.get("id") or "").strip()
    date, clock = local_when(a.get("fecha"))
    title = re.sub(r"\s+", " ", (a.get("titulo") or "")).strip()[:400] or None
    exps = []
    for num, origin, year in EXPEDIENTE.findall((title or "").upper()):
        key = arr.dip_key("{0}-{1}-{2}".format(num, origin, year))
        if key and key not in exps:
            exps.append(key)
    number = a.get("numeroActa")
    header = {"date": date, "time": clock, "number": int(number) if str(number or "").isdigit() else None,
              "title": title, "exp_keys": exps, "result": (str(a.get("resultado") or "").upper() or None),
              "majority": a.get("tipoMayoria") or a.get("mayoria") or None, "counts": {}}
    return {"url": ACTA_PDF.format(ident), "date": date}, header


def store_year(conn, year, actas, roster, today, tax, wl):
    """Stores every acta of a year. Returns (stored, votes, dropped)."""
    A = _actas_tool()
    terms = terms_index(conn)
    stored = votes = dropped = 0
    keys = []
    for a in actas or []:
        if not str(a.get("id") or "").isdigit():
            continue
        doc, header = acta_record(a)
        pos, lost = positions_for(a.get("votos"), roster, header["date"], terms)
        counts = {}
        for p in pos:
            word = COUNTED.get(p["position"])
            if word:
                counts[word] = counts.get(word, 0) + 1
        header["counts"] = counts
        keys.append(A.store_division(conn, doc, header, pos, today, tax, wl))
        stored += 1
        votes += len(pos)
        dropped += len(lost)
    conn.execute("INSERT INTO ar_reads (read_key, kind, payload, read_on) VALUES (?,?,?,?) "
                 "ON CONFLICT(read_key) DO UPDATE SET payload=excluded.payload, read_on=excluded.read_on",
                 ("argdatos-year/{0}".format(year), "argdatos-year",
                  json.dumps({"source": SOURCE, "cite": CITE, "matcher": MATCHER,
                              "listed": len(actas or []), "stored": stored,
                              "votes": votes, "dropped": dropped}), today))
    conn.commit()
    return stored, votes, dropped


def years_to_read(conn, today, since_year=FIRST_YEAR):
    """This year and last always; an earlier year until it has been read once
    in a later year (so a year still being published is read again)."""
    this = int(today[:4])
    out = []
    for y in range(this, since_year - 1, -1):
        if y >= this - 1:
            out.append(y)
            continue
        row = conn.execute("SELECT read_on, payload FROM ar_reads WHERE read_key=?",
                           ("argdatos-year/{0}".format(y),)).fetchone()
        try:
            matcher = json.loads(row[1] or "{}").get("matcher", 1) if row else 0
        except ValueError:
            matcher = 1
        if not row or int((row[0] or "0")[:4]) <= y or matcher < MATCHER:
            out.append(y)
    return out


def not_in_source(exc, year, today):
    """A 404 for a finished year (before last year): the source has no such year."""
    if not isinstance(exc, FetchError):
        return False
    cause = getattr(exc, "cause", None)
    is_404 = getattr(cause, "code", None) == 404 or bool(re.search(r"\b404\b", str(cause)))
    return is_404 and int(year) < int(today[:4]) - 1


def mark_not_in_source(conn, year, today):
    conn.execute("INSERT INTO ar_reads (read_key, kind, payload, read_on) VALUES (?,?,?,?) "
                 "ON CONFLICT(read_key) DO UPDATE SET payload=excluded.payload, read_on=excluded.read_on",
                 ("argdatos-year/{0}".format(year), "argdatos-year",
                  json.dumps({"source": SOURCE, "cite": CITE, "matcher": MATCHER, "status": "not-in-source",
                              "listed": 0, "stored": 0, "votes": 0, "dropped": 0}), today))
    conn.commit()


def make_client(raw_dir=None):
    return guard(HttpClient(raw_dir=raw_dir or os.path.join(ROOT, "data", "raw"), max_retries=1), FEED)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--raw-dir")
    ap.add_argument("--since-year", type=int, default=FIRST_YEAR)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)
    today = datetime.date.today().isoformat()
    client = make_client(args.raw_dir)
    if args.dry_run:
        actas = client.get_json(ACTAS.format(today[:4]), FEED, "argdatos-actas-" + today[:4])
        dates = sorted(local_when(a.get("fecha"))[0] or "" for a in actas)
        print("ar-argdatos: {0}: {1} acta(s), {2} to {3}".format(today[:4], len(actas),
                                                                  dates[0] if dates else "-",
                                                                  dates[-1] if dates else "-"))
        return 0
    conn = ar_store.ensure_schema(db.init_db(db.connect(args.db)))
    arr, A = _rollcalls(), _actas_tool()
    tax, wl = arr.load_terms(), arr.empty_watchlist()
    gaps = 0
    rows = []
    try:
        rows = client.get_json(ROSTER, FEED, "argdatos-diputados")
        n = store_roster(conn, rows, today)
        conn.commit()
        print("ar-argdatos: {0} deputies in the roster ({1})".format(n, CITE))
    except (FetchError, ValueError, TypeError) as exc:
        arr._gap(conn, today, "argdatos roster: {0}".format(str(exc)[:160]))  # noqa: SLF001
        print("  [gap] argdatos roster: {0}".format(str(exc)[:120]))
        gaps += 1
    roster = merge_index(source_index(rows), A.roster_index(conn))
    for i, year in enumerate(years_to_read(conn, today, args.since_year)):
        if i:
            time.sleep(THROTTLE_S)
        try:
            actas = client.get_json(ACTAS.format(year), FEED, "argdatos-actas-{0}".format(year))
            if not isinstance(actas, list):
                raise ValueError("not a list of actas")
        except (FetchError, ValueError, TypeError) as exc:
            if not_in_source(exc, year, today):
                # 15 December 2026: ArgentinaDatos has no 2016-2019 (404 every
                # week since 27 November); votaciones-ar-datasets and the actas
                # the Chamber emails us hold those years. Noted once, not a gap.
                mark_not_in_source(conn, year, today)
                print("ar-argdatos: {0}: not in ArgentinaDatos (404); noted, not asked again".format(year))
                continue
            arr._gap(conn, today, "argdatos actas {0}: {1}".format(year, str(exc)[:160]))  # noqa: SLF001
            print("  [gap] argdatos actas {0}: {1}".format(year, str(exc)[:120]))
            gaps += 1
            continue
        stored, votes, dropped = store_year(conn, year, actas, roster, today, tax, wl)
        print("ar-argdatos: {0}: {1} acta(s) stored, {2} vote(s), {3} unmatched name(s) dropped".format(
            year, stored, votes, dropped))
        if actas and dropped > votes * 0.05:
            arr._gap(conn, today, "argdatos actas {0}: {1} of {2} names unmatched".format(  # noqa: SLF001
                year, dropped, votes + dropped))
            gaps += 1
    arr.reclassify(conn, tax)
    conn.close()
    return GAPS_EXIT if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
