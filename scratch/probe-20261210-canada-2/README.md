# Canada gap probes, second run, 10 December 2026 (MacBook Air)

User-Agent `CitizenGO-ParlMonitor/1.0` (no contact part).

## Federal written-question returns: works
1. GET `https://www.ourcommons.ca/written-questions/<parl-sess>/q-<n>/<response id>?section=all`, keeping cookies. The response id is in the link on `/written-questions/<parl-sess>/q-<n>`.
2. Read `<meta name="request-verification-token" content="...">`.
3. GET `https://www.ourcommons.ca/written-questions/<parl-sess>/q-<n>/<response id>/ajax/file-content?section=all`, same cookies, header `RequestVerificationToken: <token>` (Referer was sent too; need untested).
4. 200 application/json: newline-delimited `{"key","content"}` objects, content being HTML; `data-section-code` names each section (cov, GAC, JUS). Header `X-Sections-Missing-Html` would list missing sections (absent here).

Both q-1587 and q-1475 returned one fragment: cover page plus the department's full reply (ret-*.txt raw, ret-*.html content). Larger returns should split into several objects; not seen.

## PEI wdf listing: blocked
The first GET (preflight/LegislativeAssemblyDebates) answered JSON; the next two (the Debate and Journals search preflights) answered a Radware CAPTCHA page with status 200. Stopped there: no search was run, no listing fetched. Wayback holds only preflight captures, no search results. The challenge pages are not committed.

## PEI Journal
pe-journal-2021-10-27.txt: the only daily Journal captured by Wayback (the live server gives 500 for it). The 2015 and 2023 Journals were not reachable.

It does list divisions by name, with totals: "A Recorded Division being sought, the names were recorded by the Clerk", then "Nays (13)" / "Yeas (11)" and the names. Hansard prints no totals, so Journals would also give a tally check.
