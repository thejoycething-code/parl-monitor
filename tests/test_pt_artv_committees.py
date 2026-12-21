"""The Assembleia da República's committees by name and day, from ARTV, heard on the Mini (src/pt_artv_committees.py),
against ARTV's list of 10 December 2026."""

import datetime
import os
import shutil
import tempfile
import unittest
from unittest import mock

from src import file_clips as fc
from src import heard
from src import pt_artv_committees as ptc
from src import us_floor_video as uv

HERE = os.path.join(os.path.dirname(__file__), "fixtures", "pt_artv_committees")
DAY = datetime.date(2026, 12, 10)
SAUDE = ("https://playout175.livextend.cloud/vodstd/_definst_/out_final/sd720x576/17-09-cs/"
         "2026_12_10_14_53_02_s1_17-09-cs.mp4/playlist.m3u8")


def get(url, data=None):
    assert url == ptc.API + "/videos" and data["category_id"] == 3, (url, data)
    if (data["day"], data["month"], data["year"]) == (10, 12, 2026):
        with open(os.path.join(HERE, "videos-2026-12-10.json"), encoding="utf-8") as fh:
            return fh.read()
    return '{"videos": [], "total": 0}'


def said(text, at, step=0.4):
    return [(at + i * step, w) for i, w in enumerate(text.split())]


WORDS = (said("Obrigado. Tem a palavra a Sra. Deputada Joana Mortágua. " + "Muito obrigada, Sr. Presidente, a dádiva de sangue " * 40, 700)
         + said("Tem a palavra o Sr. Deputado Pedro Silva. " + "Obrigado " * 30, 860))


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        patcher = mock.patch.object(ptc, "RAW", self.tmp)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.addCleanup(shutil.rmtree, self.tmp, True)


class Artv(Base):
    def test_the_committee_named(self):
        self.assertEqual([(SAUDE, None, "Comissão de Saúde: Audiência da Federação das Associações de Dadores de Sangue")],
                         ptc.sitting("pt-com", DAY, get=get, text="at the Portuguese health committee"))

    def test_no_committee_named_lists_the_days(self):
        with self.assertRaises(uv.Told) as e:
            ptc.sitting("pt-com", DAY, get=get, text="at the Portuguese committee")
        self.assertIn("Comissão de Saúde", str(e.exception))

    def test_keyed_by_the_recording(self):
        self.assertEqual("pt-com-2026_12_10_14_53_02_s1_17-09-cs", ptc.key_of("pt-com", SAUDE))


class Request(Base):
    def ask(self, text, words=WORDS, **kw):
        return fc.us_heard_floor({"text": text}, None, today=datetime.date(2026, 12, 20), src={}, get=get,
                                 heard_words=lambda _k: words, **kw)

    def test_a_turn_by_the_chairs_handover(self):
        req = self.ask("clip Joana Mortágua at the Portuguese parliament health committee on 10 December")
        self.assertEqual(("pt-com", "isilive", SAUDE), (req["country"], req["kind"], req["source"]["mp4"]))
        self.assertTrue(700 < req["from_s"] < 706, req["from_s"])
        self.assertIn("check it", req["found"])

    def test_the_plenary_route_steps_aside(self):
        self.assertIsNone(fc.pt_floor({"text": "clip Joana Mortágua at the Portuguese parliament health committee on 10 December"}, None))

    def test_unheard_is_queued(self):
        asked = []
        with self.assertRaises(heard.Queued):
            self.ask("clip Joana Mortágua at the Portuguese parliament health committee on 10 December", words=None,
                     ask=lambda k, *a, **kw: asked.append(k) or (_ for _ in ()).throw(heard.Queued("q")))
        self.assertEqual(["pt-com-2026_12_10_14_53_02_s1_17-09-cs"], asked)


class Handover(unittest.TestCase):
    def test_the_committee_chairs_handover(self):
        ws = said("Muito obrigada, Sra. Deputada. Passava de imediato ao Partido de Chega com a Sra. Deputada Cláudia "
                  "Estevam, por favor. Muito obrigada, Sra. Deputada Coordenadora.", 0)
        hits = [i for i in range(len(ws)) if ptc.mark_deputado(ws, i)]
        self.assertEqual([14], hits, [ws[i] for i in hits])

    def test_a_turn_after_it(self):
        words = (said("Partido Social Democrata com a Sra. Deputada Sofia Machado Fernandes. Obrigada Presidente. "
                      + "A dádiva de sangue " * 40, 683)
                 + said("Muito obrigada, Sra. Deputada. Passava ao Partido de Chega com a Sra. Deputada Cláudia Estevam, por favor. "
                        + "Obrigada " * 20, 1000))
        from src import es_youtube as yt
        got = yt.turns_en(words, "Sofia Machado Fernandes", marker=ptc.mark_deputado)
        self.assertTrue(got and 683 < got[0][0] < 690 and 1000 < got[0][1] < 1010, got)

    def test_a_speakers_own_words_are_no_handover(self):
        ws = said("todos enquanto sociedade, para passar a palavra do quanto o voluntariado", 0)
        self.assertEqual([], [i for i in range(len(ws)) if ptc.mark_deputado(ws, i)])
