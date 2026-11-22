# Croatia 5CA: sign these first

Written by `tools/country_5ca.py --shortlist` (src/shortlist5ca.py) on 2026-11-08, by rules, no AI call. **This list confirms nothing.** It ranks the 2 readings waiting in `config/hr_stance.yaml` (2 proposed, 0 procedural, 0 need reading) so a signer starts with the votes that matter most: the decisive votes on watched bills, close margins, split groups, votes with a meaning line, votes feeding a campaign or a brief, recent first; procedural, near-unanimous and amendment-level votes sink. Read each item (the full reading is in `docs/5ca-hr-readings.md`), then run its command. The full rules are at the end.

The commands sign as **Christopher Joyce**. `--confirm` refuses anyone not named in `config/stance_signers.yaml` (Chris signs for every country) and any reading that still needs reading.

**All the proposed ones below in one go**, once each is read and agreed (leave out any you do not accept):

    python3 tools/country_5ca.py --cc hr --confirm hr-11-213442 hr-11-212876 --by 'Christopher Joyce'

## Top 2

### 1. `hr-11-213442` KONAČNI PRIJEDLOG ZAKONA O PROVEDBI UREDBE (EU) 2022/2065 EUROPSKOG PARLAMENTA I VIJEĆA OD 19. LISTOPADA 2022. O JEDINSTVENOM TRŽIŠTU DIGITA

- **Why first (50 points):** a vote on the whole text; tier 1; values proposed: one tick to sign; near-unanimous (107-0, lower); meaning line ready.
- **When / result:** 2025-03-28; Sabor; Zakon je donesen na 5. sjednici, 28. ožujka 2025. (107 glasova "za", 9 "suzdržanih").; Za 107, Protiv 0, Abstain 9
- **Area:** free speech and civil liberties
- **Lobbies:** Za: HDZ 56, SDP 22, NZ 9, DP 7, Možemo! 2, HSLS 2, NPS 1, HSU 1, stranka Nezavisni 1, GLAS 1, DO i SIP 1, Centar 1, SDSS 1, HNS 1, HDS 1. Abstain: Možemo! 7, NZ 1, Most 1
- Meaning: **Za** = voted to pass at final reading the government's law implementing the EU Digital Services Act in Croatia; **Protiv** = voted against passing the law implementing the EU Digital Services Act in Croatia. _(read by the free session judge)_
- **Proposed:** Za -2, Protiv +2
  - Voted Za on 11/53 (Implements the EU Digital Services Act in Croatia, naming the coordinator and powers over ): for passing it, against CitizenGO's position.
- **Auto-check:** left for a person: not placeable (unanimous (Za 107, Protiv 0): it tells nobody apart)
- **Sign:** `python3 tools/country_5ca.py --cc hr --confirm hr-11-213442 --by 'Christopher Joyce'`

### 2. `hr-11-212876` PRIJEDLOG ZAKONA O PROVEDBI UREDBE (EU) 2022/2065 EUROPSKOG PARLAMENTA I VIJEĆA OD 19. LISTOPADA 2022. O JEDINSTVENOM TRŽIŠTU DIGITALNIH USL

- **Why first (45 points):** a vote on the whole text; tier 1; values proposed: one tick to sign; near-unanimous (116-0, lower); meaning line ready.
- **When / result:** 2024-10-11; Sabor; Na 3. sjednici, 11. listopada 2024. donesen je zaključak da se prihvaća Prijedlog zakona. Sve primjedbe, prijedlozi i mi; Za 116, Protiv 0, 
- **Area:** free speech and civil liberties
- **Lobbies:** Za: HDZ 56, SDP 27, NZ 8, DP 8, NPS 2, DOMINO 2, HSLS 2, Centar 2, Drito 2, HSU 1, stranka Nezavisni 1, GLAS 1, DO i SIP 1, IDS 1, HNS 1, HDS 1. Abstain: Možemo! 10, Most 3, NZ 1
- Meaning: **Za** = voted to accept at first reading the government's bill implementing the EU Digital Services Act in Croatia; **Protiv** = voted against accepting at first reading the bill implementing the EU Digital Services Act in Croatia. _(read by the free session judge)_
- **Proposed:** Za -2, Protiv +2
  - Voted Za on 11/53 (Implements the EU Digital Services Act in Croatia, naming the coordinator and powers over ): for passing it, against CitizenGO's position.
- **Auto-check:** left for a person: not placeable (unanimous (Za 116, Protiv 0): it tells nobody apart)
- **Sign:** `python3 tools/country_5ca.py --cc hr --confirm hr-11-212876 --by 'Christopher Joyce'`

## By area (rank in the whole list)

- **free speech and civil liberties** (2 waiting): #1 `hr-11-213442` 2025-03-28, 50 pts; #2 `hr-11-212876` 2024-10-11, 45 pts

## How the points work

Kind of vote: whole text +30, motion to reject or inverted +25, amendment or article -10, procedure -30; the last such vote on its bill +10. Watched bill +15 (else tier 1 +5). Values already proposed +15. Margin within 5% +20, 10% +14, 20% +8; near-unanimous (smaller side under 5%) -15. Split groups +3 each (at most +15) and +1 per two members against their group (at most +10). Meaning line ready +10 (quoting the source +3). A campaign outcome +25, on a campaign's ground +10, feeding a brief +10. Within 90 days +15, a year +10, two years +5. Left for a person by Chris +40. No longer on our ground in the store -100. Collated-only readings (an area excluded from the 5CA) are not listed: they place nobody. Ties: newer first.

