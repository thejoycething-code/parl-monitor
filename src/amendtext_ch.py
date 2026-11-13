"""Switzerland (Federal Assembly): the minority or individual proposal a vote
puts (19 October 2026).

src/amendtext.py is the design; this is the Parliament Services' source and
identifiers.

THE GAP. In a bill's detailed reading each council votes article by article
between its committee's majority and a minority (or a member's own
proposal), and the record names the options, not what they say: "Art. 16
Abs. 5 - Abstimmung über die Minderheit Zybach" / "Antrag der Mehrheit
(gemäss geltendem Recht)" / "Antrag der Minderheit Zybach (gemäss
Bundesrat)". The vote takes its business's areas; a minority writing
abortion or gender identity into an unrelated bill was invisible. Measured
on the store (sha 6875186d5594, 19 October 2026): 3,698 of the 6,302 votes
put a minority or individual proposal (2,432 Nationalrat, 1,266
Ständerat); 3,327 of them carried no area. (Votes on a Vorstoss -- "Annahme
der Motion" -- need nothing here: the collector already matches the
motion's submitted text.)

THE SOURCE. The Amtliches Bulletin, in the Parliament Services' documented
OData service (ws.parlament.ch/odata.svc, keyless, in
robots_guard.DOCUMENTED_APIS like the collector's reads). The Bulletin prints
each article's proposals before the vote on them, German then French:

    Art. 16 Abs. 5 [GZ] Antrag der Mehrheit [GZ] Gemäss geltendem Recht [VS]
    Antrag der Minderheit [GZ] (Zybach, Andrey, ...)[GZ] Zustimmung zum
    Entwurf des Bundesrates [VS] Art. 16 al. 5 [GZ] Proposition de la
    majorité ...

  * SubjectBusiness?$filter=BusinessNumber eq <n>: the Bulletin's agenda
    items (IdSubject) for the business;
  * Transcript?$filter=IdSubject eq <id>L: their text, in order, with each
    item's council and meeting date.

THE LINK, by the Parliament's own identifiers and the record's own words:
the vote's business (business_id) -> its Bulletin items of the vote's
council and day -> the proposal the vote's meaning names: its kind
(majority, minority I/II/..., a member's own proposal, in German or French,
as the vote is worded) and its first signatory ("Minderheit Zybach" is the
minority whose list opens "(Zybach, ..."). Several such proposals that day
(one minority's proposals on several articles) are told apart by the
article the vote's subject names ("Art. 16 Abs. 5", "Position A202.0130")
against the proposal's heading; still more than one, or none, is a gap. The
other side of the vote is the proposal of the other kind under the same
heading.

THE PURPOSE is the wording of the proposals the vote put, both sides: a
proposal is its own change ("Abs. 2: Die Erhebung von Garantiefondsbeiträgen
... ist nicht zulässig"), or a reference ("Zustimmung zum Entwurf des
Bundesrates", "Streichen") that carries no term. The speeches are not read.
Matched with taxonomy-atch (German) and taxonomy-fr (French) together, as
tools/ch_rollcalls.py loads them for 'ch'.
"""

from __future__ import annotations

import difflib
import html
import os
import re

from src import amendtext, filter as filt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ODATA = "https://ws.parlament.ch/odata.svc/"
SUBJECTS = ODATA + "SubjectBusiness?$filter=BusinessNumber%20eq%20{0}%20and%20Language%20eq%20'DE'&$format=json"
TRANSCRIPT = (ODATA + "Transcript?$filter=IdSubject%20eq%20{0}L%20and%20Language%20eq%20'DE'&$format=json"
              "&$select=ID,SortOrder,Text,MeetingDate,CouncilId&$orderby=SortOrder")
FEED = "ch-amendment-text"
# A Vorstoss or a Federal Council bill voted as a whole (23 October 2026: Chris,
# 'Do whatever else is possible for parity'): its own submitted text.
BUSINESS = (ODATA + "Business?$filter=({0})%20and%20Language%20eq%20'DE'&$format=json"
            "&$select=ID,BusinessShortNumber,BusinessTypeAbbreviation,Title,Description,"
            "SubmittedText,ReasonText,InitialSituation")
BUSINESS_PAGE = "https://www.parlament.ch/de/ratsbetrieb/suche-curia-vista/geschaeft?AffairId={0}"
BUSINESS_BATCH = 25
VORSTOSS = ("Mo.", "Po.", "Pa. Iv.", "Kt. Iv.", "Pet.", "Iv. pa.", "Iv. ct.", "BRG")
PURPOSE_CHARS = amendtext.OPERATIVE_CHARS
COUNCIL_ID = {"NR": 1, "SR": 2}
MAX_PAGES = 20

# Votes whose options are procedural, or on a Vorstoss whose own text the
# collector already matches: entering into the bill, referral back,
# write-off, giving effect to an initiative, adopting a motion, an order
# motion, the vote on the whole, the spending brake. Not read as proposals; since
# 23 October 2026 such a vote on a Vorstoss or a Federal Council bill reads the
# business's own Curia Vista text instead (_business_candidates).
PROCEDURAL = re.compile(r"Eintreten|entrer\s+en\s+mati|Rückweis|renvo[iy]|Classement|classer|Abschreib|"
                        r"die\s+Motion|Folge\s+geben|keine\s+Folge|donner\s+suite|der\s+Motion|la\s+motion|des\s+Postulat|"
                        r"du\s+postulat|Ordnungsantrag|motion\s+d.ordre|Gesamtabstimmung|vote\s+sur\s+l.ensemble|"
                        r"Ausgabenbremse|frein\s+aux\s+dépenses|Dringlichkeit|urgence|Schlussabstimmung|vote\s+final",
                        re.I)
_LABEL = re.compile(r"^(?:(?P<de>Antrag)|(?P<fr>Proposition))\b\s*(?P<rest>.*)$", re.I)
_ROMAN = r"(?:I{1,3}|IV|V|VI{0,3}|IX|X)"


def _clean(markup):
    t = html.unescape(re.sub(r"<[^>]+>", " ", markup or ""))
    t = t.replace("[NB]", " ").replace("\xa0", " ")
    t = re.sub(r"\[PAGE \d+\]", " ", t)
    return " ".join(t.split())


def option(meaning):
    """(lang, kind, roman, name) of a vote's option: "Antrag der Minderheit I
    Flach (gemäss Bundesrat)" -> ('de', 'minority', 'I', 'Flach'); "Proposition
    de la minorité Kälin I" -> ('fr', 'minority', 'I', 'Kälin'); "Antrag
    Glarner" -> ('de', 'member', None, 'Glarner'); None if not a proposal."""
    t = re.sub(r"\([^)]*\)", " ", meaning or "")
    t = " ".join(t.split())
    m = re.match(r"^(?:Antrag\s+der\s+Minderheit|Proposition\s+de\s+la\s+minorit[ée])\b\s*(?P<rest>.*)$", t, re.I)
    if m:
        lang = "de" if t.lower().startswith("antrag") else "fr"
        words = [w.strip(",.") for w in m.group("rest").split()]
        words = [w for w in words if w]
        roman = None
        if words and re.match(r"^{0}$".format(_ROMAN), words[0]):
            roman = words.pop(0)
        elif len(words) > 1 and re.match(r"^{0}$".format(_ROMAN), words[1]):
            roman = words.pop(1)
        return (lang, "minority", roman, _first(words[0] if words else None))
    if re.match(r"^Antrag\s+der\s+(?:Mehrheit|Kommission)\b", t, re.I):
        return ("de", "majority", None, None)
    if re.match(r"^Proposition\s+de\s+la\s+(?:majorit|commission)", t, re.I):
        return ("fr", "majority", None, None)
    m = re.match(r"^Antrag\s+(?!der\b|des\b|auf\b|zur\b|zum\b)(?P<n>[A-ZÄÖÜ][\w\-äöüéè]+)", t)
    if m:
        return ("de", "member", None, m.group("n"))
    m = re.match(r"^Proposition\s+(?!de\b|du\b|des\b)(?P<n>[A-ZÉ][\w\-éèàäöü]+)", t)
    if m:
        return ("fr", "member", None, m.group("n"))
    return None


def _first(name):
    name = (name or "").strip()
    if not name or name.lower() in ("und", "et", "gemäss", "selon", "des", "du"):
        return None
    return name.split()[0]


def proposals(text):
    """[{lang, heading, kind, roman, names, label, text}] of a Bulletin text:
    each proposal of each article, in order."""
    out, heading = [], {"de": "", "fr": ""}
    for seg in (s.strip() for s in (text or "").split("[VS]")):
        parts = [p.strip() for p in seg.split("[GZ]")]
        i = next((k for k, p in enumerate(parts) if _LABEL.match(p) and len(p) < 120), None)
        if i is None:
            continue
        lab = _LABEL.match(parts[i])
        lang = "de" if lab.group("de") else "fr"
        if i > 0:
            head = " ".join(parts[:i])
            if len(head) < 160:
                heading[lang] = head
        rest = parts[i + 1:]
        names = ""
        if rest and re.match(r"^\(.*\)\s*$", rest[0]):
            names, rest = rest[0].strip("() "), rest[1:]
        label = parts[i]
        o = option(label + (" " + names.split(",")[0] if names else ""))
        if o is None:
            continue
        out.append({"lang": lang, "heading": heading[lang], "kind": o[1], "roman": o[2],
                    "names": names, "first": (names.split(",")[0].strip() if names else o[3]),
                    "label": label, "text": " ".join(p for p in rest if p)})
    return out


def _article(subject):
    """The place a vote's subject names, all its lines ("Gewässerschutzgesetz /
    Art. 9 und Art. 27 Abs. 1bis"), up to "- Abstimmung über ..."."""
    return " ".join(re.split(r"\s-\s", (subject or "").replace("\r", " "))[0].split())


_PLACE = re.compile(r"\bArt\.?\s*(\d+[a-z]*)|\b([A-Z]\d{3}\.\d{4})\b|\b(?:Ziff|Ch|Chiffre\s+romain)\.?\s+([IVX]+)\b", re.I)


_SUFFIX = re.compile(r"\b(\d+[a-z]?)\s+(bis|ter|quater|quinquies|sexies|septies|octies|novies|decies)\b", re.I)
# The amended law's number in a bill's annex: the vote says 'Annexe, 3 Loi ...'
# or 'Anhang 4', the Bulletin's heading 'Ch. 3' or 'Ziff. 4' (13 November 2026).
_ANNEX_SUBJECT = re.compile(r"\b(?:Annexe|Anhang|Allegato)\s*,?\s*(?:ch\.|Ziff\.)?\s*(\d+)\b", re.I)
_ANNEX_HEADING = re.compile(r"^\s*(?:Ch|Ziff|Chiff|n)\.\s*(\d+)\b", re.I)


def places(text, heading=False):
    """The article numbers and budget positions a subject or heading names:
    'Chiffre romain II, Art. 75a' -> {'art 75a', 'ziff ii'}; an annex's
    numbered law as 'annex 3'."""
    out = set()
    text = _SUFFIX.sub(r"\1\2", text or "")
    # 'Art. 41 d Abs. 1' is Art. 41d
    text = re.sub(r"\b(Art\.?\s*\d+) ([a-z])(?=\s|$)", r"\1\2", text, flags=re.I)
    m = (_ANNEX_HEADING if heading else _ANNEX_SUBJECT).search(text)
    if m:
        out.add("annex " + m.group(1))
    for m in _PLACE.finditer(text or ""):
        if m.group(1):
            out.add("art " + m.group(1).lower())
        elif m.group(2):
            out.add("pos " + m.group(2))
        else:
            out.add("ziff " + m.group(3).lower())
    return out


_LEAD_ARTICLE = re.compile(r"((?:\bArt\.?|art\.)\s*\d+[a-z]*(?:\s+(?:bis|ter|quater|quinquies|sexies|septies|octies|novies|decies))?)")


def _same_place(heading, article, text=""):
    """A proposal's heading names an article (or budget position) the vote's
    subject names; a 'Ziff.' or an annex's law number both name must agree
    too. In a bill's annex the heading is only the law's number ('Ch. 3') and
    the article opens the proposal's own text ('Art. 3 let. c ...'), so that
    leading article counts as the heading's (13 November 2026)."""
    lead = _LEAD_ARTICLE.search((text or "")[:80])
    h = places(heading, heading=True) | places(lead.group(1) if lead else "")
    a = places(article)
    kind = lambda xs, k: {x for x in xs if x.startswith(k)}  # noqa: E731
    arts_h = {x for x in h if not x.startswith(("ziff", "annex"))}
    arts_a = {x for x in a if not x.startswith(("ziff", "annex"))}
    if not arts_h & arts_a:
        return False
    for k in ("ziff", "annex"):
        if kind(h, k) and kind(a, k) and not kind(h, k) & kind(a, k):
            return False
    return True


def _name_fits(printed, wanted):
    """The Bulletin's first signatory against the name a vote's meaning gives:
    'Stettler-Riem Katja' is the vote's 'Riem', 'Meyer Mattea' its 'Meyer';
    one slip of the record's typing ('Heimgarnter') is forgiven."""
    if not wanted:
        return True
    printed, wanted = (printed or "").lower(), wanted.lower()
    if printed.startswith(wanted):
        return True
    surname = printed.split()[0] if printed.split() else ""
    if any(part == wanted for part in surname.split("-")):
        return True
    return len(wanted) >= 6 and difflib.SequenceMatcher(None, surname, wanted).ratio() >= 0.85


class SwitzerlandReader(amendtext.Reader):
    cc, table, key_col = "ch", "ch_divisions", "division_key"
    version = "1"

    def __init__(self, client):
        self.client = client
        self._tax = None
        self._subjects = {}
        self._texts = {}

    def taxonomy(self):
        if self._tax is None:
            import importlib.util
            from src.amendtext_be import merged_taxonomy
            spec = importlib.util.spec_from_file_location(
                "ch_rollcalls_for_amendtext", os.path.join(ROOT, "tools", "ch_rollcalls.py"))
            ch = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(ch)
            de = filt.load_taxonomy(ch.TAXONOMY_DE, country=ch.TAXONOMY_COUNTRY)
            fr = filt.load_taxonomy(ch.TAXONOMY_FR, country=ch.TAXONOMY_COUNTRY)
            self._tax = (merged_taxonomy(de, fr), ch.empty_watchlist(), None)
        return self._tax

    def candidates(self, conn):
        out = self._proposal_candidates(conn)
        seen = {r["key"]: r for r in out}
        self._pending = []
        for r in self._business_candidates(conn):
            if r["key"] in seen:            # a proposal vote: the business is its fallback
                seen[r["key"]].update(business_type=r["business_type"], short_number=r["short_number"])
            else:
                out.append(r)
            if r["business"] not in self._pending:
                self._pending.append(r["business"])
        return out

    def _business_candidates(self, conn):
        """THE BUSINESS ITSELF (23 October 2026: Chris, 'Do whatever else is
        possible for parity'). A vote on a Vorstoss (motion, postulate,
        parliamentary or cantonal initiative, petition: adopt it, give it effect)
        or on a Federal Council bill as a whole puts the business, and the judge
        saw only its title: 169 of the 198 Swiss votes it left UNCLEAR with no
        text were such votes. Their text is the business's own, in Curia Vista
        (the Business entity of the same OData service): the SubmittedText
        (what a Vorstoss asks; its ReasonText as body) or, for a Federal Council
        bill, its Description and InitialSituation. Linked by business_id
        (Business.ID) alone."""
        try:
            rows = conn.execute(
                "SELECT d.division_key, d.date, d.council, d.business_id, d.subject, d.meaning_yes, "
                "d.meaning_no, d.areas, b.business_type, b.short_number FROM ch_divisions d "
                "JOIN ch_businesses b USING (business_id) WHERE b.business_type IN ({0}) "
                "ORDER BY d.date DESC, d.division_key DESC".format(",".join("?" * len(VORSTOSS))),
                VORSTOSS).fetchall()
        except Exception:                               # noqa: BLE001 - an older store
            return []
        out = []
        for k, d, c, b, s, my, mn, a, bt, sn in rows:
            out.append({"key": k, "date": d, "council": c, "business": b, "subject": s, "yes": my,
                        "no": mn, "areas": a, "business_type": bt, "short_number": sn,
                        "title": "{0} {1} | {2} / {3}".format(bt, sn, " ".join((s or "").split())[:120],
                                                              my, mn)})
        return out

    def _proposal_candidates(self, conn):
        rows = conn.execute(
            "SELECT division_key, date, council, business_id, subject, meaning_yes, meaning_no, areas "
            "FROM ch_divisions WHERE business_id IS NOT NULL AND (meaning_yes LIKE '%Minderheit%' OR "
            "meaning_no LIKE '%Minderheit%' OR meaning_yes LIKE '%minorit%' OR meaning_no LIKE '%minorit%' "
            "OR meaning_yes LIKE 'Antrag %' OR meaning_no LIKE 'Antrag %' OR meaning_yes LIKE 'Proposition %' "
            "OR meaning_no LIKE 'Proposition %') ORDER BY date DESC, division_key DESC")
        out = []
        for k, d, c, b, s, my, mn, a in rows:
            out.append({"key": k, "date": d, "council": c, "business": b, "subject": s, "yes": my, "no": mn,
                        "areas": a, "title": "{0} | {1} / {2}".format(" ".join((s or "").split())[:120], my, mn)})
        return out

    def _sides(self, row):
        sides = [option(row.get("yes")), option(row.get("no"))]
        return sides if all(sides) and any(s[1] in ("minority", "member") for s in sides) else None

    def refs(self, row):
        sides = self._sides(row)
        if not sides or PROCEDURAL.search(" ".join(str(row.get(k) or "") for k in ("subject", "yes", "no"))):
            if row.get("business_type") in VORSTOSS:
                return ["business {0}".format(row["business"]), "the business itself"]
            return []
        return ["business {0}".format(row["business"]), "{0} {1}".format(row["council"], row["date"]),
                "; ".join("{0}{1}{2}".format(s[1], " " + s[2] if s[2] else "", " " + s[3] if s[3] else "")
                          for s in sides)]

    def _day(self, business, council, date):
        """The Bulletin text of a business on one council's day, or raise."""
        if business not in self._subjects:
            d = self.client.get_json(SUBJECTS.format(int(business)), FEED, "subjects-{0}".format(business),
                                     archive=False) or {}
            d = d.get("d") or []
            d = d.get("results", []) if isinstance(d, dict) else d
            self._subjects[business] = sorted({str(r.get("IdSubject")) for r in d if r.get("IdSubject")})
        texts = []
        for sid in self._subjects[business]:
            if sid not in self._texts:
                rows, url = [], TRANSCRIPT.format(int(sid))
                for page in range(MAX_PAGES):
                    t = (self.client.get_json(url, FEED, "subject-{0}-{1}".format(sid, page), archive=False)
                         or {}).get("d") or []
                    rows += t.get("results", []) if isinstance(t, dict) else t
                    url = t.get("__next") if isinstance(t, dict) else None
                    if not url:
                        break
                self._texts[sid] = rows
            for r in self._texts[sid]:
                if str(r.get("MeetingDate")) == date.replace("-", "") and int(r.get("CouncilId") or 0) == COUNCIL_ID[council]:
                    texts.append((int(r.get("SortOrder") or 0), _clean(r.get("Text"))))
        return " [VS] ".join(t for _, t in sorted(texts))

    def _days(self, business, council, before):
        """The council's other days on a business before `before`, newest first
        (read after _day, which loads the business's Bulletin items)."""
        days = set()
        for sid in self._subjects.get(business, []):
            for r in self._texts.get(sid, []):
                d = str(r.get("MeetingDate") or "")
                if len(d) == 8 and int(r.get("CouncilId") or 0) == COUNCIL_ID[council]:
                    iso = "{0}-{1}-{2}".format(d[:4], d[4:6], d[6:])
                    if iso < before:
                        days.add(iso)
        return sorted(days, reverse=True)

    def _business(self, business):
        """The Curia Vista record of a business (DE), asked BUSINESS_BATCH at a time."""
        cache = self.__dict__.setdefault("_records", {})
        if business not in cache:
            want = [business] + [b for b in getattr(self, "_pending", []) if b not in cache and b != business]
            want = want[:BUSINESS_BATCH]
            flt = "%20or%20".join("ID%20eq%20{0}".format(int(b)) for b in want)
            d = self.client.get_json(BUSINESS.format(flt), FEED, "business-{0}".format(business),
                                     archive=False) or {}
            d = d.get("d") or []
            d = d.get("results", []) if isinstance(d, dict) else d
            for b in want:
                cache[b] = None
            for r in d:
                cache[int(r.get("ID"))] = r
        return cache.get(int(business))

    def _fetch_business(self, row, refs):
        try:
            rec = self._business(int(row["business"]))
        except Exception as exc:                        # noqa: BLE001 - fail loud
            return amendtext.unreadable(refs, "Curia Vista: {0}".format(str(exc)[:140]))
        if not rec:
            return amendtext.unreadable(refs, "no Curia Vista record for business {0}".format(row["business"]))
        name = "{0} {1}".format(rec.get("BusinessTypeAbbreviation") or row.get("business_type") or "",
                                rec.get("BusinessShortNumber") or row.get("short_number") or "").strip()
        url = BUSINESS_PAGE.format(int(row["business"]))
        if (rec.get("BusinessTypeAbbreviation") or row.get("business_type")) == "BRG":
            purpose = _clean(rec.get("Description"))
            body = " ".join(x for x in (purpose, _clean(rec.get("InitialSituation"))) if x)
            label = "{0}: the Federal Council's bill".format(name)
        else:
            purpose = _clean(rec.get("SubmittedText"))
            reason = _clean(rec.get("ReasonText"))
            body = " ".join(x for x in (purpose, "Begründung: " + reason if reason else "") if x)
            label = "{0}: submitted text".format(name)
        if not purpose and not body:
            return amendtext.unreadable(refs, "{0}: Curia Vista has no submitted text".format(name))
        return amendtext.Lookup("ok", refs=list(refs), texts=[amendtext.entry(
            label, "business", name, url, purpose or body, body, purpose_chars=PURPOSE_CHARS)])

    def fetch(self, row, refs):
        if "the business itself" in refs:
            return self._fetch_business(row, refs)
        sides = self._sides(row)
        try:
            text = self._day(row["business"], row["council"], row["date"][:10])
        except Exception as exc:                        # noqa: BLE001 - fail loud
            return amendtext.unreadable(refs, "Bulletin: {0}".format(str(exc)[:140]))
        if not text:
            return amendtext.unreadable(refs, "no Bulletin text for business {0} in the {1} on {2}".format(
                row["business"], row["council"], row["date"][:10]))
        props = proposals(text)
        article = _article(row.get("subject"))
        named = [s for s in sides if s[1] in ("minority", "member")][0]
        lang = named[0]

        def fits(p, s):
            if p["lang"] != s[0] or p["kind"] != s[1]:
                return False
            if s[1] == "minority" and (s[2] or None) != (p["roman"] or None):
                return False
            if s[3] and not _name_fits(p["first"], s[3]):
                return False
            return True
        hits = [i for i, p in enumerate(props) if fits(p, named)]
        # The place a vote names, without what it "also counts for" ('(le vote
        # vaut également pour l'art. 4 ...)'): that is the proposal voted.
        where = re.sub(r"\([^)]*\)", " ", article)
        if len(hits) > 1:
            hits = [i for i in hits if _same_place(props[i]["heading"], where, props[i]["text"])] or hits
        if len(hits) > 1 and len({props[i]["heading"] for i in hits}) == len(hits) and \
                len(places(where) - {x for x in places(where) if x.startswith(("ziff", "annex"))}) >= len(hits):
            # One vote on several articles ('Art. 11 Abs. 5 und 6 und Art. 11a'),
            # one proposal under each: the named side is all of them.
            hits = hits[:1] + [i for i in hits[1:]]
            multi = True
        else:
            multi = False
        if len(hits) > 1 and not multi and len({(props[i]["heading"], props[i]["text"]) for i in hits}) == 1:
            # The same proposal on several drafts voted one after another
            # ('Art. 1 und 2 ... Streichen' on three decrees, 30 September
            # 2026): whichever it is, its wording is the same.
            hits = hits[:1]
        if len(hits) == 0 and not multi:
            # Proposals not printed in that day's text (a second reading
            # works from the fold-out): the same proposal, at the same place,
            # in the council's earlier days on the business.
            for when in self._days(row["business"], row["council"], row["date"][:10]):
                earlier = proposals(self._day(row["business"], row["council"], when))
                found = [p for p in earlier if fits(p, named) and _same_place(p["heading"], where, p["text"])]
                if len(found) == 1 or (found and len({(p["heading"], p["text"]) for p in found}) == 1):
                    props = earlier
                    hits = [earlier.index(found[0])]
                    break
        if len(hits) != 1 and not multi:
            return amendtext.unreadable(refs, "{0} proposal(s) of the {1} '{2}' in the Bulletin of {3} ({4})".format(
                len(hits), named[1], named[3] or named[2] or "", row["date"][:10], article[:40]))
        chosen = []
        other = [s for s in sides if s is not named][0]
        for i in hits:
            chosen.append(props[i])
            same = [p for p in props if p["lang"] == lang and p["heading"] == props[i]["heading"]
                    and fits(p, other)]
            if len(same) == 1:
                chosen.append(same[0])
        texts = []
        for p in chosen:
            who = " ({0})".format(p["names"]) if p["names"] else ""
            texts.append(amendtext.entry("{0}{1}, {2}".format(p["label"], who, p["heading"] or article)[:200],
                                         p["kind"] + " proposal", "{0}:{1}".format(row["business"], p["heading"]),
                                         "https://www.parlament.ch/de/ratsbetrieb/amtliches-bulletin",
                                         p["text"], p["text"], purpose_chars=PURPOSE_CHARS))
        return amendtext.Lookup("ok", refs=list(refs), texts=texts)


def make_reader(client):
    return SwitzerlandReader(client)
