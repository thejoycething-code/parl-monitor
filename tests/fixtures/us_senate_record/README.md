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

Added 18 November 2026, from the senate-2024 history backfill's raw archive
on the Mac Mini (the HTML as GovInfo served it, cut to one roll call):

- `CREC-2024-01-10-pt1-PgS66-3.htm.gz`: roll call 5 (the S.J. Res. 32 veto
  override), 54-45, with a "[[Page S67]]" marker inside the NAYS list.
- `CREC-2024-03-22-pt1-PgS2578-2.htm.gz`: roll call 110 (motion to table),
  51-47, its NAYS heading printed "NAYS--- 47".
- `CREC-2024-01-24-pt1-PgD69.htm.gz`: the Daily Digest's Senate chamber
  section to the "Record Votes" line, whose pages follow print junk
  ("30Record VPages S232-33, S235-36").

Added 19 November 2026, from the second senate-2024 run's raw archive:

- `CREC-2024-04-17-pt1-PgS2802-2.htm.gz`: roll call 129 of the Mayorkas
  impeachment trial, headed "[Rollcall Vote No. 129 Imp.]", 49-51.
- `CREC-2024-07-29-pt1-PgS5540.htm.gz`: roll call 220, 73-13, its list headed
  "YEA--73".
- `CREC-2024-11-19-pt1-PgS6621-3.htm.gz`: roll calls 283 and 284; 283's NOT
  VOTING list ends "Warnock.".
- `CREC-2024-11-19-pt1-PgS6622-5.htm.gz`: roll call 286, 50-45, with a GPO
  correction note that repeats the heading inside the vote.
