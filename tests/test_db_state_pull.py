"""Faster pulls (18 October 2026).

GitHub served the 440 MB store to the Mini at about 160 KB/s per
connection, 45 minutes a pull. A pull now downloads nothing when the working
store already is the published one, and otherwise fetches byte ranges in
parallel, resuming a dropped range and falling back to one stream.
"""

import hashlib
import http.server
import json
import os
import shutil
import sys
import tempfile
import threading
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
os.environ.setdefault("DB_STATE_MIRROR", "off")   # a test never copies the store from the Mini

import db_state  # noqa: E402


# The repo's own sidecar and the Mini's environment say how the LIVE store is
# published (shard form since 12 November 2026, DB_STATE_SHARDS=1 in the
# runner's env). These tests are about the single-file form: pin it, so they
# never read the real sidecar or the machine's flag (the 12 November deploy's
# suite gate failed on five of them). Shard form has tests/test_store_shards.py.
REAL_SIDECAR = db_state.SIDECAR
_PINS = []


def setUpModule():
    d = tempfile.mkdtemp()
    for p in (mock.patch.dict(os.environ, {"DB_STATE_SHARDS": "0"}),
              mock.patch.object(db_state, "SIDECAR", os.path.join(d, "no-sidecar.json"))):
        p.start()
        _PINS.append(p)


def tearDownModule():
    while _PINS:
        _PINS.pop().stop()

PAYLOAD = os.urandom(5 * (1 << 20) + 12345)       # a little over 5 MB, uneven


class _RangeHandler(http.server.BaseHTTPRequestHandler):
    """Serves PAYLOAD with Range support. Class switches break it on purpose."""
    honour_range = True
    drop_first = set()          # range starts whose first attempt is cut short
    seen = []

    def log_message(self, *args):
        pass

    def do_GET(self):
        try:
            self._get()
        except (BrokenPipeError, ConnectionResetError):
            pass                # the client gave up on a refused response: expected

    def _get(self):
        rng = self.headers.get("Range")
        type(self).seen.append(rng)
        if not rng or not type(self).honour_range:
            self.send_response(200)
            self.send_header("Content-Length", str(len(PAYLOAD)))
            self.end_headers()
            self.wfile.write(PAYLOAD)
            return
        first, last = (int(x) for x in rng.split("=")[1].split("-"))
        body = PAYLOAD[first:last + 1]
        self.send_response(206)
        self.send_header("Content-Range", "bytes {0}-{1}/{2}".format(first, last, len(PAYLOAD)))
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if first in type(self).drop_first:
            type(self).drop_first.discard(first)
            self.wfile.write(body[:len(body) // 3])      # then the connection closes short
            return
        self.wfile.write(body)


class ParallelDownloadTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _RangeHandler)
        cls.url = "http://127.0.0.1:{0}/parl-monitor.db.gz".format(cls.server.server_address[1])
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()

    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.dest = os.path.join(self.dir, "got.gz")
        _RangeHandler.honour_range, _RangeHandler.drop_first, _RangeHandler.seen = True, set(), []

    def tearDown(self):
        shutil.rmtree(self.dir)

    def _read(self):
        with open(self.dest, "rb") as handle:
            return handle.read()

    def test_ranges_cover_every_byte_once(self):
        for size, parts in ((10, 3), (PAYLOAD.__len__(), 8), (1, 8), (8 << 20, 8)):
            rs = db_state.split_ranges(size, parts)
            self.assertEqual(rs[0][0], 0)
            self.assertEqual(rs[-1][1], size - 1)
            for (a, b), (c, _d) in zip(rs, rs[1:]):
                self.assertEqual(c, b + 1)
        self.assertEqual(db_state.split_ranges(0, 8), [])
        self.assertEqual(len(db_state.split_ranges(8 << 20, 8)), 8)

    def test_parallel_download_is_byte_exact(self):
        logs = []
        self.assertTrue(db_state.parallel_download(lambda: self.url, len(PAYLOAD), self.dest,
                                                   parts=4, log=logs.append))
        self.assertEqual(self._read(), PAYLOAD)
        self.assertEqual(len([r for r in _RangeHandler.seen if r]), 4)
        self.assertIn("over 4 connections", logs[-1])

    def test_a_dropped_range_resumes_where_it_stopped(self):
        second = db_state.split_ranges(len(PAYLOAD), 4)[1][0]
        _RangeHandler.drop_first = {second}
        with mock.patch.object(db_state.time, "sleep"):
            db_state.parallel_download(lambda: self.url, len(PAYLOAD), self.dest, parts=4, log=lambda *_: None)
        self.assertEqual(self._read(), PAYLOAD)
        resumed = [r for r in _RangeHandler.seen if r and r.startswith("bytes=") and
                   second < int(r[6:].split("-")[0]) < db_state.split_ranges(len(PAYLOAD), 4)[2][0]]
        self.assertEqual(len(resumed), 1)                 # asked again from where it broke, not from the start

    def test_a_server_ignoring_ranges_is_refused(self):
        _RangeHandler.honour_range = False
        with mock.patch.object(db_state.time, "sleep"):
            with self.assertRaises(IOError):
                db_state.parallel_download(lambda: self.url, len(PAYLOAD), self.dest, parts=4, log=lambda *_: None)


class AlreadyCurrentTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.db = os.path.join(self.dir, "parl-monitor.db")
        self.sidecar = self.db + ".json"
        self.pulled = os.path.join(self.dir, ".store-pulled")
        with open(self.db, "wb") as handle:
            handle.write(b"store bytes")
        self.sha = hashlib.sha256(b"store bytes").hexdigest()

    def tearDown(self):
        shutil.rmtree(self.dir)

    def _write(self, sidecar_sha, held):
        with open(self.sidecar, "w", encoding="utf-8") as handle:
            json.dump({"sha256": sidecar_sha}, handle)
        with open(self.pulled, "w", encoding="utf-8") as handle:
            handle.write("".join(h + "\n" for h in held))

    def check(self):
        return db_state.already_current(self.db, self.sidecar, self.pulled, log=lambda *_: None)

    def test_the_published_store_already_here_is_not_downloaded(self):
        self._write(self.sha, ["gzsha", self.sha])
        self.assertTrue(self.check())

    def test_someone_else_published_since(self):
        self._write("f" * 64, ["gzsha", self.sha])
        self.assertFalse(self.check())

    def test_a_store_changed_but_not_published_is_replaced(self):
        self._write(self.sha, [self.sha])
        with open(self.db, "ab") as handle:
            handle.write(b" and an unpublished change")
        self.assertFalse(self.check())

    def test_the_record_must_say_so_too(self):
        self._write(self.sha, [self.sha, "e" * 64])       # this copy last held something else
        self.assertFalse(self.check())

    def test_no_record_no_store_or_forced(self):
        self._write(self.sha, [])
        self.assertFalse(self.check())
        self._write(self.sha, [self.sha])
        with mock.patch.dict(os.environ, {"DB_STATE_FORCE_PULL": "1"}):
            self.assertFalse(self.check())
        os.remove(self.db)
        self.assertFalse(self.check())


class PullWiringTests(unittest.TestCase):
    def test_pull_checks_currency_before_asking_github(self):
        with mock.patch.object(db_state, "install_merge_driver"), \
                mock.patch.object(db_state, "already_current", return_value=True), \
                mock.patch.object(db_state, "token") as tok, \
                mock.patch.object(db_state.subprocess, "run") as run:
            self.assertEqual(db_state.pull(), 0)
        tok.assert_not_called()
        run.assert_not_called()

    def test_a_failed_parallel_download_falls_back_to_one_stream(self):
        asset = {"name": "parl-monitor.db.gz", "size": 10, "url": "u", "browser_download_url": "b"}
        listing = mock.Mock(returncode=0, stdout=json.dumps({"assets": [asset]}))
        download = mock.Mock(returncode=0, stdout="", stderr="")
        with mock.patch.object(db_state, "install_merge_driver"), \
                mock.patch.object(db_state, "already_current", return_value=False), \
                mock.patch.object(db_state, "token", return_value="t"), \
                mock.patch.object(db_state, "have_gh", return_value=True), \
                mock.patch.object(db_state, "prefers_gz", return_value=True), \
                mock.patch.object(db_state, "parallel_download", side_effect=IOError("cut")), \
                mock.patch.object(db_state, "install_compressed", return_value=0) as install, \
                mock.patch.object(db_state.subprocess, "run", side_effect=[listing, download]) as run:
            self.assertEqual(db_state.pull(), 0)
        self.assertEqual(run.call_args_list[1][0][0][:3], ["gh", "release", "download"])
        install.assert_called_once()


class MirrorTests(unittest.TestCase):
    """The laptop takes the store from the Mini over SSH when it can."""

    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.db = os.path.join(self.dir, "parl-monitor.db")
        self.sidecar = self.db + ".json"
        self.pulled = os.path.join(self.dir, ".store-pulled")
        self.remote = os.path.join(self.dir, "remote.db")
        with open(self.db, "wb") as handle:
            handle.write(b"old laptop store")
        with open(self.remote, "wb") as handle:
            handle.write(b"the published store")
        self.want = hashlib.sha256(b"the published store").hexdigest()
        with open(self.sidecar, "w", encoding="utf-8") as handle:
            json.dump({"sha256": self.want}, handle)
        self.calls = []

    def tearDown(self):
        shutil.rmtree(self.dir)

    def fake_run(self, rsync_rc=0, serve=None):
        def run(argv, **kwargs):
            self.calls.append(argv)
            if argv[0] == "cp":
                shutil.copy(argv[-2], argv[-1])
                return mock.Mock(returncode=0)
            if rsync_rc == 0:
                shutil.copy(serve or self.remote, argv[-1])
            return mock.Mock(returncode=rsync_rc, stderr="ssh: connect to host mini: timed out")
        return run

    def pull(self, **kw):
        return db_state.pull_from_mirror("mini:runner/parl-monitor/data/parl-monitor.db", self.db,
                                         self.sidecar, self.pulled, log=lambda *_: None,
                                         run=self.fake_run(**kw))

    def test_the_published_store_is_taken_from_the_mini(self):
        self.assertTrue(self.pull())
        with open(self.db, "rb") as handle:
            self.assertEqual(handle.read(), b"the published store")
        with open(self.pulled, encoding="utf-8") as handle:
            self.assertEqual(handle.read().split()[-1], self.want)
        self.assertEqual(self.calls[0][:2], ["cp", "-c"])               # rsync compares against our own copy
        self.assertEqual(self.calls[1][0], "rsync")
        self.assertIn("BatchMode=yes", " ".join(self.calls[1]))         # never waits on a password prompt

    def test_a_store_mid_job_on_the_mini_is_not_taken(self):
        other = os.path.join(self.dir, "midjob.db")
        with open(other, "wb") as handle:
            handle.write(b"half-written by a running job")
        self.assertFalse(self.pull(serve=other))
        with open(self.db, "rb") as handle:
            self.assertEqual(handle.read(), b"old laptop store")         # untouched
        self.assertFalse(os.path.exists(self.db + ".download"))

    def test_an_unreachable_mini_sends_the_pull_to_github(self):
        self.assertFalse(self.pull(rsync_rc=255))
        with open(self.db, "rb") as handle:
            self.assertEqual(handle.read(), b"old laptop store")

    def test_where_the_mirror_is_used(self):
        cfg = os.path.join(self.dir, "ssh_config")
        with open(cfg, "w", encoding="utf-8") as handle:
            handle.write("Host mini\n  HostName Christophers-Mac-mini.local\n")
        home = os.path.join(self.dir, "home")
        os.makedirs(home)
        src = db_state.mirror_source({}, cfg, home)
        self.assertEqual(src, "mini:runner/parl-monitor/data/parl-monitor.db")
        self.assertIsNone(db_state.mirror_source({"GITHUB_ACTIONS": "true"}, cfg, home))
        self.assertIsNone(db_state.mirror_source({"DB_STATE_MIRROR": "off"}, cfg, home))
        self.assertEqual(db_state.mirror_source({"DB_STATE_MIRROR": "nas:/s.db"}, cfg, home), "nas:/s.db")
        os.makedirs(os.path.join(home, "runner", "parl-monitor", "data"))
        open(os.path.join(home, db_state.MIRROR_PATH), "w").close()
        self.assertIsNone(db_state.mirror_source({}, cfg, home))        # on the Mini itself
        with open(cfg, "w", encoding="utf-8") as handle:
            handle.write("Host other\n")
        self.assertIsNone(db_state.mirror_source({}, cfg, os.path.join(self.dir, "x")))

    def test_pull_tries_the_mirror_before_github(self):
        with mock.patch.object(db_state, "install_merge_driver"), \
                mock.patch.object(db_state, "already_current", return_value=False), \
                mock.patch.object(db_state, "mirror_source", return_value="mini:x"), \
                mock.patch.object(db_state, "pull_from_mirror", return_value=True), \
                mock.patch.object(db_state, "token") as tok:
            self.assertEqual(db_state.pull(), 0)
        tok.assert_not_called()


class GhTokenTests(unittest.TestCase):
    def setUp(self):
        self.addCleanup(db_state._GH_TOKEN.clear)
        db_state._GH_TOKEN.clear()

    def test_the_gh_token_is_asked_once(self):
        done = mock.Mock(returncode=0, stdout="tok123\n")
        with mock.patch.object(db_state, "have_gh", return_value=True), \
                mock.patch.object(db_state.subprocess, "run", return_value=done) as run:
            self.assertEqual(db_state.gh_token(), "tok123")
            self.assertEqual(db_state.gh_token(), "tok123")
        self.assertEqual(run.call_count, 1)

    def test_no_gh_no_token(self):
        with mock.patch.object(db_state, "have_gh", return_value=False):
            self.assertIsNone(db_state.gh_token())

    def test_a_shard_download_uses_the_gh_token(self):
        asset = {"name": "x.gz", "size": 10, "url": "https://api.github.com/a/1",
                 "browser_download_url": "https://github.com/x.gz"}
        with mock.patch.object(db_state, "gh_token", return_value="tok123"), \
                mock.patch.object(db_state, "parallel_download",
                                  side_effect=lambda locate, *a, **k: locate() or True), \
                mock.patch.object(db_state, "asset_location", return_value="u") as loc:
            db_state._fetch_asset(asset, os.devnull, None)
        loc.assert_called_with(asset, "tok123")


if __name__ == "__main__":
    unittest.main()
