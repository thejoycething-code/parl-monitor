"""Supercuts of a debate on our issues (src/supercut.py, tools/live_clip.py), 3 December 2026."""

import datetime
import importlib.util
import os
import re
import tempfile
import unittest

from src import supercut as su

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATS = [re.compile(r"\bassisted (dying|suicide)\b", re.I), re.compile(r"\bpalliative care\b", re.I)]


def live_clip():
    spec = importlib.util.spec_from_file_location("live_clip_su", os.path.join(ROOT, "tools", "live_clip.py"))
    lc = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(lc)
    return lc


def speech(mid, name, party, side, text, start):
    return {"member_id": mid, "name": name, "party": party, "side": side, "text": text, "start": start,
            "start_in": "0:%02d:00" % start, "end_in": "0:%02d:00" % (start + 3)}


ON = " ".join(["assisted dying"] * 3 + ["word"] * 50)
OFF = " ".join(["word"] * 60)


class Asking(unittest.TestCase):
    def test_words(self):
        for text in ("a supercut of the assisted dying debate", "Super-cut please", "highlights of PMQs",
                     "a montage of the Dáil debate", "round-up of the bill debate"):
            self.assertTrue(su.is_supercut(text), text)
        self.assertFalse(su.is_supercut("clip Danny Kruger's speech"))
        self.assertEqual(su.side_wanted("supercut of the debate"), "both")
        self.assertEqual(su.side_wanted("supercut, our side only"), "ally")
        self.assertEqual(su.side_wanted("just the opponents"), "opponent")
        self.assertEqual(su.target_seconds("supercut"), su.TARGET_S)
        self.assertEqual(su.target_seconds("a 2 minute supercut"), 120.0)
        self.assertEqual(su.target_seconds("10 minutes of highlights"), su.MAX_S)
        self.assertEqual(su.target_seconds("45 seconds"), 45.0)


class Choosing(unittest.TestCase):
    def setUp(self):
        self.speeches = [
            speech(1, "Ally One", "Con", "ally", ON, 1),
            speech(2, "Opp One", "Lab", "opponent", ON + " assisted suicide", 2),
            speech(3, "Chair", "", "open", ON, 3),
            speech(1, "Ally One", "Con", "ally", OFF, 4),               # the same member again: one passage
            speech(4, "Ally Two", "Con", "ally", ON + " palliative care palliative care", 5),
            speech(5, "Off Topic", "LD", "open", OFF, 6),
            speech(6, "Short", "Lab", "opponent", "assisted dying, will he give way?", 7),
            speech(7, "Opp Two", "Lab", "opponent", ON, 8),
        ]
        self.speeches[2]["chair"] = True

    def test_both_sides_one_each_in_debate_order(self):
        got = su.choose_speeches(self.speeches, PATS, target=66)          # three passages
        names = [s["name"] for s in got]
        self.assertEqual(len(got), 3)
        self.assertIn("Ally Two", names)                                  # most hits on our side
        self.assertIn("Opp One", names)                                   # most hits against
        self.assertEqual(len(set(names)), 3)                              # one passage per speaker
        self.assertNotIn("Chair", names)
        self.assertNotIn("Off Topic", names)                              # nothing on our issues
        self.assertNotIn("Short", names)                                  # an intervention
        self.assertEqual([s["start"] for s in got], sorted(s["start"] for s in got))
        sides = [s["side"] for s in got]
        self.assertIn("ally", sides)
        self.assertIn("opponent", sides)

    def test_one_side_only_when_asked(self):
        got = su.choose_speeches(self.speeches, PATS, target=180, side="ally")
        self.assertEqual({s["side"] for s in got}, {"ally"})
        self.assertEqual({s["name"] for s in got}, {"Ally One", "Ally Two"})

    def test_unplaced_speakers_are_balanced_by_party(self):
        sp = [speech(i, "M%d" % i, party, "open", ON, i) for i, party in
              enumerate(["SF", "SF", "SF", "FF", "FG"], start=1)]
        got = su.choose_speeches(sp, PATS, target=66)
        self.assertEqual(sorted(s["party"] for s in got), ["FF", "FG", "SF"])


def heard(text, start=100.0, rate=0.4):
    out, t = [], start
    for w in text.split():
        out.append((w, t, t + rate * 0.9))
        t += rate
    return out


class Passage(unittest.TestCase):
    def test_whole_sentences_about_the_issue(self):
        text = ("Thank you Madam Deputy Speaker for calling me today in this debate. " * 2
                + "Assisted dying would put pressure on the vulnerable and we must fund palliative care first. "
                + "I want to say a word about my constituency and the roads there and the buses too. " * 3)
        words = heard(text)
        a, b = su.passage(words, PATS)
        inside = " ".join(w for w, x, y in words if x >= a and y <= b)
        self.assertTrue(inside.startswith("Assisted") or "Assisted dying" in inside)
        self.assertTrue(inside.rstrip().endswith("."))                    # never cut mid-sentence
        self.assertTrue(su.PASSAGE_MIN_S <= b - a <= su.PASSAGE_HARD_MAX_S, b - a)

    def test_short_speech_is_taken_whole(self):
        words = heard("Assisted dying is wrong. We should say so.")
        a, b = su.passage(words, PATS)
        self.assertEqual((a, b), (words[0][1], words[-1][2]))
        self.assertIsNone(su.passage([], PATS))

    def test_answer_names_everyone_and_the_one_sided_warning(self):
        parts = [dict(speech(1, "Ally One", "Con", "ally", ON, 1), seconds=20, source_at="14:01:10",
                      source_link="https://parliamentlive.tv/Event/Index/x?in=14:01:10"),
                 dict(speech(2, "Opp One", "Lab", "opponent", ON, 2), seconds=25, source_at="14:09:30")]
        text = su.answer("Assisted Dying", "Westminster Hall", "Tuesday 1 December", parts, 45, ["portrait"],
                         "both", "https://parliamentlive.tv/Event/Index/x")
        self.assertIn("Your supercut is ready: Assisted Dying (Westminster Hall, Tuesday 1 December) "
                      "(0:45, 4:5, with names, captions and our logo).", text)
        self.assertIn("1. Ally One (Con), on our side: 0:00 in the supercut, said at 14:01:10", text)
        self.assertIn("2. Opp One (Lab), against us: 0:20 in the supercut, said at 14:09:30", text)
        self.assertIn("never spliced", text)
        self.assertNotIn("not a balanced", text)
        one = su.answer("Assisted Dying", "Westminster Hall", "Tuesday", parts[:1], 20, ["square"], "ally", "",
                        clean=True)
        self.assertIn("Our side only, as asked: it is not a balanced picture of the debate.", one)
        self.assertIn("clean: no logo, names or captions", one)


class Cutting(unittest.TestCase):
    def test_parts_are_cut_and_joined_in_order(self):
        lc = live_clip()
        cmds = []
        lc.run = lambda cmd, timeout=None: cmds.append(cmd)
        with tempfile.TemporaryDirectory() as tmp:
            lc.LIVE = tmp
            made = []

            def cut(sub, *a, **k):
                if sub["name"] == "Broken":
                    raise ValueError("no video")
                made.append(sub)
                return {"files": {"portrait": os.path.join(tmp, sub["id"] + ".mp4"),
                                  "square": os.path.join(tmp, sub["id"] + "-sq.mp4")},
                        "seconds": 20.0, "link": "https://x", "start": 1796300000.0}

            req = {"id": "slack-1", "shapes": ["square"], "clean": True,
                   "parts": [{"name": "A", "start_in": "0:01:00"}, {"name": "Broken"}, {"name": "B"}]}
            out = lc.supercut_request(req, {}, None, "ffmpeg", None, log=lambda *a: None, cut=cut)
            self.assertEqual([m["name"] for m in made], ["A", "B"])
            self.assertTrue(all(m["clean"] and m["shapes"] == ["square"] for m in made))
            self.assertEqual(out["missing"], 1)
            self.assertEqual(out["seconds"], 40.0)
            self.assertEqual(sorted(out["files"]), ["portrait", "square"])
            join = [c for c in cmds if c[-1].endswith("-square.mp4")][0]
            inputs = [join[i + 1] for i, x in enumerate(join) if x == "-i"]
            self.assertEqual([os.path.basename(x) for x in inputs], ["slack-1-p1-sq.mp4", "slack-1-p3-sq.mp4"])
            graph = join[join.index("-filter_complex") + 1]
            self.assertIn("concat=n=2:v=1:a=1", graph)               # the filter, not the demuxer: sound stays on picture
            self.assertNotIn("-c", join[:join.index("-filter_complex")])

    def test_a_supercut_request_in_slack(self):
        lc = live_clip()
        with tempfile.TemporaryDirectory() as tmp:
            lc.LIVE = tmp
            lc.publish = lambda *a: False
            inbox = os.path.join(tmp, "inbox")
            os.makedirs(inbox)
            with open(os.path.join(inbox, "1.json"), "w") as fh:
                fh.write('{"channel": "D1", "ts": "100.0", "text": "a supercut of the assisted dying debate '
                         'yesterday, square"}')
            found = {"kind": "supercut", "title": "Assisted Dying", "venue": "Westminster Hall",
                     "day": "Tuesday 1 December", "link": "https://parliamentlive.tv/Event/Index/x",
                     "side": "both", "shapes": ["square"], "found": "Assisted Dying (Westminster Hall, Tuesday)",
                     "parts": [{"name": "A"}, {"name": "B"}]}
            sent, attached = [], []

            def cut(req, *a):
                self.assertEqual(req["kind"], "supercut")
                return {"files": {"square": __file__}, "seconds": 45.0, "missing": 0,
                        "parts": [dict(speech(1, "A", "Con", "ally", ON, 1), seconds=20, source_at="14:00:00"),
                                  dict(speech(2, "B", "Lab", "opponent", ON, 2), seconds=25, source_at="14:05:00")]}

            done = lc.slack_requests({"inbox": inbox}, {}, None, None, None,
                                     send=lambda ch, ts, text: sent.append(text), cut=cut,
                                     find=lambda text: dict(found),
                                     attach=lambda ch, ts, text, paths: attached.append((text, paths)) or True,
                                     log=lambda *a: None)
            self.assertEqual(done, [("100.0", "ready")])
            self.assertIn("Cutting 2 speakers' best passages now, both sides", sent[1])
            text, paths = attached[0]
            self.assertEqual(paths, [__file__])
            self.assertIn("Your supercut is ready: Assisted Dying", text)
            self.assertIn("B (Lab), against us", text)


if __name__ == "__main__":
    unittest.main()
