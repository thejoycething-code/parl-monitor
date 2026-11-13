# Brazil Senate probe (13 November 2026)

Read-only probe run from the Mac Mini with curl, UA "parl-monitor (CitizenGO parliamentary monitor)", 2.5 s between requests. Bodies are `<name>.body` (gzipped when over 200 KB); PDFs also have `pdftotext -layout` output as `<name>.txt`. `index.tsv` is the raw log.

| Name | URL | Status | Bytes | Content-type |
|---|---|---|---|---|
| A1 | https://legis.senado.leg.br/robots.txt | 403 | 93 | text/html |
| A2 | https://legis.senado.leg.br/dadosabertos/plenario/lista/discursos/20261001/20261031 | 200 | 568286 | application/xml |
| A3 | https://legis.senado.leg.br/dadosabertos/plenario/lista/discursos/20261001/20261031.json | 200 | 491902 | application/json |
| A4 | https://legis.senado.leg.br/dadosabertos/senador/5672/discursos?dataInicio=20260101&dataFim=20261031 | 200 | 29977 | application/xml |
| A5 | https://legis.senado.leg.br/dadosabertos/senador/5672/discursos.json?dataInicio=20260101&dataFim=20261031 | 200 | 23422 | application/json |
| A6 | https://legis.senado.leg.br/dadosabertos/v3/api-docs | 200 | 215672 | application/json |
| B1 | https://dadosabertos.camara.leg.br/api/v2/proposicoes?siglaTipo=EMS&numero=2159&ano=2021 | 200 | 987 | application/json |
| B2 | https://dadosabertos.camara.leg.br/api/v2/proposicoes/257161/relacionadas | 200 | 86070 | application/json |
| B5a1 | https://dadosabertos.camara.leg.br/api/v2/proposicoes?siglaTipo=EMS&numero=93&ano=2023 | 200 | 1130 | application/json |
| B5a2 | https://dadosabertos.camara.leg.br/api/v2/proposicoes/2357053/relacionadas | 200 | 78732 | application/json |
| B5b1 | https://dadosabertos.camara.leg.br/api/v2/proposicoes?siglaTipo=EMS&numero=3626&ano=2023 | 200 | 978 | application/json |
| B5b2 | https://dadosabertos.camara.leg.br/api/v2/proposicoes/2374400/relacionadas | 200 | 41556 | application/json |
| A7a | https://legis.senado.leg.br/dadosabertos/discurso/texto-integral/524604 | 200 | 2440 | text/plain;charset=UTF-8 |
| A7b | https://legis.senado.leg.br/dadosabertos/discurso/texto-binario/524604 | 200 | 15686 | application/msword |
| A7c | https://www25.senado.leg.br/web/atividade/pronunciamentos/-/p/texto/524604 | 302 | 0 | text/html;charset=UTF-8 |
| B4 | https://legis.senado.leg.br/dadosabertos/processo/emenda?codigoMateria=148785 | 200 | 220956 | application/json |
| B3a | https://dadosabertos.camara.leg.br/api/v2/proposicoes/2516579 | 200 | 3296 | application/json |
| B5a3 | https://dadosabertos.camara.leg.br/api/v2/proposicoes/2371217 | 200 | 2321 | application/json |
| B5b3 | https://dadosabertos.camara.leg.br/api/v2/proposicoes/2413662 | 200 | 1992 | application/json |
| B3pdf | https://www.camara.leg.br/proposicoesWeb/prop_mostrarintegra?codteor=2918126 | 200 | 183597 | application/pdf |
| B5a_pdf | https://www.camara.leg.br/proposicoesWeb/prop_mostrarintegra?codteor=2292726 | 200 | 127299 | application/pdf |
| B5b_pdf | https://www.camara.leg.br/proposicoesWeb/prop_mostrarintegra?codteor=2376820 | 200 | 187689 | application/pdf |

Notes:
- A6 (`/v3/api-docs`) answered 200, so the swagger-config and /docs/ fallbacks were not fetched.
- A7c (www25 TextoIntegral) is a 302 to `.../pronunciamentos/-/p/pronunciamento/524604` (not followed). The texto-integral (plain text) and texto-binario (.docx) endpoints both serve the full speech.
- A7 fetched one speech only (524604, Leany Lemos, 28 Oct 2026).
- PDF fetches followed redirects; none occurred.

Findings:
- A2/A3 (plenário list by date): 13 sessions, 244 speeches, 102 distinct speakers for October 2026. Per speech: CodigoPronunciamento, TipoUsoPalavra, Data, Resumo, Indexacao, TextoIntegral, TextoIntegralTxt, UrlTextoBinario, TipoAutor, NomeAutor, CodigoParlamentar, Partido, UF, Publicacoes (DSF page).
- A4/A5 (per senator): same idea, keyed by senator, default last 30 days.
- B: an EMS proposição exists in the Câmara API for each bill (2516579 for PL 2159/2021, 2371217 for PLP 93/2023, 2413662 for PL 3626/2023), listed in /relacionadas. Its urlInteiroTeor PDF has each Senate amendment as an "Emenda nº N" / "EMENDA Nº N" heading with the text after it (Emenda nº 18 of PL 2159 changes art. 21; Emenda nº 15 of PLP 93 inserts art. 16; EMENDA Nº 3 of PL 3626).
- B4 (Senate processo/emenda): 247 amendments tabled in the Senate (CMA 120, CRA 69, PLEN 58), with Senate-side numbering, not the EMS numbering the Câmara votes on.
