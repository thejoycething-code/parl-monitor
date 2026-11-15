# parlament.hu felicitas replies, 15 November 2026

Captured from the Mac Mini, anonymously (no token, no login), with the CitizenGO User-Agent,
at least 4 seconds apart. Reply bodies only, unmodified. Queries are POSTs with the parameters
as a JSON body and paging in the query string; `page-*.json` are the page definitions (GETs)
that name each query and its parameters.

Ids used: paper T/961 `beee2992-f79f-473a-ab1b-d0d8273ed3ed`; sitting day 2 November 2026
`8d0a5a02-e5dc-4d30-80c4-c276bf74f594`; speech `f0a518b7-3a81-4804-9a70-e1598517af39`;
member `0032` (the W-API p_azon); Legislative Committee `f80042de-578f-4b7c-8a73-a92574a47414`.

| File | Method | URL | Body |
|---|---|---|---|
| `committee-meetings.json` | POST | `https://www.parlament.hu/felicitas/api/query/select/bizottsagadatok-bizottsag-registry/bizottsag-query-provider/bizottsag-ulesei?page=0&size=20&order=-ulesDatuma` | `{"pId":"f80042de-578f-4b7c-8a73-a92574a47414","pEgyBizottsag":"f80042de-578f-4b7c-8a73-a92574a47414","pInputBizottsag":"f80042de-578f-4b7c-8a73-a92574a47414"}` |
| `committee-members.json` | POST | `https://www.parlament.hu/felicitas/api/query/select/bizottsagadatok-bizottsag-registry/bizottsag-query-provider/bizottsag-tagjai-query?page=0&size=20` | `{"pId":"f80042de-578f-4b7c-8a73-a92574a47414","pEgyBizottsag":"f80042de-578f-4b7c-8a73-a92574a47414","pInputBizottsag":"f80042de-578f-4b7c-8a73-a92574a47414"}` |
| `committee-mini.json` | POST | `https://www.parlament.hu/felicitas/api/query/select/bizottsagadatok-bizottsag-registry/bizottsag-query-provider/bizottsag-mini-adatlap-query?page=0&size=20` | `{"pId":"f80042de-578f-4b7c-8a73-a92574a47414","pEgyBizottsag":"f80042de-578f-4b7c-8a73-a92574a47414","pInputBizottsag":"f80042de-578f-4b7c-8a73-a92574a47414"}` |
| `member-adatok-0032.json` | POST | `https://www.parlament.hu/felicitas/api/query/select/registry/kepviselo-query-provider/kepviselo-adatok-query_v2?page=0&size=20` | `{"pId":"0032"}` |
| `member-frakcio-0032.json` | POST | `https://www.parlament.hu/felicitas/api/query/select/registry/kepviselo-query-provider/kepviselo-frakcioja-query_v2?page=0&size=20` | `{"pId":"0032"}` |
| `member-mandates-0032.json` | POST | `https://www.parlament.hu/felicitas/api/query/select/registry/kepviselo-query-provider/kepviselo-valasztasi-adatok-query_v2?page=0&size=20` | `{"pId":"0032"}` |
| `page-bizottsag-adatlap.json` | GET | `https://www.parlament.hu/felicitas/api/page-info/page-item/bizottsagexportok/exported-bizottsag-adatlap/exported-bizottsag-adatlap` |  |
| `page-egy-kepviselo-felszolalasai.json` | GET | `https://www.parlament.hu/felicitas/api/page-info/page-item/plenarisulesexportok/exported-egy-kepviselo-felszolalasai/exported-egy-kepviselo-felszolalasai` |  |
| `page-iromany-adatlap.json` | GET | `https://www.parlament.hu/felicitas/api/page-info/page-item/iromanyexportok/iromany-adatlap-with-contract/iromany-adatlap-with-contract` |  |
| `page-kepviselo-adatlap.json` | GET | `https://www.parlament.hu/felicitas/api/page-info/page-item/kepviseloexportok/kepviselo-adatlap-with-contract/kepviselo-adatlap-with-contract` |  |
| `page-onallo-benyujtonkent.json` | GET | `https://www.parlament.hu/felicitas/api/page-info/page-item/iromanyexportok/exported-onallo-inditvany-benyujtonkent-lista/exported-onallo-inditvany-benyujtonkent-lista` |  |
| `page-ulesnap-aktusok.json` | GET | `https://www.parlament.hu/felicitas/api/page-info/page-item/plenarisulesexportok/ulesnap-aktusok-with-contract/ulesnap-aktusok-with-contract` |  |
| `page-ulesnap-felszolalas.json` | GET | `https://www.parlament.hu/felicitas/api/page-info/page-item/plenarisulesexportok/ulesnap-felszolalas-adata-with-contract/ulesnap-felszolalas-adata-with-contract` |  |
| `page-ulesnap-felszolalasai.json` | GET | `https://www.parlament.hu/felicitas/api/page-info/page-item/plenarisulesexportok/ulesnap-felszolalasai-with-contract/ulesnap-felszolalasai-with-contract` |  |
| `paper-events-T961.json` | POST | `https://www.parlament.hu/felicitas/api/query/select/iromanyexportok-registry/iromany-adatlap-query-provider/iromany-esemenyek-lista-query?page=0&size=20` | `{"pId":"beee2992-f79f-473a-ab1b-d0d8273ed3ed"}` |
| `paper-header-T961.json` | POST | `https://www.parlament.hu/felicitas/api/query/select/iromanyadatokonlyintra-registry/onallo-iromany-adatlap-for-intra-query-provider/onallo-iromany-adatlap-for-intra-query?page=0&size=20` | `{"pId":"beee2992-f79f-473a-ab1b-d0d8273ed3ed"}` |
| `paper-speeches-T961.json` | POST | `https://www.parlament.hu/felicitas/api/query/select/iromanyexportok-registry/iromany-adatlap-query-provider/iromany-felszolalas-lista-query?page=0&size=20` | `{"pId":"beee2992-f79f-473a-ab1b-d0d8273ed3ed"}` |
| `papers-list.json` | POST | `https://www.parlament.hu/felicitas/api/query/select/iromanyadatok-iromany-registry/iromanyok-query-provider/iromany-esemeny-benyujto-szerint-query?page=0&size=20` | `{"pMultiCiklus":[43],"pMultiIdoszakEleje":"2026-11-01","pMultiIdoszakVege":"2026-11-13"}` |
| `sitting-acts.json` | POST | `https://www.parlament.hu/felicitas/api/query/select/plenarisulesadatok-plenarisules-registry/plenaris-ules-adatok-query-provider/ulesnap-adatlap-aktusolt-query?page=0&size=20` | `{"pId":"8d0a5a02-e5dc-4d30-80c4-c276bf74f594","pUlesnapId":"8d0a5a02-e5dc-4d30-80c4-c276bf74f594"}` |
| `sitting-name.json` | POST | `https://www.parlament.hu/felicitas/api/query/select/plenarisulesadatok-plenarisules-registry/plenaris-ules-adatok-query-provider/ulesnap-megnevezese-query?page=0&size=20` | `{"pId":"8d0a5a02-e5dc-4d30-80c4-c276bf74f594","pUlesnapId":"8d0a5a02-e5dc-4d30-80c4-c276bf74f594"}` |
| `sitting-speeches.json` | POST | `https://www.parlament.hu/felicitas/api/query/select/plenarisulesadatok-plenarisules-registry/plenaris-ules-adatok-query-provider/ulesnap-adatlap-aktusolatlan-query?page=0&size=20` | `{"pUlesnapId":"8d0a5a02-e5dc-4d30-80c4-c276bf74f594"}` |
| `speech-text.json` | POST | `https://www.parlament.hu/felicitas/api/query/select/plenarisulesadatok-plenarisules-registry/plenaris-ules-adatok-query-provider/felszolalas-adatlap-query?page=0&size=20` | `{"pId":"f0a518b7-3a81-4804-9a70-e1598517af39"}` |
| `speeches-by-date.json` | POST | `https://www.parlament.hu/felicitas/api/query/select/plenarisulesadatok-plenarisules-registry/plenaris-ules-adatok-query-provider/egy-kepviselo-felszolalasai-query?page=0&size=20` | `{"pMultiCiklus":[43],"pMultiIdoszakEleje":"2026-11-02","pMultiIdoszakVege":"2026-11-03"}` |

Added the same day (committees). The committee list is the domain of the invitations query's
`pBizottsag` filter: 768 committees since 1990, of which the 40 with UUID ids are term 43's.
Subcommittee `5068e26c-...` (Agriculture's Ellenőrző Albizottság) lists no members.

| File | Method | URL | Body |
|---|---|---|---|
| `committee-invitations.json` | POST | `https://www.parlament.hu/felicitas/api/query/select/bizottsagadatok-bizottsag-meghivo/meghivo-queries/meghivo-szurt-for-www?page=0&size=20` | `{"pCiklus":43,"pIdoszakEleje":"2026-11-01","pIdoszakVege":"2026-12-31","pBizottsag":["f80042de-578f-4b7c-8a73-a92574a47414"]}` |
| `committees-list.json` | POST | `https://www.parlament.hu/felicitas/api/query/execute/DOMAINS/bizottsagadatok-bizottsag-meghivo/meghivo-szurt-query-for-www/domain-query-p-bizottsag` | `{"states":{}}` |
| `param-info-committee-mini.json` | GET | `https://www.parlament.hu/felicitas/api/query-info/parameter-info/bizottsagadatok-bizottsag-bizottsagminiadatlap/bizottsag-mini-adatlap-query` |  |
| `param-info-invitations.json` | GET | `https://www.parlament.hu/felicitas/api/query-info/parameter-info/bizottsagadatok-bizottsag-meghivo/meghivo-szurt-query-for-www` |  |
| `subcommittee-members-5068.json` | POST | `https://www.parlament.hu/felicitas/api/query/select/bizottsagadatok-bizottsag-registry/bizottsag-query-provider/bizottsag-tagjai-query?page=0&size=20` | `{"pId":"5068e26c-f3d2-4a20-be6a-76853af372d3","pEgyBizottsag":"5068e26c-f3d2-4a20-be6a-76853af372d3","pInputBizottsag":"5068e26c-f3d2-4a20-be6a-76853af372d3"}` |
| `subcommittees-AG.json` | POST | `https://www.parlament.hu/felicitas/api/query/select/bizottsagadatok-bizottsag-registry/bizottsag-query-provider/albizottsagok-query?page=0&size=20` | `{"pId":"43f0864a-5543-433a-86cf-a2b105756379","pEgyBizottsag":"43f0864a-5543-433a-86cf-a2b105756379","pInputBizottsag":"43f0864a-5543-433a-86cf-a2b105756379"}` |

Added the same day (meeting invitations). The invitations search returns ids only; each
invitation is read as HTML from the resource route, as the committee page does (`is-public`: true).
Fields by class: `div.utolso-modositas` (last modified), first `h2` (committee), second `h2`
(place), `div.idopont` (date and time, footnote in `span.footnote-ct`), `div.napirendi-pontok`
(agenda: `td.sorszam`, `li.alpont-tartalom`). Each reply ends with the site's bot-management
cookie script (`x-bni-ja`): kept as served; a reader ignores it and never runs it. The Legislative
Committee's invitation `dfa2234e-...` dropped on all four tries, so it has no fixture.

| File | Method | URL | Body |
|---|---|---|---|
| `committee-invitations-upcoming.json` | POST | `https://www.parlament.hu/felicitas/api/query/select/bizottsagadatok-bizottsag-meghivo/meghivo-queries/meghivo-szurt-for-www?page=0&size=50` | `{"pCiklus":43,"pIdoszakEleje":"2026-11-15","pIdoszakVege":"2026-12-31"}` |
| `invitation-f05f509b.html` | GET | `https://www.parlament.hu/felicitas/api/query/resource/bizottsagadatok-bizottsag-meghivo/hivatalos-meghivo-query-provider/hivatalos-meghivo-html/f05f509b-6e4c-4b2b-8904-afbbfb569103` |  |
| `invitation-fcb08dc4.html` | GET | `https://www.parlament.hu/felicitas/api/query/resource/bizottsagadatok-bizottsag-meghivo/hivatalos-meghivo-query-provider/hivatalos-meghivo-html/fcb08dc4-c312-4a9b-b054-24be04ccaec2` |  |
| `is-public-invitation.json` | GET | `https://www.parlament.hu/felicitas/api/query/is-public/bizottsagadatok-bizottsag-meghivo/hivatalos-meghivo-query-provider/hivatalos-meghivo-html` |  |
