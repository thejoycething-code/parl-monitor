# UN access requests: drafts for Chris to send

**Drafted 28 October 2026. Not sent.** Three UN sources have no permitted
route (`docs/un-sources.md` has every route tried). Until an answer comes, the
check log keeps saying "could not read" for each one. Recipients in square
brackets still need confirming: take the address from the site's own contact
page, not from this file.

| Source | Blocked by | Request |
|---|---|---|
| Draft resolution texts (`A/81/L.n`, `A/C.3/81/L.n`, `A/HRC/NN/L.n`) and HRC session reports | `documents.un.org/robots.txt` disallows `/api`, `/doc`, `/access`; `docs.un.org` redirects there | 1 |
| OHCHR calls for input | Cloudflare bot challenge on `www.ohchr.org` since 13 Oct 2026; permission email sent 15 Oct, unanswered | 2 (a follow-up) |
| Treaty body reporting deadlines | `tbinternet.ohchr.org/robots.txt` reads `Disallow: /` since 13 Oct 2026 | 2 (same email) |

HRC session dates no longer need a request: they come from Indico.UN since 28
October 2026.

---

## 1. UN documents (ODS): draft resolution texts

**To:** [UN Official Document System / DGACM documents team, from the contact
link on documents.un.org]
**Subject:** Request to fetch draft resolutions from documents.un.org by an identified monitor

Dear colleagues,

I run a small parliamentary and UN monitor for CitizenGO, a civil society
organisation. Every weekday it reads the General Assembly's public sources
(the UN Journal, iGov's documents list, the President's letters) to track
draft resolutions on human rights and social policy.

Until 13 October 2026 it fetched the text of each new draft from docs.un.org
by symbol (for example A/81/L.6, A/C.3/81/L.7). Those links now redirect to
documents.un.org/api/symbol/access, which documents.un.org/robots.txt asks
robots not to fetch, so the monitor has stopped. We respect robots.txt and
have not looked for a way round it.

Could you either allow an identified client to fetch drafts from
/api/symbol/access, or point us to a feed you publish for this use? What we
would do:

- fetch only L-documents (draft resolutions and decisions) of the GA plenary,
  the Third Committee and the Human Rights Council, plus the Council's session
  reports (A/HRC/NN/2), by symbol;
- about 20 requests on a weekday, one at a time, at least 10 seconds apart,
  and less outside the autumn session;
- send the User-Agent "CitizenGO-ParlMonitor/1.0 (contact: [Chris's email])"
  on every request;
- keep a copy only to read titles, sponsors and agenda items, and link back
  to the official document rather than republishing it.

If there is a usage policy or a registration step, we will follow it. Thank
you for considering this.

Kind regards,
Chris Joyce
CitizenGO

---

## 2. OHCHR: calls for input and treaty body deadlines (follow-up)

**To:** [the OHCHR address the 15 October 2026 email went to]
**Subject:** Follow-up: access for an identified monitor to the calls-for-input listing and treaty body calendar

Dear colleagues,

I wrote on 15 October about the calls for input listing on www.ohchr.org.
I'm following up on that email and adding one related request.

CitizenGO runs a small monitor that reads OHCHR's public schedules once a
weekday, so our staff see consultations and reporting deadlines in time to
take part. Since 13 October 2026 two of those sources have been closed to it:

1. **Calls for input** (www.ohchr.org/en/calls-for-input). The page now
   returns a Cloudflare bot challenge to non-browser clients. We have not
   tried to get past the challenge, and we have not found the listing anywhere
   else.
2. **Treaty body master calendar**
   (tbinternet.ohchr.org/_layouts/15/TreatyBodyExternal/MasterCalendar.aspx).
   tbinternet.ohchr.org/robots.txt now reads "Disallow: /", so we stopped
   reading the reporting deadlines there. (Session dates we now take from
   Indico.UN.)

Could OHCHR either allow-list an identified client for these two pages, or
tell us about a feed you offer to registered NGOs (an RSS or JSON listing of
calls for input, or an export of the master calendar)? What we would do:

- one request per page per weekday, no more;
- send the User-Agent "CitizenGO-ParlMonitor/1.0 (contact: [Chris's email])";
- link back to OHCHR's pages rather than republishing them.

An email subscription would also work for us, if OHCHR sends calls for input
by email.

Thank you.

Kind regards,
Chris Joyce
CitizenGO
