"""Post an approved live clip to X (Chris, 29 November 2026: "We need to tweet
almost immediately after it happens").

The tick in Slack is the approval (src/livewatch.decision); this posts the
clip and its text the moment the tick is read, with no upload by hand. X's API
v2, user context (OAuth 1.0a, signed here with the stdlib: no new package):

    1. media upload: initialize, append in 4 MB parts, finalize, then poll the
       status until X has processed the video;
    2. POST /2/tweets with the text and the media id.

The keys belong to the posting account and live in config/secrets.yaml (from
Proton Pass, config/secrets.yaml.tpl): x_api_key, x_api_secret,
x_access_token, x_access_secret. Without all four, or with `x.enabled: false`
in config/live-clip.yaml, nothing is posted and the reviewer is told so.

The signing is tested against X's own worked example (tests/test_xpost.py);
the upload endpoints are X's documented v2 ones as of 2025 and are checked on
the first real post (docs/api-notes.md).
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import secrets as _secrets
import time
import urllib.parse
import urllib.request

API = "https://api.x.com/2"
KEYS = ("x_api_key", "x_api_secret", "x_access_token", "x_access_secret")
CHUNK = 4 * 1024 * 1024
URL_WEIGHT = 23          # X counts every link as 23 characters
LIMIT = 280


class XError(RuntimeError):
    pass


def missing_keys(secrets):
    return [k for k in KEYS if not (secrets or {}).get(k)]


def _pct(s):
    return urllib.parse.quote(str(s), safe="~-._")


def signature(method, url, params, consumer_secret, token_secret):
    """HMAC-SHA1 over the OAuth 1.0a base string (RFC 5849 section 3.4)."""
    pairs = sorted((_pct(k), _pct(v)) for k, v in params.items())
    norm = "&".join("%s=%s" % kv for kv in pairs)
    base = "&".join((method.upper(), _pct(url), _pct(norm)))
    key = "%s&%s" % (_pct(consumer_secret), _pct(token_secret))
    return base64.b64encode(hmac.new(key.encode(), base.encode(), hashlib.sha1).digest()).decode()


def auth_header(method, url, query, secrets, nonce=None, timestamp=None):
    """The Authorization header. Only the query string and the oauth_ fields are
    signed: a JSON or multipart body is not part of the base string."""
    oauth = {"oauth_consumer_key": secrets["x_api_key"], "oauth_token": secrets["x_access_token"],
             "oauth_nonce": nonce or _secrets.token_hex(16), "oauth_timestamp": str(timestamp or int(time.time())),
             "oauth_signature_method": "HMAC-SHA1", "oauth_version": "1.0"}
    sig = signature(method, url, dict(query or {}, **oauth), secrets["x_api_secret"], secrets["x_access_secret"])
    oauth["oauth_signature"] = sig
    return "OAuth " + ", ".join('%s="%s"' % (_pct(k), _pct(v)) for k, v in sorted(oauth.items()))


def weighted_length(text):
    """X's count: each link is 23, everything else one per character."""
    import re
    n = 0
    for part in re.split(r"(https?://\S+)", text or ""):
        n += URL_WEIGHT if part.startswith(("http://", "https://")) else len(part)
    return n


def tweet_text(who, passage, link, credit="Footage: UK Parliament"):
    """The post for X: who, the words as spoken (shortened on a word to fit), the
    link to the moment in the recording, the credit. A factual report and no ask."""
    head = "%s in Parliament today:" % who if who else "In Parliament today:"
    tail = "\n\n%s\n%s" % (link, credit)
    quote = " ".join((passage or "").split())
    room = LIMIT - weighted_length(head + "\n\n“”" + tail)
    if len(quote) > room:
        quote = quote[:max(0, room - 3)].rsplit(" ", 1)[0].rstrip(",;:") + "..."
    return "%s\n\n“%s”%s" % (head, quote, tail)


# -- network (not unit-tested; exercised on the first approved clip) -----------

def _call(method, url, secrets, query=None, body=None, content_type=None, timeout=120):  # pragma: no cover
    full = url + ("?" + urllib.parse.urlencode(query) if query else "")
    headers = {"Authorization": auth_header(method, url, query, secrets)}
    if content_type:
        headers["Content-Type"] = content_type
    req = urllib.request.Request(full, data=body, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read()
    except urllib.error.HTTPError as exc:
        raise XError("%s %s: HTTP %s %s" % (method, url, exc.code, exc.read()[:300].decode("utf-8", "replace")))
    return json.loads(raw.decode() or "{}") if raw else {}


def _multipart(fields, file_field, filename, blob):  # pragma: no cover
    boundary = "----pm" + _secrets.token_hex(12)
    out = []
    for k, v in fields.items():
        out.append(("--%s\r\nContent-Disposition: form-data; name=\"%s\"\r\n\r\n%s\r\n" % (boundary, k, v)).encode())
    out.append(("--%s\r\nContent-Disposition: form-data; name=\"%s\"; filename=\"%s\"\r\n"
                "Content-Type: application/octet-stream\r\n\r\n" % (boundary, file_field, filename)).encode())
    out.append(blob + b"\r\n")
    out.append(("--%s--\r\n" % boundary).encode())
    return b"".join(out), "multipart/form-data; boundary=" + boundary


def upload_video(path, secrets, log=print, wait_s=300):  # pragma: no cover
    size = os.path.getsize(path)
    init = _call("POST", API + "/media/upload/initialize", secrets,
                 body=json.dumps({"media_type": "video/mp4", "total_bytes": size,
                                  "media_category": "tweet_video"}).encode(),
                 content_type="application/json")
    media_id = (init.get("data") or {}).get("id") or init.get("media_id_string")
    if not media_id:
        raise XError("initialize gave no media id: %s" % str(init)[:300])
    with open(path, "rb") as fh:
        n = 0
        while True:
            blob = fh.read(CHUNK)
            if not blob:
                break
            body, ctype = _multipart({"segment_index": n}, "media", os.path.basename(path), blob)
            _call("POST", API + "/media/upload/%s/append" % media_id, secrets, body=body, content_type=ctype)
            n += 1
    fin = _call("POST", API + "/media/upload/%s/finalize" % media_id, secrets)
    info = (fin.get("data") or fin).get("processing_info")
    t0 = time.time()
    while info and info.get("state") in ("pending", "in_progress"):
        if time.time() - t0 > wait_s:
            raise XError("X still processing the video after %ds" % wait_s)
        time.sleep(max(1, int(info.get("check_after_secs") or 2)))
        st = _call("GET", API + "/media/upload", secrets, query={"command": "STATUS", "media_id": media_id})
        info = (st.get("data") or st).get("processing_info")
    if info and info.get("state") == "failed":
        raise XError("X could not process the video: %s" % info.get("error"))
    log("  X: video %s uploaded (%d part(s))" % (media_id, n))
    return media_id


def post(text, video_path, secrets, log=print):  # pragma: no cover
    """-> the post's URL. Raises XError with X's own words on any refusal."""
    if missing_keys(secrets):
        raise XError("no X keys in config/secrets.yaml: " + ", ".join(missing_keys(secrets)))
    body = {"text": text}
    if video_path:
        body["media"] = {"media_ids": [upload_video(video_path, secrets, log=log)]}
    got = _call("POST", API + "/tweets", secrets, body=json.dumps(body).encode(), content_type="application/json")
    tid = (got.get("data") or {}).get("id")
    if not tid:
        raise XError("X gave no post id: %s" % str(got)[:300])
    return "https://x.com/i/web/status/%s" % tid
