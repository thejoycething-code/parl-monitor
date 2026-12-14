"""Collectors taught earlier terms for the history backfill (23 October 2026:
Chris, "backfill everyone back to 2010"). No network: built zips and
scripted clients."""

import io
import json
import os
import sys
import unittest
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import fr_rollcalls as fr  # noqa: E402
import it_rollcalls as it  # noqa: E402


def zip_of(files):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for name, obj in files.items():
            z.writestr(name, json.dumps(obj))
    buf.seek(0)
    return zipfile.ZipFile(buf)


class FranceArchivedTests(unittest.TestCase):
    def test_urls_carry_the_numeral_for_archived_legislatures(self):
        self.assertTrue(fr.scrutins_url(15).endswith("/15/loi/scrutins/Scrutins_XV.json.zip"))
        self.assertTrue(fr.dossiers_url(14).endswith(
            "/14/loi/dossiers_legislatifs/Dossiers_Legislatifs_XIV.json.zip"))
        self.assertEqual(fr.scrutins_url(17), fr.SCRUTINS.format(17))

    def test_a_single_file_export_reads_as_records(self):
        s = zip_of({"Scrutins_XIV.json": {"scrutins": {"scrutin": [
            {"uid": "VTANR5L14V1", "numero": "1"}, {"uid": "VTANR5L14V2", "numero": "2"}]}}})
        recs = list(fr.members_of(s, "json/"))
        self.assertEqual([r["scrutin"]["numero"] for _, r in recs], ["1", "2"])
        d = zip_of({"Dossiers_Legislatifs_XIV.json": {"export": {
            "dossiersLegislatifs": {"dossier": {"dossierParlementaire": {"uid": "DL1"}}},
            "textesLegislatifs": {"document": [{"uid": "D1", "dossierRef": "DL1"}]}}}})
        self.assertEqual([r for _, r in fr.members_of(d, "json/dossierParlementaire/")],
                         [{"dossierParlementaire": {"uid": "DL1"}}])
        self.assertEqual([r["document"]["uid"] for _, r in fr.members_of(d, "json/document/")],
                         ["D1"])

    def test_record_per_file_zips_are_unchanged(self):
        z = zip_of({"json/VTANR5L15V1.json": {"scrutin": {"numero": "1"}},
                    "json/acteur/PA1.json": {"acteur": {}}})
        self.assertEqual(len(list(fr.members_of(z, "json/acteur/"))), 1)
        self.assertEqual(len(list(fr.members_of(z, "json/"))), 2)


class ItalyCameraTests(unittest.TestCase):
    def test_a_past_legislatures_months_stop_at_its_end(self):
        asked = []

        def fake_sparql(client, query, slug, endpoint=None):
            asked.append(slug)
            return []

        orig = it.sparql
        it.sparql = fake_sparql
        try:
            seen, gaps = it.camera_sparql_list(None, None, "2026-10-23", 17, None)
        finally:
            it.sparql = orig
        self.assertEqual((seen, gaps), ([], 0))
        self.assertEqual(asked[0], "camera-sparql-votes-17-20130315")
        self.assertEqual(asked[-1], "camera-sparql-votes-17-20180301")
        self.assertEqual(len(asked), 61)


class PeriodEnvTests(unittest.TestCase):
    def test_a_periods_env_reaches_its_collector_only(self):
        import sqlite3
        from src import history_backfill as hb, history_plans
        plan = history_plans.all_plans()[("it", "votes")]
        envs = []

        def runner(argv, env, timeout, log=print):
            envs.append((argv[argv.index("--legislature") + 1],
                         [a for a in argv if a.endswith(".py")][0].rsplit("/", 1)[-1],
                         "--no-camera" in argv, env.get("IT_CAMERA_SOURCE")))
            return 0, "ok\n"
        hb.run(sqlite3.connect(":memory:"), plan, runner=runner, log=lambda *a: None,
               force_hours=True)
        self.assertEqual(envs, [("18", "it_senato_dump.py", False, None), ("18", "it_rollcalls.py", False, None),
                                ("17", "it_senato_dump.py", False, None),
                                ("17", "it_stenografici.py", False, None),
                                ("16", "it_senato_dump.py", False, None),
                                ("16", "it_stenografici.py", False, None)])


if __name__ == "__main__":
    unittest.main()
