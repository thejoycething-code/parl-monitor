# Watchlist re-keying: Spain's XVI and the 120th Congress

Prepared 28 October 2026, on Chris's follow-up list of that day
("Spain's XVI seeded once it sits (23 December); the US re-keyed when the
120th Congress opens (3 January 2027)"). Both are decided: Claude does the
work on the date, Chris accepts (config/decisions-es.yaml `xvi-watchlist`,
config/decisions-us.yaml `rekey-120th`). Dated reminders are set in the
project thread for both days.

The rule for both, as everywhere: **keys, never titles.** A title is used
only to FIND the successor; the entry is written under the new key, and the
old entry stays for the record of what was already voted.

## Spain: the XVI legislatura (convenes 23 December 2026)

config/watchlist-es.yaml is keyed `<legislature>/<type>/<number>`. The
dissolution of 6 October 2026 ended every pending XV initiative, and numbers
restart, so nothing XV carries over.

**On the day.** The Cortes are constituted on 23 December; the first
initiatives appear in the open-data files over the following weeks, and the
Government re-presents its bills later still. So the seeding runs twice:
on 23 December (whatever is registered: groups often re-register on day
one), then again in mid-January 2027 when the Congreso's first BOCG series
are out.

**What to seed.** Only what the taxonomy cannot see, as now (the file's
own rule). Two sources:

1. **The one XV entry, by successor.** 15/102/000001, the Government's
   reform of article 43 of the Constitution (abortion). If the new
   Government re-presents it, it comes back as a type-102 initiative, which
   is not in the open-data initiative files: look for it on the Congreso's
   site and in BOCG series A, by hand.
2. **XV bills on our ground that lapsed, re-registered under XVI numbers.**
   These match the taxonomy by their titles, so they need NO watchlist
   entry; listing them here is only so a re-registration with a vaguer
   title is caught. From the store on 28 October (es_initiatives,
   legislature 15, areas set, type 121/122/124/125):
   - Government bills that lapsed: Ley de Familias (121/000011);
     minors in digital environments (121/000052, areas 6 and 7: the
     age-gating line applies); permiso de nacimiento (121/000069); violencia
     vicaria (121/000106).
   - Group bills that lapsed: palliative care (VOX, 122/000057); Ley de
     Familias (Mixto, 122/000059); trafficking (Mixto, 122/000069); free
     expression in the Penal Code (SUMAR, 122/000006); the seguridad
     ciudadana reforms (122/000098, 122/000103, 122/000131); disinformation
     (122/000107); conversion therapy in the Penal Code (SUMAR 122/000167,
     PSOE 122/000201); article 172 quater, harassment at abortion clinics
     (SUMAR, 122/000255); LGTBI reparation (122/000142).
   - From the regions: Catalonia's dying-with-dignity procedure bill
     (125/000014) and limitation periods for sexual offences against minors
     (125/000007).

**Query for the day** (the MCP's query_sql, or the store):

```sql
SELECT initiative_key, tipo, objeto, autor, presentada, areas
FROM es_initiatives WHERE legislature = 16 ORDER BY initiative_key;
```

Read every row whose areas are empty for our ground by its content; those
are the candidates. Each entry gets `areas` and a `why` saying why its title
misses, as the XV entry does.

## United States: the 120th Congress (convenes 3 January 2027)

config/watchlist-us.yaml is keyed `<congress>/<type>/<number>`. Bills die
on 3 January 2027 and return under new numbers, usually weeks or months
later (the Equality Act came back on 29 April in 2025).

**What re-keys.** Only the `bills:` section. The `votes:` section is keyed
by roll call (house-118-2-500), which is never renumbered; leave it.

| 119th key | Bill | Sponsor in the 119th | Areas |
|---|---|---|---|
| 119/hr/15 | Equality Act (218 cosponsors) | Rep. Mark Takano (D-CA) | 5, 8 |
| 119/s/1503 | Equality Act, Senate companion | Sen. Jeff Merkley (D-OR) | 5, 8 |
| 119/s/278 | Kids Off Social Media Act (under-13 ban) | Sen. Brian Schatz (D-HI) | 6, 7 |

**On the day, and after.** On 3 January only bills introduced on day one
exist. Check then, re-key whatever is back, and leave each missing entry in
place with a line saying it is not yet reintroduced; check again monthly
until all three are back or the sponsor has said otherwise. The old keys
stay: the 119th's votes and cosponsorships are permanent record.

**Query** (us_bills; the title only finds the successor):

```sql
SELECT bill_key, title, sponsor_name, introduced, cosponsors
FROM us_bills WHERE congress = 120
  AND (title ILIKE '%Equality Act%' OR title ILIKE '%Kids Off Social Media%')
ORDER BY introduced;
```

Check the successor is the same bill (sponsor, summary), not a namesake:
"Equality Act" also matches the Refund Equality Act and the TRICARE
Equality Act, which is why the file is keyed.

**Not in this re-key, but due the same day:**
- config/us_stance.yaml's bill readings (keyed `119/...`) stay as
  they are: a 119th sponsorship is history. A 120th successor needs its own
  reading, drafted for Chris to sign.
- config/watchlist-us-states.yaml is keyed by state session; each state
  re-keys when its own session starts (most in January 2027). Not part of
  this task.
