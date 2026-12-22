"""Brazil's committees from the Chamber's and TV Senado's own YouTube channels (src/es_youtube.py COMMITTEE_OF,
21 December 2026): a request naming a committee reads that day's committee streams, not the plenary."""

import datetime
import re
import unittest

from src import es_youtube as yt
from src import file_clips as fc

LISTED = [("plen", "Sessão Deliberativa do Plenário – 16/12/26"),
          ("agri", "Comissão de Agricultura avalia indicações de emendas RP-8 – 16/12/26"),
          ("dh", "Comissão de Direitos Humanos analisa projetos de lei – 16/12/26"),
          ("old", "Comissão de Educação debate o PNE – 15/12/26")]


def said(text, at, step=0.4):
    return [(at + i * step, w) for i, w in enumerate(text.split())]


class Brazil(unittest.TestCase):
    def test_committee_named(self):
        self.assertEqual("br-senado-com", yt.committee_of("br-senado", "clip Damares Alves at the Senado Federal human rights committee"))
        self.assertEqual("br-com", yt.committee_of("br", "clip X na Comissão de Educação da Câmara, 15/12"))
        self.assertIsNone(yt.committee_of("br", "clip X in the Brazilian Chamber of Deputies on 16 December"))

    def test_the_days_committee_streams_only(self):
        com = [v for v in LISTED if re.search(yt.SITTING["br-senado-com"], v[1], re.I)]
        self.assertEqual(["agri", "dh"], [i for i, _t in yt.on_day(com, datetime.date(2026, 12, 16), "br-senado-com")])

    def test_the_committee_named_comes_first(self):
        turns = [{"title": LISTED[1][1], "at": 0}, {"title": LISTED[2][1], "at": 1}]
        self.assertEqual(1, yt.committee_first(turns, "clip Damares Alves at the Brazilian Senate human rights committee")[0]["at"])
        self.assertEqual(0, yt.committee_first(turns, "clip Damares Alves at the Brazilian Senate agriculture committee")[0]["at"])

    def test_a_turn_from_the_captions(self):
        words = said("Obrigado. Concedo a palavra à senadora Damares Alves. " + "Senhor presidente, os direitos " * 60, 400)
        got = yt.speeches("br-senado-com", datetime.date(2026, 12, 16), "Damares Alves", list_fn=lambda _c: LISTED,
                          captions_fn=lambda v, *a, **k: words if v == "dh" else [],
                          facts_fn=lambda v, lang=None: (datetime.date(2026, 12, 16), 3600.0))
        self.assertEqual("dh", got[0]["video"])
        self.assertTrue(400 < got[0]["at"] < 410, got[0]["at"])

    def test_the_request_goes_to_the_committee_route(self):
        seen = []

        def find(cc, day, name, **kw):
            seen.append(cc)
            return [{"video": "dh", "title": LISTED[2][1], "at": 400.0, "end": 520.0}]
        fc.es_yt_floor({"text": "clip Damares Alves at the Senado Federal human rights committee on 16 December"},
                       None, today=datetime.date(2026, 12, 20), speeches=find)
        self.assertEqual(["br-senado-com"], seen)

    def test_the_plenary_is_unchanged(self):
        self.assertTrue(re.search(yt.SITTING["br-senado"], LISTED[0][1], re.I))
        self.assertTrue(callable(yt._base))

    def test_the_rapporteur_named_after_his_role(self):
        from src import latam_turns as lt
        words = said("decorrente de estupro. Passo a palavra ao relator, senador Magno Malta. >> Vossa senhora, presidente, "
                     + "o projeto " * 60 + "Concedo a palavra ao senador Girão para a leitura do relatório.", 1240)
        got, _alike = lt.turns(words, "Magno Malta")
        self.assertTrue(got and 1240 < got[0][0] < 1250, got)

    def test_a_rank_before_the_name(self):
        from src import latam_turns as lt
        words = said("deputada Socorro Pimentel, eu passo a palavra ao relator, deputado Coronel Alberto Feitosa. >> Senhor "
                     "presidente, " + "o parecer " * 60 + "Devolvo a palavra ao presidente da comissão.", 600)
        for asked in ("Alberto Feitosa", "Coronel Alberto Feitosa"):
            got, _alike = lt.turns(words, asked)
            self.assertTrue(got and 605 < got[0][0] < 615, (asked, got))
            self.assertLess(got[0][1], 600 + 0.4 * 140, got)     # to "Devolvo a palavra ao presidente"

    def test_a_word_like_the_name_is_not_the_name_again(self):
        from src import es_youtube as yt
        text = ("De imediato, nós ouviremos a palavra do senhor deputado Marcos Vinícius, primeiro signatário desta "
                "frente. >> Obrigado, Giovan. " + "a todos aqui presentes " * 60 + "damos início aqui hoje. Passo a "
                "palavra paraos meus colegas deputados também para que façam seus registros iniciais " + "x " * 40)
        words = [(220 + i * 1.0, w) for i, w in enumerate(text.split())]
        (a, b), = yt.turns_en(words, "Marcos Vinícius", marker=yt.mark_palavra)
        self.assertTrue(230 < a < 240 and 480 < b < 490, (a, b))
