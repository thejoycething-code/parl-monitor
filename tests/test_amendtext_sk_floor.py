"""Slovakia: MPs' floor amendments read out in debate (src/amendtext_sk_floor.py, 20 December 2026).

Fixture tests/fixtures/amendtext/sk/slopal-galko-2024-02-02.json: one SloPal
row as Hugging Face's dataset-viewer filter returned it on 20 December 2026
(NaiveNeuron/SloPal, CC BY 4.0), Ľubomír Galko's speech of 2 February 2024
on the Criminal Code (print 9/106), its transcript abridged to its opening,
the first 6,000 characters of his first proposal and the opening of his
second (the chair's timer cut the second off after 11 points).
"""

import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import amendtext_sk as sk, amendtext_sk_floor as fl  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "amendtext", "sk", "slopal-galko-2024-02-02.json")
TITLE = ("Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č. 300/2005 Z. z. Trestný zákon v znení neskorších "
         "predpisov a ktorým sa menia a dopĺňajú niektoré zákony (tlač 106) - druhé čítanie. Hlasovanie o "
         "pozmeňujúcich a doplňujúcich návrhoch z rozpravy - posl. Ľ. Galko, {0}.")
BILL = ("Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č. 300/2005 Z. z. Trestný zákon v znení neskorších "
        "predpisov a ktorým sa menia a dopĺňajú niektoré zákony")


class FakeClient:
    def __init__(self, reply):
        self.reply, self.urls = reply, []

    def get_text(self, url, feed, slug, archive=True):
        self.urls.append(url)
        return self.reply


def row(tail):
    return {"key": 53292, "date": "2024-02-08", "title": TITLE.format(tail), "bill_key": "9/106", "meeting": 9,
            "bill_title": BILL, "floor": True}


class LabelTests(unittest.TestCase):
    def test_labels(self):
        self.assertEqual(fl.floor_ref("z rozpravy - posl. Ľ. Galko, 2. návrh - bod 337."),
                         {"mover": "Galko", "stem": "Galk", "ordinal": 2, "points": [337]})
        got = fl.floor_ref("z rozpravy - posl. Bittó Cigánikovej, návrh č. 5. o bode č. 1.")
        self.assertEqual((got["stem"], got["ordinal"], got["points"]), ("Bittó Cigániko", 5, [1]))
        self.assertEqual(fl.floor_ref("z rozpravy - posl. Remišová 2. návrh.")["ordinal"], 2)
        self.assertEqual(fl.floor_ref("z rozpravy - posl. Viskupič. 3. návrh.")["mover"], "Viskupič")
        got = fl.floor_ref("z rozpravy - posl. Milan Majerský - body 4 a 11")
        self.assertEqual((got["stem"], got["points"]), ("Majer", [4, 11]))
        self.assertIsNone(fl.floor_ref("z rozpravy - posl. Cibulková (9. návrhov).")["ordinal"])
        self.assertIsNone(fl.floor_ref("z rozpravy - body 1 až 12."))         # no mover named
        self.assertIsNone(fl.floor_ref("z rozpravy - posl. k uzneseniu"))
        self.assertIsNone(fl.floor_ref("o pozmeňujúcich návrhoch zo spoločnej správy výborov - body 1 až 4"))

    def test_points_in_sequence(self):
        pts = fl.points("1. V čl. I sa vypúšťa bod 2. Nasledujúce body sa primerane prečíslujú. "
                        "2. V čl. I v bode 4 sa slová menia. 3. Za § 5 sa vkladá § 5a.")
        self.assertEqual(sorted(pts), [1, 2, 3])
        self.assertTrue(pts[1].endswith("prečíslujú."))

    def test_same_bill(self):
        self.assertTrue(fl.same_bill("k vládnemu návrhu zákona, ktorým sa mení a dopĺňa zákon č. 300/2005 Z. z.",
                                     BILL, "106"))
        self.assertFalse(fl.same_bill("k návrhu zákona, ktorým sa mení zákon č. 301/2005 Z. z.", BILL, "106"))
        self.assertTrue(fl.same_bill("k návrhu zákona (tlač 106)", "Návrh zákona o niečom", "106"))

    def test_the_query_names_meeting_window_and_mover(self):
        url = fl.filter_url(9, "2023-11-10", "2024-02-08", "Bittó Cigániko")
        self.assertIn("NaiveNeuron%2FSloPal", url)
        self.assertIn("session_num", url)
        self.assertIn("Bitt%C3%B3+Cig%C3%A1niko%25", url)


ZEMANOVA = {"id": "z-2017-11-29", "speaker": "Zemanová, Anna", "snapshot": "2017-11-29", "transcript": (
    "Ďakujem pekne. Príjemné dobré ráno vospolok, takže pokračujeme v rozprave k zákonu o obchodovaní s "
    "emisnými kvótami a o Environmentálnom fonde. ... Z tohto dôvodu mám pripravený pozmeňujúci a doplňujúci "
    "návrh, ktorý je veľmi jednoduchý a kratučký ... Preto by som teraz prečítala môj návrh. V čl. I sa za bod 4 "
    "vkladá nový bod 5, ktorý znie: „5. V § 18 ods. 9 sa na konci pripája táto veta: „Ministerstvo vopred "
    "prerokuje výšku použiteľného výnosu z dražieb ...“ Odôvodnenie: Cieľom návrhu zákona je dosiahnuť "
    "transparentnosť použitia výnosu z dražieb kvót. Ďakujem pekne, skončila som.")}
EMISIE = ("Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č. 414/2012 Z. z. o obchodovaní s emisnými "
          "kvótami a o zmene a doplnení niektorých zákonov v znení neskorších predpisov")


class InformalTests(unittest.TestCase):
    """Proposals read out without their formal heading (vote 39471, 2017)."""

    def test_one_informal_proposal_in_a_speech_on_the_bill(self):
        got = fl.proposals([ZEMANOVA], EMISIE, "750")
        self.assertEqual(len(got), 1)
        sp, start, end = got[0]
        self.assertTrue(sp["transcript"][start:end].startswith("prečítala môj návrh. V čl. I"))

    def test_not_in_a_speech_on_another_bill(self):
        self.assertEqual(fl.proposals([ZEMANOVA], "Vládny návrh zákona o štátnom rozpočte na rok 2018", "700"), [])

    def test_talk_of_a_proposal_is_not_one(self):
        sp = dict(ZEMANOVA, transcript=ZEMANOVA["transcript"].replace("V čl. I sa", "Bude to o tom, že"))
        self.assertEqual(fl.proposals([sp], EMISIE, "750"), [])

    def test_a_heading_to_the_bill_without_the_movers_name(self):
        sp = {"id": "zah", "speaker": "Záhumenský, Marian", "snapshot": "2014-05-16", "transcript": (
            "Chcem predložiť pozmeňujúci návrh k tomuto návrhu zákona. A to je skutočnosť, že lesné cesty ... "
            "Tak dovoľte, aby som predložil pozmeňujúci návrh k vládnemu návrhu zákona, ktorým sa mení a dopĺňa "
            "zákon č. 326/2005 Z. z. o lesoch v znení neskorších predpisov. 1. V čl. I sa za bod 3 vkladá nový bod. "
            "Ďakujem.")}
        got = fl.proposals([sp], "Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č. 326/2005 Z. z. o lesoch", "724")
        self.assertEqual(len(got), 1)
        self.assertTrue(sp["transcript"][got[0][1]:].startswith("pozmeňujúci návrh k vládnemu"))

    def test_po_prve_before_the_first_change(self):
        sp = dict(ZEMANOVA, transcript=ZEMANOVA["transcript"].replace(
            "Preto by som teraz prečítala môj návrh. V čl. I", "K tomu by som rád dal jeden pozmeňujúci návrh. Po prvé. V čl. I"))
        self.assertEqual(len(fl.proposals([sp], EMISIE, "750")), 1)

    def test_the_filter_asks_for_informal_readings_too(self):
        from urllib.parse import unquote_plus
        self.assertIn("prečít", unquote_plus(fl.filter_url(23, "2017-09-01", "2017-11-29", "Zemanov")))


class FetchTests(unittest.TestCase):
    def setUp(self):
        with open(FIX, encoding="utf-8") as fh:
            self.reader = sk.SlovakiaReader(FakeClient(fh.read()))

    def test_a_point_of_the_first_proposal(self):
        r = row("1. návrh - bod 2")
        refs = self.reader.refs(r)
        self.assertEqual(refs, ["tlač 9/106", "posl. Galko", "návrh 1", "body 2"])
        lk = self.reader.fetch(r, refs)
        self.assertEqual(lk.status, "ok")
        self.assertTrue(lk.texts[0]["purpose"].startswith("V čl. I v bode 4 v § 33a ods. 2"))
        self.assertIn("slopal/4052189", lk.refs)
        self.assertIn("SloPal / NaiveNeuron, CC BY 4.0", lk.texts[-1]["text"])

    def test_a_point_never_read_out_is_a_gap(self):
        r = row("2. návrh - bod 337")
        lk = self.reader.fetch(r, self.reader.refs(r))
        self.assertEqual(lk.status, "unreadable")
        self.assertIn("point(s) 337 not in proposal 2", lk.gap)

    def test_a_third_proposal_not_read_is_a_gap(self):
        r = row("3. návrh")
        lk = self.reader.fetch(r, self.reader.refs(r))
        self.assertEqual(lk.status, "unreadable")
        self.assertIn("proposal 3 named, 2 read out", lk.gap)

    def test_after_the_corpus_ends(self):
        r = dict(row("1. návrh"), date="2026-06-02")
        lk = self.reader.fetch(r, self.reader.refs(r))
        self.assertIn("SloPal ends", lk.gap)
        self.assertEqual(self.reader.client.urls, [])

    def test_after_the_corpus_the_minis_steno_copy(self):
        with open(FIX, encoding="utf-8") as fh:
            sp = json.load(fh)["rows"][0]["row"]
        self.reader._steno_rows = [{"transcript": sp["transcript"], "speaker": "Galko, Ľubomír, poslanec",
                                    "id": "abc", "snapshot": "2026-05-20", "segment_num": 0, "last_name": "Galko"}]
        r = dict(row("1. návrh - bod 2"), date="2026-06-02")
        lk = self.reader.fetch(r, self.reader.refs(r))
        self.assertEqual(lk.status, "ok")
        self.assertIn("nrsr-steno-hf/abc", lk.refs)
        self.assertIn("nrsr-steno-slovak", lk.texts[-1]["text"])
        r = dict(row("1. návrh - bod 2"), date="2026-12-02")            # outside the window
        self.assertEqual(self.reader.fetch(r, self.reader.refs(r)).status, "unreadable")

    def test_speeches_read_once_per_mover_and_meeting(self):
        for tail in ("1. návrh - bod 2", "1. návrh - bod 3"):
            r = row(tail)
            self.reader.fetch(r, self.reader.refs(r))
        self.assertEqual(len(self.reader.client.urls), 1)


if __name__ == "__main__":
    unittest.main()


class MatchingFixesTests(unittest.TestCase):
    """25 December 2026: three ways movers' proposals were missed, from a
    sample of 30 unread votes."""

    def test_a_heading_with_a_comma(self):
        text = ("Môj pozmeňujúci, doplňujúci návrh k vládnemu návrhu zákona, ktorým sa mení a dopĺňa zákon "
                "č. 300/2005 Z. z. Trestný zákon. 1. V čl. I sa vypúšťa bod 2.")
        self.assertEqual([m.start() for m in fl._HEADING.finditer(text)], [4])

    def test_the_law_read_out_without_its_number_sign(self):
        title = "Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č. 448/2008 Z. z. o sociálnych službách"
        self.assertTrue(fl.same_bill("k vládnemu návrhu zákona, ktorým sa mení a dopĺňa zákon 448/2008 Z. z.",
                                     title, "242"))
        self.assertFalse(fl.same_bill("k vládnemu návrhu zákona, ktorým sa mení zákon 1448/2008 Z. z.",
                                      title, "242"))

    def test_a_heading_that_points_at_the_bill_under_debate(self):
        title = ("Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č. 523/2004 Z. z. o rozpočtových pravidlách "
                 "verejnej správy")
        sp = {"id": "j", "snapshot": "2016-10-12", "transcript": (
            "Mojím cieľom je predniesť pozmeňujúci návrh k predkladanému zákonu o rozpočtových pravidlách "
            "verejnej správy. 1. V čl. I sa za bod 3 vkladá nový bod 4.")}
        got = fl.proposals([sp], title, "178")
        self.assertEqual(len(got), 1)
        self.assertTrue(sp["transcript"][got[0][1]:].startswith("pozmeňujúci návrh k predkladanému"))
        # not in a speech on another bill
        other = dict(sp, transcript=sp["transcript"].replace("o rozpočtových pravidlách verejnej správy", "o lesoch"))
        self.assertEqual(fl.proposals([other], title, "178"), [])
