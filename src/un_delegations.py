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
    r"Mr\.|Mrs\.|Ms\.|Miss|Mme\.?|Mlle\.?|Melle\.?|M\.|Dr\.|Dra\.|Sr\.|Sra\.|Srta\.|"
    r"Prof\.|Professor|Sheikh|Sheikha|Shaikh|Shaikha|Archbishop|Monsignor|Mgr\.?|Msgr\.?|"
    r"Rev\.|Reverend|Father|Sister|Dato'?|Datuk|Tan Sri|Prince|Princess|King|Queen|"
    r"Lord|Lady|Sir|Dame|Br\.|Brother|Fr\.|Cardinal|Baroness|Baron|Count|Countess|Hon\.|Honourable|Honorable|Ambassador|Senator|Sen\.)\s)")
TITLE_WORDS = re.compile(
    r"^(?:H\.\s?E\.|S\.\s?E\.|H\.\s?R\.\s?H\.|S\.\s?A\.\s?R\.|Excmo\.?|Excma\.?|Mr\.|Mrs\.|"
    r"Ms\.|Miss|Mme\.?|Mlle\.?|Melle\.?|M\.|Dr\.|Dra\.|Sr\.|Sra\.|Srta\.|Prof\.|Hon\.|"
    r"Sir|Dame|Lord|Lady)\s+")
HEADING = re.compile(r"^[A-Z\u00c0-\u00de][A-Z\u00c0-\u00de '’,().\-]+$")
PAGE = re.compile(r"^\d{1,4}$")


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
    conn.execute("DELETE FROM un_delegates WHERE session=?", (session,))
    codes = {}
    for part, heading, seq, role, title, name, function in rows:
        if heading not in codes:
            codes[heading] = mission_for(heading, missions)
        conn.execute(
            "INSERT OR REPLACE INTO un_delegates (session, symbol, heading, mission, seq, role,"
            " title, name, name_key, function) VALUES (?,?,?,?,?,?,?,?,?,?)",
            (session, symbol, heading, codes[heading], seq, role, title, name,
             fold(name), function))
    return len(rows), sum(1 for c in codes.values() if c is None)
