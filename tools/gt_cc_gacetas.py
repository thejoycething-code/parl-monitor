#!/usr/bin/env python3
"""Guatemala's Corte de Constitucionalidad: its decisions, from the
summaries of its quarterly Gaceta Jurisprudencial (22 December 2026, thread
"Close and merge more data gaps").

    python3 tools/gt_cc_gacetas.py                  # every issue listed (about 42 PDFs)
    python3 tools/gt_cc_gacetas.py --latest 2       # the newest two issues
    python3 tools/gt_cc_gacetas.py --dry-run

WHY: Guatemala had no court record.

THE SOURCE: https://www.cc.gob.gt/index.php/gaceta-jurisprudencial/ lists
the Court's gazette, one issue a quarter: the issue's SUMARIO (119 to 152,
2016 to mid 2024) and since 153 the whole gazette, both opening with the
same summary of every decision of the quarter, case by case:

    Amparo en Única Instancia                 (the kind of proceeding)
        EXPEDIENTE 3812-2022
        Sentencia 18 de abril de 2023
        SIN LUGAR                             (the outcome)
    Acción constitucional de amparo ... promovida por <party> contra ...
    Acto reclamado: ...

about 650 a quarter, mostly criminal-case amparos. Probed 22 December 2026
from the cloud; plain PDFs with a text layer (pdftotext -layout).

WHAT IS STORED: one row per case and date (key 'gt-cc:<expediente>:<date>'),
the Court's own summary as the summary with the applicant's name taken out
of its opening clause ("promovida por X contra" becomes "promovida contra"),
the outcome as the decision, the proceeding as the formation. Classified on
the summary.
"""

from __future__ import annotations

import argparse
import datetime
import os
import re
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import courts, db  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402

CC = "gt"
FEED = "gt-cc-gacetas"
COURT = "Corte de Constitucionalidad de Guatemala"
INDEX = "https://www.cc.gob.gt/index.php/gaceta-jurisprudencial/"
SOURCE = "cc.gob.gt (Gaceta Jurisprudencial)"
THROTTLE_S = 3.0

MONTHS = {m: i + 1 for i, m in enumerate(
    "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split())}
MONTHS["setiembre"] = 9
PDF = re.compile(r'href="\s*(https?://[^"]*?/(?:SUMARIO|Sumario|Gaceta|GACETA)[^"]*?\.pdf)"')
ISSUE = re.compile(r"(?:SUMARIO|Sumario|Gaceta|GACETA)[-_ ](?:Jurisprudencial[-_ ]|No\.?-?[-_ ]?)?(\d{3})")
CASE = re.compile(r"^\s*EXPEDIENTES?\s+(.+?)\s*$")
WHEN = re.compile(r"^\s*(Sentencia|Auto|Opini[oó]n(?: consultiva)?|Dictamen|Resoluci[oó]n)\s+"
                  r"(?:de\s+)?(\d{1,2}|[a-záéíóú]+(?:\s+y\s+[a-záéíóú]+)?)\s+de\s+([a-záéíóú]+)\s+de\s+(\d{4})[\s_]*$",
                  re.I)
# Sumario 138 (late 2020) writes the day in words: "Sentencia de veintiséis de octubre de 2020".
DAYS = {w: i + 1 for i, w in enumerate(
    "uno dos tres cuatro cinco seis siete ocho nueve diez once doce trece catorce quince dieciséis "
    "diecisiete dieciocho diecinueve veinte veintiuno veintidós veintitrés veinticuatro veinticinco "
    "veintiséis veintisiete veintiocho veintinueve treinta".split())}
DAYS.update({"primero": 1, "un": 1, "treinta y uno": 31, "dieciseis": 16, "veintidos": 22,
             "veintitres": 23, "veintiseis": 26})
OUTCOME = re.compile(r"^\s*([A-ZÁÉÍÓÚÑ ,]{4,60}?)[\s_]*$")
NOISE = re.compile(r"p[àá]g\.\s*\d+|^\s*\d{3}\s+[A-Za-zé]+\s*[-–]\s*[A-Za-zé]+\s+\d{4}\s*$|"
                   r"^\s*Corte de Constitucionalidad\s*/\s*Gaceta|Unidad de Gaceta", re.I)
SECTION = re.compile(r"^\s*((?:amparos?\s+en\s+[uú]nica\s+instancia|apelaci[oó]n(?:es)?\s+de\s+sentencias?\s+de\s+"
                     r"(?:amparo|inconstitucionalidad)[^\n.]{0,40}|inconstitucionalidad(?:es)?\s+(?:de|en|general)"
                     r"[^\n.]{0,70}|opini[oó]n(?:es)?\s+consultivas?|exhibici[oó]n(?:es)?\s+personal(?:es)?|"
                     r"dict[aá]men(?:es)?))\s*$", re.I)
APPLICANT = re.compile(r"\b(promovid[oa]s?|planteada?s?|instad[oa]s?|interpuest[oa]s?)\s+por\s+"
                       r"(?!el Estado|el Ministerio|la Procuradur)(.{3,300}?)(?=,?\s+contra\b)", re.S)


def issues(html):
    """[(issue number, https url)] from the gazette page, one per issue,
    newest first."""
    seen = {}
    for url in PDF.findall(html):
        url = url.strip().replace("//wp-content", "/wp-content")
        m = ISSUE.search(url.rsplit("/", 1)[-1])
        if m:
            seen.setdefault(int(m.group(1)), url.replace("http://", "https://"))
    return sorted(seen.items(), reverse=True)


def pdf_text(raw):
    with tempfile.NamedTemporaryFile(suffix=".pdf") as fh:
        fh.write(raw)
        fh.flush()
        return subprocess.run(["pdftotext", "-layout", fh.name, "-"], capture_output=True,
                              check=True, timeout=300).stdout.decode("utf-8", "replace")


def no_applicant(text):
    """The applicant's name out of the opening clause only ("Acción ...
    promovida por X contra la Corte ..."); any later "por" is left alone."""
    m = APPLICANT.search(text)
    if m is None or m.start() > 120:
        return text
    return text[:m.start()] + m.group(1) + text[m.end():]


def _date(day, month, year):
    day = day.lower()
    day = DAYS.get(re.sub(r"\s+", " ", day)) if not day.isdigit() else int(day)
    try:
        return datetime.date(int(year), MONTHS[month.lower()], int(day)).isoformat()
    except (KeyError, ValueError, TypeError):
        return None


def cases(text):
    """Every decision summarised in one issue's text: dicts with expediente,
    act, date, outcome, section, summary."""
    out, cur, section = [], None, None
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        m = CASE.match(line)
        if m:
            if cur:
                out.append(cur)
            exp = re.sub(r"\s+", " ", m.group(1).replace("\u2013", "-")).strip()
            cur = {"expediente": exp, "act": None, "date": None, "outcome": None,
                   "section": section, "body": []}
            # the next non-empty lines: when, then the outcome
            j = i + 1
            for _ in range(3):
                while j < len(lines) and not lines[j].strip():
                    j += 1
                if j >= len(lines):
                    break
                w = WHEN.match(lines[j])
                if w and not cur["date"]:
                    cur["act"], cur["date"] = w.group(1).capitalize(), _date(*w.group(2, 3, 4))
                    j += 1
                    continue
                o = OUTCOME.match(lines[j])
                if o and cur["date"] and not cur["outcome"]:
                    cur["outcome"] = o.group(1).strip()
                    j += 1
                break
            i = j
            continue
        s = SECTION.match(line)
        # A heading, not the summary's own first line (Sumario 134 indents
        # its summaries as deeply as its headings): never straight after a
        # case's date, never a line that names who brought the case.
        if s and not (cur is not None and not cur["body"]) \
                and not re.search(r"\b(?:promovi|plantea|interpu|por\s)", s.group(1)):
            section = re.sub(r"\s+", " ", s.group(1)).strip()
            if section.isupper():                   # older issues print headings in capitals
                section = section[0] + section[1:].lower()
            if cur:
                out.append(cur)
                cur = None
            i += 1
            continue
        if cur is not None and line.strip() and not NOISE.search(line):
            cur["body"].append(line.strip())
        i += 1
    if cur:
        out.append(cur)
    for c in out:
        c["summary"] = no_applicant(re.sub(r"\s+", " ", " ".join(c.pop("body"))).strip())
    return [c for c in out if c["date"]]


def plausible(case, today):
    """A decision dated after the run (Gaceta 157 prints one '2027') is a
    misprint: kept out rather than stored under a wrong year."""
    return case["date"] <= today


def row_of(case, issue, url):
    exp = case["expediente"]
    first = re.split(r",| y | Y ", exp)[0].strip()
    head = "Expediente {0}".format(exp)
    if case["section"]:
        head = "{0}, {1}".format(case["section"], head)
    # The title is the proceeding, the case and the outcome only: the summary's
    # opening names the courts below, which the classifier must not see
    # unmasked (src/courts.py MASKS["gt"] masks the summary, not the title).
    if case["outcome"]:
        head += " ({0})".format(case["outcome"].lower())
    return {
        "ruling_key": "gt-cc:{0}:{1}".format(first, case["date"]), "court": COURT,
        "kind": "ruling", "case_no": exp, "date": case["date"],
        "title": courts.clip(head, 400),
        "summary": courts.clip(case["summary"], 4000) or None,
        "decision": " ".join(x for x in (case["act"], case["outcome"]) if x) or None,
        "formation": case["section"],
        "url": url, "source": "{0}, issue {1}".format(SOURCE, issue),
    }


def pull(conn, client, today, tax, latest=None, log=print):
    """(issues read, rows, new, ours, gaps)."""
    try:
        html = client.get_text(INDEX, FEED, "index")
    except FetchError as exc:
        db.record_gap(conn, FEED, "gazette page unreadable: {0}".format(str(exc)[:120]), today)
        conn.commit()
        return 0, 0, 0, 0, 1
    todo = issues(html)
    if latest:
        todo = todo[:latest]
    read = rows = new = ours = gaps = 0
    for issue, url in todo:
        try:
            got = cases(pdf_text(client.get_bytes(url, FEED, "issue-{0}".format(issue), timeout=180)))
        except (FetchError, subprocess.SubprocessError, OSError) as exc:
            db.record_gap(conn, FEED, "issue {0} unreadable: {1}".format(issue, str(exc)[:120]), today)
            conn.commit()
            gaps += 1
            continue
        if not got:
            db.record_gap(conn, FEED, "issue {0}: no decisions read ({1})".format(issue, url), today)
            gaps += 1
        read += 1
        bad = [c for c in got if not plausible(c, today)]
        for c in bad:
            db.record_gap(conn, FEED, "issue {0}: expediente {1} dated {2}, after today: "
                          "misprint, not stored".format(issue, c["expediente"], c["date"]), today)
            gaps += 1
        for case in (c for c in got if plausible(c, today)):
            row = row_of(case, issue, url)
            is_new, areas = courts.upsert(conn, CC, row, tax, today)
            rows += 1
            new += is_new
            if courts.on_ground(areas):
                ours += 1
                if is_new:
                    log("  [court] {0} {1} {2}: {3}".format(row["date"], row["ruling_key"], areas,
                                                         row["title"][:80]))
        conn.commit()
        log("  issue {0}: {1} decision(s)".format(issue, len(got)))
    return read, rows, new, ours, gaps


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--raw-dir", default=os.path.join(ROOT, "data", "raw"))
    ap.add_argument("--latest", type=int, help="only the newest N issues")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)
    today = datetime.date.today().isoformat()
    tax = courts.load_taxonomy(CC)
    conn = db.init_db(db.connect(":memory:" if args.dry_run else args.db))
    client = HttpClient(raw_dir=args.raw_dir, throttle=THROTTLE_S)
    read, rows, new, ours, gaps = pull(conn, client, today, tax, latest=args.latest)
    print("gt-cc-gacetas: {0} issue(s), {1} decision(s), {2} new, {3} on our ground{4}.".format(
        read, rows, new, ours, " (dry run, nothing stored)" if args.dry_run else ""))
    conn.close()
    return 3 if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
