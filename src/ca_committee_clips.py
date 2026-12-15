"""Canadian committee speeches for clips (15 December 2026): the Commons' and the Senate's committees.

Chris's "Give all threads a bump" (15 December 2026), as relayed: add the committees where only the floor is covered.
The store already holds the committees' evidence (ca_speeches, forum 'committee'; its sitting_key names the meeting,
"45-1-JUST-46") and ParlVU and SenVU record every televised meeting under the same name ("JUST Meeting No. 46"). So
"clip Sean Fraser at the Justice committee on 19 November, Canada" is the speech in the record, placed on the
recording (src/ca_parlvu.committee_window) and cut on its own words, like a floor speech.
"""

import re

from src import clip_describe as cd

# the committees by the words people use for them; an acronym in the message counts too
NAMES = {
    "ACVA": "veterans affairs", "AGRI": "agriculture", "AMAD": "medical assistance in dying", "CHPC": "canadian heritage",
    "CIIT": "international trade", "CIMM": "citizenship and immigration", "ENVI": "environment", "ETHI": "access to information, privacy and ethics",
    "FAAE": "foreign affairs", "FEWO": "status of women", "FINA": "finance", "FOPO": "fisheries and oceans", "HESA": "health",
    "HUMA": "human resources and skills", "INAN": "indigenous and northern affairs", "INDU": "industry and technology", "JUST": "justice and human rights",
    "LANG": "official languages", "NDDN": "national defence", "OGGO": "government operations and estimates", "PACP": "public accounts",
    "PROC": "procedure and house affairs", "RNNR": "natural resources", "SDIR": "international human rights", "SECU": "public safety",
    "SRSR": "science and research", "TRAN": "transport and infrastructure",
    "AEFA": "foreign affairs", "AGFO": "agriculture and forestry", "APPA": "indigenous peoples", "BANC": "banking and commerce",
    "CIBA": "internal economy", "ENEV": "energy and the environment", "LCJC": "legal and constitutional affairs", "NFFN": "national finance",
    "OLLO": "official languages", "POFO": "fisheries and oceans", "RIDR": "human rights", "RPRD": "rules and procedures",
    "SECD": "national security and defence", "SOCI": "social affairs, science and technology", "TRCM": "transport and communications",
}
IGNORED = {"committee", "commons", "senate", "house", "standing", "canada", "canadian", "parliament", "the", "and", "on", "of", "in"}


def wanted(text):
    """Does the message ask for a committee -> (yes?, the acronyms it can mean, or an empty set for any)."""
    acr = {w for w in re.findall(r"\b[A-Z]{4}\b", text or "") if w in NAMES}
    if acr:
        return True, acr
    if not re.search(r"\bcommittees?\b", text or "", re.I):
        return False, set()
    said = set(re.findall(r"[a-z]+", cd.fold(text))) - IGNORED
    score = {a: len(said & (set(re.findall(r"[a-z]+", n)) - IGNORED)) / float(len(set(re.findall(r"[a-z]+", n)) - IGNORED)) for a, n in NAMES.items()}
    best = max(score.values())
    return True, {a for a, s in score.items() if s == best} if best >= 0.5 else set()


def speeches(conn, member, first, last, acronyms=()):
    """The member's committee speeches in those days, longest first -> [{id, key, acronym, number, house, date, time, text}]."""
    out = []
    for sid, key, date, hhmm, said, chamber in conn.execute(
            "SELECT speech_id, sitting_key, date, time, text, chamber FROM ca_speeches WHERE person_id = ? "
            "AND forum = 'committee' AND date BETWEEN ? AND ? AND time IS NOT NULL AND time != '' "
            "ORDER BY length(text) DESC", (str(member["id"]), first.isoformat(), last.isoformat())):
        m = re.match(r"\d+-\d+-([A-Z]+)-(\d+)$", key or "")
        if m and (not acronyms or m.group(1) in acronyms):
            out.append({"id": sid, "key": key, "acronym": m.group(1), "number": int(m.group(2)), "date": date, "time": hhmm,
                        "text": said or "", "house": "Senate" if chamber == "senate" else "Commons"})
    return out


def pick(rows, topics):
    """The speech that says most of the message's own subject words, else the longest."""
    score = [(cd.score_text(r["text"], topics) if topics else 0, -n) for n, r in enumerate(rows)]
    return rows[-max(score)[1]]


def spoken_before(row, page):
    """Words said in the meeting before this speech, from the Senate's transcript page; None when it can't be read."""
    from tools import ca_senate_committees as sc
    problem, info, said = sc.parse_transcript(page)
    seq = int(row["id"].rsplit("-", 1)[-1])
    if problem or seq > len(said):
        return None
    return sum(len(iv["text"].split()) for iv in said if iv["seq"] < seq)


def evidence(conn, key):
    """The meeting's transcript address and its studies' titles from the store."""
    try:
        got = conn.execute("SELECT evidence_url FROM ca_committee_meetings WHERE meeting_key = ?", (key,)).fetchone()
    except Exception:                                       # noqa: BLE001 - a store without the table
        return ""
    return (got[0] or "") if got else ""


def title(acronym, house):
    """'Senate Legal and Constitutional Affairs committee'."""
    name = " ".join(w if w in ("of", "in", "and", "the", "to") else w.capitalize() for w in NAMES.get(acronym, "").split())
    return ("Senate " if house == "Senate" else "") + (name or acronym) + " committee"
