"""Vote briefs on the staff site (src/vote_brief_pages.py, 22 October 2026)."""

import json
import os
import sqlite3

from src import country_site, home_page, site_search
from src import vote_brief_pages as vbp

NL = """# Netherlands vote brief: Wet modernisering strafbaarstelling mensenhandel

*Tweede Kamer and Eerste Kamer, 6 October 2026. 1 recorded vote on our ground. Generated 2026-10-11T18:27. Facts of the record only.*

**Why it is here:** tier-1 term in the title. Areas: prostitution and trafficking. Terms: mensenhandel.

**5CA:** no 5CA reading for this vote yet.

## Decisive vote: Motie van het lid Bikker over terugdringing van mensenhandel

- Tally: 150 for, 0 against (show of hands, seats); result as recorded: “Aangenomen”

Record: [https://example.org/v](https://example.org/v)
"""

EU = """# European Parliament vote brief: Strategy on the Muslim Brotherhood

**Briefed after the weekly review; vote held 8 October 2026. The EU judge's reading: key.**

*European Parliament, 8 October 2026. 1 recorded vote on our ground. Generated 2026-10-22T09:00. Facts of the record only.*

**Why it is here:** judge 3/3 after the weekly review. Areas: religious freedom.

## Vote: Motion for a resolution as a whole

- Tally: 300 for, 200 against; result as recorded: “Adopted”
"""

UK = """# Division brief: Terminally Ill Adults (End of Life) Bill: Second Reading

*Commons division 2428 (No. 75), 2026-09-11. Generated 2026-09-11T22:00. Facts of the record only.*

**Result: Ayes 270, Noes 286 — rejected by 16.**
"""

IE = """# Oireachtas division brief: Broadcasting (Amendment) Bill 2026: Report and Final Stages

*Dáil, division 222, 2026-10-13. Division dail/34/2026-10-13/vote_222. Generated 2026-10-15T22:50. Facts of the record only.*

**Result: Lost. Tá 58, Níl 79, Staon 0.**

**What matched:** bill only. Areas: Free speech, privacy and civil liberties.
"""


def _dir(tmp_path, files):
    d = tmp_path / "briefs"
    d.mkdir()
    for name, text in files.items():
        (d / name).write_text(text, encoding="utf-8")
    return str(d)


def test_which_files_are_vote_briefs():
    assert vbp.edition_of("division-c2437.md") == ("uk", "gb")
    assert vbp.edition_of("wales-division-123.md") == ("uk", "wales")
    assert vbp.edition_of("ie-division-dail-34-2026-10-13-vote_222.md") == ("ie", "ie")
    assert vbp.edition_of("nl-votes-2026-10-06-36835-2.md") == ("nl", "nl")
    assert vbp.edition_of("ec-votes-2026-10-20-ec-1.md") == ("latam", "ec")
    for other in ("day-sweep-2026-10-13.md", "since-vote-area2.md", "notes.txt"):
        assert vbp.edition_of(other) is None


def test_rows_newest_first_with_outcome_areas_and_marker(tmp_path):
    d = _dir(tmp_path, {"nl-votes-2026-10-06-36835.md": NL,
                        "nl-votes-2026-10-06-36835-2.md": NL.replace("18:27", "19:37"),   # rewritten: once
                        "nl-votes-2026-10-14-2026Z1.md": NL.replace("6 October", "14 October"),
                        "eu-votes-2026-10-08-a10.md": EU})
    rows = vbp.briefs("nl", d)
    assert [r["name"] for r in rows] == ["nl-votes-2026-10-14-2026Z1.md", "nl-votes-2026-10-06-36835.md"]
    r = rows[1]
    assert r["date"] == "2026-10-06"
    assert r["outcome"] == "Adopted (“Aangenomen”), 150 for, 0 against"
    assert r["areas"] == [12]
    assert r["vote"].startswith("Motie van het lid Bikker")
    assert not r["reviewed"]
    eu = vbp.briefs("eu", d)[0]
    assert eu["reviewed"].startswith("Briefed after the weekly review")
    assert eu["areas"] == [8]


def test_sample_briefs_are_left_out(tmp_path):
    d = _dir(tmp_path, {"nl-votes-2026-10-06-x.md": NL.replace("# Netherlands", "# SAMPLE (never sent). Netherlands")})
    assert vbp.briefs("nl", d) == []


def test_uk_and_irish_rows(tmp_path):
    d = _dir(tmp_path, {"division-c2428.md": UK, "ie-division-dail-34-2026-10-13-vote_222.md": IE})
    cfg = tmp_path / "vt.yaml"
    cfg.write_text("divisions:\n  - id: 2428\n    signed_off: true\n    our_side: \"no\"\n", encoding="utf-8")
    uk = vbp.attach_verdicts(vbp.briefs("uk", d), uk_path=str(cfg))[0]
    assert uk["outcome"] == "Ayes 270, Noes 286 — rejected by 16"
    assert uk["verdict"] == "with us: No (signed off)"
    ie = vbp.briefs("ie", d)[0]
    assert ie["key"] == "dail/34/2026-10-13/vote_222"
    assert ie["outcome"].startswith("Lost")
    assert ie["areas"] == [7]


def test_match_a_country_vote_to_its_division():
    index = {"2026-10-20": [(["głosowanie nad całością projektu", "pkt 3 projekt ustawy o planowaniu"], (217, 213), "pl-1"),
                            (["głosowanie nad całością projektu", "pkt 4 inny projekt"], (300, 100), "pl-2")]}
    assert vbp._match(index, "2026-10-20", "głosowanie nad całością projektu.") is None      # ambiguous
    assert vbp._match(index, "2026-10-20", "głosowanie nad całością projektu.", (217, 213)) == "pl-1"
    assert vbp._match(index, "2026-10-20", "głosowanie nad całością projektu.", None, "Pkt 4 inny projekt") == "pl-2"
    assert vbp._match(index, "2026-10-21", "głosowanie nad całością projektu.", (217, 213)) is None


def test_verdict_from_the_store(tmp_path, monkeypatch):
    d = _dir(tmp_path, {"nl-votes-2026-10-06-36835.md": NL})
    from src import country_pages
    monkeypatch.setattr(country_pages, "verdicts", lambda conn, ccs: {("nl", "k1"): "with us: Voor (signed reading)"})
    monkeypatch.setattr(vbp, "_division_index", lambda conn, cc: {"2026-10-06": [
        (["motie motie van het lid bikker over terugdringing van mensenhandel"], (150, 0), "k1")]})
    rows = vbp.attach_verdicts(vbp.briefs("nl", d), sqlite3.connect(":memory:"))
    assert rows[0]["verdict"] == "with us: Voor (signed reading)"
    # nothing tied to a division, nothing said
    monkeypatch.setattr(vbp, "_division_index", lambda conn, cc: {})
    assert vbp.attach_verdicts(vbp.briefs("nl", d), sqlite3.connect(":memory:"))[0]["verdict"] is None


def test_pages_and_search_rows(tmp_path):
    d = _dir(tmp_path, {"nl-votes-2026-10-06-36835.md": NL, "nl-votes-2026-10-14-2026Z1.md": NL.replace("6 October", "14 October")})
    pages, search, rows = vbp.pages("nl", None, d)
    assert set(pages) == {"nl/vote-briefs.html", "nl/vote-briefs/nl-votes-2026-10-06-36835.html",
                          "nl/vote-briefs/nl-votes-2026-10-14-2026Z1.html"}
    index = pages["nl/vote-briefs.html"]
    assert 'id="vb-month"' in index and 'id="vb-area"' in index
    assert 'data-month="October 2026"' in index and 'data-areas="12"' in index
    assert index.index("2026Z1.html") < index.index("36835.html")          # newest first
    assert "none yet" in index
    one = pages["nl/vote-briefs/nl-votes-2026-10-06-36835.html"]
    assert 'href="/nl/vote-briefs.html"' in one and "Aangenomen" in one
    assert {r["u"] for r in search} == {"/nl/vote-briefs/nl-votes-2026-10-06-36835.html",
                                         "/nl/vote-briefs/nl-votes-2026-10-14-2026Z1.html"}
    assert all(r["k"] == "Vote brief" for r in search)
    assert vbp.pages("pl", None, d) == ({}, [], [])


def test_sidebar_link_only_where_briefs_are(tmp_path):
    site = tmp_path / "site"
    (site / "nl").mkdir(parents=True)
    (site / "pl").mkdir(parents=True)
    (site / "nl" / "vote-briefs.html").write_text("x", encoding="utf-8")
    old = country_site.SITE_DIR
    try:
        country_site.use_site(str(site))
        nl = [t[1] for t in country_site.edition("nl")["tools"]]
        pl = [t[1] for t in country_site.edition("pl")["tools"]]
        assert "Vote briefs" in nl and "Vote briefs" not in pl
        ed = country_site.edition("nl")
        assert country_site.country_active(ed, "vote-briefs/x.html") == "/nl/vote-briefs.html"
    finally:
        country_site.use_site(old)
    assert home_page.active_for("vote-briefs/division-c2428.html") == "/vote-briefs.html"
    assert any(t[2] == "/vote-briefs.html" for t in home_page.TOOLS)


def test_uk_write_and_search(tmp_path):
    d = _dir(tmp_path, {"division-c2428.md": UK})
    site = tmp_path / "site"
    site.mkdir()
    (site / "search.json").write_text(json.dumps([{"k": "Issue", "t": "x", "s": "", "u": "/x"}]), encoding="utf-8")
    assert vbp.write_uk(str(site), directory=d) == 1
    assert (site / "vote-briefs.html").exists()
    page = (site / "vote-briefs" / "division-c2428.html").read_text(encoding="utf-8")
    assert 'class="cgo-app"' in page                                    # wrapped in the sidebar
    rows = json.loads((site / "search.json").read_text(encoding="utf-8"))
    assert [r["k"] for r in rows] == ["Issue", "Vote brief"]
    # the Monday home build rewrites search.json: it finds the pages itself
    found = site_search._vote_briefs(str(site))
    assert found and found[0]["t"].startswith("Terminally Ill Adults") and found[0]["s"] == "Vote brief · 2026-09-11"
    # a later build with no briefs clears the pages
    vbp.clear(str(site), "uk")
    assert not os.path.exists(site / "vote-briefs.html")
