"""Chambers James Bot fetches itself when a speech is asked for by name (4 December 2026):
Mexico (src/mx_canal.py), the Sejm (src/pl_sejm_video.py) and the Eerste Kamer
(src/nl_ek_video.py), with their requests in words (src/file_clips). Shapes as read live
that day; no network."""

import datetime
import gzip
import json
import os
import sqlite3
import sys
import tempfile
import types
import unittest

from src import file_clips as fc
from src import mx_canal as mxc
from src import nl_ek_video as ek
from src import pl_sejm_video as sv

VIDEOS = [
    {"id": 3727, "title": "19/11/2026 Sesión Ordinaria de la H. Cámara de Diputados.", "duration": "03:10:28:28",
     "customCreatedAt": "2026-11-19", "allowDownload": True},
    {"id": 3726, "title": "19/11/2026 Reunión de la Comisión de Salud", "duration": "05:00:00:00",
     "customCreatedAt": "2026-11-19", "allowDownload": True},
    {"id": 3831, "title": "02-12-2026 Sesión Ordinaria del Senado de la República.", "duration": "03:59:37:37",
     "customCreatedAt": "2026-12-02", "allowDownload": True}]
TRANSCRIPTS = {"date": "2026-11-19", "proceedingNum": 69, "statements": [
    {"num": 219, "name": "Marszałek", "startDateTime": "2026-11-19T18:21:50", "endDateTime": "2026-11-19T18:22:15"},
    {"num": 220, "memberID": 240, "name": "Łukasz Mejza", "startDateTime": "2026-11-19T18:22:16",
     "endDateTime": "2026-11-19T18:24:35"}]}
SEJM_VIDEOS = [
    {"type": "komisja", "startDateTime": "2026-11-19T10:00:00", "endDateTime": "2026-11-19T12:00:00",
     "videoLink": "https://sejm.c.blueonline.tv/stream/ENC09/X/playlist.m3u8?start=1&stop=2"},
    {"type": "posiedzenie", "startDateTime": "2026-11-19T09:00:00", "endDateTime": "2026-11-19T18:34:20",
     "videoLink": "https://sejm.c.blueonline.tv/stream/ENC01/FCA7/playlist.m3u8?start=1795075200000&stop=1795109660000",
     "playerLink": "https://sejm.gov.pl/Sejm10.nsf/transmisje_arch.xsp?unid=FCA7"}]
EK_PAGE = ('<html><title>Plenair Oplaat bij behandeling Verkiezing Kamervoorzitter - Eerste Kamer der Staten-Generaal'
           '</title><a href="/debat_gemist_video?vergaderingid=vmnj&#38;guid=1a08&#38;sprkguid=06b1">Bekijk</a>'
           '<a href="/debat_gemist_video?vergaderingid=vmnj&#38;guid=1a08&#38;sprkguid=06b1&#38;autostart=1">x</a>')
EK_VIDEO = ('<script>file: "https://debatgemistaccount.blob.core.windows.net/eerstekamer/Vergaderingen/vmnj/1a08/'
            '06b1.mp4"</script>')


def get(url, timeout=60):
    if url.endswith("/api/videos"):
        return json.dumps(VIDEOS).encode()
    if "/proceedings/69/2026-11-19/transcripts" in url:
        return json.dumps(TRANSCRIPTS).encode()
    if "/videos/2026-11-19" in url:
        return json.dumps(SEJM_VIDEOS).encode()
    if url == "https://www.eerstekamer.nl/plenair/20251007/oplaat":
        return EK_PAGE.encode()
    if url.startswith("https://www.eerstekamer.nl/debat_gemist_video?vergaderingid=vmnj&guid=1a08&sprkguid=06b1"):
        return EK_VIDEO.encode()
    if "eerstekamer.nl/plenair/" in url:
        return None                                         # 404
    raise AssertionError(url)


def store():
    conn = sqlite3.connect(":memory:")
    conn.executescript("""
        CREATE TABLE mx_speeches (speech_id, doc_id, date, speaker, party, role, text, url);
        INSERT INTO mx_speeches VALUES ('cronica/ve19nov2026.html#121', 'cronica/ve19nov2026.html', date('now', '-15 days'),
            'Laura Hernández García', 'MC', 'member', 'Con la venia de la Presidencia. Este día conmemoramos 116 años.',
            'https://cronica.diputados.gob.mx/Ve19nov2026.html');
        CREATE TABLE pl_members (mp_key, name, club, district, active);
        INSERT INTO pl_members VALUES ('10/240', 'Łukasz Mejza', 'niez.', 'Zielona Góra (8)', 1);
        CREATE TABLE pl_speeches (speech_id, doc_id, date, text, person_id);
        INSERT INTO pl_speeches VALUES ('69/2026-11-19#220', '69/2026-11-19', '2026-11-19',
            'Szanowny Panie Marszałku! Wysoka Izbo!', '10/240');
    """)
    return conn


class Mexico(unittest.TestCase):
    def test_durations_and_the_plenary_not_a_committee(self):
        self.assertEqual(mxc.seconds("03:10:28:28"), 11428.0)
        got = mxc.session(datetime.date(2026, 11, 19), get)
        self.assertEqual((got["id"], got["duration"]), (3727, 11428.0))
        self.assertEqual(mxc.session(datetime.date(2026, 12, 2), get, chamber="Senado")["id"], 3831)
        self.assertIsNone(mxc.session(datetime.date(2026, 12, 2), get))         # no Diputados session that day

    def test_a_turns_place_in_the_record(self):
        raw = tempfile.mkdtemp()
        os.makedirs(os.path.join(raw, "2026-11-21"))
        with open(os.path.join(raw, "2026-11-21", "mx-chamber_doc-2026-11-19.json.gz"), "wb") as fh:
            fh.write(gzip.compress("<html>record</html>".encode("latin-1")))
        turns = [{"n": 1, "text": "x" * 100}, {"n": 2, "text": "y" * 300},
                 {"n": 3, "text": "Con la venia de la Presidencia. Este día conmemoramos 116 años."},
                 {"n": 4, "text": "z" * 100}]
        fake = types.ModuleType("tools.mx_chamber")
        fake.speeches = lambda page: turns
        saved = sys.modules.get("tools.mx_chamber")
        sys.modules["tools.mx_chamber"] = fake
        try:
            import tools
            had = getattr(tools, "mx_chamber", None)
            tools.mx_chamber = fake
            got = mxc.place(datetime.date(2026, 11, 19), 3, "Con la venia de la Presidencia. Este día", raw=raw)
            self.assertAlmostEqual(got, 400 / (500 + len(turns[2]["text"])))
            self.assertIsNone(mxc.place(datetime.date(2026, 11, 19), 3, "Otra cosa", raw=raw))
        finally:
            if saved is not None:
                sys.modules["tools.mx_chamber"] = saved
                tools.mx_chamber = had
            else:
                sys.modules.pop("tools.mx_chamber", None)

    def test_a_deputy_by_name_and_day(self):
        day = (datetime.date.today() - datetime.timedelta(days=15))
        req = fc.mx_floor({"text": "clip Laura Hernández García on %s, Mexico" % day.isoformat()}, store(),
                          today=datetime.date.today(), get=lambda u: json.dumps(
                              [dict(VIDEOS[0], customCreatedAt=day.isoformat())]).encode(),
                          place=lambda d, n, t: 0.5, src={"mx": {"credit": "Fuente: Canal del Congreso",
                                                                  "crop": False, "language": "es"}})
        self.assertEqual((req["kind"], req["video_id"], req["estimate"]), ("mx-canal", 3727, 5714.0))
        self.assertTrue(req["must_find"])
        self.assertFalse(req["settings"]["crop"])
        self.assertEqual(req["member"]["house"], "Cámara de Diputados")

    def test_not_about_mexico_is_not_ours(self):
        self.assertIsNone(fc.mx_floor({"text": "clip Kemi Badenoch at PMQs"}, store()))


class Sejm(unittest.TestCase):
    def test_a_statement_to_the_second_in_warsaw_time(self):
        st = sv.statement(69, datetime.date(2026, 11, 19), 220, get)
        self.assertEqual(st["start"].isoformat(), "2026-11-19T18:22:16+01:00")
        link, player = sv.transmission(datetime.date(2026, 11, 19), st["start"], get)
        self.assertEqual(link, "https://sejm.c.blueonline.tv/stream/ENC01/FCA7/playlist.m3u8")
        self.assertEqual(sv.window_url(link, st["start"], st["end"]),
                         link + "?start=1795108928000&stop=1795109083000")

    def test_an_mp_by_name_and_day(self):
        req = fc.pl_floor({"text": "clip Łukasz Mejza on 19 November, Sejm"}, store(),
                          today=datetime.date(2026, 12, 4), get=get, src={"pl": {"language": "pl"}})
        self.assertEqual(req["kind"], "pl-sejm")
        self.assertIn("start=1795108928000&stop=1795109083000", req["hls"])
        self.assertEqual(req["end_s"], 139 + 2 * sv.MARGIN)
        self.assertIn("18:22:16 to 18:24:35", req["found"])

    def test_a_statement_handed_in_in_writing_has_no_video(self):
        conn = store()
        conn.execute("INSERT INTO pl_speeches VALUES ('69/2026-11-19#221', '69/2026-11-19', '2026-11-19', ?, '10/240')",
                     ("x" * 500,))                                       # longer, so tried first
        written = dict(TRANSCRIPTS, statements=TRANSCRIPTS["statements"] + [
            {"num": 221, "memberID": 240, "name": "Łukasz Mejza", "unspoken": True}])
        def get2(url, timeout=60):
            return json.dumps(written).encode() if "/transcripts" in url else get(url)
        req = fc.pl_floor({"text": "clip Łukasz Mejza on 19 November, Sejm"}, conn,
                          today=datetime.date(2026, 12, 4), get=get2, src={"pl": {}})
        self.assertIn("start=1795108928000", req["hls"])                 # the spoken one, #220
        conn.execute("DELETE FROM pl_speeches WHERE speech_id LIKE '%#220'")
        with self.assertRaisesRegex(ValueError, "in writing, not spoken"):
            fc.pl_floor({"text": "clip Łukasz Mejza on 19 November, Sejm"}, conn,
                        today=datetime.date(2026, 12, 4), get=get2, src={"pl": {}})


class EersteKamer(unittest.TestCase):
    def test_page_names(self):
        self.assertEqual(ek.slug("De Bruijn-Wezeman"), "de_bruijn_wezeman")
        self.assertEqual(ek.candidates("Theo Oplaat"), ["theo_oplaat", "oplaat"])
        self.assertEqual(fc._asked_name("<@U0> clip Theo Oplaat on 7 October 2025, Eerste Kamer"), "Theo Oplaat")

    def test_a_year_written_out_is_kept(self):
        from src import clip_describe as cd
        today = datetime.date(2026, 12, 4)
        self.assertEqual(cd.when("clip Oplaat on 7 October 2025", today)[0], datetime.date(2025, 10, 7))
        self.assertEqual(cd.when("clip Oplaat on October 7, 2025", today)[0], datetime.date(2025, 10, 7))
        self.assertEqual(cd.when("clip Oplaat on 7 October", today)[0], datetime.date(2026, 10, 7))
        self.assertEqual(cd.when("clip Oplaat on 7 December", today)[0], datetime.date(2025, 12, 7))

    def test_a_speech_page_to_its_own_mp4(self):
        got = ek.speeches(datetime.date(2025, 10, 7), "Theo Oplaat", get)
        self.assertEqual(len(got), 1)
        self.assertTrue(got[0]["mp4"].endswith("/vmnj/1a08/06b1.mp4"))
        self.assertEqual(got[0]["title"], "Plenair Oplaat bij behandeling Verkiezing Kamervoorzitter")

    def test_a_senator_by_name_and_day(self):
        req = fc.nl_ek_floor({"text": "clip Theo Oplaat on 7 October, Eerste Kamer"}, None,
                             today=datetime.date(2025, 12, 1), get=get,
                             src={"nl-ek": {"credit": "Video: Eerste Kamer der Staten-Generaal", "language": "nl"}})
        self.assertEqual((req["kind"], req["date"]), ("nl-ek", "2025-10-07"))
        self.assertEqual(req["link"], "https://www.eerstekamer.nl/plenair/20251007/oplaat")
        self.assertEqual(req["settings"]["language"], "nl")


class Dispatch(unittest.TestCase):
    def test_every_fetched_chamber_has_a_cutter(self):
        import tools.live_clip as lc
        self.assertEqual(sorted(lc.FETCHED), ["be-chamber", "ca-parlvu", "consilium", "ebs", "es-cantabria", "es-congreso", "es-regional", "es-youtube", "flchannel", "fr-an-com", "isilive", "it-camera", "it-senato", "mi-senate", "mx-canal", "nds-plenartv", "nl-dd", "nl-ek",
                                              "pl-sejm", "recapp", "sp-tv", "tvw", "un-webtv", "us-ca-floor", "us-house", "utleg"])
        # the Senedd (wls_floor), the Michigan Senate (mi_floor, without its US route), South Carolina (us_sc_floor) and the off-YouTube US states (us_state_floor) only ever
        # answer in words
        self.assertEqual(fc.FETCHERS, ("es_link_floor", "council_floor", "sct_floor", "wls_floor", "us_floor", "ca_floor", "mx_sen_floor", "mx_floor", "pl_floor",
                                       "nl_ek_floor", "nl_dd_floor", "es_floor", "es_cb_floor", "es_reg_floor", "be_floor", "us_ca_floor", "wa_floor", "ut_floor", "fl_floor", "oh_floor", "mi_floor", "us_sc_floor", "recapp_floor", "nds_floor", "isilive_floor", "qc_com_floor", "us_la_floor", "tas_floor", "us_heard_floor", "pt_floor", "fr_an_com_floor", "fr_sen_floor", "regional_floor", "it_floor", "it_sen_floor", "hu_floor", "un_floor", "ebs_floor", "us_state_floor",
                                       "es_yt_floor"))

    def test_the_file_route_chambers(self):
        src = fc.sources()
        for cc in ("gb-sct", "gb-wls", "de"):
            self.assertEqual(src[cc]["status"], "manual")
            self.assertFalse(fc.settings(cc, src[cc])["logo"])
        self.assertEqual(fc.settings("gb-sct", src["gb-sct"])["edits"], "trim-only")
        self.assertEqual(fc.settings("gb-wls", src["gb-wls"])["language"], ["cy", "en"])   # Welsh or English
        self.assertEqual(fc.named_country("clip Stephen Kerr at Holyrood"), "gb-sct")
        self.assertEqual(fc.named_country("clip it, Senedd"), "gb-wls")
        self.assertEqual(fc.named_country("Bundestag speech"), "de")


if __name__ == "__main__":
    unittest.main()
