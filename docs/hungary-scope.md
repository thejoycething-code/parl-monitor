# Hungary: scoping the Országgyűlés monitor

Probed live on 9 October 2026, from the laptop (BT residential line, London)
and once from a GitHub runner. Every number below was measured, not
estimated. Groundwork only: **nothing is built, scheduled or stored**,
because the one source that carries recorded votes refuses every client
that is not a browser (see "The blocker"). National parliament only; the
county assemblies are listed at the end for later.

## Decisions already taken (Christopher, before this scope)

- Own edition, delivered to Christopher alone (Slack DM), as for the US.
- Shared taxonomy concept, but `config/taxonomy.yaml` and every existing
  taxonomy file are never edited. The Hungarian term list is PROPOSED below;
  Christopher approves it before a `config/taxonomy-hu.yaml` is generated.
- National parliament first; regions later.
- Mac Mini is the default runtime, GitHub Actions the backup (the Mini-first
  weekly pattern of `jobs/au-weekly.sh`). No new paid services. Never post
  publicly anywhere.

## The blocker

**www.parlament.hu answers every request from this project with an image
CAPTCHA.** Not a 403, not a rate limit: an HTTP 200 carrying a 33,022-byte
page titled "CAPTCHA Ellenőrzés" ("Validation needed due to: Policy
constraints. Number of attempts left: 5"), with a form posting to
`/captcha_resp` and `x-bni-ci` / `BNIS_x-bni-jas` cookies (a bot-management
layer in front of the whole host). Measured:

| Asked for | From | Got |
|---|---|---|
| `/`, `/robots.txt`, `/web/guest/w-api`, `/web/guest/szavazasok`, `/web/guest/iromanyok-lekerdezese`, `/documents/10181/0/`, `/cgi-bin/web-api-pub/kepviselok.cgi`, `/cgi-bin/web-api-pub/szavazasok.cgi` | laptop, honest UA | the same CAPTCHA page, 8 of 8 |
| `parlament.hu/` (no www), `konyvtar.parlament.hu/` (the library) | laptop | the same CAPTCHA page |
| `/`, then four more URLs | GitHub runner, `probe-hosts.yml` run 37881481912 | CAPTCHA on the first; `tools/probe_hosts.py` stopped the host, as it must |

Even `robots.txt` is behind it. Per the house rule (and
`tools/probe_hosts.py`), a challenge is recorded and never solved, retried
with another User-Agent, or worked around. **So no Phase 1 collector was
built**: the brief said to stop after the scope if the source needs a key or
is too hostile, and it is both.

### What sits behind the wall: the W-API

The Országgyűlés does publish a proper API, documented by a third party who
has a token (the `karzat` project, github.com/abognar-git/karzat, MIT, last
pushed 3 September 2026; read, not run):

- Base `https://www.parlament.hu/cgi-bin/web-api-pub/<service>.cgi`, XML,
  `access_token=<personal code>` as a GET parameter. "Manual v2.5" is handed
  to each registrant and not redistributed.
- **Registration by email to `api-reg2@parlament.hu`; free; the token is
  personal and every request is logged by the Office of the National
  Assembly (OGYH).** karzat's token took an unknown time to arrive and came
  on 18 August 2026.
- Twelve services, exactly what a vote monitor needs: `kepviselok` (sitting
  MPs), `kepviselo` (one MP, seat, faction history), `szavazasok` (votes in a
  date range, `p_datum_tol`/`p_datum_ig` as `ÉÉÉÉ.HH.NN`), `szavazas` (one
  vote, by faction and by name, keyed by timestamp `ÉÉÉÉ.HH.NN.ÓÓ:PP:MM`),
  `iromanyok` (all papers of the current term), `iromany` (one paper with its
  events, votes and promulgation), `bizottsagok`/`bizottsag`, `szoszolok`,
  `ulesnap` (sitting days), `felszolalasok`/`felszolalas` (speeches, full text).
- No stated rate limit (karzat paces itself at 0.6 s). karzat reports a
  400-row cap on some daily vote listings in old cycles, so a weekly pull
  should ask day by day.
- **UNVERIFIED: whether the CAPTCHA layer lets a token-bearing request
  through.** karzat syncs live with a plain `requests` client and a
  non-browser UA (`karzat/0.0.1`), which suggests the API path is exempt for
  valid tokens, but its host may sit on a Hungarian IP. The first thing to do
  with a token is one request from the Mini and one from a runner.

### What the record looks like (from karzat's derived data, CC BY 4.0)

karzat commits its derived tables. They are not a live source (the site
ogykarzat.hu returned SERVFAIL on 9 October, the data stops at 28 August
2026, and the underlying record "conveys no rights"), but they show the
shape of term 43 and let the taxonomy be measured on real titles:

| Term 43 (from 9 May 2026), to 28 August 2026 | Count |
|---|---|
| Papers (irományok) | 586: 183 written questions (K), 137 urgent questions (A), 117 interpellations (I), 71 bills (T), 35 resolutions (H), 22 appointments, 18 reports (B), 3 information papers |
| Recorded votes | 272 (271 decisions, 1 quorum call); 267 by name, 5 secret ballots |
| Sitting days | 25: Mondays 10, Tuesdays 11, one each Wednesday to Saturday |
| Factions in votes | TISZA 141, Fidesz 44, KDNP 8, Mi Hazánk 6 (of 199) |

Hungarian votes carry the majority rule they needed, and term 43 already
mixes them: 202 simple, 48 two-thirds of those present (cardinal laws), 9
two-thirds of all MPs (constitutional), 7 absolute, 5 four-fifths. Six
recorded positions, not three (igen, nem, tartózkodott, jelen nem szavazott,
nem szavazott, előre bejelentett hiányzó), and abstention is a real
political act here. Votes are keyed by timestamp, not number. **Interpellation
answers are voted on**: the House accepts or rejects the minister's reply,
so an interpellation on our ground produces a recorded vote.

## The finding that shapes everything

**The English taxonomy is blind to Hungarian, more completely than to
German.** `config/taxonomy.yaml`, unchanged:

| Corpus | English taxonomy | Draft Hungarian list (below) |
|---|---|---|
| Term 43 paper titles, 586 | **1** (`IHR`, a WHO-regulations question: not ours) | **59** (25 tier 1) |
| of which bills and resolutions, 106 | 0 | 14 |
| of which questions and interpellations, 437 | 1 | 43 |
| Recorded votes, 271, joined to their paper | 0 | **17**, on 15 papers |
| Magyar Közlöny contents, 55 issues 20 July to 8 October 2026, 389 entries | **0** | 19 (5 tier 1) |
| of which Acts, 21 | 0 | 2 (both tier 2) |

German shared a few loanwords with English ("Migration"); Hungarian shares
none that matter. Without a Hungarian list a Hungarian monitor collects
everything and sees nothing.

Draft-list hits by area on the 586 titles: parental rights and education 22,
marriage and family 14, free speech 10, migration 8, abortion 3, sex-based
rights 2, religion 2, prostitution and exploitation 2. What it caught that
belongs: an interpellation on making the abortion pill available (I/184),
the Fidesz-KDNP resolution rejecting the EU Migration Pact (H/179), the bill
abolishing the Sovereignty Protection Office (T/123), the chemical-castration
bill for paedophile offenders (T/573), questions on same-sex marriage (I/133),
on sex education and parents' rights (I/94), on the "Pride instead of
procession" row (A/77 and repeats), on pro-life groups shut out of a
ministry consultation (K/463), on keeping faith-and-ethics teaching (I/344).

### What the first cut missed, and why (fixed in the list below)

Measured misses, each now covered:

- **Hungarian stems change.** `védelem` (protection) becomes `védelm-`
  before a suffix: "gyermekvédelem" but "gyermekvédelmi". A stem of
  `gyermekvédelm*` missed H/58, the inquiry committee into the
  child-protection crisis. Every `-védelem` term is now `-védel*`. This is
  the Hungarian equivalent of the German `*` lesson, and it will recur
  (`-alom/-alm-`, `-elem/-elm-`, vowel-dropping stems).
- **T/294**, a bill banning symbols "referring to sexual and gender
  orientations" (the rainbow-flag ban): "szexuális és nemi irányultságokra"
  splits the phrase the list carried. Now `nemi irányultság*` plus a guarded
  `irányultság*`.
- **T/48**, protecting children from the harms of digital devices: now a
  guarded `digitális eszköz*`.
- **T/122**, curbing "hate-inciting" political advertising (enacted): now
  `gyűlöletkelt*`.
- Media law (T/200), the new public-media foundation (H/394) and the public
  education omnibus (T/340): now tier 2.

### Measured noise

- `család*` (family) at tier 2 caught "the Prime Minister and his family"
  (I/349). Replaced by `családok*`, `családi*`, `családügy*` and friends.
- `gyermekvédel*` is the child-welfare SYSTEM (residential care, the
  2024 Bicske pardon scandal that brought down a President, pay for care
  workers). It is high-volume in term 43 (8 papers). It stays tier 2: the
  scandal is about abuse of children in state care, which our audience
  reads, but most items are workforce and budget.
- Family benefits (CSOK, babaváró, GYED, GYES, the mothers' income-tax
  exemption) are tier 1 in the draft and are the single biggest Hungarian
  family-policy fight under the new government. Christopher should confirm
  they are our ground at that weight (see Waiting on Chris).

### Constitutional amendments

Term 43 has already passed **two amendments to the Fundamental Law**
(T/51, the sixteenth; T/324, the seventeenth, which the gazette shows is
being worked through other legislation as terminology changes, e.g. SZTFH
decree 10/2026 citing it). Their titles carry no subject ("Magyarország
Alaptörvényének tizenhetedik módosítása"), so no term can catch them. The
amendments of the previous terms are exactly CitizenGO ground: the ninth
(2020: "the mother is a woman, the father is a man"), the fifteenth (2025:
a person is a man or a woman; a child's right to physical, mental and moral
development overrides every other right but life; the basis of the Pride
ban). A two-thirds TISZA majority may amend or reverse them. **Proposal:
every paper whose title begins "Magyarország Alaptörvényének" goes to triage
with a minimum score of 2**, as a collector rule rather than a term, and is
read in full. Nothing else in Hungary is as likely to move our ground in one
vote.

## What Hungary publishes

| Source | What | Key? | Works for us? |
|---|---|---|---|
| parlament.hu W-API | members, votes by name, papers, events, sittings, speeches, committees | **personal token, free, by email** | **Not tested: CAPTCHA wall** (above) |
| parlament.hu web pages (szavazások, irományok, napirend, ülésnaplók) | the same, as HTML; agenda; verbatim record | no | **No: CAPTCHA wall, robots.txt included** |
| Magyar Közlöny, magyarkozlony.hu | official gazette: Acts, decrees, OGY resolutions, Constitutional Court (AB) decisions, presidential (KE) decisions | no | **Yes.** RSS `https://magyarkozlony.hu/feed` (100 items, all official journals, each with `mag:type`, `mag:serial`, `mag:year` and a PDF enclosure); `robots.txt` is `Disallow:` (empty). 55 Magyar Közlöny issues 20 July to 8 October 2026, 1,646 pages, 21.0 MB, fetched in 176 s at one per 2 s. PDFs have a clean text layer and a "Tartalomjegyzék" (contents) on page 1. In those issues: at least 21 Acts, 35 OGY resolutions, 5 AB decisions, 79 government decrees. No votes, so it is the "became law" leg only. |
| Wikidata SPARQL | members, party, term | no | **Yes.** 203 people hold "member of the National Assembly of Hungary" (Q17590876) with a start in 2026 and term "2026–2030-as parlamenti ciklus": TISZA 142, Fidesz 47, KDNP 8, Mi Hazánk 6 (replacements included). |
| njt.hu (Nemzeti Jogszabálytár, consolidated law) | in-force text of every law | no | **No from here: TCP reset after the TLS handshake**, every request. Not needed for Phase 1. |
| karzat (third party, GitHub) | derived tables of every vote since 1990 | no | Stale (28 August) and its site is down; useful for measurement and as a cross-check, not as a feed. |
| K-Monitor parldata (parlament.k-monitor.hu) | debates front-end | n/a | Front-end repository only; not a data source. |
| alkotmanybirosag.hu, kormany.hu | Constitutional Court, government | no | Both answer (301 and 200). Not probed further; AB decisions already arrive through the gazette. |

## Proposed phasing

**Phase 0 (needs nothing): the gazette leg.** A `tools/hu_gazette.py` that
reads the Magyar Közlöny RSS weekly, fetches only new issues, extracts the
contents page and stores each Act, OGY resolution and AB decision with its
official number (`2026. évi LVI. törvény`, `22/2026. (V. 27.) OGY
határozat`) as the key. It sees what became law, not who voted. Worth
building only if the token is refused or delayed for weeks: on its own it
reports a week late and without positions.

**Phase 1 (needs the token): `tools/hu_rollcalls.py`.** Weekly, day by day
since the last run: `szavazasok` for the week, `szavazas` for each new vote
(positions by name), `iromany` for every paper a vote names (joined by paper
number, e.g. `T/324`, **never by title**: a Hungarian vote often has no
title of its own, as in the US), `iromanyok` for new papers, `kepviselok`
for the roster. Store in `hu_members`, `hu_papers`, `hu_divisions`,
`hu_votes` (schema in a `src/hu_store.py`, declared in `db.TABLES`), with
the majority rule and the six positions kept as the record gives them.
Expected load: about 30 requests a sitting week. The weekly runs on the
Mini first, Wednesday early morning London (the House sits Monday and
Tuesday), with `.github/workflows/hu-weekly.yml` as the backup, gated by
`mini-check` with `HU_WEEKLY`, as `au-weekly.yml` is. The token goes in
`~/runner/env` on the Mini and as an Actions secret, never in the repo.

**Phase 2:** speeches (`felszolalasok`), passage-matched as Germany's are;
committee agendas; the gazette leg as the promulgation check.

**Later: regions.** Hungary is unitary. Below the Országgyűlés sit 19
county assemblies (vármegyei közgyűlések) and the Budapest General Assembly
(Fővárosi Közgyűlés), plus 23 cities with county rights. They pass local
decrees, not laws, and publish on their own sites. Not scoped.

## Proposed Hungarian term list (v0.1, for approval)

AI draft, measured on the corpora above, **not read by a Hungarian speaker**.
Same thirteen areas and keys as the English and German files. A measuring
copy sits in the local probe archive
(`data/raw/hu-probe-2026-10-09/taxonomy-hu-draft.yaml`); on approval it
becomes `docs/keyword-taxonomy-hu.md` and is generated into
`config/taxonomy-hu.yaml` with `tools/generate_taxonomy.py --lang hu`.

### Matching rules for Hungarian

- **Almost every term needs a trailing `*`.** Hungarian is agglutinative:
  `abortusz`, `abortuszt`, `abortuszról`, `abortusztabletta`. A bare noun
  matches only its dictionary form.
- **Stems alternate** (`védelem` / `védelm-`): cut the stem before the
  alternating vowel (`gyermekvédel*`).
- **Never bare: `nem`** (both "sex" and "not"), `meleg` ("gay" and "warm"),
  `élet` (life, inside `életmód`, `életpálya`), `család`, `gyermek`, `jog`,
  `egyház`, `védelem`. These go in the global exclusions and appear only in
  phrases.
- **Accents are letters.** `válás` (divorce) and `választás` (election)
  differ by an accent; the filter keeps accents, so terms must be typed with
  them.
- All-caps acronyms (`LMBT`, `CSOK`, `GYED`, `GYES`, `NMHH`, `NAT`, `IVF`,
  `DSA`) match case-sensitively, which is correct here.

### Mergeability

Hungarian is an official language only in Hungary (and in Vojvodina and
some Romanian and Slovak municipalities, whose legislatures we do not
monitor), so no parallel scope shares this list today. Terms marked **[HU]**
are Hungarian legal or institutional names; the rest are general Hungarian
and would serve a Hungarian-language text from anywhere.

### The list

**1 Abortion.** Tier 1: `abortusz*`, `terhességmegszakítás*`,
`terhesség-megszakítás*`, `magzati élet*` (Act LXXIX of 1992 "a magzati élet
védelméről" [HU]), `magzatvédel*`, `magzati szívhang*` (the 2022 heartbeat
decree [HU]), `fogantatás*` (Fundamental Law Art. II: life protected "from
conception"), `abortusztablett*`, `abortuszpirul*`, `Mifegyne`,
`mifepriszton*`, `életvédő*` (pro-life, the movement's own word). Tier 2:
`magzat*`, `reproduktív jog*`, `reproduktív egészség*`, `babamentő
inkubátor*` [HU], `inkubátor*`, `koraszülött*`, `várandósgondoz*`,
`születendő gyermek*`, `méhen belül*`, `prenatális*`, `magzatdiagnosztik*`.

**2 Assisted dying.** Tier 1: `eutanázi*`, `asszisztált öngyilkosság*`,
`asszisztált halál*`, `orvosi segítséggel történő`, `méltó halál*`,
`önrendelkezés az élet végén`, `életvégi döntés*`, `Karsai Dániel*` (the
2023-24 Constitutional Court and Strasbourg case [HU]). Tier 2:
`palliatív*`, `hospice*`, `életfenntartó kezelés*`, `ellátás
visszautasítás*` (refusal of treatment, Health Act s.20 [HU]),
`öngyilkosság-megelőzés*`, `öngyilkosságmegelőzés*`, `élet végén`,
`haldokló*`.

**3 Gender medicine and children.** Tier 1: `nemátalakító*`, `nemváltó
műtét*`, `nemi átalakít*`, `pubertásblokkol*`, `pubertásgátl*`, `nemi
diszfóri*`, `nemi inkongruenci*`, `detranzíci*`. Tier 2, guarded to
children: `hormonterápi*`, `nemi identitás*`, `tranzíci*`.

**4 Conversion practices.** Tier 1: `konverziós terápi*`, `konverziós
gyakorlat*`, `konverziós kezelés*`, `reparatív terápi*`, `átnevelő terápi*`.
Tier 2: `lelkigondoz*` (pastoral care) guarded with konverziós / tilalom /
szexuális irányultság.

**5 Sex-based rights.** Tier 1: `születési nem*` (sex at birth: the 2020
registry law and the 2025 amendment [HU]), `nem megváltoztatás*`,
`nemváltoztatás*`, `nem módosítás*`, `nemi hovatartozás*`, `biológiai nem*`,
`transznemű*`, `transz személy*`, `interszex*`, `nembinár*`, `nem binár*`,
`genderideológi*`, `gender-ideológi*`, `társadalmi nem*`, `isztambuli
egyezmény*` (Parliament refused ratification in 2020 [HU]), `férfi vagy nő`,
`LMBT*`. Tier 2: `homoszexualit*`, `homoszexuális*`, `szexuális
irányultság*`, `nemi irányultság*`, `irányultság*` guarded, `nemi
identitás*`, `egyenlő bánásmód*`, `Egyenlő Bánásmód Hatóság*` [HU, abolished
2021], `nők elleni erőszak*`, `kapcsolati erőszak*`, `femicid*`,
`nőgyilkosság*`, `női sport*` guarded.

**6 Parental rights and education.** Tier 1: `gyermekvédelmi törvény*` (the
2021 "child protection law", Act LXXIX of 2021 [HU]), `gyermekvédelmi
népszavazás*` (the 2022 referendum [HU]), `pedofilellenes*`, `pedofil
bűnelkövető*` (the 2021 law's own title [HU]), `szexuális nevelés*`,
`szexuális felvilágosítás*`, `érzékenyítő*`, `érzékenyítés*` (the
"sensitisation" programmes the 2021 law restricts in schools), `szülői
jog*`, `szülők joga*`, `nevelési jog*`, `otthonoktatás*`, `magántanuló*`,
`egyéni munkarend*` (home-education status [HU]), `testi, szellemi és
erkölcsi fejlődés*` and `megfelelő testi, szellemi` (the 2025 amendment's
words [HU]), `Pride*`. Tier 2: `gyermekvédel*`, `Nemzeti alaptanterv*` and
`NAT` (national curriculum [HU]), `tankönyv*`, `hit- és erkölcstan*` [HU],
`köznevelés*`, `közösségi média*` guarded to children, `mobiltelefon*`
guarded to school, `digitális eszköz*` guarded to children,
`korhatár-ellenőrzés*`, `életkor-ellenőrzés*`, `életkor-ellenőrző*`,
`kiskorúak védel*`, `gyermekek védel*`, `gyermekjog*`, `tankötelezettség*`.

**7 Free speech, privacy and civil liberties.** Tier 1: `szólásszabadság*`,
`véleménynyilvánítás szabadság*`, `véleménynyilvánítási szabadság*`,
`sajtószabadság*`, `gyűlöletbeszéd*`, `gyűlöletkelt*`, `közösség elleni
uszítás*` (Criminal Code s.332 [HU]), `rémhírterjesztés*` (scaremongering
offence [HU]), `Szuverenitásvédelmi Hivatal*` and `szuverenitásvédel*` (the
2023 Sovereignty Protection Act and Office [HU]), `közélet átláthatóság*`
(the 2025 foreign-funding bill [HU]), `külföldről támogatott szervezet*` (the
2017 NGO law [HU]), `cenzúr*`, `Pegasus*`, `kémprogram*`, `gyülekezési
jog*`, `gyülekezési törvény*`, `gyülekezési szabadság*` (the Pride ban runs
through the Assembly Act [HU]), `arcfelismer*` (facial recognition, used
against Pride attendees), `digitális szolgáltatásokról szóló`, `DSA`. Tier
2: `dezinformáci*`, `álhír*`, `gyűlöletbűncselekmény*`,
`gyűlölet-bűncselekmény*`, `megfigyel*`, `adatvédel*`, `titkos
információgyűjtés*`, `médiaszabályoz*`, `médiaszolgáltatás*`, `közmédia*`,
`Médiatanács*` and `NMHH` [HU], `politikai reklám*`, `platformszolgáltató*`,
`online platform*`, `chatkontroll*`, `külföldi befolyás*`, `külföldi
támogatás*`, `civil szervezet*`.

**8 Freedom of religion or belief.** Tier 1: `vallásszabadság*`,
`lelkiismereti és vallásszabadság*`, `lelkiismereti szabadság*`, `egyházi
törvény*`, `egyháztörvény*` (the 2011 Church Act [HU]), `bevett egyház*`,
`elismert egyház*`, `nyilvántartásba vett egyház*` (its tiers of
recognition [HU]), `keresztényüldözés*`, `üldözött keresztény*`,
`keresztények üldözés*`, `Hungary Helps` (the state programme for persecuted
Christians [HU]), `istenkáromlás*`, `vallási közösség*`, `vallási
kisebbség*`, `keresztény kisebbség*`. Tier 2: `egyházi*`, `egyház*`,
`hitoktatás*`, `hitélet*`, `vallási jelkép*`, `keresztény kultúr*` (the 2018
amendment's "Christian culture" [HU]), `zsidó közösség*`, `antiszemitizmus*`,
`iszlám*`, `muszlim*`, `lelkész*`.

**9 Marriage and family.** Tier 1: `házasság*`, `egy férfi és egy nő`
(Fundamental Law Art. L [HU]), `anya nő, az apa férfi` (2020 amendment
[HU]), `élettársi kapcsolat*`, `bejegyzett élettárs*` (registered
partnership [HU]), `azonos nemű*`, `örökbefogad*` (adoption, restricted to
married couples in 2020), `családtámogatás*`, `családpolitik*`,
`családvédel*`, `Családvédelmi Akcióterv*` [HU], `babaváró*` [HU], `CSOK`
and `családi otthonteremtési kedvezmény*` [HU], `családi adókedvezmény*`,
`gyermekgondozási díj*`, `GYED`, `GYES` [HU], `gyermeknevelési támogatás*`,
`családi pótlék*`. Tier 2: `családok*`, `családi*`, `családügy*`,
`családbarát*`, `sokgyermekes*`, `nagycsalád*`, `demográfi*`,
`népességfogy*`, `gyermekvállalás*`, `édesanyá*`, `anyák*`, `szülési
szabadság*`, `apasági szabadság*`, `gyermekgondozás*`, `gyermektartás*`,
`szülői felügyelet*`, `válás*`, `kapcsolattartás*`.

**10 Surrogacy and embryology.** Tier 1: `béranyaság*`, `dajkaterhesség*`,
`helyettesítő anyaság*`, `embrió*`, `lombik*` (IVF, colloquial; the state
took the clinics over in 2019 [HU]), `mesterséges megtermékenyítés*`,
`asszisztált reprodukci*`, `reprodukciós eljárás*`, `humán reprodukci*`,
`petesejt*`, `ivarsejt*`, `spermadonáci*`, `őssejt*`, `klónoz*`,
`génszerkeszt*`, `méhen kívüli megtermékenyítés*`, `IVF`. Tier 2:
`meddőség*`, `termékenység*`, `reprodukciós*`, `Humánreprodukciós*` (the
National Human Reproduction Institute [HU]).

**11 Migration.** Tier 1: `migráci*`, `migráns*`, `bevándorl*`,
`menedékjog*`, `menekült*`, `határzár*`, `tranzitzón*` [HU],
`illegális határátlép*`, `migrációs paktum*`, `embercsempész*`,
`kitoloncol*`, `kiutasít*`. Tier 2: `vendégmunkás*` (guest workers, a live
term-43 fight), `harmadik országbeli*`, `idegenrendészet*`, `Országos
Idegenrendészeti*` [HU], `tartózkodási engedély*`, `letelepedés*`,
`határvédel*`, `határőrizet*`, `kvót*` guarded, `áttelepítés*`.

**12 Prostitution, trafficking and sexual exploitation.** Tier 1:
`prostitúci*`, `prostituált*`, `emberkereskedelem*`, `emberkereskedő*`,
`kéjelgés*` [HU offence], `szexmunk*`, `szexuális kizsákmányol*`,
`gyermekpornográf*`, `gyermekek szexuális*`, `szexuális bántalmaz*`. Tier 2:
`pornográf*`, `pedofil*`, `szexuális visszaélés*`, `szexuális erőszak*`,
`szexuális zaklatás*`, `kényszermunk*`, `Nemzeti Koordinátor az
emberkereskedelem*` [HU]. NOT used: `kerítés` (pimping, but also "fence")
and `futtatás` (pimping, but also "running").

**13 Organ donation.** Tier 1: `szervadományoz*`, `szervátültet*`,
`szervdonáci*`, `szervdonor*`, `transzplantáci*`, `feltételezett
beleegyezés*` (presumed consent, Hungary's system), `agyhalál*`,
`szervkereskedelem*`, `szerv- és szövetátültet*`. Tier 2:
`szövetadományoz*`, `donor*`, `halott ember szerv*`.

**Global exclusions:** `nem`, `család`, `élet`, `gyermek`, `jog`, `egyház`,
`védelem`.

## Shared files touched

**None.** No collector was built, so `src/db.py`, `tools/coverage.py`,
`.github/workflows/alert.yml` and every other shared file are untouched.
The only new file is this one. When Phase 1 is built it will need, as for
Australia: `db.TABLES` and `db.init_db` (the `hu_*` tables),
`tools/coverage.py` (`PIPELINES`, `FEEDS`, `PIPELINE_FEEDS`,
`AWAITING_FIRST_RUN`), and the `alert.yml` workflow list.

One action outside this branch: `probe-hosts.yml` was dispatched once on
`main` (run 37881481912, read-only, no commit) to ask parlament.hu from a
runner IP. The raw probe archive is local to this worktree
(`data/raw/hu-probe-2026-10-09/`, git-ignored as all of `data/raw` is): the
CAPTCHA page and headers, the gazette RSS, one gazette PDF, the contents
extracts of 55 issues, the Wikidata member query and the measuring copy of
the term list.

## Waiting on Chris

1. **The W-API token.** Register by email to `api-reg2@parlament.hu`
   (address from karzat's `.env.example`; parlament.hu's own page could not
   be read to confirm it). The token is personal and every request is
   logged by the Office of the National Assembly. **Whose name it is in is
   your call**: CitizenGO is a known actor in Hungary, and the registration
   says who is reading. Once it arrives, it goes in `~/runner/env` on the
   Mini and as an Actions secret, never in the repo.
2. **Whether the token gets through the CAPTCHA wall** is unknown until
   tried. If it does not, the fallback is to write to the Office (OGYH IT)
   asking for the API path to be exempted for our User-Agent; that is a
   message in your name, so it waits for you.
3. **Approve the term list above**, ideally after a Hungarian reader has
   looked at it (does CitizenGO have one?). Specific calls:
   - family benefits (CSOK, babaváró, GYED, GYES, the mothers' tax
     exemption) at tier 1 in area 9, or tier 2?
   - the child-welfare system (`gyermekvédel*`, 8 papers in term 43): in at
     tier 2 as drafted, or out?
   - the Pride and assembly-ban terms: area 6 (children) as drafted for
     `Pride*`, area 7 (assembly) for the Assembly Act, or both?
   - civil-society and foreign-funding laws (Sovereignty Protection Office,
     the 2025 transparency bill) in area 7 as drafted?
4. **Constitutional amendments: approve the rule** that every paper titled
   "Magyarország Alaptörvényének ..." is triaged at minimum score 2 and read
   in full.
5. **Interpellation votes:** count the vote on accepting a minister's reply
   as a division on our ground when the interpellation is? Of the 17
   measured votes on our ground, 10 are interpellation votes; the other 7
   are on bills, resolutions and reports.
6. **Phase 0:** build the keyless gazette collector now, or wait for the
   token? Recommendation: wait two weeks for the token first.
7. **karzat's derived data (CC BY 4.0):** may it be used to backfill term
   43 from 9 May to the token's first run, with attribution? The record
   underneath is the House's own.

## Decisions of 10 October 2026 (applied at the countries merge)

Recorded in `docs/country-decisions-2026-10-10.md`. Shared: accents fold and non-ASCII letters are word characters in the filter (X3); member positions are stored for every vote (X15); the AI judge stays off (X16).

Applied on the `countries` branch:

- Term list approved (HU3, HU4 constitutional amendments always triaged, HU5 interpellation votes count); `config/taxonomy-hu.yaml` generated, ready for the collector.

Later phases and items for Chris (not built at the merge):

- Phase: the gazette collector (HU6, build now). **Built 10 October 2026, branch `hu-gazette`**: see "Phase 0, as built" below.
- W-API token registration (HU1, name to confirm) and a letter to the Office if the CAPTCHA persists (HU2): Chris. The CAPTCHA is never solved or bypassed.
- karzat's CC BY data with attribution (HU7) when the collector is written.
- Member profiles (handover item 3, built 10 October 2026, branch `parity-profiles`): `profiles/hu/` from the store each weekly run (`tools/member_profiles.py hu`, src/member_profiles.py): party, chamber, constituency, every recorded position on a vote on our ground as the edition classifies it, verbatim, with the basis of the party at the vote; no verdicts, no DM. Votes come from karzat (9 May to 28 August 2026), with its attribution.

## Phase 0, as built (10 October 2026, branch `hu-gazette`)

- **Collector:** `tools/hu_gazette.py`, tables `hu_gazette_issues` and
  `hu_gazette_entries` (`src/hu_store.py`, declared in `db.TABLES`). Reads
  the RSS feed (Magyar Közlöny issues only, by `mag:type`), and on the first
  run walks the front-page listing (`magyarkozlony.hu?page=N`, ten journals
  a page) back to the start of the term, 9 May 2026, because the feed holds
  only about eleven weeks. Each new issue's PDF is fetched once (one request
  every 2 s, the repo's UA), archived to `data/raw/<date>/hu-gazette_*`, and
  its contents page read with the stdlib reader `src/sv_pdf.py`, extended
  for InDesign PDFs (nested resource dictionaries, a bare CR before
  `endstream`, the Hungarian ő and ű in a font's own `/Differences`).
- **Keys:** the official designation, verbatim ("2026. évi LVI. törvény",
  "62/2026. (IX. 22.) OGY határozat"); an amendment to the Fundamental Law
  is its heading with its date; the consolidated text of the Fundamental
  Law, which recurs, is keyed on its issue.
- **Classification:** taxonomy-hu on the Hungarian TITLE only (accents fold,
  X3). The designation is left out because "NMHH rendelet" would file every
  telecoms decree. **HU4 applied:** an amendment is stored with rule `HU4`
  and shown as watched whatever its words. **A taxonomy fix for Chris:**
  with accents folded, `válás*` (divorce) matches "választás" (election);
  both of its hits in the term's gazette were elections. **Fixed at the
  source, 10 October 2026 (taxonomy-hu v0.2, branch `hu-karzat`):**
  `válás*` is replaced by its explicit forms (válás, válást, válási*,
  válásá*, válások*, válásr*, ...), none of which folds to "valasz", so
  neither "választás" (election) nor "válasz"/"választ" (answer, the word in
  every interpellation-answer vote) matches; a veto on `választ*` would have
  missed "válasz". The collector's `FALSE_FRIENDS` guard is gone. Measured
  on the backfill: the two election entries stay off area 9, nothing else
  changed, and the divorce forms still match.
- **Backfill measured** (laptop, 9 October 2026, scratch store, not
  published; the Mini's first scheduled run makes the real one): 108
  issues from No. 44 of 9 May to No. 151 of 9 October, 736 contents
  entries, every contents page read (after three layout fixes: the title's
  first letter left of the tab, a page number without its tab, the
  consolidated Fundamental Law). By type: 171 government resolutions, 153
  presidential (KE) decisions, 117 ministerial decrees, 110 government
  decrees, 61 Prime Minister's decisions, 55 OGY resolutions, 47 Acts, 5 AB
  decisions, 2 amendments to the Fundamental Law (the sixteenth, 15 June,
  paper T/51; the seventeenth, 13 July, paper T/324), 15 others. 41 on our
  ground (2 under HU4). Of those the edition would show 31 over the term:
  migration items are stored but never shown, appointments (KE, ME) are
  left out, and the noise rules drop 3 telecoms decrees.
- **Edition:** `src/editions/hu.py` ("Laws" and "Gazette notices", the
  Hungarian title verbatim, an English takeaway built from the designation
  and the title's legal formula, never a model), the standing notice that
  bills and votes await the token, `config/edition-noise-hu.yaml`,
  `config/edition-mute-hu.yaml`, `config/watchlist-hu.yaml` (the two
  amendments, Acts XX and XXIV of 2026, and the term's known papers for
  phase 1). DM to Chris alone. Sample: `editions/hu-monitor-2026-10-09.md`.
- **Schedule:** `hu-weekly`, Wednesdays 03:00 London on the Mini; GitHub
  backup Wednesdays 03:00 and 05:00 UTC, gated by `mini-check` with
  `HU_WEEKLY` (docs/mac-mini.md).

## HU7: karzat's data, how it would be loaded (the plan; built, see below)

karzat publishes a downloadable open dataset: its derived tables are files
in its GitHub repository, `data/derived/` (licensed CC BY 4.0 there; code
MIT), among them `votes_index.json` (every vote), `votes_positions.json`
(positions by member), `iromany_records.json` (papers), `mps.json`
(members) and `committees.json`, plus per-vote CSV and JSON on its site
(down on 9 October). Loading them reads only those files from GitHub, never
parlament.hu. When phase 1 is built:

- A one-off `tools/hu_karzat_backfill.py`, run as a Mini backfill job,
  reads those files at a pinned commit, keeps term 43 (from 9 May 2026 to
  the data's end, 28 August 2026) and writes `hu_members`, `hu_papers`,
  `hu_divisions` and `hu_votes`, keyed exactly as the W-API would (paper
  number, vote timestamp), with `source = 'karzat@<commit>'` on every row.
- The W-API's first run overwrites any karzat row it also returns: the
  House's record wins; karzat fills only the gap before the token.
- Attribution, wherever such a row is shown: "Votes before <date> from
  karzat (github.com/abognar-git/karzat), CC BY 4.0, derived from the
  Országgyűlés's record", in the edition's Coverage and in the store's
  provenance.
- Karzat's own caveat stands: the underlying record conveys no rights,
  which is why it is a bridge to our own token, not a substitute.

## HU7, as built (10 October 2026, branch `hu-karzat`)

- **Loader:** `tools/hu_karzat_backfill.py`, run by hand on the Mac Mini
  through `jobs/hu-karzat-backfill.sh` (docs/mac-mini.md; no plist, no
  workflow: the source is static). It asks the GitHub API for karzat's
  newest commit touching `data/derived/` (or takes `KARZAT_COMMIT`), reads
  `votes_index.json`, `votes_positions.json`, `iromany_records.json` and
  `mps.json` at that commit from raw.githubusercontent.com through
  `src/http.py`, archives them, and loads the term from 9 May 2026. Never
  parlament.hu, never karzat's site.
- **Tables** (`src/hu_store.py`, declared in `db.TABLES`): `hu_members`
  (p_azon), `hu_papers` (paper number, 'T/324'), `hu_divisions` (the vote's
  timestamp, '2026.07.13.18:19:08', as the W-API keys it), `hu_votes`
  (vote, member: the record's own position and the group at the vote),
  `hu_sources` (one row per load: commit, licence, attribution, window,
  counts). Every row has `source = 'karzat@<commit>'` and `as_of`. A vote's
  motion ('324/14', the consolidated text) is joined to its paper by the
  paper's number in the term, never by title. karzat's positions name
  members by p_azon (201 of 201 checked against `mps.json`). Upserts only,
  so a rerun (or a karzat update) is safe; a row from any other source
  (the W-API, later) is never overwritten.
- **Rules:** taxonomy-hu on the paper's title; a vote takes its paper's
  areas. HU4: every paper titled "Magyarország Alaptörvényének ...
  módosítása", and every vote on it, carries `rule = 'HU4'` and is shown
  whatever its words. HU5: a vote on accepting a minister's answer to an
  interpellation carries `rule = 'HU5'` and counts, on our ground when the
  interpellation is. Procedural votes (urgency, the exceptional procedure,
  departures from the standing orders, hearing an out-of-scope amendment)
  are left out by `config/edition-noise-hu.yaml` unless watched or HU4.
- **Attribution (CC BY 4.0):** "Votes, papers and members before the
  parliament's own feed from karzat (github.com/abognar-git/karzat, open
  data under CC BY 4.0), derived from the Országgyűlés's record", in
  `hu_sources`; a line on every karzat-derived item in an edition, the full
  attribution with the data's date and commit under Coverage whenever such
  an item is shown, and in the standing notice and the DM's second line
  while karzat's rows are in the store.
- **Edition:** "Recorded votes" (tally, the majority needed, the record's
  words for the motion and result, the split by group at the vote, members
  against their group's majority; a bill's amendments and final vote as one
  group), "New on our ground" (bills, resolutions, reports) and "Questions"
  (interpellations, written and urgent questions), each only in the week of
  its own date: after 28 August the weekly editions carry the gazette
  alone. The one-off read, "since 9 May", is
  `tools/hu_karzat_backfill.py --summary`; the Mini job writes it to
  `editions/hu-karzat-backfill.md`.
- **Measured** (laptop, 10 October 2026, commit 4f932a3a0513 of 3 September
  2026, into a scratch copy of the gazette backfill store; not published):
  201 members, 586 papers (71 bills), 272 votes from 9 May to 28 August
  2026 (266 by name, 5 secret ballots, 1 quorum call), 53,084 positions,
  every member code placed and every motion joined to its paper. On our
  ground: 65 papers and 48 votes (8 under HU4, 12 interpellation answers
  under HU5; migration included, which is stored but not shown). The
  summary shows 43 votes, 18 bills and resolutions and 33 questions; 3
  procedural votes are left out.
- **Cross-checked against the gazette:** all 54 promulgated bills and
  resolutions agree with the gazette store (issue, date, and the Act's
  designation where karzat gives one). The two amendments: the sixteenth,
  T/51, passed 15 June 2026 by 135 to 50 with 6 abstaining (two-thirds of
  all MPs needed, 133), promulgated in No. 74 of 19 June, whose heading is
  dated 15 June; the seventeenth, T/324, passed 13 July 2026 by 139 to 6
  (motion 324/14, Fidesz and KDNP not voting), promulgated in No. 92 of 18
  July, heading dated 13 July. Acts XX (T/122, passed 23 June, published 26
  June) and XXIV (T/123, 30 June, 30 June) agree too. The watchlist's
  earlier "promulgated 15 June" and "13 July" were the vote dates, now
  corrected.

## 5CA and stance sign-off (built 10 October 2026, branch `parity-5ca`)

Phase list: **done** (docs/5ca-notes.md, "The new country editions"). `config/hu_stance.yaml` holds 2 bill direction(s) (Claude's drafts from the watchlist) and 24 vote reading(s): 2 with proposed values, 1 procedural, 21 need reading, 0 confirmed. Guide: `docs/5ca-hu-readings.md`; confirm with `python3 tools/country_5ca.py --cc hu --sign-from-doc --by NAME`. Sheets (`data/5ca/hu-5ca-*.csv`) appear only once a reading is confirmed. Waiting on Chris: who signs for Hungary (`config/stance_signers.yaml`). karzat records only (9 May to 28 August 2026) until the W-API token arrives; members are matched by name.

Which to sign first (11 October 2026, src/shortlist5ca.py): `docs/5ca-hu-shortlist.md` ranks the 24 waiting readings (decisive votes on watched bills, close or split votes, a meaning line ready, campaigns and briefs, recent first; procedural, near-unanimous and amendment votes sink) with each one's exact sign-off command, rewritten every Sunday; the weekly stance digest leads with its top 5. Top on 11 October: `2026.06.23.10:44:38` (2026-06-23, a vote on the whole text; the decisive one; this year). It confirms nothing.

Posting to Chris (11 October 2026, src/country5ca_post.py, branch `ukp3-5ca-post`): `python3 tools/country_5ca_post.py --cc hu [--area N] [--to canvas|dm|both] [--dry-run]` renders each chamber and area's 5CA from CONFIRMED readings only and sends it to Chris alone, as a canvas shared with his user id (never a channel) and/or a DM; a rerun rewrites the same canvas in place (`data/5ca/country-post-state.json`). The Sunday judge job refreshes the canvases whose confirmed readings changed (`--refresh`); with none confirmed it sends nothing.


## Debate packs (built 10 October 2026, branch `camp-debate-packs`)

A manual command, like the UK and German packs; no scheduled job:

    python3 tools/country_debate_pack.py --country hu --date YYYY-MM-DD --list
    python3 tools/country_debate_pack.py --country hu --date YYYY-MM-DD --item T/51 [--speakers "Name; Name"]
    python3 tools/country_debate_pack.py --country hu --date YYYY-MM-DD --find "<words of the title>"
    python3 tools/country_debate_pack.py --pack data/packs/hu-<date>-<slug> --onside

It writes `data/packs/hu-<date>-<slug>/`: `pack.md` and `checklist.md` in Hungarian (the frame is
translated in `src/debatepack_i18n.py`; titles, names and positions stay the source's own words),
`members.csv`, `pack.json`, and an English `README.md`. It reads the store only (the item through
this country's edition classification, votes by ID), fetches nothing and calls no AI. Members: every member's recorded position on the bill's decisive votes (final, rejection) and on the latest watched or tier-1 votes on the same areas, the split by group, and the members who broke with their group's majority (arithmetic on the record, never a stance). Votes are karzat's records (9 May to 28 August 2026) until the W-API token arrives (HU1).
Agenda slot: not collected for this country yet; the pack says so. Likely speakers: no source here publishes a speakers' list ahead, so they are named by
hand with `--speakers` (matched to the member list) once known. Placements come only from
readings confirmed in `config/hu_stance.yaml`; none is confirmed yet, so every pack shows
"jóváhagyásra vár" (awaiting sign-off) and places nobody. See docs/debate-pack-social.md, "New
countries".

## Vote meanings (built 11 October 2026, branch `ukp-meanings`)

What a Yes and a No meant, in English, for every watched and tier-1 vote (src/vote_meanings.py): rules first, then the free session judge in the Sunday editions-session-judge job after the editions' scores, within the same ~100 items a week; stored per division in `vote_meanings`; a person overrides any line in `config/vote-meanings-hu.yaml`. Shown in the edition, vote briefs, profiles, debate packs and docs/5ca-hu-readings.md. On the store of 11 October 2026: 24 watched or tier-1 votes, 16 with an English rule line, 3 whose rule line quotes the source (offered to the session judge), 5 the rules cannot read. Sample: [docs/vote-meaning-samples/hu.md](vote-meaning-samples/hu.md).

## Vote page, vote tracker and bill timelines (11 October 2026, branch `ukp-vote-pages`)

- `partner_site/hu-votes.html` (UK feature parity, `tools/make_country_votes.py`, src/country_votes.py), a step of `jobs/editions-session-judge.sh` (Sundays 16:45 London, Mini only; Monday's deploy ships it, behind the partner passphrase): the votes on our ground as the edition classifies them, latest 300 listed, each with the store's tally and result in the chamber's words, the split by party or group, who voted against their group's majority (recorded positions with the party at the vote only; the non-attached never counted, #80) and every member's position verbatim, with a member search. Party: the faction the karzat record names (9 May to 28 August 2026 only, until the W-API token).
- Records only: no vote is labelled for or against our side until its reading in `config/hu_stance.yaml` is CONFIRMED; until then the page says "awaiting sign-off" and carries no direction.
- Listed in the multi-country tracker (`partner_site/votes-countries.html`); watched bills in `partner_site/bill-timelines.html` with introduction and the latest stage with its date, as the store keeps them, agenda slots (`country_agenda`) and recorded votes.

Attendance (11 October 2026, branch `ukp2-attendance`): plenary vote participation is DERIVED from the karzat votes (nem szavazott, bejelentett hiányzó, igazoltan távol, jelen nem szavazott) with its basis; no committee attendance source.

Length of service: **built, current term only** 11 October 2026 (`tools/member_service.py hu`, branch `ukp2-service`): karzat's mandate dates already in the store. Earlier terms are not read: Wikidata's query service, the other route named, is disallowed by its robots.txt. See docs/country-parity-handover.md, section 3c. **Every term since 1990 from 20 October 2026**: see "Earlier terms, as built" below.

## Government consultations and publications (gov_docs, 16 October 2026)

Reader: `src/gov_doc_sources/hu.py`, run by `tools/country_gov_docs.py hu` (framework `src/gov_docs.py`), after `tools/hu_gazette.py` in the Hungarian weekly. Tests: `tests/test_gov_docs_hu.py` on fixtures captured live (`tests/fixtures/gov_docs/hu/`). No key, no account. parlament.hu (CAPTCHA) is not touched.

**Sources used**

- **Társadalmi egyeztetés, kormany.hu** (`te`). Under Act CXXXI of 2010 each ministry publishes its draft laws and decrees for public comment, with a comment address and a deadline (usually eight days). kormany.hu's document library lists them under the category "Jogszabálytervezetek" (id 2). The site is an Angular application; its browser code reads data from `https://kormany.hu/application/` (the bundle's `apiUrl`). One call returns a hundred drafts, newest first: `GET /application/document-groups?filter={"categories":[2]}&pagination={"page":N,"itemsPerPage":100}`, each with title, lead (summary), ministry, comment e-mail, publication date (`visibleDate`) and deadline. Pages are read until one holds nothing published in the window (5 calls on 16 October). The page for people is `https://kormany.hu/dokumentumtar/<slug>`. Doc type from the title: the last of "törvény" and "rendelet" it names decides (a decree implementing an Act is a decree), then the lead; a draft Act is a `bill_draft`, a draft decree a `regulation_draft`, anything else a `consultation`.
- **Magyar Közlöny, mirrored** (`mk`): no second fetch. `hu_gazette_entries` (written by `tools/hu_gazette.py`) is re-filed for the government's instruments only: Acts and amendments to the Fundamental Law as `law`, government and ministerial decrees as `regulation`, the body "Országgyűlés", "Kormány" or the ministry's abbreviation, the URL the issue's page on magyarkozlony.hu. Government resolutions, OGY resolutions, presidential and Constitutional Court decisions stay in the gazette tables. The designation is a ref, so watchlist keys ("2026. évi XXIV. törvény") mark a row watched, and an amendment to the Fundamental Law carries "HU4" (watched whatever its words, as decided on 10 October).

**robots.txt**

- `kormany.hu`: `User-agent: *` / `Disallow: /publicapi`. The data path the site's own pages use is `/application/`, which is not disallowed. (The JSON's own field naming the item URL is called `publicApiUrl` but points under `/application/`.) Nothing under `/publicapi` is requested.
- `magyarkozlony.hu` (the collector's host): `Disallow:` (empty), as recorded above.

**Routes tried that failed**

- The document library's served HTML (`/dokumentumtar`) renders only the first ten items of all categories; its filters are not URL parameters (`?category=2`, `?categories=2`, `?page=2` all return the same ten).
- The search page (`/kereses?search=...`) renders results server-side but only the first page.
- `/sitemap.xml`, `/rss`, `/feed`, `/rss.xml`: 404.
- `/dokumentumtar/tarsadalmi-egyeztetes` is a single old (2023) item, not a list.

**Measured, live run 16 October 2026** (scratch store; the gazette tables copied read-only from the laptop's store, latest issue 13 October): te 500 drafts on 5 pages, 397 in the window, 23 on our ground, all with a closing date (19 `regulation_draft`, 2 `bill_draft`, 2 `consultation`), 3 still open; mk 207 instruments in the window, 2 on our ground (the seventeenth amendment to the Fundamental Law, watched through HU4, and 151/2026. (IX. 18.) Korm. rendelet). No gaps. 13 s.

Examples:
- "Társadalmi egyeztetés a gyermeket nevelő családok otthonfelújítási támogatásáról szóló 518/2020. (XI. 25.) Korm. rendelet módosításáról", `regulation_draft`, Vidék- és Településfejlesztési Minisztérium, closes 20 October 2026.
- "Társadalmi egyeztetés egyes magánjogi nyilvántartásokat érintő törvények módosításáról", `bill_draft`, closed 26 September 2026.
- "Társadalmi egyeztetés a javítóintézetek gyermekvédelmi rendszerbe történő visszaintegrálásáról", `consultation`, closed 11 September 2026.

## Phase 1, as built (20 October 2026, branch `hu-wapi`)

The W-API access code was issued on 20 October 2026 (the Office of the National Assembly registered the project; the Mac Mini's IP was exempted from the CAPTCHA on 14 October). Recorded in `src/robots_guard.DOCUMENTED_APIS` and docs/robots-runtime.md, "Hungary's W-API".

- **Client:** `src/hu_wapi.py`. The code comes from `HU_WAPI_TOKEN` (`~/runner/env` on the Mini, the Actions secret on GitHub) and is never printed, logged, archived or stored: `redact()` (tested) cleans every message, a failed request raises a redacted `WapiError` with its cause suppressed, replies are archived under token-free names with any echo scrubbed. A CAPTCHA or HTML answer is `Blocked`: a gap, and nothing more is asked that run. One request a second at most.
- **Collector:** `tools/hu_rollcalls.py`, a step of `jobs/hu-weekly.sh` after the gazette: `kepviselok` (members), `kepviselo` (mandate dates for members karzat lacks), `ulesnap` (sitting days, `hu_sittings`), `szavazasok` day by day (every sitting day not yet read and the last 14 again), `iromanyok` (every paper), then within its budget `szavazas` (positions by name, joined to p_azon through the members' list and the stored members; a name that joins nothing is a gap) and `iromany` (properties, events in `hu_paper_events`, promulgation). Rows carry `source = 'wapi'` and replace karzat's, keeping only what the API lacks (mandate dates, the Act number). Same classification as the karzat loader (taxonomy-hu on the title, HU4, HU5, the watchlist by paper number), now shared in `src/hu_store.py`.
- **Amendment text:** `src/amendtext_hu.py` (`tools/amendment_text.py --cc hu`): the sub-document PDF beside the paper's own (the link the W-API gives, `-NNNN.pdf`), accepted only when its own "Iromány száma" line names the same paper and sub-document (a garbled scan only when its title line is the paper's); purpose from the "Módosító javaslat" heading to "Indokolás". The PDFs answer the Mini without the CAPTCHA; robots.txt is `Disallow:` (empty).
- **Agenda:** `src/agendas/hu.py` maps the sitting days into `country_agenda`. The W-API lists sitting days as they are held, not ahead, and has no agenda service, so the week ahead is usually empty and the Coverage line says why.
- **Measured live** (Mac Mini, scratch copy of store sha d7507c6853d0 in /tmp, 20 October 2026; nothing published): 199 sitting members, 36 sitting days (9 May to 19 October), 426 votes (the 272 to 28 August agree in number with karzat's), 77 on our ground, 113 amendment votes; positions of 300 votes read in the run's budget (59,543 positions, every name placed, 0 unplaced); 887 papers, 344 with their full record (5,702 events), 86 on our ground. No gap, no CAPTCHA. The rest of the backlog (126 votes' positions, about 540 papers' records) drains on the next runs.
- **Schedule:** `JOB_TIMEOUT` 75 minutes on the Mini (was 45) and the workflow's timeout 75, for the backlog; the workflow passes `HU_WAPI_TOKEN` and installs `pypdf`.

## Earlier terms, as built (20 October 2026, branch `hu-mandates`)

Chris, 20 October 2026: "Build the kepviselo earlier-terms mandate fill". The W-API's per-member service `kepviselo` carries every mandate the member has held in every term since 1990, not only this term's, and the parliamentary group for each dated stretch. That closes the length-of-service gap above with the House's own record (no Wikidata).

- **Parser:** `src/hu_wapi.parse_mandates`: each `<valasztas>` (term `ciklus`, `megvalasztas_napja`, `valasztokerulet`, `mandatum_kezdete`, `mandatum_vege`) and each `<kepvcsop-tagsagok><tagsag>` (term, group, dates). Terms are numbered as the House numbers them (`TERM_NUMBERS`: 1990 is the 34th, 2026 the 43rd). How a seat was won is read off its name (`MANDATE_KINDS`): `egyeni` ('Vas 2. OEVK'; the record names the 1990-2014 constituencies 'OEVK' too, by their own numbering then), `teruleti_lista` (a county list, to 2014), `orszagos_lista`, `nemzetisegi_lista`; anything else is kept verbatim with no kind and reported as a gap. Pay, asset declarations, schooling and languages in the same record are not read.
- **Store:** `hu_mandates` (one row a mandate, keyed member, term, start) and `hu_group_spells` (member, term, start, group), rewritten whole for a member at each read; `hu_members.mandates_read` and `mandates_found`. The current term's mandate also sets `hu_members.mandate_from/to/kind` (the W-API now wins over karzat's dates).
- **Collector:** step 1b of `tools/hu_rollcalls.py` (so `jobs/hu-weekly.sh` and its workflow run it with no job change): one `kepviselo` call per member at one a second, sitting members first, then every former member we hold (karzat's included). A record changes only when a mandate starts or ends, so a member is read when never read, once a term (read before `TERM_START`), when sitting but the record lacks this term (a list replacement), or when no longer sitting but this term's mandate is still open (its end), the last two at most weekly; an empty record monthly. At most `MANDATES_S` (7 minutes) of a run; the rest next run, logged.
- **Length of service:** `src/member_service.from_hu_store` turns the rows into day-precision periods (term, seat, the groups during it) and dated group spells, source `hu-wapi`; a member not read yet keeps the current-term period (`hu-karzat`) as before. `hu-wapi` is a FULL_HISTORY source: for its members the profile adds **First elected** (the year and date of the first mandate in the record, and its term), **Terms served** and **Years of service** (the days of every mandate added up, to the reading date), and says the record holds every term from 1990; the vote pages' member card adds "first elected 1990; 8 terms, 27.9 years". Other countries' sources are unchanged and still say nothing about a first term.
- **Measured live** (Mac Mini, scratch copy in /tmp of store sha 6dde27e405d3, 20 October 2026; nothing published, the scratch deleted after): 203 member records read in the run (199 sitting, 4 former: Lázár János, Szijjártó Péter, Dr. Budai Gyula, Dr. Orbán Balázs, whose term-43 mandates ended between 15 July and 22 September 2026), 371 mandates and 376 group spells, every record with at least one mandate, every seat name classified (208 constituency, 143 national list, 20 county list), every term numbered, no gap. Earliest: term 34, from 2 May 1990 (2 sitting members, Németh Zsolt with all ten terms). Terms served by the 199 sitting members: 1 term 160, 2: 7, 3: 7, 4: 5, 5: 6, 6: 4, 7: 1, 8: 8, 10: 1. First term of the sitting members: 34: 2, 36: 8, 38: 4, 39: 9, 40: 3, 41: 6, 42: 7, 43: 160. Four members took a seat after 9 May 2026; five changed group within a term. A second pass the same day queues nothing.
- **Gaps:** the record starts in 1990 (the 34th term): a member of the 1985-1990 Parliament would not show that service, and the profile says so. The record gives no party or list name for a list mandate beyond the seat's name, so "how elected" is constituency / county list / national list, not which party's list. A group spell the record ends without a successor (a member who left a group) leaves no group after it; nothing is inferred.

## Committees, as built (21 October 2026, branch `committees-petitions`, UK-parity package 7)

- **Services:** `bizottsagok` (no parameter: the 27 committees of the term, each with its sub-committees nested, 10 on 21 October) and `bizottsag` with `p_biz=<id>` (measured: `p_azon`, `p_biz_azon` and `p_id` answer 404). One body: its kind (`tipus`: állandó, vizsgáló, eseti, nemzetiségi, törvényalkotási, Albizottság), creation date, parent, chair, vice-chairs and members (each `p_azon`, name, group), its sub-committees, and its NEXT meeting's invitation (`meghivo_datum`, `meghivo_URL`). The committee office's e-mail and telephone in the same reply are not read. Parsers: `src/hu_wapi.parse_committees`, `parse_committee`; fixtures captured on the Mini on 21 October 2026 (`tests/fixtures/hu/wapi/bizottsag*.xml`), token-free.
- **Collector:** step 4b of `tools/hu_rollcalls.py` (so `jobs/hu-weekly.sh` and its workflow run it with no job change): about 38 requests every run. `hu_committees` (one row a body) and `hu_committee_meetings` (every invitation seen, kept after the API moves on to the next one); the seats into the shared `mi_groups` (source `hu-bizottsagok`; kind `inquiry` for a vizsgálóbizottság, else `committee`; role elnök / alelnök / tag), replaced whole only when every listed body was read, so the profiles show committee lines as for the other countries. The member key is set only for a member `hu_members` holds; the nationality advocates (nemzetiségi szószólók) who sit on the Nationalities Committee are not members and keep their `p_azon` as the source's id and their printed name.
- **Agenda:** `src/agendas/hu.py` adds one committee point per invitation dated ahead ("Bizottsági ülés", the committee's name as the body, the invitation's link). The invitation's agenda is on parlament.hu behind the CAPTCHA and is not read, so a point has no refs; it is on our ground only through the committee's own name.
- **Measured live** (21 October 2026: the replies read on the Mini with the token, no store touched there, then loaded into a laptop scratch copy of store sha 4432bac27535): 27 committees and 10 sub-committees listed; the 27 committees and one sub-committee read gave 255 seats (242 joined to members we hold; 12 nationality advocates; 1 member, Szekeres Pál, not yet in the store until the run's own kepviselok step), 176 distinct people; 3 invitations out (the Végrehajtási Visszaéléseket Feltáró Vizsgálóbizottság on 21 October, the Spontán Privatizációt ... Feltáró Vizsgálóbizottság on 22 October, the Európai Ügyek Bizottsága on 27 October), which become 3 committee points ahead. The first Mini run (the weekly of Wednesday 22 October) reads all 37 bodies.

## Petitions, citizens' and referendum initiatives (21 October 2026, branch `petitions-more`)

**Not built: the one official source disallows us.**

- **National referendum initiatives** (országos népszavazási kezdeményezés): every question submitted, the Nemzeti Választási Bizottság's decision to certify or refuse it, and the signature sheets' approval and deadline are published by the National Election Office on **www.valasztas.hu**, whose robots.txt reads `# No robots allowed.` / `User-agent: *` / `Disallow: /`. Nothing there was requested. `vtr.valasztas.hu` and `static.valasztas.hu` allow all, but carry each election's and referendum's results (`/ep2024`, `/nemz2024`, `/onk2024`), not the initiatives. A written permission from the Nemzeti Választási Iroda (as the OGYH gave for the W-API) is the legitimate route; draft below, not sent.
- **Petitions** (panasz, közérdekű bejelentés, javaslat) go to the authorities or the Commissioner for Fundamental Rights (www.ajbh.hu), case by case: no public list.
- **The Országgyűlés** has no e-petition system; a referendum it orders is a resolution (H/ number) that reaches the store through the W-API like any other bill.
- **Nemzeti konzultáció** is a government questionnaire, not a petition.

Draft email (for Christopher to send, if he wants the route):

> To: the Nemzeti Választási Iroda (the contact address on its website; not read here, as robots.txt disallows the site)
> Subject: Automated reading of the published referendum initiatives on valasztas.hu
>
> Dear Sir or Madam,
>
> CitizenGO runs a parliamentary monitor that reads public parliamentary and government sources once a week and summarises them for our staff. We would like to follow national referendum initiatives (the questions submitted, the NVB's certification decisions and the signature-collection deadlines) as published on www.valasztas.hu.
>
> Your robots.txt disallows all automated access, which we respect. Would you allow our reader to fetch those pages, at most once a week and one request at a time, identifying itself as "CitizenGO-ParlMonitor/1.0 (contact: cjoyce@citizengo.net)"? If you publish the same information as open data or a feed, we would gladly use that instead.
>
> Kind regards,
> Christopher Joyce, CitizenGO

## Speeches through the W-API (21 October 2026, parity package 11, branch `speeches-questions`)

Built: `tools/hu_chamber.py` (tables `hu_speeches`, `hu_record_reads`), a step of `jobs/hu-weekly.sh`: `ulesnap` for the sitting days, `felszolalasok` (p_ckl, p_nap) for each day's list and `felszolalas` (p_ckl, p_uln, p_felsz) for each substantive speech's text (karzat's list of substantive kinds), drained a day at a time at one request a second.

**The token never reached the 21 October run.** `~/runner/env` holds `HU_WAPI_TOKEN=...` as a plain assignment and `tools/mini_run.sh` sources it without exporting, so the 02:00 run logged "no W-API token (HU_WAPI_TOKEN is not set)". `jobs/hu-weekly.sh` now sources the file with `set -a` when the variable is missing (Mini only); the lasting fix is `export` in the file or `set -a` in mini_run.sh.

**Measured live** on the Mac Mini on 21 October 2026, read-only (a scratch SQLite in /tmp and a copy of the branch's code, nothing near the store or its lock; both deleted after): 4 sitting days since 1 October; day 37 (19 October) 98 speeches, all read, 26 on our ground; day 36 (14 October) 39 of 56 read within the 240 s budget, 9 on our ground: **35 speeches on our ground** from 137 read.

## Questions and answers on the questions page (23 October 2026: Chris, "source the data where we are short"; branch `tier2-pq-secleg`)

The term's questions (K), interpellations (I) and urgent questions (A) were stored as papers (hu_papers) but never reached the questions page. `src/country_home.own_questions` lists them (44 on our ground in six months, 30 answered by the record). `src/pq_answers_hu.py` reads the answers by the House's own identifiers: hu_paper_events says how each was answered ("kérdés írásban megválaszolva", "interpelláció szóban megválaszolva", with the date and office); a written answer is the paper's first sub-document (`irom43/00389/00389-0001.pdf`), taken only when its "Iromány száma: K/389/1." line names the paper; an oral one is the stored speech the event names (hu_speeches), else answered with no text. The PDFs answer only the Mini (the Office's IP exception); elsewhere the CAPTCHA page is a gap. Dry run on the laptop (store 8a50c1681d20): 51 candidates, 25 answered, 8 unanswered, 7 withdrawn offline, 11 written answers waiting for the Mini. Run by tools/chamber_step.sh hu. Decrees go before no parliamentary procedure (secondary legislation unchanged). See docs/country-parity-handover.md, "Source the data where we are short".

## The public votes pages, while the W-API refuses us (13 November 2026)

Since the 4 November weekly every W-API service answers **HTTP 401 with an empty body** to our access code (docs/api-notes.md); the Office was asked on 13 November. The rest of www.parlament.hu answers the Mac Mini without a CAPTCHA (its address has been exempt since 2 November) and robots.txt allows everything. The site's votes page (`/web/guest/szavazasok`) is filled by script from a JSON service, "felicitas", that needs no token: probed from the Mini on 13 November with Chris's go-ahead (two GETs of the page definitions, five POSTs of the queries; replies in `tests/fixtures/hu/felicitas/`).

- **Reader:** `src/hu_felicitas.py` (the two queries: the votes in a date range, and every member's position on one vote, one call per vote) and `tools/hu_felicitas.py`, a step of `jobs/hu-weekly.sh` after `tools/hu_rollcalls.py`. It reads from 14 days before the last fully read sitting day to today and only fills: a vote the W-API stored with its positions is left alone.
- **Keys:** the service gives times in UTC; a vote is stored on its Budapest time, the W-API's key. A vote the store holds a whole number of hours away (same day, motion and tally) keeps its stored key, and the run reports the offset, so the first live run measures the conversion against the W-API's 19 October votes.
- **Members:** the record's `kepviseloId` is the W-API's p_azon ('b007', '0032', checked against the store); a member the store lacks is added from the record's name (source 'felicitas').
- **Positions:** asked with no position filter, the voters query lists every member with their position: yes, no, abstain, present not voting, not voting, and absence announced in advance (measured 13 November on the final vote on T/961: 199 members, 115/38/4/9/23/10, matching the header). The site does not separate 'igazoltan távol' (excused absence) as the W-API's older votes do. The filter value NEM_ERTEKU_FRAKCIO_ELLENI_SZAVAZAT ('voted against the group') is everyone who voted no or abstained, not rebels, so it is not used. When the W-API answers again its upsert takes the row over and re-reads the positions.
- **Measured** (3 November 2026, the final vote on T/961, 115 to 38 with 4 abstaining): the yes list names 115 members (all TISZA) and the no list 38 (Fidesz 31, KDNP 7), matching the tally. 32 votes on 3 November; none from 4 to 13 November.

### The rest of the record from the public pages (15 November 2026)

Chris: "merge and fill other gaps". Mapped from the Mini on 15 November (33 anonymous requests; replies in `tests/fixtures/hu/felicitas/2026-11-15/`, whose README names each query and body). Every member id is the W-API's p_azon, and a speech's number is the W-API's ('39/52'), so rows read here and rows the W-API writes share keys.

- **Papers** (`tools/hu_felicitas.py`, after the votes): the term's papers submitted in the votes' window (14 days before the last fully read sitting day to today), added to `hu_papers` with source 'felicitas'; a paper the W-API stored is never touched by the list. For a paper on our ground (by title or the watchlist), its record and events (type, procedure, status, text link, the events with their speech numbers) through `tools/hu_rollcalls.store_paper_detail`, at most 40 a run, once a day. Not read here: the gazette issue and promulgation (the gazette reader's), and new events on a paper submitted before the window (the list is by submission).
- **Members**: each member `tools/hu_rollcalls.mandates_queue` says is due (new, or a seat taken or left), at most 25 a run: mandates of every term and group spells into `hu_mandates` and `hu_group_spells`; the name and group of a member this reader added.
- **Speeches and sitting days** (`tools/hu_chamber.py`): when the W-API refuses (or has no token), `felicitas_speeches` lists every speech in the window, stores the sitting days it names in `hu_sittings` (a day the W-API stored is left alone), and reads each substantive speech's full text (one request each, 2 s apart), a day at a time under the W-API's ids ('43/39', '43/39#37'), so nothing is read twice when the W-API answers again. A speech listed without its text yet leaves the day part-read for the next run.
- **Committees** (15 November 2026, `committees_step` in `tools/hu_felicitas.py`, about once a week, ~120 requests): the list is the domain of the meeting invitations search's committee filter (`query/execute/DOMAINS/bizottsagadatok-bizottsag-meghivo/meghivo-szurt-query-for-www/domain-query-p-bizottsag`, body `{"states":{}}`): 768 bodies since 1990, of which the 40 with UUID ids are this term's. Per body: `bizottsag-mini-adatlap-query` (type, the W-API code in `honlapUrl` such as `43-002E`, main or sub-committee, dates), `bizottsag-tagjai-query` (seats: `p_azon`, name, office, group) and `bizottsag-ulesei` (the last 20 meetings held: date, number, public or closed, the minutes' PDF). Keyed on the W-API's id (from the code, or the stored body of the same name and parent), else the UUID, so the W-API's rows and the profiles' committee lines carry on. A sub-committee's parent is the main committee whose listed name starts its own. The site lists no seats for sub-committees (measured on Agriculture's control sub-committee): an empty seat list keeps the seats the store holds. Seats are replaced whole only when every listed body was read. Meetings held go into `hu_committee_meetings` with the minutes as the link (the agenda reads only dates ahead, so they add no points).
- **Meeting invitations** (15 November 2026, `invitations_step` in `tools/hu_felicitas.py`, every run, a handful of requests): `meghivo-szurt-for-www` (`{"pCiklus":43, "pIdoszakEleje": today, "pIdoszakVege": today + 60 days}`) lists the invitations out (ids only; 3 on 15 November); each is read from its public page (GET `query/resource/bizottsagadatok-bizottsag-meghivo/hivatalos-meghivo-query-provider/hivatalos-meghivo-html/<id>`, what the committee page loads): committee and room (the two `h2`), date and time (`div.idopont`, with the Speaker's-consent footnote), the agenda items (`li.alpont-tartalom`). The page ends with the site's bot-management cookie script (`x-bni-ja`): it is never run and no cookie is computed; only the markup is read, and a page without the invitation is a gap. The committee is named only in text, matched to `hu_committees` by name (a sub-committee with its parent's name first); an unmatched one is stored as `name:<text>` with a gap. Into `hu_committee_meetings` with the invitation id, room, agenda (JSON) and footnote; an invitation no longer listed is marked `withdrawn` (only after a run that read every listed one). `src/agendas/hu.py` puts each ahead on the agenda with the room and items as detail, classified on the items, and the papers they name (`T/961`) as refs. The Legislative Committee's invitation `dfa2234e-...` never loaded (four tries on 15 November).
