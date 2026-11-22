"""A debate pack's deliverables on Google Drive (Christopher, 12 Sept 2026: "files
should go to Drive and not live on Slack. Create a new root folder for these").

The service account's only foothold is the Automated Briefs Shared Drive, so the
root lives there: one folder "Debate footage" at the top of that drive, one
subfolder per pack ("2026-09-11 Terminally Ill Adults (End of Life) Bill"), and
inside it the reel, the full-speech clips with their .srt files, and the pack's
report, selection and cut logs. Uploads are resumable (a 260 MB clip in 8 MB
chunks) and idempotent: a file already in the folder with the same name and size
is left alone. The folder link goes into pack.json and from there into the canvas
and the DM, so Slack carries a link and never the bytes.
"""

import json
import re
import os
import sys
import urllib.parse
import urllib.request

ROOT_NAME = "Debate footage"            # the old home, in the Automated Briefs shared drive
# Since 20 October 2026 (Christopher: "All Drive content for 1 debate should
# live in a shared folder ... called parliamentary monitor. Each debate should
# have its own unique folder"), every pack goes to its own folder inside a
# "Parliamentary Monitor" folder in the Automated Briefs shared drive. A
# service account has no storage of its own, so it can't write to anyone's My
# Drive, and it can't create a Shared Drive; Christopher chose this folder in
# the shared drive it already belongs to (staff add a shortcut in My Drive).
DRIVE_NAME = "Parliamentary Monitor"
CHUNK = 8 * 1024 * 1024
DELIVERABLES = ("report.md", "social.md", "selection.md", "social-cut.md", "speeches-cut.md", "sequence.md", "roundup.md")

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))


def _token():
    import publish_briefs_to_drive as pbd
    token, why = pbd.load_credentials()
    if not token:
        raise SystemExit("Drive: " + why)
    return token, pbd.FOLDER_ID, pbd.api


def home_folder(api, token, drive_id, name=DRIVE_NAME, create=True):
    """The id of the "Parliamentary Monitor" folder at the top of the shared drive, made
    once (or None when `create` is False and it is not there yet)."""
    folder_id, _made = find_or_create_folder(api, token, drive_id, name, drive_id, create=create)
    return folder_id


def find_or_create_folder(api, token, parent_id, name, drive_id, create=True):
    """(id, made). With create=False a missing folder is (None, False): a dry run looks
    and never writes (22 Nov 2026: `drive_pack.py --dry-run` made the Immigration and
    Asylum Bill folder in the shared drive)."""
    q = urllib.parse.urlencode({
        "q": "name = '%s' and '%s' in parents and mimeType = 'application/vnd.google-apps.folder' and trashed = false" % (name.replace("'", "\\'"), parent_id),
        "corpora": "drive", "driveId": drive_id, "includeItemsFromAllDrives": "true", "supportsAllDrives": "true",
        "fields": "files(id,name)"})
    got = api(token, "https://www.googleapis.com/drive/v3/files?" + q)
    if got.get("files"):
        return got["files"][0]["id"], False
    if not create:
        return None, False
    made = api(token, "https://www.googleapis.com/drive/v3/files?supportsAllDrives=true",
               {"name": name, "mimeType": "application/vnd.google-apps.folder", "parents": [parent_id]})
    return made["id"], True


def existing_files(api, token, folder_id, drive_id):
    q = urllib.parse.urlencode({"q": "'%s' in parents and trashed = false" % folder_id, "corpora": "drive", "driveId": drive_id,
                                "includeItemsFromAllDrives": "true", "supportsAllDrives": "true", "fields": "files(id,name,size)", "pageSize": "200"})
    return {f["name"]: f for f in api(token, "https://www.googleapis.com/drive/v3/files?" + q).get("files", [])}


def upload_resumable(token, folder_id, path, name=None, opener=None, log=print):
    """Resumable upload in CHUNK-sized PUTs. Returns the file id."""
    opener = opener or urllib.request.urlopen
    name = name or os.path.basename(path)
    size = os.path.getsize(path)
    mime = "video/mp4" if path.endswith(".mp4") else "text/plain"
    req = urllib.request.Request(
        "https://www.googleapis.com/upload/drive/v3/files?uploadType=resumable&supportsAllDrives=true",
        data=json.dumps({"name": name, "parents": [folder_id]}).encode("utf-8"), method="POST",
        headers={"Authorization": "Bearer " + token, "Content-Type": "application/json; charset=UTF-8",
                 "X-Upload-Content-Type": mime, "X-Upload-Content-Length": str(size)})
    import time
    # Opening the session is one more round trip to Google and it timed out too
    # (12 Sept 2026, file 51 of 59, outside the chunk retry): same six tries.
    for attempt in range(6):
        try:
            with opener(req, timeout=60) as r:
                session = r.headers.get("Location")
            break
        except (urllib.error.URLError, OSError, TimeoutError) as exc:
            if attempt == 5:
                raise
            if log:
                log("  retry %d opening the upload session for %s (%s)" % (attempt + 1, name, str(exc)[:60]))
            time.sleep(5 * (attempt + 1))
    sent = 0
    file_id = None
    with open(path, "rb") as fh:
        while sent < size:
            fh.seek(sent)
            blob = fh.read(CHUNK)
            end = sent + len(blob) - 1
            put = urllib.request.Request(session, data=blob, method="PUT",
                                         headers={"Content-Length": str(len(blob)), "Content-Range": "bytes %d-%d/%d" % (sent, end, size)})
            # The network to Google dropped twice on the night of 11-12 Sept 2026
            # ("Operation timed out"), each time killing a multi-hundred-MB upload
            # mid-way. A resumable session survives that: on any failure, ask the
            # session how much it holds and carry on from there, up to six times.
            for attempt in range(6):
                try:
                    with opener(put, timeout=600) as r:
                        body = r.read().decode("utf-8", "replace")
                        if body.strip():
                            file_id = json.loads(body).get("id")
                    sent = end + 1
                    break
                except urllib.error.HTTPError as exc:
                    if exc.code == 308:
                        rng = exc.headers.get("Range") if hasattr(exc, "headers") else None
                        sent = int(rng.split("-")[1]) + 1 if rng else end + 1
                        break
                    if attempt == 5:
                        raise
                except (urllib.error.URLError, OSError, TimeoutError) as exc:
                    if attempt == 5:
                        raise
                    time.sleep(5 * (attempt + 1))
                    sent = _resume_point(session, size, opener, sent)
                    if log:
                        log("  retry %d for %s from %.0f MB (%s)" % (attempt + 1, name, sent / 1e6, str(exc)[:60]))
                    fh.seek(sent)
                    blob = fh.read(CHUNK)
                    end = sent + len(blob) - 1
                    put = urllib.request.Request(session, data=blob, method="PUT",
                                                 headers={"Content-Length": str(len(blob)), "Content-Range": "bytes %d-%d/%d" % (sent, end, size)})
    return file_id


def _resume_point(session, size, opener, fallback):
    """Ask the resumable session how many bytes it holds."""
    probe = urllib.request.Request(session, data=b"", method="PUT", headers={"Content-Length": "0", "Content-Range": "bytes */%d" % size})
    try:
        with opener(probe, timeout=60) as r:
            return size if r.status in (200, 201) else fallback
    except urllib.error.HTTPError as exc:
        if exc.code == 308:
            rng = exc.headers.get("Range") if hasattr(exc, "headers") else None
            return int(rng.split("-")[1]) + 1 if rng else 0
        return fallback
    except Exception:                                       # noqa: BLE001
        return fallback


def deliverables(pack_dir):
    """[(path, drive name)] for everything worth putting on Drive."""
    out = []
    final = os.path.join(pack_dir, "clips", "final")
    if os.path.isdir(final):
        for f in sorted(os.listdir(final)):
            if f.endswith((".mp4", ".srt", ".jpg")) and not f.endswith("-clean.mp4"):
                out.append((os.path.join(final, f), f))
    for f in DELIVERABLES:
        p = os.path.join(pack_dir, f)
        if os.path.exists(p):
            out.append((p, f))
    return out


def trash(api, token, file_id):
    """Drive's bin, never a hard delete: recoverable for 30 days."""
    return api(token, "https://www.googleapis.com/drive/v3/files/%s?supportsAllDrives=true" % file_id,
               {"trashed": True}, method="PATCH")


def folder_name(state):
    """One unique folder per debate: date, title, and where it sat when the
    same title sat twice in a day ('2026-09-15 Immigration and Asylum Bill
    (First sitting)' already carries it)."""
    return "%s %s" % (state.get("date"), state.get("title"))


def report_html(pack_dir):
    """The pack's report (article.md, else report.md) as HTML, or None."""
    from src import debate_packs
    for name in ("article.md", "report.md"):
        path = os.path.join(pack_dir, name)
        if os.path.exists(path):
            with open(path, encoding="utf-8") as handle:
                return "<html><body>" + debate_packs.markdown(handle.read()) + "</body></html>"
    return None


def _multipart(meta, body, ctype):
    boundary = "pmreport%d" % abs(hash(body) % 10 ** 8)
    data = ("--{0}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n{1}\r\n--{0}\r\nContent-Type: {2}\r\n\r\n".format(
        boundary, json.dumps(meta), ctype)).encode("utf-8") + body + ("\r\n--%s--" % boundary).encode()
    return data, "multipart/related; boundary=" + boundary


def upload_doc(token, folder_id, name, html_text, file_id=None):
    """Create (or, given file_id, replace the text of) a Google Doc from HTML.
    Returns its id."""
    body = html_text.encode("utf-8")
    if file_id:
        req = urllib.request.Request("https://www.googleapis.com/upload/drive/v3/files/%s?uploadType=media&supportsAllDrives=true" % file_id,
                                     data=body, method="PATCH", headers={"Authorization": "Bearer " + token, "Content-Type": "text/html"})
    else:
        data, ctype = _multipart({"name": name, "mimeType": "application/vnd.google-apps.document", "parents": [folder_id]}, body, "text/html")
        req = urllib.request.Request("https://www.googleapis.com/upload/drive/v3/files?uploadType=multipart&supportsAllDrives=true",
                                     data=data, method="POST", headers={"Authorization": "Bearer " + token, "Content-Type": ctype})
    with urllib.request.urlopen(req, timeout=120) as resp:
        return json.load(resp)["id"]


def report_doc(api, token, folder_id, pack_dir, state, previous=None, log=print):
    """Debate packs item 11 (20 October 2026): the report as a Google Doc in
    the debate's folder, so the spokesperson quote can be approved where the
    comms team works. Rewritten only when the report changes; edits made in
    the Doc are kept until then. Returns {"id", "url", "sha"} or None."""
    import hashlib
    text = report_html(pack_dir)
    if not text:
        return None
    sha = hashlib.sha1(text.encode("utf-8")).hexdigest()[:12]
    if previous and previous.get("sha") == sha and previous.get("folder_id") == folder_id:
        return previous
    same_folder = previous and previous.get("folder_id") == folder_id
    fid = upload_doc(token, folder_id, "Report: %s" % state.get("title", ""), text, previous["id"] if same_folder else None)
    log("  %s the report as a Google Doc" % ("updated" if same_folder else "saved"))
    return {"id": fid, "url": "https://docs.google.com/document/d/%s/edit" % fid, "sha": sha, "folder_id": folder_id}


OURS = re.compile(r"^(speech-\d+-|social-cut-)")   # names only the cutters write


def publish(pack_dir, log=print, dry_run=False, api=None, token=None, drive_id=None, opener=None, prune=False):
    """Upload the pack's deliverables to its Drive folder. A file already there with
    the same size is skipped; the same name at a different size (a re-cut, 12 Sept
    2026) is trashed and uploaded afresh. With `prune`, clips on Drive that the
    cutters named but the pack no longer has (Bradley's five pre-merge clips) go to
    the bin too; anything a person put in the folder by hand is never touched."""
    state = json.load(open(os.path.join(pack_dir, "pack.json")))
    if api is None:
        token, drive_id, api = _token()
    sub = folder_name(state)
    home = home_folder(api, token, drive_id, create=not dry_run)
    folder_id, made = find_or_create_folder(api, token, home, sub, drive_id, create=not dry_run) if home else (None, False)
    if made:
        log("  created the folder '%s' in %s" % (sub, DRIVE_NAME))
    if folder_id is None:
        log("  would create the folder '%s' in %s" % (sub, DRIVE_NAME))
    url = "https://drive.google.com/drive/folders/" + folder_id if folder_id else None
    have = existing_files(api, token, folder_id, drive_id) if folder_id else {}
    done = []
    wanted = set()
    for path, name in deliverables(pack_dir):
        wanted.add(name)
        size = os.path.getsize(path)
        if name in have and int(have[name].get("size") or -1) == size:
            done.append({"name": name, "id": have[name]["id"], "bytes": size, "skipped": True}); continue
        if dry_run:
            log("  would %s %-55s %6.1f MB" % ("replace" if name in have else "upload", name, size / 1e6)); continue
        if name in have:
            trash(api, token, have[name]["id"])
            log("  binned the old %s (%s bytes)" % (name, have[name].get("size", "?")))
        fid = upload_resumable(token, folder_id, path, name, opener=opener, log=log)
        log("  uploaded %-55s %6.1f MB" % (name, size / 1e6))
        done.append({"name": name, "id": fid, "bytes": size})
    if prune:
        for name, f in sorted(have.items()):
            if name not in wanted and OURS.match(name):
                if dry_run:
                    log("  would bin %s (no longer in the pack)" % name); continue
                trash(api, token, f["id"])
                log("  binned %s (no longer in the pack)" % name)
    doc = (state.get("drive") or {}).get("report_doc")
    if not dry_run:
        doc = report_doc(api, token, folder_id, pack_dir, state, doc, log=log) or doc
        state["drive"] = {"drive_id": drive_id, "folder_id": folder_id, "url": url, "root": DRIVE_NAME, "files": done}
        if doc:
            state["drive"]["report_doc"] = doc
        json.dump(state, open(os.path.join(pack_dir, "pack.json"), "w"), indent=1)
    return url, done
