"""Quebec's National Assembly committees by name and day (22 December 2026).

The Assembly's video archive (assnat.qc.ca, keyless) lists each committee sitting ("Séances des commissions",
category 3) through the search its archive page uses: a JSON POST to /Gabarits/RefonteVA_Archives.aspx/Rechercher
with the day as the period, page 0, after the archive page has been opened once (its session cookie). Each result's
page names the sitting's MP4 and HLS ("hndUrlVideoAudio"). The committees' chairs call members by riding as the
President does in the House ("M. le député de Rosemont. Merci, M. le Président."), so a sitting heard on the Mini
is read by es_youtube.turns_qc."""

import html
import http.cookiejar
import json
import re
import unicodedata
import urllib.request

ROOT = "https://www.assnat.qc.ca"
ARCHIVE = ROOT + "/fr/video-audio/archives-parlementaires/travaux-commissions/index.html"
SEARCH = ROOT + "/Gabarits/RefonteVA_Archives.aspx/Rechercher"
UA = "CitizenGO-ParlMonitor/1.0"
COMMITTEES = 3          # the archive's category: "Séances des commissions"
TIMEOUT = 30


def fold(s):
    s = unicodedata.normalize("NFKD", s or "")
    return "".join(c for c in s if not unicodedata.combining(c)).lower()


class Site:
    """The archive's search, with the session cookie its page sets (the search answers 404 without the
    XMLHttpRequest header jQuery sends, and an empty list without the session)."""

    def __init__(self, opener=None):
        self.opener = opener or urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
        self.opened = False

    def get(self, url):
        return self.opener.open(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=TIMEOUT).read()

    def search(self, day):
        if not self.opened:
            self.get(ARCHIVE)
            self.opened = True
        body = {"motsCles": "", "categories": str(COMMITTEES), "sousCategories": "", "sessionLegislature": "",
                "debutPeriode": day.isoformat(), "finPeriode": day.isoformat(), "numPage": "0",
                "quantiteParPage": "100", "codeLangue": "fr", "rafraichirEtatPagination": "true"}
        req = urllib.request.Request(SEARCH, data=json.dumps(body).encode("utf-8"), headers={
            "User-Agent": UA, "Content-Type": "application/json; charset=utf-8", "X-Requested-With": "XMLHttpRequest"})
        return self.opener.open(req, timeout=TIMEOUT).read()


def meetings(raw):
    """The search's answer -> [{"id", "committee", "title", "url"}], as listed (latest first)."""
    d = (json.loads(raw) or {}).get("d") or {}
    out = []
    for x in d.get("Donnees") or []:
        if not x.get("Id") or not x.get("UrlPage"):
            continue
        out.append({"id": str(x["Id"]), "committee": html.unescape(x.get("SousCategorie") or ""),
                    "title": html.unescape(x.get("Titre") or ""), "url": ROOT + x["UrlPage"].split("?")[0]})
    return out


def media(page):
    """A sitting's page -> its MP4 (else its HLS), or None."""
    page = page.decode("utf-8", "replace") if isinstance(page, bytes) else page
    mp4 = re.search(r"https://www\.assnat\.qc\.ca/video/[\w/.-]+\.mp4", page)
    if mp4:
        return mp4.group(0)
    hls = re.search(r'id="hndUrlVideoAudio"\s+value="([^"]+\.m3u8)"', page) or re.search(
        r'value="([^"]+\.m3u8)"\s+[^>]*id="hndUrlVideoAudio"', page)
    return html.unescape(hls.group(1)) if hls else None


STOP = {"commission", "commissions", "committee", "quebec", "national", "nationale", "assemblee", "assembly", "seance",
        "sitting", "meeting", "clip", "december", "decembre", "november", "novembre", "standing", "permanente"}
ASKED_FR = {"health": "sante", "social": "sociaux", "finance": "finances", "finances": "finances",
            "public": "publiques", "education": "education", "culture": "culture", "economy": "economie",
            "work": "travail", "labour": "travail", "institutions": "institutions", "transport": "transports",
            "environment": "environnement", "agriculture": "agriculture", "energy": "energie",
            "citizens": "citoyens", "territory": "territoire", "planning": "amenagement",
            "administration": "administration"}


def chosen(found, text, name=""):
    """The day's sittings, those of the committee the request names first (by its words, English or French)."""
    asked = {w for w in re.findall(r"[a-z]{4,}", fold((text or "").replace(name, " ") if name else text or ""))} - STOP
    asked |= {ASKED_FR[w] for w in list(asked) if w in ASKED_FR}
    score = lambda m: len(asked & set(re.findall(r"[a-z]{4,}", fold(m["committee"] + " " + m["title"]))))
    best = max([score(m) for m in found] or [0])
    return [m for m in found if score(m) == best] if best else list(found)


TITLES = {"m.": "monsieur", "m": "monsieur", "mme": "madame", "mme.": "madame"}


def spelt(words):
    """Whisper writes "M. le député d'Acadie" and "Merci, M. le Président.", where the captions turns_qc was built on
    spell "monsieur": its sentences would end at "M.", so the titles are spelt out first."""
    return [(t, TITLES.get(w.lower(), w)) for t, w in words]


GIVE = ("s il vous plait", "la parole est a vous", "la parole", "allez y")
NOT_RIDING = {"de", "d", "du", "des", "l", "la", "le", "s", "il", "vous", "plait", "parole", "est", "a", "oui", "rapidement",
              "merci", "allez", "y"}


def _plain(words, a, b):
    from src import es_video as ev
    t = " ".join(ev.fold(words[k][1]) for k in range(a, b + 1)).replace("'", " ").replace("’", " ")
    return " ".join(re.sub(r"[^a-z]+", " ", t).split())


NEAR = 0.72


def near(heard, riding):
    """How nearly the words heard after "député de" spell the riding, run together (Whisper's "Lacazie" and
    "Akadier" for l'Acadie: 0.77; "Jean -Talon": 1.0), an elided "l'" or "d'" dropped."""
    import difflib
    from src import es_video as ev
    want = re.sub(r"[^a-z]", "", ev.fold(riding))
    got = set()
    for i in range(len(heard)):
        for j in range(i + 1, min(len(heard), i + 4) + 1):
            c = "".join(heard[i:j])
            got.add(c)
            if c[:1] in ("l", "d") and len(c) > 3:
                got.add(c[1:])
    return max((difflib.SequenceMatcher(None, c, want).ratio() for c in got), default=0.0)


def turns(words, riding, ridings=()):
    """A member's turns in a Quebec committee, as Whisper hears it -> [(from, to)]. The chair calls by riding with a
    title ("M. le député de l'Acadie, s'il vous plaît.", "Mme la députée de Mille-Îles, s'il vous plaît.", "M. le
    député Jean-Talon, la parole est à vous."), in a short sentence that gives the floor or is followed by the
    member's address to the chair; Whisper hears the riding loosely ("Lacazie", "Akadier" for l'Acadie), so the
    riding is scored as es_youtube.turns_qc scores it, and must be nearer theirs than any other on the roster.
    A minister given the floor ("M. le ministre, allez-y.") ends the turn before. 22 December 2026."""
    from src import es_youtube as yt
    words = spelt(words)
    sents = yt._sentences(words)
    calls = []
    for n, (a, b) in enumerate(sents):
        toks = _plain(words, a, b).split()
        if len(toks) > 18 or b + 1 >= len(words):
            continue
        nxt = _plain(words, *sents[n + 1]) if n + 1 < len(sents) else ""
        t = " ".join(toks)
        given = any(g in t for g in GIVE) or nxt.startswith(yt.CHAIR_FR)
        at = next((k for k, x in enumerate(toks) if x in ("depute", "deputee")), None)
        if at is not None and at >= 2 and toks[at - 2] in ("monsieur", "madame") and (given or len(toks) - at <= 5):
            calls.append((b + 1, [x for x in toks[at + 1:] if x not in NOT_RIDING]))
        elif given and re.search(r"\b(monsieur le ministre|madame la ministre)\b", t):
            calls.append((b + 1, None))
    found = set()
    for n, (first, heard) in enumerate(calls):
        if not heard:
            continue
        mine = near(heard[:5], riding)
        if mine < NEAR or any(near(heard[:5], r) >= mine for r in ridings if r != riding):
            continue
        start = words[first][0]
        end = words[calls[n + 1][0]][0] if n + 1 < len(calls) else start + yt.OPEN_END
        end = min(end, start + yt.LONGEST_TURN)
        if end - start > 5:
            found.add((start, end))
    return sorted(found)
