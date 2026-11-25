"""What the allies' Parliamentary Monitor connector may show, and how its text is cleaned.

24 November 2026 (Chris: "In the monitor and MCP we are creating and sharing
for allies remove financial and campaign data"; CitizenGO's sign-off given; first
users a few people from FACL). The allies' connector (mcp_server with
MCP_AUDIENCE=allies) reads the same nightly copy of the store as the staff one,
but through its own role, pm_ally_reader, which can SELECT only what this module
allows. tools/mcp_sync.py applies it after every sync:

  - store tables: granted to pm_ally_reader when allowed(), revoked otherwise.
    A table the sync has just swapped in has no grant until then, so anything
    new stays hidden until it passes (fail closed);
  - _ally_tables, _ally_profiles, _ally_editions: cleaned copies of the sync's
    own bookkeeping, written whole each run. The staff tables (_tables,
    _profiles, _editions) are never granted to allies, because profile and
    edition text carries CitizenGO supporter counts, drafted asks and internal
    action items.

Deny first, by name, prefix, suffix and column, so a table added later is
judged on what it holds, not waved through because nobody listed it.
"""

from __future__ import annotations

import re

# Money and CitizenGO's own campaigns, by name.
DENY_TABLES = frozenset((
    # CitizenGO money (Looker and fundraising loads).
    "campaign_performance", "fundraising_series",
    # CitizenGO's UK campaign evaluation and 5CA history (src/evaluate.py,
    # src/stance.py); legacy names kept so an unmigrated store is still caught.
    "cgo_campaigns", "cgo_predictions", "cgo_outcomes", "cgo_snapshots", "cgo_member_state",
    "ca_campaigns", "ca_predictions", "ca_outcomes", "ca_snapshots", "ca_member_state",
    # Campaign briefs, drafted asks and responses, and their evaluation.
    "brief_evaluate", "brief_log", "brief_narrative_refusals", "brief_narratives",
    "brief_stage_watch", "evaluations", "target_asks", "target_snapshots",
    "response_drafts", "response_guides", "petition_alerts",
    # Internal workings: judging, publishing and the pipeline's own logs.
    "edition_scores", "judge_verdicts", "loose_verdicts", "session_scores",
    "publish_log", "discards", "gaps", "social_scan", "social_seen",
    "history_backfill_progress", "country_whylines",
    # Already hidden from both connectors (tools/mcp_sync.py HIDDEN); named
    # here too so the allies' rule never depends on that list.
    "api_spend", "looker_campaigns",
))

# Whole families.
DENY_PREFIXES = ("cgo_", "brief_", "_", "fundraising", "campaign_", "looker", "iterable",
                 "supporter", "donor", "donation")
DENY_SUFFIXES = ("_runs", "_run", "_log", "_ledger", "_read", "_seen", "_progress",
                 "_queue", "_verdicts", "_scores", "_asks", "_drafts", "_spend")

# A column that holds money or CitizenGO's own audience. Word-bounded so that
# "eurovoc" and "rapporteur" do not trip it.
MONEY_COLUMN = re.compile(
    r"(^|_)(amount|amounts|donations?|donor|raised|revenue|income|salary|salaries|fund|funds|"
    r"funding|fundraising|budget|cost|costs|spend|spent|eur|gbp|usd|gift|gifts|"
    r"supporters?|signups?|subscribers?)(_|$)", re.I)

# Public money and public counts, which are the point of the table: ad spend
# from the Meta Ad Library, declared interests and disclosures, Electoral
# Commission donations, and European Citizens' Initiative signature counts.
PUBLIC_MONEY_OK = frozenset(("mp_ads", "member_interest", "us_disclosures", "ec_donations", "eu_ecis"))

# Columns hidden inside an otherwise allowed table: who on CitizenGO's staff
# owns an item, and what action they are taking on it (items.owner,
# items.action_status). The table is granted column by column without them.
DENY_COLUMNS = frozenset(("owner", "action_status"))

# The connector's own cleaned tables, always granted.
ALLY_OWN = ("_ally_tables", "_ally_profiles", "_ally_editions", "_ally_fiveca", "_sync_runs", "_moments")

# 5CA sheet columns that are CitizenGO's campaign evaluation, not the reading.
DENY_FIVECA_KEYS = ("Evaluate", "Actual vote")

# Profile sets allies never see: drafted asks, drafted consultation responses.
DENY_PROFILE_SETS = frozenset(("uk-asks", "uk-responses"))
DENY_PROFILE_FILES = frozenset((("uk-targets", "outcomes.md"),))


def allowed(table, columns=()):
    """May allies read this store table? columns: its column names."""
    name = str(table or "").lower()
    if not name or name in DENY_TABLES:
        return False
    if name.startswith(DENY_PREFIXES) or name.endswith(DENY_SUFFIXES):
        return False
    if name not in PUBLIC_MONEY_OK and any(MONEY_COLUMN.search(str(c)) for c in columns):
        return False
    return True


def hidden_columns(columns):
    """The columns of an allowed table that allies may not read."""
    return [c for c in columns if str(c).lower() in DENY_COLUMNS]


# --- text ---------------------------------------------------------------------------

_LINE_DROP = re.compile(
    r"\[ACT\]|Owner:|CitizenGO supporters in their seat|Supporters per seat:|"
    r"Campaign live under|submission is in preparation|drafted ask", re.I)
_PHRASES = (
    (re.compile(r",? then by our supporters in their seat", re.I), ""),
    (re.compile(r"\s*Supporters per seat: [^.]*\.(\s*\([^)]*\))?", re.I), ""),
)
_DROP_COLUMNS = ("our supporters", "supporters", "ask", "asks")


def _split_row(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def _drop_table_columns(lines):
    """Remove supporter and ask columns from every Markdown table."""
    out, drop = [], None
    for line in lines:
        if line.lstrip().startswith("|"):
            cells = _split_row(line)
            if drop is None:
                drop = {i for i, c in enumerate(cells) if c.lower() in _DROP_COLUMNS}
            if drop:
                cells = [c for i, c in enumerate(cells) if i not in drop]
                line = "| " + " | ".join(cells) + " |"
            out.append(line)
        else:
            drop = None
            out.append(line)
    return out


def clean_text(text):
    """Profile, target list or edition text with CitizenGO's own campaign data removed."""
    lines = []
    for ln in str(text or "").splitlines():
        for pattern, repl in _PHRASES:       # trim the sentence first, so the line can stay
            ln = pattern.sub(repl, ln)
        if not _LINE_DROP.search(ln):
            lines.append(ln)
    return "\n".join(_drop_table_columns(lines))


def profile_allowed(country, file):
    """May allies see this profile row (country is the set, e.g. uk-brief)?"""
    base = str(file or "").rsplit("/", 1)[-1]
    return country not in DENY_PROFILE_SETS and (country, base) not in DENY_PROFILE_FILES
