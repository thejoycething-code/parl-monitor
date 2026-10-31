# Congressional Record fixtures (Senate roll calls)

Read from www.govinfo.gov by the probe workflow on 30 October 2026
(probe-hosts.yml runs 41144563449 and 41144910776), for
tools/us_senate_record.py and tests/test_us_senate_record.py.

- `CREC-2026-09-30-pt1-PgS5199.htm.gz`: roll call 253 (cloture on the motion
  to proceed to H.R. 7008), 53-47.
- `CREC-2026-09-30-pt1-PgS5199-3.htm.gz`: roll call 255 (cloture on the
  Sonderling nomination), 53-47.
- `CREC-2026-09-30-pt1-PgD954.htm.gz`: the Daily Digest's Senate chamber
  section, cut to the vote lines and the "Record Votes" line.

The probe prints each line with its whitespace collapsed, so the words,
names and line breaks are the Record's, and the indentation is rebuilt in the
Record's usual layout. The parser never relies on indentation.
