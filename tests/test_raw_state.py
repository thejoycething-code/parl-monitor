"""The raw archive as release assets (Christopher, 2026-09-07: "do 3")."""

import importlib.util
import json
import datetime
import os
import re
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


def _load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, "tools", name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


rs = _load("raw_state")
# No test writes the real data/.raw-index.json (the add-on record).
rs.INDEX = os.path.join(tempfile.mkdtemp(), ".raw-index.json")
mrg = _load("merge_raw_sidecar")
WORKFLOWS = os.path.join(ROOT, ".github", "workflows")


def _folder(files):
    d = tempfile.mkdtemp()
    for rel, content in files.items():
        full = os.path.join(d, rel)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "wb") as fh:
            fh.write(content)
    return d



def with_jobs(src):
    """A workflow's text followed by the jobs/ scripts it runs: a workflow that
    hands its work to a script shared with the Mac Mini runner publishes from
    that script, in the order the script does it."""
    for job in re.findall(r"jobs/[\w-]+\.sh", src):
        src += open(os.path.join(WORKFLOWS, "..", "..", job), encoding="utf-8").read()
    return src

class DigestAndTarTests(unittest.TestCase):
    def test_digest_is_content_not_order_or_mtime(self):
        a = _folder({"x.json.gz": b"1", "sub/y.json.gz": b"22"})
        b = _folder({"sub/y.json.gz": b"22", "x.json.gz": b"1"})
        self.assertEqual(rs.folder_digest(a), rs.folder_digest(b))
        self.assertEqual(rs.folder_digest(a)[1:], (2, 3))
        c = _folder({"x.json.gz": b"1", "sub/y.json.gz": b"23"})
        self.assertNotEqual(rs.folder_digest(a)[0], rs.folder_digest(c)[0])

    def test_tar_round_trips_and_union_never_overwrites(self):
        src = _folder({"a.gz": b"A", "d/b.gz": b"B"})
        tar = os.path.join(tempfile.mkdtemp(), "t.tar")
        rs.make_tar(src, tar)
        dst = _folder({"a.gz": b"LOCAL", "c.gz": b"C"})
        added = rs.extract_union(tar, dst)
        self.assertEqual(added, 1)                                    # only d/b.gz was new
        self.assertEqual(open(os.path.join(dst, "a.gz"), "rb").read(), b"LOCAL")
        self.assertEqual(open(os.path.join(dst, "d", "b.gz"), "rb").read(), b"B")
        self.assertTrue(os.path.exists(os.path.join(dst, "c.gz")))     # nothing deleted

    def test_a_published_folder_is_merged_in_even_when_it_has_not_moved(self):
        """3 October 2026: a laptop folder created under a date CI had already
        published never received CI's files (a pull fetches changed folders
        only), and pushing it REPLACED them -- 577 files of 2026-09-29. The
        push now merges the published copy before every upload."""
        raw = tempfile.mkdtemp()
        published = _folder({"ci-only.json.gz": b"ci"})
        tar = os.path.join(tempfile.mkdtemp(), "published.tar")
        rs.make_tar(published, tar)
        pub_digest = rs.folder_digest(published)[0]
        os.makedirs(os.path.join(raw, "2026-09-29"))
        with open(os.path.join(raw, "2026-09-29", "laptop-only.json.gz"), "wb") as fh:
            fh.write(b"laptop")
        uploaded = {}
        saved = {k: getattr(rs, k) for k in ("RAW", "ensure_release", "origin_sidecar", "load_sidecar",
                                             "write_sidecar", "_held", "_hold", "download_asset",
                                             "upload_asset", "local_folders", "PARTIAL")}
        try:
            rs.RAW = raw
            rs.PARTIAL = os.path.join(tempfile.mkdtemp(), ".raw-partial.json")
            rs.INDEX = os.path.join(tempfile.mkdtemp(), ".raw-index.json")
            rs.ensure_release = lambda *a, **k: True
            side = {"folders": {"2026-09-29": {"sha256": pub_digest, "files": 1}}}
            rs.origin_sidecar = lambda *a, **k: {"2026-09-29": {"sha256": pub_digest}}
            rs.load_sidecar = lambda *a, **k: side
            rs.write_sidecar = lambda *a, **k: None
            rs._held = lambda *a, **k: {}
            rs._hold = lambda *a, **k: None
            rs.local_folders = lambda *a, **k: ["2026-09-29"]
            rs.download_asset = lambda folder, dest: shutil.copy(tar, dest) or True
            def up(folder, path, part=1):
                import tarfile
                with tarfile.open(path) as t:
                    uploaded[(folder, part)] = sorted(m.name.lstrip("./") for m in t.getmembers() if m.isfile())
            rs.upload_asset = up
            rs.push(log=lambda *a: None)
        finally:
            for k, v in saved.items():
                setattr(rs, k, v)
        # The published part stays and only the laptop's file goes up beside
        # it (13 November 2026: a merged folder sends an add-on, not itself whole).
        self.assertEqual(uploaded, {("2026-09-29", 2): ["laptop-only.json.gz"]})
        self.assertEqual(side["folders"]["2026-09-29"]["parts"], 2)
        self.assertTrue(os.path.exists(os.path.join(raw, "2026-09-29", "ci-only.json.gz")))

    def test_a_tar_over_the_asset_ceiling_is_never_uploaded(self):
        """2 October 2026: GitHub refuses a release asset of 2 GiB or more, and
        --clobber replaces the published copy. An oversized day is held back,
        its sidecar entry kept, and the push fails loudly."""
        raw = tempfile.mkdtemp()
        os.makedirs(os.path.join(raw, "2026-10-03"))
        with open(os.path.join(raw, "2026-10-03", "big.pdf.gz"), "wb") as fh:
            fh.write(b"x" * 4096)
        uploaded, lines = [], []
        side = {"folders": {}}
        saved = {k: getattr(rs, k) for k in ("RAW", "ensure_release", "origin_sidecar", "load_sidecar",
                                             "write_sidecar", "_held", "_hold", "upload_asset",
                                             "local_folders", "ASSET_LIMIT", "PARTIAL")}
        try:
            rs.RAW = raw
            rs.PARTIAL = os.path.join(tempfile.mkdtemp(), ".raw-partial.json")
            rs.INDEX = os.path.join(tempfile.mkdtemp(), ".raw-index.json")
            rs.ASSET_LIMIT = 1024
            rs.ensure_release = lambda *a, **k: True
            rs.origin_sidecar = lambda *a, **k: {}
            rs.load_sidecar = lambda *a, **k: side
            rs.write_sidecar = lambda *a, **k: None
            rs._held = lambda *a, **k: {}
            rs._hold = lambda *a, **k: None
            rs.local_folders = lambda *a, **k: ["2026-10-03"]
            rs.upload_asset = lambda folder, path: uploaded.append(folder)
            rc = rs.push(log=lines.append)
        finally:
            for k, v in saved.items():
                setattr(rs, k, v)
        self.assertEqual(uploaded, [])
        self.assertEqual(rc, 1)
        self.assertNotIn("2026-10-03", side["folders"])
        self.assertTrue(any("NOT uploading" in l for l in lines))

    def test_a_tar_member_that_escapes_is_refused(self):
        import tarfile, io
        tar = os.path.join(tempfile.mkdtemp(), "evil.tar")
        with tarfile.open(tar, "w") as t:
            info = tarfile.TarInfo("../escape.gz"); data = b"x"; info.size = len(data)
            t.addfile(info, io.BytesIO(data))
        with self.assertRaises(ValueError):
            rs.extract_union(tar, tempfile.mkdtemp())

    def test_asset_names_carry_the_folder(self):
        self.assertEqual(rs.asset_name("2026-09-06"), "raw-2026-09-06.tar")
        self.assertEqual(rs.asset_name("eu-probe-2026-09-01"), "raw-eu-probe-2026-09-01.tar")


class AssetVerificationTests(unittest.TestCase):
    def test_tar_digest_equals_folder_digest_of_its_contents(self):
        src = _folder({"a.gz": b"A", "d/b.gz": b"B"})
        tar = os.path.join(tempfile.mkdtemp(), "t.tar")
        rs.make_tar(src, tar)
        self.assertEqual(rs.tar_digest(tar), rs.folder_digest(src)[0])

    def test_a_local_variant_of_a_published_file_is_not_a_mismatch(self):
        """2026-09-07: a laptop held today's folder with a same-named payload
        whose gzip header differed; the pull called the asset corrupt."""
        published = _folder({"x.json.gz": b"published bytes"})
        tar = os.path.join(tempfile.mkdtemp(), "t.tar")
        rs.make_tar(published, tar)
        self.assertEqual(rs.tar_digest(tar), rs.folder_digest(published)[0])   # the asset is sound
        local = _folder({"x.json.gz": b"local bytes, same JSON inside"})
        rs.extract_union(tar, local)                                          # keeps the local version
        self.assertEqual(open(os.path.join(local, "x.json.gz"), "rb").read(), b"local bytes, same JSON inside")
        self.assertNotEqual(rs.folder_digest(local)[0], rs.tar_digest(tar))     # and that is fine


class PullDiskTests(unittest.TestCase):
    """24 October 2026: mx-weekly GitHub half ran out of disk. Run
    40116859340 died in raw_state.py --pull (Errno 28 in extract_union):
    every downloaded tar waited in tmp until the end, so a full pull held
    the 7.7 GB archive twice, and the half needed one folder of 78."""

    def _pull(self, side, since_days=None, today=None):
        import datetime
        raw = tempfile.mkdtemp()
        tars, alive, lines = {}, [], []
        for folder in side:
            src = _folder({folder + ".json.gz": folder.encode()})
            tar = os.path.join(tempfile.mkdtemp(), folder + ".tar")
            rs.make_tar(src, tar)
            tars[folder] = tar
            side[folder] = {"sha256": rs.folder_digest(src)[0]}
        downloaded = []

        def download(folder, dest):
            # Every tar still in the pull's tmp when the next one lands.
            alive.append(len([n for n in os.listdir(os.path.dirname(dest)) if n.endswith(".tar")]))
            downloaded.append(folder)
            shutil.copy(tars[folder], dest)
            return True

        saved = {k: getattr(rs, k) for k in ("RAW", "load_sidecar", "install_merge_driver",
                                             "_hold", "have_gh", "download_asset", "PARTIAL")}
        try:
            rs.RAW = raw
            rs.PARTIAL = os.path.join(tempfile.mkdtemp(), ".raw-partial.json")
            rs.INDEX = os.path.join(tempfile.mkdtemp(), ".raw-index.json")
            rs.load_sidecar = lambda *a, **k: {"folders": side}
            rs.install_merge_driver = lambda: None
            rs._hold = lambda *a, **k: None
            rs.have_gh = lambda: True
            rs.download_asset = download
            rc = rs.pull(log=lines.append, since_days=since_days,
                         today=today or datetime.date(2026, 10, 24))
        finally:
            for k, v in saved.items():
                setattr(rs, k, v)
        return rc, raw, downloaded, alive, lines

    def test_each_tar_is_removed_once_unpacked(self):
        rc, raw, downloaded, alive, lines = self._pull(
            {"2026-10-22": None, "2026-10-23": None, "2026-10-24": None})
        self.assertEqual(rc, 0)
        self.assertEqual(len(downloaded), 3)
        self.assertEqual(alive, [0, 0, 0], "an earlier tar was still on disk")
        for folder in downloaded:
            self.assertTrue(os.path.exists(os.path.join(raw, folder, folder + ".json.gz")))
        self.assertTrue(any("disk:" in l for l in lines))

    def test_since_days_pulls_only_the_recent_day_folders(self):
        rc, raw, downloaded, _alive, lines = self._pull(
            {"2026-10-05": None, "2026-10-23": None, "2026-10-24": None,
             "member-photos": None, "eu-probe-2026-09-01": None}, since_days=1)
        self.assertEqual(rc, 0)
        self.assertEqual(downloaded, ["2026-10-23", "2026-10-24"])
        self.assertFalse(os.path.exists(os.path.join(raw, "2026-10-05")))
        self.assertTrue(any("2 folder(s) whole, 0 filtered to no feeds, 3 not pulled" in l
                            for l in lines), lines)

    def test_without_since_days_every_folder_is_pulled(self):
        _rc, _raw, downloaded, _alive, _lines = self._pull(
            {"2026-10-05": None, "member-photos": None})
        self.assertEqual(sorted(downloaded), ["2026-10-05", "member-photos"])

    def test_a_mismatched_folder_is_a_gap_and_the_rest_is_pulled(self):
        # 8 November 2026: member-photos' asset and sidecar disagreed and the
        # Germany weekly stopped at its first step. The bad folder's tar is
        # removed, the folder is neither unpacked nor held, the others are
        # pulled, and the pull succeeds with a [gap] line.
        raw = tempfile.mkdtemp()
        src = _folder({"a.json.gz": b"a"})
        tar = os.path.join(tempfile.mkdtemp(), "x.tar")
        rs.make_tar(src, tar)
        good = rs.tar_digest([tar])
        seen, held, lines = {}, [], []
        saved = {k: getattr(rs, k) for k in ("RAW", "load_sidecar", "install_merge_driver",
                                             "_hold", "have_gh", "download_asset", "PARTIAL",
                                             "INDEX")}
        try:
            rs.RAW = raw
            rs.PARTIAL = os.path.join(tempfile.mkdtemp(), ".raw-partial.json")
            rs.INDEX = os.path.join(tempfile.mkdtemp(), ".raw-index.json")
            rs.load_sidecar = lambda *a, **k: {"folders": {
                "2026-10-24": {"sha256": good}, "member-photos": {"sha256": "0" * 64}}}
            rs.install_merge_driver = lambda: None
            rs._hold = lambda folder, digest: held.append(folder)
            rs.have_gh = lambda: True
            rs.download_asset = (lambda folder, dest:
                                 seen.setdefault(folder, dest) and shutil.copy(tar, dest) or True)
            rc = rs.pull(log=lines.append)
        finally:
            for k, v in saved.items():
                setattr(rs, k, v)
        self.assertEqual(rc, 0)
        self.assertFalse(os.path.exists(seen["member-photos"]))
        self.assertFalse(os.path.exists(os.path.join(raw, "member-photos")))
        self.assertEqual(held, ["2026-10-24"])
        self.assertTrue(os.path.exists(os.path.join(raw, "2026-10-24", "a.json.gz")))
        self.assertTrue(any("[gap]" in l and "SHA MISMATCH on member-photos" in l
                            for l in lines), lines)
        self.assertTrue(any("1 folder(s) not pulled" in l for l in lines), lines)

    def test_recent_folders_keeps_today_the_days_before_and_a_clock_ahead(self):
        import datetime
        kept, skipped = rs.recent_folders(
            ["2026-10-22", "2026-10-23", "2026-10-24", "2026-10-25", "member-photos"],
            1, today=datetime.date(2026, 10, 24))
        self.assertEqual(kept, ["2026-10-23", "2026-10-24", "2026-10-25"])
        self.assertEqual(skipped, ["2026-10-22", "member-photos"])

    def test_since_days_argument(self):
        self.assertIsNone(rs.since_days_arg(["raw_state.py", "--pull"]))
        self.assertEqual(rs.since_days_arg(["raw_state.py", "--pull", "--since-days", "1"]), 1)
        for bad in (["--since-days"], ["--since-days", "x"], ["--since-days", "-1"]):
            with self.assertRaises(SystemExit):
                rs.since_days_arg(["raw_state.py", "--pull"] + bad)


class SelectorTests(unittest.TestCase):
    """24 October 2026 (Chris, "Apply all these fixes"): a GitHub job pulls
    the recent day folders, the undated folders it names (--include) and,
    from every older folder, only the feeds its readers glob (--feeds)."""

    SIDE_NAMES = ("2026-10-05", "2026-10-20", "2026-10-23", "2026-10-24",
                  "member-photos", "eu-probe-2026-09-01")

    def _side(self, index=None):
        return {n: dict({"sha256": n}, **({"feeds": index[n]} if index and n in index else {}))
                for n in self.SIDE_NAMES}

    def test_select_whole_filtered_and_skipped(self):
        import datetime
        whole, filtered, skipped = rs.select(
            self._side(), 1, include=["member-photos"], feeds=["pq_*"],
            today=datetime.date(2026, 10, 24))
        self.assertEqual(whole, ["2026-10-23", "2026-10-24", "member-photos"])
        self.assertEqual(filtered, ["2026-10-05", "2026-10-20", "eu-probe-2026-09-01"])
        self.assertEqual(skipped, [])

    def test_the_feed_index_spares_folders_without_the_feed(self):
        import datetime
        side = self._side({"2026-10-05": ["prov-ab", "us-states"], "2026-10-20": ["hansard", "pq"]})
        _whole, filtered, skipped = rs.select(side, 1, feeds=["pq_*"],
                                              today=datetime.date(2026, 10, 24))
        self.assertNotIn("2026-10-05", filtered)
        self.assertIn("2026-10-05", skipped)
        self.assertIn("2026-10-20", filtered)
        # No index yet: downloaded and filtered, never assumed empty.
        self.assertIn("eu-probe-2026-09-01", filtered)
        # A pattern that does not pin its feed reads every folder.
        _w, filtered, _s = rs.select(side, 1, feeds=["*_doc-*"], today=datetime.date(2026, 10, 24))
        self.assertIn("2026-10-05", filtered)

    def test_without_since_days_everything_is_whole(self):
        whole, filtered, skipped = rs.select(self._side(), None)
        self.assertEqual(sorted(whole), sorted(self.SIDE_NAMES))
        self.assertEqual((filtered, skipped), ([], []))

    def test_feed_names_and_patterns(self):
        self.assertEqual(rs.feed_of("hansard_search-12.json.gz"), "hansard")
        self.assertEqual(rs.feed_of("hansard-division_hdetail-1.json.gz"), "hansard-division")
        self.assertEqual(rs.feed_of("de/123.jpg"), "de/")
        self.assertEqual(rs.feed_patterns(["pq_", "x_*"]), ["pq_*", "x_*"])
        self.assertEqual(rs.pattern_feed("division_cdetail-*"), "division")
        self.assertIsNone(rs.pattern_feed("*_doc-*"))
        self.assertTrue(rs.matches("pq_detail-1.json.gz", ["pq_*"]))
        self.assertFalse(rs.matches("pqx_1.json.gz", ["pq_*"]))

    def test_pull_arguments(self):
        self.assertEqual(rs.pull_args(["x", "--pull"]), (None, None, None))
        self.assertEqual(
            rs.pull_args(["x", "--pull", "--since-days", "1", "--include", "member-photos,a",
                          "--feeds", "pq_,hansard_"]),
            (1, ["member-photos", "a"], ["pq_", "hansard_"]))
        with self.assertRaises(SystemExit):
            rs.pull_args(["x", "--pull", "--feeds", "pq_"])          # needs --since-days
        with self.assertRaises(SystemExit):
            rs.pull_args(["x", "--pull", "--since-days", "1", "--include"])


class FeedPullAndPushTests(unittest.TestCase):
    """A folder pulled by feed is held in part, and a push never publishes
    the part over the whole (24 October 2026: Chris, "Apply all these fixes")."""

    OLD = {"pq_detail-1.json.gz": b"q1", "hansard_search-2.json.gz": b"h2",
           "prov-ab_doc-3.pdf.gz": b"x" * 64}

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.raw = os.path.join(self.tmp, "raw")
        os.makedirs(self.raw)
        self.partial = os.path.join(self.tmp, ".raw-partial.json")
        self.held = {}
        self.published = _folder(self.OLD)
        self.tar = os.path.join(self.tmp, "old.tar")
        rs.make_tar(self.published, self.tar)
        self.digest = rs.folder_digest(self.published)[0]
        self.today = _folder({"today.json.gz": b"t"})
        self.today_tar = os.path.join(self.tmp, "today.tar")
        rs.make_tar(self.today, self.today_tar)
        self.side = {"folders": {
            "2026-10-05": {"sha256": self.digest, "files": 3, "published_utc": "2026-10-05T00:00:00Z"},
            "2026-10-12": {"sha256": "z" * 64, "feeds": ["prov-ab"], "published_utc": "x"},
            "2026-10-24": {"sha256": rs.folder_digest(self.today)[0], "published_utc": "y"}}}
        self.downloads, self.uploads, self.lines = [], {}, []
        names = ("RAW", "PARTIAL", "load_sidecar", "write_sidecar", "install_merge_driver", "_hold",
                 "_held", "have_gh", "download_asset", "upload_asset", "ensure_release",
                 "origin_sidecar", "local_folders")
        self.saved = {k: getattr(rs, k) for k in names}
        rs.RAW, rs.PARTIAL = self.raw, self.partial
        rs.INDEX = os.path.join(self.tmp, ".raw-index.json")
        # local_folders' default directory is bound when the module loads.
        rs.local_folders = lambda *a, **k: sorted(
            d for d in os.listdir(self.raw) if os.path.isdir(os.path.join(self.raw, d)))
        rs.load_sidecar = lambda *a, **k: self.side
        rs.write_sidecar = lambda *a, **k: None
        rs.install_merge_driver = lambda: None
        rs._hold = lambda folder, digest: self.held.setdefault(folder, []).append(digest)
        rs._held = lambda: self.held
        rs.have_gh = lambda: True
        rs.ensure_release = lambda: True
        rs.origin_sidecar = lambda: {k: dict(v) for k, v in self.side["folders"].items()}

        def download(folder, dest):
            self.downloads.append(folder)
            shutil.copy(self.today_tar if folder == "2026-10-24" else self.tar, dest)
            return True

        def upload(folder, path, part=1):
            import tarfile
            with tarfile.open(path) as t:
                names = sorted(m.name for m in t.getmembers() if m.isfile())
            self.uploads[folder if part == 1 else (folder, part)] = names
        rs.download_asset, rs.upload_asset = download, upload

    def tearDown(self):
        for k, v in self.saved.items():
            setattr(rs, k, v)

    def _pull(self):
        import datetime
        return rs.pull(log=self.lines.append, since_days=1, feeds=["pq_", "hansard_"],
                       include=["member-photos"], today=datetime.date(2026, 10, 24))

    def test_only_the_named_feeds_land_and_the_folder_is_not_held(self):
        self.assertEqual(self._pull(), 0)
        self.assertEqual(sorted(os.listdir(os.path.join(self.raw, "2026-10-05"))),
                         ["hansard_search-2.json.gz", "pq_detail-1.json.gz"])
        self.assertNotIn("2026-10-12", self.downloads, "its index has no pq or hansard feed")
        self.assertNotIn("2026-10-05", self.held, "a part must never pass for the published whole")
        self.assertIn("2026-10-24", self.held)
        with open(self.partial) as fh:
            rec = json.load(fh)["2026-10-05"]
        self.assertEqual(rec["sha256"], self.digest)
        self.assertEqual(sorted(rec["files"]), ["hansard_search-2.json.gz", "pq_detail-1.json.gz"])
        self.assertTrue(any("2 file(s) held from older folders by feed" in l for l in self.lines))

    def test_a_push_leaves_a_folder_held_in_part_as_published(self):
        self._pull()
        self.downloads.clear()
        with open(os.path.join(self.raw, "2026-10-24", "new.json.gz"), "wb") as fh:
            fh.write(b"n")
        self.assertEqual(rs.push(log=self.lines.append), 0)
        self.assertNotIn("2026-10-05", self.uploads)
        self.assertNotIn("2026-10-05", self.downloads)
        self.assertIn("new.json.gz", self.uploads["2026-10-24"])
        self.assertIn("feeds", self.side["folders"]["2026-10-24"])
        self.assertTrue(any("1 held in part left as published" in l for l in self.lines))

    def test_a_file_added_to_a_part_merges_the_published_whole_first(self):
        self._pull()
        with open(os.path.join(self.raw, "2026-10-05", "late.json.gz"), "wb") as fh:
            fh.write(b"late")
        rs.push(log=self.lines.append)
        # The published whole is merged in, so only the late file goes up,
        # as the next part (13 November 2026).
        self.assertEqual(self.uploads, {("2026-10-05", 2): ["late.json.gz"]})
        for rel in self.OLD:
            self.assertTrue(os.path.exists(os.path.join(self.raw, "2026-10-05", rel)), rel)

    def test_a_push_indexes_an_unchanged_folder_published_before_the_index(self):
        os.makedirs(os.path.join(self.raw, "2026-10-05"))
        for rel, data in self.OLD.items():
            with open(os.path.join(self.raw, "2026-10-05", rel), "wb") as fh:
                fh.write(data)
        self.held["2026-10-05"] = [self.digest]
        rs.push(log=self.lines.append)
        self.assertEqual(self.side["folders"]["2026-10-05"]["feeds"], ["hansard", "pq", "prov-ab"])
        self.assertNotIn("2026-10-05", self.uploads)

    def test_df_is_printed_on_a_github_runner(self):
        lines = []
        old = os.environ.get("GITHUB_ACTIONS")
        os.environ["GITHUB_ACTIONS"] = "true"
        try:
            rs.print_df(lines.append)
        finally:
            if old is None:
                os.environ.pop("GITHUB_ACTIONS")
            else:
                os.environ["GITHUB_ACTIONS"] = old
        if shutil.which("df"):
            self.assertTrue(any("Filesystem" in l or "Size" in l for l in lines), lines)


def _live(text):
    """The lines of a workflow or script that run, not its comments."""
    return [l for l in text.splitlines() if not l.lstrip().startswith("#")]


def _scripts_run(text):
    """jobs/*.sh a workflow actually runs (not the ones its comments name)."""
    out = []
    for line in _live(text):
        out += re.findall(r"\bbash (jobs/[\w-]+\.sh)", line)
    return sorted(set(out))


def _pull_specs(name, text):
    """[(where, argument string)] of every raw pull a GitHub run of this
    workflow makes: its own steps, and each jobs/ script it runs, whose pull
    takes $RAW_PULL_ARGS from the workflow."""
    specs = []
    for line in _live(text):
        if "raw_state.py --pull" in line:
            specs.append((name, line.split("raw_state.py", 1)[1]))
    env = re.findall(r'^\s*RAW_PULL_ARGS:\s*"([^"]*)"', text, re.M)
    for job in _scripts_run(text):
        src = open(os.path.join(ROOT, job), encoding="utf-8").read()
        for line in _live(src):
            if "raw_state.py --pull" in line:
                specs.append((name + " -> " + job, line.split("raw_state.py", 1)[1]
                              .replace("${RAW_PULL_ARGS:-}", " ".join(env))))
    return specs


def _listed(args, flag):
    out = []
    for m in re.finditer(flag + r"\s+'?([\w.,*-]+)", args):
        out += m.group(1).split(",")
    return out


class WorkflowPullTests(unittest.TestCase):
    """No GitHub job pulls the whole raw archive again (24 October 2026:
    Chris, "Apply all these fixes"). It was 7.7 GB in 78 folders, growing
    some 3-4 GB a week, against the ~14 GB a hosted runner leaves free; the
    Mac Mini keeps the archive and is not bound by this."""

    def _workflows(self):
        import glob
        for path in sorted(glob.glob(os.path.join(WORKFLOWS, "*.yml"))):
            yield os.path.basename(path), open(path, encoding="utf-8").read()

    def test_every_github_pull_is_narrowed(self):
        seen = 0
        for name, text in self._workflows():
            for where, args in _pull_specs(name, text):
                seen += 1
                self.assertIn("--since-days", args, where + ": a raw pull without --since-days "
                              "takes the whole archive onto the runner")
        self.assertGreater(seen, 40)

    def test_a_shared_script_pulls_with_its_workflows_arguments(self):
        """A jobs/ script that pulls takes $RAW_PULL_ARGS (unset on the Mini,
        which pulls it all), and each workflow that runs it sets it."""
        for name, text in self._workflows():
            for job in _scripts_run(text):
                src = open(os.path.join(ROOT, job), encoding="utf-8").read()
                pulls = [l for l in _live(src) if "raw_state.py --pull" in l]
                for line in pulls:
                    self.assertIn("${RAW_PULL_ARGS:-}", line, job)
                if pulls:
                    self.assertTrue(re.search(r'RAW_PULL_ARGS:\s*"--since-days \d', text),
                                    name + " runs " + job + " without RAW_PULL_ARGS")

    def test_every_github_pull_holds_the_member_photos(self):
        """Every page with a member card embeds the thumbnail from
        data/raw/member-photos; without the folder it shows initials."""
        for name, text in self._workflows():
            for where, args in _pull_specs(name, text):
                self.assertIn("member-photos", _listed(args, "--include"), where)

    # Readers that glob a feed across every day folder, and the jobs that run
    # them: the feeds their workflow's pull must name.
    HISTORY = {
        "run_weekly.py": ["pq_", "hansard_", "edm_"],          # stance, spoke, PQ answers
        "run_monday.py": ["division_", "hansard-division_"],   # tracker ledger, UK vote pages
        "tools/score_stance.py": ["pq_", "hansard_", "edm_"],
        "tools/pull_pbc_attendance.py": ["hansard_"],
        "tools/backfill_pq_links.py": ["pq_"],
        "tools/backfill_pq_text.py": ["pq_"],
        "tools/ledger_tracker_divisions.py": ["division_"],
        "tools/retag_passages.py": ["pq_", "hansard_", "edm_"],
        "tools/retag_items.py": ["eu-texts_"],
        "tools/make_politicians.py": ["division_", "hansard-division_"],
        "tools/member_intel.py ca": ["ca-committees_", "ca-secleg-regs_"],
        "tools/sk_rollcalls.py --reclassify": ["sk-rollcalls_doc-"],
    }

    def test_the_history_readers_get_their_feeds(self):
        for name, text in self._workflows():
            run = "\n".join(_live(text) + [l for job in _scripts_run(text) for l in _live(
                open(os.path.join(ROOT, job), encoding="utf-8").read())])
            specs = _pull_specs(name, text)
            if not specs:
                continue
            feeds = set()
            for _where, args in specs:
                feeds.update(_listed(args, "--feeds"))
            for reader, wanted in self.HISTORY.items():
                if reader in run:
                    for feed in wanted:
                        self.assertIn(feed, feeds, "{0} runs {1}, which reads {2} payloads from "
                                      "older folders".format(name, reader, feed))

    def test_the_deploy_gate_holds_the_suites_fixture_folders(self):
        """The suite gates the deploy, and some tests read published folders
        by name (data/raw/2026-08-01/...): the deploy's pull includes each."""
        import glob
        side = rs.load_sidecar()["folders"]
        named = set()
        for path in glob.glob(os.path.join(ROOT, "tests", "*.py")):
            src = open(path, encoding="utf-8").read()
            named.update(re.findall(r'"data", "raw", "([\w.-]+)"', src))
            named.update(re.findall(r"data/raw/([\w-]+)/", src))
        named &= set(side)
        self.assertIn("2026-08-01", named)
        text = open(os.path.join(WORKFLOWS, "deploy-tracker.yml"), encoding="utf-8").read()
        include = set()
        for _where, args in _pull_specs("deploy-tracker.yml", text):
            include.update(_listed(args, "--include"))
        self.assertEqual(sorted(named - include), [])


class MergeDriverTests(unittest.TestCase):
    def test_union_of_folders_later_publish_wins(self):
        ours = {"folders": {"a": {"sha256": "o", "published_utc": "2026-09-07T10:00:00Z"},
                            "b": {"sha256": "ob", "published_utc": "2026-09-07T09:00:00Z"}}}
        theirs = {"folders": {"b": {"sha256": "tb", "published_utc": "2026-09-07T11:00:00Z"},
                              "c": {"sha256": "tc", "published_utc": "2026-09-07T08:00:00Z"}}}
        out = mrg.merge(ours, theirs)
        self.assertEqual(set(out["folders"]), {"a", "b", "c"})
        self.assertEqual(out["folders"]["b"]["sha256"], "tb")
        self.assertEqual(out["folders"]["a"]["sha256"], "o")

    def test_the_same_publish_keeps_the_feed_index_from_either_side(self):
        entry = {"sha256": "s", "published_utc": "2026-10-01T00:00:00Z"}
        for ours, theirs in ((dict(entry, feeds=["pq"]), dict(entry)),
                             (dict(entry), dict(entry, feeds=["pq"]))):
            out = mrg.merge({"folders": {"f": ours}}, {"folders": {"f": theirs}})
            self.assertEqual(out["folders"]["f"]["feeds"], ["pq"])


class RepoWiringTests(unittest.TestCase):
    """The archive leaves git the way the store did: ignored, pointed at."""

    def _rules(self):
        with open(os.path.join(ROOT, ".gitignore"), encoding="utf-8") as fh:
            return [l.strip() for l in fh if l.strip() and not l.lstrip().startswith("#")]

    def test_raw_is_ignored_and_the_sidecar_is_not(self):
        rules = self._rules()
        self.assertIn("data/raw/", rules)
        for rule in rules:
            self.assertNotIn("raw.json", rule, "the raw sidecar is the provenance record")

    def test_no_workflow_stages_the_raw_archive(self):
        import glob
        for path in glob.glob(os.path.join(WORKFLOWS, "*.yml")):
            src = open(path, encoding="utf-8").read()
            import re
            self.assertIsNone(re.search(r"git add[^\n]*data/raw(?![\w./])", src), os.path.basename(path) +
                              ": data/raw is ignored; `git add` of it fails the commit step")

    def test_every_store_publisher_publishes_the_archive_too(self):
        """A workflow that writes the store writes payloads into data/raw on
        the way; publishing one without the other strands provenance."""
        import glob
        for path in glob.glob(os.path.join(WORKFLOWS, "*.yml")):
            src = with_jobs(open(path, encoding="utf-8").read())
            if "db_state.py --push" in src:
                self.assertIn("raw_state.py --push", src, os.path.basename(path))
                self.assertLess(src.index("raw_state.py --push"), src.index("db_state.py --push"),
                                os.path.basename(path) + ": publish the archive before the store")
            if "db_state.py --pull" in src and "coverage-watch" not in path:
                self.assertIn("raw_state.py --pull", src, os.path.basename(path))

    def test_the_archive_writers_without_a_store_publish_it(self):
        for name in ("division-watch.yml", "devolved-watch.yml", "deploy-tracker.yml",
                     "us-division-watch.yml", "ie-division-watch.yml", "au-division-watch.yml"):
            src = with_jobs(open(os.path.join(WORKFLOWS, name), encoding="utf-8").read())
            self.assertIn("raw_state.py --push", src, name)

    def test_the_merge_driver_is_bound(self):
        attrs = open(os.path.join(ROOT, ".gitattributes"), encoding="utf-8").read()
        self.assertIn("data/raw.json merge=raw-sidecar", attrs)


if __name__ == "__main__":
    unittest.main()


class RawReleaseFixture(unittest.TestCase):
    """A raw folder and a release held in memory."""

    FILES = {"a.json.gz": b"a" * 3000, "b.json.gz": b"b" * 3000, "c.json.gz": b"c" * 3000,
             "d/e.pdf.gz": b"e" * 100}

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.raw = os.path.join(self.tmp, "raw")
        os.makedirs(self.raw)
        shutil.copytree(_folder(self.FILES), os.path.join(self.raw, "2026-11-10"))
        self.side = {"folders": {}}
        self.store = {}                       # asset name -> bytes, the "release"
        self.deleted = []
        self.held = {}
        names = ("RAW", "PARTIAL", "PART_BYTES", "load_sidecar", "write_sidecar", "install_merge_driver",
                 "_hold", "_held", "have_gh", "download_asset", "upload_asset", "ensure_release",
                 "origin_sidecar", "local_folders", "delete_asset")
        self.saved = {k: getattr(rs, k) for k in names}
        rs.RAW, rs.PARTIAL = self.raw, os.path.join(self.tmp, ".raw-partial.json")
        rs.INDEX = os.path.join(self.tmp, ".raw-index.json")
        rs.PART_BYTES = 8000                  # about two of the 3 kB files a part
        rs.local_folders = lambda *a, **k: sorted(
            d for d in os.listdir(self.raw) if os.path.isdir(os.path.join(self.raw, d)))
        rs.load_sidecar = lambda *a, **k: self.side
        rs.write_sidecar = lambda *a, **k: None
        rs.install_merge_driver = lambda: None
        rs._hold = lambda folder, digest: self.held.setdefault(folder, []).append(digest)
        rs._held = lambda: self.held
        rs.have_gh = lambda: True
        rs.ensure_release = lambda: True
        rs.origin_sidecar = lambda: {k: dict(v) for k, v in self.side["folders"].items()}
        rs.delete_asset = self.deleted.append

        def upload(folder, path, part=1):
            with open(path, "rb") as fh:
                self.store[rs.asset_name(folder, part)] = fh.read()

        def download(folder, dest, part=1):
            name = rs.asset_name(folder, part)
            if name not in self.store:
                return False
            with open(dest, "wb") as fh:
                fh.write(self.store[name])
            return True
        rs.upload_asset, rs.download_asset = upload, download

    def tearDown(self):
        for k, v in self.saved.items():
            setattr(rs, k, v)

class PartsTests(RawReleaseFixture):
    """A folder too big for one release asset goes up in parts (11 November
    2026: 2026-11-10 was a 2.45 GB tar and the push refused it)."""

    def test_plan_keeps_a_small_folder_in_one_part(self):
        self.assertEqual(len(rs.plan_parts(os.path.join(self.raw, "2026-11-10"), 10 ** 9)), 1)

    def test_names_part_one_as_before(self):
        self.assertEqual(rs.asset_name("2026-11-10"), "raw-2026-11-10.tar")
        self.assertEqual(rs.asset_name("2026-11-10", 2), "raw-2026-11-10.part2.tar")

    def test_push_in_parts_then_pull_it_back_whole(self):
        folder = os.path.join(self.raw, "2026-11-10")
        digest = rs.folder_digest(folder)[0]
        self.assertEqual(rs.push(log=lambda *a: None), 0)
        entry = self.side["folders"]["2026-11-10"]
        self.assertGreater(entry["parts"], 1)
        self.assertEqual(entry["sha256"], digest)
        self.assertEqual(sorted(self.store), sorted(rs.asset_name("2026-11-10", i)
                                                    for i in range(1, entry["parts"] + 1)))
        for blob in self.store.values():
            self.assertLessEqual(len(blob), 8000 + 3000)
        # A fresh checkout pulls every part and gets the whole folder back.
        shutil.rmtree(self.raw)
        os.makedirs(self.raw)
        self.held.clear()
        self.assertEqual(rs.pull(log=lambda *a: None), 0)
        self.assertEqual(rs.folder_digest(folder)[0], digest)

    def test_a_missing_later_part_is_refused_not_half_pulled(self):
        # Refused as a [gap] (13 November 2026): the folder is not half
        # pulled, and the job behind the pull still runs.
        self.assertEqual(rs.push(log=lambda *a: None), 0)
        del self.store[rs.asset_name("2026-11-10", 2)]
        shutil.rmtree(self.raw)
        os.makedirs(self.raw)
        self.held.clear()
        lines = []
        self.assertEqual(rs.pull(log=lines.append), 0)
        self.assertFalse(os.path.exists(os.path.join(self.raw, "2026-11-10")))
        self.assertTrue(any("[gap]" in l and "part 2" in l for l in lines), lines)

    def test_a_smaller_republish_drops_the_parts_it_no_longer_needs(self):
        self.assertEqual(rs.push(log=lambda *a: None), 0)
        parts = self.side["folders"]["2026-11-10"]["parts"]
        rs.PART_BYTES = 10 ** 9
        rs.save_index({})                     # no add-on record: it goes up whole
        with open(os.path.join(self.raw, "2026-11-10", "new.json.gz"), "wb") as fh:
            fh.write(b"n")
        self.assertEqual(rs.push(log=lambda *a: None), 0)
        self.assertNotIn("parts", self.side["folders"]["2026-11-10"])
        self.assertEqual(self.deleted, [rs.asset_name("2026-11-10", i) for i in range(2, parts + 1)])


class LostPartTests(RawReleaseFixture):
    """Two jobs publishing one folder at once lost parts of it (11 December 2026)."""

    DAY = "2026-11-10"

    def republish(self, lose):
        self.assertEqual(rs.push(log=lambda *a: None), 0)
        parts = self.side["folders"][self.DAY]["parts"]
        self.assertGreaterEqual(parts, 2)
        # Two more add-ons, as later runs of the day send.
        for i, body in ((parts + 1, b"x"), (parts + 2, b"y")):
            rel = "late{0}.gz".format(i)
            path = os.path.join(self.raw, self.DAY, rel)
            with open(path, "wb") as fh:
                fh.write(body)
            tar = os.path.join(self.tmp, "t.tar")
            rs.make_tar(os.path.join(self.raw, self.DAY), tar, [rel])
            rs.upload_asset(self.DAY, tar, part=i)
        self.side["folders"][self.DAY].update(
            parts=parts + 2, sha256=rs.folder_digest(os.path.join(self.raw, self.DAY))[0])
        before = dict(self.store)
        for i in lose(parts):
            del self.store[rs.asset_name(self.DAY, i)]
        return before

    def whole(self):
        shutil.rmtree(self.raw)
        os.makedirs(self.raw)
        self.held.clear()
        self.assertEqual(rs.pull(log=lambda *a: None), 0)
        return rs.folder_digest(os.path.join(self.raw, self.DAY))[0]

    def test_lost_parts_are_published_again_and_nothing_else_is_touched(self):
        before = self.republish(lambda n: [n, n + 1])
        kept = {k: v for k, v in self.store.items()}
        self.assertLess(len(kept), len(before))
        self.assertEqual(rs.fill_parts(self.DAY, log=lambda *a: None), 0)
        self.assertEqual({k: self.store[k] for k in kept}, kept)
        self.assertEqual(sorted(self.store), sorted(before))
        self.assertEqual(self.deleted, [])
        self.assertEqual(self.whole(), self.side["folders"][self.DAY]["sha256"])

    def test_a_file_only_the_release_has_joins_this_copy(self):
        self.republish(lambda n: [n])
        day = os.path.join(self.raw, self.DAY)
        os.remove(os.path.join(day, "late{0}.gz".format(self.side["folders"][self.DAY]["parts"])))
        short = rs.folder_digest(day)[0]
        self.side["folders"][self.DAY]["sha256"] = short
        self.assertEqual(rs.fill_parts(self.DAY, log=lambda *a: None), 0)
        entry = self.side["folders"][self.DAY]
        self.assertNotEqual(entry["sha256"], short)
        self.assertEqual(self.whole(), entry["sha256"])

    def test_a_copy_that_is_not_the_published_content_sends_nothing(self):
        self.republish(lambda n: [n])
        kept = dict(self.store)
        with open(os.path.join(self.raw, self.DAY, "a.json.gz"), "wb") as fh:
            fh.write(b"other")
        self.assertEqual(rs.fill_parts(self.DAY, log=lambda *a: None), 1)
        self.assertEqual(self.store, kept)

    def test_a_whole_folder_is_left_alone(self):
        self.republish(lambda n: [])
        kept = dict(self.store)
        self.assertEqual(rs.fill_parts(self.DAY, log=lambda *a: None), 0)
        self.assertEqual(self.store, kept)

    def test_a_folder_published_while_this_one_packed_is_not_replaced(self):
        self.assertEqual(rs.push(log=lambda *a: None), 0)
        kept, entry = dict(self.store), dict(self.side["folders"][self.DAY])
        with open(os.path.join(self.raw, self.DAY, "new.gz"), "wb") as fh:
            fh.write(b"n")
        seen = iter([{self.DAY: entry}])
        rs.origin_sidecar = lambda: next(seen, {self.DAY: dict(entry, sha256="another job's")})
        lines = []
        rs.push(log=lines.append)
        self.assertEqual(self.store, kept)
        self.assertEqual(self.deleted, [])
        self.assertTrue(any("another job published it" in l for l in lines), lines)


class AddOnTests(RawReleaseFixture):
    """A push sends only the files added since this copy's own publish, as
    the next part (12 November 2026: today's folder went up whole 7 to 18
    times a day from the Mini)."""

    def setUp(self):
        super().setUp()
        rs.PART_BYTES = 10 ** 9
        self.folder = os.path.join(self.raw, "2026-11-10")
        self.log = []

    def add(self, name, data=b"new"):
        with open(os.path.join(self.folder, name), "wb") as fh:
            fh.write(data)

    def push(self):
        self.assertEqual(rs.push(log=self.log.append), 0)
        return self.side["folders"]["2026-11-10"]

    def pull_fresh(self):
        shutil.rmtree(self.raw)
        os.makedirs(self.raw)
        self.held.clear()
        self.assertEqual(rs.pull(log=lambda *a: None), 0)

    def test_new_files_go_up_as_the_next_part_only(self):
        self.push()
        first = dict(self.store)
        self.add("f.json.gz")
        self.add("g.json.gz", b"g" * 10)
        entry = self.push()
        self.assertEqual(entry["parts"], 2)
        self.assertEqual(self.store[rs.asset_name("2026-11-10")], first[rs.asset_name("2026-11-10")])
        self.assertEqual(rs._tar_names_of(self.store[rs.asset_name("2026-11-10", 2)]),
                         ["f.json.gz", "g.json.gz"])
        self.assertEqual(entry["sha256"], rs.folder_digest(self.folder)[0])
        self.assertEqual(self.deleted, [])
        self.assertTrue(any("added 2 new file(s)" in ln for ln in self.log))

    def test_add_ons_pull_back_to_the_whole_folder(self):
        self.push()
        self.add("f.json.gz")
        self.push()
        self.add("h.json.gz")
        entry = self.push()
        self.assertEqual(entry["parts"], 3)
        digest = rs.folder_digest(self.folder)[0]
        self.pull_fresh()
        self.assertEqual(rs.folder_digest(self.folder)[0], digest)

    def test_a_changed_published_file_goes_up_in_the_add_on(self):
        # 14 November 2026: Brazil's member lists, re-read with new bytes by
        # every history-backfill step, sent the day folder whole six times.
        self.push()
        self.add("a.json.gz", b"changed")
        self.add("f.json.gz")
        entry = self.push()
        self.assertEqual(entry["parts"], 2)
        self.assertEqual(rs._tar_names_of(self.store[rs.asset_name("2026-11-10", 2)]),
                         ["a.json.gz", "f.json.gz"])
        digest = rs.folder_digest(self.folder)[0]
        self.assertEqual(entry["sha256"], digest)
        self.pull_fresh()                     # the later part's copy wins
        self.assertEqual(rs.folder_digest(self.folder)[0], digest)
        with open(os.path.join(self.folder, "a.json.gz"), "rb") as fh:
            self.assertEqual(fh.read(), b"changed")

    def test_a_file_changed_twice_pulls_back_as_the_latest(self):
        self.push()
        self.add("a.json.gz", b"second")
        self.push()
        self.add("a.json.gz", b"third")
        entry = self.push()
        self.assertEqual(entry["parts"], 3)
        digest = rs.folder_digest(self.folder)[0]
        self.pull_fresh()
        self.assertEqual(rs.folder_digest(self.folder)[0], digest)

    def test_a_published_file_gone_from_here_sends_the_folder_whole(self):
        self.push()
        os.remove(os.path.join(self.folder, "a.json.gz"))
        self.add("f.json.gz")
        self.assertNotIn("parts", self.push())

    def test_a_folder_another_writer_moved_sends_only_this_copys_files(self):
        # 13 November 2026: after GitHub's US-weekly half republished the
        # day's folder, every Mini push sent it whole (453 MB an afternoon).
        self.push()
        self.held["2026-11-10"] = []          # this copy never saw what is published
        self.add("f.json.gz")
        entry = self.push()
        self.assertEqual(entry["parts"], 2)
        self.assertEqual(rs._tar_names_of(self.store[rs.asset_name("2026-11-10", 2)]),
                         ["f.json.gz"])
        self.assertEqual(entry["sha256"], rs.folder_digest(self.folder)[0])

    def other_writer_adds(self, name, data):
        """Another checkout publishes the folder whole with one more file."""
        other = tempfile.mkdtemp(dir=self.tmp)
        shutil.copytree(self.folder, os.path.join(other, "f"))
        with open(os.path.join(other, "f", name), "wb") as fh:
            fh.write(data)
        tar = os.path.join(other, "t.tar")
        rs.make_tar(os.path.join(other, "f"), tar)
        with open(tar, "rb") as fh:
            self.store = {rs.asset_name("2026-11-10"): fh.read()}
        digest = rs.folder_digest(os.path.join(other, "f"))[0]
        entry = dict(self.side["folders"]["2026-11-10"], sha256=digest)
        entry.pop("parts", None)
        origin = {"2026-11-10": entry}
        rs.origin_sidecar = lambda: {k: dict(v) for k, v in origin.items()}
        return digest

    def test_another_writers_files_are_merged_and_only_ours_go_up(self):
        self.push()
        self.other_writer_adds("github.json.gz", b"from github")
        self.add("mini.json.gz", b"from the mini")
        entry = self.push()
        self.assertEqual(entry["parts"], 2)
        self.assertEqual(rs._tar_names_of(self.store[rs.asset_name("2026-11-10", 2)]),
                         ["mini.json.gz"])
        self.assertTrue(os.path.exists(os.path.join(self.folder, "github.json.gz")))
        digest = rs.folder_digest(self.folder)[0]
        self.assertEqual(entry["sha256"], digest)
        self.assertEqual(self.deleted, [])
        self.pull_fresh()
        self.assertEqual(rs.folder_digest(self.folder)[0], digest)

    def test_a_merged_folder_with_a_clashing_file_sends_this_copys_version(self):
        self.push()
        self.other_writer_adds("both.json.gz", b"github's copy")
        self.add("both.json.gz", b"the mini's copy")
        entry = self.push()
        self.assertEqual(entry["parts"], 2)
        self.assertEqual(rs._tar_names_of(self.store[rs.asset_name("2026-11-10", 2)]),
                         ["both.json.gz"])
        digest = rs.folder_digest(self.folder)[0]
        self.assertEqual(entry["sha256"], digest)
        self.pull_fresh()
        self.assertEqual(rs.folder_digest(self.folder)[0], digest)

    def test_nothing_new_after_the_merge_adopts_the_published_entry(self):
        self.push()
        digest = self.other_writer_adds("github.json.gz", b"from github")
        before = dict(self.store)
        entry = self.push()
        self.assertEqual(entry["sha256"], digest)
        self.assertEqual(self.store, before)          # nothing uploaded
        self.add("mini.json.gz")
        rs.origin_sidecar = lambda: {k: dict(v) for k, v in self.side["folders"].items()}
        self.assertEqual(self.push()["parts"], 2)     # and the next push is an add-on

    def test_past_the_part_limit_it_is_republished_whole(self):
        rs.MAX_PARTS, saved = 3, rs.MAX_PARTS
        try:
            self.push()
            self.add("f.json.gz")
            self.push()
            self.add("g.json.gz")
            self.assertEqual(self.push()["parts"], 3)
            self.add("h.json.gz")
            entry = self.push()
            self.assertNotIn("parts", entry)
            self.assertEqual(self.deleted, [rs.asset_name("2026-11-10", 2),
                                            rs.asset_name("2026-11-10", 3)])
        finally:
            rs.MAX_PARTS = saved

    def test_an_unchanged_folder_is_recorded_for_the_next_add_on(self):
        self.push()
        rs.save_index({})
        self.push()                           # unchanged: records the file set
        self.add("f.json.gz")
        self.assertEqual(self.push()["parts"], 2)

    def test_the_add_on_follows_the_published_part_count(self):
        self.push()
        self.add("f.json.gz")
        self.push()                           # two parts
        # Another writer republished the same digest whole, in one part.
        origin = {k: dict(v) for k, v in self.side["folders"].items()}
        origin["2026-11-10"].pop("parts")
        self.side["folders"]["2026-11-10"]["parts"] = 5   # a stale local count
        rs.origin_sidecar = lambda: origin
        self.add("g.json.gz")
        entry = self.push()
        self.assertEqual(entry["parts"], 2)
        self.assertEqual(rs._tar_names_of(self.store[rs.asset_name("2026-11-10", 2)]),
                         ["g.json.gz"])


class SeedAndStatCacheTests(RawReleaseFixture):
    """A pull copies a folder from a local copy of the archive that already
    holds it, and trusts size and mtime to call a folder current (27 November
    2026: the Mini's deploy lane spent 11 to 53 minutes pulling what the
    writers' clone beside it already had, and 5 minutes re-hashing 20 GB)."""

    def setUp(self):
        super().setUp()
        self.assertEqual(rs.push(log=lambda *a: None), 0)
        self.digest = self.side["folders"]["2026-11-10"]["sha256"]
        self.seed = os.path.join(self.tmp, "seed", "raw")
        shutil.copytree(os.path.join(self.raw, "2026-11-10"), os.path.join(self.seed, "2026-11-10"))
        shutil.rmtree(self.raw)
        os.makedirs(self.raw)
        self.held.clear()
        self.downloads = []
        real = rs.download_asset

        def counting(folder, dest, part=1):
            self.downloads.append(folder)
            return real(folder, dest, part)
        rs.download_asset = counting

    def test_a_matching_seed_folder_is_copied_not_downloaded(self):
        logs = []
        self.assertEqual(rs.pull(log=logs.append, seed=self.seed), 0)
        self.assertEqual(self.downloads, [])
        self.assertEqual(rs.folder_digest(os.path.join(self.raw, "2026-11-10"))[0], self.digest)
        self.assertEqual(self.held["2026-11-10"], [self.digest])
        self.assertTrue(any("1 folder(s) copied from the local archive" in l for l in logs))

    def test_a_seed_folder_that_differs_is_ignored_and_the_asset_downloaded(self):
        with open(os.path.join(self.seed, "2026-11-10", "a.json.gz"), "wb") as fh:
            fh.write(b"changed")
        self.assertEqual(rs.pull(log=lambda *a: None, seed=self.seed), 0)
        self.assertEqual(set(self.downloads), {"2026-11-10"})   # every part of it
        self.assertEqual(rs.folder_digest(os.path.join(self.raw, "2026-11-10"))[0], self.digest)

    def test_a_local_file_the_seed_lacks_stays(self):
        mine = os.path.join(self.raw, "2026-11-10", "mine.json.gz")
        os.makedirs(os.path.dirname(mine))
        with open(mine, "wb") as fh:
            fh.write(b"this lane's own payload")
        self.assertEqual(rs.pull(log=lambda *a: None, seed=self.seed), 0)
        self.assertEqual(self.downloads, [])
        self.assertTrue(os.path.exists(mine))
        self.assertTrue(os.path.exists(os.path.join(self.raw, "2026-11-10", "d", "e.pdf.gz")))

    def test_a_local_file_that_differs_stays_and_the_seed_is_still_used(self):
        # 28 November 2026: the lane's own copy of two published files
        # differed, so the seed gave up and 570 MB came down from GitHub.
        mine = os.path.join(self.raw, "2026-11-10", "a.json.gz")
        os.makedirs(os.path.dirname(mine))
        with open(mine, "wb") as fh:
            fh.write(b"this lane's own bytes")
        self.assertEqual(rs.pull(log=lambda *a: None, seed=self.seed), 0)
        self.assertEqual(self.downloads, [])
        with open(mine, "rb") as fh:
            self.assertEqual(fh.read(), b"this lane's own bytes")      # never overwritten
        self.assertTrue(os.path.exists(os.path.join(self.raw, "2026-11-10", "d", "e.pdf.gz")))
        self.assertEqual(self.held["2026-11-10"], [self.digest])

    def write_seed_state(self, held, partial=None):
        base = os.path.dirname(self.seed)
        with open(os.path.join(base, ".raw-pulled"), "w") as fh:
            json.dump(held, fh)
        if partial is not None:
            with open(os.path.join(base, ".raw-partial.json"), "w") as fh:
                json.dump(partial, fh)

    def test_a_seed_that_holds_the_published_digest_plus_new_files_is_used(self):
        # 16 December 2026: today's folder in the writers' clone had moved
        # past the published digest, so each lane downloaded 2.7 GB.
        with open(os.path.join(self.seed, "2026-11-10", "newer.json.gz"), "wb") as fh:
            fh.write(b"saved by the writers since")
        self.write_seed_state({"2026-11-10": [self.digest]})
        self.assertEqual(rs.pull(log=lambda *a: None, seed=self.seed), 0)
        self.assertEqual(self.downloads, [])
        self.assertTrue(os.path.exists(os.path.join(self.raw, "2026-11-10", "d", "e.pdf.gz")))
        self.assertTrue(os.path.exists(os.path.join(self.raw, "2026-11-10", "newer.json.gz")))
        self.assertEqual(self.held["2026-11-10"], [self.digest])

    def test_a_seed_holding_another_digest_or_in_part_is_not_trusted(self):
        with open(os.path.join(self.seed, "2026-11-10", "newer.json.gz"), "wb") as fh:
            fh.write(b"x")
        for held, partial in (({"2026-11-10": ["0" * 64]}, None),
                              ({"2026-11-10": [self.digest]}, {"2026-11-10": {"pruned": True}})):
            self.downloads.clear()
            self.held.clear()
            shutil.rmtree(self.raw)
            os.makedirs(self.raw)
            self.write_seed_state(held, partial)
            self.assertEqual(rs.pull(log=lambda *a: None, seed=self.seed), 0)
            self.assertEqual(set(self.downloads), {"2026-11-10"})

    def test_a_seed_with_fewer_files_than_published_is_not_trusted(self):
        os.remove(os.path.join(self.seed, "2026-11-10", "a.json.gz"))
        self.write_seed_state({"2026-11-10": [self.digest]})
        self.assertEqual(rs.pull(log=lambda *a: None, seed=self.seed), 0)
        self.assertEqual(set(self.downloads), {"2026-11-10"})

    def test_the_seed_comes_from_the_environment_too(self):
        os.environ["RAW_PULL_SEED"] = self.seed
        try:
            self.assertEqual(rs.pull(log=lambda *a: None), 0)
        finally:
            del os.environ["RAW_PULL_SEED"]
        self.assertEqual(self.downloads, [])

    def test_a_current_folder_is_judged_by_size_and_mtime_once_hashed(self):
        self.assertEqual(rs.pull(log=lambda *a: None, seed=self.seed), 0)
        self.assertTrue(os.path.exists(rs.stat_cache_path()))
        # Same size, same mtime, different bytes: the cache, not a re-read, decides.
        f = os.path.join(self.raw, "2026-11-10", "a.json.gz")
        st = os.stat(f)
        with open(f, "wb") as fh:
            fh.write(b"z" * st.st_size)
        os.utime(f, ns=(st.st_atime_ns, st.st_mtime_ns))
        logs = []
        self.assertEqual(rs.pull(log=logs.append), 0)
        self.assertEqual(self.downloads, [])
        self.assertTrue(any("0 folder(s) fetched, 1 already current" in l for l in logs))

    def test_a_held_folder_with_a_file_of_its_own_is_not_downloaded_again(self):
        self.assertEqual(rs.pull(log=lambda *a: None, seed=self.seed), 0)
        self.side["folders"]["2026-11-10"]["files"] = len(self.FILES)
        mine = os.path.join(self.raw, "2026-11-10", "mine.json.gz")
        with open(mine, "wb") as fh:
            fh.write(b"this lane's own payload")
        self.assertNotEqual(rs.folder_digest(os.path.join(self.raw, "2026-11-10"))[0], self.digest)
        logs = []
        self.assertEqual(rs.pull(log=logs.append), 0)
        self.assertEqual(self.downloads, [])
        self.assertTrue(any("0 folder(s) fetched, 1 already current" in l for l in logs))

    def test_a_held_folder_missing_files_is_pulled_again(self):
        self.assertEqual(rs.pull(log=lambda *a: None, seed=self.seed), 0)
        self.side["folders"]["2026-11-10"]["files"] = len(self.FILES)
        os.remove(os.path.join(self.raw, "2026-11-10", "a.json.gz"))
        self.assertEqual(rs.pull(log=lambda *a: None), 0)
        self.assertEqual(set(self.downloads), {"2026-11-10"})
        self.assertEqual(rs.folder_digest(os.path.join(self.raw, "2026-11-10"))[0], self.digest)

    def test_the_cli_passes_the_seed(self):
        got = {}
        saved = rs.pull
        rs.pull = lambda **kw: got.update(kw) or 0
        argv = sys.argv
        sys.argv = ["raw_state.py", "--pull", "--seed", self.seed]
        try:
            self.assertEqual(rs.main(), 0)
        finally:
            rs.pull, sys.argv = saved, argv
        self.assertEqual(got["seed"], self.seed)


class RetentionTests(RawReleaseFixture):
    """LOCAL RETENTION (12 November 2026, Chris: "Do 1 and 2"): with
    RAW_KEEP_DAYS set, a push trims fully published day folders older than
    that to the history feeds; the release keeps them whole."""

    OLD = {"hansard_search-1.json.gz": b"h" * 500, "division_cdetail-9.json.gz": b"d" * 500,
           "br-pq-answers_ric-1.json.gz": b"p" * 5000, "prov-nu_hansard-x.json.gz": b"n" * 5000}

    def setUp(self):
        super().setUp()
        shutil.copytree(_folder(self.OLD), os.path.join(self.raw, "2026-09-20"))
        shutil.copytree(_folder(self.OLD), os.path.join(self.raw, "2026-08-01"))   # a fixture
        self.env = dict(os.environ)

    def tearDown(self):
        os.environ.clear()
        os.environ.update(self.env)
        super().tearDown()

    def names(self, folder):
        return sorted(os.listdir(os.path.join(self.raw, folder)))

    def test_off_unless_set(self):
        os.environ.pop("RAW_KEEP_DAYS", None)
        self.assertEqual(rs.push(log=lambda *a: None), 0)
        self.assertEqual(len(self.names("2026-09-20")), 4)
        for bad in ("", "0", "x", "-3"):
            self.assertIsNone(rs.keep_days_env({"RAW_KEEP_DAYS": bad}))
        self.assertEqual(rs.keep_days_env({"RAW_KEEP_DAYS": "30"}), 30)

    def test_push_trims_old_published_folders_and_pull_leaves_them(self):
        # Counted from 10 November, the folder that must stay: a fixed 30 days
        # passed it on 11 December 2026 and the suite failed by the calendar.
        os.environ["RAW_KEEP_DAYS"] = str((datetime.date.today() - datetime.date(2026, 11, 10)).days + 5)
        self.assertEqual(rs.push(log=lambda *a: None), 0)
        published = dict(self.store)
        self.assertIn("raw-2026-09-20.tar", published)                      # sent whole first
        self.assertEqual(self.names("2026-09-20"),
                         ["division_cdetail-9.json.gz", "hansard_search-1.json.gz"])
        self.assertEqual(len(self.names("2026-08-01")), 4)                  # fixtures stay whole
        self.assertEqual(len(self.names("2026-11-10")), 4)                  # recent stays whole
        rec = rs.load_partial()["2026-09-20"]
        self.assertTrue(rec["pruned"])
        self.assertEqual(rec["sha256"], self.side["folders"]["2026-09-20"]["sha256"])
        # A second push sends nothing and keeps the whole folder published.
        self.assertEqual(rs.push(log=lambda *a: None), 0)
        self.assertEqual(self.store, published)
        self.assertNotIn("raw-2026-09-20.tar", self.deleted)
        # A pull leaves the trimmed folder trimmed while retention is on ...
        fetched = []
        orig = rs.download_asset
        rs.download_asset = lambda folder, dest, part=1: fetched.append(folder) or orig(folder, dest, part)
        self.assertEqual(rs.pull(log=lambda *a: None), 0)
        self.assertNotIn("2026-09-20", fetched)
        self.assertEqual(len(self.names("2026-09-20")), 2)
        # ... and brings it back whole once retention is off.
        del os.environ["RAW_KEEP_DAYS"]
        self.assertEqual(rs.pull(log=lambda *a: None), 0)
        self.assertIn("2026-09-20", fetched)
        self.assertEqual(len(self.names("2026-09-20")), 4)

    def test_a_file_added_to_a_trimmed_folder_merges_before_upload(self):
        """A trimmed folder that changes is merged with its published copy
        first, so the upload never replaces the whole with the trimmed part
        (review on PR #610)."""
        os.environ["RAW_KEEP_DAYS"] = "30"
        self.assertEqual(rs.push(log=lambda *a: None), 0)
        self.assertEqual(len(self.names("2026-09-20")), 2)
        with open(os.path.join(self.raw, "2026-09-20", "hansard_search-2.json.gz"), "wb") as f:
            f.write(b"late" * 100)
        del os.environ["RAW_KEEP_DAYS"]
        self.assertEqual(rs.push(log=lambda *a: None), 0)
        self.assertEqual(len(self.names("2026-09-20")), 5)                  # 4 merged back + the new one
        names = []
        for asset, data in self.store.items():
            if asset.startswith("raw-2026-09-20"):
                names += rs._tar_names_of(data)
        for name in list(self.OLD) + ["hansard_search-2.json.gz"]:
            self.assertIn(name, names)

    def test_an_unpublished_or_changed_folder_is_never_trimmed(self):
        import datetime
        partial = {}
        got = rs.prune_local({}, partial, 30, today=datetime.date(2026, 11, 12), log=lambda *a: None)
        self.assertEqual(got, (0, 0))                                       # nothing published
        side = {"2026-09-20": {"sha256": "0" * 64}}                         # not this content
        got = rs.prune_local(side, partial, 30, today=datetime.date(2026, 11, 12), log=lambda *a: None)
        self.assertEqual(got, (0, 0))
        self.assertEqual(len(self.names("2026-09-20")), 4)


class StatCacheTests(unittest.TestCase):
    """13 November 2026: a push re-hashed every kept day; now only changed files."""

    def test_a_linked_path_finds_the_real_paths_records(self):
        # 29 November 2026: the deploy named the writers' copy through a link
        # and missed every record in its cache, so each seeded folder was hashed.
        real = os.path.realpath(tempfile.mkdtemp())
        with open(os.path.join(real, "a.json.gz"), "wb") as h:
            h.write(b"one")
        link = os.path.join(tempfile.mkdtemp(), "linked")
        os.symlink(real, link)
        cache = {}
        rs.file_shas(real, cache)
        cache[os.path.join(real, "a.json.gz")][2] = "recorded"
        self.assertEqual(rs.file_shas(link, cache)["a.json.gz"], "recorded")
        self.assertEqual(len(cache), 1)

    def test_saving_drops_only_files_no_longer_there(self):
        d = os.path.realpath(tempfile.mkdtemp())
        for name in ("a.json.gz", "b.json.gz"):
            with open(os.path.join(d, name), "wb") as h:
                h.write(name.encode())
        cache = {}
        rs.file_shas(d, cache)
        os.remove(os.path.join(d, "b.json.gz"))
        cache[os.path.join(d, "gone", "c.json.gz")] = [1, 1, "x"]     # a folder now deleted
        out = os.path.join(tempfile.mkdtemp(), "stat.json")
        rs.save_stat_cache(cache, out)
        self.assertEqual(sorted(rs.load_stat_cache(out)), [os.path.join(d, "a.json.gz")])

    def test_unchanged_file_is_not_read_again(self):
        d = tempfile.mkdtemp()
        with open(os.path.join(d, "a.json.gz"), "wb") as h:
            h.write(b"one")
        cache = {}
        first = rs.file_shas(d, cache)
        full = os.path.join(os.path.realpath(d), "a.json.gz")    # keys are real paths
        self.assertIn(full, cache)
        cache[full][2] = "recorded"          # a hit returns the record, unread
        self.assertEqual(rs.file_shas(d, cache)["a.json.gz"], "recorded")
        with open(full, "wb") as h:          # a change in size is read again
            h.write(b"three")
        again = rs.file_shas(d, cache)
        self.assertNotEqual(again["a.json.gz"], "recorded")
        self.assertNotEqual(again["a.json.gz"], first["a.json.gz"])

    def test_saved_cache_drops_files_no_longer_there(self):
        d = tempfile.mkdtemp()
        path = os.path.join(d, ".raw-stat.json")
        keep = os.path.join(d, "k")
        open(keep, "w").close()
        rs.save_stat_cache({keep: [0, 1, "x"], os.path.join(d, "gone"): [0, 1, "y"]}, path)
        self.assertEqual(list(rs.load_stat_cache(path)), [keep])

    def test_cache_lives_beside_the_index(self):
        self.assertEqual(os.path.dirname(rs.stat_cache_path()), os.path.dirname(rs.INDEX))


class PushOnlyTests(RawReleaseFixture):
    """--push --only names the day folders to publish (20 November 2026: the
    deploy wrote one file in today's folder and sent five day folders whole)."""

    def setUp(self):
        super().setUp()
        rs.PART_BYTES = 10 ** 9
        self.folder = os.path.join(self.raw, "2026-11-10")
        self.log = []

    add = AddOnTests.add
    push = AddOnTests.push

    def test_only_the_named_folder_goes_up(self):
        self.push()
        other = os.path.join(self.raw, "2026-11-09")
        os.makedirs(other, exist_ok=True)
        with open(os.path.join(other, "x.json.gz"), "wb") as fh:
            fh.write(b"x")
        self.add("f.json.gz")
        self.assertEqual(rs.push(log=self.log.append, only=["2026-11-10"]), 0)
        self.assertNotIn("2026-11-09", self.side["folders"])
        self.assertEqual(self.side["folders"]["2026-11-10"]["parts"], 2)


from unittest import mock  # noqa: E402


class PartCapTests(unittest.TestCase):
    """22 December 2026: more parts while the release has room."""

    def test_roomy_only_below_the_asset_room(self):
        with mock.patch.dict(os.environ, {"RAW_MAX_PARTS": "96"}):
            self.assertEqual(rs.part_cap(540), 96)
            self.assertEqual(rs.part_cap(rs.RELEASE_ASSET_ROOM), rs.MAX_PARTS)
            self.assertEqual(rs.part_cap(None), rs.MAX_PARTS)

    def test_zero_keeps_the_old_cap(self):
        with mock.patch.dict(os.environ, {"RAW_MAX_PARTS": "0"}):
            self.assertEqual(rs.part_cap(10), rs.MAX_PARTS)
