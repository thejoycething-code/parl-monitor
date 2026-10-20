"""One page header for every 5CA view (and any staff page that wants it).

Christopher, 20 October 2026: "the pages should have consistent branding
with one another." The By issue, Matrix, Chamber and sheet pages each had
their own title size, banner and background: a 54px title on white on one,
a 1.35rem underlined title with a red-edged banner on another. They now
share one header -- an eyebrow line and the title -- on the
site's pale blue page, from this one stylesheet.

    brand.inject(page)   # fills /*__BRAND_CSS__*/
    brand.header(eyebrow, title_html)
"""

from __future__ import annotations

CSS = """
/* src/brand.py: the shared 5CA page header (20 October 2026); scoped under .b-head so it wins over a page's own h1 rules */
body.brand { background:#F4F7FC !important; }
.b-head { margin:0 0 1rem; }
.b-head .b-ey { font:700 12px/1.4 Roboto, -apple-system, "Segoe UI", sans-serif; letter-spacing:.14em; text-transform:uppercase; color:#4285f4; }
.b-head .b-h1 { font:900 34px/1.1 Roboto, -apple-system, "Segoe UI", sans-serif; letter-spacing:-.01em; color:#20242a; margin:.3rem 0 .8rem; border:0; padding:0; }
@media (max-width: 760px) { .b-head .b-h1 { font-size:26px; } }
"""


def header(eyebrow, title_html):
    """No yellow staff note under the title (Christopher, 20 October 2026:
    "remove the yellow header from all pages")."""
    return '<header class="b-head"><div class="b-ey">{0}</div><h1 class="b-h1">{1}</h1></header>'.format(eyebrow, title_html)


def inject(page):
    """Fill /*__BRAND_CSS__*/ and mark the body so the page background applies."""
    page = page.replace("/*__BRAND_CSS__*/", CSS)
    if "<body>" in page:
        page = page.replace("<body>", '<body class="brand">', 1)
    return page
