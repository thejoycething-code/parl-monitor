# The champion rule (src/stance.CHAMPIONS_ON, 14 November 2026) is switched off
# for the suite as a whole, so the older placement tests, written when one
# signed vote placed a member at ++, keep testing what they were written for.
# tests/test_stance.py ChampionTests and CountryChampionTests switch it on.
from src import stance as _stance

_stance.CHAMPIONS_ON = False
