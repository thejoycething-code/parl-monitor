"""Committees for the country editions: /<code>/committees.html.

Christopher, 28 October 2026 ("Start A7"): the UK parity tracker's package
A7, the last of the buildable ones. The UK's Committees page
(src/committees_page.py) has a tab per legislature and a card per inquiry or
agenda subject on our issues; for the devolved legislatures, whose stores
hold agendas only, a card is one subject and each line a slot on a
committee's agenda (committees_page.agenda_cards). That is what the country
editions hold too, and this module draws it with the UK's page_html:

  * country_agenda rows that are not plenary (committee meetings, hearings
    and other slots) on our issues, a tab per chamber the agenda names
    (country_countdown.chamber_tag), or per country for Latin America;
  * the US: us_schedule hearings, markups and meetings on our issues;
  * the committees panel: each committee with a slot on the agenda, with its
    next meeting still ahead.

Each tab says what is not collected: the stores hold agendas, not
inquiries' terms of reference, witness lists, reports or government
responses. Migration-only items are left out, as everywhere.

CANADA HAS MORE (29 October 2026, "build the Canada pages"): the store holds
the House, Senate and joint committees' evidence (ca_testimony, each
witness's interventions on our issues, tools/ca_committees.py and
tools/ca_senate_committees.py) and their reports with the government's
response (ca_committee_reports). So its House, Senate and joint tabs lead
with the UK's inquiry cards: a card per study of the 44th Parliament on,
each meeting a session with its witnesses and transcript, and the study's
reports and responses. A meeting that took up more than one study is shown
under each, with every study it covered named on the line: the evidence
does not say which study a witness spoke to.

AUSTRALIA (29 October 2026, "fill all gaps we can"): aph.gov.au refuses us,
so its tabs lead with inquiry cards built from the committee business the
Hansard records (src/au_committees.inquiries: references and the Selection
of Bills Committee's referrals with their reporting dates, reports presented,
government responses) and carry the committees panel with each committee's
seats from the Parliamentary Handbook (src/au_committees.panel). Hearings,
witnesses, submissions and evidence are not collected, and each tab says so.

SWITZERLAND (29 October 2026, "fill all gaps"): a Swiss committee meets in
private, and its agendas, minutes and evidence are confidential by law
(Art. 47 ParlG). Each committee publishes a press release after a meeting
with its decisions, read by tools/ch_committee_releases.py into
ch_committee_releases / ch_committee_decisions. So the Nationalrat and
Ständerat tabs carry a card per business on our issues (its own areas in
ch_businesses, or the decision's text, matched in German), each committee
meeting's decision a line quoted from the release and linked to it, and the
committees panel lists each committee with its seats (mi_groups, the
Federal Assembly's MemberCommittee). The page says the meetings are
confidential and that only the published decisions are shown.

    write(site_dir, code, name, conn, labels, today) -> [paths]
"""

from __future__ import annotations

import datetime
import os
import re

from src import committees_page as cp


def _rows(conn, sql, args=()):
    try:
        return conn.execute(sql, args).fetchall()
    except Exception:                                       # noqa: BLE001 - a table this store lacks
        return []


def _slug(text):
    return re.sub(r"[^a-z0-9]+", "-", (text or "").lower()).strip("-")[:30] or "chamber"


CA_COMMITTEES = {
    "AMAD": "Medical Assistance in Dying", "CHPC": "Canadian Heritage",
    "ETHI": "Access to Information, Privacy and Ethics", "FEWO": "Status of Women", "HESA": "Health",
    "HUMA": "Human Resources, Skills and Social Development and the Status of Persons with Disabilities",
    "JUST": "Justice and Human Rights", "SDIR": "Subcommittee on International Human Rights",
    "SECU": "Public Safety and National Security", "LCJC": "Legal and Constitutional Affairs",
    "RIDR": "Human Rights", "SOCI": "Social Affairs, Science and Technology"}
CA_JOINT = frozenset(("AMAD", "REGS", "BILI"))
CA_FIRST_PARLIAMENT = 44
# A meeting's procedural items, never a study of their own.
_PROCEDURAL = re.compile(r"(?i)^(committee business|election of (the )?(vice-)?chairs?|organization meeting|"
                         r"(main|supplementary) estimates\b.*|briefing session|in camera)$")
_BILL = re.compile(r"(?i)\bbill ([cs]-\d+)\b")


def _ca_body(chamber, acr):
    """The committee as the agenda names it: 'House committee: Health (HESA)'."""
    house = "Joint" if acr in CA_JOINT else ("Senate" if chamber == "senate" else "House")
    return "{0} committee: {1} ({2})".format(house, CA_COMMITTEES.get(acr, acr), acr)


def _ca_study_key(acr, title):
    m = _BILL.search(title or "")
    return (acr, "bill " + m.group(1).lower()) if m else (acr, re.sub(r"[^a-z0-9]+", " ", (title or "").lower()).strip())


def ca_inquiries(conn, labels, today):
    """Canada's inquiry cards {chamber label: [cards]}: a card per study on our
    issues, from the committees' evidence and reports (see the docstring)."""
    from src import country_countdown as cdn
    meetings = {r[0]: r[1:] for r in _rows(conn, "SELECT meeting_key, date, evidence_url, studies FROM ca_committee_meetings")}
    studies = {}

    def study(acr, chamber, title):
        g = studies.setdefault(_ca_study_key(acr, title), {"acr": acr, "chamber": chamber, "titles": {}, "ar": set(),
                                                           "s": {}, "p": []})
        g["titles"][title] = g["titles"].get(title, 0) + 1
        return g

    for key, acr, chamber, day, subject, witness, affiliation, areas in _rows(
            conn, "SELECT meeting_key, committee, chamber, date, subject, witness, affiliation, areas FROM ca_testimony "
                  "ORDER BY date, meeting_key, rowid"):
        try:
            if int(key.split("-")[0]) < CA_FIRST_PARLIAMENT:
                continue
        except ValueError:
            continue
        shown = cp._shown(cp._areas(areas))
        listed = [t.strip() for t in (subject or "").split(";") if t.strip()]
        own = [t for t in listed if not _PROCEDURAL.match(t)] or listed or ["Committee evidence"]
        for title in own:
            g = study(acr, chamber, title)
            g["ar"].update(shown)
            m = meetings.get(key) or (day, "", "")
            s = g["s"].setdefault(key, {"d": m[0] or day, "e": "", "ty": "Evidence", "loc": "", "tr": m[1] or "",
                                        "w": [], "seen": set(),
                                        "b": "Meeting on: " + "; ".join(own) if len(own) > 1 else "", "u": ""})
            if witness and (witness, affiliation) not in s["seen"]:
                s["seen"].add((witness, affiliation))
                s["w"].append({"n": witness, "o": [[affiliation or "", ""]] if affiliation else [], "m": ""})
    reports = _rows(conn, "SELECT report_key, chamber, committee, parliament, number, title, study, date, url, "
                          "recommendations, areas, response_url, response_date FROM ca_committee_reports "
                          "WHERE parliament >= ? ORDER BY date", (CA_FIRST_PARLIAMENT,))
    for n, (rkey, chamber, acr, parl, number, title, stdy, day, url, recs, areas, resp_url, resp_day) in enumerate(reports, 1):
        name = stdy or title or rkey
        g = studies.get(_ca_study_key(acr, name)) or studies.get(_ca_study_key(acr, title or ""))
        shown = cp._shown(cp._areas(areas))
        if g is None:
            if not shown:
                continue
            g = study(acr, "senate" if chamber == "senate" else "", name)
        g["ar"].update(shown)
        label = "Report {0}".format(number) if number else "Report"
        # 'Report' (the UK's word, which the page asks a response of) only where
        # one is due or given: a report that makes recommendations, or has a
        # response. A bill's report and a Senate study's without either are
        # 'Committee report', never counted as unanswered.
        kind = "Report" if (recs or resp_url) else "Committee report"
        g["p"].append({"d": day or "", "ty": kind, "t": "{0}: {1}".format(label, title or name) + (
            " ({0} recommendations)".format(recs) if recs else ""), "u": url or "", "dep": "", "rt": 0,
            "id": n, "ans": bool(resp_url)})
        if resp_url:
            g["p"].append({"d": resp_day or "", "ty": "Government Response", "t": "Government response to " + label.lower(),
                           "u": resp_url, "dep": "", "rt": n, "id": 10000 + n, "ans": False})
    current = max((r[0][:4] for r in _rows(conn, "SELECT meeting_key FROM ca_committee_meetings")), default="")
    out = {}
    for g in studies.values():
        if not g["ar"]:
            continue
        sessions = sorted(g["s"].items(), key=lambda kv: (kv[1]["d"] or "", kv[0]))
        for _key, s in sessions:
            s.pop("seen", None)
        g["p"].sort(key=lambda p: p["d"], reverse=True)
        dates = [s["d"] for _k, s in sessions if s["d"]] + [p["d"] for p in g["p"] if p["d"]]
        reported = any(p["ty"] in ("Report", "Committee report") for p in g["p"])
        live = any(k.startswith(current) for k, _s in sessions) if current else False
        body = _ca_body(g["chamber"], g["acr"])
        title = max(g["titles"].items(), key=lambda kv: (kv[1], len(kv[0])))[0]
        out.setdefault(cdn._title(cdn.chamber_tag("ca", body)), []).append({
            "i": "", "t": title, "ty": "Bill" if _BILL.search(title) else "Study", "c": body, "h": "",
            "st": "open" if live and not reported else "closed",
            "od": min(dates) if dates else "", "cd": max(dates) if dates and (reported or not live) else "",
            "sc": "", "more": False, "u": "", "ar": [labels.get(a, str(a)) for a in sorted(g["ar"])], "ev": [],
            "s": [s for _k, s in sessions], "p": g["p"]})
    for label, cards in out.items():
        cards.sort(key=lambda c: max([s["d"] for s in c["s"]] + [p["d"] for p in c["p"]] + [""]), reverse=True)
        for n, c in enumerate(cards):
            c["i"] = "ca{0}{1}".format(_slug(label)[:2], n)
    return out


def us_hearings(conn, labels, today):
    """The US's hearing cards {'House' / 'Senate': [cards]} (24 November 2026, Chris: "committee hearings
    and witnesses"): a card per committee meeting on our issues (its own title, or a bill it takes up on our
    ground) from us_meetings, opening to the meeting with its witnesses as the House's page lists them
    (us_witnesses, tools/us_schedule.py), each linked to their statement."""
    import json
    areas_of = {k: cp._areas(a) for k, a in _rows(conn, "SELECT bill_key, areas FROM us_bills WHERE bill_key IN "
                                                       "(SELECT bill_key FROM us_schedule)")}
    wit = {}
    for key, name, role, docs in _rows(conn, "SELECT meeting_key, name, role, docs FROM us_witnesses ORDER BY meeting_key, seq"):
        try:
            d = json.loads(docs or "[]")
        except ValueError:
            d = []
        statement = next((u for label, u in d if "statement" in label.lower() or "testimony" in label.lower()),
                         d[0][1] if d else "")
        wit.setdefault(key, []).append({"n": name, "o": [[role, statement]] if role else [], "m": ""})
    out, carded = {}, set()
    for key, chamber, committee, kind, title, day, status, url, bills, own in _rows(
            conn, "SELECT meeting_key, chamber, committee, kind, title, date, status, url, bills, own_areas "
                  "FROM us_meetings WHERE date IS NOT NULL ORDER BY date, meeting_key"):
        try:
            keys = json.loads(bills or "[]")
        except ValueError:
            keys = []
        shown = set(cp._shown(cp._areas(own)))
        for b in keys:
            shown.update(cp._shown(areas_of.get(b) or []))
        if not shown:
            continue
        carded.add(key)
        house = "House" if chamber == "house" else "Senate"
        w = wit.get(key, [])
        out.setdefault(house, []).append({
            "i": "", "t": title or "Committee meeting", "ty": (kind or "meeting").title(), "c": committee or house,
            "h": "", "st": "open" if day >= today.isoformat() and status != "cancelled" else "closed",
            "od": day, "cd": day if day < today.isoformat() else "", "sc": "", "more": False, "u": url or "",
            "ar": [labels.get(a, str(a)) for a in sorted(shown)], "ev": [],
            "s": [{"d": day, "e": "", "ty": (kind or "meeting").title() + (" ({0})".format(status) if status in
                                                                          ("cancelled", "postponed") else ""),
                   "loc": "", "tr": url or "", "w": w,
                   "b": "" if w or chamber == "house" else "Witnesses: not yet published. The Senate's come from "
                                                            "its printed hearing record on GovInfo, weeks or months "
                                                            "after the hearing.", "u": url or ""}],
            "p": []})
    for label, cards in out.items():
        cards.sort(key=lambda c: c["od"], reverse=True)
        for n, c in enumerate(cards):
            c["i"] = "us{0}{1}".format(_slug(label)[:2], n)
    return out, carded


CH_TABS = {"N": "Nationalrat", "S": "Ständerat", "NS": "Both councils"}
CH_CURIA = "https://www.parlament.ch/de/ratsbetrieb/suche-curia-vista/geschaeft?AffairId={0}"
CH_EXCERPT = 700
CH_ABOUT = ("{0} businesses and subjects on our issues in the committees' press releases since December 2023 "
            "({1} releases read). Committee meetings are confidential by law (Art. 47 ParlG): no agenda, minutes "
            "or evidence is published, so only the decisions each committee publishes after a meeting are shown, "
            "quoted in German from its press release on parlament.ch, each line linked to its release. ")


def _ch_excerpt(heading, text):
    """The decision as the release words it, cut at a sentence near CH_EXCERPT."""
    body = " ".join((text or "").split("\n"))
    if len(body) > CH_EXCERPT:
        cut = body[:CH_EXCERPT]
        stop = cut.rfind(". ")
        body = (cut[:stop + 1] if stop > CH_EXCERPT // 3 else cut.rsplit(" ", 1)[0]) + " …"
    return "{0}: {1}".format(heading, body) if heading and not body.startswith(heading) else body


def ch_releases(conn, labels, today):
    """Switzerland's cards {tab label: [cards]}, committees panels {tab label:
    [[line, None]]} and the number of releases read (see the docstring)."""
    from src import ch_store
    rows = _rows(conn, "SELECT r.release_key, r.url, r.committee, r.council, r.date, d.short_number, d.business_id, "
                       "d.heading, d.text, d.areas FROM ch_committee_decisions d JOIN ch_committee_releases r "
                       "ON r.release_key = d.release_key WHERE r.status = 'read' ORDER BY r.date, r.release_key, d.seq")
    read = (_rows(conn, "SELECT COUNT(*) FROM ch_committee_releases WHERE status = 'read'") or [(0,)])[0][0]
    biz = {r[0]: r[1:] for r in _rows(
        conn, "SELECT business_id, short_number, business_type, title_de, status, status_date, areas FROM ch_businesses "
              "WHERE business_id IN (SELECT business_id FROM ch_committee_decisions)")}
    groups, latest = {}, {}
    for key, url, committee, council, day, short, bid, heading, text, areas in rows:
        latest[committee] = max(latest.get(committee, ""), day or "")
        b = biz.get(bid)
        shown = set(cp._shown(cp._areas(areas))) | set(cp._shown(cp._areas(b[5] if b else None)))
        if not shown:
            continue
        tab = CH_TABS.get(council, "Both councils")
        gkey = (tab, short) if short else (tab, committee, (heading or "").lower())
        g = groups.setdefault(gkey, {"short": short, "bid": bid, "b": b, "heading": heading, "committees": set(),
                                     "ar": set(), "s": {}})
        g["ar"].update(shown)
        g["committees"].add(committee)
        line = _ch_excerpt(heading, text)
        s = g["s"].setdefault(key, {"d": day or "", "e": "", "ty": "Committee decision", "loc": committee or "",
                                    "tr": "", "w": [], "b": "", "u": url})
        s["b"] = (s["b"] + " / " + line) if s["b"] else line
    out = {}
    for (tab, *_k), g in groups.items():
        b = g["b"]
        sessions = sorted(g["s"].values(), key=lambda s: s["d"])
        dates = [s["d"] for s in sessions if s["d"]]
        done = bool(b) and (b[3] or "") == "Erledigt"
        title = "{0} {1}".format(g["short"], b[2]) if b and b[2] else (
            "{0} {1}".format(g["short"], g["heading"]) if g["short"] else g["heading"])
        pubs = []
        if g["short"] and g["bid"]:
            pubs.append({"d": (b[4] or "")[:10] if b else "", "ty": "Curia Vista",
                         "t": "{0} on Curia Vista{1}".format(g["short"], ": " + b[3] if b and b[3] else ""),
                         "u": CH_CURIA.format(g["bid"]), "dep": "", "rt": 0, "id": g["bid"], "ans": False})
        out.setdefault(tab, []).append({
            "i": "", "t": title, "ty": (b[1] if b and b[1] else "Committee decision"),
            "c": "; ".join("{0} ({1})".format(ch_store.committee_name(c), c) for c in sorted(g["committees"])), "h": "",
            "st": "open" if b and not done else "closed", "od": min(dates) if dates else "",
            "cd": max(dates) if dates and (done or not b) else "", "sc": "", "more": False, "u": "",
            "ar": [labels.get(a, str(a)) for a in sorted(g["ar"])], "ev": [], "s": sessions, "p": pubs})
    for tab, cards in out.items():
        cards.sort(key=lambda c: max([s["d"] for s in c["s"]] + [""]), reverse=True)
        for n, c in enumerate(cards):
            c["i"] = "ch{0}{1}".format(_slug(tab)[:2], n)
    panels = {}
    for name, seats, chair in _rows(
            conn, "SELECT group_name, COUNT(*), GROUP_CONCAT(CASE WHEN role LIKE 'Präsident%' THEN name END) "
                  "FROM mi_groups WHERE cc = 'ch' AND source = 'ch-committees' AND kind = 'committee' "
                  "GROUP BY group_name ORDER BY group_name"):
        for acr, base in ch_store.COMMITTEES.items():
            for council, chamber in ch_store.COMMITTEE_COUNCILS.items():
                if name != "{0} {1}".format(base, chamber):
                    continue
                code = "{0}-{1}".format({"SIK": "SiK"}.get(acr, acr), council)
                last = latest.get(code)
                panels.setdefault(CH_TABS[council], []).append([
                    "{0} ({1}) · {2} seats{3}{4}".format(name, code, seats, " · president " + chair if chair else "",
                                                       " · latest decisions " + cp._day(last) if last else ""), None])
    return out, panels, read


def legs(conn, code, labels, today):
    """{slug: leg} in committees_page's shape, and the tab order [(slug, label)]."""
    from src import country_countdown as cdn, country_site
    ccs = country_site.members(code)
    many = len(ccs) > 1
    by_leg, names = {}, {}
    for cc in ccs:
        # Australia's committee reporting dates (item 'cmte-...') are on the
        # inquiry cards already: not agenda cards a second time.
        rows = _rows(conn, "SELECT date || CASE WHEN time IS NOT NULL AND time != '' THEN 'T' || time ELSE '' END, body, title, kind, "
                           "NULL, url, areas FROM country_agenda WHERE cc = ? AND kind != 'plenary' AND date IS NOT NULL "
                           "AND item_id NOT LIKE 'cmte-%' ORDER BY date, time", (cc,))
        if cc == "us":
            # A meeting with a hearing card (us_hearings) is not an agenda line as well.
            us_cards, us_carded = us_hearings(conn, labels, today)
            rows += [r[:-1] for r in _rows(
                conn, "SELECT date, CASE chamber WHEN 'house' THEN 'House committee' ELSE 'Senate committee' END, "
                      "text, kind, NULL, doc_url, own_areas, meeting_key FROM us_schedule WHERE kind IN "
                      "('hearing','markup','meeting') AND date IS NOT NULL ORDER BY date") if r[-1] not in us_carded]
        for r in rows:
            if many:
                label = country_site._cc_name(cc)
            else:
                label = cdn._title(cdn.chamber_tag(cc, r[1] or "")) if cc != "us" else ("House" if r[1].startswith("House") else "Senate")
            slug = _slug(label)
            names[slug] = label
            by_leg.setdefault(slug, []).append(tuple(r))
    inquiries = ca_inquiries(conn, labels, today) if code == "ca" else {}
    if code == "us":
        inquiries = us_cards
    panels = {}
    if code == "au":
        # Australia (29 October 2026): inquiry cards from the Hansard's
        # committee business and the committees panel with seats from the
        # Parliamentary Handbook (src/au_committees.py).
        from src import au_committees
        inquiries = au_committees.inquiries(conn, labels, today)
        panels = au_committees.panel(conn)
    released = 0
    if code == "ch":
        inquiries, panels, released = ch_releases(conn, labels, today)
    for label in list(inquiries) + list(panels):
        names.setdefault(_slug(label), label)
        by_leg.setdefault(_slug(label), [])
    out = {}
    for slug, rows in by_leg.items():
        studied = inquiries.get(names[slug], [])
        cards = studied + cp.agenda_cards(rows, slug[:2], labels, today)
        seats = panels.get(names[slug], [])
        if not cards and not seats:
            continue
        nxt = {}
        for dated, committee, *_rest in rows:
            if committee and dated and dated[:10] >= today.isoformat() and (committee not in nxt or dated < nxt[committee]):
                nxt[committee] = dated[:10]
        about = ""
        if code == "au":
            from src import au_committees
            about = ("{0} inquiries and bills on our issues from the committee business the Hansard records: references "
                     "and the Selection of Bills Committee's referrals with their reporting dates, reports presented and "
                     "government responses; click a card for each item. The panel lists the committees with their seats, "
                     "from the Parliamentary Handbook (a membership the Handbook still shows open after its Parliament "
                     "ended is left out). {1} ").format(len(studied), au_committees.NOT_COLLECTED)
        elif studied and code == "us":
            about = ("{0} committee meetings on our issues (their own title, or a bill on our ground they take up): "
                     "click a card for the witnesses the House's meeting page lists, each linked to their statement. "
                     "The Senate's witnesses come from its printed hearing records on GovInfo, published weeks or "
                     "months after each hearing. ").format(len(studied))
        elif studied and code == "ch":
            about = CH_ABOUT.format(len(studied), released)
        elif studied:
            about = ("{0} studies and bills on our issues from the committees' evidence and reports, since the {1}th "
                     "Parliament: click a card for each meeting's witnesses and transcript, and the reports with the "
                     "government's response. ").format(len(studied), CA_FIRST_PARLIAMENT)
        if not rows:
            out[slug] = {"label": names[slug], "cards": cards, "committees": seats, "note": "",
                         "about": about + ("" if code in ("au", "ch") else "No committee agenda items on our issues held.")}
            if not cards:
                out[slug]["empty"] = ("No published committee decision on our issues held." if code == "ch" else
                                      "No committee business on our issues in what the Hansard records.")
            continue
        span = (min(r[0] for r in rows)[:10], max(r[0] for r in rows)[:10])
        out[slug] = {"label": names[slug], "cards": cards, "committees": seats or sorted([[c, d] for c, d in nxt.items()]), "note": "",
                     "about": about + ("Committee agenda items on our issues from the published agendas ({0} committee items held, {1} to {2}). "
                               "Each card is one subject; each line a slot on a committee's agenda, as the legislature titles it. "
                               + ("" if code == "au" else "Not collected: terms of reference." if studied else
                                  "Not collected: inquiries' terms of reference, witness lists, reports and government responses.")).format(
                                   len(rows), cp._day(span[0]), cp._day(span[1]))}
    order = sorted(out, key=lambda s: (-len(out[s]["cards"]), names[s]))
    return out, [(s, names[s]) for s in order]


def write(site_dir, code, name, conn, labels, today):
    from src import brand, home_page
    path = os.path.join(site_dir, code, "committees.html")
    if os.path.exists(path):
        os.remove(path)
    if conn is None:
        return []
    today = today if isinstance(today, datetime.date) else datetime.date.fromisoformat(str(today)[:10])
    labels = {int(k): v for k, v in (labels or {}).items() if str(k).isdigit()}
    got, order = legs(conn, code, labels, today)
    if not got:
        return []
    cards = [c for leg in got.values() for c in leg["cards"]]
    kpis = [("", len(cards), "committee subjects on our issues"),
            ("open", sum(1 for c in cards if c["st"] == "open"), "on an agenda from today")]
    reports = [p for c in cards for p in c["p"] if p["ty"] == "Report"]
    if any(p["ty"] in ("Report", "Committee report") for c in cards for p in c["p"]):
        kpis[1] = ("open", kpis[1][1], "open studies and agenda items")
        unanswered = sum(1 for p in reports if not p["ans"])
        kpis.append(("noresp", unanswered, "reports with recommendations and no government response listed") if unanswered
                    else ("report", len(reports), "reports with a government response"))
        foot = ("Every date, witness and report is the legislature's own, as the monitor last collected it. Witnesses are "
                "listed as the evidence prints them; a meeting that covered several studies is shown under each.")
    elif code == "ch":
        kpis[1] = ("open", kpis[1][1], "businesses still before Parliament")
        foot = ("Committee meetings of the Federal Assembly are confidential (Art. 47 ParlG): their agendas, minutes and "
                "hearings are not published. Each line here is a committee's own published decision, quoted in German "
                "from its press release on parlament.ch and linked to it; committee seats from the Federal Assembly's "
                "open data (ws.parlament.ch).")
    elif code == "us":
        foot = ("Every date, meeting and witness is the committee's own, as the monitor last collected it: the House's "
                "from its committee repository (docs.house.gov), the Senate's from senate.gov's hearing schedule, and its "
                "witnesses from the printed hearing records on GovInfo (govinfo.gov).")
    else:
        foot = ("Every date and agenda item is the legislature's own, in its own language, as the monitor last collected it. "
                "The editions hold committee agendas only: no inquiry, witness list, report or government response is collected.")
    page = cp.page_html(got, kpis, today, "", cp.e(foot), order, "Committees · " + cp.e(name), order[0][0])
    # The House filter is Westminster's (Commons, Lords, Joint): never shown here.
    page = re.sub(r"document\.getElementById\('cm-house'\)\.style\.display = cur === '[^']*' \? '' : 'none';",
                  "document.getElementById('cm-house').style.display = 'none';", page, count=1)
    assert "style.display = 'none';" in page
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(home_page.wrap(brand.inject(page), "{0}/committees.html".format(code)))
    return [path]
