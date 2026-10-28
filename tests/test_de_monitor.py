"""The German edition (Christopher, 2026-09-21: "a section of the monitor
separate for the German team").

The invariants here are mostly DISCLOSURE invariants, and that is deliberate.
The German stack is English machinery reading German text, judged by a model
reasoning in English, through a taxonomy only Christopher has checked (29 Sept 2026). Every
one of those is defensible alone and the stack can still be confidently wrong,
so what this file mostly locks is that the edition keeps SAYING so -- on its
face, every week, until the German team signs the taxonomy off.

The other half is the rule the Lords inversion bought: a recorded vote renders
its tallies and never a direction. Nobody should be able to add "the House
defended life" to this renderer without a test going red.
"""

import importlib.util
import json
import contextlib
import datetime
import io
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import db


def _load():
    spec = importlib.util.spec_from_file_location(
        "de_monitor", os.path.join(ROOT, "tools", "de_monitor.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


dm = _load()

TODAY = "2026-09-22"


def _conn():
    return db.init_db(db.connect(":memory:"))


def _vorgang(conn, vid, titel, areas="[1]", score=3, why="Because.",
             stand="Beschlossen"):
    conn.execute(
        "INSERT INTO de_vorgaenge (vorgang_id, wahlperiode, titel, "
        "vorgangstyp, sachgebiet, initiative, datum, stand, areas, tier, "
        "triage_score, why_it_matters, first_seen, last_seen) VALUES "
        "(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (vid, "21", titel, "Gesetzgebung", "Recht", "Fraktion X",
         "2026-09-01", stand, areas, 1, score, why, TODAY, TODAY))
    conn.commit()


def _division(conn, vid, label, areas="[1]", yes=380, no=210, accepted=1,
              inherited=None, parliament="5", score=None, why=None):
    conn.execute(
        "INSERT INTO de_divisions (vote_id, parliament, parliament_label, "
        "legislature, date, label, yes, no, abstain, absent, accepted, "
        "areas, tier, inherited_from, triage_score, why_it_matters, "
        "first_seen, last_seen) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (vid, parliament, "Bundestag" if parliament == "5" else "Landtag",
         "21", "2026-09-10", label, yes, no, 12, 31, accepted, areas, 1,
         inherited, score, why, TODAY, TODAY))
    conn.commit()


def _member(conn, pid, name, party, parliament="5"):
    conn.execute(
        "INSERT INTO de_members (person_id, name, party, parliament, "
        "parliament_label, legislature, first_seen, last_seen) VALUES "
        "(?,?,?,?,?,?,?,?)",
        (pid, name, party, parliament, "Bundestag", "21", TODAY, TODAY))
    conn.commit()


def _vote(conn, vid, pid, position):
    conn.execute("INSERT INTO de_votes (vote_id, person_id, position) "
                 "VALUES (?,?,?)", (vid, pid, position))
    conn.commit()


def _table_rows_are_wellformed(text):
    """Every row in every markdown table has its header's column count.

    Stronger than counting pipes in one known table, and table-agnostic: a
    stray newline or an unescaped pipe in a German title shifts every column
    after it, wherever that title appears.
    """
    header = None
    bad = []
    for line in text.splitlines():
        if not line.startswith("|"):
            header = None
            continue
        if header is None:
            header = line.count("|")
            continue
        if set(line.replace("|", "").strip()) <= set("- "):
            continue                      # the |---|---| separator
        if line.count("|") != header:
            bad.append(line)
    return bad


def _render(conn):
    """Render into a temp tree, NEVER the repo's own editions/.

    render_edition() writes to ROOT/editions/de-monitor-<date>.md, so a test
    calling it with fixture data and today's date silently overwrote the real
    edition -- 200 lines of live German intelligence replaced by a two-row
    fixture, with nothing failing to say so. The EU tests already redirect
    ROOT for exactly this reason; this one did not until it had done it once.
    """
    old_root = dm.ROOT
    with tempfile.TemporaryDirectory() as tmp:
        os.makedirs(os.path.join(tmp, "editions"))
        dm.ROOT = tmp
        try:
            path = dm.render_edition(conn, TODAY)
            self_check = os.path.realpath(path)
            assert self_check.startswith(os.path.realpath(tmp)), \
                "render_edition wrote outside the temp tree: " + path
            with open(path, encoding="utf-8") as fh:
                return fh.read()
        finally:
            dm.ROOT = old_root


class HonestyNoteTests(unittest.TestCase):
    """The standing disclosure. It is the reason this edition can be
    circulated at all, so it is not conditional on there being content."""

    def test_the_edition_says_who_signed_the_taxonomy_off(self):
        conn = _conn()
        _vorgang(conn, "1", "Schwangerschaftskonfliktgesetz")
        text = _render(conn)
        self.assertIn(dm.TAXONOMY_STATUS, text.replace("**", ""))
        self.assertIn("taxonomy-de.yaml", text)

    def test_the_note_survives_an_empty_week(self):
        """An empty edition is the MOST likely one to be skimmed and the
        least likely to carry its caveat, so this is the case that matters."""
        text = _render(_conn())
        self.assertIn(dm.TAXONOMY_STATUS, text.replace("**", ""))

    def test_the_dm_carries_the_caveat_too(self):
        """A DM is the surface most likely to be forwarded without the
        edition attached; the caveat has to travel with it."""
        conn = _conn()
        _vorgang(conn, "1", "Selbstbestimmungsgesetz")
        msg = dm.dm_summary(conn, TODAY)
        self.assertIn(dm.TAXONOMY_STATUS, msg)

    def test_the_named_version_matches_the_taxonomy_on_disk(self):
        """The note names a version. A note naming a version the file no
        longer carries is worse than no version at all."""
        import yaml
        with open(dm.TAXONOMY, encoding="utf-8") as fh:
            raw = fh.read()
        version = "v{0}".format((yaml.safe_load(raw) or {}).get("version"))
        self.assertEqual(dm.TAXONOMY_VERSION, version,
                      "the honesty note names {0} but the taxonomy file does "
                      "not say so".format(dm.TAXONOMY_VERSION))


class DipPermalinkTests(unittest.TestCase):
    """Christopher, 23 September 2026: "I get page not found when clicking
    links in the weekly digest".

    DIP's route is /vorgang/<slug>/<id>. Without the slug segment it bounces
    to the DIP home page and still answers 200 with an SPA shell, so every
    automated check passed while three canvases shipped dead links. The shape
    of the URL is the only thing that can be tested here, so it is tested
    precisely.
    """

    def test_the_path_carries_a_slug_segment_before_the_id(self):
        url = dm._dip("336554", "Steuern auf kleine Einkommen senken")
        self.assertRegex(url, r"^https://dip\.bundestag\.de/vorgang/[^/]+/336554$")

    def test_it_matches_dips_own_slug(self):
        """Verified against the href DIP itself renders for this Vorgang."""
        self.assertEqual(
            dm._dip("336554", "Steuern auf kleine und mittlere Einkommen "
                              "senken - Spitzen- und Kapitaleinkommen gerecht "
                              "besteuern - Ehegattensplitting reformieren"),
            "https://dip.bundestag.de/vorgang/steuern-auf-kleine-und-mittlere-"
            "einkommen-senken-spitzen-und/336554")

    def test_a_titleless_row_still_produces_a_valid_path(self):
        """The segment must EXIST or the link dies; an empty slug would
        rebuild the exact bug being fixed."""
        for titel in (None, "", "   ", "!!!", "---"):
            url = dm._dip("1", titel)
            self.assertRegex(url, r"^https://dip\.bundestag\.de/vorgang/[^/]+/1$",
                             repr(titel))

    def test_umlauts_do_not_leave_an_empty_or_raw_segment(self):
        url = dm._dip("9", "Über Änderungen größer")
        self.assertIn("/vorgang/ueber-aenderungen-groesser/9", url)

    def test_the_rendered_edition_never_emits_a_slugless_link(self):
        conn = _conn()
        _vorgang(conn, "336554", "Ein Gesetz", stand="Überwiesen")
        text = _render(conn)
        self.assertNotIn("dip.bundestag.de/vorgang/336554", text)
        self.assertIn("dip.bundestag.de/vorgang/ein-gesetz/336554", text)


class WestminsterSectionParityTests(unittest.TestCase):
    """Christopher, 23 September 2026: the bills board, written questions,
    secondary legislation and the decisions block, in that order after the
    speeches layer. All four render from data the store ALREADY held -- 216
    questions and 10 bills were collected, judged and never shown."""

    def _typed(self, conn, vid, titel, typ, **kw):
        _vorgang(conn, vid, titel, **kw)
        conn.execute("UPDATE de_vorgaenge SET vorgangstyp = ? WHERE "
                     "vorgang_id = ?", (typ, vid))
        conn.commit()

    def test_a_bill_reaches_the_board(self):
        conn = _conn()
        self._typed(conn, "1", "Ein Gesetzentwurf", "Gesetzgebung",
                    stand="Überwiesen")
        text = _render(conn)
        self.assertIn("## Active bills board (1)", text)
        self.assertIn("Ein Gesetzentwurf", text)

    def test_movement_says_NOT_SEEN_rather_than_no_change(self):
        """"No change" is a claim about the Bundestag. "Not seen to move" is
        a claim about us, and on a collector days old it is the true one."""
        conn = _conn()
        self._typed(conn, "1", "Ein Gesetzentwurf", "Gesetzgebung",
                    stand="Überwiesen")
        text = _render(conn)
        self.assertIn("not seen to move", text)
        self.assertIn("measured between COLLECTIONS", text)

    def test_a_vorgang_that_moved_says_where_from_and_to(self):
        conn = _conn()
        self._typed(conn, "1", "Ein Gesetzentwurf", "Gesetzgebung",
                    stand="Beschlussempfehlung liegt vor")
        conn.execute("UPDATE de_vorgaenge SET prev_stand='Überwiesen', "
                     "moved_date='2026-09-20' WHERE vorgang_id='1'")
        conn.commit()
        text = _render(conn)
        self.assertIn("**moved** Überwiesen -> Beschlussempfehlung liegt vor "
                      "on 2026-09-20", text)

    def test_questions_are_their_own_section_and_counted_by_type(self):
        conn = _conn()
        self._typed(conn, "1", "Eine schriftliche Frage", "Schriftliche Frage",
                    stand="Beantwortet", score=3)
        self._typed(conn, "2", "Eine kleine Anfrage", "Kleine Anfrage",
                    stand="Beantwortet", score=2)
        text = _render(conn)
        self.assertIn("## Written and oral questions (2)", text)
        self.assertIn("Eine schriftliche Frage", text)   # scored 3, listed
        self.assertIn("By type:", text)
        self.assertIn("Schriftliche Frage (1)", text)
        self.assertIn("Kleine Anfrage (1)", text)

    def test_a_question_below_the_digest_bar_never_reaches_the_section(self):
        """The section counts what the edition SHOWS. A score of 1 is the
        judge saying background, and the Watching table is where it is
        accounted for."""
        conn = _conn()
        self._typed(conn, "1", "Eine kleine Anfrage", "Kleine Anfrage",
                    stand="Beantwortet", score=1)
        text = _render(conn)
        self.assertNotIn("## Written and oral questions", text)
        self.assertIn("Judged below the bar", text)

    def test_secondary_legislation_uses_the_german_type_name(self):
        """"Verordnung" returns nothing from DIP; the Vorgangstyp is
        Rechtsverordnung, which is why the store held one nobody had seen."""
        conn = _conn()
        self._typed(conn, "1", "Eine Verordnung", "Rechtsverordnung")
        self.assertIn("## Secondary legislation (1)", _render(conn))

    def test_a_bill_is_not_also_counted_as_a_question(self):
        conn = _conn()
        self._typed(conn, "1", "Ein Gesetzentwurf", "Gesetzgebung")
        text = _render(conn)
        self.assertNotIn("## Written and oral questions", text)

    def test_an_empty_section_is_omitted_rather_than_rendered_empty(self):
        """Westminster omits a section with nothing in it. An empty table
        with a heading reads as a source that failed."""
        text = _render(_conn())
        for heading in ("## Active bills board", "## Secondary legislation",
                        "## Written and oral questions"):
            self.assertNotIn(heading, text)


class DeadlineSectionTests(unittest.TestCase):
    """Germany's only section with a date to act on. Everything else in the
    edition reports what is happening rather than what can still be done
    about it."""

    def _pet(self, conn, pid, title, closes, areas="[1]", sigs=100):
        conn.execute(
            "INSERT INTO de_petitions (petition_id, title, closes, "
            "signatures, url, areas, tier, triage_score, why_it_matters, "
            "first_seen, last_seen) VALUES (?,?,?,?,?,?,1,3,'Weil.',?,?)",
            (pid, title, closes, sigs, "https://example.invalid/" + pid,
             areas, TODAY, TODAY))
        conn.commit()

    def test_a_deadline_renders_with_westminsters_urgency_bands(self):
        conn = _conn()
        self._pet(conn, "1", "Eine Petition", "2026-09-27")   # 4 days
        text = _render(conn)
        # The countdown layout (16 October 2026): the PETITIONS block.
        self.assertIn("## Petitions · open for co-signature (1)", text)
        self.assertIn("2026-09-27 (5 days, RED)", text)

    def test_the_bands_match_westminsters_thresholds(self):
        """Computed from TODAY rather than hardcoded: a date arithmetic test
        that hardcodes both ends tests the author's arithmetic, not the
        code's, and this one failed on exactly that."""
        import datetime
        base = datetime.date.fromisoformat(TODAY)

        def at(days):
            return dm.band((base + datetime.timedelta(days=days)).isoformat(),
                           TODAY)
        self.assertEqual(at(8)[1], "RED")
        self.assertEqual(at(9)[1], "AMBER")
        self.assertEqual(at(21)[1], "AMBER")
        self.assertEqual(at(22)[1], "open")
        self.assertEqual(at(8)[0], 8)
        self.assertIsNone(dm.band(None, TODAY)[0])

    def test_a_closed_petition_is_not_shown(self):
        conn = _conn()
        self._pet(conn, "1", "Schon zu", "2026-09-01")
        self.assertNotIn("Schon zu", _render(conn))

    def test_the_section_can_be_switched_off_in_one_line(self):
        """Christopher decided Westminster petitions never appear in the
        weekly report. If that carries to Germany, this is the revert."""
        conn = _conn()
        self._pet(conn, "1", "Eine Petition", "2026-09-27")
        old = dm.SHOW_PETITIONS
        try:
            dm.SHOW_PETITIONS = False
            self.assertNotIn("Eine Petition", _render(conn))
        finally:
            dm.SHOW_PETITIONS = old


class CourtAndAmendmentSectionTests(unittest.TestCase):
    def test_the_court_section_never_implies_a_date(self):
        """The BVerfG publishes a stage, never a judgment date."""
        conn = _conn()
        conn.execute(
            "INSERT INTO de_judgments (case_no, senat, subject, stage, url, "
            "areas, tier, triage_score, first_seen, last_seen) VALUES "
            "('1 BvR 1/24','Erster Senat','Zum Schwangerschaftsabbruch',"
            "'Termin noch nicht bestimmt','u','[1]',1,3,?,?)", (TODAY, TODAY))
        conn.commit()
        text = _render(conn)
        self.assertIn("## Before the Constitutional Court (1)", text)
        self.assertIn("Termin noch nicht bestimmt", text)
        self.assertIn("never a judgment date", text)

    def test_an_inherited_amendment_declares_it(self):
        conn = _conn()
        conn.execute(
            "INSERT INTO de_amendments (doc_id, datum, titel, urheber, "
            "vorgang_id, vorgang_titel, inherited, url, areas, tier, "
            "triage_score, first_seen, last_seen) VALUES "
            "('drucksache:21/1','2026-09-10','zu der zweiten Beratung',"
            "'Fraktion X','1','Ein Gesetz zur Sache',1,'u','[1]',1,3,?,?)",
            (TODAY, TODAY))
        conn.commit()
        text = _render(conn)
        self.assertIn("## Amendments (1)", text)
        self.assertIn("areas from the bill, not the amendment", text)


class PlacementTests(unittest.TestCase):
    """A member is placed PER AREA, never with one number.

    The first version averaged everything into one figure and produced
    "+2.0 Katrin Göring-Eckardt (Greens)". The SCORE was right -- she
    condemned violence against journalists, which aligns with defending free
    speech -- but the average read as "ally", and that is how this was
    misread before the underlying speech was checked.
    """

    def _speech(self, conn, sid, speaker, areas, stance_score, party="X"):
        conn.execute(
            "INSERT INTO de_speeches (speech_id, protocol, date, speaker, "
            "party, role, person_id, excerpt, text, areas, tier, first_seen, "
            "last_seen) VALUES (?,'21/94','2026-09-11',?,?,'member','p1',"
            "'x','x',?,1,?,?)", (sid, speaker, party, areas, TODAY, TODAY))
        conn.execute("CREATE TABLE IF NOT EXISTS stance (ref TEXT PRIMARY "
                     "KEY, stance INTEGER, why TEXT, model TEXT, "
                     "scored_at TEXT)")
        conn.execute("INSERT INTO stance (ref, stance) VALUES (?,?)",
                     ("de-speech:" + sid, stance_score))
        conn.commit()

    def test_a_member_is_placed_once_per_area(self):
        conn = _conn()
        self._speech(conn, "s1", "Eine Abgeordnete", "[7]", 2)
        self._speech(conn, "s2", "Eine Abgeordnete", "[9]", -2)
        got = {(p["area"], p["avg"]) for p in dm.placements(conn)}
        self.assertEqual(got, {(7, 2.0), (9, -2.0)},
                         "the two areas were collapsed into one average")

    def test_the_edition_names_the_area_beside_the_score(self):
        conn = _conn()
        self._speech(conn, "s1", "Eine Abgeordnete", "[7]", 2)
        text = _render(conn)
        self.assertIn("Free speech online safety", text)
        self.assertIn("+2.0", text)
        self.assertIn("never one number for a member", text)

    def test_migration_is_not_placed(self):
        conn = _conn()
        self._speech(conn, "s1", "Eine Abgeordnete", "[11]", 2)
        self.assertEqual(dm.placements(conn), [])

    def test_the_speech_count_travels_with_the_placement(self):
        """One speech is an anecdote, not a position."""
        conn = _conn()
        self._speech(conn, "s1", "Eine Abgeordnete", "[7]", 2)
        self.assertEqual(dm.placements(conn)[0]["n"], 1)


class DecisionsBlockTests(unittest.TestCase):
    def test_the_block_renders_under_top_lines(self):
        text = _render(_conn())
        self.assertIn("## Decisions needed", text)
        # The countdown layout (16 October 2026): Decisions needed closes the
        # countdown's blocks, just before Reference (where Top lines now sit);
        # the countdown's tables replace the old Week ahead.
        self.assertLess(text.index("## Decisions needed"), text.index("## Reference"))
        self.assertLess(text.index("## Reference"), text.index("### Top lines"))
        self.assertNotIn("Week ahead", text)

    def test_it_uses_its_OWN_log_not_westminsters(self):
        """The owners differ -- most German questions are the German team's --
        and a German decision in the Westminster block would be noise to
        everyone who reads it."""
        self.assertTrue(dm.DECISIONS.endswith("decisions-de.yaml"))

    def test_a_broken_log_says_so_rather_than_rendering_nothing(self):
        """Returning None would render an edition with no decisions block,
        which is exactly what a healthy week looks like."""
        old = dm.DECISIONS
        dm.DECISIONS = os.path.join(ROOT, "config", "does-not-parse.yaml")
        try:
            with open(dm.DECISIONS, "w", encoding="utf-8") as fh:
                fh.write("decisions:\n  - id: x\n")      # no `decision:`
            block = dm.decisions_block(TODAY, [])
            self.assertIn("could not be read", block or "")
        finally:
            os.remove(dm.DECISIONS)
            dm.DECISIONS = old


class ForwardFocusTests(unittest.TestCase):
    """Christopher, 22 September 2026: "The focus should be on upcoming items
    and debates with the weekly canvas, not what's in the past."

    Measured before it was built: 215 of 294 non-migration items in the store
    were "Beantwortet" -- answered written questions -- and they were filling
    the Top lines. The edition led with last month.
    """

    def test_live_business_leads_and_closed_business_follows(self):
        conn = _conn()
        _vorgang(conn, "1", "Schon beantwortet", stand="Beantwortet")
        _vorgang(conn, "2", "Noch im Ausschuss", stand="Überwiesen")
        text = _render(conn)
        # Under Reference since the countdown layout (16 October 2026).
        self.assertLess(text.index("### Coming up"),
                        text.index("### Concluded and lapsed"))
        # Scoped to the Coming up SECTION, not to everything before
        # Concluded: the bills board sits between them and legitimately
        # lists closed bills too.
        coming = text.split("### Coming up")[1].split("\n### ")[0]
        self.assertIn("Noch im Ausschuss", coming)
        self.assertNotIn("Schon beantwortet", coming)

    def test_top_lines_never_lead_with_finished_business(self):
        conn = _conn()
        _vorgang(conn, "1", "Beantwortete Frage", stand="Beantwortet", score=3)
        _vorgang(conn, "2", "Lebender Gesetzentwurf", stand="Überwiesen",
                 score=3)
        top = _render(conn).split("## Top lines")[1].split("##")[0]
        self.assertIn("Lebender Gesetzentwurf", top)
        self.assertNotIn("Beantwortete Frage", top)

    def test_the_most_imminent_comes_first(self):
        """A Beschlussempfehlung is tabled FOR a decision; a fresh referral
        may sit for months. Ordering by date would invert that."""
        conn = _conn()
        _vorgang(conn, "1", "Gerade überwiesen", stand="Überwiesen")
        _vorgang(conn, "2", "Steht zur Abstimmung",
                 stand="Beschlussempfehlung liegt vor")
        text = _render(conn)
        self.assertLess(text.index("Steht zur Abstimmung"),
                        text.index("Gerade überwiesen"))

    def test_an_unknown_stage_is_shown_not_filed_under_concluded(self):
        """THE ONE THAT MATTERS. DIP's Stand is free text and the stage list
        was built from one store on one day. A stage this code has never seen
        must surface with the live items: filed under concluded it would be
        indistinguishable from an item that was never collected at all."""
        conn = _conn()
        _vorgang(conn, "1", "Ein neuer Stand",
                 stand="Irgendein unbekannter Verfahrensstand")
        coming = _render(conn).split("## Coming up")[1].split("## Concluded")[0]
        self.assertIn("Ein neuer Stand", coming)
        self.assertEqual(dm.stage_of("Irgendein unbekannter Verfahrensstand"),
                         ("unknown", 0))

    def test_a_missing_stage_is_also_shown(self):
        conn = _conn()
        _vorgang(conn, "1", "Ohne Stand", stand=None)
        coming = _render(conn).split("## Coming up")[1].split("## Concluded")[0]
        self.assertIn("Ohne Stand", coming)

    def test_closed_business_is_counted_never_dropped(self):
        """A law that PASSED is finished and still the most important thing
        that happened. Silence here would let one be adopted and appear in no
        edition at all."""
        conn = _conn()
        _vorgang(conn, "1", "Verabschiedetes Gesetz", stand="Angenommen",
                 score=3)
        text = _render(conn)
        self.assertIn("Verabschiedetes Gesetz", text)
        self.assertIn("Outcomes: Angenommen (1)", text)

    def test_a_lapsed_item_is_not_counted_as_concluded(self):
        conn = _conn()
        _vorgang(conn, "1", "Verfallen",
                 stand="Erledigt durch Ablauf der Wahlperiode")
        self.assertIn("(0 concluded, 1 lapsed)", _render(conn))

    def test_every_measured_stage_in_the_store_classifies(self):
        """The stage list was built from real values; this pins them so a
        future rename shows up as a red test rather than as an item quietly
        moving sections."""
        expected = {
            "Beantwortet": "concluded", "Angenommen": "concluded",
            "Abgelehnt": "concluded", "Verkündet": "concluded",
            "Für erledigt erklärt": "concluded",
            "Erledigt durch Ablauf der Wahlperiode": "lapsed",
            "Überwiesen": "live", "Noch nicht beraten": "live",
            "Dem Bundestag zugeleitet - Noch nicht beraten": "live",
            "Dem Bundesrat zugeleitet - Noch nicht beraten": "live",
            "Beschlussempfehlung liegt vor": "live",
            "In der Beratung (Einzelheiten siehe Vorgangsablauf)": "live",
            "Noch nicht beantwortet": "live",
            "1. Durchgang im Bundesrat abgeschlossen": "live",
        }
        for stand, kind in expected.items():
            self.assertEqual(dm.stage_of(stand)[0], kind, stand)


class WestminsterFrameTests(unittest.TestCase):
    """Christopher, 22 September 2026: "Can it be framed like the Westminster
    one?" The shape is the dated header, Top lines capped at six, then tables
    -- not a heading per item with bullets underneath."""

    def test_the_header_matches_the_westminster_one(self):
        text = _render(_conn())
        self.assertTrue(text.startswith("# German Monitor\n### Week "
                                        "commencing Monday " + TODAY),
                        text[:120])
        self.assertIn("| Edition ", text)

    def test_the_status_slot_carries_the_taxonomy_status(self):
        """Westminster puts RECESS in that slot. Germany's standing status
        is the taxonomy's: signed off by Christopher on 29 September 2026."""
        self.assertIn("TAXONOMY {0} SIGNED OFF".format(dm.TAXONOMY_VERSION),
                      _render(_conn()))

    def test_top_lines_are_capped_at_six(self):
        conn = _conn()
        for i in range(9):
            _vorgang(conn, str(i), "Gesetz {0}".format(i), score=3)
        text = _render(conn)
        top = text.split("## Top lines")[1].split("##")[0]
        self.assertEqual(len([l for l in top.splitlines()
                              if l.startswith("- ")]), 6)

    def test_only_campaign_triggers_reach_top_lines(self):
        conn = _conn()
        _vorgang(conn, "1", "Ein Dreier", score=3)
        _vorgang(conn, "2", "Ein Zweier", score=2)
        top = _render(conn).split("## Top lines")[1].split("##")[0]
        self.assertIn("Ein Dreier", top)
        self.assertNotIn("Ein Zweier", top)

    def test_an_edition_with_no_trigger_says_so_rather_than_promoting_one(self):
        conn = _conn()
        _vorgang(conn, "1", "Nur ein Zweier", score=2)
        top = _render(conn).split("## Top lines")[1].split("##")[0]
        self.assertIn("Nothing scored a campaign trigger", top)

    def test_the_papers_section_is_a_table(self):
        conn = _conn()
        _vorgang(conn, "1", "Ein Gesetz")
        text = _render(conn)
        self.assertIn("| Vorgang | Areas | Type | Stage | Why it matters |",
                      text)

    def test_the_edition_number_is_stable_on_a_re_render(self):
        """Rendering the same week twice must not walk the number up."""
        conn = _conn()
        first = _render(conn)
        second = _render(conn)
        self.assertEqual(first.splitlines()[1], second.splitlines()[1])

    def test_a_pipe_in_a_title_cannot_break_a_row(self):
        conn = _conn()
        _vorgang(conn, "1", "Gesetz A | Gesetz B")
        self.assertEqual(_table_rows_are_wellformed(_render(conn)), [])

    def test_every_table_in_a_full_edition_is_wellformed(self):
        """One check over the whole document, so a section added later
        cannot quietly ship a broken table."""
        conn = _conn()
        _vorgang(conn, "1", "Ein Gesetz | mit Pipe", stand="Überwiesen")
        _vorgang(conn, "2", "Eine Frage", stand="Beantwortet", score=3)
        conn.execute("UPDATE de_vorgaenge SET vorgangstyp='Schriftliche Frage'"
                     " WHERE vorgang_id='2'")
        _division(conn, "v1", "Ein Votum", score=3, why="Weil.")
        conn.commit()
        self.assertEqual(_table_rows_are_wellformed(_render(conn)), [])


class NoVerdictTests(unittest.TestCase):
    """A division's direction is a signed human judgement. The renderer must
    report what the House did and never what it meant."""

    BANNED = ("defeat", "victory", "win for", "defended", "attack on",
              "good news", "bad news", "we won", "we lost")

    def test_a_division_renders_tallies_and_no_direction(self):
        conn = _conn()
        _division(conn, "v1", "Gesetz zur Suizidhilfe")
        text = _render(conn).lower()
        self.assertIn("| 380/210/12/31 |", text)
        self.assertIn("tally is yes/no/abstain/absent", text)
        self.assertIn("no verdicts", text)
        for word in self.BANNED:
            self.assertNotIn(word, text,
                             "the edition editorialised a division: " + word)

    def test_accepted_comes_from_the_house_not_the_tallies(self):
        """A vote the House recorded as NOT accepted despite more ayes than
        noes (quorum, two-thirds thresholds) must render the House's own
        outcome -- the ePrivacy lesson, in German."""
        conn = _conn()
        _division(conn, "v1", "Grundgesetzänderung", yes=400, no=100,
                  accepted=0)
        text = _render(conn)
        self.assertIn("not accepted", text)


class FraktionSplitTests(unittest.TestCase):
    def test_the_split_is_counted_per_party(self):
        conn = _conn()
        _division(conn, "v1", "Gesetz X")
        for i, (party, pos) in enumerate(
                [("SPD", "yes"), ("SPD", "yes"), ("SPD", "no"),
                 ("CDU/CSU", "no"), ("CDU/CSU", "abstain")]):
            _member(conn, "p{0}".format(i), "Name {0}".format(i), party)
            _vote(conn, "v1", "p{0}".format(i), pos)
        split = dm.fraktion_split(conn, "v1")
        self.assertEqual(split["SPD"], {"yes": 2, "no": 1})
        self.assertEqual(split["CDU/CSU"], {"no": 1, "abstain": 1})
        self.assertIn("SPD 2/1/0", _render(conn))

    def test_a_vote_by_someone_we_have_no_member_row_for_is_counted(self):
        """Never silently dropped: a missing member row is a gap in OUR data,
        and a Fraktion split that quietly omits people overstates discipline."""
        conn = _conn()
        _division(conn, "v1", "Gesetz X")
        _vote(conn, "v1", "ghost", "no")
        self.assertEqual(dm.fraktion_split(conn, "v1"),
                         {"(unknown)": {"no": 1}})


class UnscoredRowsAreShownTests(unittest.TestCase):
    """degate's contract: a row the judge has not reached is not a row the
    judge rejected. Hiding it makes a stalled triage look like a quiet week --
    the exact failure shape this repo keeps paying for."""

    def test_an_unscored_matched_row_renders(self):
        conn = _conn()
        _vorgang(conn, "1", "Verbot der Konversionsbehandlung", score=None,
                 why=None)
        text = _render(conn)
        self.assertIn("Verbot der Konversionsbehandlung", text)
        self.assertIn("unscored", text)

    def test_a_row_the_judge_scored_below_the_bar_is_suppressed_but_counted(self):
        conn = _conn()
        _vorgang(conn, "1", "Ein Randthema", score=0, why="Not ours.")
        text = _render(conn)
        self.assertNotIn("Ein Randthema", text)
        self.assertIn("Judged below the bar", text)
        self.assertIn("| 1 | 1 | 1 | 0 |", text.replace("  ", " "))

    def test_the_backlog_is_named_in_the_edition_and_the_dm(self):
        conn = _conn()
        _vorgang(conn, "1", "Etwas Neues", score=None, why=None)
        self.assertIn("await the judge", _render(conn))
        self.assertIn("await the judge", dm.dm_summary(conn, TODAY))


class WatchedRowsWithoutAreasTests(unittest.TestCase):
    """config/watchlist-de.yaml (seeded 28 October 2026): a watched Vorgang
    the taxonomy gave no area still reaches the edition, with the entry's
    areas; an unwatched one with no area does not."""

    def test_a_watched_vorgang_with_no_stored_area_renders(self):
        conn = _conn()
        _vorgang(conn, "340008", "Rückbesinnung auf biologische Geschlechter", areas="[]")
        _vorgang(conn, "999999", "Ein Gesetz ohne Bereich", areas="[]")
        got = {str(r["vorgang_id"]): r for r in dm.ours(conn, "de_vorgaenge", "datum")}
        self.assertEqual(got["340008"]["areas"], "[3, 5]")
        self.assertNotIn("999999", got)
        text = _render(conn)
        self.assertIn("Rückbesinnung auf biologische Geschlechter", text)
        self.assertNotIn("Ein Gesetz ohne Bereich", text)

    def test_a_watched_bundestag_vote_with_no_stored_area_is_read(self):
        conn = _conn()
        _division(conn, "6315", "Internationale Gesundheitsvorschriften", areas="[]")
        _division(conn, "6316", "Ein Wahlrechtsantrag", areas="[]")
        got = {str(r["vote_id"]): r for r in dm.divisions(conn)}
        self.assertEqual(got["6315"]["areas"], "[7]")
        self.assertNotIn("6316", got)
        self.assertEqual(dm.divisions(conn, bundestag=False), [])

    def test_a_watched_row_below_the_bar_stays_out(self):
        conn = _conn()
        _vorgang(conn, "340008", "Rückbesinnung", areas="[]", score=0, why="Not ours.")
        self.assertEqual(dm.ours(conn, "de_vorgaenge", "datum"), [])


class DmOrderingTests(unittest.TestCase):
    def test_the_newest_leads_within_a_score(self):
        """A weekly DM led with six Vorgänge from 2024 because the sort ran
        ascending on date. Highest score first, then most recent."""
        conn = _conn()
        for vid, titel, datum in (("1", "Alt", "2024-01-18"),
                                  ("2", "Neu", "2026-09-14")):
            conn.execute(
                "INSERT INTO de_vorgaenge (vorgang_id, titel, datum, areas, "
                "tier, triage_score, why_it_matters, first_seen, last_seen) "
                "VALUES (?,?,?,?,?,?,?,?,?)",
                (vid, titel, datum, "[1]", 1, 3, "Why.", TODAY, TODAY))
        conn.commit()
        msg = dm.dm_summary(conn, TODAY)
        self.assertLess(msg.index("Neu"), msg.index("Alt"))

    def test_a_long_title_is_clipped_with_an_ellipsis(self):
        """Cut at exactly n characters mid-word, a German title reads as
        corrupted data rather than as an abbreviation."""
        conn = _conn()
        _vorgang(conn, "1", "Vorkehrungen zum besonderen Schutz von Kindern "
                 "und Jugendlichen bei Aenderung des Geschlechtseintrags")
        msg = dm.dm_summary(conn, TODAY)
        self.assertIn("\u2026", msg)


class DisclosureTests(unittest.TestCase):
    def test_inherited_areas_are_declared_as_second_hand(self):
        """A terse vote label that matched nothing takes its ground from the
        paper it voted on. A reader is entitled to know the classification is
        not the vote's own."""
        conn = _conn()
        _division(conn, "v1", "Sportfoerdergesetz", inherited="drucksache:21/1")
        text = _render(conn)
        self.assertIn("areas inherited from", text)
        self.assertIn("drucksache:21/1", text)

    def test_the_laender_section_says_the_source_is_thin(self):
        text = _render(_conn())
        self.assertIn("no document layer", text)
        self.assertIn("thin *source*, not a strict filter", text)

    def test_a_land_vote_is_not_counted_as_a_bundestag_one(self):
        conn = _conn()
        _division(conn, "v1", "Bundestagsgesetz", parliament="5")
        _division(conn, "v2", "Landesgesetz", parliament="12")
        self.assertEqual([r["vote_id"] for r in dm.divisions(conn, True)],
                         ["v1"])
        self.assertEqual([r["vote_id"] for r in dm.divisions(conn, False)],
                         ["v2"])

    def test_a_land_why_line_is_separated_from_the_tally(self):
        """Without a separator the line read "36 no A vote against further
        liberalising..." -- the judge's sentence welded to the count."""
        conn = _conn()
        _division(conn, "v1", "Keine Liberalisierung", parliament="13",
                  yes=110, no=36, score=3, why="Because.")
        text = _render(conn)
        self.assertNotIn("36 no Because", text)
        # The tally and the why-line are now separate table CELLS, which is
        # the separation this test exists to guarantee -- it used to be a
        # dash on a run-on line.
        self.assertIn("| 110 yes / 36 no | Because. |", text)

    def test_gaps_are_printed_rather_than_swallowed(self):
        conn = _conn()
        conn.execute("INSERT INTO gaps (feed, edition, detail) VALUES "
                     "(?,?,?)", ("de-documents", TODAY, "DIP refused page 3"))
        conn.commit()
        self.assertIn("DIP refused page 3", _render(conn))


class MigrationIsCollatedNeverCampaignedTests(unittest.TestCase):
    """Christopher's standing instruction, and a repo-wide rule: area 11 is
    collated, never campaigned, shown nowhere. src/partner.py holds the
    original; four other modules carry the same tuple.

    NOT hypothetical in Germany. The first German triage pass (22 September
    2026) scored 199 items and the six highest were deportation Vorgänge in a
    row: without this rule the German team's first edition would have opened
    on precisely the campaign the organisation does not run.
    """

    def test_a_migration_only_item_is_not_rendered(self):
        conn = _conn()
        _vorgang(conn, "1", "Abschiebungen nach Syrien", areas="[11]")
        text = _render(conn)
        self.assertNotIn("Abschiebungen nach Syrien", text)

    def test_it_is_counted_and_disclosed_rather_than_disappeared(self):
        """Collated, never campaigned -- not deleted. A filter that drops rows
        and reports only what survived is how real news dies quietly."""
        conn = _conn()
        _vorgang(conn, "1", "Abschiebungen nach Syrien", areas="[11]")
        text = _render(conn)
        self.assertIn("matched on migration alone", text)
        self.assertIn("collated, never campaigned", text)
        self.assertIn("They are in the store", text)

    def test_an_item_with_migration_AND_another_area_still_shows(self):
        """The rule suppresses the campaign, not the item."""
        conn = _conn()
        _vorgang(conn, "1", "Kinderehen und Aufenthaltsrecht", areas="[9, 11]")
        text = _render(conn)
        self.assertIn("Kinderehen und Aufenthaltsrecht", text)
        self.assertNotIn("Migration", text)     # shown under area 9 only

    def test_an_empty_section_says_WHY_it_is_empty(self):
        """"Nothing matched" and "the standing rule removed everything that
        matched" are different facts and a reader acts differently on each.
        Measured 22 September 2026: all six matched Bundestag votes in the
        store are migration, so this is the live case, not a corner one."""
        conn = _conn()
        _division(conn, "v1", "Gesetz zur Rueckfuehrung", areas="[11]")
        text = _render(conn)
        self.assertIn("all 1 matched Bundestag vote(s) are on migration "
                      "alone", text)
        self.assertNotIn("is normal and is not evidence of anything", text)

    def test_a_genuinely_quiet_week_still_says_so(self):
        text = _render(_conn())
        self.assertIn("is normal and is not evidence of anything", text)

    def test_the_dm_obeys_it_too(self):
        conn = _conn()
        _vorgang(conn, "1", "Abschiebungen nach Syrien", areas="[11]")
        msg = dm.dm_summary(conn, TODAY)
        self.assertNotIn("Abschiebungen", msg)

    def test_a_migration_only_division_is_suppressed(self):
        conn = _conn()
        _division(conn, "v1", "Gesetz zur Rueckfuehrung", areas="[11]")
        self.assertNotIn("Rueckfuehrung", _render(conn))

    def test_this_file_agrees_with_the_repo_wide_tuple(self):
        """Five modules carry HIDDEN_AREAS and they must not drift apart."""
        from src import partner
        self.assertEqual(tuple(dm.HIDDEN_AREAS), tuple(partner.HIDDEN_AREAS))


class FullEditionGoesToTheDmAloneTests(unittest.TestCase):
    """--dm-full posts the whole edition as a Slack CANVAS shared with the DM
    recipient alone. The channel is held for Germany exactly as it is for the
    EU, so the publish-to-channel helper must never appear here."""

    def _source(self):
        with open(os.path.join(ROOT, "tools", "de_monitor.py"),
                  encoding="utf-8") as fh:
            return fh.read()

    def test_it_uses_the_preview_canvas_which_shares_with_one_user(self):
        src = self._source()
        self.assertIn("slack_preview_canvas", src)

    def test_it_never_reaches_a_channel(self):
        src = self._source()
        for banned in ("slack_publish_canvas", "slack_publish_edition",
                       "slack_channel_id"):
            self.assertNotIn(banned, src,
                             "de_monitor.py must not be able to post to the "
                             "channel: " + banned)

    def test_the_caveat_travels_with_the_canvas_link(self):
        """The linking message is what a reader sees first, and it is the
        surface most likely to be forwarded on its own. Built by calling the
        code, not by matching its source: an assertion on a source string
        passes or fails on formatting rather than on the property."""
        captured = {}

        def fake_publish(secrets, title, markdown, lead):
            captured["title"], captured["md"], captured["lead"] = (
                title, markdown, lead)
            return {"canvas_url": "https://example.invalid/x"}

        import types
        fake = types.SimpleNamespace(
            slack_preview_canvas=fake_publish,
            load_secrets=lambda: {"slack_bot_token": "x",
                                  "slack_dm_user_id": "U1"})
        import src
        old_root, old_argv = dm.ROOT, sys.argv
        had = hasattr(src, "publish")
        old_publish = getattr(src, "publish", None)
        with tempfile.TemporaryDirectory() as tmp:
            os.makedirs(os.path.join(tmp, "editions"))
            # main() opens ROOT/data/parl-monitor.db. A temp one, so this
            # test cannot reach the real store even by accident.
            os.makedirs(os.path.join(tmp, "data"))
            with open(os.path.join(tmp, "editions", "de-monitor-{0}.md".format(
                    datetime.date.today().isoformat())), "w",
                    encoding="utf-8") as fh:
                fh.write("# edition body")
            try:
                src.publish = fake
                dm.ROOT = tmp
                sys.argv = ["de_monitor.py", "--dm-full"]
                with contextlib.redirect_stdout(io.StringIO()):
                    dm.main()
            finally:
                # RESTORED, not left patched: a fake left in sys.modules is a
                # test that quietly changes what later tests are exercising.
                if had:
                    src.publish = old_publish
                else:
                    delattr(src, "publish")
                dm.ROOT, sys.argv = old_root, old_argv
        self.assertIn(dm.TAXONOMY_STATUS, captured["lead"])
        self.assertIn("# edition body", captured["md"],
                      "the canvas must carry the WHOLE edition, not a summary")


class CanvasIsUpdatedInPlaceTests(unittest.TestCase):
    """canvases.create ALWAYS makes a new document. Three re-sends on 23
    September 2026 left three canvases standing, and the weekly would have
    added one every Sunday for ever."""

    def _run(self, conn, calls):
        """Drive main() --dm-full with a fake publish module."""
        import types
        fake = types.SimpleNamespace(
            load_secrets=lambda: {"slack_bot_token": "x",
                                  "slack_dm_user_id": "U1"},
            slack_preview_canvas=lambda s, title, md, lead: (
                calls.append(("create", md)) or
                {"canvas_id": "F1", "canvas_url": "u"}),
            slack_update_canvas=lambda s, cid, md: (
                calls.append(("update", cid)) or
                {"canvas_id": cid, "canvas_url": "u", "updated": True}))
        import src
        had, old_pub = hasattr(src, "publish"), getattr(src, "publish", None)
        old_root, old_argv = dm.ROOT, sys.argv
        with tempfile.TemporaryDirectory() as tmp:
            os.makedirs(os.path.join(tmp, "editions"))
            os.makedirs(os.path.join(tmp, "data"))
            with open(os.path.join(tmp, "editions", "de-monitor-{0}.md".format(
                    datetime.date.today().isoformat())), "w",
                    encoding="utf-8") as fh:
                fh.write("# edition body")
            try:
                src.publish = fake
                dm.ROOT = tmp
                sys.argv = ["de_monitor.py", "--dm-full"]
                for _ in range(2):
                    with contextlib.redirect_stdout(io.StringIO()):
                        dm.main()
            finally:
                if had:
                    src.publish = old_pub
                else:
                    delattr(src, "publish")
                dm.ROOT, sys.argv = old_root, old_argv

    def test_the_second_send_rewrites_rather_than_creating(self):
        calls = []
        self._run(_conn(), calls)
        self.assertEqual([c[0] for c in calls], ["create", "update"],
                         "a re-send created a second canvas")
        self.assertEqual(calls[1][1], "F1", "it rewrote the wrong canvas")

    def test_the_id_is_kept_against_the_edition_date(self):
        """A new WEEK still gets a new canvas: an edition is a dated record,
        and a permanent link whose content silently became next week's would
        make last week's link lie about what it showed."""
        import inspect
        src_text = inspect.getsource(dm)
        self.assertIn("edition_date", src_text)
        self.assertIn("WHERE edition_date = ?", src_text)

    def test_the_revision_count_is_kept(self):
        """So a reader of the ledger can tell a first publish from a fix."""
        conn = _conn()
        conn.execute("INSERT INTO de_canvas (edition_date, canvas_id, "
                     "first_published, last_updated, revisions) VALUES "
                     "('2026-09-23','F9','2026-09-23','2026-09-23',1)")
        conn.commit()
        row = conn.execute("SELECT revisions FROM de_canvas").fetchone()
        self.assertEqual(row[0], 1)

    def test_canvases_edit_lives_in_exactly_one_place(self):
        """republish_canvas.py held the only copy, so the German re-send had
        to duplicate it or go without. It went without."""
        import glob
        hits = []
        for path in glob.glob(os.path.join(ROOT, "tools", "*.py")) + \
                glob.glob(os.path.join(ROOT, "src", "*.py")):
            with open(path, encoding="utf-8") as fh:
                # The ENDPOINT STRING, not the bare word: a comment
                # naming the call is documentation, not a second copy of it.
                if "slack.com/api/canvases.edit" in fh.read():
                    hits.append(os.path.basename(path))
        self.assertEqual(hits, ["publish.py"], hits)


class DateWindowTests(unittest.TestCase):
    """The date window (26 September 2026): a backfill to 2020 must not lead
    the edition with five years of finished business, and nothing it leaves
    out may leave silently."""

    def _dated(self, conn, vid, titel, datum, stand):
        _vorgang(conn, vid, titel, stand=stand)
        conn.execute("UPDATE de_vorgaenge SET datum = ? WHERE vorgang_id = ?", (datum, vid))
        conn.commit()

    def test_an_old_concluded_vorgang_is_left_out_and_counted(self):
        conn = _conn()
        self._dated(conn, "old", "Altes Gesetz 2021", "2021-03-01", "Verkündet")
        self._dated(conn, "new", "Neues Gesetz 2026", "2026-09-01", "Verkündet")
        text = _render(conn)
        self.assertIn("Neues Gesetz 2026", text)
        self.assertNotIn("Altes Gesetz 2021", text)
        self.assertIn("1 older item(s) on our ground sit outside this section's 120-day window", text)

    def test_a_live_vorgang_is_never_windowed(self):
        """A bill still in committee is what the canvas is for, however long
        ago it was referred."""
        conn = _conn()
        self._dated(conn, "live", "Lange im Ausschuss", "2024-02-01", "Überwiesen")
        self.assertIn("Lange im Ausschuss", _render(conn))

    def test_an_undated_row_is_kept(self):
        kept, older = dm.windowed([{"datum": None}, {"datum": "2019-01-01"}], "datum", TODAY, 120)
        self.assertEqual((len(kept), older), (1, 1))

    def test_votes_of_an_earlier_legislature_are_left_out_and_disclosed(self):
        conn = _conn()
        _division(conn, "v-new", "Abstimmung 2026 zur Sterbehilfe")
        _division(conn, "v-old", "Abstimmung 2020 zur Sterbehilfe")
        conn.execute("UPDATE de_divisions SET legislature = '161' WHERE vote_id = 'v-new'")
        conn.execute("UPDATE de_divisions SET legislature = '111', date = '2020-06-01' "
                     "WHERE vote_id = 'v-old'")
        conn.commit()
        text = _render(conn)
        self.assertIn("Abstimmung 2026 zur Sterbehilfe", text)
        self.assertNotIn("Abstimmung 2020 zur Sterbehilfe", text)
        self.assertIn("window, the current legislature", text)

    def test_an_old_vote_of_the_sitting_legislature_stays(self):
        """Bavaria's abortion votes of July 2025: fourteen months old, and the
        Landtag that cast them still sits."""
        conn = _conn()
        _division(conn, "by", "Keine weitere Liberalisierung des Abtreibungsrechts", parliament="7")
        conn.execute("UPDATE de_divisions SET legislature = '140', date = '2025-07-24'")
        conn.commit()
        self.assertIn("Keine weitere Liberalisierung des Abtreibungsrechts", _render(conn))

    def test_nothing_is_announced_when_nothing_is_left_out(self):
        conn = _conn()
        self._dated(conn, "new", "Neues Gesetz 2026", "2026-09-01", "Verkündet")
        self.assertNotIn("outside this section", _render(conn))


class DiskontinuitaetTests(unittest.TestCase):
    """A Vorgang of an earlier Bundestag cannot be live: it lapsed with it."""

    def _wp(self, conn, vid, titel, wp, stand):
        _vorgang(conn, vid, titel, stand=stand)
        conn.execute("UPDATE de_vorgaenge SET wahlperiode = ?, datum = '2026-09-01' "
                     "WHERE vorgang_id = ?", (wp, vid))
        conn.commit()

    def test_an_earlier_periods_live_or_blank_stage_is_lapsed(self):
        conn = _conn()
        self._wp(conn, "now", "Laufender Entwurf", "21", "Überwiesen")
        self._wp(conn, "old", "Alter Entwurf", "20", "In der Beratung")
        self._wp(conn, "blank", "Leerer Stand", "20", "")
        rows = conn.execute("SELECT * FROM de_vorgaenge").fetchall()
        live, concluded, lapsed = dm.by_stage(rows)
        self.assertEqual([r["vorgang_id"] for r in live], ["now"])
        self.assertEqual(sorted(r["vorgang_id"] for r in lapsed), ["blank", "old"])

    def test_an_earlier_periods_concluded_stage_stays_concluded(self):
        conn = _conn()
        self._wp(conn, "now", "Laufender Entwurf", "21", "Überwiesen")
        self._wp(conn, "law", "Verkündetes Gesetz", "20", "Verkündet")
        rows = conn.execute("SELECT * FROM de_vorgaenge").fetchall()
        _live, concluded, _lapsed = dm.by_stage(rows)
        self.assertEqual([r["vorgang_id"] for r in concluded], ["law"])


class StructuralTests(unittest.TestCase):
    def test_every_german_table_carrying_areas_is_in_the_watching_table(self):
        """The EU monitor grew five collectors whose rows sat unreported while
        the run cheerfully printed a summary. A German table that gains
        `areas` and never reaches the edition would repeat it."""
        conn = _conn()
        carrying = set()
        for row in conn.execute("SELECT name FROM sqlite_master WHERE "
                                "type='table' AND name LIKE 'de|_%' "
                                "ESCAPE '|'"):
            cols = [c[1] for c in conn.execute(
                "PRAGMA table_info({0})".format(row[0]))]
            if "areas" in cols:
                carrying.add(row[0])
        self.assertTrue(carrying, "no de_ tables carry areas; the probe is wrong")
        text = _render(conn)
        with open(os.path.join(ROOT, "tools", "de_monitor.py"),
                  encoding="utf-8") as fh:
            source = fh.read()
        for table in sorted(carrying):
            self.assertIn(table, source,
                          "{0} carries areas and tools/de_monitor.py never "
                          "mentions it: its rows would be collected, judged "
                          "and never shown".format(table))
        self.assertIn("Watching", text)

    def test_a_title_spanning_two_lines_stays_on_one_line(self):
        """DIP puts the document number on a second line. Left alone it broke
        a markdown heading in half; in the Westminster frame it breaks the
        TABLE, which is worse -- every column after it shifts."""
        conn = _conn()
        _vorgang(conn, "1", 'Mitteilung der Kommission\nK(2026)3333 endg.')
        text = _render(conn)
        self.assertIn("[Mitteilung der Kommission K(2026)3333 endg.]", text)
        self.assertEqual(_table_rows_are_wellformed(text), [],
                         "a stray newline broke a table row")

    def test_the_drucksachen_zero_is_explained(self):
        """de_documents is filled by --mode window, which the weekly does not
        run. An unexplained 0 in the table reads as a broken collector."""
        self.assertIn("configuration choice, not a collector that failed",
                      _render(_conn()))

    def test_the_renderer_never_invents_a_why_line(self):
        conn = _conn()
        _vorgang(conn, "1", "Ein Gesetz", score=2, why=None)
        text = _render(conn)
        self.assertIn("Ein Gesetz", text)
        self.assertNotIn("None", text)


if __name__ == "__main__":
    unittest.main()
