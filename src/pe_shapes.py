"""A vote mark on a rough scan told by its shape (15 December 2026).

The typewriter scans of late 2011 print every 'SI+++' alike, and Tesseract
still reads a few of a page's as nothing or as 'SR'. The same page holds tens
of marks every reading agreed on; a mark in doubt is laid over those, and is
the one it matches. Measured on 20 October 2011: the right mark scores 0.88 or
more, another 0.79 or less, but for 'SUS' over 'AUS' (0.87), so a mark is never
called what no reading said it was. A mark the page has fewer than two of has
nothing to be compared with and is left as it was. Needs numpy; without it, or
without the page's pixels, nothing is told.
"""
from . import pe_nominal, pe_sicr

WIDTH = 1600                            # the page, in pixels, for comparing
LEFT, RIGHT, HALF = 0.008, 0.046, 0.0075  # the mark's box about (marks_x, y), in page widths
SLACK_X, SLACK_Y = 9, 6                 # how far a mark may stand off its line, in pixels
MOST = 45                               # marks in doubt, at most: more is no page to mend
EACH = 30                               # examples of one mark, at most
SURE, CLEAR = 0.85, 0.10
UNSAID = 0.88                           # sure enough for a mark no reading gave at all


def _page(np, grey):
    """The page's ink (0 to 1), as box means at WIDTH."""
    h, w = grey.shape
    n, f = int(round(h * WIDTH / w)), max(1, int(round(w / WIDTH)))
    ys, xs = (np.arange(n) * h / n).astype(int), (np.arange(WIDTH) * w / WIDTH).astype(int)
    c = np.cumsum(np.cumsum(np.pad(255 - grey.astype(np.float64), ((1, 0), (1, 0))), 0), 1)
    y2, x2 = np.minimum(ys + f, h), np.minimum(xs + f, w)
    return (c[np.ix_(y2, x2)] - c[np.ix_(ys, x2)] - c[np.ix_(y2, xs)] + c[np.ix_(ys, xs)]) / (f * f * 255)


def _box(page, y, x, slack):
    a, b = (SLACK_X, SLACK_Y) if slack else (0, 0)
    x0, y0 = int((x - LEFT) * WIDTH) - a, int((y - HALF) * WIDTH) - b
    x1, y1 = x0 + int((LEFT + RIGHT) * WIDTH) + 2 * a, y0 + int(2 * HALF * WIDTH) + 2 * b
    if min(x0, y0) < 0 or y1 > page.shape[0] or x1 > page.shape[1]:
        return None
    return page[y0:y1, x0:x1]


def _match(np, views, mean, spread, example):
    """The best correlation of one example anywhere in a box's slack."""
    t = example - example.mean()
    return float((np.tensordot(views, t, ((2, 3), (0, 1)))
                  / (spread * np.sqrt((t * t).sum()) + 1e-6)).max())


def tell(np, examples, box, sure=SURE):
    """The mark in box, or None. examples: {mark: [its boxes, without slack]}."""
    shape = next(iter(examples.values()))[0].shape
    views = np.lib.stride_tricks.sliding_window_view(box, shape)
    mean = views.mean((2, 3))
    spread = np.sqrt(np.maximum((views * views).sum((2, 3)) - shape[0] * shape[1] * mean * mean, 1e-6))
    scores = []
    for mark, boxes in examples.items():
        best = sorted((_match(np, views, mean, spread, b) for b in boxes), reverse=True)[:3]
        scores.append((sum(best) / len(best), mark))
    scores.sort(reverse=True)
    if len(scores) < 2 or scores[0][0] < sure or scores[0][0] - scores[1][0] < CLEAR:
        return None
    return scores[0][1]


def marks(grey, rec, others):
    """{cell: mark} for the cells of rec whose readings disagree or are none;
    others: [{cell: mark}], the crops' readings."""
    try:
        import numpy as np
    except ImportError:
        return {}
    if grey is None or not rec.get("marks_x"):
        return {}
    page, examples, asked = _page(np, grey), {}, []
    for i, c in enumerate(rec["cells"]):
        x = rec["marks_x"][c["at"][0]] if c.get("at") else None
        if x is None:
            continue
        said = {m[i] for m in others if m.get(i)} | ({c["position"]} if c["position"] else set())
        if len(said) == 1 and c["position"]:
            box = _box(page, c["at"][1], x, False)
            if box is not None and len(examples.setdefault(c["position"], [])) < EACH:
                examples[c["position"]].append(box)
        else:
            box = _box(page, c["at"][1], x, True)
            if box is not None:
                asked.append((i, said, box))
    examples = {m: b for m, b in examples.items() if len(b) > 1 and m in pe_sicr.TOTALS}
    out = {}
    if len(examples) > 1 and len(asked) <= MOST:
        for i, said, box in asked:
            mark = tell(np, examples, box, SURE if said else UNSAID)
            if mark and (not said or mark in said):
                out[i] = mark
    return out


def settle(data, name, rec, totals, others):
    """pe_sicr.settle with the marks in doubt told by shape, or None: a mark
    told so has no other reading left, so none is flipped to fit a total. A
    mark no reading gave has to be in a category whose printed total was read
    and agrees: a page's only 'SUS', with nothing to be compared with, passes
    for an 'AUS' (26 September 2018), and a lost total would not show it."""
    told = marks(pe_nominal.pixels(data, name), rec, others)
    if not told:
        return None
    cells = [dict(c, position=told[i]) if i in told else c for i, c in enumerate(rec["cells"])]
    rest = [{i: v for i, v in m.items() if i not in told} for m in others]
    got = pe_sicr.settle([dict(rec, cells=cells)], totals, [m for m in rest if m])
    if got is None:
        return None
    count = pe_sicr.tally(dict(got, cells=[c for c in got["cells"] if c["position"] != "PRES"]))
    unsaid = {v for i, v in told.items() if not rec["cells"][i]["position"] and not any(m.get(i) for m in others)}
    return got if all(got["totals"].get(v) == count.get(v) for v in unsaid) else None
