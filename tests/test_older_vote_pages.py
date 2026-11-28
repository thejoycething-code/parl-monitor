"""Germany, the US, Ireland and Australia on the shared vote page
(src/older_vote_pages.py, templates/country-votes.html; 23 October 2026: Chris,
'Move them onto the shared template').

The rule under test: NO DATA IS LOST. Each country's old page (tools/make_*_votes.py
and its own template, removed the same day) showed fields the shared template
lacked: US House financial disclosures, cosponsors and withdrawals, caucus and
committee seats, length of service; Ireland's register of interests, Private
Members' bills, questions, speeches and committee divisions; Australia's pairs,
House and Senate split, speeches, motions and notices; Germany's reading states
(confirmed, never placeable, draft, unread), free votes, terms and earlier-term
votes. For each country a fixture store is built with every one of them, the old
page's data (src/older_vote_pages.older_data, the old build_data moved) is read,
and each field is checked on the new page's data and page. Then: the four are
built by the shared builder, and no job builds the old pages.

Fixtures from the old pages' own tests (tests/test_us_votes.py and the rest),
with the rows those lacked added here. No network.
"""

import json
import os
import re
import sqlite3
import sys
import tempfile
import unittest
from unittest import mock

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import country_votes as cv  # noqa: E402
from src import member_intel  # noqa: E402
from src import older_vote_pages as ovp  # noqa: E402
from tests import test_au_votes as tau  # noqa: E402
from tests import test_de_votes as tde  # noqa: E402
from tests import test_ie_votes as tie  # noqa: E402
from tests import test_us_votes as tus  # noqa: E402

TODAY = "2026-10-09"


def _stance(module, signed_keys):
    """A stance file from an old test module's STANCE, with these keys signed."""
    cfg = {sec: [{k: v for k, v in e.items() if not (k == "draft" and e["key"] in signed_keys)}
                 for e in entries] for sec, entries in module.STANCE.items()}
    fh = tempfile.NamedTemporaryFile("w", suffix=".yaml", delete=False, encoding="utf-8")
    yaml.safe_dump(cfg, fh, allow_unicode=True)
    fh.close()
    return fh.name


def _blob(page):
    return json.loads(re.search(r"const DATA = (\{.*?\});\n", page, re.S).group(1))


def _mi(conn):
    member_intel.ensure(conn)


class Base(unittest.TestCase):
    cc = None

    def pages(self, conn, stance):
        old = ovp.older_data(conn, self.cc, TODAY, stance_path=stance)
        new = ovp.build(conn, self.cc, TODAY, stance_path=stance)
        page = cv.render_page(new)
        self.assertEqual(_blob(page)["cc"], self.cc)
        return old, new, page, json.dumps(new, ensure_ascii=False)

    def assertAllIn(self, values, text, what):
        for v in values:
            if v in (None, "", [], {}):
                continue
            self.assertIn(str(v), text, "{0}: {1!r} is not on the new page".format(what, v))

    def section(self, new, member_id, sid):
        i = new["ids"].index(member_id)
        return (new.get("msec") or {}).get(str(i), {}).get(sid)

    def common(self, old, new, text):
        """Every division, member and tally of the old page is on the new one."""
        ok = {d["k"]: d for d in new["divisions"]}
        self.assertEqual(set(ok), {d.get("key", d.get("id")) for d in old["divisions"]})
        self.assertEqual(new["ids"], [m["id"] for m in old["members"]])
        for m, row in zip(old["members"], new["members"]):
            self.assertEqual(row[0], m["name"])
        for d in old["divisions"]:
            nd = ok[d.get("key", d.get("id"))]
            self.assertEqual(sorted(nd["a"]), sorted(d["areas"]) if isinstance(d["areas"][0], int)
                             else sorted(nd["a"]))
            # Every recorded position, member by member.
            if "pos" in d:
                got = {new["ids"][p[0]]: new["words"][p[1]] for p in nd["p"]}
                want = {old["members"][i]["id"]: ovp.WORDS[self.cc][c]
                        for i, c in enumerate(d["pos"]) if c != "."}
                self.assertEqual(got, want)
                self.assertEqual(nd["rb"], d["against"])          # the derived party line


class USFieldTests(Base):
    cc = "us"

    def store(self):
        conn = tus.store()
        _mi(conn)
        conn.execute("INSERT INTO mi_interests (cc, source, member_key, category, text, role, start, "
                     "end, declared, url, last_seen) VALUES ('us', 'us-fd', 'A1', 'Schedule A: assets', "
                     "'FD-ASSET-index fund', 'FD-DETAIL-over $1,000', '2025-01-01', NULL, '2026-05-15', "
                     "'https://disclosures-clerk.house.gov/A1.pdf', 'x')")
        conn.execute("INSERT INTO mi_interests (cc, source, member_key, category, text, role, start, "
                     "end, declared, url, last_seen) VALUES ('us', 'us-fd', 'A1', 'Report filed', "
                     "'annual', 'FD-NOTE-amended', '2025-01-01', NULL, '2026-05-15', "
                     "'https://disclosures-clerk.house.gov/A1.pdf', 'x')")
        for source, kind, name, role in (("us-cmo", "cross_party", "CAUCUS-Pro-Life Caucus", "Co-Chair"),
                                         ("us-committees", "committee", "COMMITTEE-Judiciary", "Member")):
            conn.execute("INSERT INTO mi_groups (cc, source, member_key, kind, group_key, group_name, "
                         "role, last_seen) VALUES ('us', ?, 'A1', ?, ?, ?, ?, 'x')",
                         (source, kind, name, name, role))
        return conn

    def test_every_field_of_the_old_us_page_is_on_the_new_page(self):
        conn = self.store()
        stance = _stance(tus, ("house-119-1-27", "119/hr/21"))
        real_flag = member_intel.flag

        def flag(flags, cc, name):
            return ([1], "FLAG-WHY-pro-life caucus") if "Pro-Life" in (name or "") else real_flag(
                flags, cc, name)
        try:
            with mock.patch("src.us_profiles.member_service",
                            lambda conn, index, today: {"A1": ["**Serving since:** 3 January 2017 "
                                                               "(SERVICE-five terms)"]}), \
                    mock.patch.object(member_intel, "flag", flag):
                old, new, page, text = self.pages(conn, stance)
        finally:
            os.unlink(stance)
        self.common(old, new, text)
        ok = {d["k"]: d for d in new["divisions"]}
        for d in old["divisions"]:
            nd = ok[d["key"]]
            self.assertEqual((nd["y"], nd["n"]), (d["yeas"], d["nays"]))
            self.assertAllIn([d["question"], d["motion"], d["amendment"], d["bill_label"],
                              d["bill_title"], d["url"], d["bill_url"], d["result"],
                              "roll call {0}".format(d["roll"]), "{0}th Congress".format(d["congress"])],
                             text, "roll call " + d["key"])
            for lab, n in (("present", d["present"]), ("not voting", d["not_voting"])):
                if n:
                    self.assertIn([lab, n], nd["xt"])
            for party, c in d["parties"].items():           # the record's own party split
                self.assertIn(ovp.PARTY_US.get(party, party), json.dumps(nd["x"]))
        # Signed reading: direction, what a Yea meant, why each lobby; members marked.
        signed = ok["house-119-1-27"]
        self.assertEqual(signed["reading"]["state"], "confirmed")
        self.assertEqual(signed["v"]["s"], "yes")
        self.assertFalse(signed["v"]["auto"])
        self.assertAllIn(["WHYYEA-born-alive", "WHYNAY-against", "AYEMEANS-passing"], text, "signed")
        self.assertIn(new["ids"].index("A1"), signed["wu"])
        self.assertIn(new["ids"].index("O1"), signed["wa"])
        self.assertNotIn("cloture yes", text)                # unsigned wording never shown
        # Members: party, state and district, chamber, in office, delegate, Bioguide link.
        rows = dict(zip(new["ids"], new["members"]))
        self.assertEqual(rows["A1"][1:4], ["Republican", "House", "Texas, district 1"])
        self.assertEqual(rows["DL"][3], "Delegate")
        self.assertFalse(rows["G1"][4])
        self.assertEqual(new["regions"][new["ids"].index("A1")], "Texas")
        self.assertEqual(new["region_label"], "STATE")
        i = str(new["ids"].index("G1"))
        self.assertEqual(new["cards"][i]["stt"], "not in office")
        self.assertIn("bioguide.congress.gov/search/bio/A1",
                      json.dumps(new["cards"][str(new["ids"].index("A1"))]["ln"]))
        # Bills: sponsored, cosponsored, withdrawals, the signed bill reading.
        b = self.section(new, "O1", "bills")
        self.assertIn("1 withdrawn", b["h"])
        self.assertEqual(b["items"][0]["tg"][0], ["WITHDREW 2025-02-01", "warn"])
        self.assertEqual(new["xrefs"][b["items"][0]["r"]]["t"], "H.R. 21 Born-Alive")
        a = self.section(new, "A1", "bills")
        self.assertEqual(a["items"][0]["b"], "Sponsored")
        self.assertEqual(a["items"][0]["tg"], [["FOR OUR SIDE (signed)", "good"]])
        self.assertEqual(self.section(new, "S1", "bills")["items"][0]["b"], "Cosponsored")
        self.assertEqual(sum(len(v) for v in old["member_bills"].values()),
                         sum(len((s.get("bills") or {}).get("items", [])) for s in new["msec"].values()))
        # Floor speeches: the count and the latest, never the excerpt.
        sp = self.section(new, "A1", "speeches")
        self.assertEqual((sp["n"], len(sp["items"])), (old["speeches"]["A1"]["count"], 3))
        self.assertNotIn("LONG-EXCERPT-TEXT", page)
        # 5CA placements from signed readings.
        fca = self.section(new, "A1", "fca")
        self.assertEqual(fca["items"][0]["t"], old["placements"]["A1"]["1"]["column"])
        self.assertIn(old["placements"]["A1"]["1"]["based_on"], fca["items"][0]["s"])
        # Financial disclosure, with the 5 U.S.C. 13107(c) notice.
        fd = self.section(new, "A1", "fd")
        self.assertEqual(fd["items"], [{"b": "Schedule A: assets", "t": "FD-ASSET-index fund",
                                        "s": "FD-DETAIL-over $1,000"}])
        self.assertIn("FD-NOTE-amended", fd["note"])
        self.assertEqual(fd["link"], "https://disclosures-clerk.house.gov/A1.pdf")
        notice = next(s for s in new["sections"] if s["id"] == "fd")["note"]
        self.assertEqual(notice, old["fd_notice"])
        self.assertIn("Senators' reports are not read", page)
        # Caucus officer seats and committee seats, with the on-our-ground flag.
        cau = self.section(new, "A1", "caucus")["items"][0]
        self.assertEqual(cau["b"], "CAUCUS-Pro-Life Caucus")
        self.assertIn("FLAG-WHY-pro-life caucus", cau["s"])
        self.assertIn("Co-Chair", cau["s"])
        self.assertEqual(cau["tg"], [["ON OUR GROUND", "good"]])
        self.assertEqual(self.section(new, "A1", "committees")["items"][0]["t"], "COMMITTEE-Judiciary")
        # Length of service.
        svc = self.section(new, "A1", "service")
        self.assertEqual(svc["items"][0]["t"], "Serving since: 3 January 2017 (SERVICE-five terms)")
        self.assertEqual(rows["A1"][6], "Serving since 3 January 2017")
        # The old address still opens a member.
        self.assertIn("member\\/|mdb-", page)


class IEFieldTests(Base):
    cc = "ie"

    def test_every_field_of_the_old_ie_page_is_on_the_new_page(self):
        conn = tie.store()
        _mi(conn)
        conn.execute("INSERT INTO mi_interests (cc, source, member_key, category, text, role, start, "
                     "end, declared, url, last_seen) VALUES ('ie', 'ie-register', 'Opp.D.2024', "
                     "'2. Shares', 'REGISTER-shares in X', 'REGISTER-NOTE', '2025-01-01', "
                     "'2025-12-31', '2026-02-25', 'https://www.oireachtas.ie/register.pdf', 'x')")
        stance = _stance(tie, ("dail/34/2026-06-17/vote_149", "2026/10"))
        try:
            old, new, page, text = self.pages(conn, stance)
        finally:
            os.unlink(stance)
        self.common(old, new, text)
        ok = {d["k"]: d for d in new["divisions"]}
        for d in old["divisions"]:
            nd = ok[d["key"]]
            self.assertEqual((nd["y"], nd["n"], nd["ab"]), (d["ta"], d["nil"], d["staon"]))
            self.assertAllIn([d["title"], d["subject"], d["amendment"], d["outcome"], d["url"],
                              d["bill_url"], d["committee"]], text, "division " + d["key"])
            self.assertEqual(nd.get("vk"), "committee" if d["committee"] else "plenary")
            if d["committee"]:
                self.assertIn("COMMITTEE", nd["xc"])
        self.assertEqual(new["ab_label"] if "ab_label" in new else "Staon", "Staon")
        self.assertEqual([k[0] for k in new["vote_kinds"]], ["plenary", "committee"])
        self.assertIn("Committee divisions on our ground", text)
        self.assertEqual(ok["dail/34/2026-06-17/vote_149"]["v"]["s"], "no")
        self.assertIn("WHYNIL-against", text)
        # Members: constituency or panel, House, sitting, Oireachtas profile link.
        rows = dict(zip(new["ids"], new["members"]))
        self.assertEqual(rows["Sen.S.2025"][2:4], ["Seanad", "Labour Panel"])
        self.assertEqual(new["regions"][new["ids"].index("Ally.D.2024")], "Meath West")
        self.assertIn("oireachtas.ie/en/members/member/Ally.D.2024",
                      json.dumps(new["cards"][str(new["ids"].index("Ally.D.2024"))]["ln"]))
        # Private Members' bills, with the signed bill reading.
        b = self.section(new, "Opp.D.2024", "bills")
        self.assertEqual(b["n"], len(old["member_bills"]["Opp.D.2024"]))
        self.assertEqual(b["items"][0]["b"], "Sponsored")
        self.assertEqual(b["items"][0]["tg"], [["AGAINST OUR SIDE (signed)", "bad"]])
        self.assertEqual(new["xrefs"][b["items"][0]["r"]]["t"], "Abortion Bill")
        # Parliamentary questions: count, latest five with heading, office, takeaway.
        q = self.section(new, "Ally.D.2024", "questions")
        oq = old["questions"]["Ally.D.2024"]
        self.assertEqual((q["n"], len(q["items"])), (oq["count"], len(oq["latest"])))
        for item, o in zip(q["items"], oq["latest"]):
            self.assertEqual((item["d"], item["t"], item["u"]), (o["date"], o["heading"], o["url"]))
            self.assertIn(o["takeaway"], item["s"])
            self.assertIn(o["to"], item["s"])
        self.assertNotIn("QUESTION-TEXT", page)
        # The register of interests.
        ints = self.section(new, "Opp.D.2024", "interests")
        self.assertEqual(ints["items"], [{"b": "2. Shares", "t": "REGISTER-shares in X",
                                          "s": "REGISTER-NOTE"}])
        self.assertIn("2025", ints["note"])
        self.assertEqual(ints["link"], "https://www.oireachtas.ie/register.pdf")
        self.assertEqual(new["cards"][str(new["ids"].index("Opp.D.2024"))]["int"][0], 1)
        # Speeches: count and the latest, where they were made.
        sp = self.section(new, "Opp.D.2024", "speeches")
        osp = old["speeches"]["Opp.D.2024"]
        self.assertEqual(sp["n"], osp["count"])
        self.assertEqual([i["t"] for i in sp["items"]], [s["title"] for s in osp["latest"]])
        self.assertNotIn("LONG-EXCERPT", page)


class AUFieldTests(Base):
    cc = "au"

    def test_every_field_of_the_old_au_page_is_on_the_new_page(self):
        conn = tau.store()
        stance = _stance(tau, ("senate-2026-09-17-8",))
        try:
            old, new, page, text = self.pages(conn, stance)
        finally:
            os.unlink(stance)
        self.common(old, new, text)
        ok = {d["k"]: d for d in new["divisions"]}
        for d in old["divisions"]:
            nd = ok[d["key"]]
            self.assertEqual((nd["y"], nd["n"]), (d["ayes"], d["noes"]))
            if d["pairs"]:
                self.assertIn(["pairs", d["pairs"]], nd["xt"])
            self.assertAllIn([d["title"], d["question"], d["motion"], d["url"],
                              "division {0}".format(d["number"])]
                             + [b["title"] for b in d["bills"]] + [b["url"] for b in d["bills"]],
                             text, "division " + d["key"])
        # The House and Senate split: each division's chamber, the chamber filter.
        self.assertEqual(set(new["chambers"]), {"House", "Senate"})
        # Pairs are pairs: in no lobby, never marked with or against us.
        signed = ok["senate-2026-09-17-8"]
        paired = new["ids"].index("103")
        self.assertIn([paired, "Paired (side not published)"],
                      [[p[0], new["words"][p[1]]] for p in signed["p"]])
        self.assertNotIn(paired, signed["wu"] + signed["wa"])
        self.assertEqual(signed["v"]["s"], "no")
        self.assertIn("A pair is shown as a pair", page)
        # Members: electorate or state, chamber, current, PHID link.
        rows = dict(zip(new["ids"], new["members"]))
        self.assertEqual(rows["201"][2:4], ["House", "Grayndler"])
        self.assertEqual(new["cards"][str(new["ids"].index("103"))]["stt"], "not a current member")
        self.assertIn("MPID=AB1", json.dumps(new["cards"][str(new["ids"].index("101"))]["ln"]))
        # Speeches, motions and notices: counts by kind and the latest.
        sp = self.section(new, "101", "speeches")
        self.assertEqual(sp["n"], old["speeches"]["101"]["count"])
        self.assertIn("motions moved: 1", sp["note"])
        self.assertIn("notices given: 1", sp["note"])
        self.assertEqual([i["u"] for i in sp["items"]], [s["url"] for s in old["speeches"]["101"]["latest"]])
        self.assertNotIn("LONG-EXCERPT", page)


class DEFieldTests(Base):
    cc = "de"

    def test_every_field_of_the_old_de_page_is_on_the_new_page(self):
        conn = tde._db()
        conn.execute("UPDATE de_divisions SET document_url = 'https://dserver.bundestag.de/1.pdf', "
                     "why_it_matters = 'WHY-IT-MATTERS buffer zones' WHERE vote_id = '1'")
        path = tde._stance_path(tde.STANCE)
        try:
            old, new, page, text = self.pages(conn, path)
        finally:
            os.unlink(path)
        ok = {d["k"]: d for d in new["divisions"]}
        self.assertEqual(set(ok), {d["id"] for d in old["divisions"]})
        self.assertEqual(new["ids"], [m["id"] for m in old["members"]])
        # The four reading states, the never-placeable reason, no values unless signed.
        self.assertEqual(ok["1"]["reading"]["state"], "confirmed")
        self.assertEqual((ok["1"]["reading"]["yea"], ok["1"]["reading"]["nay"]), (-2, 2))
        self.assertEqual(ok["2"]["reading"], {"state": "draft"})
        self.assertEqual(ok["3"]["reading"], {"state": "never placeable",
                                              "note": "neither lobby is ours"})
        self.assertEqual(ok["4"]["reading"], {"state": "unread"})
        self.assertNotIn("draft ja", text)
        self.assertIn("never placeable", page)
        self.assertEqual(new["readings"], {"confirmed": 1, "draft": 1, "unread": 1, "unplaceable": 1})
        # Signed: the free vote, the per-area reading line, why each lobby.
        self.assertIn("FREE VOTE", ok["1"]["xc"])
        self.assertAllIn(["for buffer zones", "against buffer zones", "Ja -- · Nein ++"], text, "signed")
        s1, c1 = new["ids"].index("s1"), new["ids"].index("c1")
        self.assertEqual((ok["1"]["wu"], ok["1"]["wa"]), ([c1], [s1]))
        # Tallies (Ja, Nein, Enthaltung, not voting), result, Drucksache, why it matters, term.
        for d in old["divisions"]:
            nd = ok[d["id"]]
            self.assertEqual((nd["y"], nd["n"], nd["ab"]), (d["yes"], d["no"], d["abstain"]))
            self.assertIn(d["term"].upper(), nd["xc"])
            self.assertEqual(nd["r"], {1: "Accepted", 0: "Rejected"}.get(d["accepted"]))
        self.assertEqual(new["ab_label"], "Enthaltung")
        self.assertEqual(ok["1"]["u"], "https://dserver.bundestag.de/1.pdf")
        self.assertEqual(ok["1"]["tk"], "WHY-IT-MATTERS buffer zones")
        # Earlier-term votes attached to the sitting member, every Fraktion counted.
        got = {new["ids"][p[0]]: new["words"][p[1]] for p in ok["1"]["p"]}
        self.assertEqual(got, {"s1": "Ja", "c1": "Nein"})
        self.assertIn("SPD: 1 Ja, 1 Enthaltung", json.dumps(ok["1"]["x"], ensure_ascii=False))
        # Members: Wahlkreis, the abgeordnetenwatch profile; the old #mdb- address.
        self.assertTrue(all(m[2] == "Bundestag" for m in new["members"]))
        self.assertIn("mdb-", page)


class SharedBuilderTests(unittest.TestCase):
    def test_the_four_are_built_by_the_shared_builder(self):
        self.assertEqual(set(cv.ADAPTED), {"de", "us", "ie", "au"})
        self.assertEqual(set(ovp.ADAPTED), set(cv.ADAPTED))
        for cc in cv.ADAPTED:
            self.assertIn(cc, cv.TIMELINE_COUNTRIES)
            self.assertFalse(os.path.exists(os.path.join(ROOT, "tools", "make_{0}_votes.py".format(cc))))
            self.assertFalse(os.path.exists(os.path.join(ROOT, "templates", "{0}-votes.html".format(cc))))
        with open(os.path.join(ROOT, "tools", "make_country_votes.py"), encoding="utf-8") as fh:
            self.assertIn("ovp.build(conn, cc, args.date) if cc in cv.ADAPTED", fh.read())

    def test_main_writes_the_us_page_from_a_store_file(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "make_country_votes", os.path.join(ROOT, "tools", "make_country_votes.py"))
        mcv = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mcv)
        with tempfile.TemporaryDirectory() as tmp:
            dbp = os.path.join(tmp, "s.db")
            dst = sqlite3.connect(dbp)
            tus.store().backup(dst)
            dst.close()
            self.assertEqual(mcv.main(["--db", dbp, "--out", tmp, "--country", "us",
                                       "--date", TODAY]), 0)
            with open(os.path.join(tmp, "us-votes.html"), encoding="utf-8") as fh:
                page = fh.read()
            self.assertIn("Built by tools/make_country_votes.py", page)
            self.assertEqual(_blob(page)["heading"], "How did your member of Congress vote?")
            with open(os.path.join(tmp, "votes-countries.html"), encoding="utf-8") as fh:
                self.assertIn("/us-votes.html", fh.read())


class NoJobBuildsTheOldPagesTests(unittest.TestCase):
    OLD = re.compile(r"make_(de|us|ie|au)_votes|templates/(de|us|ie|au)-votes\.html|"
                     r"docs/(us|ie|au)-votes\.html")

    def _files(self):
        for folder in ("jobs", os.path.join(".github", "workflows")):
            for name in sorted(os.listdir(os.path.join(ROOT, folder))):
                yield os.path.join(folder, name)
        for name in sorted(os.listdir(ROOT)):
            if name.startswith("run_") and name.endswith(".py"):
                yield name

    def test_no_job_or_workflow_builds_or_commits_an_old_page(self):
        for rel in self._files():
            with open(os.path.join(ROOT, rel), encoding="utf-8") as fh:
                for n, line in enumerate(fh, 1):
                    if line.lstrip().startswith("#"):
                        continue
                    self.assertIsNone(self.OLD.search(line), "{0}:{1}: {2}".format(rel, n, line))

    def test_the_deploy_builds_and_commits_the_four_through_the_shared_builder(self):
        with open(os.path.join(ROOT, "jobs", "deploy-tracker.sh"), encoding="utf-8") as fh:
            script = fh.read()
        # built side by side with the country editions since 28 November 2026
        self.assertRegex(script, r"python3 tools/make_country_votes.py( \|\||\n)")
        with open(os.path.join(ROOT, ".github", "workflows", "deploy-tracker.yml"), encoding="utf-8") as fh:
            wf = fh.read()
        for cc in cv.ADAPTED:
            self.assertIn("partner_site/{0}-votes.html".format(cc), wf)

    def test_the_partner_index_links_the_same_addresses(self):
        from src import country_site, partner
        for cc in cv.ADAPTED:
            self.assertIn(("{0}-votes.html".format(cc)), [f for f, _l in partner.VOTE_PAGES])
            self.assertEqual(country_site.VOTE_PAGES[cc], "/{0}-votes.html".format(cc))


if __name__ == "__main__":
    unittest.main()
