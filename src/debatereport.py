"""The debate report and its social copy: one pass over a pack's speeches.

What this does NOT do: choose who was onside, invent a link, or post anything. The
onside list comes from checklist.md, which a person fills in; every URL comes from
speeches.md; and publishing is a separate, explicit step.

Shape of the output. One call returns a single markdown document with three fenced
sections, split apart here:

    <<<REPORT>>>    the 500-1000 word news report, to docs/debate-article-brief.md
    <<<SOCIAL>>>    lead posts per platform, one post per reel, a thread
    <<<SUMMARY>>>   two lines for the approval DM and the canvas's channel message

Splitting one reply beats three calls: the report and the posts have to agree about
which quotes carry the story, and a model that has just written the report is the
cheapest thing that knows.
"""

import datetime
import json
import os
import re

REPORT_MODEL = "claude-sonnet-5"
MAX_TOKENS = 16000  # 8000 was hit on 11 Sept 2026: the writer's thinking (4,800 tokens) counts against it and social.md ended mid-sentence
WORDS_MIN, WORDS_MAX = 500, 1000
MARKERS = ("REPORT", "SOCIAL", "SUMMARY")

SYSTEM_PROMPT = """You write CitizenGO UK's report of a parliamentary debate, for our
supporters and for pick-up by friendly outlets. The house style is Right To Life UK's
debate reports: a declarative headline, the news peg in the first paragraph, MPs
introduced by party and constituency, long verbatim quotes, the Government's line, and
sources. Openly from our perspective -- the MPs who spoke for life, family and freedom
are the story -- but a news report, not a leaflet: no exhortation, no second person, no
rhetorical questions.

CitizenGO's positions: abortion (pro-life), assisted dying (opposed), youth gender
medicine (opposed to paediatric transition), conversion practices bans (concerned re
therapy, parental and religious freedom), single-sex spaces (defends sex-based rights),
parental rights in education (supports), free speech (defends, wary of online safety
overreach), freedom of religion or belief (defends), marriage and family (supports),
surrogacy (opposed to commercial surrogacy), organ donation (supports freely given
donation; opposed to presumed/deemed-consent "opt-out" systems, forced organ harvesting,
organ trafficking and transplant tourism).

ABSOLUTE RULES
1. Every quotation must be copied VERBATIM from the speeches supplied. Never paraphrase
   inside quotation marks, never merge two sentences into one quote, never tidy grammar.
2. Never invent a URL, a name, a constituency, a number, a date or a vote result. Use
   only what the input gives you. If you do not have a figure, leave it out.
3. Quote and characterise as ONSIDE only the members marked confirmed onside. Members
   marked not onside may be named and summarised in the paragraph covering the other
   side, fairly, with at most one short quote each.
4. If a member's own words do not support a claim, do not make the claim.
5. If the input carries "divisions", the House VOTED: state each result (the question,
   the numbers, whether agreed or negatived) in the first three paragraphs and in the
   headline where it is the story. If it carries none, say nothing about a result and
   do not describe the debate as concluded. Never assume which Bill or stage this is
   from its title alone: a short title can belong to more than one Bill, and a Second
   Reading is a new Bill's first vote, not a return from the Lords.

STRUCTURE
* Headline: declarative, names the chamber's action. No colon-subtitle.
* First three paragraphs: who spoke against what and from which parties; the peg (the
  petition or bill, its number and signature count if supplied, what the law is now and
  what would change); how many spoke each way, and the Government's answer in one line.
* Body: the onside members, strongest quote first, not in speaking order. Party and
  constituency on first mention. Long block quotes for the two or three strongest.
* One paragraph for those who argued the other way, stating their best point fairly.
* One paragraph for the Minister, quoting the operative sentence.
* Continuous prose. NO subheadings. No organisation quote. No call to action.

Return EXACTLY this, and nothing outside it:

<<<REPORT>>>
(the report, %d-%d words of body text, markdown, speaker names as
[Name](hansard url) links using the urls supplied)
<<<SOCIAL>>>
(## Lead post, then ### X / ### Facebook / ### Instagram; then ## Per-speaker posts with
one short post per onside member naming the quote they are on; then ## Thread, numbered.
Use [ACTION LINK] where a link to our own page belongs -- never a real URL. Mark any MP
handle as unverified.)
<<<SUMMARY>>>
(two lines, plain text: line 1 a one-sentence summary for a Slack message; line 2 the
count of members each way)
""" % (WORDS_MIN, WORDS_MAX)


def stands_in_for_onside(speaker):
    """Provisional drafting only: the pass read 'With us' on a speaker the checklist has
    not decided either way. A checklist 'no' is never overridden."""
    return speaker.get("confirmed") not in ("yes", "no") and \
        (speaker.get("pass_read") or "").lower().startswith("with us")


def speaker_brief(speeches, max_words_each=900, max_speakers=16, provisional=False):
    """What the writer is shown. See _select for who, when there are more than fit."""
    return _brief(_select(speeches, max_speakers, provisional), max_words_each, provisional)


# A Lords heading carries the party inside the name ("Baroness Cass (CB)"): speeches.md's
# heading regex wants "(party, seat)", so a peer's party field comes back blank. Read it
# back out of the name before treating a blank party as a sign of office.
_NAME_PARTY = re.compile(r"\(([^(),]{1,20})\)\s*$")
_CLERGY = re.compile(r"^The\s+(?:Lord\s+|Right\s+Reverend\s+)?(?:Arch)?bishop\b", re.I)
_OFFICE = re.compile(
    r"\b(?:Minister|Secretary of State|Under-Secretary|Parliamentary Secretary|Chief Secretary|"
    r"Financial Secretary|Economic Secretary|Exchequer Secretary|Whip|in Waiting|"
    r"Leader of the House|Lord Privy Seal|Lord President|Lord Chancellor|Chancellor of|Paymaster|"
    r"Attorney General|Solicitor General|Advocate General)\b", re.I)


def party_of(speaker):
    """The speaker's party: the party field, else the "(CB)" a Lords heading leaves in the name."""
    party = (speaker.get("party") or "").strip()
    if party:
        return party
    m = _NAME_PARTY.search(speaker.get("name") or "")
    return m.group(1).strip() if m else ""


def holds_office(speaker):
    """Attributed by office: a minister, whip or other office holder, who must be in the
    brief so the report never says the Government did not reply.

    Three shapes: a heading naming the office ("The Parliamentary Under-Secretary of
    State ... (Lab, Baroness Merron)", or anything else beginning "The "), a ministerial
    title anywhere in the name or seat, or a Commons minister whom Hansard names bare with
    no party at all ("Alison McGovern"). A peer whose party sits in the name is a member,
    not an office holder, and so is a bishop: until 2026-11-17 every Lords speaker was
    pinned as a "minister" and a confirmed-onside peer who rose at 13:23 was cut."""
    name = (speaker.get("name") or "").strip()
    if _CLERGY.match(name):
        return False
    if name.startswith("The ") or _OFFICE.search(name) or _OFFICE.search(speaker.get("seat") or ""):
        return True
    return not party_of(speaker)


def _select(speeches, max_speakers, provisional):
    """The speakers worth the writer's attention when the debate is bigger than the
    brief. The opener and anyone attributed by office are always in; then every onside
    speaker by the words they spoke in all, then the longest of the rest. A 75-speaker
    Second Reading was once cut off at the sixteenth intervention in speaking order, and
    a later brief ranked by longest single contribution left out a sponsor interrupted
    37 times and a Minister, so the report said no Minister had replied (2026-09-11).

    Office holders never crowd out a confirmed-onside speaker: if the opener, office
    holders and confirmed onside together overflow the slots left after the others'
    share, the office holders with the fewest words give way (a whip adjourning the
    House goes before a Minister's reply), down to the one with the most words: the
    Minister's reply stays even when the confirmed onside alone would fill the brief."""
    if len(speeches) <= max_speakers:
        return list(speeches)

    def words(s):
        return sum((c.get("words") or 0) for c in s.get("contributions") or [])

    def onside(s):
        return s.get("confirmed") == "yes" or (provisional and stands_in_for_onside(s))
    opener = speeches[0]
    office = [s for s in speeches[1:] if holds_office(s)]
    confirmed = [s for s in speeches[1:] if s.get("confirmed") == "yes" and not holds_office(s)]
    reserve = max(4, max_speakers // 3)                     # the others' share, as below
    office_room = max(1, max_speakers - 1 - reserve - len(confirmed))
    if len(office) > office_room:
        keep = {id(s) for s in sorted(office, key=words, reverse=True)[:office_room]}
        office = [s for s in office if id(s) in keep]
    pinned = ([opener] + office)[:max_speakers]
    pin_ids = {id(s) for s in pinned}
    ours = sorted((s for s in speeches if onside(s) and id(s) not in pin_ids), key=words, reverse=True)
    # A checklist "yes" outranks a provisional stand-in for the onside slots.
    ours.sort(key=lambda s: s.get("confirmed") != "yes")
    rest = sorted((s for s in speeches if not onside(s) and id(s) not in pin_ids), key=words, reverse=True)
    room = max_speakers - len(pinned)
    n_rest = min(room, reserve)
    picked = pinned + ours[:room - n_rest] + rest[:n_rest]
    if len(picked) < max_speakers:
        picked += [s for s in ours[room - n_rest:] + rest[n_rest:] if id(s) not in {id(x) for x in picked}][:max_speakers - len(picked)]
    order = {id(s): i for i, s in enumerate(speeches)}
    return sorted(picked, key=lambda s: order[id(s)])


def _brief(speeches, max_words_each, provisional):
    """What the writer is shown: each speaker's longest contribution, their confirmed
    standing, and the Hansard url of that contribution.

    Longest contribution rather than everything they said: an intervention adds words
    and no argument, and the input is what costs money.

    `provisional` lets the stance pass stand in for a blank checklist, so a draft can
    exist the same evening (the Friday task, 2026-09-11). It is a draft and nothing
    else: publish_blockers refuses a provisional report until the checklist is confirmed
    and the report regenerated without the flag.
    """
    out = []
    for s in speeches:
        best = max(s.get("contributions") or [], key=lambda c: c.get("words") or 0, default=None)
        if not best or not (best.get("text") or "").strip():
            continue
        text = " ".join((best["text"] or "").split()[:max_words_each])
        out.append({
            "name": s["name"],
            "party": s.get("party") or "",
            "seat": s.get("seat") or "",
            "confirmed_onside": s.get("confirmed") == "yes" or (provisional and stands_in_for_onside(s)),
            "pass_read": s.get("pass_read") or "",
            "hansard_url": best.get("url") or "",
            "words": best.get("words"),
            "text": text,
            # Everything the member said, untruncated, for the checker only: the
            # writer sees `text`; a quote from the 2,400th word of Karen Bradley's
            # speech was verbatim and the check called it missing (2026-09-11).
            "full_text": " ".join((c.get("text") or "") for c in (s.get("contributions") or [])),
        })
    return out


def build_payload(meta, speakers, model=REPORT_MODEL, provisional=False):
    user = {"debate": {"title": meta.get("title"), "date": meta.get("date"),
                       "house": meta.get("house"), "hansard_url": meta.get("hansard_url"),
                       "petition": meta.get("petition"), "signatures": meta.get("signatures"),
                       "onside_count": sum(1 for s in speakers if s["confirmed_onside"]),
                       "other_count": sum(1 for s in speakers if not s["confirmed_onside"]),
                       "provisional": bool(provisional),
                       # The result, when the House divided: the one fact the writer
                       # must not be left to infer from the speeches.
                       "divisions": meta.get("divisions") or [],
                       "speakers_shown_of": meta.get("speakers_total")},
            "speakers": [{k: v for k, v in sp.items() if k != "full_text"} for sp in speakers]}
    return {"model": model, "max_tokens": MAX_TOKENS, "system": SYSTEM_PROMPT,
            "messages": [{"role": "user", "content": json.dumps(user, ensure_ascii=False)}]}


def split_sections(text):
    """{'REPORT': ..., 'SOCIAL': ..., 'SUMMARY': ...} from one reply.

    A missing marker is returned as None rather than guessed at: publishing a report
    that is actually the social copy would be worse than publishing nothing.
    """
    out = {}
    for i, name in enumerate(MARKERS):
        start = text.find("<<<%s>>>" % name)
        if start < 0:
            out[name] = None
            continue
        start += len(name) + 6
        ends = [text.find("<<<%s>>>" % nxt) for nxt in MARKERS[i + 1:]]
        ends = [e for e in ends if e > start]
        out[name] = text[start:min(ends) if ends else len(text)].strip()
    return out


def word_count(markdown):
    """Body words: link targets, markers and blockquote furniture do not count."""
    body = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", markdown or "")
    body = re.sub(r"^\s*[>#*\-]+\s*", "", body, flags=re.M)
    return len(body.split())


# A quotation, for checking purposes: opens after whitespace or a line start, closes
# before whitespace or punctuation. Straight quotes are ambiguous -- there is no
# open/close distinction -- so a naive pairing treats the PROSE BETWEEN one closing
# quote and the next opening one as a quotation. On the first real report (2026-09-10)
# that produced four false alarms, three of them markdown links, against two genuine
# paraphrases. A candidate carrying link syntax is prose, not a quote.
_QUOTED = re.compile(r'(?:^|\s)[\"\u201c]([^\"\u201c\u201d]{40,}?)[\"\u201d](?=[\s.,;:!?)\]]|$)', re.M)


def quotations(markdown):
    """The passages a report presents as spoken words."""
    out = []
    for cand in _QUOTED.findall(markdown or ""):
        if "](" in cand or cand.lstrip()[:1] in (";", ",", ")"):
            continue                     # prose between two quotations, not a quotation
        out.append(cand)
    return out


# Named things whose wording must be exact: a garbled statute name is the kind of
# error that survives every other check and embarrasses us in print. The first real
# report (2026-09-10) wrote "Human Fertilehood and Embryology Act 2008" for
# "Human Fertilisation and Embryology Act 2008", and nothing caught it.
_NAMED = re.compile(r"\b((?:[A-Z][A-Za-z'’-]+ (?:and |of |for |the )?){1,6}"
                    r"(?:Act|Bill|Commission|Committee|Authority|Regulations|Review|Order)"
                    r"(?: \d{4})?)\b")


def named_entities(markdown):
    """Statutes, bills, commissions and committees a report names."""
    # The headline is title case, so "MPs Vote Down Assisted Dying Bill" read as a
    # named Bill (2026-09-11). It is a sentence, not a thing.
    body = "\n".join(l for l in (markdown or "").splitlines() if not l.startswith("# "))
    text = re.sub(r"\]\([^)]*\)", "", body)     # link targets are not prose
    return sorted({" ".join(m.split()) for m in _NAMED.findall(text)})


def _unquoted_parts(quote, floor=25):
    """A quotation split at its elisions. An ellipsis inside one sentence is ordinary
    journalism, so each side is checked separately rather than the whole span, which
    would never match."""
    parts = [p.strip(" .,;:") for p in re.split(r"\s*(?:\.\.\.|…)\s*", quote)]
    return [p for p in parts if len(p) >= floor] or [quote]


def check(sections, speakers):
    """Complaints about a generated report, worst first, or [] when it is fit to send.

    Checked because the writer is a language model and these are the four ways its
    output could embarrass us: wrong length, an invented link, a quote that is not in
    the speeches, or a member we did not confirm being presented as onside.
    """
    problems = []
    report = sections.get("REPORT")
    if not report:
        return ["no REPORT section in the reply"]
    n = word_count(report)
    if not (WORDS_MIN <= n <= WORDS_MAX):
        problems.append("report is %d words, outside %d-%d" % (n, WORDS_MIN, WORDS_MAX))
    allowed = set(s["hansard_url"] for s in speakers if s["hansard_url"])
    allowed_hosts = ("hansard.parliament.uk", "petition.parliament.uk", "parliamentlive.tv",
                     "bills.parliament.uk", "www.legislation.gov.uk", "legislation.gov.uk")
    for url in re.findall(r"\]\((https?://[^)]+)\)", report):
        if url in allowed:
            continue
        host = url.split("/")[2] if "://" in url else ""
        if host not in allowed_hosts:
            problems.append("invented or off-list link: %s" % url)
    spoken = " ".join(_norm(s.get("full_text") or s["text"]) for s in speakers)
    for quote in quotations(report):
        for part in _unquoted_parts(quote):
            if _norm(part) not in spoken:
                problems.append("quote not found verbatim in the speeches: \"%s...\"" % part[:60])
                break
    for name in named_entities(report):
        if _norm(name) not in spoken and _norm(name) not in _norm(str(sections.get("_title", ""))):
            problems.append("named thing not found in the speeches (check the wording): %s" % name)
    not_onside = [s["name"] for s in speakers if not s["confirmed_onside"]]
    for name in not_onside:
        surname = name.split()[-1]
        window = _around(report, surname)
        if window and re.search(r"\b(warned|argued against|opposed the change|spoke out against)\b", window, re.I):
            problems.append("%s is not confirmed onside but reads as one of ours" % name)
    return problems


def _norm(text):
    text = (text or "").replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    # Quotation marks inside a quotation are the writer's choice, not the member's:
    # Hansard wrote “assisted dying”, the report wrote 'assisted dying', and a check
    # that kept the apostrophe called a verbatim quote paraphrase (2026-09-11). Only
    # an apostrophe BETWEEN letters (don't, Member's) survives.
    text = re.sub(r"(?<![A-Za-z])'|'(?![A-Za-z])", "", text)
    text = re.sub(r"\s+", " ", text)
    return re.sub(r"[^a-z0-9' ]", "", text.lower())


def _around(text, needle, width=140):
    i = text.find(needle)
    return text[max(0, i - width):i + width] if i >= 0 else ""


def generate(meta, speeches, api_key, conn=None, transport=None, dated=None, log=print,
             provisional=False):
    """One call: report, social copy, summary. Returns (sections, problems, usage)."""
    from src import spend, stance
    speakers = speaker_brief(speeches, provisional=provisional)
    if not speakers:
        raise SystemExit("no speaker has recoverable text: is speeches.md populated?")
    if not any(s["confirmed_onside"] for s in speakers):
        if provisional:
            raise SystemExit("no speaker is confirmed onside and the pass read nobody as With us; "
                             "there is no provisional report to write")
        raise SystemExit("no speaker is confirmed onside in checklist.md; confirm first, "
                         "then run tools/debate_pack.py --pack F --apply (or --provisional for a draft)")
    payload = build_payload(meta, speakers, provisional=provisional)
    reply = (transport or stance._default_transport)(payload, api_key)
    usage = reply.get("usage") or {}
    if conn is not None:
        spend.record(conn, "debate-report", reply.get("model") or REPORT_MODEL, usage, dated=dated)
    text = "".join(b.get("text", "") for b in (reply.get("content") or []) if b.get("type") == "text")
    if reply.get("stop_reason") == "max_tokens":
        log("[warn] the reply hit max_tokens; sections may be truncated")
    sections = split_sections(text)
    problems = check(sections, speakers)
    return sections, problems, usage


PROVISIONAL_NOTE = ("PROVISIONAL: the onside list came from the stance pass, not the checklist. "
                    "Confirm ONSIDE in checklist.md, run --apply, then regenerate without --provisional.")


def publish_blockers(state, force=False):
    """Why report.json says this report may not go to the channel. Empty means go.

    --force clears failed checks (a person has read them and said why); it never
    clears provisional, because the fix for that is the checklist, not a flag.
    """
    out = []
    if state.get("provisional"):
        out.append(PROVISIONAL_NOTE)
    if state.get("problems") and not force:
        out.append("%d check(s) failed when this report was generated" % len(state["problems"]))
    return out


def footage_line(meta):
    """One line pointing at the pack's Drive folder, or nothing. Slack carries the
    link, never the bytes (Christopher, 12 Sept 2026)."""
    d = (meta or {}).get("drive") or {}
    if not d.get("url"):
        return ""
    n = sum(1 for f in d.get("files") or [] if str(f.get("name", "")).endswith(".mp4"))
    return "\n\n**Footage:** [%s on Drive](%s) — %d clip%s, subtitles and the cut logs. Parliamentary Recording Unit terms apply to campaign use.\n" % (
        d.get("root", "Debate footage"), d["url"], n, "" if n == 1 else "s")


def canvas_body(meta, report, preview=False, provisional=False, problems=None, selection=None):
    """report.md as a canvas. The preview says what it is at the top and does not
    claim approval at the foot; the published one is the approved text alone."""
    head = ""
    if preview:
        notes = ["PREVIEW, shared with you alone. Nothing is in the channel."]
        if provisional:
            notes.append(PROVISIONAL_NOTE)
        if problems:
            notes.append("Checks that failed: " + "; ".join(problems))
        head = "> " + "\n> ".join(notes) + "\n\n"
    foot = ("*Source: [Hansard](%s). Report generated by the Parliamentary Monitor%s.*\n"
            % (meta.get("hansard_url"), "" if preview else " and approved by hand"))
    return head + report.rstrip() + best_speeches_section(selection) + footage_line(meta) + "\n\n---\n\n" + foot


def best_speeches_section(selection, top=None):
    """A 'Best speeches' section for the canvas from selection.json: the chosen
    members, the angle the judge saw, and the passage in their own words, each
    linked to Hansard. Empty string when there is no selection."""
    if not selection or not selection.get("ranked"):
        return ""
    n = top or selection.get("top") or 8
    lines = ["", "## Best speeches", "",
             "*Chosen from the %d members who spoke against; passages verbatim from Hansard. Clips in the pack.*" % len(selection["ranked"]), ""]
    for r in selection["ranked"][:n]:
        who = "[%s](%s)" % (r["name"], r["url"]) if r.get("url") else r["name"]
        lines.append("**%s** — %s" % (who, r.get("angle") or ""))
        if r.get("passage"):
            lines.append("> %s" % r["passage"])
        lines.append("")
    return "\n".join(lines)


def canvas_summary(meta, preview=False):
    if preview:
        return "*Preview of the canvas — %s*\nThis is how the report will render. To send it to #campaigns-en-gb run --publish." % meta.get("title")
    d = (meta or {}).get("drive") or {}
    where = "Footage is on Drive: %s" % d["url"] if d.get("url") else "Footage clips are in the pack"
    return ("*%s*\nOur report of %s's debate. %s; Parliamentary Recording "
            "Unit terms apply to campaign use." % (meta.get("title"), meta.get("date"), where))


def approval_dm(meta, sections, reels, problems, pack_dir, radar_note="", provisional=False):
    """The DM that asks for sign-off. It never says 'published'."""
    summary = (sections.get("SUMMARY") or "").strip().splitlines()
    head = summary[0] if summary else meta.get("title", "debate")
    lines = ["*%s — %s*" % ("PROVISIONAL debate report, not for publishing yet" if provisional
                            else "Debate report ready for approval", meta.get("date", "")),
             PROVISIONAL_NOTE if provisional else None,
             "",
             "*%s* (%s)" % (meta.get("title", "?"), meta.get("house", "")),
             meta.get("hansard_url", ""),
             "",
             head]
    if len(summary) > 1:
        lines.append(summary[1])
    report = sections.get("REPORT") or ""
    lines += ["", "*Report* — %d words." % word_count(report)]
    if reels:
        lines += ["", "*Reels cut* — %d, %s:" % (len(reels), "/".join("%ds" % round(r["duration"]) for r in reels))]
        lines += ["• %s (%s) %ds" % (r["name"], r.get("party", ""), round(r["duration"])) for r in reels]
    if problems:
        lines += ["", "*Checks that failed — read before publishing*"] + ["• %s" % p for p in problems]
    else:
        lines += ["", "All automatic checks passed (length, links, quotes verbatim, onside list)."]
    if radar_note:
        lines += ["", radar_note]
    if provisional:
        lines += ["", "*Before this can be published*",
                  "1. Fill ONSIDE yes/no in %s/checklist.md" % pack_dir,
                  "2. ```python3 tools/debate_pack.py --pack %s --apply```" % pack_dir,
                  "3. ```python3 tools/debate_report.py --pack %s```  (regenerates from the confirmed list)" % pack_dir,
                  "4. then ```python3 tools/debate_report.py --pack %s --publish```" % pack_dir,
                  "--publish refuses a provisional report; nothing reaches the channel until the confirmed one is run."]
    else:
        lines += ["", "*To see it as a canvas first (shared with you alone)*",
                  "```python3 tools/debate_report.py --pack %s --preview```" % pack_dir,
                  "*To publish as a canvas to #campaigns-en-gb*",
                  "```python3 tools/debate_report.py --pack %s --publish```" % pack_dir,
                  "Nothing reaches the channel until that is run."]
    return "\n".join(l for l in lines if l is not None)
