"""The Latam monitor in the countdown layout (21 October 2026,
src/latam_countdown.py) and the judge's fair queue (tools/edition_judge.py
fair): the rows come only from what a source dates ahead, a row the session
judge scored 3 is a big date, the classic edition follows under Reference,
and one country's backlog cannot spend the week's cap. No network, no spend:
the Latam fixture store of tests/test_latam_monitor.py."""

import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import edition_judge as ej, latam_countdown as lcd  # noqa: E402
import edition_judge as tj  # noqa: E402
import latam_monitor  # noqa: E402
import test_latam_monitor as tlm  # noqa: E402

TODAY = tlm.TODAY                      # Friday 9 October 2026
CONSULT = "co:agenda:pet:sucop:PN-2026-1"
SESSION = "hn:agenda:EXP-2026-0390"


class LatamCountdown(tlm.Fixture):
    def setUp(self):
        super().setUp()
        x = self.conn.execute
        # Colombia: a draft regulation open for comment to 23 October, on our
        # ground; one off our ground; one that closed before the edition.
        for item_id, title, closes, areas in (
                ("sucop:PN-2026-1", "Protocolo para la protección de la libertad de prensa",
                 "2026-10-23", "[7]"),
                ("sucop:PN-2026-2", "Por la cual se modifica la norma RAC 219", "2026-10-23", "[]"),
                ("sucop:PN-2026-3", "Protocolo sobre la libertad de expresión", "2026-10-01", "[7]")):
            x("INSERT INTO country_petitions (cc, item_id, source, kind, title, status, closes, "
              "body, url, areas, tier) VALUES ('co',?,'sucop','consultation',?,'En consulta "
              "pública',?,'gobernacionboyaca','https://www.sucop.gov.co/x',?,1)",
              (item_id, title, closes, areas))
        # Honduras: a plenary scheduled ahead, with the watched expediente on it,
        # and one held before the edition.
        x("INSERT INTO hn_sessions (room_id, name, list_name, schedule) VALUES "
          "(7, 'SESIÓN PLENARIA 3 DE NOVIEMBRE DEL 2026', 'Plenaria', '2026-11-03 10:00:00')")
        x("INSERT INTO hn_sessions (room_id, name, list_name, schedule) VALUES "
          "(6, 'SESIÓN PLENARIA 1 DE OCTUBRE DEL 2026', 'Plenaria', '2026-10-01 10:00:00')")
        x("INSERT INTO hn_agenda_items (room_item_id, room_id, list_name, name, project_number, "
          "areas, tier) VALUES (70, 7, 'Plenaria', 'Ley de Derechos Parentales, segundo debate', "
          "'EXP-2026-0390', '[6]', 1)")
        x("INSERT INTO hn_agenda_items (room_item_id, room_id, list_name, name, project_number, "
          "areas, tier) VALUES (60, 6, 'Plenaria', 'Ley de Derechos Parentales, primer debate', "
          "'EXP-2026-0390', '[6]', 1)")
        self.conn.commit()

    def render(self):
        return latam_monitor.render_edition(self.conn, TODAY, tlm.SINCE, ledger={"moves": []},
                                            config_dir=self.cfg)

    def score(self, iid, s, why="Why."):
        ej.write(self.conn, iid.split(":", 1)[0], iid, s, why, TODAY)
        self.conn.commit()


class LayoutTests(LatamCountdown):
    def test_countdown_first_then_the_classic_edition_under_reference(self):
        text = self.render()
        heads = [ln for ln in text.split("\n") if ln.startswith("## ")]
        self.assertEqual(heads, ["## This week · Fri 9 to Sun 18 October",
                                 "## Further afield · Mon 19 October to 13 December",
                                 "## Reference"])
        for name in ("This month", "Colombia", "Venezuela (monthly note)", "Coverage"):
            self.assertIn("\n### {0}\n".format(name), text)
        self.assertNotIn("—", text)

    def test_only_dated_rows_ahead_and_on_our_ground(self):
        text = self.render()
        this_week = text.split("## This week")[1].split("## Further afield")[0]
        further = text.split("## Further afield")[1].split("## Reference")[0]
        self.assertIn("*Nothing on our issues in the published agendas this week.*", this_week)
        self.assertIn("| Fri 23 Oct | COLOMBIA GOVT |", further)
        self.assertIn("Protocolo para la protección de la libertad de prensa", further)
        self.assertIn("consultation closes", further)
        self.assertNotIn("RAC 219", text.split("## Reference")[0])          # off our ground
        self.assertNotIn("libertad de expresión", this_week + further)     # closed already
        self.assertIn("| Tue 3 Nov | HONDURAS CONGRESO |", further)
        self.assertIn("segundo debate", further)
        self.assertNotIn("primer debate", this_week + further)              # held already

    def test_unread_rows_are_never_big_dates_and_coverage_says_so(self):
        text = self.render()
        self.assertNotIn("## Big dates", text)
        self.assertIn("Big dates are rows the free session judge scored 3 (0 of 2 row(s) read "
                      "so far)", text)
        self.assertIn("no date is inferred", text)

    def test_a_row_the_judge_scored_3_is_a_big_date(self):
        self.score(SESSION, 3, "The parental-rights bill's second debate in plenary.")
        text = self.render()
        self.assertIn("## Big dates", text)
        big = text.split("## Big dates")[1].split("## This week")[0]
        self.assertIn("**BIG DATE** · **Tuesday 3 November** · HONDURAS CONGRESO", big)
        self.assertIn("> **Ley de Derechos Parentales, segundo debate**", big)
        self.assertLess(text.index("## Big dates"), text.index("## This week"))

    def test_a_consultation_read_as_a_petition_keeps_that_score(self):
        self.score("co:petition:sucop:PN-2026-1", 3, "Press freedom protocol.")
        rows = lcd.timeline(self.conn, TODAY, self.cfg)
        row = next(r for r in rows if "libertad de prensa" in r.title)
        self.assertEqual(row.score, 3)
        self.assertTrue(row.big)

    def test_a_row_scored_0_leaves_the_tables(self):
        self.score(CONSULT, 0, "Unrelated.")
        text = self.render()
        self.assertNotIn("libertad de prensa", text.split("## Reference")[0])

    def test_dm_carries_the_countdown(self):
        self.score(SESSION, 3)
        dm = latam_monitor.dm_summary(self.conn, TODAY, tlm.SINCE, ledger={"moves": []},
                                      config_dir=self.cfg)
        self.assertIn("*BIG DATE* *Tue 3 Nov* · `HONDURAS CONGRESO`", dm)
        self.assertIn("*Further afield*: 2 row(s) to Sun 13 Dec.", dm)


class JudgeQueueTests(LatamCountdown):
    def test_the_judge_reads_the_forward_rows(self):
        got = [ej.item_id(it) for it in tj.pending(self.conn, TODAY, self.cfg, ccs=("co", "hn"))]
        self.assertIn(CONSULT, got)
        self.assertIn(SESSION, got)
        self.score(SESSION, 2)
        got = [ej.item_id(it) for it in tj.pending(self.conn, TODAY, self.cfg, ccs=("co", "hn"))]
        self.assertNotIn(SESSION, got)


def it(cc, n, tier=2, watched=False, date="2026-10-01", kind="vote"):
    return {"cc": cc, "kind": kind, "key": str(n), "tier": tier, "watched": watched, "date": date}


class FairQueueTests(unittest.TestCase):
    def test_every_country_before_any_country_s_second(self):
        items = [it("nl", n, date="2026-10-0{0}".format(n)) for n in range(1, 8)] + \
                [it("es", 1), it("fr", 1)]
        got = [(x["cc"], x["key"]) for x in tj.fair(items, TODAY)]
        self.assertEqual({c for c, _ in got[:3]}, {"nl", "es", "fr"})
        self.assertEqual([c for c, _ in got[3:]], ["nl"] * 6)
        self.assertEqual(got[0], ("nl", "7"))                     # newest first within a country

    def test_bands_still_lead(self):
        items = [it("nl", n, tier=2) for n in range(5)] + [it("es", 9, tier=2, watched=True),
                                                            it("fr", 8, tier=1)]
        got = [x["cc"] for x in tj.fair(items, TODAY)]
        self.assertEqual(got[:2], ["es", "fr"])                   # watched, then tier 1

    def test_forward_rows_nearest_first(self):
        items = [it("nl", 1, kind="agenda", date="2026-12-01"),
                 it("nl", 2, kind="agenda", date="2026-10-12"),
                 it("nl", 3, kind="vote", date="2026-10-08")]
        got = [x["key"] for x in tj.fair(items, TODAY)]
        self.assertEqual(got, ["2", "1", "3"])


if __name__ == "__main__":
    unittest.main()
