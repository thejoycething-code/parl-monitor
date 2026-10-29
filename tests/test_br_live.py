"""Brazil's same-day debate read (29 October 2026): the Senate's shorthand
notes through src/br_live.py into src/country_live.py's feed. No network: a
fake client answers with trimmed real replies of 28 October 2026
(tests/fixtures/br_live/, gzipped)."""

import copy
import gzip
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import br_live  # noqa: E402
from src import country_live as cl  # noqa: E402
from src.http import FetchError  # noqa: E402

QUIET = lambda *a, **k: None  # noqa: E731
DAY = "2026-10-28"
FIX = os.path.join(ROOT, "tests", "fixtures", "br_live")


def fixture(name):
    with gzip.open(os.path.join(FIX, name), "rt", encoding="utf-8") as fh:
        return json.load(fh)


NOTES = fixture("notas-sessao-593614.json.gz")
AGENDA = fixture("agenda-dia-20261028.json.gz")
COMMITTEES = fixture("comissao-agenda-20261028.json.gz")


class FakeClient:
    user_agent = "CitizenGO-ParlMonitor/1.0 (contact: test)"

    def __init__(self, replies):
        self.replies = replies
        self.asked = []
        self.throttles = {}

    def set_host_throttle(self, host, seconds):
        self.throttles[host] = seconds

    def get_json(self, url, feed, slug, timeout=None, archive=True):
        self.asked.append(url)
        if url not in self.replies:
            raise FetchError(url, feed, slug, 1, "HTTP Error 404: Not Found")
        got = self.replies[url]
        if isinstance(got, Exception):
            raise got
        return got


def replies(notes=NOTES, committees=COMMITTEES):
    out = {br_live.PLENARY_DAY.format("20261028"): AGENDA,
           br_live.COMMITTEE_DAY.format("20261028"): committees}
    if notes is not None:
        out[br_live.PLENARY_NOTES.format("593614")] = notes
    return out


class PassageTests(unittest.TestCase):
    def test_passages_name_speaker_bloc_party_state_and_time(self):
        ps = br_live.passages(br_live.notes_of(NOTES))
        paim = [p for p in ps if p["speaker"] == "PAULO PAIM"][0]
        self.assertEqual((paim["bloc"], paim["party"], paim["uf"]),
                         ("Bloco Parlamentar Pelo Brasil", "PT", "RS"))
        self.assertEqual(paim["time"], "16:24")
        self.assertIn("Para discursar", paim["remarks"])
        self.assertEqual(paim["etapas"], {"3"})
        chair = [p for p in ps if p["chair"]]
        self.assertTrue(chair)
        self.assertEqual(chair[0]["speaker"], "Davi Alcolumbre")
        self.assertNotIn("Davi Alcolumbre", chair[0]["remarks"])
        # stage notes are cut
        self.assertFalse([p for p in ps if "(Pausa.)" in p["text"] or "(Soa a campainha" in p["text"]])

    def test_a_turn_that_runs_on_takes_the_next_quartos_text_and_stage(self):
        notes = copy.deepcopy(br_live.notes_of(NOTES))
        # the third quarto (sequence 9) opens mid-speech: Paulo Paim's turn of
        # the second (sequence 8) runs on into it
        notes["quartos"][2]["etapa"] = "2"
        ps = br_live.passages(notes)
        second_q = str(notes["quartos"][1]["codigo"])
        runs_on = [p for p in ps if p["quarto"] == second_q and "2" in p["etapas"]]
        self.assertTrue(runs_on)
        self.assertEqual(runs_on[-1]["speaker"], "PAULO PAIM")
        self.assertIn("Janones", runs_on[-1]["text"])
        self.assertIn("NOT YET REVISED (etapa 2)", br_live.stage_note(runs_on[-1]["etapas"]))

    def test_stage_words(self):
        self.assertEqual(br_live.stage_note({"3"}), "etapa 3, the stage of finished notes")
        self.assertTrue(br_live.stage_note({"1", "3"}).startswith("NOT YET REVISED (etapa 1)"))

    def test_affiliation_without_a_bloc(self):
        self.assertEqual(br_live.affiliation("PL - SP. Pela ordem."), (None, "PL", "SP", ["Pela ordem"]))

    def test_sittings_and_meetings(self):
        self.assertEqual([c for c, _ in br_live.sittings(AGENDA)], ["593614"])
        # all three of 28 October's committee meetings were cancelled
        self.assertEqual(br_live.meetings(COMMITTEES), [])
        held = {"AgendaReuniao": {"reunioes": {"reuniao": {
            "codigo": "15001", "titulo": "10ª Reunião", "situacao": "Realizada",
            "secreta": "false", "colegiadoCriador": {"sigla": "CDH"}}}}}
        self.assertEqual(br_live.meetings(held), [("15001", "CDH: 10ª Reunião")])
        held["AgendaReuniao"]["reunioes"]["reuniao"]["secreta"] = "true"
        self.assertEqual(br_live.meetings(held), [])


class DayReadTests(unittest.TestCase):
    def test_day_read_gives_passages_on_our_ground_with_time_and_stage(self):
        client = FakeClient(replies())
        speeches, docs, gaps = cl.read_day("br", DAY, client, store=None, log=QUIET)
        self.assertEqual(gaps, [])
        self.assertEqual(docs, 1)
        self.assertEqual(client.throttles, {"legis.senado.leg.br": 2.5})
        self.assertTrue(speeches)
        for s in speeches:
            self.assertEqual(s["chamber"], "Senado")
            self.assertTrue(s["time"] and s["uf"] and s["party"])
            self.assertEqual(s["etapa"], "3")
            self.assertTrue(s["revised"])
            self.assertTrue(s["excerpt"].startswith("[" + s["time"] + ", etapa 3"))
            self.assertTrue(s["speech_id"].startswith("sf-593614#"))
            self.assertNotEqual(s["speaker"], "Davi Alcolumbre")     # the chair is never kept
        jayme = [s for s in speeches if s["speaker"] == "Jayme Campos"]
        self.assertTrue(jayme)
        self.assertEqual((jayme[0]["party"], jayme[0]["uf"], jayme[0]["time"]),
                         ("UNIÃO", "MT", "18:12"))
        self.assertEqual(len({s["speech_id"] for s in speeches}), len(speeches))

    def test_an_unrevised_passage_says_so(self):
        notes = copy.deepcopy(NOTES)
        for q in notes["notasTaquigraficas"]["quartos"]:
            q["etapa"] = "1"
        speeches, _, _ = cl.read_day("br", DAY, FakeClient(replies(notes)), store=None, log=QUIET)
        self.assertTrue(speeches)
        self.assertTrue(all(s["revised"] is False and "NOT YET REVISED" in s["excerpt"]
                            for s in speeches))

    def test_notes_not_out_yet_are_not_a_gap(self):
        speeches, docs, gaps = cl.read_day("br", DAY, FakeClient(replies(notes=None)),
                                           store=None, log=QUIET)
        self.assertEqual((speeches, docs, gaps), ([], 0, []))
        empty = {"notasTaquigraficas": {"quartos": []}}
        speeches, docs, gaps = cl.read_day("br", DAY, FakeClient(replies(notes=empty)),
                                           store=None, log=QUIET)
        self.assertEqual((speeches, docs, gaps), ([], 0, []))

    def test_a_server_fault_is_a_gap(self):
        r = replies(notes=FetchError("u", "br-live", "s", 1, "HTTP Error 500: Server Error"))
        _, _, gaps = cl.read_day("br", DAY, FakeClient(r), store=None, log=QUIET)
        self.assertEqual(len(gaps), 1)

    def test_a_day_without_sittings(self):
        client = FakeClient({})
        speeches, docs, gaps = cl.read_day("br", "2026-10-29", client, store=None, log=QUIET)
        self.assertEqual((speeches, docs, gaps), ([], 0, []))
        self.assertFalse([u for u in client.asked if "taquigrafia" in u])

    def test_brazil_qualifies_on_its_senate_for_the_previous_weekday(self):
        self.assertIn("br", cl.QUALIFYING)
        self.assertNotIn("br", cl.NOT_QUALIFYING)
        self.assertEqual(cl.OWN_READERS["br"], "src.br_live")
        self.assertEqual(cl.QUALIFYING["br"]["day"], "previous")
        self.assertIn("not yet measured", cl.QUALIFYING["br"]["delay"])
        self.assertEqual(cl.read_date("br", "2026-10-29"), DAY)

    def test_the_feed_record(self):
        read = cl.day_read("br", DAY, FakeClient(replies()), store=None, key=1, log=QUIET)
        rec = cl.feed_record("br", DAY, read, key=1)
        self.assertTrue(rec["published"])
        self.assertEqual(rec["key"]["debate_id"], "sf-593614")
        self.assertIn("138ª sessão deliberativa extraordinária", rec["key"]["title"])


if __name__ == "__main__":
    unittest.main()
