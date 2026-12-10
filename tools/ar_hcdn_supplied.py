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
_STEM = re.compile(r"^(\d+)([OE])([ET])(\d+)_(\d+)_R(\d+)$")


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
    s = _STEM.match(stem)
    if s and not header["meeting"]:
        header["meeting"] = "acta/{0}".format(int(s.group(5)))
    return header, rows


def held_files(conn):
    """Acta file names any route stored as its source_url, or read here."""
    out = set()
    for (url,) in conn.execute("SELECT source_url FROM ar_divisions WHERE chamber='diputados' "
                               "AND source_url LIKE '%.pdf'"):
        out.add(os.path.basename(url or ""))
    for (key,) in conn.execute("SELECT read_key FROM ar_reads WHERE read_key LIKE 'hcdn-supplied/%'"):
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
    have, index = held_files(conn), held_actas(conn)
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
        if header["date"] and already_held(index, header["date"], header["time"], number):
            status, votes, dropped = "held", 0, 0
        else:
            # Checked above by acta number; store_rows' own time-only check is too coarse here.
            status, votes, dropped = W.store_rows(conn, "dip-acta-{0}".format(stem), header, rows, roster,
                                                  terms, held, today, tax, wl, deputies, again=True,
                                                  url=ACTA_URL.format(name))
            t = W._ds()._minutes(header["date"], header["time"])
            if status == "ok" and t:
                index.setdefault(header["date"], []).append((t, number))
        if status == "unreadable":
            arr._gap(conn, today, "HCDN supplied acta {0}: no date or no deputies read".format(name))  # noqa: SLF001
            stats["gaps"] += 1
            continue
        note(conn, name, today, {"status": status, "votes": votes, "dropped": dropped,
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
