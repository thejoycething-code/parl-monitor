# Common Crawl listings for the Parliament of Tasmania (5 December 2026)

Read from index.commoncrawl.org and data.commoncrawl.org only; no Parliament
of Tasmania host was asked (Chris, 5 December 2026: "use Common Crawl's index
and WARC files for Tasmania").

- collinfo.json: the crawl list.
- cdx-CC-MAIN-<crawl>-<host>.jsonl: full status-200 listings of four sample
  crawls (2013-48, 2014-52, 2017-51, 2023-50); no Votes PDF or Hansard day file in any.
- sweep-all-crawls.jsonl: every crawl 2008 to 2026-04 (130 crawls, both hosts),
  filtered to Votes PDFs, isysquery Hansard files and Hansard search pages.
- counts.txt: per year, distinct Votes PDFs and Hansard days in the sweep, and
  how many the Wayback listings lack (none).
- ha-hansard-search-2017-03-07.warc.gz: one WARC record (CC-MAIN-2018-05), the
  search engine's results page for that day: it names "HA Tuesday 7 March
  2017.pdf" behind a session URL but holds no Hansard text.
- wayback-isysquery-doc.txt: the Wayback listing of those session document URLs;
  two are Hansard PDFs (HA 13 April 2017, HA 2 May 2017).
