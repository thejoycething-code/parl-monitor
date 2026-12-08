"""The host circuit breaker (src/http.py, 22 October 2026).

On 22 October the House of Commons' hosts answered 403 to everything from
the Mac Mini and ca-weekly still sent them some 230 requests, one gap each.
A host that refuses three requests in a row is now closed for the run (and,
on the Mini, for the rest of the job); a robots.txt that answers 401/403 is
read as unreachable and closes its host at once. No network: scripted
openers, as tests/test_http.py.
"""

import io
import json
import os
import sys
import tempfile
import unittest
import urllib.error
from contextlib import redirect_stdout
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import http, prov_fetch  # noqa: E402
from src.robots_guard import GuardedClient  # noqa: E402

HOUSE = "https://www.ourcommons.ca"


def refused(url, code=403):
    return urllib.error.HTTPError(url, code, "Forbidden", {}, None)


class Body:
    def __init__(self, body=b"ok"):
        self.body = body

    def read(self):
        return self.body

    def close(self):
        pass


class HostOpener:
    """Answers per host: an int status is raised as an HTTPError, else a body.
    `answers` maps host -> a list of outcomes (the last one repeats)."""

    def __init__(self, answers):
        self.answers = {h: list(v) for h, v in answers.items()}
        self.sent = []

    def open(self, request, timeout=None):
        url = request.full_url
        self.sent.append(url)
        host = url.split("/")[2]
        queue = self.answers[host]
        got = queue.pop(0) if len(queue) > 1 else queue[0]
        if isinstance(got, int):
            raise urllib.error.HTTPError(url, got, "status {0}".format(got), {}, None)
        return Body(got)


def client_for(tmp, opener):
    return http.HttpClient(raw_dir=tmp, archive_date="2026-10-22", throttle=0.0,
                           sleep=lambda s: None, clock=lambda: 0.0, rng=lambda: 0.0,
                           opener=opener)


class BreakerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        patcher = mock.patch.dict(os.environ, {}, clear=False)
        patcher.start()
        os.environ.pop(http.BREAKER_ENV, None)
        self.addCleanup(patcher.stop)

    def test_three_refusals_in_a_row_close_the_host_and_nothing_more_is_sent(self):
        opener = HostOpener({"www.ourcommons.ca": [403], "sencanada.ca": [b"<ok/>"]})
        client = client_for(self.tmp, opener)
        out = io.StringIO()
        with redirect_stdout(out):
            for n in range(184):        # one per petition number, as on 22 October
                with self.assertRaises(http.FetchError) as cm:
                    client.get_text(HOUSE + "/petitions/{0}".format(n), "ca-petitions", "p{0}".format(n),
                                    archive=False)
            # the other hosts of the run are untouched
            self.assertEqual(client.get_text("https://sencanada.ca/x", "f", "s", archive=False),
                             "<ok/>")
        house = [u for u in opener.sent if "ourcommons" in u]
        self.assertEqual(len(house), 3)
        self.assertIsInstance(cm.exception, http.HostClosed)
        self.assertTrue(cm.exception.host_skipped)
        self.assertEqual(cm.exception.attempts, 0)
        self.assertIn("www.ourcommons.ca not asked: refused 3 request(s) in a row (HTTP 403)",
                      str(cm.exception))
        self.assertEqual(client.breaker_lines(), [
            "  [gap] host www.ourcommons.ca closed for this run: refused 3 request(s) in a row "
            "(HTTP 403); 181 request(s) not sent"])
        self.assertIn("[breaker] www.ourcommons.ca", out.getvalue())

    def test_a_firewall_rejection_page_is_a_refusal_and_never_archived(self):
        # 3 November 2026: www.lachambre.be's firewall answered 46 dossier
        # pages in a row with this page and HTTP 200; none was counted.
        page = (b"<html><head><title>Request Rejected</title></head><body>The requested "
                b"URL was rejected. Please consult with your administrator.<br><br>Your "
                b"support ID is: 1234<br><br><a href='javascript:history.back();'>[Go Back]"
                b"</a></body></html>")
        opener = HostOpener({"www.lachambre.be": [page]})
        client = client_for(self.tmp, opener)
        with redirect_stdout(io.StringIO()):
            for n in range(10):
                with self.assertRaises(http.FetchError) as cm:
                    client.get_bytes("https://www.lachambre.be/d/{0}".format(n), "be-rollcalls",
                                     "dossier-55-{0}".format(n))
        self.assertIsInstance(cm.exception, http.HostClosed)
        self.assertEqual(len(opener.sent), 3)
        self.assertIn("refused 3 request(s) in a row (HTTP 403)", client.breaker_lines()[0])
        self.assertEqual([f for _, _, fs in os.walk(self.tmp) for f in fs], [])

    def test_a_browser_check_page_is_a_refusal(self):
        # 8 December 2026: debates.parlamento.pt answers the Diario's full text
        # (?sft=true) with a JavaScript-and-cookies check, HTTP 200.
        with open(os.path.join(ROOT, "tests", "fixtures", "pt",
                               "dar-13-01-003-browser-check.html"), "rb") as fh:
            page = fh.read()
        opener = HostOpener({"debates.parlamento.pt": [page]})
        client = client_for(self.tmp, opener)
        with redirect_stdout(io.StringIO()):
            with self.assertRaises(http.FetchError) as cm:
                client.get_text("https://debates.parlamento.pt/catalogo/r3/dar/01/13/01/003/"
                                "2015-11-09?sft=true", "pt-dar", "dar-13-01-003")
        self.assertIn("browser check", str(cm.exception))
        self.assertEqual([f for _, _, fs in os.walk(self.tmp) for f in fs], [])

    def test_a_long_document_quoting_the_rejection_wording_is_an_answer(self):
        doc = b"<html><body>" + b"x" * 5000 + (b"The requested URL was rejected. Please "
                                              b"consult with your administrator.</body></html>")
        opener = HostOpener({"www.lachambre.be": [doc]})
        client = client_for(self.tmp, opener)
        for n in range(4):
            self.assertEqual(client.get_bytes("https://www.lachambre.be/d/{0}".format(n), "f",
                                              "s{0}".format(n)), doc)
        self.assertEqual(client.breaker_lines(), [])

    def test_an_answer_between_refusals_resets_the_count(self):
        # 403, 403, 404 (an answer), 403, 403: never three in a row
        opener = HostOpener({"www.ourcommons.ca": [403, 403, 404, 403, 403, b"x"]})
        client = client_for(self.tmp, opener)
        for n in range(5):
            with self.assertRaises(http.FetchError) as cm:
                client.get_text(HOUSE + "/d/{0}".format(n), "f", "s{0}".format(n), archive=False)
            self.assertNotIsInstance(cm.exception, http.HostClosed)
        self.assertIsNone(client.host_closed("www.ourcommons.ca"))
        self.assertEqual(client.get_text(HOUSE + "/d/5", "f", "s5", archive=False), "x")
        self.assertEqual(client.breaker_lines(), [])

    def test_429_after_its_retries_counts_as_a_refusal(self):
        opener = HostOpener({"api.example.org": [429]})
        client = client_for(self.tmp, opener)
        with redirect_stdout(io.StringIO()):
            for n in range(4):
                with self.assertRaises(http.FetchError):
                    client.get_text("https://api.example.org/{0}".format(n), "f", "s", archive=False)
        # three requests of 1 + 3 retries each, then closed
        self.assertEqual(len(opener.sent), 12)
        self.assertIn("HTTP 429", client.host_closed("api.example.org"))

    def test_a_closed_host_does_not_wait_out_its_crawl_delay(self):
        sleeps = []
        opener = HostOpener({"legnb.ca": [403]})
        client = http.HttpClient(raw_dir=self.tmp, throttle=0.0, sleep=sleeps.append,
                                 clock=lambda: 100.0, rng=lambda: 0.0, opener=opener)
        client.set_host_throttle("legnb.ca", 10)
        with redirect_stdout(io.StringIO()):
            client.close_host("legnb.ca", "refused 3 request(s) in a row (HTTP 403)")
        for n in range(20):
            with self.assertRaises(http.HostClosed):
                client.get_bytes("https://legnb.ca/{0}".format(n), "f", "s", first_bytes=64)
        self.assertEqual((opener.sent, sleeps), ([], []))

    def test_the_job_file_closes_the_host_for_the_steps_after(self):
        shared = os.path.join(self.tmp, "ca-weekly.json")
        os.environ[http.BREAKER_ENV] = shared
        first = client_for(self.tmp, HostOpener({"www.ourcommons.ca": [403]}))
        with redirect_stdout(io.StringIO()):
            for n in range(3):
                with self.assertRaises(http.FetchError):
                    first.get_text(HOUSE + "/{0}".format(n), "f", "s", archive=False)
        with open(shared, encoding="utf-8") as fh:
            self.assertIn("www.ourcommons.ca", json.load(fh))
        # the next step of the same job: a new process, a new client
        opener = HostOpener({"www.ourcommons.ca": [b"would answer"]})
        second = client_for(self.tmp, opener)
        with self.assertRaises(http.HostClosed) as cm:
            second.get_text(HOUSE + "/committees", "f", "s", archive=False)
        self.assertEqual(opener.sent, [])
        self.assertIn("closed earlier in this job", str(cm.exception))
        self.assertEqual(len(second.breaker_lines()), 1)

    def test_refusals_are_counted_across_the_jobs_steps(self):
        # 22 October replay: www.parl.ca refused one request in each of four
        # steps and was never closed; the job's count closes it at three.
        os.environ[http.BREAKER_ENV] = os.path.join(self.tmp, "job.json")
        sent = []
        with redirect_stdout(io.StringIO()):
            for step in range(4):
                opener = HostOpener({"www.parl.ca": [403]})
                client = client_for(self.tmp, opener)
                with self.assertRaises(http.FetchError):
                    client.get_text("https://www.parl.ca/s{0}".format(step), "f", "s", archive=False)
                sent += opener.sent
        self.assertEqual(len(sent), 3)
        self.assertIn("refused 3 request(s) in a row", client.host_closed("www.parl.ca"))

    def test_an_answer_in_a_later_step_resets_the_jobs_count(self):
        os.environ[http.BREAKER_ENV] = os.path.join(self.tmp, "job.json")
        with redirect_stdout(io.StringIO()):
            for answers in ([403, 403], [b"ok"], [403, 403]):
                client = client_for(self.tmp, HostOpener({"h.example": answers}))
                for n in range(len(answers)):
                    try:
                        client.get_text("https://h.example/{0}".format(n), "f", "s", archive=False)
                    except http.FetchError:
                        pass
        self.assertIsNone(client.host_closed("h.example"))

    def test_post_requests_are_counted_and_refused_too(self):
        opener = HostOpener({"www.example.qc.ca": [403]})
        client = client_for(self.tmp, opener)
        with redirect_stdout(io.StringIO()):
            for n in range(5):
                with self.assertRaises(http.FetchError):
                    client.post_form("https://www.example.qc.ca/f", {"a": n}, "f", "s")
        self.assertEqual(len(opener.sent), 3)

    def test_closed_hosts_fold_a_loops_refusals_into_one_gap(self):
        closed = http.ClosedHosts()
        for n in range(6):
            self.assertTrue(closed.take(http.HostClosed(HOUSE + "/{0}".format(n), "f", "s",
                                                        "www.ourcommons.ca", "refused 3 (HTTP 403)")))
        self.assertFalse(closed.take(http.FetchError("u", "f", "s", 1, "timeout")))
        self.assertEqual(closed.gaps("report list(s)"), [
            "www.ourcommons.ca not asked for 6 report list(s) this run: refused 3 (HTTP 403)"])


class RobotsRefusalTests(unittest.TestCase):
    """robots.txt: 401/403 are 'unavailable' (no rules, RFC 9309), 429 backs
    off for the run; the breaker closes a host that refuses real requests."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        os.environ.pop(http.BREAKER_ENV, None)

    def test_a_403_robots_txt_and_two_refused_pages_close_the_house(self):
        opener = HostOpener({"www.ourcommons.ca": [403]})
        raw = client_for(os.path.join(self.tmp, "raw"), opener)
        logs = []
        g = GuardedClient(raw, "ca-committees", log=logs.append)
        with redirect_stdout(io.StringIO()):
            for acr in ("JUST", "HESA", "FEWO", "ETHI", "SECU", "HUMA", "CHPC", "SDIR", "AMAD"):
                with self.assertRaises(http.FetchError):
                    g.get_text(HOUSE + "/Committees/en/{0}/Work".format(acr), "ca-committees", acr)
        # robots.txt once (never retried) and two pages: three refusals, closed
        self.assertEqual(opener.sent, [HOUSE + "/robots.txt",
                                       HOUSE + "/Committees/en/JUST/Work",
                                       HOUSE + "/Committees/en/HESA/Work"])
        self.assertIn("refused 3 request(s) in a row (HTTP 403)", raw.host_closed("www.ourcommons.ca"))
        self.assertFalse(any("retrying" in str(m) for m in logs))
        self.assertEqual(raw.breaker_lines(), [
            "  [gap] host www.ourcommons.ca closed for this run: refused 3 request(s) in a row "
            "(HTTP 403); 7 request(s) not sent"])

    def test_a_403_robots_txt_with_an_answering_api_is_read_as_no_rules(self):
        # business.senedd.wales, 15 October 2026: the WAF's 403 for robots.txt,
        # 200 and XML from the ModernGov web service
        opener = HostOpener({"business.senedd.wales": [403, b"<xml/>"]})
        raw = client_for(os.path.join(self.tmp, "raw"), opener)
        g = GuardedClient(raw, "sd-agenda", log=lambda *a: None)
        for n in range(5):
            self.assertEqual(g.get_text("https://business.senedd.wales/mgWebService.asmx/GetMeeting?id={0}"
                                        .format(n), "sd-agenda", "m{0}".format(n)), "<xml/>")
        self.assertEqual(len(opener.sent), 6)
        self.assertIsNone(raw.host_closed("business.senedd.wales"))
        self.assertEqual(raw.breaker_lines(), [])

    def test_401_and_403_mean_no_rules_and_429_backs_off(self):
        for code, unreachable in ((401, False), (403, False), (404, False), (410, False), (429, True)):
            opener = HostOpener({"h.example": [code]})
            client = client_for(self.tmp, opener)
            _text, why = prov_fetch.read_robots(client, "https", "h.example", "f",
                                                log=lambda *a: None, cache_dir=None)
            self.assertEqual(bool(why), unreachable, code)
            self.assertEqual(len(opener.sent), 1, code)       # read once, never retried
            self.assertIsNone(client.host_closed("h.example"), code)

    def test_a_429_robots_txt_does_not_use_a_cached_copy(self):
        cache = os.path.join(self.tmp, "robots-cache")
        prov_fetch._save_cache(cache, "https", "h.example", "User-agent: *\nAllow: /\n", 200,
                               __import__("time").time())
        client = client_for(self.tmp, HostOpener({"h.example": [429]}))
        _text, why = prov_fetch.read_robots(client, "https", "h.example", "f",
                                            log=lambda *a: None, cache_dir=cache)
        self.assertIn("429", why)

    def test_a_host_closed_earlier_is_not_asked_for_robots_txt(self):
        opener = HostOpener({"www.parl.ca": [b"User-agent: *\nAllow: /\n"]})
        client = client_for(self.tmp, opener)
        with redirect_stdout(io.StringIO()):
            client.close_host("www.parl.ca", "refused 3 request(s) in a row (HTTP 403)")
        text, why = prov_fetch.read_robots(client, "https", "www.parl.ca", "f",
                                           log=lambda *a: None, cache_dir=None)
        self.assertEqual(opener.sent, [])
        self.assertIn("not asked", why)
        self.assertEqual(text, prov_fetch.DISALLOW_ALL)

    def test_a_refusal_saved_in_the_robots_cache_is_not_a_good_read(self):
        cache = os.path.join(self.tmp, "robots-cache")
        prov_fetch._save_cache(cache, "https", "www.ourcommons.ca", "", 403, 1000.0)
        self.assertIsNone(prov_fetch._load_cache(cache, "https", "www.ourcommons.ca", 1100.0))
        prov_fetch._save_cache(cache, "https", "sencanada.ca", "", 200, 1000.0)
        self.assertEqual(prov_fetch._load_cache(cache, "https", "sencanada.ca", 1100.0)[0], "")


if __name__ == "__main__":
    unittest.main()


class ScopedBreakerTests(unittest.TestCase):
    """13 November 2026: Hungary's W-API answers 401 to our access code while
    the rest of www.parlament.hu answers; three W-API refusals close the
    W-API alone, never the papers' PDFs on the same host."""

    WAPI = "https://www.parlament.hu/cgi-bin/web-api-pub/"

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        patcher = mock.patch.dict(os.environ, {}, clear=False)
        patcher.start()
        os.environ.pop(http.BREAKER_ENV, None)
        self.addCleanup(patcher.stop)

    def test_breaker_key(self):
        self.assertEqual(http.breaker_key(self.WAPI + "kepviselok.cgi?x=1"),
                         "www.parlament.hu/cgi-bin/web-api-pub/")
        self.assertEqual(http.breaker_key("https://www.parlament.hu/irom43/00566/00566.pdf"),
                         "www.parlament.hu")
        self.assertEqual(http.breaker_key(HOUSE + "/x"), "www.ourcommons.ca")

    def test_api_refusals_close_the_api_and_not_the_pdfs(self):
        class PathOpener(HostOpener):
            def open(self, request, timeout=None):
                url = request.full_url
                self.sent.append(url)
                if "/cgi-bin/web-api-pub/" in url:
                    raise urllib.error.HTTPError(url, 401, "Unauthorized", {}, None)
                return Body(b"%PDF-1.4")

        opener = PathOpener({})
        client = client_for(self.tmp, opener)
        with redirect_stdout(io.StringIO()):
            for n in range(10):
                with self.assertRaises(http.FetchError) as cm:
                    client.get_bytes(self.WAPI + "iromany.cgi?p_izon={0}".format(n), "hu-wapi",
                                     "i{0}".format(n), archive=False)
            self.assertIsInstance(cm.exception, http.HostClosed)
            got = client.get_bytes("https://www.parlament.hu/irom43/00566/00566-0010.pdf",
                                   "hu-amendtext", "a", archive=False)
        self.assertEqual(got, b"%PDF-1.4")
        self.assertEqual(sum("/cgi-bin/" in u for u in opener.sent), 3)
        self.assertIsNone(client.host_closed("www.parlament.hu"))
        self.assertEqual(client.breaker_lines(), [
            "  [gap] host www.parlament.hu/cgi-bin/web-api-pub/ closed for this run: refused 3 "
            "request(s) in a row (HTTP 401); 7 request(s) not sent"])

    def test_scoped_closure_is_shared_across_a_jobs_steps(self):
        shared = os.path.join(self.tmp, "breaker.json")
        os.environ[http.BREAKER_ENV] = shared
        opener = HostOpener({"www.parlament.hu": [401]})
        first = client_for(self.tmp, opener)
        with redirect_stdout(io.StringIO()):
            for n in range(3):
                with self.assertRaises(http.FetchError):
                    first.get_bytes(self.WAPI + "k.cgi?n={0}".format(n), "f", "s{0}".format(n),
                                    archive=False)
        second = client_for(self.tmp, HostOpener({"www.parlament.hu": [b"ok"]}))
        self.assertTrue(second.host_closed("www.parlament.hu/cgi-bin/web-api-pub/"))
        self.assertIsNone(second.host_closed("www.parlament.hu"))
        self.assertEqual(second.get_bytes("https://www.parlament.hu/irom43/x.pdf", "f", "p",
                                          archive=False), b"ok")


class PostJsonNetworkErrors(unittest.TestCase):
    """15 November 2026: a POST whose reply timed out raised TimeoutError past
    the caller, which only catches FetchError, and stopped Hungary's step."""

    def test_a_timeout_is_a_fetch_error(self):
        class Slow:
            def open(self, request, timeout=None):
                raise TimeoutError("The read operation timed out")
        client = client_for(tempfile.mkdtemp(), Slow())
        with redirect_stdout(io.StringIO()):
            with self.assertRaises(http.FetchError):
                client.post_json("https://www.parlament.hu/felicitas/api/query/select/x", "{}",
                                 "hu-felicitas", "s")
