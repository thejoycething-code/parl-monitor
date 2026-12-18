"""UN General Assembly lists of delegations, sessions 65 to 71 (2010-2017).

The Protocol and Liaison Service printed, for every General Assembly session,
who each state sent: the heads of state and ministers who came, then the
Representatives, Alternate Representatives and Advisers with their posts. The
Blue Book (src/un_people.py) only reaches back to May 2025, so these lists are
the delegations' history (Chris, 18 December 2026: "members, key
representatives and delegations for the UN").

Source: docs.un.org, ST/SG/SER.C/L.619 (65th session) to L.625 (71st). The
72nd (A/72/CRP.1) is a Digital Library file behind its record page's bot
check, and none was printed after it (Digital Library search, 18 Dec 2026).

The entries are printed in the state's own working language (English,
French or Spanish), so the section labels come in all three.
"""

import re

from src.un_people import fold, state_keys

LISTS = {
    65: "ST/SG/SER.C/L.619", 66: "ST/SG/SER.C/L.620", 67: "ST/SG/SER.C/L.621",
    68: "ST/SG/SER.C/L.622", 69: "ST/SG/SER.C/L.623", 70: "ST/SG/SER.C/L.624",
    71: "ST/SG/SER.C/L.625",
    # 18 December 2026: the seventy-second session's list came out as a
    # conference room paper, A/72/CRP.1 (on the Digital Library, not
    # docs.un.org), with mixed-case part titles and "6/178" page marks.
    72: "A/72/CRP.1",
}

# Parts are kept by their title, not their number (the numbering moves
# between sessions): member states, the non-member state (Holy See) and the
# entity (Palestine, until it became a non-member state in 2012). The rest
# (UN organs, intergovernmental bodies, other entities, agencies) are not
# states. The title is upper case, so "V. Vernadsky" (a delegate's line) is
# not a part.
PART = re.compile(r"^(I|II|III|IV|V|VI|VII|VIII|IX|X)\.\s+([A-Z][A-Z'’,()\- ]{8,})$")
STATE_PART = re.compile(r"^(?:MEMBER STATES|NON-MEMBER STATES?|ENTITY HAVING)")

ROLES = {
    "representatives": "representative", "representative": "representative",
    "representants": "representative", "representant": "representative",
    "representantes": "representative", "representante": "representative",
    "alternate representatives": "alternate", "alternate representative": "alternate",
    "representants suppleants": "alternate", "representant suppleant": "alternate",
    "representantes suplentes": "alternate", "representante suplente": "alternate",
    "advisers": "adviser", "adviser": "adviser", "advisors": "adviser", "advisor": "adviser",
    "conseillers": "adviser", "conseiller": "adviser", "conseilleres": "adviser",
    "conseillere": "adviser", "asesores": "adviser", "asesor": "adviser",
    "asesora": "adviser", "asesoras": "adviser", "consejeros": "adviser",
    "consejero": "adviser",
}

# Forms of address that open an entry. A line that does not open with one
# continues the entry above it (long posts wrap).
HONORIFIC = re.compile(
    r"^(?:(?:H\.\s?E\.|S\.\s?E\.|H\.\s?R\.\s?H\.|S\.\s?A\.\s?R\.|Excmo\.?|Excma\.?|"
    r"The Honourable|The Hon\.|Mr\.|Mrs\.|Ms\.|Miss\.?|Mme\.?|Mlle\.?|Melle\.?|M\.|Dr\.|Dra\.|Sr\.|Sra\.|Srta\.|"
    r"Prof\.|Professor|Sheikh|Sheikha|Shaikh|Shaikha|Archbishop|Monsignor|Mgr\.?|Msgr\.?|"
    r"Rev\.|Reverend|Father|Sister|Dato'?|Datuk|Tan Sri|Prince|Princess|King|Queen|"
    r"Lord|Lady|Sir|Dame|Br\.|Brother|Fr\.|Cardinal|Baroness|Baron|Count|Countess|Hon\.|Honourable|Honorable|Ambassador|Senator|Sen\.)\s)")
TITLE_WORDS = re.compile(
    r"^(?:H\.\s?E\.|S\.\s?E\.|H\.\s?R\.\s?H\.|S\.\s?A\.\s?R\.|Excmo\.?|Excma\.?|Mr\.|Mrs\.|"
    r"Ms\.|Miss|Mme\.?|Mlle\.?|Melle\.?|M\.|Dr\.|Dra\.|Sr\.|Sra\.|Srta\.|Prof\.|Hon\.|"
    r"Sir|Dame|Lord|Lady)\s+")
HEADING = re.compile(r"^[A-Z\u00c0-\u00de][A-Z\u00c0-\u00de '’,().\-]+$")
PAGE = re.compile(r"^\d{1,4}(?:/\d{1,4})?$")
MIXED_PART = re.compile(r"^((?:I|II|III|IV|V|VI|VII|VIII|IX|X)\.\s+)((?:Member|Non-Member|Non-member|Entities|"
                        r"Intergovernmental|Other|Specialized|Related)\b.*)$")


def _role_of(line):
    return ROLES.get(fold(line))


def _split(entry):
    """'H.E. Mr. Zahir Tanin, Ambassador ..., Permanent Representative' ->
    ('H.E. Mr.', 'Zahir Tanin', 'Ambassador ..., Permanent Representative')."""
    entry = " ".join(entry.split())
    title = []
    while True:
        m = TITLE_WORDS.match(entry)
        if not m:
            break
        title.append(m.group(0).strip())
        entry = entry[m.end():]
    name, _, function = entry.partition(",")
    name = name.replace("*", "").strip()
    function = " ".join(function.replace("*", " ").split())
    return " ".join(title) or None, name, function or None


def parse(text):
    """Rows (part title, heading, seq, role, title, name, function) for every state
    delegate in one list. The contents pages come first and repeat the part
    headings; the body starts at the last 'I. MEMBER STATES'."""
    lines = []
    for raw in text.splitlines():
        line = raw.strip()
        # A form of address cut at the line end ("H.E" / ". Archbishop ...").
        if lines and re.match(r"^(?:H\.E|S\.E)$", lines[-1]) and line.startswith("."):
            lines[-1] += line
            continue
        m = MIXED_PART.match(line)
        if m:                               # A/72/CRP.1: "I. Member States"
            line = m.group(1) + m.group(2).upper()
        lines.append(line)
    starts = [i for i, l in enumerate(lines) if re.match(r"^I\.\s+MEMBER STATES", l)]
    if not starts:
        return []
    rows, part, heading, role, entry, seq = [], "MEMBER STATES", None, None, None, 0

    def flush():
        nonlocal entry, seq
        if entry and heading and STATE_PART.match(part):
            title, name, function = _split(entry)
            if name:
                seq += 1
                rows.append((part, heading, seq, role or "head", title, name, function))
        entry = None

    i = starts[-1] + 1
    in_part_title = False
    prev = ""
    while i < len(lines):
        line, before = lines[i], prev
        i += 1
        prev = line
        if not line or PAGE.match(line):
            continue
        if line.startswith("*"):
            flush()            # footnotes ("* Chairperson of the Delegation until ...")
            continue
        m = PART.match(line)
        if m:
            flush()
            part, heading, in_part_title = m.group(2).strip(), None, True
            continue
        if in_part_title and HEADING.match(line) and not HONORIFIC.match(line):
            # The part's own title runs onto a second line ("AS OBSERVERS ...")
            # unless the next non-empty line opens an entry, in which case
            # this is the first delegation's heading.
            nxt = next((l for l in lines[i:i + 6] if l and not PAGE.match(l)), "")
            if not (HONORIFIC.match(nxt) or _role_of(nxt)):
                continue
        in_part_title = False
        r = _role_of(line)
        if r:
            flush()
            role = r
            continue
        if HEADING.match(line) and len(line) < 80 and not HONORIFIC.match(line):
            # A state heading stands after a page break or a blank line; an
            # upper-case word inside an entry ("Department of the Prime
            # Minister and NEC") follows the entry's own line.
            if before == "" or PAGE.match(before):
                flush()
                heading, role, seq = line.rstrip(" .").strip(), None, 0
                continue
            if heading and seq == 0 and entry is None and before.rstrip(" .") == heading:
                heading = heading + " " + line.rstrip(" .").strip()   # wrapped heading
                continue
        if HONORIFIC.match(line):
            flush()
            entry = line
        elif entry:
            entry += " " + line
    flush()
    return rows


def mission_for(heading, missions):
    """The un_missions code whose name or long name is this heading."""
    keys = state_keys(heading)
    for code, name, long_name in missions:
        if keys & (state_keys(name) | state_keys(long_name or "")):
            return code
    return None


def store(conn, session, symbol, rows, missions):
    """A General Assembly list (rows from parse())."""
    return store_body(conn, "ga", session, symbol, [r[1:] for r in rows], missions)


# ------------------------------------------------- the two social commissions
# The Commission on the Status of Women (E/CN.6) and the Commission on
# Population and Development (E/CN.9) print a list of delegations every year:
# the two bodies where the abortion, family and gender texts are negotiated,
# and the only delegation lists the UN still prints after 2017. Their lists
# are tables (country | representative | alternates | advisers), so they are
# read from the layout text, page by page, with each page's columns found
# from where the names start. A list that is a scan (CSW 2012) or that is not
# on docs.un.org gives nothing and is logged.
COMMISSIONS = {"csw": ("E/CN.6", "Commission on the Status of Women"),
               "cpd": ("E/CN.9", "Commission on Population and Development")}
FIRST_YEAR = 2010
SEG = re.compile(r"\S+(?: \S+)*")
COLUMN_ROLES = ("representative", "alternate", "adviser")
# Two entries whose columns sit one space apart run into one segment
# ("Marc Pecsteen de H.E. Mrs. Karen Van Buytswerve"): split at the second
# form of address.
INNER = re.compile(r"\s(?=(?:H\.\s?E\.|S\.\s?E\.|H\.H\.|Mr\.|Mrs\.|Ms\.|Miss\.?|Mme|Dr\.|Sr\.|Sra\.|The Honourable)\s)")
FUNCTION_WORDS = re.compile(r"\b(?:of|the|for|to|and|on|in|Ministry|Minister|Council|Department|Office|Mission)\b")
HOD = re.compile(r"\s*\((?:HOD|Head of Delegation|Chef de (?:la )?d[ée]l[ée]gation|Jefe de (?:la )?Delegaci[óo]n)\)", re.I)


# Lists issued under another number: CSW 2015's is INF/14 (INF/1 there is
# something else).
OTHER_SYMBOLS = {("csw", 2015): ["E/CN.6/2015/INF/14"]}


def commission_symbols(body, year):
    """The revised list first (it is the fuller one), then the first."""
    prefix = COMMISSIONS[body][0]
    return OTHER_SYMBOLS.get((body, year), []) + [
        "{0}/{1}/INF/1/Rev.1".format(prefix, year), "{0}/{1}/INF/1".format(prefix, year)]


def _columns(starts):
    """Cluster where names start on a page into columns (left edges)."""
    cols = []
    for s in sorted(starts):
        if cols and s - cols[-1][0] <= 8:
            cols[-1][1] += 1
        else:
            cols.append([s, 1])
    return [c for c, n in cols if n >= 2]


def _full(start, text, col, cols):
    """Whether a segment ran to its column's right edge (so may wrap)."""
    width = (cols[col + 1] - cols[col]) if col + 1 < len(cols) else 34
    return (start + len(text)) - cols[col] >= width - 8


def parse_table(pages, is_state):
    """Rows (heading, seq, role, title, name, function) from a commission's
    table pages (layout text, one string a page). is_state(text) says whether
    a country-column text is a state (wrapped names are joined first)."""
    rows, heading, seq = [], None, 0
    open_ = {}                     # column -> (index in rows of its last entry, line number, had a title)
    n = 0
    for page in pages:
        lines = page.splitlines()
        starts = [s for l in lines for s, t in ((m.start(), m.group(0)) for m in SEG.finditer(l))
                  if s > 8 and HONORIFIC.match(t + " ")]
        cols = _columns(starts)
        if not cols:
            continue
        left = cols[0] - 3
        roles = COLUMN_ROLES if len(cols) == 3 else None
        def country_of(k):
            return " ".join(m.group(0) for m in SEG.finditer(lines[k]) if m.start() < left) if k < len(lines) else ""

        for k, line in enumerate(lines):
            n += 1
            segs = []
            for m in SEG.finditer(line):
                at, text = m.start(), m.group(0)
                pieces = []
                for piece in INNER.split(text):
                    if pieces and re.fullmatch(r"(?:H\.\s?E\.|S\.\s?E\.|H\.H\.)", pieces[-1][1]):
                        pieces[-1] = (pieces[-1][0], pieces[-1][1] + " " + piece)    # "H.E." + "Mrs. Karen ..."
                    else:
                        pieces.append((at, piece))
                    at += len(piece) + 1
                segs.extend(pieces)
            if not segs:
                continue
            if re.match(r"\s*Country\b", line) or re.search(r"\b\d+/\d+\s*$", line) and len(segs) <= 2:
                continue                                       # the header, the page footer
            country = " ".join(t for s, t in segs if s < left)
            names = [(s, t) for s, t in segs if s >= left]
            if country:
                joined = (heading + " " + country) if heading else country
                if heading and not seq and is_state(joined):
                    heading = joined                           # "Antigua and" / "Barbuda"
                elif is_state(country):
                    heading, seq, open_ = country, 0, {}
                elif heading and is_state(joined):
                    heading = joined
                elif is_state(country + " " + country_of(k + 1)):
                    heading, seq, open_ = country + " " + country_of(k + 1), 0, {}   # "Antigua and" / "Barbuda"
                    lines[k + 1] = " " * left + lines[k + 1][left:] if len(lines[k + 1]) > left else ""
                else:
                    heading, seq, open_ = None, 0, {}          # a body that is not a state
            if not heading:
                continue
            for s, t in names:
                col = min(range(len(cols)), key=lambda i: abs(cols[i] - s))
                last, last_line, cut = open_.get(col, (None, None, False))
                head = bool(HOD.search(t))
                t = HOD.sub("", t).strip(' "“”')
                if not t:
                    continue
                # A line with no form of address continues the entry above it
                # in that column when it is plainly a post ("Supreme Council
                # for Women of the"), a lone word, or the rest of a titled
                # name cut at the line end ("Dr. Mohammad Arifur" / "Rahman
                # Sheikh": the line above ran to its column's edge). Otherwise
                # it is a delegate printed without one.
                cont = last is not None and not HONORIFIC.match(t + " ") and (
                    t[:1].islower() or len(t.split()) == 1
                    or (len(t.split()) > 3 and FUNCTION_WORDS.search(t))
                    or re.search(r"[-–,]$|\b(?:of|and|the|de|del|la)$", rows[last][4] + " " + (rows[last][5] or ""))
                    or (cut and last_line == n - 1 and len(t.split()) <= 3))
                if cont:
                    h, sq, r, ti, nm, fn = rows[last]
                    if fn or re.search(r"[–,]$", nm) or (len(t.split()) > 3 and FUNCTION_WORDS.search(t)):
                        fn = ((fn or "") + " " + t).strip()
                    else:
                        nm = (nm + " " + t).strip()
                    rows[last] = (h, sq, r, ti, nm, fn)
                    open_[col] = (last, n, _full(s, t, col, cols))
                    continue
                title, name, function = _split(re.sub(r"\s+[–-]\s+", ", ", t, count=1))
                if not name:
                    continue
                seq += 1
                role = "head" if head else (roles[col] if roles else "delegate")
                rows.append((heading, seq, role, title, name, function))
                open_[col] = (len(rows) - 1, n, _full(s, t, col, cols))
    # tidy a name cut before its function: "Al Awadhi –"
    out = []
    for h, sq, r, ti, nm, fn in rows:
        nm = nm.rstrip(" –-,")
        if not fn and ", " in nm:
            nm, _, fn = nm.partition(", ")
        # A stray fragment ("W.", "z", "Mr.") is not a delegate.
        if len([w for w in nm.split() if len(w.strip(".")) >= 2 and w[:1].isalpha()]) < 2:
            continue
        out.append((h, sq, r, ti, nm.strip(), (fn or "").strip(" –-,") or None))
    return out


def state_matcher(missions):
    keys = set()
    for code, name, long_name in missions:
        keys |= state_keys(name) | state_keys(long_name or "")
    keys |= state_keys("Nauru")         # a member with no New York mission

    def is_state(text):
        return bool(state_keys(text) & keys)
    return is_state


def store_body(conn, body, session, symbol, rows, missions):
    """Rows (heading, seq, role, title, name, function) for one list."""
    conn.execute("DELETE FROM un_delegates WHERE body=? AND session=?", (body, session))
    codes = {}
    for heading, seq, role, title, name, function in rows:
        if heading not in codes:
            codes[heading] = mission_for(heading, missions)
        conn.execute(
            "INSERT OR REPLACE INTO un_delegates (body, session, symbol, heading, mission, seq, role,"
            " title, name, name_key, function) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (body, session, symbol, heading, codes[heading], seq, role, title, name, fold(name), function))
    return len(rows), sum(1 for c in codes.values() if c is None)


def document_pages(client, symbol):
    """Layout text of each page of a docs.un.org PDF; [] when the symbol is
    not there (the not-found page) or the PDF has no text layer."""
    import io
    import pypdf
    from src.ingest import un_docs
    raw = un_docs._guarded(client).get_bytes(un_docs.doc_url(symbol), "undocs",
                                             "text-" + symbol.replace("/", "-"))
    if raw[:5] != b"%PDF-":
        return None
    reader = pypdf.PdfReader(io.BytesIO(raw))
    return [(p.extract_text(extraction_mode="layout") or "") for p in reader.pages]


# 18 December 2026: docs.un.org holds no copy of some lists (E/CN.6/2012/INF/1:
# its not-found page), but the UN Digital Library keeps the file, and its file
# links (record/<id>/files/...-EN.pdf) answer programs where its record pages
# do not. Found by the keyless MARCXML search on the symbol; read with
# pdftotext's layout, which keeps that file's columns where pypdf's spreads them.
LIBRARY_SEARCH = ("https://digitallibrary.un.org/search?ln=en&p=191__a%3A%22{0}%22&of=xm&rg=10")
RECORD = re.compile(r"<record>.*?</record>", re.S)
SYMBOL_FIELD = re.compile(r'<datafield tag="191"[^>]*>\s*<subfield code="a">([^<]+)</subfield>')
EN_FILE = re.compile(r'<subfield code="u">(https://digitallibrary\.un\.org/record/\d+/files/[^<]*-EN\.pdf)</subfield>')


def library_file(client, symbol):
    """The Digital Library's English PDF of exactly this symbol, or None."""
    from urllib.parse import quote
    xml = client.get_bytes(LIBRARY_SEARCH.format(quote(symbol, safe="")), "undl",
                           "dl-search-" + symbol.replace("/", "-"), timeout=90).decode("utf-8", "replace")
    for rec in RECORD.findall(xml):
        if symbol not in SYMBOL_FIELD.findall(rec):
            continue
        m = EN_FILE.search(rec)
        if m:
            raw = client.get_bytes(m.group(1), "undl", "dl-file-" + symbol.replace("/", "-"), timeout=120)
            return raw if raw[:5] == b"%PDF-" else None
    return None


def pdftotext_pages(raw):
    import subprocess
    import tempfile
    with tempfile.NamedTemporaryFile(suffix=".pdf") as f:
        f.write(raw)
        f.flush()
        out = subprocess.run(["pdftotext", "-layout", f.name, "-"], capture_output=True,
                             text=True, timeout=300).stdout
    return out.split("\f")


def library_pages(client, symbol):
    raw = library_file(client, symbol)
    return pdftotext_pages(raw) if raw else None
