#!/usr/bin/env python3
"""Deploy a folder to Vercel through its REST API, sending only the files
Vercel does not already hold (13 November 2026, Chris: "Build all").

The CLI refuses a deploy of more than 15,000 files (25 October 2026: 15,356),
so jobs/deploy-tracker.sh has sent the whole site as one archive since then:
about 200 MB from the Mini's home broadband every deploy, though most pages
did not change. The API names files by their SHA-1: the deployment lists every
file with its sha, Vercel answers "missing_files" with the shas it lacks, and
only those are uploaded before the deployment is created again.

    python3 tools/vercel_deploy.py partner_site [--prod]

Reads VERCEL_TOKEN, VERCEL_ORG_ID and VERCEL_PROJECT_ID from the environment.
The token is sent only in the Authorization header and never printed.

Exit codes: 0 deployed and READY; 3 Vercel refused the deployment before one
was created (too many files, a limit, an API change): the caller falls back
to the CLI archive; 1 anything else (a deployment that failed to build).
"""

import argparse
import concurrent.futures
import hashlib
import json
import os
import sys
import time
import urllib.error
import urllib.request

API = "https://api.vercel.com"
UPLOAD_WORKERS = 8
# What the CLI leaves out of every deploy, plus the folder's own .vercel link.
IGNORED_NAMES = {".git", ".vercel", "node_modules", ".DS_Store", ".env", ".gitignore",
                 ".vercelignore", "npm-debug.log", ".npmrc"}
REFUSED = 3


class ApiError(Exception):
    def __init__(self, status, body):
        super().__init__("HTTP {0}: {1}".format(status, str(body)[:300]))
        self.status, self.body = status, body


def ignored(name):
    return name in IGNORED_NAMES or name.startswith(".env") or name.endswith(".swp")


def collect(root):
    """[(relative path, absolute path, sha1, size)] of every file to deploy."""
    out = []
    for here, dirs, files in os.walk(root):
        dirs[:] = sorted(d for d in dirs if not ignored(d))
        for name in sorted(files):
            if ignored(name):
                continue
            path = os.path.join(here, name)
            digest = hashlib.sha1()
            with open(path, "rb") as handle:
                for block in iter(lambda: handle.read(1 << 20), b""):
                    digest.update(block)
            rel = os.path.relpath(path, root).replace(os.sep, "/")
            out.append((rel, path, digest.hexdigest(), os.path.getsize(path)))
    return out


def call(method, path, token, team, body=None, data=None, headers=None, tries=6):
    """One API call, retried on 429 and 5xx with backoff. JSON in and out."""
    sep = "&" if "?" in path else "?"
    url = "{0}{1}{2}teamId={3}".format(API, path, sep, team)
    head = {"Authorization": "Bearer " + token}
    if body is not None:
        data = json.dumps(body).encode()
        head["Content-Type"] = "application/json"
    head.update(headers or {})
    wait = 2
    for attempt in range(tries):
        req = urllib.request.Request(url, data=data, method=method, headers=head)
        try:
            with urllib.request.urlopen(req, timeout=300) as resp:
                raw = resp.read()
                return json.loads(raw) if raw else {}
        except urllib.error.HTTPError as exc:
            raw = exc.read()
            try:
                parsed = json.loads(raw)
            except ValueError:
                parsed = {"raw": raw[:300].decode("utf-8", "replace")}
            if (exc.code == 429 or exc.code >= 500) and attempt < tries - 1:
                retry = exc.headers.get("Retry-After") if exc.headers else None
                time.sleep(min(float(retry), 120) if retry and retry.isdigit() else wait)
                wait = min(wait * 2, 60)
                continue
            raise ApiError(exc.code, parsed)
        except (urllib.error.URLError, TimeoutError, ConnectionError) as exc:
            if attempt < tries - 1:
                time.sleep(wait)
                wait = min(wait * 2, 60)
                continue
            raise ApiError(0, str(exc))
    raise ApiError(0, "no answer")


def missing_shas(err):
    """The shas a "missing_files" refusal names, or None for any other error."""
    body = err.body if isinstance(err.body, dict) else {}
    inner = body.get("error") if isinstance(body.get("error"), dict) else body
    if err.status == 400 and inner.get("code") == "missing_files":
        return list(inner.get("missing") or [])
    return None


def upload(files_by_sha, shas, token, team, log=print):
    started, sent = time.time(), 0

    def one(sha):
        path, size = files_by_sha[sha]
        with open(path, "rb") as handle:
            data = handle.read()
        call("POST", "/v2/files", token, team, data=data,
             headers={"Content-Type": "application/octet-stream", "x-vercel-digest": sha,
                      "Content-Length": str(size)})
        return size

    with concurrent.futures.ThreadPoolExecutor(max_workers=UPLOAD_WORKERS) as pool:
        for size in pool.map(one, shas):
            sent += size
    log("  uploaded {0} new file(s), {1:.1f} MB, in {2:.0f}s".format(
        len(shas), sent / 1e6, time.time() - started))
    return sent


def deploy(root, prod, token, team, project, log=print, poll=5, timeout=1800):
    started = time.time()
    files = collect(root)
    total = sum(f[3] for f in files)
    log("  {0} file(s), {1:.1f} MB, hashed in {2:.0f}s".format(
        len(files), total / 1e6, time.time() - started))
    try:
        name = call("GET", "/v9/projects/" + project, token, team).get("name") or project
    except ApiError as exc:
        log("  REFUSED: could not read the project ({0})".format(exc))
        return REFUSED
    body = {"name": name, "project": project,
            "files": [{"file": rel, "sha": sha, "size": size} for rel, _p, sha, size in files]}
    if prod:
        body["target"] = "production"
    by_sha = {sha: (path, size) for _r, path, sha, size in files}
    path = "/v13/deployments?skipAutoDetectionConfirmation=1"
    made = None
    for _round in range(3):
        try:
            made = call("POST", path, token, team, body=body)
            break
        except ApiError as exc:
            missing = missing_shas(exc)
            if missing is None:
                log("  REFUSED: {0}".format(exc))
                return REFUSED
            upload(by_sha, [s for s in missing if s in by_sha], token, team, log=log)
    if not made:
        log("  REFUSED: Vercel still lists missing files after three uploads")
        return REFUSED
    dep_id = made.get("id")
    log("  deployment {0} created ({1})".format(dep_id, made.get("url")))
    deadline = time.time() + timeout
    state = made.get("readyState")
    while state not in ("READY", "ERROR", "CANCELED") and time.time() < deadline:
        time.sleep(poll)
        try:
            state = call("GET", "/v13/deployments/" + dep_id, token, team).get("readyState")
        except ApiError as exc:
            log("  status check failed: {0}".format(exc))
    log("  {0} after {1:.0f}s".format(state, time.time() - started))
    if state != "READY":
        return 1
    if prod:
        log("Production: https://{0} [{1:.0f}s]".format(made.get("url"), time.time() - started))
    else:
        log("Preview: https://{0} [{1:.0f}s]".format(made.get("url"), time.time() - started))
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("folder")
    ap.add_argument("--prod", action="store_true", help="a production deploy (else a preview)")
    args = ap.parse_args(argv)
    token = os.environ.get("VERCEL_TOKEN")
    team, project = os.environ.get("VERCEL_ORG_ID"), os.environ.get("VERCEL_PROJECT_ID")
    if not (token and team and project):
        print("  REFUSED: VERCEL_TOKEN, VERCEL_ORG_ID and VERCEL_PROJECT_ID are needed")
        return REFUSED
    return deploy(args.folder, args.prod, token, team, project)


if __name__ == "__main__":
    sys.exit(main())
