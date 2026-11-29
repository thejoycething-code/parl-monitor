"""Posting approved live clips to X (src/xpost.py): the signing and the text."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src import livewatch as lw, xpost  # noqa: E402


class SigningTests(unittest.TestCase):
    def test_xs_worked_example(self):
        # X's "Creating a signature" guide: the signature it arrives at.
        params = {"status": "Hello Ladies + Gentlemen, a signed OAuth request!", "include_entities": "true",
                  "oauth_consumer_key": "xvz1evFS4wEEPTGEFPHBog",
                  "oauth_nonce": "kYjzVBB8Y0ZFabxSWbWovY3uYSQ2pTgmZeNu2VS4cg",
                  "oauth_signature_method": "HMAC-SHA1", "oauth_timestamp": "1318622958",
                  "oauth_token": "370773112-GmHxMAgYyLbNEtIKZeRNFsMKPR9EyMZeS9weJAEb", "oauth_version": "1.0"}
        sig = xpost.signature("POST", "https://api.twitter.com/1.1/statuses/update.json", params,
                              "kAcSOqF21Fu85e7zjz7ZN2U4ZRhfV3WpwPAoE3Z7kBw",
                              "LswwdoUaIvS8ltyTt5jkRh4J50vUPVVHtR2YPi5kE")
        self.assertEqual(sig, "hCtSmYh+iHYCEqBWrE7C7hYmtUk=")

    def test_header_carries_every_oauth_field(self):
        s = {"x_api_key": "k", "x_api_secret": "ks", "x_access_token": "t", "x_access_secret": "ts"}
        h = xpost.auth_header("POST", "https://api.x.com/2/tweets", None, s, nonce="n", timestamp=1)
        for f in ("oauth_consumer_key", "oauth_token", "oauth_nonce", "oauth_signature", "oauth_timestamp"):
            self.assertIn(f, h)

    def test_missing_keys(self):
        self.assertEqual(xpost.missing_keys({"x_api_key": "k"}), ["x_api_secret", "x_access_token", "x_access_secret"])


class TextTests(unittest.TestCase):
    LINK = "https://parliamentlive.tv/Event/Index/0d4a7a2e-0000-0000-0000-000000000000?in=02:13:45"

    def test_fits_280_with_links_counted_as_23(self):
        t = xpost.tweet_text("Jim Shannon (DUP, Strangford)", "word " * 300, self.LINK)
        self.assertLessEqual(xpost.weighted_length(t), 280)
        self.assertIn(self.LINK, t)
        self.assertIn("UK Parliament", t)
        self.assertEqual(lw.post_problems(t, self.LINK), [])

    def test_short_passage_is_whole(self):
        t = xpost.tweet_text("Jim Shannon", "It is wrong.", self.LINK)
        self.assertIn("“It is wrong.”", t)


if __name__ == "__main__":
    unittest.main()


class TickPostsTests(unittest.TestCase):
    """tools/live_clip.py: an approver's tick posts to X at once; a cross never does."""

    def setUp(self):
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
        import live_clip
        self.lc = live_clip
        self.sent, self.posted = [], []
        self.reactions = []
        self._slack, self._post = live_clip._slack, xpost.post

        def fake_slack(_s, method, payload=None, get=None):
            if method == "reactions.get":
                return {"ok": True, "message": {"reactions": self.reactions}}
            self.sent.append(payload)
            return {"ok": True}
        live_clip._slack = fake_slack
        xpost.post = lambda text, video, _s, log=None: self.posted.append((text, video)) or "https://x.com/i/web/status/1"
        self.cfg = {"approvers": ["U1"], "x": {"enabled": True}}
        link = "https://parliamentlive.tv/Event/Index/g?in=00:01:00"
        self.clip = {"id": "c1", "status": "in review", "slack": {"channel": "C", "ts": "1.0"}, "member": {"name": "A"},
                     "passage": "Words.", "link": link, "files": {"landscape": "/tmp/a.mp4"},
                     "post": xpost.tweet_text("A", "Words.", link)}

    def tearDown(self):
        self.lc._slack, xpost.post = self._slack, self._post

    def test_tick_posts(self):
        self.reactions = [{"name": "white_check_mark", "users": ["U1"]}]
        self.assertTrue(self.lc._approve_one(self.clip, {}, self.cfg, {}))
        self.assertEqual(self.clip["status"], "posted")
        self.assertEqual(self.posted[0][1], "/tmp/a.mp4")
        self.assertIn("Posted to X", self.sent[-1]["text"])

    def test_cross_never_posts(self):
        self.reactions = [{"name": "x", "users": ["U1"]}, {"name": "white_check_mark", "users": ["U1"]}]
        self.lc._approve_one(self.clip, {}, self.cfg, {})
        self.assertEqual(self.clip["status"], "dropped")
        self.assertEqual(self.posted, [])

    def test_money_ask_is_not_posted(self):
        self.reactions = [{"name": "white_check_mark", "users": ["U1"]}]
        self.clip["post"] += " Donate now"
        self.lc._approve_one(self.clip, {}, self.cfg, {})
        self.assertEqual(self.posted, [])
        self.assertEqual(self.clip["status"], "in review")
