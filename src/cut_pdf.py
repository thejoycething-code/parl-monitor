"""Read what is whole in a PDF that was cut short (14 December 2026).

The Wayback Machine keeps some large files only to their first 1 or 5 MB. A PDF's index is at its end, so no reader
opens them, though their first pages are all there. mend() writes a PDF of the pages whose objects arrived whole.
"""
import io
import re
import zlib

_OBJ = re.compile(rb"(?:^|[\r\n])(\d{1,9}) 0 obj\b")
_PAGE = re.compile(rb"/Type\s*/Page(?![A-Za-z])")


def is_cut(raw):
    return b"%%EOF" not in (raw or b"")[-2048:]


def _objects(raw):
    """{number: body} of every object that arrived whole, in file order; those packed in object streams after."""
    out, starts = {}, list(_OBJ.finditer(raw))
    for n, m in enumerate(starts):
        end = raw.find(b"endobj", m.end(), starts[n + 1].start() if n + 1 < len(starts) else len(raw))
        if end >= 0:
            out[int(m.group(1))] = raw[m.end():end].strip()
    for body in list(out.values()):
        head, _, rest = body.partition(b"stream")
        first, count = re.search(rb"/First\s+(\d+)", head), re.search(rb"/N\s+(\d+)", head)
        if b"/ObjStm" not in head or not first or not count:
            continue
        try:
            data = zlib.decompressobj().decompress(rest.lstrip(b"\r\n"))
            pairs = [int(x) for x in data[:int(first.group(1))].split()[:2 * int(count.group(1))]]
        except (ValueError, zlib.error):
            continue
        for k in range(0, len(pairs) - 1, 2):
            at = int(first.group(1)) + pairs[k + 1]
            stop = int(first.group(1)) + pairs[k + 3] if k + 3 < len(pairs) else len(data)
            out.setdefault(pairs[k], data[at:stop].strip())
    return out


def mend(raw):
    """(a PDF of the pages that arrived whole, how many), or (None, 0)."""
    objects = _objects(raw)

    pages = []
    for n, body in list(objects.items()):
        refs = re.search(rb"/Contents\s*(\[[^\]]*\]|\d+ 0 R)", body) if _PAGE.search(body.split(b"stream")[0]) else None
        have = [x for x in re.findall(rb"(\d+) 0 R", refs.group(1)) if int(x) in objects] if refs else []
        if have:          # a shared heading or watermark may have been in the lost part: the page keeps the rest
            objects[n] = body[:refs.start()] + b"/Contents[%s]" % b" ".join(x + b" 0 R" for x in have) + body[refs.end():]
            pages.append(n)
    if not pages:
        return None, 0
    root = max(objects) + 1
    objects[root] = b"<</Type/Catalog/Pages %d 0 R>>" % (root + 1)
    objects[root + 1] = b"<</Type/Pages/Count %d/Kids[%s]>>" % (len(pages), b" ".join(b"%d 0 R" % n for n in pages))
    out, at = io.BytesIO(), {}
    out.write(b"%PDF-1.6\n")
    for n, body in objects.items():
        at[n] = out.tell()
        out.write(b"%d 0 obj\n%s\nendobj\n" % (n, body))
    xref = out.tell()
    out.write(b"xref\n0 1\n0000000000 65535 f \n")
    for n in sorted(at):
        out.write(b"%d 1\n%010d 00000 n \n" % (n, at[n]))
    out.write(b"trailer\n<</Size %d/Root %d 0 R>>\nstartxref\n%d\n%%%%EOF\n" % (root + 2, root, xref))
    return out.getvalue(), len(pages)


def mend_whole(raw):
    """The mended PDF, only when the cut lost no page: the file's one page tree lists exactly the pages that arrived,
    in that order, and everything those pages use (text, fonts) arrived too. None otherwise."""
    objects = _objects(raw)
    heads = {n: body.split(b"stream")[0] for n, body in objects.items()}
    trees = [h for h in heads.values() if re.search(rb"/Type\s*/Pages\b", h)]
    pages = [n for n, h in heads.items() if _PAGE.search(h)]
    kids = re.search(rb"/Kids\s*\[([^\]]*)\]", trees[0]) if len(trees) == 1 else None
    if not pages or not kids or [int(n) for n in re.findall(rb"(\d+) 0 R", kids.group(1))] != pages:
        return None
    todo, seen = list(pages), set()
    while todo:
        n = todo.pop()
        if n in seen:
            continue
        seen.add(n)
        if n not in heads:
            return None
        if n in pages or not re.search(rb"/Type\s*/(?:Pages|Catalog|StructElem|StructTreeRoot)\b", heads[n]):
            todo += [int(x) for x in re.findall(rb"(?<!\d)(\d+) 0 R", heads[n])]
    return mend(raw)[0]
