"""One list of UK parties for the whole staff site: colour, short name,
initials, and the ink that reads on the colour.

Christopher, 20 October 2026: "On the 5CA pages we use different ways of
showing parties, let's keep it consistent whichever we go for across the
whole platform" -- and he chose the short-name tag (style B of
docs/cgo-party-style-options.html): a small rounded tag with the short name
(Con, Lab, LD, Reform) on the party colour, everywhere a party is shown.

The colours are the MP vote page's (templates/vote-tracker.html had the most
complete map: Wikipedia's party colours, the former-member parties, and
Parliament's house colours for the Lords groupings), so the page that took
the most agreeing keeps its look. Those colours were resolved from
Wikipedia's {{party color}} on 27 August 2026 after Reform showed as green
(the old #2AA8BF; the real one is #1EB8D0); Labour (Co-op) takes Labour's
red because its members take the Labour whip; Independent and Speaker stay
a neutral grey because neither has a party colour. Before this list each page carried its own
map and Labour was #E41C3E on one page and #E4003B on the next.

Pages built in Python call tag(); pages built from a template get the same
list and a JavaScript ptag() through inject(), which fills the
/*__PARTY_CSS__*/ and /*__PARTY_JS__*/ markers.
"""

from __future__ import annotations

import html
import json

# name -> (colour, short name, initials)
PARTIES = {
    "Labour": ("#E41C3E", "Lab", "L"),
    "Labour (Co-op)": ("#E41C3E", "Lab", "L"),
    "Conservative": ("#0087DC", "Con", "C"),
    "Liberal Democrat": ("#FAA61A", "LD", "LD"),
    "Scottish National Party": ("#FDF38E", "SNP", "SNP"),
    "Green Party": ("#02A95B", "Green", "G"),
    "Reform UK": ("#1EB8D0", "Reform", "R"),
    "Plaid Cymru": ("#008672", "PC", "PC"),
    "Democratic Unionist Party": ("#D46A4C", "DUP", "DUP"),
    "Sinn Féin": ("#326760", "SF", "SF"),
    "Social Democratic & Labour Party": ("#2AA82C", "SDLP", "SDLP"),
    "Alliance": ("#F6CB2F", "Alliance", "APNI"),
    "Ulster Unionist Party": ("#48A5EE", "UUP", "UUP"),
    "Traditional Unionist Voice": ("#201863", "TUV", "TUV"),
    "Your Party": ("#FF3131", "Your Party", "YP"),
    "Restore Britain": ("#051D3F", "Restore", "RB"),
    "Alba Party": ("#005EB8", "Alba", "A"),
    "Workers Party of Britain": ("#B90000", "Workers", "WP"),
    "Independent": ("#DCDCDC", "Ind", "I"),
    "Speaker": ("#B9BEC4", "Speaker", "Spk"),
    # Lords groupings: Parliament's house colours, not invented party ones.
    "Crossbench": ("#8B8B8B", "XB", "XB"),
    "Non-affiliated": ("#B9BEC4", "Non-aff", "NA"),
    "Bishops": ("#8B008B", "Bishop", "B"),
    "Lord Speaker": ("#B9BEC4", "Speaker", "Spk"),
    "Independent Ulster Unionist": ("#7BA7C7", "Ind UU", "IUU"),
}
DEFAULT = "#5B6770"
DARK, LIGHT = "#2B2F33", "#FFFFFF"

CSS = (".ptag{display:inline-block;font:900 .62rem/1.35 Roboto,-apple-system,sans-serif;letter-spacing:.01em;"
       "border-radius:5px;padding:.05rem .32rem;margin-right:.35rem;vertical-align:.08em;white-space:nowrap}")


def ink(colour):
    """Dark text on a light party colour, white on a dark one (relative
    luminance over 0.33): white on the Lib Dem orange, the SNP yellow
    or the Reform teal cannot be read."""
    r, g, b = (int(colour[i:i + 2], 16) / 255 for i in (1, 3, 5))
    lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in (r, g, b)]
    return DARK if 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2] > 0.33 else LIGHT


def info(name):
    """(colour, short, initials, ink) for a party, a neutral grey tag with
    the name itself for one not on the list."""
    colour, short, initials = PARTIES.get(name, (DEFAULT, name or "?", (name or "?")[:2]))
    return colour, short, initials, ink(colour)


def tag(name):
    colour, short, _initials, text = info(name)
    return '<span class="ptag" style="background:{0};color:{1}" title="{2}">{3}</span>'.format(
        colour, text, html.escape(name or "", quote=True), html.escape(short))


def js():
    """const PARTY, pcol(), pshort(), ptag() for a template's script."""
    data = {k: list(info(k)) for k in PARTIES}
    return ("const PARTY = " + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n"
            "const pinfo = p => PARTY[p] || [\"" + DEFAULT + "\", p || \"?\", (p || \"?\").slice(0, 2), \"#FFFFFF\"];\n"
            "const pcol = p => pinfo(p)[0];\n"
            "const pshort = p => pinfo(p)[1];\n"
            "const ptag = p => { const x = pinfo(p), e = s => String(s).replace(/[&<>\"]/g, c => "
            "({\"&\":\"&amp;\",\"<\":\"&lt;\",\">\":\"&gt;\",'\"':\"&quot;\"}[c]));\n"
            "  return '<span class=\"ptag\" style=\"background:' + x[0] + ';color:' + x[3] + '\" title=\"' + e(p || \"\") + '\">' + e(x[1]) + '</span>'; };\n")


def inject(page):
    """Fill a template's /*__PARTY_CSS__*/ and /*__PARTY_JS__*/ markers."""
    return page.replace("/*__PARTY_CSS__*/", CSS).replace("/*__PARTY_JS__*/", js())
