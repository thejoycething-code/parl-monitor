# Lazio and Toscana regional councils: bill-list probe, 28 October 2026

Probe only, from the Mac Mini on 2026-10-28. Every request went through
`GuardedClient(HttpClient(...), "it-regions")` (robots.txt honoured, our UA).
No store was written. 38 requests in all: www.consiglio.regione.lazio.it 2,
atticrl.regione.lazio.it 25 (including 5 JS bundles read to find the API,
not saved), www.consiglio.regione.toscana.it 4 (+1 robots.txt 404),
iterlegis.consiglio.regione.toscana.it 13 (including 1 JS bundle).

**Both councils publish their acts through a public JSON API (both are
JHipster apps). No search form, no POST and no ASP.NET postback is needed.**
The HTML sites are only menus pointing at them.

Encoding: every JSON response is UTF-8. The HTML pages are UTF-8 too;
`fallback_encoding="cp1252"` was never needed.

## Lazio: atticrl.regione.lazio.it ("Atti consiliari")

The council site's menu ATTIVITA' > ATTI CONSILIARI links to
`https://atticrl.regione.lazio.it/`, an Angular (JHipster) app. Its public
REST API is under `/api/public/`. Send `Accept: application/json`.

robots.txt (atticrl) disallows only `/api/account*`, `/api/logs/`,
`/api/users/`, `/management/`, `/v3/api-docs/`. Everything used below is
allowed. The council site's robots.txt disallows `/?vw=elencolavoriaula` and
`/precedenti-legislature/`, both unused here.

Legislature XII (from 2023) is **id 5**: `GET /api/public/legislaturas/incorso`.
(`/api/public/legislaturas` with no suffix answers 404.)

Filters are JHipster criteria: `legislaturaId.in=5`, `tipoAttoId.in=1|2`,
`statoAttoId.in=1` (the app adds this one: PUBBLICATO), `oggetto.contains=`,
`proponentiId.in=`. Paging: `page=0..`, `size=`, `sort=id,desc`. Every list
endpoint has a sibling `/count` that takes the same criteria and returns a
bare integer.

| Endpoint (`/api/public/...`) | What | XII count |
|---|---|---|
| `propostedilegge` | proposte di legge AND proposte di deliberazione | 370 |
| `propostedilegge?tipoAttoId.in=1` | proposte di legge regionale (PL) | 304 |
| `propostedilegge?tipoAttoId.in=2` | proposte di deliberazione consiliare (PDC) | 66 |
| `mozionis` | mozioni | 407 |
| `risoluzionis` | risoluzioni | 3 |
| `odgs` | ordini del giorno | 11 |
| `odg-grs` | ordini del giorno collegati (e.g. to the budget) | 367 |

Also in the bundle, unprobed: `interpellanzes`, `interrogazioni-rs`,
`-ris`, `-ros`, `nomine-designazionis`, `schema-decreto-presidentes`,
`schemi-delibera-giunta-regionales`, `commissionis`, `lista-consiglieris`.

Detail: `GET /api/public/propostedilegge/{id}`. Fields: `id`, `numeroAtto`,
`data`, `oggetto`, `tipoAtto`, `stato` (In corso / Concluso), `statoAtto`,
`primoFirmatario`, `proponentis`, `numeroDeliberazioneGiunta`, `dataEsito`,
`dataRitiro`, `numeroLeggeRegionale`, `dataLeggeRegionale`, BUR fields,
`testoProposto.url` (PDF), `testoApprovato`. The detail adds nothing to the
list record except empty arrays: **the list is enough, and there is no
committee/stage iter in the API**, only stato + esito + law number.

PDF: `https://atticrl.regione.lazio.it` + `testoProposto.url` (URL-encode the spaces).
Human page (SPA route): `https://atticrl.regione.lazio.it/legislatura/5/propostedilegge`
(also `/mozioni`, `/risoluzioni`, `/ordinidelgiorno`, `/ordinidelgiornogr`). I did not
find a per-act route in the bundles; link the list page or the PDF.

Files (lazio/):

| File | URL (GET, Accept: application/json unless HTML) | Shows |
|---|---|---|
| robots.txt | https://www.consiglio.regione.lazio.it/robots.txt | council site robots |
| home.html | https://www.consiglio.regione.lazio.it/ | menu: ATTI CONSILIARI -> atticrl |
| atticrl-robots.txt | https://atticrl.regione.lazio.it/robots.txt | API robots |
| atticrl-home.html | https://atticrl.regione.lazio.it/ | SPA shell only |
| api-legislatura-incorso.json | /api/public/legislaturas/incorso | XII = id 5 |
| pdl-count.json | /api/public/propostedilegge/count?legislaturaId.in=5 | 370 |
| pdl-count-tipo1.json | .../count?legislaturaId.in=5&tipoAttoId.in=1 | 304 |
| pdl-count-tipo2.json | .../count?legislaturaId.in=5&tipoAttoId.in=2 | 66 |
| pdl-list-p0.json | /api/public/propostedilegge?legislaturaId.in=5&page=0&size=20&sort=id,desc | mixed PL+PDC, page 1 |
| pdl-list-tipo1-p0.json | ...&tipoAttoId.in=1&page=0&size=20&sort=id,desc | PL only, page 1 (PL 304..) |
| pdl-list-tipo1-p1.json | ...&tipoAttoId.in=1&page=1&size=20&sort=id,desc | PL only, page 2 |
| pdl-detail-14060.json | /api/public/propostedilegge/14060 | PL 302, In corso |
| pdl-detail-14162.json | /api/public/propostedilegge/14162 | PL 303, Concluso |
| mozionis-count.json, mozioni-p0.json | /api/public/mozionis[/count]?legislaturaId.in=5&page=0&size=20&sort=id,desc | 407; page 1 |
| risoluzionis-count.json, risoluzioni-all.json | /api/public/risoluzionis[...] | all 3 |
| odgs-count.json, odgs-all.json | /api/public/odgs[...] | all 11 |
| odg-grs-count.json, odggrs-p0.json | /api/public/odg-grs[...] | 367; page 1 |

Mozioni records carry `numero`, `data`, `oggetto`, `proponenti` (a
"SURNAME NAME, ..." string), `stato`, `esito`, `dataEsito`, `sedutaCR`, and a
very repetitive `proponentiMoziones` array (trim it in fixtures).

## Toscana: iterlegis.consiglio.regione.toscana.it ("Iter legis")

The council site (ASP.NET `default.aspx?nome=...`) has no robots.txt (HTTP
404 on 2026-10-28; the guard treats it as allow). Its "Leggi atti documenti"
page links to **Iter legis**, `https://iterlegis.consiglio.regione.toscana.it/`,
an AngularJS (JHipster) app with a public JSON API.

Dead ends on the council site, saved for the record: `/pdl` (pdl.html,
1.1 MB) is the old "Proposte di legge" archive with a POST/ViewState filter
form (`ctl00$MainContent$lstLegislatura`, `lstAnni`, `txtParola`, `btnEsegui`)
whose legislature dropdown stops at X (2015-2020). Not current. `atti-new`
(atti-new.html) is site chrome only.

iterlegis robots.txt disallows only `/api/account*`, `/api/audits/`,
`/api/logs/`, `/api/users/`, `/management/`, `/v2/api-docs/`.

List: `GET /api/public/attos?page=0&size=20&sort=id,desc&type=<TYPE>&legislaturaSearch=12`
(also takes `state`, `term`, `numeroAttoSearch`, `numeroLegge`). The
legislature filter is real: `legislaturaSearch=11` returns PDL 331 of 2025
(attos-pdl-xi-p0-filtercheck.json). The app reads `X-Total-Count` and `Link`
headers for paging; HttpClient.last_headers came back empty on these calls,
so I could not read them. Use numbering, or page until an empty array.
`/api/public/lite/attos` with the same params returned `[]`, so don't use it.

Types seen in the bundle: `PDL` (proposta di legge), `PDLS`, `PDLP`
(popular-initiative variants, unprobed), `MOZIONE`, `PDRIS` (proposta di
risoluzione), `ODG`, `PDR`, `PDD` (proposta di deliberazione),
`RISPOSTA_SCRITTA`.

XII sizes (from the highest numbers on page 1): **PDL 55** (n. 1 to 55, so
3 pages at size 20), **MOZIONE 246**, **PDRIS 24**. ODG numbers run to 774
in XII, so ODG numbering is probably not reset per legislature; page it to
count.

List records: `id` (24-hex Mongo id: key on this), `legislatura`,
`tipoAtto`, `numeroAtto` ("0055"), `anno`, `dataProtocollo`, `titolo`,
`tipoProponente` (GR = Giunta, ...), `proponente.proponenti[]`. The list
records are large (~9 KB each) because of contact data. The detail is
smaller and adds `statoCorrente` (e.g. PRESENTATO, COMMISSIONE, with
date) and `storico` (state history): that is the iter.

Detail: `GET /api/public/attos/{id}`.
Human page: the AngularJS state `/atto/{id}`, probably
`https://iterlegis.consiglio.regione.toscana.it/#/atto/{id}`. The hash
prefix is not confirmed; check in a browser before using it in links.

**Personal data:** the raw list and detail JSON hold proponents' email,
phone and codice fiscale. In every saved Toscana JSON file I replaced the
values of `codiceFiscale`, `email`, `emailPEC`, `cellulare`, `telefono`,
`fax`, `indirizzo`, `recapitoForSelection` and `partitaIva` with
"[redacted]". The reader should keep only names, group (`campoExtra2`) and
role (`campoExtra1`).

Files (toscana/):

| File | URL | Shows |
|---|---|---|
| robots.txt | https://www.consiglio.regione.toscana.it/robots.txt | 404 (note only) |
| home.html | https://www.consiglio.regione.toscana.it/ | council home |
| leggi-atti-doc.html | /default.aspx?nome=leggi_atti_doc&idc=0 | links: Iter legis, /pdl, atti-new |
| pdl.html | /pdl | old PDL archive, POST form, stops at legislature X |
| atti-new.html | /default.aspx?nome=atti-new&idc=0 | chrome only |
| iterlegis-robots.txt | https://iterlegis.consiglio.regione.toscana.it/robots.txt | API robots |
| iterlegis-home.html | https://iterlegis.consiglio.regione.toscana.it/ | SPA shell |
| attos-pdl-xii-p0.json | /api/public/attos?page=0&size=20&sort=id,desc&type=PDL&legislaturaSearch=12 | PDL 55..36 |
| attos-pdl-xii-p1.json | same, page=1 | PDL 35..16 |
| attos-pdl-xi-p0-filtercheck.json | same, size=5, legislaturaSearch=11 | proves the filter |
| attos-mozione-xii-p0.json | ...type=MOZIONE&legislaturaSearch=12 | mozioni 246.. (243 = "Culla per la Vita") |
| attos-pdris-xii-p0.json | ...type=PDRIS&legislaturaSearch=12 | risoluzioni 24.. |
| attos-odg-xii-p0.json | ...type=ODG&legislaturaSearch=12 | ODG 774.. |
| atto-detail-pdl55.json | /api/public/attos/6ad89fe1089b3fcd7cbdafb2 | PDL 55, stato COMMISSIONE |
| atto-detail-mozione243.json | /api/public/attos/6ad733aa089b3fcd7cbd9916 | mozione 243, PRESENTATO |

Unprobed but in the bundle: `/api/public/attos/{id}/sezioni/{name}`,
`/api/public/documenti/{idAtto}/{mnemonic}` (act documents),
`/api/public/sedute`, `/api/public/commissiones/{id}`,
`/api/public/gruppi-politici`.

## Nothing was blocked

No robots refusal and no HTTP error except the two 404s noted
(Toscana's main-site robots.txt, and Lazio's bare `/api/public/legislaturas`).
