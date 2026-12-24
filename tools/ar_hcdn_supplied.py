#!/usr/bin/env python3
"""Diputados roll calls from the acta PDFs the Chamber emails us
(data/ar/hcdn-supplied/<year>/*.pdf), for the votes no other route holds.

    python3 tools/ar_hcdn_supplied.py [--db PATH] [--dir DIR]

WHY (10 December 2026). The Chamber's Dirección de Información Parlamentaria
answered our request (Trabajo Especial 584, ex 516) on 9 December by emailing
every 2019 roll call as the acta PDFs votaciones.hcdn.gob.ar publishes
('137OE08_14_R08.pdf': period 137, Ordinary period, Special sitting 8, acta
14, meeting 8), and offered the later years once we confirm. These are the
Chamber's own records, sent to us: nothing is fetched (AR4 stands: no
hcdn.gob.ar host is ever asked). The files are committed under
data/ar/hcdn-supplied/<year>/; each later batch goes in the same way.

Each PDF is read with pypdf. Its text runs: totals; 'Bloque político
Apellido y Nombre Provincia'; one line per deputy as '<bloc> <VOTE>
<SURNAME, Given> <Province>'; the header ('Acta Nº 14', 'Resultado de la
Votación: AFIRMATIVO', the date, the presiding deputy, the title, the
sitting) repeated on every page; and, at the end, an audit of changed votes
('Informe de auditoría de modificaciones'), which is not read as votes. A
vote another route holds (the same acta file as source_url, or the same
date and a time within minutes, as printed or three hours out, as
tools/ar_votaciones_ds.already_held reads it) is never stored twice. New
votes are stored as the Wayback reader stores them
(tools/ar_wayback_votes.store_rows), key 'dip-acta-<file stem>', source_url
the Chamber's own acta URL; ar_reads 'hcdn-supplied/<file>' records each
file read, so a file is read once.

Exit 3 when a file cannot be read (named as a gap); 0 otherwise. No network.
"""

from __future__ import annotations

import argparse
import datetime
import io
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import ar_store, db  # noqa: E402

FEED = "ar-hcdn-supplied"
DIR = os.path.join(ROOT, "data", "ar", "hcdn-supplied")
ACTA_URL = "https://votaciones.hcdn.gob.ar/{0}"
GAPS_EXIT = 3
VOTES = ("PRESENTE NO IDENTIFICADO", "AFIRMATIVO", "NEGATIVO", "ABSTENCION", "AUSENTE", "PRESIDENTE")
PROVINCES = sorted(["Buenos Aires", "C.A.B.A.", "Catamarca", "Chaco", "Chubut", "Córdoba", "Corrientes",
                    "Entre Ríos", "Formosa", "Jujuy", "La Pampa", "La Rioja", "Mendoza", "Misiones",
                    "Neuquén", "Río Negro", "Salta", "San Juan", "San Luis", "Santa Cruz", "Santa Fe",
                    "Santiago del Estero", "Tierra del Fuego", "Tucumán"], key=len, reverse=True)
_ROW = re.compile(r"^(?P<bloc>.*?)\s*\b(?P<vote>PRESENTE NO IDENTIFICADO|AFIRMATIVO|NEGATIVO|ABSTENCI[OÓ]N|"
                  r"AUSENTE|PRESIDENTE)\s+(?P<rest>\S.*,.*)$")
MATCHER = 2   # 2 (10 Dec 2026): loose_match for compound surnames and extra given names
_STEM = re.compile(r"^(\d+)([OE])([ET])(\d+)_(\d+)_R(\d+)$")


def acta_url(name):
    """The Chamber's public address for an acta file: 'acta_online_<id>.pdf'
    is vote <id> on votaciones.hcdn.gob.ar (2020 batch)."""
    m = re.match(r"^acta_online_(\d+)\.pdf$", name)
    return "https://votaciones.hcdn.gob.ar/votacion/{0}".format(m.group(1)) if m else ACTA_URL.format(name)


def _wv():
    import ar_wayback_votes
    return ar_wayback_votes


def pdf_lines(data):
    import logging
    import pypdf  # the Mac Mini has it (src/amendtext_*.py)
    logging.getLogger("pypdf").setLevel(logging.CRITICAL)
    reader = pypdf.PdfReader(io.BytesIO(data))
    text = "\n".join((p.extract_text() or "") for p in reader.pages)
    return [" ".join(ln.split()) for ln in text.splitlines() if ln.strip()]


def _plain(text):
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFD", text) if unicodedata.category(c) != "Mn").lower()


def _split_rest(rest):
    """'SURNAME, Given Province' -> (name, province). The acta spells some
    provinces without accents ('Rio Negro')."""
    flat = _plain(rest)
    for prov in PROVINCES:
        if flat.endswith(" " + _plain(prov)):
            return rest[:-len(prov) - 1].strip(), prov
    return rest.strip(), None


def parse_acta(lines, stem=""):
    """(header, rows) in tools/ar_wayback_votes.parse_page's shape."""
    header = {"date": None, "time": None, "title": None, "result": None, "majority": None,
              "counts": {}, "record": None, "meeting": None}
    rows, seen = [], set()
    president = None
    for i, ln in enumerate(lines):
        if "auditoría de modificaciones" in ln.lower() or "auditoria de modificaciones" in ln.lower():
            break
        m = re.match(r"^(\d{2})/(\d{2})/(\d{4})$", ln)
        if m and not header["date"]:
            header["date"] = "{2}-{1}-{0}".format(*m.groups())
            nxt = lines[i + 1] if i + 1 < len(lines) else ""
            if "," in nxt and not _ROW.match(nxt):
                president = nxt
            if i + 2 < len(lines) and not header["title"]:
                header["title"] = lines[i + 2][:400]
            continue
        m = re.match(r"^(\d{1,2}:\d{2}) Hora:?$", ln) or re.match(r"^Hora:\s*(\d{1,2}:\d{2})$", ln)
        if m and not header["time"]:
            header["time"] = m.group(1).zfill(5)
            continue
        m = re.match(r"^Acta N[º°o]\s*(\d+)$", ln)
        if m and not header["meeting"]:
            header["meeting"] = "acta/{0}".format(m.group(1))
            continue
        m = re.match(r"^Resultado de la Votaci[oó]n:\s*(\w+)", ln)
        if m and not header["result"]:
            header["result"] = m.group(1).upper()
            continue
        m = re.match(r"^Votos Emitidos\s+(.+)$", ln)
        if m and not header["majority"]:
            header["majority"] = m.group(1)[:80]
            continue
        m = _ROW.match(ln)
        if not m:
            continue
        vote = m.group("vote").upper().replace("Ó", "O")
        if vote == "PRESENTE NO IDENTIFICADO":
            continue
        name, prov = _split_rest(m.group("rest"))
        if name in seen:
            continue
        seen.add(name)
        rows.append({"diputado": name, "bloque": m.group("bloc").strip() or None, "distrito": prov,
                     "tipoVoto": vote})
    if president and president not in seen and not any(r["tipoVoto"] == "PRESIDENTE" for r in rows):
        rows.append({"diputado": president, "bloque": None, "distrito": None, "tipoVoto": "PRESIDENTE"})
    if not rows:
        _online_layout(lines, header, rows, seen)
        president = None
    s = _STEM.match(stem)
    if s and not header["meeting"]:
        header["meeting"] = "acta/{0}".format(int(s.group(5)))
    return header, rows


def loose_match(name, roster, dated=None, terms=None, province=None, provinces=None):
    """The roster name a printed name stands for when ar_argdatos.match_name
    finds no one: the acta prints both surnames and every given name
    ('SAND GIORASI, Nancy Aracely', 'BÁRBARO, Hector Orlando') where the
    roster holds one of each ('SAND, NANCY', 'BARBARO, HECTOR CACHO'). The
    roster name's surname must be the printed surname or its first word, and
    one of its given names must be one of the printed ones; taken only when
    exactly one roster name fits (or exactly one of them sat on that date).
    Never a guess between two ('GUTIERREZ, CARLOS' / 'GUTIERREZ, RAMIRO')."""
    W = _wv()
    A = W._ad()._actas_tool()
    key = A._name_key(name)
    if "," not in key:
        return None
    sur, given = [x.strip() for x in key.split(",", 1)]
    first = sur.split()[0] if sur.split() else ""
    gwords = set(given.split())
    # Some roster names lost their Ñ ('DEL CAO, NICOLAS', 'IBAEZ, MARIA
    # CECILIA') where a source writes it as N ('DEL CANO', 'IBANEZ'): the
    # printed surname with one N taken out is that surname. Tried only when
    # nothing fits as printed, and with the same given-name and one-fit rules.
    lost_enye = {sur[:i] + sur[i + 1:] for i, ch in enumerate(sur) if ch == "N"}
    hits, enye = [], []
    for cand in roster:
        if "," not in cand or len(roster[cand]) != 1:
            continue
        cs, cg = [x.strip() for x in cand.split(",", 1)]
        if not gwords & set(cg.split()):
            continue
        if cs in (sur, first):
            hits.append(cand)
        elif cs in lost_enye:
            enye.append(cand)
    hits = hits or enye
    if len(hits) > 1 and province and provinces:
        # 'GUTIÉRREZ, Carlos Ramiro' (Buenos Aires) fits 'GUTIERREZ, CARLOS'
        # (Córdoba) and 'GUTIERREZ, RAMIRO' (Buenos Aires): the province decides.
        same = [h for h in hits if _plain(provinces.get(roster[h][0]) or "") == _plain(province)]
        if same:
            hits = same
    if len(hits) == 1:
        return hits[0]
    if len(hits) > 1 and dated and terms:
        sitting = [h for h in hits if roster[h][0] in terms and terms[roster[h][0]][0]
                   and terms[roster[h][0]][0] <= dated
                   and (not terms[roster[h][0]][1] or dated <= terms[roster[h][0]][1])]
        if len(sitting) == 1:
            return sitting[0]
    return None


def member_provinces(conn):
    return {k: p for k, p in conn.execute("SELECT member_key, province FROM ar_members "
                                          "WHERE chamber='diputados'")}


def with_roster_names(rows, roster, dated=None, terms=None, provinces=None):
    """rows, with a printed name that match_name misses replaced by the roster
    name loose_match finds for it."""
    W = _wv()
    out = []
    for r in rows:
        if W._ad().match_name(r["diputado"], roster, dated, terms) is None:
            hit = loose_match(r["diputado"], roster, dated, terms, r.get("distrito"), provinces)
            if hit:
                r = dict(r, diputado=hit)
        out.append(r)
    return out


def held_files(conn):
    """Acta file names any route stored as its source_url, or read here."""
    out = set()
    for (url,) in conn.execute("SELECT source_url FROM ar_divisions WHERE chamber='diputados' "
                               "AND source_url LIKE '%.pdf'"):
        out.add(os.path.basename(url or ""))
    for key, payload in conn.execute("SELECT read_key, payload FROM ar_reads WHERE read_key LIKE 'hcdn-supplied/%'"):
        out.add(key.split("/", 1)[1])
    return out - reread_files(conn)


def reread_files(conn):
    """Files stored under an older matcher that left real names unmatched (the
    'LEGISLADOR A DESIGNAR' placeholder of a vacant seat aside): read again,
    their vote kept and topped up, never deleted."""
    out = set()
    for key, payload in conn.execute("SELECT read_key, payload FROM ar_reads WHERE read_key LIKE 'hcdn-supplied/%'"):
        try:
            d = json.loads(payload or "{}")
        except ValueError:
            continue
        if d.get("status") == "ok" and d.get("matcher", 1) < MATCHER and d.get("dropped", 0) > 1:
            out.add(key.split("/", 1)[1])
    return out


def held_actas(conn):
    """{date: [(datetime, acta number or None)]} of every Diputados vote stored."""
    W = _wv()
    out = {}
    for date, clock, num in conn.execute("SELECT date, time, acta_number FROM ar_divisions "
                                         "WHERE chamber='diputados' AND date IS NOT NULL"):
        t = W._ds()._minutes(date, clock)
        if t:
            out.setdefault(t.date().isoformat(), []).append((t, num))
    return out


def already_held(index, date, clock, number):
    """True when another route holds this acta: the same acta number at a time
    within SAME_MINUTES, as printed or three hours out (a UTC reading); a vote
    stored with no acta number counts only within 2 minutes. A plain time
    window alone is too coarse: a long sitting votes every few minutes."""
    W = _wv()
    t = W._ds()._minutes(date, clock)
    if not t:
        return False
    for shift in (0, 3, -3):
        u = t + datetime.timedelta(hours=shift)
        for h, num in index.get(u.date().isoformat(), []):
            gap = abs((u - h).total_seconds()) / 60
            if (num == number and gap <= W._ds().SAME_MINUTES) or (num is None and gap <= 2):
                return True
    return False


def note(conn, name, today, payload):
    conn.execute("INSERT INTO ar_reads (read_key, kind, payload, read_on) VALUES (?,?,?,?) "
                 "ON CONFLICT(read_key) DO UPDATE SET payload=excluded.payload, read_on=excluded.read_on",
                 ("hcdn-supplied/{0}".format(name), "hcdn-supplied", json.dumps(payload), today))


def _province(text):
    flat = _plain(text)
    for prov in PROVINCES:
        if flat == _plain(prov):
            return prov
    return None


def _online_layout(lines, header, rows, seen):
    """The 'acta_online_<id>.pdf' layout of the 2020 batch (15 December
    2026): 'Fecha: 31/07/2020', 'Hora: 17:46', 'Resultado de Votación:' and
    'Presidente:' with their values on the next line, the title on the line
    after '... Reunión', and each deputy on four lines: 'SURNAME, Given',
    bloc, province, vote."""
    for i, ln in enumerate(lines):
        if "auditoría de modificaciones" in ln.lower() or "auditoria de modificaciones" in ln.lower():
            break
        nxt = lines[i + 1] if i + 1 < len(lines) else ""
        m = re.match(r"^Fecha:\s*(\d{2})/(\d{2})/(\d{4})$", ln)
        if m and not header["date"]:
            header["date"] = "{2}-{1}-{0}".format(*m.groups())
            continue
        if re.search(r"Reuni[oó]n$", ln) and not header["title"] and nxt and not nxt.startswith("Acta"):
            header["title"] = nxt[:400]
            continue
        if re.match(r"^Resultado de (la )?Votaci[oó]n:?$", ln) and not header["result"]:
            header["result"] = nxt.split()[0].upper() if nxt else None
            continue
        if ln == "Presidente:" and "," in nxt and nxt not in seen:
            president = nxt
            if not any(r["tipoVoto"] == "PRESIDENTE" for r in rows):
                header.setdefault("_president", president)
            continue
        vote = ln.upper().replace("Ó", "O")
        if vote not in VOTES or vote == "PRESENTE NO IDENTIFICADO" or i < 3:
            continue
        prov = _province(lines[i - 1])
        name = lines[i - 3]
        if not prov or "," not in name or name in seen:
            continue
        seen.add(name)
        rows.append({"diputado": name, "bloque": lines[i - 2].strip() or None, "distrito": prov,
                     "tipoVoto": vote})
    president = header.pop("_president", None)
    if president and president not in seen and rows:
        rows.append({"diputado": president, "bloque": None, "distrito": None, "tipoVoto": "PRESIDENTE"})


def files_in(folder):
    out = []
    for base, _dirs, names in os.walk(folder):
        out += [os.path.join(base, n) for n in names if n.lower().endswith(".pdf")]
    return sorted(out, key=os.path.basename)


def deputies_csv(log=print):
    """votaciones-ar-datasets' legisladores.csv (raw.githubusercontent.com), so
    a deputy our roster lacks or spells otherwise is added as the Wayback
    reader adds them. Empty when it cannot be read; the votes still store."""
    W = _wv()
    try:
        return W.make_client().get_text(W._ds().LEGISLADORES, FEED, "ar-hcdn-supplied-legisladores")
    except Exception as e:  # noqa: BLE001
        log("  [gap] votaciones-ar-datasets deputies: {0}".format(str(e)[:120]))
        return ""


def run(conn, folder, today, log=print, deputies=None):
    W = _wv()
    arr, A = W._ad()._rollcalls(), W._ad()._actas_tool()
    tax, wl = arr.load_terms(), arr.empty_watchlist()
    roster, terms, held = A.roster_index(conn), W._ad().terms_index(conn), W.held_times(conn)
    have, index, again = held_files(conn), held_actas(conn), reread_files(conn)
    provinces = member_provinces(conn)
    stats = {"files": 0, "read": 0, "stored": 0, "held": 0, "votes": 0, "dropped": 0, "gaps": 0}
    for path in files_in(folder):
        name = os.path.basename(path)
        stats["files"] += 1
        if name in have:
            stats["held"] += 1
            continue
        stem = os.path.splitext(name)[0]
        try:
            header, rows = parse_acta(pdf_lines(open(path, "rb").read()), stem)
        except Exception as e:  # noqa: BLE001 - a damaged file is a gap, never a crash
            arr._gap(conn, today, "HCDN supplied acta {0}: {1}".format(name, str(e)[:120]))  # noqa: SLF001
            stats["gaps"] += 1
            continue
        number = int(header["meeting"].rsplit("/", 1)[-1]) if header["meeting"] else None
        rows = with_roster_names(rows, roster, header["date"], terms, provinces)
        if name not in again and header["date"] and already_held(index, header["date"], header["time"], number):
            status, votes, dropped = "held", 0, 0
        else:
            # Checked above by acta number; store_rows' own time-only check is too coarse here.
            status, votes, dropped = W.store_rows(conn, "dip-acta-{0}".format(stem), header, rows, roster,
                                                  terms, held, today, tax, wl, deputies, again=True,
                                                  url=acta_url(name))
            t = W._ds()._minutes(header["date"], header["time"])
            if status == "ok" and t:
                index.setdefault(header["date"], []).append((t, number))
        if status == "unreadable":
            arr._gap(conn, today, "HCDN supplied acta {0}: no date or no deputies read".format(name))  # noqa: SLF001
            stats["gaps"] += 1
            continue
        note(conn, name, today, {"status": status, "votes": votes, "dropped": dropped, "matcher": MATCHER,
                                 "date": header["date"], "time": header["time"]})
        stats["read"] += 1
        stats["stored"] += status == "ok"
        stats["held"] += status == "held"
        stats["votes"] += votes
        stats["dropped"] += dropped
        if status == "ok":
            log("  stored {0}: {1} {2}, {3} deputies ({4} unmatched)".format(
                name, header["date"], header["time"], votes, dropped))
    if stats["stored"]:
        arr.reclassify(conn, tax)
    conn.commit()
    return stats


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--dir", default=DIR)
    ap.add_argument("--date")
    ap.add_argument("--offline", action="store_true", help="skip the deputies list (tests)")
    args = ap.parse_args(argv)
    today = args.date or datetime.date.today().isoformat()
    conn = ar_store.ensure_schema(db.init_db(db.connect(args.db)))
    stats = run(conn, args.dir, today, deputies=None if args.offline else deputies_csv())
    conn.close()
    print("ar-hcdn-supplied: {files} acta files, {read} read ({stored} stored, {held} already held), "
          "{votes} deputy votes, {dropped} unmatched names; {gaps} gap(s)".format(**stats))
    return GAPS_EXIT if stats["gaps"] else 0


if __name__ == "__main__":
    sys.exit(main())
