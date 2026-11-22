# The champion rule (src/stance.CHAMPIONS_ON, 14 November 2026) is switched off
# for the suite as a whole, so the older placement tests, written when one
# signed vote placed a member at ++, keep testing what they were written for.
# tests/test_stance.py ChampionTests and CountryChampionTests switch it on.
from src import stance as _stance

_stance.CHAMPIONS_ON = False

# The suite must not inherit a Mini job's runtime settings (15 November 2026:
# the deploy lane's gate failed 6 tests that pass anywhere else). A job's
# environment carries the cross-job host pace folder, the shared breaker file,
# raw-archive retention, collect/chain phases and backfill skips, all of which
# change what http.py, raw_state.py and the backfills do. Tests that need one
# set it themselves.
import os as _os

for _name in list(_os.environ):
    if _name.startswith(("PM_", "HB_", "MINI_", "JUDGE_", "STANCE_SB_")) or _name in (
            "RAW_KEEP_DAYS", "COLLECT_PHASE", "PUBLISH_GUARD", "JOB_TIMEOUT", "LOCK_WAIT"):
        _os.environ.pop(_name, None)
