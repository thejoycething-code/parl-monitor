"""Slovakia: the floor amendments an MP read out in debate (20 December 2026:
Chris, "work on scoring them and all of the other issues").

src/amendtext.py is the design; src/amendtext_sk.py is the National Council's
reader, and this is its second route, for the votes it said it could not read.

THE GAP. Most Slovak votes the judge held UNCLEAR for want of text are on an
MP's own amendment from the debate: "Hlasovanie o pozmeňujúcich a doplňujúcich
návrhoch z rozpravy - posl. Ľ. Galko, 2. návrh - bod 337." (624 of 945 on the
store of 20 December 2026; 307 of them Galko's to the Criminal Code, print
9/106, February 2024). The signed sheets on www.nrsr.sk are scans, and since
21 October 2026 programs may read only www.nrsr.sk/opendata/ there anyway.

THE SOURCE. The MP reads the amendment out: the rules of procedure have the
mover present it in the debate ("Pozmeňovací a doplňujúci návrh poslanca
Národnej rady Slovenskej republiky Ľubomíra Galka k vládnemu návrhu zákona,
ktorým sa mení a dopĺňa zákon č. 300/2005 Z. z. ... 1. V čl. I sa vypúšťa bod
2. ..."), so the words are in the stenographic record. That record is read
from SloPal (NaiveNeuron, CC BY 4.0, 2001 to November 2024; tools/sk_slopal.py
has the why and the credit) through Hugging Face's documented dataset-viewer
filter, never from nrsr.sk:

    https://datasets-server.huggingface.co/filter?dataset=NaiveNeuron/SloPal
        &config=default&split=train&where=<SQL>&length=100

with where = session_num (the schôdza), snapshot (the sitting day, within
WINDOW_DAYS before the vote), last_name LIKE the mover's stem (the label
declines it: "posl. Bittó Cigánikovej") and the transcript naming "návrh
poslan..." (the heading). Checked from the cloud on 20 December 2026: meeting 9
of the 9th term, 1 January to 8 February 2024, gives the four speeches that
present amendments, Galko's of 2 February among them (108,386 characters, his
three proposals read in full as far as time allowed).

THE LINK, by what the record itself says, never by a title alone: the vote's
meeting and mover -> that mover's speeches in that meeting holding a proposal
heading -> the headings whose next words name the vote's bill (a law number
"č. 300/2005" the print's title carries, the print number, or most of the
title's words) -> the n-th such proposal when the label numbers it ("2.
návrh", "návrh č. 5"), the only one when it does not -> the n-th numbered
point when the label names points ("bod 337"). Points are found in sequence
(1., 2., 3. ...), each opening an amending instruction ("V čl. I ...", "Za §
...", "Čl. II ..."), so "sa vypúšťa bod 2. Nasledujúce body ..." is not a new
point. Anything else, or a proposal cut off before the point (the chair ends
a speech; the rest may be read later or handed in), is a gap.

THE PURPOSE is the point voted (or the proposal's opening when the vote put
the whole proposal); the proposal stays as the text.
"""

from __future__ import annotations

import datetime
import json
import os
import re
import unicodedata
from urllib.parse import urlencode

from src import amendtext

FILTER = "https://datasets-server.huggingface.co/filter?"
DATASET = "NaiveNeuron/SloPal"
CREDIT = "SloPal / NaiveNeuron, CC BY 4.0"
STENO_CREDIT = "NR SR stenographic record, via PiotrSty/nrsr-steno-slovak"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SLOPAL_END = "2024-11-30"           # the corpus's last sitting (tools/sk_slopal.py)
WINDOW_DAYS = 90                    # a second reading's debate, before its votes
PAGE = 100
OPENING_CHARS = 1500

_FLOOR = re.compile(r"z\s+rozpravy\s*[-–]?\s*(?:posl\.\s*|poslan\w*\s+)?(?P<rest>.+)$", re.I | re.S)
_INITIAL = re.compile(r"^(?:[A-ZÁ-Ž][a-zá-ž]?\.\s*)+")
_ORDINAL = re.compile(r"(?:(?P<a>\d+)\.\s*návrh(?!ov)|návrh\w*\s*č\.\s*(?P<b>\d+))", re.I)
_POINTS = re.compile(r"\bbod\w*\s*(?:č\.\s*)?(?P<nums>\d+(?:\s*(?:,|\ba\b|až|-|–)\s*\d+)*)", re.I)
# "pozmeňujúci a doplňujúci návrh", or with a comma: "pozmeňujúci, doplňujúci
# návrh k vládnemu návrhu zákona" (Vitteková, 8 December 2015).
_HEADING = re.compile(r"(?:pozme[ňn]ujúc|pozme[ňn]ovac)\w*(?:\s*,\s*doplňujúc\w*|\s+a\s+doplňujúc\w*)?\s+návrh\w*\s+"
                      r"(?:poslan\w*|k\s+(?:vládnemu\s+)?návrhu\s+(?:ústavného\s+)?zákona)", re.I)
# An MP who reads a proposal out without its formal heading: "Preto by som
# teraz prečítala môj návrh. V čl. I sa ..." (the proposal text must start
# within a few words, with the usual opening of an amendment).
_INFORMAL = re.compile(r"(?:preč[ií]ta\w*|predkladám|podávam|predlož\w*|da[lť]\w*)\s+(?:\w+\s+){0,3}?(?:pozme\w+\s+(?:a\s+doplňujúc\w*\s+)?)?"
                       r"návrh\w*[.:]?\s+(?:(?:ktorý|ktorým|ktoré)\s+znie[:.]?\s+)?(?:Po\s+prvé[.,:]?\s+)?(?=(?:V\s+čl\.|V\s+článku|V\s+§|Čl\.|Článok|"
                       r"\d\.\s+V\s|1\.\s))", re.I)
# A heading that points at the bill under debate instead of naming it:
# "predniesť pozmeňujúci návrh k predkladanému zákonu" (Jurzyca, 12 October
# 2016). Read only in a speech with no formal heading, on this bill
# (about_bill), when it is the only one (25 December 2026).
_DEICTIC = re.compile(r"(?:pozme[ňn]ujúc|pozme[ňn]ovac)\w*(?:\s*,\s*doplňujúc\w*|\s+a\s+doplňujúc\w*)?\s+návrh\w*\s+"
                      r"k\s+(?:predkladanému|predloženému|prerokúvanému|prerokovávanému|tomuto|uvedenému)\s+"
                      r"(?:vládnemu\s+)?(?:návrhu\s+)?(?:ústavného\s+)?zákon\w*", re.I)
_TITLE_STOP = {"ktorym", "meni", "dopla", "zakon", "zakona", "zmene", "doplneni", "niektorych", "zakonov",
               "neskorsich", "predpisov", "zneni", "vladny", "navrh", "ktorou", "ustavny", "ustavneho"}
_OPENER = r"(?:V\s|Za\s|Čl\.|Čl\s|Článok|Doterajš|Príloh|Názov|Vypúšťa|Nad\s|Pod\s|Zákon\s|Slová|Text\s|Poznámk)"
_NOT_A_POINT = re.compile(r"(?:\bbod\w*|ods\.|písm\.|§|čl\.|č\.|\bbodu)\s*$", re.I)


def fold(text):
    t = unicodedata.normalize("NFKD", str(text or "").lower())
    return " ".join("".join(c for c in t if not unicodedata.combining(c)).split())


def floor_ref(label):
    """{'mover', 'stem', 'ordinal', 'points'} of a vote on an MP's floor
    amendment, or None. 'points' [] = the whole proposal."""
    t = " ".join((label or "").split())
    m = _FLOOR.search(t)
    if not m:
        return None
    rest = m.group("rest").strip()
    name = re.split(r"\s*(?:,|\(|\s[-–]\s|\s(?=\d)|\.\s*$|\.\s+(?=\d|Hlas|[A-ZÁ-Ž][a-zá-ž]+\s))", _INITIAL.sub("", rest), maxsplit=1)[0]
    name = re.sub(r"\s*[-–].*$", "", name).strip(" .")
    if not name or len(name) < 3 or re.search(r"\d", name) or not name[0].isupper():
        return None
    tail = rest[len(_INITIAL.match(rest).group(0)) if _INITIAL.match(rest) else 0:][len(name):]
    o = _ORDINAL.search(tail)
    p = _POINTS.search(tail)
    pts = []
    if p:
        for part in re.split(r"\s*(?:,|\ba\b)\s*", p.group("nums")):
            r = re.match(r"^(\d+)\s*(?:až|-|–)\s*(\d+)$", part.strip())
            if r:
                a, b = int(r.group(1)), int(r.group(2))
                if not a < b <= a + 400:
                    return None
                pts.extend(range(a, b + 1))
            elif part.strip().isdigit():
                pts.append(int(part))
    words = name.split()
    surname = " ".join(words[1:]) if len(words) > 1 and _is_given(words[0]) else name
    stem = surname[:-3] if len(surname) > 6 else surname[:-1] if len(surname) > 3 else surname
    return {"mover": name, "stem": stem, "ordinal": int(o.group("a") or o.group("b")) if o else None,
            "points": sorted(set(pts))}


def _is_given(word):
    """'Milan Majerský': a given name first (a short list is enough: the label
    usually gives an initial or the surname alone)."""
    return fold(word) in {"milan", "peter", "jan", "jozef", "martin", "michal", "tomas", "lubomir", "ondrej",
                          "igor", "robert", "richard", "boris", "juraj", "marian", "miroslav", "vladimir",
                          "maria", "anna", "jana", "lucia", "veronika", "zuzana", "katarina", "eva", "monika",
                          "romana", "simona", "natalia", "gabor", "laszlo", "stefan", "pavol", "frantisek",
                          "alojz", "anton", "dusan", "erik", "ivan", "jaroslav", "karol", "ladislav", "lubos",
                          "matus", "milos", "radovan", "rastislav", "roman", "stanislav", "tibor", "viliam"}


def filter_url(meeting, since, until, stem, offset=0):
    where = ('"session_num"={0} AND "snapshot">=\'{1}\' AND "snapshot"<=\'{2}\' AND "last_name" LIKE \'{3}%\' '
             'AND ("transcript" LIKE \'%návrh poslan%\' OR "transcript" LIKE \'%prečít%návrh%\' '
             'OR "transcript" LIKE \'%návrh%prečít%\' OR "transcript" LIKE \'%predkladám%návrh%\' '
             'OR "transcript" LIKE \'%podávam%návrh%\' OR "transcript" LIKE \'%predlož%návrh%\' '
             'OR "transcript" LIKE \'%návrh k vládnemu návrhu%\' OR "transcript" LIKE \'%návrh k návrhu zákona%\')').format(int(meeting), since, until, stem.replace("'", "''"))
    return FILTER + urlencode({"dataset": DATASET, "config": "default", "split": "train", "where": where,
                               "offset": offset, "length": PAGE})


def same_bill(window, title, tlac):
    """True when the words after a proposal heading name the vote's bill."""
    w = fold(window)
    if tlac and re.search(r"tla\w*\s+(?:c\.\s*)?{0}\b".format(re.escape(str(tlac))), w):
        return True
    laws = re.findall(r"č\.\s*(\d+/\d{4})", title or "")
    if laws:
        # "zákon 448/2008 Z. z." as read out, without "č." (Gaborčáková, 28 November 2016)
        return any(re.search(r"(?<![\d/]){0}\b".format(re.escape(x)), w) for x in laws[:1])
    words = [x for x in re.findall(r"\w{5,}", fold(re.sub(r"^.*?návrh\w*\s+zákona", "", title or "", flags=re.I)))][:8]
    return bool(words) and sum(1 for x in words if x in w) >= max(3, len(words) * 3 // 4)


def about_bill(text, title, tlac):
    """True when a whole speech is on this bill: it names the print or the
    law, or most of the title's distinctive words (at least two)."""
    w = fold(text)
    if tlac and re.search(r"tla\w*\s+(?:c\.\s*)?{0}\b".format(re.escape(str(tlac))), w):
        return True
    laws = re.findall(r"č\.\s*(\d+/\d{4})", title or "")
    if laws and re.search(r"(?<![\d/]){0}\b".format(re.escape(laws[0])), w):
        return True
    words = [x for x in re.findall(r"\w{5,}", fold(re.sub(r"^.*?návrh\w*\s+zákona", "", title or "", flags=re.I)))
             if x not in _TITLE_STOP][:6]
    return len(words) >= 2 and sum(1 for x in words if x in w) >= max(2, -(-len(words) * 2 // 3))


def proposals(speeches, title, tlac):
    """[(speech, start, end)] of the proposals for this bill in the mover's
    speeches, in debate order; a heading restated within 600 characters
    ("Ešte raz, opravujem sa, ...") is the same proposal."""
    out = []
    for sp in speeches:
        text = sp.get("transcript") or ""
        heads = [m.start() for m in _HEADING.finditer(text)]
        kept = []
        for h in heads:
            if kept and h - kept[-1] < 600:
                continue
            kept.append(h)
        for i, h in enumerate(kept):
            end = kept[i + 1] if i + 1 < len(kept) else len(text)
            if same_bill(text[h:h + 600], title, tlac):
                out.append((sp, h, end))
        if not kept:
            # no formal heading: one proposal read out informally, in a speech on this bill
            deictic = list(_DEICTIC.finditer(text))
            informal = list(_INFORMAL.finditer(text))
            if len(deictic) == 1 and about_bill(text, title, tlac):
                out.append((sp, deictic[0].start(), len(text)))
            elif len(informal) == 1 and about_bill(text, title, tlac):
                out.append((sp, informal[0].start(), len(text)))
    return out


def points(text):
    """{n: text} of a proposal's numbered points, found in sequence."""
    out, pos, n, starts = {}, 0, 1, []
    while True:
        pat = re.compile(r"(?<![\d.])" + str(n) + r"\.\s+(?=" + _OPENER + ")")
        m = pat.search(text, pos)
        while m and _NOT_A_POINT.search(text[max(0, m.start() - 12):m.start()]):
            m = pat.search(text, m.end())
        if not m:
            break
        starts.append((n, m.start(), m.end()))
        pos, n = m.end(), n + 1
    for i, (k, _s, e) in enumerate(starts):
        end = starts[i + 1][1] if i + 1 < len(starts) else len(text)
        out[k] = text[e:end].strip()
    return out


class FloorMixin:
    """The floor-amendment route of src/amendtext_sk.SlovakiaReader."""

    def floor_candidates(self, conn):
        rows = conn.execute(
            "SELECT d.voting_id, substr(d.date, 1, 10), d.name, d.bill_key, d.areas, d.meeting, b.title "
            "FROM sk_divisions d LEFT JOIN sk_bills b ON b.bill_key = d.bill_key "
            "WHERE d.name LIKE '%z rozpravy%' AND d.bill_key IS NOT NULL AND d.meeting IS NOT NULL "
            "ORDER BY d.date DESC, d.voting_id DESC")
        return [dict(zip(("key", "date", "title", "bill_key", "areas", "meeting", "bill_title"), r), floor=True)
                for r in rows]

    def floor_refs(self, row):
        ref = floor_ref(row.get("title"))
        if not ref or not row.get("bill_key") or not row.get("date"):
            return []
        out = ["tlač {0}".format(row["bill_key"]), "posl. {0}".format(ref["mover"])]
        if ref["ordinal"]:
            out.append("návrh {0}".format(ref["ordinal"]))
        if ref["points"]:
            out.append("body {0}".format(",".join(str(p) for p in ref["points"])))
        return out

    def _speeches(self, meeting, date, stem):
        key = (meeting, date, stem)
        if key not in self._floor:
            until = date[:10]
            since = (datetime.date.fromisoformat(until) - datetime.timedelta(days=WINDOW_DAYS)).isoformat()
            rows, offset = [], 0
            while True:
                url = filter_url(meeting, since, until, stem, offset)
                got = json.loads(self.client.get_text(url, FEED_FLOOR, "slopal-{0}-{1}-{2}".format(
                    meeting, until, fold(stem).replace(" ", "_")), archive=False))
                if got.get("error"):
                    raise ValueError("SloPal filter: {0}".format(str(got["error"])[:120]))
                rows += [r["row"] for r in got.get("rows") or []]
                offset += PAGE
                if offset >= int(got.get("num_rows_total") or 0):
                    break
            rows.sort(key=lambda r: (str(r.get("snapshot")), int(r.get("segment_num") or 0)))
            self._floor[key] = rows
        return self._floor[key]

    def _steno(self, date, stem):
        """After SloPal: the mover's speeches holding a proposal heading in the
        NR SR's stenographic record as the Mini keeps it (the Hugging Face
        dataset PiotrSty/nrsr-steno-slovak, downloaded by
        jobs/sk-steno-backfill.sh into ~/runner/cache/sk-steno/; the dataset
        has since gone private, so no other copy is read). SK_STENO_PARQUET
        names the file; pyarrow comes from the job's own folder. The record
        gives the sitting date but no meeting number, so the window alone
        bounds it. None when there is no copy here."""
        if self._steno_rows is None:
            path = os.environ.get("SK_STENO_PARQUET")
            if not path or not os.path.exists(path):
                self._steno_rows = False
            else:
                import importlib.util
                import sys
                lib = os.environ.get("SK_STENO_PYLIB")
                if lib and lib not in sys.path:
                    sys.path.append(lib)            # last: it never shadows the Mini's own modules
                spec = importlib.util.spec_from_file_location("sk_steno_hf_for_amendtext",
                                                              os.path.join(ROOT, "tools", "sk_steno_hf.py"))
                st = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(st)
                rows = []
                for rec in st.parquet_records(path):
                    text = rec.get("text") or ""
                    if str(rec.get("created") or "")[:10] > SLOPAL_END and _HEADING.search(text):
                        rows.append({"transcript": text, "speaker": rec.get("author"), "id": rec.get("id"),
                                     "snapshot": str(rec.get("created"))[:10], "segment_num": 0,
                                     "last_name": (rec.get("author") or "").split(",")[0].strip()})
                rows.sort(key=lambda r: (r["snapshot"], str(r["id"])))
                self._steno_rows = rows
        if self._steno_rows is False:
            return None
        until = date[:10]
        since = (datetime.date.fromisoformat(until) - datetime.timedelta(days=WINDOW_DAYS)).isoformat()
        f = fold(stem)
        return [r for r in self._steno_rows
                if since <= r["snapshot"] <= until and fold(r["last_name"]).startswith(f)]

    def floor_fetch(self, row, refs):
        ref = floor_ref(row.get("title"))
        credit = CREDIT
        if row["date"] > SLOPAL_END:
            speeches = self._steno(row["date"], ref["stem"])
            if speeches is None:
                return amendtext.unreadable(refs, "SloPal ends {0}; the NR SR record after it is read only from "
                                                  "the Mini's copy (SK_STENO_PARQUET)".format(SLOPAL_END))
            credit = STENO_CREDIT
            return self._from_speeches(row, refs, ref, speeches, credit, "steno")
        try:
            speeches = self._speeches(row["meeting"], row["date"], ref["stem"])
        except Exception as exc:                        # noqa: BLE001 - fail loud
            return amendtext.unreadable(refs, "SloPal: {0}".format(str(exc)[:160]))
        return self._from_speeches(row, refs, ref, speeches, credit, "slopal")

    def _from_speeches(self, row, refs, ref, speeches, credit, prefix):
        tlac = row["bill_key"].split("/", 1)[-1]
        props = proposals(speeches, row.get("bill_title") or "", tlac)
        if not props:
            return amendtext.unreadable(refs, "no proposal by {0} to print {1} in the {2} record of meeting {3} "
                                              "({4} speech(es) with a heading)".format(
                                                  ref["mover"], tlac, "SloPal" if prefix == "slopal" else "steno",
                                                  row["meeting"], len(speeches)))
        n = ref["ordinal"]
        if n is None and len(props) != 1:
            return amendtext.unreadable(refs, "the vote numbers no proposal and {0} made {1} to print {2}".format(
                ref["mover"], len(props), tlac))
        if n is not None and n > len(props):
            return amendtext.unreadable(refs, "proposal {0} named, {1} read out by {2} to print {3}".format(
                n, len(props), ref["mover"], tlac))
        sp, start, end = props[(n or 1) - 1]
        text = (sp.get("transcript") or "")[start:end]
        when = "{0}, {1} {2}".format(sp.get("speaker") or ref["mover"], sp.get("snapshot"), credit)
        src_id = "{0}/{1}".format(prefix if prefix == "slopal" else "nrsr-steno-hf", sp.get("id"))
        what = "proposal {0} of {1} (read out {2})".format(n or 1, sp.get("speaker") or ref["mover"],
                                                           sp.get("snapshot"))
        texts = []
        if ref["points"]:
            pts = points(text)
            missing = [p for p in ref["points"] if p not in pts]
            if missing:
                return amendtext.unreadable(refs, "point(s) {0} not in {1} as read out ({2} points read; "
                                                  "{3})".format(", ".join(str(p) for p in missing[:6]), what,
                                                                len(pts), src_id))
            for p in ref["points"]:
                texts.append(amendtext.entry("bod {0} of {1}".format(p, what), "floor amendment",
                                             "{0} bod {1}".format(src_id, p), None, pts[p], pts[p],
                                             purpose_chars=amendtext.OPERATIVE_CHARS))
        texts.append(amendtext.entry(what, "floor amendment", src_id, None,
                                     "" if ref["points"] else text[:OPENING_CHARS], text + "\n(" + when + ")",
                                     purpose_chars=amendtext.OPERATIVE_CHARS))
        return amendtext.Lookup("ok", refs=list(refs) + [src_id], texts=texts)


FEED_FLOOR = "sk-amendment-text"
