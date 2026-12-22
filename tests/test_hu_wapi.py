"""Hungary, phase 1: the Országgyűlés's W-API (src/hu_wapi.py,
tools/hu_rollcalls.py), the amendment reader (src/amendtext_hu.py) and the
sitting days in the shared agenda (src/agendas/hu.py).

Fixtures under tests/fixtures/hu/wapi/ are the W-API's own replies of 20
October 2026, read from the Mac Mini and trimmed: seven members, five sitting
days (13 July among them), eight votes of 13 July 2026 (the seventeenth amendment to the
Fundamental Law, T/324: its final vote 324/14, the summary amendment 324/11,
three maintained amendments 324/4-6; three interpellation answers), the
final vote's positions for eight names (one a former member, Lázár János,
whom the members' list no longer carries), six papers and T/324's record
(chairing and speech events taken out), and three members' records (only
the name, groups and mandates kept): Ágh Péter (a011, six terms from 2006;
it stands in for every member's in the fake), Dr. Apáti István (a018, list
mandates, Jobbik to independent mid-term) and Horváth László (h366, eight
terms from a mid-term list seat in 1990, with gaps and a change of group). The amendment texts are the text
layer of three of the House's PDFs (T/324/5, an MP's amendment; T/7/1, a
scan whose number is garbled; T/245/3, a summary amendment). NO TOKEN is in
any fixture, and none is needed: no network."""
import os
import sqlite3
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import hu_rollcalls as hr  # noqa: E402
from src import amendtext, amendtext_hu, db, drain, hu_store, hu_wapi  # noqa: E402
from src.agendas import hu as hu_agenda  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "hu", "wapi")
TOKEN = "s3cr3t-T0ken+/="
FINAL = "2026.07.13.18:19:08"


def fixture(name, mode="rb"):
    with open(os.path.join(FIX, name), mode) as fh:
        return fh.read()


class FakeClient:
    """Serves the fixtures by service; records every URL asked and every
    archive written, so the tests can look for the token in both."""

    def __init__(self, replies=None, fail=None):
        self.asked, self.archived, self.throttles = [], [], {}
        self.replies = replies or {}
        self.fail = fail

    def set_host_throttle(self, host, seconds):
        self.throttles[host] = seconds

    def get_bytes(self, url, feed, slug, archive=True, **kw):
        self.asked.append(url)
        if self.fail:
            raise self.fail(url)
        service = url.split("web-api-pub/")[1].split(".cgi")[0]
        if service == "szavazasok":
            if "2026.07.13" in url:
                return fixture("szavazasok-2026.07.13.xml")
            return b'<?xml version="1.0" encoding="UTF-8"?><szavazasok></szavazasok>'
        if service == "szavazas":
            if "18%3A19%3A08" in url or "18:19:08" in url:
                return fixture("szavazas-2026.07.13.18-19-08.xml")
            return b'<?xml version="1.0"?><szavazas></szavazas>'
        if service == "iromany":
            if "p_izon=324" in url:
                return fixture("iromany-324.xml")
            return b'<?xml version="1.0"?><x/>'
        if service == "bizottsag":
            for cid in ("002J", "003E", "0033"):
                if "p_biz=" + cid in url:
                    return fixture("bizottsag-{0}.xml".format(cid))
            return b'<?xml version="1.0"?><x/>'
        if service == "bizottsagok":
            return self.replies.get(service) or fixture("bizottsagok-two.xml")
        if service == "kepviselo":
            for mid in ("a018", "h366"):
                if "p_azon=" + mid in url:
                    return fixture("kepviselo-{0}.xml".format(mid))
        name = {"kepviselok": "kepviselok.xml", "ulesnap": "ulesnap.xml",
                "iromanyok": "iromanyok.xml", "kepviselo": "kepviselo-a011.xml"}.get(service)
        return self.replies.get(service) or fixture(name)

    def archive(self, raw, feed, slug):
        self.archived.append((feed, slug, raw))


def fetch_error(url):
    from src.http import FetchError
    return FetchError(url, "hu-wapi", "x", 3, OSError("timed out reaching " + url))


class Redaction(unittest.TestCase):
    def test_redact_takes_the_token_out_of_urls_and_text(self):
        url = "https://www.parlament.hu/cgi-bin/web-api-pub/kepviselok.cgi?access_token={0}&p_x=1".format(TOKEN)
        got = hu_wapi.redact(url, TOKEN)
        self.assertNotIn(TOKEN, got)
        self.assertIn("access_token=REDACTED&p_x=1", got)
        self.assertNotIn("s3cr3t", hu_wapi.redact("error: bad code s3cr3t-T0ken+/= given", TOKEN))
        # URL-encoded forms of the token, and the parameter with no token known
        self.assertNotIn("s3cr3t", hu_wapi.redact("q?access_token=s3cr3t-T0ken%2B%2F%3D", TOKEN))
        self.assertEqual(hu_wapi.redact("a?access_token=abc&b=1", ""), "a?access_token=REDACTED&b=1")
        self.assertIsNone(hu_wapi.redact(None))

    def test_public_url_and_slug_never_carry_the_token(self):
        self.assertEqual(hu_wapi.public_url("szavazas", p_szavdatum=FINAL, access_token=TOKEN),
                         "https://www.parlament.hu/cgi-bin/web-api-pub/szavazas.cgi?p_szavdatum="
                         "2026.07.13.18%3A19%3A08")
        self.assertEqual(hu_wapi.slug("szavazasok", p_datum_tol="2026.07.13", p_datum_ig="2026.07.13",
                                      access_token=TOKEN), "szavazasok_datum_ig-2026.07.13_datum_tol-2026.07.13")

    def test_a_failed_request_raises_a_redacted_error_without_its_cause_chained(self):
        client = FakeClient(fail=fetch_error)
        api = hu_wapi.Wapi(client, token=TOKEN)
        with self.assertRaises(hu_wapi.WapiError) as caught:
            api.get("kepviselok")
        self.assertNotIn(TOKEN, str(caught.exception))
        self.assertIn("REDACTED", str(caught.exception))
        self.assertIsNone(caught.exception.__cause__)
        self.assertTrue(caught.exception.__suppress_context__)
        from urllib.parse import quote_plus
        self.assertIn(quote_plus(TOKEN), client.asked[0], "the request itself carries the token")

    def test_replies_are_archived_token_free_under_token_free_names(self):
        echo = b'<?xml version="1.0"?><kepviselok note="' + TOKEN.encode() + b'"></kepviselok>'
        client = FakeClient(replies={"kepviselok": echo})
        hu_wapi.Wapi(client, token=TOKEN).get("kepviselok")
        feed, slug, raw = client.archived[0]
        self.assertEqual((feed, slug), ("hu-wapi", "kepviselok"))
        self.assertNotIn(TOKEN.encode(), raw)

    def test_a_captcha_is_blocked_and_nothing_more_is_asked(self):
        page = b"<!DOCTYPE html><html><title>CAPTCHA Ellen\xc5\x91rz\xc3\xa9s</title></html>"
        client = FakeClient(replies={"kepviselok": page})
        api = hu_wapi.Wapi(client, token=TOKEN)
        with self.assertRaises(hu_wapi.Blocked):
            api.get("kepviselok")
        with self.assertRaises(hu_wapi.Blocked):
            api.get("ulesnap", p_ckl="43")
        self.assertEqual(len(client.asked), 1)
        self.assertEqual(client.archived, [])

    def test_no_token_asks_nothing(self):
        client = FakeClient()
        with self.assertRaises(hu_wapi.NoToken):
            hu_wapi.Wapi(client, environ={}).get("kepviselok")
        self.assertEqual(client.asked, [])

    def test_pacing_is_at_least_a_second(self):
        client = FakeClient()
        hu_wapi.Wapi(client, token=TOKEN)
        self.assertGreaterEqual(client.throttles["www.parlament.hu"], 1.0)

    def test_the_api_path_is_documented_and_the_pdfs_are_still_asked(self):
        from src import robots_guard as rg
        self.assertTrue(rg.is_documented_api(hu_wapi.BASE + "szavazas.cgi?p_szavdatum=x"))
        self.assertFalse(rg.is_documented_api("https://www.parlament.hu/irom43/00324/00324-0005.pdf"))


class Parsing(unittest.TestCase):
    def test_members(self):
        got = hu_wapi.parse_members(hu_wapi.ET.fromstring(fixture("kepviselok.xml")))
        agh = next(m for m in got if m["member_id"] == "a011")
        self.assertEqual((agh["name"], agh["faction"], agh["county"], agh["constituency_no"]),
                         ("Ágh Péter", "Fidesz", "Vas", 2))
        self.assertEqual(len(got), 7)

    def test_vote_list_and_one_vote(self):
        votes = hu_wapi.parse_vote_list(hu_wapi.ET.fromstring(fixture("szavazasok-2026.07.13.xml")))
        final = next(v for v in votes if v["ts"] == FINAL)
        self.assertEqual((final["date"], final["time"], final["yes"], final["no"], final["abstain"]),
                         ("2026-07-13", "18:19:08", 139, 6, 0))
        self.assertEqual(final["motions"][0]["iromany"], "324/14")
        self.assertEqual(final["motions"][0]["by"], ["Törvényalkotási Bizottság"])
        v = hu_wapi.parse_vote(hu_wapi.ET.fromstring(fixture("szavazas-2026.07.13.18-19-08.xml")))
        self.assertEqual(len(v["groups"]), 4, "the total row is not a group")
        self.assertIn(("Dr. Árvay Nikolett", "TISZA", "Igen"), v["positions"])
        self.assertIn(("Ágh Péter", "Fidesz", "Nem szav."), v["positions"])

    def test_paper_record(self):
        d = hu_wapi.parse_paper(hu_wapi.ET.fromstring(fixture("iromany-324.xml")))
        self.assertEqual((d["paper_key"], d["izon"], d["submitted_on"], d["status"], d["mk_issue"],
                          d["promulgated_on"]), ("T/324", "324", "2026-07-04", "kihirdetve", 92,
                                                 "2026-07-18"))
        self.assertEqual(d["text_url"], "https://www.parlament.hu/irom43/00324/00324.pdf")
        self.assertEqual(d["votes"][0]["ts"], "2026.07.06.14:22:31")
        self.assertTrue(any(e["description"] == "Magyar Közlönyben kihirdetve" for e in d["events"]))

    def test_every_mandate_of_a_record(self):
        rec = hu_wapi.parse_mandates(hu_wapi.ET.fromstring(fixture("kepviselo-a018.xml")))
        self.assertEqual(rec["name"], "Dr. Apáti István")
        self.assertEqual([(m["term"], m["start"], m["end"], m["kind"]) for m in rec["mandates"]][:2],
                         [(39, "2010-05-14", "2014-05-05", "orszagos_lista"),
                          (40, "2014-05-06", "2018-05-07", "orszagos_lista")])
        self.assertEqual(rec["mandates"][-1]["end"], None, "sitting: no end")
        self.assertEqual([(g["group"], g["start"]) for g in rec["groups"] if g["term"] == 41],
                         [("Jobbik", "2018-05-08"), ("független", "2018-10-08")])
        self.assertEqual(hu_wapi.parse_mandate(hu_wapi.ET.fromstring(fixture("kepviselo-a018.xml"))),
                         {"mandate_from": "2026-05-09", "mandate_to": None, "mandate_kind": "lista",
                          "district": "Országos lista"})

    def test_how_a_seat_was_won_and_the_terms(self):
        k = hu_wapi.mandate_kind
        self.assertEqual(k("Vas 2. OEVK"), "egyeni")
        self.assertEqual(k("Budapest 32. OEVK"), "egyeni", "the record names the old seats OEVK too")
        self.assertEqual(k("Budapest 5. vk."), "egyeni")
        self.assertEqual(k("Heves területi lista"), "teruleti_lista")
        self.assertEqual(k("Országos lista"), "orszagos_lista")
        self.assertEqual(k("Magyarországi németek országos nemzetiségi lista"), "nemzetisegi_lista")
        self.assertIsNone(k("Valami más"), "never guessed")
        self.assertEqual((hu_wapi.term_number("2026-"), hu_wapi.term_number("1990-1994"),
                          hu_wapi.term_number("1985-1990")), (43, 34, None))

    def test_vocabularies(self):
        self.assertEqual(hu_store.wapi_position("Jelen, nem szav."), "jelen_nem_szavazott")
        self.assertEqual(hu_store.wapi_position("Ig.távol"), "igazoltan_tavol")
        self.assertEqual(hu_store.wapi_position("Új szó"), "Új szó", "an unknown word is kept, never guessed")
        self.assertEqual(hu_store.mode_of("Listás az összes képviselő 2/3-ával"), ("ketharmad_osszes", 0, "dontes"))
        self.assertEqual(hu_store.mode_of("Titkos az összes képviselő 2/3-ával")[1], 1)
        self.assertEqual(hu_store.mode_of("Jelenlét megállapítás")[2], "jelenlet")
        self.assertEqual(hu_store.motion_kind("324/14"), "amendment")
        self.assertEqual(hu_store.motion_kind("I/49"), "I")
        self.assertEqual(hr.name_key("Dr. Árvay  Nikolett"), hr.name_key("árvay nikolett"))


class Collecting(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.conn = db.connect(os.path.join(self.dir, "t.db"))
        db.init_db(self.conn)
        # A karzat row for a former member and a karzat vote the W-API replaces.
        self.conn.execute("INSERT INTO hu_members (member_id, name, faction, current, mandate_from, "
                          "source) VALUES ('l001', 'Lázár János', 'Fidesz', 0, '2026-05-09', "
                          "'karzat@abc')")
        self.conn.execute("INSERT INTO hu_members (member_id, name, faction, current, mandate_kind, "
                          "mandate_from, source) VALUES ('a011', 'Ágh Péter', 'Fidesz', 1, 'egyeni', "
                          "'2026-05-09', 'karzat@abc')")
        # A former member we hold (karzat's) whose record has every term since 1990.
        self.conn.execute("INSERT INTO hu_members (member_id, name, faction, current, source) VALUES "
                          "('h366', 'Horváth László', 'Fidesz', 0, 'karzat@abc')")
        # One karzat lists as sitting whom the W-API's list no longer names.
        self.conn.execute("INSERT INTO hu_members (member_id, name, faction, current, source) VALUES "
                          "('a018', 'Dr. Apáti István', 'Mi Hazánk', 1, 'karzat@abc')")
        self.conn.execute("INSERT INTO hu_divisions (vote_ts, date, source) VALUES (?, '2026-07-13', "
                          "'karzat@abc')", (FINAL,))
        self.conn.execute("INSERT INTO hu_votes (vote_ts, member_id, name, position, source) VALUES "
                          "(?, 'x', 'Someone', 'igen', 'karzat@abc')", (FINAL,))
        self.conn.commit()
        self.client = FakeClient()
        self.api = hu_wapi.Wapi(self.client, token=TOKEN)
        self.s = hr.run(self.conn, self.api, "2026-10-20", drain.Budget(600), hu_store.load_taxonomy(),
                        hu_store.watchlist(), log=lambda *a: None)

    def one(self, sql, *a):
        got = self.conn.execute(sql, a).fetchone()
        return tuple(got) if got is not None else None

    def test_mandates_for_members_karzat_lacked(self):
        self.assertFalse(self.conn.execute("SELECT 1 FROM gaps WHERE detail LIKE '%kepviselo%'").fetchone())
        self.assertEqual(self.s["mandates"], 10, "the seven sitting and the three former members are read")
        self.assertEqual(self.one("SELECT mandate_from, mandate_kind FROM hu_members WHERE "
                                  "name='Dócs Dávid'"), ("2026-05-09", "egyeni"))

    def test_every_term_of_every_member_we_hold(self):
        rows = self.conn.execute("SELECT term, ciklus, start, end, district, kind, elected_on FROM "
                                 "hu_mandates WHERE member_id='h366' ORDER BY start").fetchall()
        self.assertEqual([r[0] for r in rows], [34, 36, 37, 39, 40, 41, 42, 43])
        self.assertEqual(tuple(rows[0]), (34, "1990-1994", "1990-11-27", "1994-06-27",
                                           "Heves területi lista", "teruleti_lista", None))
        self.assertEqual(tuple(rows[-1])[3:6], (None, "Országos lista", "orszagos_lista"))
        self.assertEqual(rows[3][4:7], ("Heves 2. OEVK", "egyeni", "2010-04-11"))
        groups = self.conn.execute("SELECT grp, start, end FROM hu_group_spells WHERE member_id="
                                   "'h366' AND ciklus='1990-1994' ORDER BY start").fetchall()
        self.assertEqual([tuple(g) for g in groups], [("SZDSZ", "1990-11-27", "1992-03-01"),
                                                      ("Fidesz", "1992-03-02", "1994-06-27")])
        self.assertEqual(self.one("SELECT mandates_read, mandates_found, current FROM hu_members "
                                  "WHERE member_id='h366'"), ("2026-10-20", 8, 0))
        self.assertEqual(self.one("SELECT COUNT(*) FROM hu_mandates WHERE member_id='a018'")[0], 5)
        self.assertEqual(self.one("SELECT COUNT(*) FROM hu_group_spells WHERE member_id='a018' AND "
                                  "ciklus='2018-2022'")[0], 2)
        self.assertEqual(self.s["mandate_rows"], 8 + 5 + 6 * 8, "a011's record stands in for the rest")

    def test_records_are_read_again_only_when_they_could_change(self):
        q = lambda day: hr.mandates_queue(self.conn, day)  # noqa: E731
        self.assertEqual(q("2026-10-20"), [], "nothing twice in a day")
        # a018, h366 and l001 are not in the (trimmed) list, but the records
        # we hold have this term's mandate open: asked again after a week,
        # for its end.
        self.assertEqual(q("2026-10-26"), [])
        self.assertEqual(q("2026-10-27"), ["a018", "h366", "l001"])
        # A new member: asked at once, sitting members first.
        self.conn.execute("INSERT INTO hu_members (member_id, name, current, source) VALUES "
                          "('n999', 'Új Tag', 1, 'wapi')")
        self.assertEqual(q("2026-10-21"), ["n999"])
        # A sitting member whose record lacks this term (read before they
        # took the seat, as a list replacement): asked again weekly.
        self.conn.execute("DELETE FROM hu_mandates WHERE member_id='r023' AND term=43")
        self.assertEqual(q("2026-10-21"), ["n999"])
        self.assertEqual(q("2026-10-27"), ["n999", "r023", "a018", "h366", "l001"])
        # Once a term: every record read before the term began is due.
        self.conn.execute("UPDATE hu_members SET mandates_read='2026-04-01' WHERE member_id='a011'")
        self.assertIn("a011", q("2026-10-21"))
        # An empty record: a month before it is asked again.
        self.conn.execute("UPDATE hu_members SET mandates_found=0 WHERE member_id='0032'")
        self.conn.execute("DELETE FROM hu_mandates WHERE member_id='0032'")
        self.assertNotIn("0032", q("2026-10-27"))
        self.assertIn("0032", q("2026-11-18"))

    def test_the_record_fill_stops_at_its_share_of_the_run(self):
        self.conn.execute("UPDATE hu_members SET mandates_read = NULL")
        self.conn.commit()
        old = hr.MANDATES_S
        hr.MANDATES_S = -1
        try:
            s = hr.run(self.conn, self.api, "2026-10-20", drain.Budget(600), hu_store.load_taxonomy(),
                       hu_store.watchlist(), log=lambda *a: None)
        finally:
            hr.MANDATES_S = old
        self.assertEqual(s["mandates"], 0)
        self.assertEqual(s["left_mandates"], 10)

    def test_length_of_service_from_every_term(self):
        from src import member_service as ms
        got = ms.from_hu_store(self.conn, None, "2026-10-20", log=lambda *a: None)
        self.assertEqual(set(got), {ms.HU_RECORD}, "every member's record read: no current-term fallback")
        periods, spells, meta = got[ms.HU_RECORD]
        self.assertIn("since 1990", meta["covers"])
        mine = [p for p in periods if p["member_key"] == "h366"]
        self.assertEqual(len(mine), 8)
        first = min(mine, key=lambda p: p["start"])
        self.assertEqual((first["term"], first["grp"], first["seat"]),
                         ("34", "SZDSZ / Fidesz", "Heves területi lista"))
        svc = ms.Service()
        svc.periods, svc.spells, svc.sources = mine, [x for x in spells if x["member_key"] == "h366"], \
            {ms.HU_RECORD}
        covers = {ms.HU_RECORD: {"covers": meta["covers"], "covers_from": None}}
        sm = ms.summary("hu", svc, covers, "2026-10-20")
        self.assertEqual((sm["first"], sm["first_term"], sm["since"], len(sm["terms_served"])),
                         ("1990-11-27", "34", "2010-05-14", 8))
        self.assertEqual([e["start"] for e in sm["earlier"]], ["1998-06-18", "1990-11-27"],
                         "1998 and 2002 abut: one run; 1994-98 and 2006-10 are gaps")
        self.assertAlmostEqual(sm["years"], 27.8, delta=0.15)
        text = "\n".join(ms.lines("hu", svc, covers, "2026-10-20"))
        self.assertIn("**First elected:** 1990 (the first mandate in the record, from 27 November "
                      "1990; term 34)", text)
        self.assertIn("**Terms served:** 8 (term 34, 36, 37, 39, 40, 41, 42, 43)", text)
        self.assertIn("**Years of service:** 27.", text)
        self.assertIn("every term from 1990", text)
        self.assertNotIn("first term", text)
        short = ms.short("hu", svc, covers, "2026-10-20")
        self.assertTrue(short.startswith("serving since 14 May 2010; 2 earlier period(s) from 27 "
                                         "November 1990; first elected 1990; 8 terms, 27."), short)
        self.assertEqual(svc.group_on("1991-06-01")["party"], "SZDSZ")

    def test_a_member_not_yet_read_keeps_the_current_term_only(self):
        from src import member_service as ms
        self.conn.execute("DELETE FROM hu_mandates WHERE member_id='a011'")
        got = ms.from_hu_store(self.conn, None, "2026-10-20", log=lambda *a: None)
        cur = got[ms.HU_CURRENT][0]
        self.assertEqual([p["member_key"] for p in cur], ["a011"])
        svc = ms.Service()
        svc.periods, svc.sources = cur, {ms.HU_CURRENT}
        covers = {ms.HU_CURRENT: {"covers": got[ms.HU_CURRENT][2]["covers"], "covers_from": None}}
        text = "\n".join(ms.lines("hu", svc, covers, "2026-10-20"))
        self.assertNotIn("First elected", text)
        self.assertIn("nothing here says whether this is a first term", text)

    def test_members_upserted_keeping_karzat_mandates(self):
        self.assertEqual(self.one("SELECT source, mandate_kind, mandate_from, county, current FROM "
                                  "hu_members WHERE member_id='a011'"),
                         ("wapi", "egyeni", "2026-05-09", "Vas", 1))
        self.assertEqual(self.one("SELECT current, source FROM hu_members WHERE member_id='l001'"),
                         (0, "karzat@abc"))

    def test_votes_read_day_by_day_and_positions_replace_karzat(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM hu_divisions WHERE source='wapi'")[0], 8)
        r = self.one("SELECT majority, secret, kind, passed, motion, motion_kind, paper_key, rule, "
                     "positions_read FROM hu_divisions WHERE vote_ts=?", FINAL)
        self.assertEqual(tuple(r), ("ketharmad_osszes", 0, "dontes", 1, "324/14", "amendment",
                                    "T/324", "HU4", 1))
        got = dict(self.conn.execute("SELECT name, member_id FROM hu_votes WHERE vote_ts=?", (FINAL,)).fetchall())
        self.assertNotIn("Someone", got, "karzat's positions are replaced by the record's")
        self.assertEqual(got["Lázár János"], "l001", "a former member found among the stored members")
        self.assertEqual(got["Ágh Péter"], "a011")
        self.assertEqual(self.one("SELECT position FROM hu_votes WHERE vote_ts=? AND member_id='a011'",
                                  FINAL)[0], "nem_szavazott")
        # The day was asked as one day, in the API's date form.
        days = [u for u in self.client.asked if "szavazasok" in u]
        self.assertTrue(any("p_datum_tol=2026.07.13&p_datum_ig=2026.07.13" in u for u in days))

    def test_interpellation_answer_is_hu5(self):
        self.assertEqual(self.one("SELECT rule, motion_kind FROM hu_divisions WHERE motion='I/228'"),
                         ("HU5", "I"))

    def test_papers_with_events_and_promulgation(self):
        r = self.one("SELECT title, status, promulgated_issue, rule, details_at, url FROM hu_papers "
                     "WHERE paper_key='T/324'")
        self.assertEqual(tuple(r)[1:], ("kihirdetve", "2026/92", "HU4", "2026-10-20",
                                        "https://www.parlament.hu/irom43/00324/00324.pdf"))
        self.assertEqual(self.one("SELECT COUNT(*) FROM hu_paper_events WHERE paper_key='T/324'")[0], 40)
        self.assertEqual(self.one("SELECT final_vote_ts FROM hu_papers WHERE paper_key='T/324'")[0], FINAL)
        self.assertEqual(self.one("SELECT COUNT(*) FROM hu_papers WHERE source='wapi'")[0], 6)

    def test_sittings_and_the_source_row(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM hu_sittings")[0], 5)
        self.assertEqual(self.one("SELECT day_no, weekday FROM hu_sittings WHERE date='2026-10-19'"),
                         (37, "hétfő"))
        src = self.one("SELECT name, data_from, data_to FROM hu_sources WHERE source='wapi'")
        self.assertEqual(tuple(src)[1:], ("2026-07-13", "2026-07-13"))

    def test_no_token_anywhere_in_the_store_or_the_archive(self):
        for table in hu_store.TABLES + ("gaps",):
            for row in self.conn.execute("SELECT * FROM {0}".format(table)):
                self.assertNotIn(TOKEN, repr(tuple(row)), table)
        for feed, slug, raw in self.client.archived:
            self.assertNotIn(TOKEN, slug)
            self.assertNotIn(TOKEN.encode(), raw)

    def test_a_second_run_reads_only_the_recent_days_and_nothing_twice(self):
        self.client.asked.clear()
        hr.run(self.conn, self.api, "2026-10-20", drain.Budget(600), hu_store.load_taxonomy(),
               hu_store.watchlist(), log=lambda *a: None)
        # The final vote's positions were read: not asked again. (The fake
        # answers the others with no vote, a gap, so they are asked again.)
        self.assertFalse(any("18%3A19%3A08" in u for u in self.client.asked))
        self.assertTrue(any("p_szavdatum" in u for u in self.client.asked))
        days = [u for u in self.client.asked if "szavazasok" in u]
        self.assertTrue(all("2026.10." in u for u in days), days)

    def test_a_name_that_joins_nothing_is_a_gap_never_a_guess(self):
        self.conn.execute("DELETE FROM hu_members WHERE member_id='l001'")
        self.conn.execute("UPDATE hu_divisions SET positions_read = NULL WHERE vote_ts=?", (FINAL,))
        self.conn.commit()
        s = hr.run(self.conn, self.api, "2026-10-20", drain.Budget(600), hu_store.load_taxonomy(),
                   hu_store.watchlist(), log=lambda *a: None)
        self.assertIn("Lázár János", s["unplaced"])
        self.assertEqual(self.one("SELECT member_id FROM hu_votes WHERE name='Lázár János'")[0],
                         "hu-name:Lázár János")
        self.assertTrue(self.one("SELECT 1 FROM gaps WHERE feed='hu-wapi' AND detail LIKE '%Lázár%'"))

    def test_a_captcha_is_a_gap_and_the_run_stops_asking(self):
        page = b"<html><body>CAPTCHA</body></html>"
        client = FakeClient(replies={"kepviselok": page})
        s = hr.run(self.conn, hu_wapi.Wapi(client, token=TOKEN), "2026-10-21", drain.Budget(600),
                   hu_store.load_taxonomy(), hu_store.watchlist(), log=lambda *a: None)
        self.assertTrue(s["blocked"])
        self.assertEqual(len(client.asked), 1)
        self.assertTrue(self.one("SELECT 1 FROM gaps WHERE feed='hu-wapi' AND detail LIKE '%CAPTCHA%'"))

    def test_the_edition_reads_the_wapi_rows(self):
        from src.editions import hu
        self.conn.row_factory = sqlite3.Row
        wl = hu.watchlist()
        got = hu.votes(self.conn, "2026-07-12", "2026-07-14", wl)
        final = next(it for it in got if FINAL in it["key"])
        self.assertFalse(final["karzat"])
        self.assertIn("W-API", hu.notice(self.conn, "2026-10-20", False))


class Committees(unittest.TestCase):
    """The bizottsagok and bizottsag services (21 October 2026, package 7)."""

    def test_the_list_nests_sub_committees_under_their_committee(self):
        got = hu_wapi.parse_committees(hu_wapi.ET.fromstring(fixture("bizottsagok.xml")))
        self.assertEqual(len([c for c in got if c["parent_id"] is None]), 27)
        self.assertIn({"committee_id": "003E", "name": "Ellenőrző Albizottság", "parent_id": "002J"},
                      got)
        self.assertEqual(got[0]["name"], "Agrár- és Élelmiszergazdasági Bizottság")

    def test_one_committee_its_seats_and_no_office_contact(self):
        b = hu_wapi.parse_committee(hu_wapi.ET.fromstring(fixture("bizottsag-002J.xml")), "002J")
        self.assertEqual((b["kind"], b["created"], b["parent_id"]), ("állandó", "2026-05-09", None))
        roles = [(x["member_id"], x["role"]) for x in b["seats"]]
        self.assertEqual(roles[0], ("0038", "elnök"))
        self.assertEqual(sum(1 for _m, r in roles if r == "alelnök"), 3)
        self.assertEqual(sum(1 for _m, r in roles if r == "tag"), 5)
        self.assertIn(("d040", "tag"), roles)
        self.assertEqual(b["subcommittees"], [{"id": "003E", "name": "Ellenőrző Albizottság"}])
        self.assertIsNone(b["meeting_date"])
        self.assertNotIn("parlament.hu", repr(b["seats"]))       # no e-mail or telephone kept
        self.assertNotIn("telefon", repr(b))

    def test_a_sub_committee_names_its_parent(self):
        b = hu_wapi.parse_committee(hu_wapi.ET.fromstring(fixture("bizottsag-003E.xml")), "003E")
        self.assertEqual((b["kind"], b["parent_id"], len(b["seats"])), ("Albizottság", "002J", 3))

    def test_the_next_meetings_invitation(self):
        b = hu_wapi.parse_committee(hu_wapi.ET.fromstring(fixture("bizottsag-0033.xml")), "0033")
        self.assertEqual((b["kind"], b["meeting_date"], b["meeting_time"]),
                         ("vizsgáló", "2026-10-22", "14:00"))
        self.assertTrue(b["invitation_url"].startswith(
            "https://www.parlament.hu/web/guest/egy_bizottsagi_meghivo_mobil?meghivo="))
        self.assertEqual(hr.committee_kind(b["kind"]), "inquiry")
        self.assertEqual(hr.committee_kind("állandó"), "committee")

    def test_not_a_committee(self):
        self.assertIsNone(hu_wapi.parse_committee(hu_wapi.ET.fromstring(b"<x/>"), "0000"))
        self.assertEqual(hu_wapi.iso_datetime(""), (None, None))


class CommitteeCollecting(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.conn = db.connect(os.path.join(self.dir, "t.db"))
        db.init_db(self.conn)
        self.client = FakeClient()
        self.api = hu_wapi.Wapi(self.client, token=TOKEN)

    def run_once(self, today="2026-10-21"):
        return hr.run(self.conn, self.api, today, drain.Budget(600), hu_store.load_taxonomy(),
                      hu_store.watchlist(), log=lambda *a: None)

    def test_seats_into_mi_groups_and_the_meeting_kept(self):
        s = self.run_once()
        self.assertEqual((s["committees"], s["meetings"]), (3, 1))
        rows = self.conn.execute("SELECT member_ref, kind, group_key, role, member_key FROM mi_groups "
                                 "WHERE cc='hu' AND source='hu-bizottsagok'").fetchall()
        self.assertEqual(len(rows), s["committee_seats"])
        self.assertIn(("0038", "committee", "002J", "elnök", None), [tuple(r) for r in rows])
        # The store's key only for a member the store holds (the members' list fixture has d040).
        self.assertIn(("d040", "committee", "002J", "tag", "d040"), [tuple(r) for r in rows])
        self.assertTrue(any(r[1] == "inquiry" and r[2] == "0033" for r in rows))
        self.assertEqual(self.conn.execute("SELECT parent_id FROM hu_committees WHERE committee_id='003E'")
                         .fetchone()[0], "002J")
        self.assertEqual(tuple(self.conn.execute("SELECT groups, full_ran FROM mi_runs WHERE cc='hu'")
                               .fetchone()), (len(rows), "2026-10-21"))
        # The invitation stays after the API has moved on to the next one.
        self.client.replies["bizottsagok"] = (b'<?xml version="1.0"?><bizottsagok><bizottsag id="002J" '
                                              b'title="x"><albizottsagok/></bizottsag></bizottsagok>')
        s = self.run_once("2026-10-22")
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM hu_committee_meetings").fetchone()[0], 1)
        self.assertEqual(self.conn.execute("SELECT COUNT(DISTINCT group_key) FROM mi_groups WHERE "
                                           "cc='hu'").fetchone()[0], 1)

    def test_a_partial_read_keeps_last_runs_seats(self):
        self.run_once()
        before = self.conn.execute("SELECT COUNT(*) FROM mi_groups WHERE cc='hu'").fetchone()[0]
        self.client.replies["bizottsagok"] = (b'<?xml version="1.0"?><bizottsagok><bizottsag id="9999" '
                                              b'title="x"><albizottsagok/></bizottsag></bizottsagok>')
        s = self.run_once("2026-10-22")
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM mi_groups WHERE cc='hu'").fetchone()[0],
                         before)
        self.assertTrue(self.conn.execute("SELECT 1 FROM gaps WHERE detail LIKE '%bizottsag%'").fetchone())
        self.assertGreater(s["gaps"], 0)

    def test_the_meeting_is_a_committee_point_on_the_agenda(self):
        self.run_once()
        got = hu_agenda.read_store(self.conn, "2026-10-21", 14, log=lambda *a: None)
        cm = [p for p in got.points if p["kind"] == "committee"]
        self.assertEqual(len(cm), 1)
        self.assertEqual((cm[0]["date"], cm[0]["time"], cm[0]["title"]),
                         ("2026-10-22", "14:00", "Bizottsági ülés"))
        self.assertIn("Vizsgálóbizottság", cm[0]["body"])
        self.assertIn("meghivo", cm[0]["url"])
        self.assertTrue(all(p["date"] >= "2026-10-21" for p in got.points))
        self.assertNotEqual(got.next_sitting, "2026-10-22")       # a committee day is not a sitting


class Amendments(unittest.TestCase):
    def test_headings_the_probe_found(self):
        # T/961/7 (2026): a reason after the heading; T/8032/10 (2019): a spaceless text layer;
        # T/8021/6 (2019): an OCR scan with the heading garbled, read from its first point.
        after = ("Önálló iromány száma: T/961\nMódosító javaslat alaptörvény-ellenesség kiküszöbölése érdekében\n"
                 "Az Országgyűlés Törvényalkotási Bizottsága ... az alábbi módosító javaslatot terjeszti elő.\n"
                 "Módosítópont sorszáma: 1.\nTörvény érintett rendelkezése: preambulum\nIndokolás\nMert.")
        self.assertTrue(amendtext_hu.purpose(after).startswith("Az Országgyűlés Törvényalkotási"))
        glued = ("Önálló iromány száma:T/8032.\nZárószavazáselőttimódosítójavaslat\nATörvényalkotási bizottság "
                 "... terjesztielő.\nMódosítópont sorszáma: 1.\nIndokolás\nx")
        self.assertTrue(amendtext_hu.purpose(glued).startswith("ATörvényalkotási bizottság"))
        scan = ("Benyújtó: Dr. Harangozó Tamás (MSZP)\nl\\1údositújavaslat\nMódosítópont sorszáma: 1.\n"
                "Törvényjavaslat érintett rendelkezése: 161. §\nIndokolás\nx")
        self.assertTrue(amendtext_hu.purpose(scan).startswith("Módosítópont sorszáma: 1."))
        report = "Zárószavazáselőttijelentés\nMódosítópont:T/8032/9/1.\nAmódosítójavaslatot(tal): -abizottságtámogatja"
        self.assertEqual(amendtext_hu.purpose(report), "")

    def test_identity_and_purpose(self):
        t = fixture("amendment-T-324-5.txt", "r")
        self.assertEqual(amendtext_hu.own_number(t), ("T", "324", "5"))
        p = amendtext_hu.purpose(t)
        self.assertTrue(p.startswith("Módosítópont sorszáma: 1."))
        self.assertIn("mentelmi joga nem terjed ki", p)
        self.assertNotIn("Indokolás", p)
        self.assertNotIn("Benyújtó", p, "the header is not the purpose")
        summary = fixture("amendment-T-245-3-summary.txt", "r")
        self.assertEqual(amendtext_hu.own_number(summary), ("T", "245", "3"))
        self.assertTrue(amendtext_hu.purpose(summary).startswith("Az  Országgyűlés  Törvényalkotási"))

    def test_pdf_url_from_the_apis_link(self):
        self.assertEqual(amendtext_hu.pdf_url("https://www.parlament.hu/irom43/00324/00324.pdf", "324", "5"),
                         "https://www.parlament.hu/irom43/00324/00324-0005.pdf")
        self.assertEqual(amendtext_hu.pdf_url(None, "7", "1"),
                         "https://www.parlament.hu/irom43/00007/00007-0001.pdf")

    def _reader(self, text, raw=b"%PDF-1.6 ..."):
        reader = amendtext_hu.make_reader(FakePdfClient(raw))
        import src.prov_fetch as pf
        self._orig, pf.pdf_text = pf.pdf_text, lambda raw, joiner="\n": text
        self.addCleanup(setattr, pf, "pdf_text", self._orig)
        return reader

    def test_fetch_checks_the_pdfs_own_number(self):
        row = {"key": "2026.07.13.18:17:32", "motion": "324/5", "paper_key": "T/324",
               "paper_url": "https://www.parlament.hu/irom43/00324/00324.pdf",
               "paper_title": "Magyarország Alaptörvényének tizenhetedik módosítása"}
        reader = self._reader(fixture("amendment-T-324-5.txt", "r"))
        refs = reader.refs(row)
        self.assertEqual(refs, ["T/324/5"])
        lk = reader.fetch(row, refs)
        self.assertEqual(lk.status, "ok")
        self.assertIn("Dócs Dávid", lk.texts[0]["label"])
        wrong = dict(row, motion="324/6")
        self.assertEqual(reader.fetch(wrong, reader.refs(wrong)).status, "unreadable")

    def test_a_scan_is_accepted_only_when_its_title_confirms_it(self):
        text = fixture("amendment-T-7-1-scan.txt", "r")
        row = {"key": "2026.05.09.14:31:45", "motion": "7/1", "paper_key": "T/7", "paper_url": None,
               "paper_title": "Magyarország minisztériumainak felsorolásáról"}
        reader = self._reader(text)
        self.assertEqual(reader.fetch(row, reader.refs(row)).status, "ok")
        other = dict(row, paper_title="Valami más")
        lk = reader.fetch(other, reader.refs(other))
        self.assertEqual(lk.status, "unreadable")
        self.assertIn("could not be read", lk.reason)

    def test_a_captcha_page_is_a_gap(self):
        row = {"key": "k", "motion": "324/5", "paper_key": "T/324", "paper_url": None, "paper_title": "x"}
        reader = amendtext_hu.make_reader(FakePdfClient(b"<html>CAPTCHA</html>"))
        lk = reader.fetch(row, reader.refs(row))
        self.assertEqual(lk.status, "unreadable")
        self.assertIn("CAPTCHA", lk.reason)

    def test_candidates_are_the_amendment_votes(self):
        conn = db.connect(os.path.join(tempfile.mkdtemp(), "t.db"))
        db.init_db(conn)
        for ts, motion, kind, outcome in (
                ("a", "324/5", "amendment", "módosító javaslat fenntartása elutasítva"),
                ("b", "324/14", "amendment", "önálló indítvány elfogadva"),
                ("c", "T/324", "T", "sürgősségi javaslat elfogadva")):
            conn.execute("INSERT INTO hu_divisions (vote_ts, date, motion, motion_kind, outcome, "
                         "source) VALUES (?, '2026-07-13', ?, ?, ?, 'wapi')", (ts, motion, kind, outcome))
        got = amendtext_hu.make_reader(FakePdfClient(b"")).candidates(conn)
        self.assertEqual([r["key"] for r in got], ["a"])


class FakePdfClient:
    def __init__(self, raw):
        self.raw = raw
        self.asked = []

    def set_host_throttle(self, host, seconds):
        pass

    def get_bytes(self, url, feed, slug, archive=True, **kw):
        self.asked.append(url)
        return self.raw


class Agenda(unittest.TestCase):
    def test_sitting_days_become_plenary_points_with_their_papers(self):
        conn = db.connect(os.path.join(tempfile.mkdtemp(), "t.db"))
        db.init_db(conn)
        conn.execute("INSERT INTO hu_sittings (date, day_no, kind, source, last_seen) VALUES "
                     "('2026-10-26', 38, 'Rendes', 'wapi', '2026-10-20')")
        conn.execute("INSERT INTO hu_paper_events (paper_key, seq, date, description, source) VALUES "
                     "('T/700', 1, '2026-10-26', 'általános vita megkezdve', 'wapi'), "
                     "('T/701', 1, '2026-10-26', 'ülésvezetés', 'wapi')")
        got = hu_agenda.read_store(conn, "2026-10-20", 14, log=lambda *a: None)
        self.assertEqual(got.next_sitting, "2026-10-26")
        self.assertEqual(got.points[0]["refs"], ["T/700"])
        self.assertEqual(got.points[0]["title"], "Rendes ülésnap, 38. ülésnap")

    def test_committee_meetings_stand_before_any_sitting_day_is_read(self):
        conn = db.connect(os.path.join(tempfile.mkdtemp(), "t.db"))
        db.init_db(conn)
        conn.execute("INSERT INTO hu_committee_meetings (committee_id, date, time, name, url, source) "
                     "VALUES ('002S', '2026-10-27', '09:00', 'Európai Ügyek Bizottsága', 'u', 'wapi')")
        got = hu_agenda.read_store(conn, "2026-10-21", 14, log=lambda *a: None)
        self.assertEqual([(p["date"], p["kind"], p["body"]) for p in got.points],
                         [("2026-10-27", "committee", "Európai Ügyek Bizottsága")])
        self.assertTrue(got.gaps)

    def test_no_day_ahead_says_why(self):
        conn = db.connect(os.path.join(tempfile.mkdtemp(), "t.db"))
        db.init_db(conn)
        conn.execute("INSERT INTO hu_sittings (date, day_no, kind, source, last_seen) VALUES "
                     "('2026-10-19', 37, 'Rendes', 'wapi', '2026-10-20')")
        got = hu_agenda.read_store(conn, "2026-10-20", 14, log=lambda *a: None)
        self.assertEqual(got.points, [])
        self.assertIn("as they are held", got.note)


if __name__ == "__main__":
    unittest.main()


class RepairXmlTests(unittest.TestCase):
    """3 December 2026: speech replies with HTML entities and bare ampersands."""

    def test_html_entities_and_bare_ampersands_are_repaired(self):
        import xml.etree.ElementTree as ET
        from src import hu_wapi
        raw = ('<?xml version="1.0" encoding="UTF-8"?><felszolalas><szoveg>'
               'K&H-botrány &ndash; 5 &lt; 6 &nbsp;&amp; &#233; &bogus; \x0b'
               '</szoveg></felszolalas>').encode("utf-8")
        with self.assertRaises(ET.ParseError):
            ET.fromstring(raw)
        text = ET.fromstring(hu_wapi.repair_xml(raw)).find("szoveg").text
        self.assertEqual(text, "K&H-botrány – 5 < 6  & é &bogus; ")


class FlattenSpeechBodyTests(unittest.TestCase):
    """6 December 2026: 446 speeches of the 2014-18 term carry page-number
    spans opened and never closed inside the speech text."""

    def test_the_real_reply_parses_once_its_body_is_flattened(self):
        import xml.etree.ElementTree as ET
        from src import hu_wapi
        raw = fixture("felszolalas-ckl-40-uln-200-felsz-58-unclosed-span.xml", "rb")
        with self.assertRaises(ET.ParseError):
            ET.fromstring(hu_wapi.repair_xml(raw))
        root = ET.fromstring(hu_wapi.repair_xml(hu_wapi.flatten_speech_body(raw)))
        paras = [p.text for p in root.find("felsz_szovege")]
        self.assertTrue(paras[0].startswith("MIRKÓCZKI ÁDÁM, a Jobbik képviselőcsoportja részéről"))
        self.assertGreater(len(paras), 3)
        self.assertEqual(root.findtext("felsz_oka"), "vezérszónoki felszólalás")


class SharedNameTests(unittest.TestCase):
    """9 December 2026: two members sharing a name (a sitting Fidesz MP and a
    former Jobbik one) are told apart by the group spell covering the vote."""

    def setUp(self):
        self.conn = db.connect(os.path.join(tempfile.mkdtemp(), "t.db"))
        db.init_db(self.conn)
        c = self.conn
        for mid, src in (("b034", "wapi"), ("b132", "felicitas")):
            c.execute("INSERT INTO hu_members (member_id, name, source) VALUES (?,?,?)",
                      (mid, "Bencsik János", src))
        c.executemany("INSERT INTO hu_group_spells (member_id, term, ciklus, grp, start, end, "
                      "source, as_of) VALUES (?,?,?,?,?,?,?,?)",
                      [("b034", 43, "2026-", "Fidesz", "2026-05-09", None, "wapi", "2026-12-09"),
                       ("b132", 41, "2018-2022", "Jobbik", "2019-02-18", "2020-02-19", "wapi",
                        "2026-12-09")])
        c.execute("INSERT INTO hu_votes (vote_ts, member_id, name, faction, position, source, as_of) "
                  "VALUES (?,?,?,?,?,?,?)", ("2026.11.23.13:34:01", "hu-name:Bencsik János",
                                             "Bencsik János", "Fidesz", "igen", "wapi", "2026-12-09"))
        c.commit()

    def test_the_spell_covering_the_day_decides(self):
        index = hr.member_index(self.conn)
        self.assertIsNone(index.get(hr.name_key("Bencsik János")))
        self.assertEqual(index.resolve(self.conn, "Bencsik János", "Fidesz", "2026.11.23.13:34:01"),
                         "b034")
        self.assertEqual(index.resolve(self.conn, "Bencsik János", "Jobbik", "2019.03.01.10:00:00"),
                         "b132")
        self.assertIsNone(index.resolve(self.conn, "Bencsik János", "Fidesz", "2024.01.01.10:00:00"))

    def test_kept_rows_are_relinked_not_deleted(self):
        index = hr.member_index(self.conn)
        self.assertEqual(hr.relink_shared_names(self.conn, index), 1)
        rows = [tuple(r) for r in self.conn.execute("SELECT member_id FROM hu_votes")]
        self.assertEqual(rows, [("b034",)])


class LetterFullStopTests(unittest.TestCase):
    def test_a_2013_letter_ending_with_a_full_stop_and_split_words(self):
        from src import amendtext_hu as hu
        t = ("MAGYARORSZÁG KORMÁNYA\nZárószavazás el őtti módosító javasla t\nA T/11210/1 .1. számú törvényhez "
             "a következ ő\nzárószavazás el őtti módosító javaslato t\nterjeszti el ő.\n"
             "1. A törvényjavaslat 3. § (2) bekezdése helyébe lép.\nIndokolás\nMert.")
        self.assertTrue(hu.letter_purpose(t).startswith("1. A törvényjavaslat 3. §"))


class ScannedHeadingTests(unittest.TestCase):
    def test_2007_headings_with_punctuation_and_split_words(self):
        from src import amendtext_hu as hu
        for head in ("Kapcsolódó módosító javaslat!", "Bizottsági módosító javasla t", "Módosító javaslat?",
                     "Módosító javaslat !"):
            t = "Fejléc\n{0}\nKövér László úrnak\n1. A 3. § helyébe lép.\nIndokolás\nMert.".format(head)
            self.assertIn("1. A 3. §", hu.purpose(t), head)


class NamesPaperRunTogetherTests(unittest.TestCase):
    def test_a_bill_number_run_into_the_word_before(self):
        from src import amendtext_hu as hu
        self.assertTrue(hu.names_paper("a tárgyról szólóT/4118. számú törvényjavaslathoz", "04118"))
        self.assertFalse(hu.names_paper("XT/4118. számú", "04118"))
        self.assertFalse(hu.names_paper("T14477 . számú", "04477"))
        self.assertFalse(hu.names_paper("T/41185. számú", "04118"))
        self.assertTrue(hu.names_paper("módosításáról szóló T l 6374 számútörvényjavaslathoz", "06374"))
        self.assertFalse(hu.names_paper('szóló 2"/6667 . törvény', "06667"))
        self.assertFalse(hu.names_paper("szóló Tl6374 számú", "06374"))
