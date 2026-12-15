"""Marks under the Relatoría's stamp, read from their own ink (15 December 2026).

From April 2025 a round seal and a signature lie over the last members of the
list. One mark hidden so is proven by the printed totals (pe_sicr.infer_one);
two or more are not, for the totals do not say whose is which. But the marks
are printed, all of a kind alike, and their ink still shows whole under the
stamp. So: when every total was read and the unread members are exactly as many
as the totals lack, each way of giving them the missing marks is laid over the
page. One way has to have all of every mark's ink there, and every other way
has to lack a good part of some mark's; else nothing is told. Needs numpy.
"""
import itertools

from . import pe_nominal, pe_sicr

LEFT, RIGHT, HALF = 0.008, 0.046, 0.0105    # the mark's box about (marks_x, y), in page widths
NARROW = 1900                               # a page scanned smaller is not told
OFF = 5                                     # how far a mark may stand off its place, in pixels
THERE, APART = 0.96, 0.15                   # this much of its ink; another way lacks that much more
MOST = 5                                    # unread members, at most


def _place(ink, rec, c):
    """(top, left) of a cell's box, or None."""
    x = rec["marks_x"][c["at"][0]] if c.get("at") else None
    if x is None:
        return None
    h, w = ink.shape
    y0, x0 = int((c["at"][1] - HALF) * w), int((x - LEFT) * w)
    if min(y0, x0) < 12 or y0 + int(2 * HALF * w) + 40 > h or x0 + int((LEFT + RIGHT) * w) + 40 > w:
        return None
    return y0, x0


def _line(np, box):
    """(top, bottom) of the run of inked rows nearest the box's middle."""
    rows, runs, start = box.any(1), [], None
    for i, on in enumerate(list(rows) + [False]):
        if on and start is None:
            start = i
        elif not on and start is not None:
            runs, start = runs + [(start, i)], None
    runs = [r for r in runs if r[1] - r[0] >= 8 and r[0] > 0 and r[1] < len(rows)]
    return min(runs, key=lambda r: abs(r[0] + r[1] - len(rows))) if runs else None


def _there(np, ink, t, y, x):
    """The most of t's ink found with its corner within OFF of (y, x)."""
    part = ink[y - OFF - 1:y + t.shape[0] + OFF + 1, x - OFF - 1:x + t.shape[1] + OFF + 1]
    if part.shape != (t.shape[0] + 2 * OFF + 2, t.shape[1] + 2 * OFF + 2):
        return 0.0
    near = part[1:-1, 1:-1] | part[:-2, 1:-1] | part[2:, 1:-1] | part[1:-1, :-2] | part[1:-1, 2:]
    views = np.lib.stride_tricks.sliding_window_view(near.astype(np.float32), t.shape)
    return float(np.tensordot(views, t.astype(np.float32), ((2, 3), (0, 1))).max() / t.sum())


def drawn(np, ink, rec, kinds):
    """{kind: (its ink, top, left)} off the page's clean marks: the one most
    like the others of its kind; top and left are from the box's corner."""
    w = ink.shape[1]
    high, wide = int(2 * HALF * w), int((LEFT + RIGHT) * w)
    out = {}
    for kind in kinds:
        seen = []
        for c in rec["cells"]:
            at = _place(ink, rec, c) if c["position"] == kind else None
            box = None if at is None else ink[at[0]:at[0] + high, at[1]:at[1] + wide]
            line = None if box is None else _line(np, box)
            if line is None:
                continue
            xs = np.nonzero(box[line[0]:line[1]].any(0))[0]
            t = box[line[0]:line[1], xs.min():xs.max() + 1]
            if t.sum() > 40:
                seen.append((t, at[0] + line[0], at[1] + xs.min(), line[0], xs.min()))
        every, seen = seen, seen[-12:]          # the nearest the list's end
        if len(seen) < 2:
            continue
        like = [sorted(_there(np, ink, s[0], o[1], o[2]) for o in seen if o is not s) for s in seen]
        i = max(range(len(seen)), key=lambda n: like[n][len(like[n]) // 2])
        # and found in most of its kind: an 'LE' with the stamp's ink on it was in 3 of 11
        alike = [_there(np, ink, seen[i][0], o[1], o[2]) >= THERE - 0.06 for o in every[-30:]]
        if like[i][len(like[i]) // 2] >= THERE and sum(alike) >= 0.75 * len(alike):
            out[kind] = (seen[i][0], int(np.median([s[3] for s in seen])), int(np.median([s[4] for s in seen])))
    return out


def lacking(rec):
    """(the unread cells, the marks the totals lack), or None unless every
    total was read and the two are as many."""
    totals = rec.get("totals") or {}
    unread = [i for i, c in enumerate(rec["cells"]) if not c["position"]]
    if not 2 <= len(unread) <= MOST or any(not rec["cells"][i].get("name_raw") for i in unread) \
            or any(totals.get(k) is None for k in pe_sicr.TOTALS):
        return None
    tally = pe_sicr.tally(rec)
    if any(k not in pe_sicr.TOTALS for k in tally):
        return None
    short = {k: totals[k] - tally.get(k, 0) for k in pe_sicr.TOTALS}
    if min(short.values()) < 0 or sum(short.values()) != len(unread) or sum(totals[k] for k in pe_sicr.TOTALS) \
            != len(rec["cells"]):
        return None
    return unread, [k for k in pe_sicr.TOTALS for _ in range(short[k])]


def tell(np, ink, rec, unread, marks):
    """{cell: mark}, or {}."""
    places = [_place(ink, rec, rec["cells"][i]) for i in unread]
    if None in places:
        return {}
    kinds = drawn(np, ink, rec, sorted(set(marks)))
    if set(kinds) != set(marks):
        # A kind with no clean mark on the page ('LO' on 30 April 2025, the one
        # under the stamp) is not told by where the others fit: tried with one
        # kind withheld, that gave 3 wrong in some 350 (15 December 2026).
        return {}
    fit = [{k: _there(np, ink, t, p[0] + a, p[1] + b) for k, (t, a, b) in kinds.items()} for p in places]
    ways = sorted(((min(f[k] for f, k in zip(fit, way)), way) for way in set(itertools.permutations(marks))), reverse=True)
    if ways[0][0] < THERE or (len(ways) > 1 and ways[0][0] - ways[1][0] < APART):
        return {}
    return dict(zip(unread, ways[0][1]))


def settle(data, name, rec):
    """rec with its marks under the stamp told, or None."""
    want = lacking(rec) if rec.get("kind") == "vote" and rec.get("marks_x") else None
    if want is None:
        return None
    try:
        import numpy as np
    except ImportError:
        return None
    grey = pe_nominal.pixels(data, name)
    if grey is None or grey.shape[1] < NARROW:
        return None
    told = tell(np, grey < 128, rec, *want)
    if not told:
        return None
    cells = [dict(c, position=told[i]) if i in told else c for i, c in enumerate(rec["cells"])]
    got = dict(rec, cells=cells, unread=sum(1 for c in cells if not c["position"] or not c["name_raw"]))
    return got if pe_sicr.adds_up(got) else None
