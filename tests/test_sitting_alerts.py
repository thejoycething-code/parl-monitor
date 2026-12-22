"""Top three moments after each sitting (src/sitting_alerts.py, tools/sitting_alerts.py)."""

import datetime
import json
import os
import sqlite3

from src import session_queue
from src import sitting_alerts as sa
from src import slack_clips as sc

TODAY = datetime.date(2026, 12, 22)


def store():
    c = sqlite3.connect(":memory:")
    c.executescript("""
        CREATE TABLE members (id INTEGER PRIMARY KEY, name TEXT, party TEXT, seat TEXT, house TEXT);
        CREATE TABLE mp_events (member_id INTEGER, date TEXT, kind TEXT, ref TEXT, line TEXT, areas TEXT, excerpt TEXT);
        CREATE TABLE ie_speeches (speech_key TEXT PRIMARY KEY, date TEXT, chamber TEXT, committee TEXT,
            debate_uri TEXT, section_title TEXT, speaker TEXT, party TEXT, role TEXT, excerpt TEXT, areas TEXT,
            tier INTEGER, url TEXT);
    """)
    for i, (name, party) in enumerate([("Danny Kruger", "Reform UK"), ("Kim Leadbeater", "Labour"),
                                       ("Rachael Maskell", "Labour (Co-op)"), ("Jo Bloggs", "Conservative"),
                                       ("Sam Smith", "Liberal Democrat")], 1):
        c.execute("INSERT INTO members VALUES (?,?,?,?,?)", (i, name, party, "", "Commons"))
    line = "Committee: Health and Social Care Committee -- Assisted dying: safeguards"
    rows = [(1, "oe:17001-3", "Doctors would face pressure to offer assisted dying to vulnerable patients.", "[2]"),
            (2, "oe:17001-5", "The safeguards in the bill are the strongest in the world.", "[2]"),
            (3, "oe:17001-7", "Hospices told us they would close beds if assisted dying came in.", "[2]"),
            (4, "oe:17001-9", "I agree with the previous point about assisted dying.", "[2]"),
            (1, "oe:17001-11", "And a second point from the same member on assisted dying.", "[2]"),
            (5, "oe:17002-2", "Thank you to the witnesses on conversion practices.", "[4]")]
    for mid, ref, excerpt, areas in rows:
        c.execute("INSERT INTO mp_events VALUES (?,?,?,?,?,?,?)",
                  (mid, "2026-12-15" if ref.startswith("oe:17001") else "2026-12-16", "debate", ref,
                   line if "17001" in ref else "Committee: Women and Equalities Committee -- Conversion practices",
                   areas, excerpt))
    c.execute("INSERT INTO mp_events VALUES (1, '2026-12-15', 'debate', 'hansard:1', 'x', '[2]', 'floor')")
    c.execute("INSERT INTO mp_events VALUES (1, '2026-10-01', 'debate', 'oe:15000-1', ?, '[2]', 'too old')", (line,))
    c.execute("INSERT INTO ie_speeches VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
              ("rec/2026-12-10/dbsect_4/MattieMcGrath", "2026-12-10", "committee", "Joint Committee on Health",
               "https://data.oireachtas.ie/akn/ie/debateRecord/joint_committee_on_health/2026-12-10/debate/main",
               "Health (Termination of Pregnancy) Bill: Discussion", "Mattie McGrath", "Independent", None,
               "Removing the three-day wait would end the pause women value.", "[1]", 1,
               "https://www.oireachtas.ie/en/debates/debate/joint_committee_on_health/2026-12-10/4/"))
    c.execute("INSERT INTO ie_speeches VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
              ("rec/2026-12-10/dbsect_2/x", "2026-12-10", "dail", None, "d", "t", "X", "FF", None, "e", "[1]", 1,
               ""))
    return c


def conf(**kw):
    return dict(sa.DEFAULTS, **kw)


def prompts(tmp_path):
    d = tmp_path / "newsworthy"
    d.mkdir(exist_ok=True)
    (d / "uk.md").write_text("# What counts: UK\n\nWritten by: Zuzana\n\n## In our words\n\nHospices closing.\n\n"
                             "## Always worth a tip\n\n- hospices\n\n## People to watch\n\n- Rachael Maskell\n\n"
                             "## Never send\n\n- thank you to the witnesses\n", encoding="utf-8")
    (d / "ie.md").write_text("## In our words\n\nThe three-day wait.\n\n## Always worth a tip\n\n- three-day wait\n",
                             encoding="utf-8")
    return str(d)


def test_prompt_reads_the_campaigners_words_and_lists(tmp_path):
    p = sa.prompt("uk", prompts(tmp_path))
    assert p["by"] == "Zuzana"
    assert p["text"] == "Hospices closing."
    assert p["always"] == ["hospices"] and p["people"] == ["Rachael Maskell"]
    assert p["never"] == ["thank you to the witnesses"]
    assert sa.prompt("xx", prompts(tmp_path))["text"] == ""


def test_repo_prompts_parse():
    for c in ("uk", "ie"):
        p = sa.prompt(c)
        assert p["text"] and p["always"]
        assert "\u2014" not in p["text"]


def test_sources_read_committees_only_and_in_window():
    found = sa.moments(store(), "2026-12-01")
    ids = {m["id"] for m in found}
    assert "uk-evidence:17001-3" in ids and "uk-evidence:15000-1" not in ids
    assert not any("hansard" in i for i in ids)
    ie = [m for m in found if m["source"] == "ie-committees"]
    assert len(ie) == 1 and ie[0]["body"] == "Joint Committee on Health"
    uk = next(m for m in found if m["id"] == "uk-evidence:17001-3")
    assert uk["body"] == "Health and Social Care Committee" and uk["business"] == "Assisted dying: safeguards"
    assert uk["url"] == "https://committees.parliament.uk/oralevidence/17001/html/"
    assert uk["speaker"] == "Danny Kruger" and uk["sitting"] == "uk-evidence:17001"


def test_council_source_is_optional_and_read_when_present():
    c = store()
    assert sa.uk_councils(c, "2026-12-01") == []
    c.execute("CREATE TABLE uk_council_moments (moment_id TEXT PRIMARY KEY, council TEXT, council_name TEXT, "
              "body TEXT, meeting_id TEXT, meeting_date TEXT, source_url TEXT, speaker TEXT, party TEXT, role TEXT, "
              "quote TEXT, areas TEXT, video_url TEXT, start_seconds REAL)")
    c.execute("INSERT INTO uk_council_moments VALUES ('m1','leeds','Leeds City Council','Full Council','77',"
              "'2026-12-17','https://democracy.leeds.gov.uk/x','Cllr A','Labour',NULL,'Our schools will teach "
              "gender identity.','[6]','https://leeds.public-i.tv/core/portal/webcast_interactive/1',125)")
    got = sa.uk_councils(c, "2026-12-01")
    assert got[0]["sitting"] == "uk-councils:leeds:77" and got[0]["body"] == "Leeds City Council, Full Council"
    assert got[0]["url"].endswith("#t=125") and got[0]["clip_where"] is None and got[0]["areas"] == [6]


def test_pick_caps_three_one_per_speaker_and_obeys_never(tmp_path):
    found = sa.moments(store(), "2026-12-01")
    folder = prompts(tmp_path)
    picked = sa.pick(found, {}, lambda c: sa.prompt(c, folder), lambda s: {}, {2: "Assisted dying"},
                     conf(min_score=1))
    top = picked["uk-evidence:17001"]
    assert len(top) == 3
    assert len({m["speaker"] for m in top}) == 3
    assert top[0]["speaker"] in ("Rachael Maskell",)       # on the watch list and the always list
    assert "uk-evidence:17002" not in picked or not picked["uk-evidence:17002"]   # "never" rules it out


def test_judge_scores_decide_and_floor_drops(tmp_path):
    found = sa.moments(store(), "2026-12-01")
    judged = {"uk-evidence:17001-9": {"score": 3, "why": "concedes the point"},
              "uk-evidence:17001-7": {"score": 0, "why": "background"}}
    picked = sa.pick(found, judged, lambda c: sa.prompt(c, prompts(tmp_path)), lambda s: {}, {}, conf(min_score=1))
    top = picked["uk-evidence:17001"]
    assert top[0]["id"] == "uk-evidence:17001-9" and top[0]["why"] == "concedes the point"
    assert "uk-evidence:17001-7" not in [m["id"] for m in top]


def test_message_has_speaker_quote_link_and_no_em_dash(tmp_path):
    found = sa.moments(store(), "2026-12-01")
    picked = sa.pick(found, {}, lambda c: sa.prompt(c, prompts(tmp_path)), lambda s: {}, {}, conf(min_score=1))
    top = picked["uk-evidence:17001"]
    text = sa.message("uk-evidence:17001", top, top[:2])
    assert text.startswith("*Top 3 from the Health and Social Care Committee*, UK, Tue 15 December 2026")
    assert "\u201cHospices told us" in text and "<https://committees.parliament.uk/oralevidence/17001/html/|record>" in text
    assert "Rachael Maskell (Labour (Co-op))" in text
    assert "Unchecked tip" in text and "Clips of 1 and 2 follow" in text
    assert "\u2014" not in text


def test_run_previews_without_a_channel_and_sends_nothing(tmp_path):
    posted = []
    out = sa.run(store(), today=TODAY, conf=conf(min_score=1), post=lambda *a: posted.append(a),
                 prompts=prompts(tmp_path), five_ca=str(tmp_path), sent_path=str(tmp_path / "sent.json"),
                 judged_path=str(tmp_path / "j.json"), preview_dir=str(tmp_path / "preview"), log=lambda *a: None)
    assert posted == [] and out["previewed"] >= 2
    assert not os.path.exists(tmp_path / "sent.json")
    body = (tmp_path / "preview" / "2026-12-22.md").read_text(encoding="utf-8")
    assert "Health and Social Care Committee" in body and "Joint Committee on Health" in body


def test_run_posts_once_per_sitting_and_hands_clips_to_james_bot(tmp_path):
    posted, inbox = [], tmp_path / "inbox"

    def post(channel, text, thread_ts=None):
        posted.append((channel, text))
        return "1766400000.00010%d" % len(posted)
    kw = dict(today=TODAY, post=post, prompts=prompts(tmp_path), five_ca=str(tmp_path),
              sent_path=str(tmp_path / "sent.json"), judged_path=str(tmp_path / "j.json"),
              preview_dir=str(tmp_path / "preview"), log=lambda *a: None)
    c = conf(channel="C123", min_score=1, clip_inbox=str(inbox), max_clips_per_run=4)
    out = sa.run(store(), conf=c, **kw)
    assert len(out["sent"]) == len(posted) >= 2
    # committees first, newest first: the Irish committee (10 Dec) after the UK ones (15, 16 Dec)
    assert "Joint Committee on Health" in posted[-1][1]
    tags = sc.inbox(str(inbox), log=lambda *a: None)
    assert len(tags) == 4                           # the per-run cap
    assert all(t["fresh"] and t["channel"] == "C123" and t["ts"] != t["thread_ts"] for t in tags)
    assert any(t["text"].startswith("clip ") and "at the Health and Social Care Committee on 15 December 2026"
               in t["text"] for t in tags)
    # a second run sends nothing again
    again = sa.run(store(), conf=c, **kw)
    assert again["sent"] == [] and len(posted) == len(out["sent"])
    ledger = json.load(open(tmp_path / "sent.json"))
    assert "uk-evidence:17001" in ledger and ledger["uk-evidence:17001"]["ts"].startswith("1766400000")


def test_judge_queue_round_trip(tmp_path):
    found = sa.moments(store(), "2026-12-01")
    path = str(tmp_path / "queue.md")
    n = sa.queue_out(found, {}, path, 3, ["uk", "ie"], prompts(tmp_path))
    assert n == 3
    text = open(path, encoding="utf-8").read()
    assert sa.QUEUE_MARKER in text and "Hospices closing." in text and "The three-day wait." in text
    first = found[0]["id"]
    text = text.replace("### item: %s\n" % first, "### item: %s\n" % first, 1)
    lines, out, cur = text.splitlines(), [], None
    for line in lines:
        if line.startswith("### item: "):
            cur = line[10:]
        if line.startswith("SCORE:") and cur == first:
            line = "SCORE: 3"
        if line.startswith("WHY:") and cur == first:
            line = "WHY: A sharp claim worth answering."
        out.append(line)
    open(path, "w", encoding="utf-8").write("\n".join(out))
    judged = {}
    n, refused, blank = sa.queue_in(path, judged, TODAY)
    assert n == 1 and judged[first]["score"] == 3 and len(blank) == 2
    # already judged moments are not queued again
    assert sa.queue_out(found, judged, path, 100, ["uk"], prompts(tmp_path)) == len(found) - 1
    assert session_queue.read_queue(path, sa.QUEUE_MARKER)[0] == []


def test_settings_trial_goes_to_chris_dm():
    got = sa.settings()
    assert got["channel"] == "dm" and got["per_sitting"] == 3
    assert sa.resolve_channel("dm", {"slack_dm_user_id": "U999"}) == "U999"
    assert sa.resolve_channel("dm", {}) is None and sa.resolve_channel("C1", {}) == "C1"
    assert "uk-evidence" in got["sources"] and got["sources"][0] != "uk-councils"


def test_inbox_keeps_fresh_flag(tmp_path):
    sa.drop_clip(str(tmp_path), "C1", "1766400000.000100", 2, {"speaker": "Danny Kruger", "date": "2026-12-15",
                                                               "clip_where": "at the Health Committee"})
    tag = sc.inbox(str(tmp_path), log=lambda *a: None)[0]
    assert tag["fresh"] and tag["thread_ts"] == "1766400000.000100" and tag["ts"] == "1766400000.0001002"
    assert tag["text"] == "clip Danny Kruger at the Health Committee on 15 December 2026"


def test_dm_clips_use_the_channel_slack_returns(tmp_path):
    inbox = tmp_path / "inbox"

    def post(channel, text, thread_ts=None):
        return ("1766400000.000200", "D0DM")
    sa.run(store(), today=TODAY, conf=conf(channel="U999", min_score=1, clip_inbox=str(inbox)), post=post,
           prompts=prompts(tmp_path), five_ca=str(tmp_path), sent_path=str(tmp_path / "sent.json"),
           judged_path=str(tmp_path / "j.json"), preview_dir=str(tmp_path / "p"), log=lambda *a: None)
    assert {t["channel"] for t in sc.inbox(str(inbox), log=lambda *a: None)} == {"D0DM"}


def test_weekly_review_task_gets_the_alerts_and_consultations(tmp_path, monkeypatch):
    import xml.dom.minidom
    posted = []

    def post(channel, text, thread_ts=None):
        posted.append(text)
        return "1766400000.00030%d" % len(posted)
    sent_path = str(tmp_path / "sent.json")
    sa.run(store(), today=TODAY, conf=conf(channel="C1", min_score=1, clip_inbox=str(tmp_path / "in")), post=post,
           prompts=prompts(tmp_path), five_ca=str(tmp_path), sent_path=sent_path,
           judged_path=str(tmp_path / "j.json"), preview_dir=str(tmp_path / "p"), log=lambda *a: None)
    cons = [{"t": "Assisted dying & palliative care: call for evidence", "u": "https://committees.parliament.uk/x",
             "w": "Health and Social Care Committee", "cl": "2027-01-15", "tr": 1, "a": ["Assisted dying"]},
            {"t": "Old one", "u": "https://x", "cl": "2026-12-01", "tr": 1, "a": []},
            {"t": "Tier two", "u": "https://y", "cl": "2027-01-01", "tr": 2, "a": []}]
    monkeypatch.setattr("src.consultations_page.entries", lambda conn: cons)
    calls = []

    def opener(method, path, payload):
        calls.append((method, path, payload))
        if method == "GET":
            return {"data": [{"gid": "9", "name": "Something else"}, {"gid": "42", "name": sa.ASANA_TASK}]}
        return {"data": {"gid": "42"}}
    out = sa.update_review_task(store(), {"asana_pat": "x"}, today=TODAY, sent_path=sent_path, opener=opener)
    assert out == {"task": "42", "consultations": 1}
    method, path, payload = calls[-1]
    assert method == "PUT" and path == "/tasks/42"
    notes = payload["data"]["html_notes"]
    xml.dom.minidom.parseString(notes)              # Asana refuses notes that are not well-formed
    assert "Health and Social Care Committee, UK, Tue 15 December 2026" in notes
    assert "Hospices told us" in notes and "Clip asked for" in notes
    assert "Assisted dying &amp; palliative care" in notes and "closes Fri 15 January 2027" in notes
    assert "Old one" not in notes and "Tier two" not in notes
    assert "<br" not in notes and "\u2014" not in notes


def test_review_task_skips_without_a_token_or_task(tmp_path):
    assert "skipped" in sa.update_review_task(store(), {}, today=TODAY)
    out = sa.update_review_task(store(), {"asana_pat": "x"}, today=TODAY, sent_path=str(tmp_path / "none.json"),
                                opener=lambda m, p, d: {"data": []})
    assert "skipped" in out


def test_council_names_roles_and_unnamed_moments():
    assert sa.council_body("Horsham District Council", "Council") == "Horsham District Council, Full Council"
    assert sa.council_body("Oxford City Council", "Scrutiny Committee") == "Oxford City Council, Scrutiny Committee"
    assert sa.council_body("Kent County Council", "Kent County Council Cabinet") == "Kent County Council Cabinet"
    c = sqlite3.connect(":memory:")
    c.execute("CREATE TABLE uk_council_moments (moment_id TEXT, council TEXT, council_name TEXT, body TEXT, "
              "meeting_id TEXT, meeting_date TEXT, source_url TEXT, speaker TEXT, party TEXT, role TEXT, quote TEXT, "
              "areas TEXT)")
    c.execute("INSERT INTO uk_council_moments VALUES ('a','belfast','Belfast City Council','Council','9',"
              "'2026-12-02','https://x',NULL,NULL,NULL,'Members called in Safe Abortion Week','[1]')")
    c.execute("INSERT INTO uk_council_moments VALUES ('b','horsham','Horsham District Council','Council','3',"
              "'2026-12-09','https://y','Councillor Tony Bevis','LIBDEM','Committee Member','single-sex spaces','[4]')")
    got = {m["id"]: m for m in sa.moments(c, "2026-12-01", ["uk-councils"], ["uk"])}
    assert got["uk-councils:a"]["speaker"] == "From the minutes"
    assert got["uk-councils:b"]["role"] == "" and sa._who(got["uk-councils:b"]) .endswith("(LIBDEM)")


def test_more_than_three_only_for_the_judges_top_marks():
    conf = dict(sa.DEFAULTS, min_score=0)
    found = [dict(id="m%d" % i, sitting="s", country="uk", speaker="Councillor " + ["Ada Ames", "Bo Bell", "Cy Cole", "Di Dunn", "Ed Earl", "Flo Fox", "Gus Gray",
                                                       "Hal Hunt"][i], quote="q", body="b",
                  business="", areas=[1], tier=1, sheet=None, kind="council", date="2026-12-01") for i in range(8)]
    judged = {"m%d" % i: {"score": 3 if i < 5 else 2, "why": "w"} for i in range(8)}
    got = sa.pick(found, judged, lambda c: {}, lambda s: {}, {}, conf)["s"]
    assert len(got) == 5                                   # three, plus the two more with the top mark
    judged = {"m%d" % i: {"score": 2, "why": "w"} for i in range(8)}
    assert len(sa.pick(found, judged, lambda c: {}, lambda s: {}, {}, conf)["s"]) == 3
