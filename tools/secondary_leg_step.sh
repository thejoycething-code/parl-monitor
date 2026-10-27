#!/bin/bash
# The secondary legislation step of a country weekly (19 October 2026): the
# country's regulations and decrees on our ground followed through their
# stages, tools/country_secondary_leg.py (src/secondary_leg.py,
# src/secondary_leg_sources/<cc>.py), AFTER the collectors it mirrors and the
# gov docs step, BEFORE the edition, so the countdown's comment and
# disallowance deadlines are this week's.
#
#     bash tools/secondary_leg_step.sh <cc> [cap seconds, default 300]
#
# Within the job's time budget (tools/collector_budget.sh). Australia's
# adapter fetches the Register's scrutiny record (a documented API); since 20
# October 2026 Italy's reads the Camera's list of atti del Governo and the
# Senato's open data (seconds), Argentina's the Diputados' open data (two
# requests, twenty seconds apart) and Uruguay's walks IMPO's decrees at its
# Crawl-delay of ten seconds, so the Uruguay weekly passes a cap of 600; since
# 27 October 2026 Austria's reads BGBl II Verordnungen and their texts from
# RIS (about 45 requests 2 s apart, only inside RIS-IT Support's hours, a
# logged skip outside them). The rest mirror tables already stored and take
# seconds.
#
# FAILING LOUD, NEVER FATAL. A source that failed is a [gap] line and a gaps
# row ('<cc>-secleg-<source>'), and its sec_leg_runs row says ok=0 (the
# coverage line names it). The step never costs the store, the edition or
# the publish.
cc="${1:?usage: secondary_leg_step.sh <cc>}"
budget=$(bash tools/collector_budget.sh "${2:-300}" "${SECONDS:-0}")
rc=0
python3 tools/country_secondary_leg.py "$cc" --budget-seconds "$budget" || rc=$?
case "$rc" in
  0) ;;
  3) echo "  [gap] ${cc}-secleg: read with gaps (see the [gap] lines above); what was read is stored" ;;
  *) echo "  [gap] ${cc}-secleg exited ${rc}; last week's rows stand, the store and edition go on" ;;
esac
exit 0
