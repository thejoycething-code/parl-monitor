"""OCR for scanned parliamentary records, with Tesseract on the Mac Mini (X7).

Chris, 10 October 2026: "Tesseract OCR on the Mini: yes (PE, HR, CO later
phases)". DESIGN AND A GUARDED STEP ONLY: nothing is installed by this
module, and every caller must work exactly as before on a machine without
Tesseract (the laptop, GitHub's runners, the Mini until it is installed).
Install steps: docs/mac-mini.md, "OCR (Tesseract, X7)".

THE THREE SCANS IT IS FOR (measured in the scope documents):

  * Peru (docs/peru-scope.md): every SIGNED vote record of the plenary is a
    Lexmark scan with no text layer (14 of 24 files in the first sample); the
    provisional copies that carry text are replaced by the scans, and the
    installation week and the Diputados of 13 August exist only as scans.
    pe_vote_files.text_layer = 0 marks them. Language: Spanish.
  * Croatia (docs/croatia-scope.md): opposition and private members' bills
    are image-only PDFs from a Canon scanner (P.Z. 11, 59, 160, 241; 2 to 6
    pages). No document layer is collected yet (phase 3), so nothing calls
    this for Croatia today. Language: Croatian (`hrv`).
  * Colombia (docs/colombia-scope.md): the Gaceta del Congreso prints each
    plenary's electronic vote register as an embedded picture ("PUBLICACIÓN
    REGISTRO DE VOTACIÓN"), months late; the Gaceta is not collected yet
    (phase 3). Language: Spanish.

HOW (no new Python packages, no paid service, no network):

  1. A scanned PDF is one image per page. pypdf (already pinned for Peru,
     Canada and Panama) hands the embedded images back as JPEG or PNG bytes
     (`page.images`), so NO rasteriser (poppler, ghostscript) is needed.
  2. Each image goes to the `tesseract` command line (`tesseract <img> stdout
     -l spa --psm 6`, psm 6 = one uniform block of text, which suits a
     vote sheet's columns better than the automatic layout) through
     subprocess, with a timeout per page.
  3. The text is returned page by page; the CALLER decides what to parse
     and stores the text with the engine and its version, so OCR output is
     never mistaken for a text layer.

THE GUARD. available(lang) is True only when the `tesseract` binary is on
PATH (or at TESSERACT_CMD) AND its language data includes `lang`. Every
entry point returns None when it is not, and the callers print one
"[skip] OCR: tesseract not installed" line and carry on. Nothing fails.

FIRST RUN ON THE MINI (20 October 2026, branch gaps-europe). Tesseract 5.5.3
with hrv and slk is installed on the Mini, and the Sabor's and the Národná
rada's scanned answers still came back "OCR read nothing", for three
reasons now fixed here:
  * pypdf's `page.images` needs Pillow, which the runner venv does not have
    (and the rule is no new dependencies): it raised ImportError, the page
    was skipped, and every page was empty. page_images now falls back to the
    image XObjects' own streams (`get_data()`): a DCTDecode image is a JPEG
    as it stands, pypdf wraps a CCITTFaxDecode image in a TIFF header itself,
    and an 8-bit grey or RGB Flate image is written as a PGM/PPM, all of
    which Tesseract (Leptonica) reads. The Sabor's scans are mixed raster:
    a JPEG background (stamps) and CCITT G4 text layers, read one by one.
  * Tesseract writes bytes that are not UTF-8 on stderr: with text=True the
    decode raised UnicodeDecodeError, which no caller caught. Output is now
    read as bytes and decoded leniently.
  * Leptonica will not open a file under /tmp by that name on macOS ("failed
    to open locally"): temporary images are written under the REAL temp
    directory (/private/tmp, or launchd's TMPDIR).
Measured on the Mini: the Sabor's answer 2040411 (three pages) gives the
ministry's letter ("MINISTARSTVO PRAVOSUĐA, UPRAVE I DIGITALNE
TRANSFORMACIJE ... KLASA: 701-01/26-01/374").

THE NÁRODNÁ RADA'S SCANS ARE JBIG2. Its answers (Download.aspx, e.g. DocID
597618) are mixed raster too, but the text layers are JBIG2Decode images,
which pypdf decodes only through the `jbig2dec` command (pypdf raises
DependencyError "jbig2dec binary is not available"); only the JPEG
background (stamps, letterhead) is left, and OCR of that is not the answer.
jbig2dec is NOT installed on the Mini (20 October 2026): a document like
that is Unreadable with that reason (jbig2_blocked), never a background
read passed off as the text. `brew install jbig2dec` on the Mini switches
it on with no code change (the Homebrew directory is put on PATH here, as
launchd's PATH may lack it).

ACCURACY, honestly. A 300 dpi office scan of a typed table usually reads
well; names with accents and column alignment are where it slips. OCR text
is therefore stored as evidence beside the scan, never parsed into member
positions without a separate, tested parser and a hand check of the first
sheets (that is a later step, one per country, not built here).
"""

from __future__ import annotations

import io
import re
import os
import shutil
import subprocess
import tempfile

PAGE_TIMEOUT_S = 120
MAX_PAGES = 40


def command():
    """The tesseract executable, or None. TESSERACT_CMD overrides PATH (the
    Mini's Homebrew puts it in /opt/homebrew/bin, which launchd's PATH may
    lack)."""
    explicit = os.environ.get("TESSERACT_CMD")
    if explicit:
        return explicit if os.path.exists(explicit) else None
    found = shutil.which("tesseract")
    if found:
        return found
    for guess in ("/opt/homebrew/bin/tesseract", "/usr/local/bin/tesseract"):
        if os.path.exists(guess):
            return guess
    return None


def languages(cmd=None, run=subprocess.run):
    cmd = cmd or command()
    if not cmd:
        return set()
    try:
        got = run([cmd, "--list-langs"], capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return set()
    lines = (got.stdout or "").splitlines()
    return {ln.strip() for ln in lines if ln.strip() and not ln.lower().startswith("list of")}


def version(cmd=None, run=subprocess.run):
    cmd = cmd or command()
    if not cmd:
        return None
    try:
        got = run([cmd, "--version"], capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return None
    first = ((got.stdout or got.stderr or "").splitlines() or [""])[0].strip()
    return first or None


def available(lang="spa", run=subprocess.run):
    """True only when tesseract exists and has `lang`'s data."""
    cmd = command()
    return bool(cmd) and lang in languages(cmd, run)


def why_not(lang="spa", run=subprocess.run):
    """One line for the log when available() is False."""
    cmd = command()
    if not cmd:
        return "tesseract not installed (docs/mac-mini.md, \"OCR (Tesseract, X7)\")"
    if lang not in languages(cmd, run):
        return "tesseract has no '{0}' language data (brew install tesseract-lang)".format(lang)
    return None


def ensure_path():
    """Put the directory of the tesseract found (Homebrew's) on PATH, so the
    helpers pypdf calls by name (jbig2dec) are found under launchd too."""
    cmd = command()
    if cmd:
        d = os.path.dirname(cmd)
        parts = os.environ.get("PATH", "").split(os.pathsep)
        if d not in parts:
            os.environ["PATH"] = os.pathsep.join([d] + [p for p in parts if p])


def jbig2_blocked(pdf_bytes, max_pages=MAX_PAGES):
    """True when the PDF's images include JBIG2 and no jbig2dec is on PATH."""
    ensure_path()
    if shutil.which("jbig2dec"):
        return False
    import pypdf
    try:
        reader = pypdf.PdfReader(io.BytesIO(pdf_bytes))
        for page in reader.pages[:max_pages]:
            xo = page["/Resources"].get("/XObject")
            for _k, ref in (xo.get_object().items() if xo is not None else []):
                f = ref.get_object().get("/Filter")
                if "/JBIG2Decode" in (f if isinstance(f, list) else [f]):
                    return True
    except Exception:           # noqa: BLE001
        return False
    return False


def _raw_images(page):
    """[(name, bytes)] of a page's image XObjects from their own streams, with
    no Pillow: JPEG (DCTDecode) as is, TIFF (pypdf wraps CCITTFaxDecode),
    8-bit grey or RGB pixels as PGM/PPM. Anything else is skipped."""
    out = []
    try:
        xo = page["/Resources"].get("/XObject")
        items = list(xo.get_object().items()) if xo is not None else []
    except Exception:           # noqa: BLE001 - no resources
        return out
    for key, ref in items:
        try:
            obj = ref.get_object()
            if obj.get("/Subtype") != "/Image":
                continue
            data = obj.get_data()
        except Exception:       # noqa: BLE001 - a filter pypdf cannot undo (JBIG2, JPX)
            continue
        name = str(key).strip("/") or "img"
        if data[:2] == b"\xff\xd8":
            out.append((name + ".jpg", data))
        elif data[:4] in (b"II*\x00", b"MM\x00*"):
            out.append((name + ".tif", _whole_tiff(data)))
        elif data[:8] == b"\x89PNG\r\n\x1a\n":
            out.append((name + ".png", data))
        else:
            w, h = int(obj.get("/Width") or 0), int(obj.get("/Height") or 0)
            cs = str(obj.get("/ColorSpace") or "")
            bpc = int(obj.get("/BitsPerComponent") or 0)
            chans = 1 if cs == "/DeviceGray" else 3 if cs == "/DeviceRGB" else 0
            if w and h and bpc == 8 and chans and len(data) == w * h * chans:
                head = "{0}\n{1} {2}\n255\n".format("P5" if chans == 1 else "P6", w, h).encode()
                out.append((name + (".pgm" if chans == 1 else ".ppm"), head + data))
    return out


def _whole_tiff(data):
    """pypdf's one-strip TIFF of a CCITT scan with the tags macOS needs to open
    it (SamplesPerPixel, the resolution), or the data as it came. Without them
    sips refuses the file, so _upscaled and rotated did nothing to Peru's
    200 dpi CCITT vote scans (11 December 2026)."""
    import struct
    try:
        if data[:4] != b"II*\x00":
            return data
        off = struct.unpack("<I", data[4:8])[0]
        n = struct.unpack("<H", data[off:off + 2])[0]
        tags = {}
        for i in range(n):
            tag, typ, count, val = struct.unpack("<HHI4s", data[off + 2 + 12 * i:off + 14 + 12 * i])
            if typ not in (3, 4) or count != 1:
                return data
            tags[tag] = struct.unpack("<H2x" if typ == 3 else "<I", val)[0]
        if 277 in tags or not {256, 257, 258, 259, 262, 273, 279} <= set(tags):
            return data
        strip = data[tags[273]:tags[273] + tags[279]]
        tags.update({277: 1, 278: tags[257], 282: 0, 283: 0, 296: 2})
        base = 8 + 2 + 12 * len(tags) + 4
        tags[273], tags[282], tags[283] = base + 8, base, base
        out = b"II*\x00" + struct.pack("<IH", 8, len(tags))
        for tag in sorted(tags):
            typ = 5 if tag in (282, 283) else 3 if tag in (258, 259, 262, 277, 296) else 4
            out += struct.pack("<HHI", tag, typ, 1) + (
                struct.pack("<H2x", tags[tag]) if typ == 3 else struct.pack("<I", tags[tag]))
        return out + struct.pack("<I", 0) + struct.pack("<II", 200, 1) + strip
    except (struct.error, IndexError):
        return data


def page_images(pdf_bytes, max_pages=MAX_PAGES):
    """[(page number, [(name, image bytes)])] for a PDF's embedded images:
    pypdf's own extraction where Pillow is installed, else the raw streams
    (_raw_images; the Mini's venv has no Pillow, 20 October 2026)."""
    import pypdf
    ensure_path()
    reader = pypdf.PdfReader(io.BytesIO(pdf_bytes))
    out = []
    for n, page in enumerate(reader.pages[:max_pages], 1):
        imgs = []
        try:
            for img in page.images:
                imgs.append((img.name, _whole_tiff(img.data)))
        except ImportError:     # no Pillow: the streams themselves
            imgs = _raw_images(page)
        except Exception:       # an unreadable image stream: the raw route, else the page is skipped
            imgs = _raw_images(page)
        out.append((n, imgs))
    return out


def image_text(data, name="page.png", lang="spa", psm=6, run=subprocess.run):
    """Tesseract over one image; '' when it reads nothing."""
    cmd = command()
    if not cmd:
        return None
    suffix = os.path.splitext(name or "")[1] or ".png"
    # Leptonica refuses a path under /tmp on macOS ("failed to open locally"):
    # the real directory (/private/tmp) is used.
    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False,
                                     dir=os.path.realpath(tempfile.gettempdir())) as fh:
        fh.write(data)
        path = fh.name
    try:
        try:
            got = run([cmd, path, "stdout", "-l", lang, "--psm", str(psm)],
                      capture_output=True, timeout=PAGE_TIMEOUT_S)
        except subprocess.TimeoutExpired:
            # A busy machine (another job's OCR beside it) ran a page past
            # its time, and the page came back blank: a Sejm sheet read 1 of
            # its 9 poprawki that way (10/1666-A, 22 December 2026). Once
            # more, with three times as long.
            got = run([cmd, path, "stdout", "-l", lang, "--psm", str(psm)],
                      capture_output=True, timeout=PAGE_TIMEOUT_S * 3)
        out = got.stdout or b""
        # bytes (Tesseract's stderr is not always UTF-8); a test's stand-in may return text
        return out.decode("utf-8", "replace") if isinstance(out, bytes) else out
    except (OSError, subprocess.SubprocessError, ValueError):
        return ""
    finally:
        os.unlink(path)


def _upscaled(path, min_width, run=subprocess.run):
    """A copy of the image at least min_width wide (macOS sips, no Pillow), or
    None when it is wide enough already or sips is missing. Peru's 2021-2026
    vote scans are 1653 px wide (200 dpi): at twice that Tesseract misreads 1
    position in 130 instead of 5 (9 December 2026, the 19 October 2023 record)."""
    sips = shutil.which("sips") or ("/usr/bin/sips" if os.path.exists("/usr/bin/sips") else None)
    if not sips:
        return None
    try:
        got = run([sips, "-g", "pixelWidth", path], capture_output=True, timeout=60)
        m = re.search(rb"pixelWidth:\s*(\d+)", got.stdout or b"")
        width = int(m.group(1)) if m else 0
        if not width or width >= min_width:
            return None
        out = path + ".up.png"
        scale = -(-min_width // width)          # a whole multiple keeps the strokes even
        run([sips, "-s", "format", "png", "--resampleWidth", str(width * scale), path, "--out", out],
            capture_output=True, timeout=120)
        return out if os.path.exists(out) else None
    except (OSError, subprocess.SubprocessError, ValueError):
        return None


def cropped(data, boxes, name="page.png", run=subprocess.run):
    """[(PNG bytes, scale)] for parts of one page image, each enlarged (sips).
    boxes: [(left, top, width, height, times)] in page widths; scale: how many
    of the crop's pixels make a page width. [] without sips. Peru's vote
    sheets: a total or a mark lost among its neighbours reads right on its own
    (13 December 2026)."""
    sips = shutil.which("sips") or ("/usr/bin/sips" if os.path.exists("/usr/bin/sips") else None)
    if not sips:
        return []
    out = []
    with tempfile.TemporaryDirectory(dir=os.path.realpath(tempfile.gettempdir())) as d:
        path = os.path.join(d, "page" + (os.path.splitext(name or "")[1] or ".png"))
        with open(path, "wb") as fh:
            fh.write(data)
        try:
            got = run([sips, "-g", "pixelWidth", "-g", "pixelHeight", path], capture_output=True, timeout=60)
            w, h = (int(m) for m in re.findall(rb"pixel(?:Width|Height):\s*(\d+)", got.stdout or b""))
            for n, (left, top, width, height, times) in enumerate(boxes):
                x, y = max(1, int(left * w)), max(1, int(top * w))     # sips ignores an offset of 0
                cw, ch = min(int(width * w), w - x), min(int(height * w), h - y)
                if cw < 10 or ch < 10:
                    out.append((b"", 1))
                    continue
                cut = os.path.join(d, "cut{0}.png".format(n))
                big = os.path.join(d, "big{0}.png".format(n))
                run([sips, "-s", "format", "png", "--cropToHeightWidth", str(ch), str(cw), "--cropOffset",
                     str(y), str(x), path, "--out", cut], capture_output=True, timeout=60)
                run([sips, "--resampleWidth", str(cw * times), cut, "--out", big],
                    capture_output=True, timeout=60)
                with open(big, "rb") as fh:
                    out.append((fh.read(), w * times))
        except (OSError, subprocess.SubprocessError, ValueError):
            return []
    return out


def rotated(data, name="page.png", degrees=270, run=subprocess.run):
    """The image turned clockwise by `degrees` as PNG bytes (macOS sips), or
    None without sips. Peru's SICR scans of 2022-2023 are often landscape
    pages scanned on their side: Tesseract reads only noise from them, and
    the same page turned 270 degrees reads and adds up (10 December 2026,
    the 21 December 2022 record)."""
    sips = shutil.which("sips") or ("/usr/bin/sips" if os.path.exists("/usr/bin/sips") else None)
    if not sips:
        return None
    suffix = os.path.splitext(name or "")[1] or ".png"
    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False,
                                     dir=os.path.realpath(tempfile.gettempdir())) as fh:
        fh.write(data)
        path = fh.name
    out = path + ".rot.png"
    try:
        run([sips, "-r", str(int(degrees)), path, "-s", "format", "png", "--out", out],
            capture_output=True, timeout=120)
        if not os.path.exists(out):
            return None
        with open(out, "rb") as fh:
            return fh.read()
    except (OSError, subprocess.SubprocessError, ValueError):
        return None
    finally:
        os.unlink(path)
        if os.path.exists(out):
            os.unlink(out)


def image_tsv(data, name="page.png", lang="spa", psm=6, run=subprocess.run, min_width=0):
    """Tesseract's TSV (a row per word with its box and confidence) for one
    image; '' when it reads nothing, None without Tesseract. Peru's SICR vote
    scans are cut into cells by the words' positions (src/pe_sicr.py).
    min_width: an image narrower than this is enlarged first (_upscaled)."""
    cmd = command()
    if not cmd:
        return None
    suffix = os.path.splitext(name or "")[1] or ".png"
    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False,
                                     dir=os.path.realpath(tempfile.gettempdir())) as fh:
        fh.write(data)
        path = fh.name
    big = _upscaled(path, min_width, run) if min_width else None
    try:
        got = run([cmd, big or path, "stdout", "-l", lang, "--psm", str(psm), "tsv"],
                  capture_output=True, timeout=PAGE_TIMEOUT_S)
        out = got.stdout or b""
        return out.decode("utf-8", "replace") if isinstance(out, bytes) else out
    except (OSError, subprocess.SubprocessError, ValueError):
        return ""
    finally:
        os.unlink(path)
        if big:
            os.unlink(big)


def render_command():
    """Poppler's pdftoppm, or None (12 November 2026: installed on the Mini by
    Homebrew for the NWT Votes and Proceedings)."""
    explicit = os.environ.get("PDFTOPPM_CMD")
    if explicit:
        return explicit if os.path.exists(explicit) else None
    found = shutil.which("pdftoppm")
    if found:
        return found
    for guess in ("/opt/homebrew/bin/pdftoppm", "/usr/local/bin/pdftoppm"):
        if os.path.exists(guess):
            return guess
    return None


def rendered_pdf_text(pdf_bytes, lang="eng", dpi=300, run=subprocess.run, max_pages=MAX_PAGES):
    """[(page, text)] for a scan whose page is a MIXED RASTER (a background
    image and text-mask layers, the NWT Votes and Proceedings): page_images
    reads the layers one by one and gets noise, so the whole page is
    rendered first (pdftoppm -r 300 -gray) and read with --psm 6. None when
    Tesseract, its language or pdftoppm is missing."""
    render = render_command()
    if not render or not available(lang, run):
        return None
    work = tempfile.mkdtemp(dir=os.path.realpath(tempfile.gettempdir()))
    try:
        src = os.path.join(work, "in.pdf")
        with open(src, "wb") as fh:
            fh.write(pdf_bytes)
        try:
            run([render, "-r", str(dpi), "-gray", "-l", str(max_pages), src, os.path.join(work, "p")],
                capture_output=True, timeout=PAGE_TIMEOUT_S * 4)
        except (OSError, subprocess.SubprocessError):
            return []
        pages = sorted((f for f in os.listdir(work) if f.startswith("p") and f.endswith(".pgm")),
                       key=lambda f: int(re.sub(r"\D", "", f) or 0))
        out = []
        for n, name in enumerate(pages, 1):
            with open(os.path.join(work, name), "rb") as fh:
                out.append((n, image_text(fh.read(), name, lang, run=run) or ""))
        return out
    finally:
        shutil.rmtree(work, ignore_errors=True)


def pdf_text(pdf_bytes, lang="spa", run=subprocess.run, max_pages=MAX_PAGES):
    """[(page, text)] for a scanned PDF, or None when OCR is unavailable."""
    if not available(lang, run):
        return None
    out = []
    for n, imgs in page_images(pdf_bytes, max_pages):
        text = "\n".join(image_text(data, name, lang, run=run) or "" for name, data in imgs)
        out.append((n, text))
    return out


def scan_text(pdf_bytes, lang):
    """A scanned PDF's text, its pages rendered whole and in order; "" when
    OCR reads nothing or is not installed here (why_not says which)."""
    pages = rendered_pdf_text(pdf_bytes, lang) or []
    return "\n".join(t.strip() for _, t in pages if (t or "").strip())
