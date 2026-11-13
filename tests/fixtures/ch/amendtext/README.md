# Amendment-text samples (13 November 2026)

Herbstsession 2026 debate text from ws.parlament.ch OData, for six businesses.

* `subjects_<BusinessNumber>.json.gz`: `SubjectBusiness?$filter=BusinessNumber eq <ID> and Language eq 'DE'`
* `transcript_<IdSubject>.json.gz`: `Transcript?$filter=IdSubject eq <SID>L and Language eq 'DE'&$select=ID,SortOrder,Text,MeetingDate,CouncilId&$orderby=SortOrder`

Saved for every IdSubject with a MeetingDate from 20260914 to 20261002: 23 subjects,
none paged (no `__next`; largest 129 rows). SubjectBusiness carries no date, so
each subject's transcript was read to check it. Left out, being earlier:
68589 (20210453, 20 June 2025), 70654 (20250058, 9 March 2026), 71464 (20250058, 3 June 2026).

| Business | Subjects saved |
|---|---|
| 20260029 | 82356, 82615 |
| 20250058 | 82332, 82398, 82670, 82728, 82991, 82995, 83099, 83125 |
| 20210453 | 82954 |
| 20260040 | 82976 |
| 20260027 | 82368, 82380, 82386, 82658 |
| 20260023 | 82733, 82953, 82977, 82994, 82997, 83016, 83018 |
