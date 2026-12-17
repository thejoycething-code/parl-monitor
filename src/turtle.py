"""A small reader for the Turtle the Council of the EU's open data dumps are
written in (17 December 2026, tools/eu_council_votes.py): prefixes anywhere
in the file, ';' and ',' continuations, plain and typed literals, no
collections, blank nodes or triple-quoted strings (the dumps hold none). Stdlib
only, so the Mini needs no rdflib. Yields (subject, predicate, object) with
IRIs as str and literals as ('lit', text)."""
import re

# The 'a' keyword (an identifier, not a fetched URL).
RDF_TYPE = "{0}://www.w3.org/1999/02/22-rdf-syntax-ns#type".format("http")
_TOK = re.compile(r'''
 (?P<ws>\s+|\#[^\n]*)
|(?P<iri><[^>]*>)
|(?P<str>"(?:[^"\\]|\\.)*")(?:\^\^(?P<dt><[^>]*>|[A-Za-z][\w.-]*:[\w.-]*)|@(?P<lang>[A-Za-z-]+))?
|(?P<dir>@prefix|@base)
|(?P<pn>[A-Za-z_][\w.-]*?:[\w.%-]*[\w%-]|[A-Za-z_][\w.-]*:|:[\w.%-]*)
|(?P<num>[+-]?\d+(?:\.\d+)?)
|(?P<p>[.,;])
|(?P<a>\ba\b)
''', re.X)

def _unesc(s):
    return re.sub(r'\\(u[0-9a-fA-F]{4}|U[0-9a-fA-F]{8}|.)', lambda m: chr(int(m.group(1)[1:], 16)) if m.group(1)[0] in 'uU' and len(m.group(1)) > 1 else {'n':'\n','t':'\t','r':'\r'}.get(m.group(1), m.group(1)), s)

def triples(text):
    pre = {}
    pos, n = 0, len(text)
    toks = []
    def term(m):
        if m.group('iri'): return m.group('iri')[1:-1]
        if m.group('pn'):
            p, _, l = m.group('pn').partition(':')
            return pre[p] + l
        if m.group('str') is not None: return ('lit', _unesc(m.group('str')[1:-1]))
        if m.group('num'): return ('lit', m.group('num'))
        if m.group('a'): return RDF_TYPE
    state = 0; s = p = None
    while pos < n:
        m = _TOK.match(text, pos)
        if not m: raise ValueError('bad turtle at %d: %r' % (pos, text[pos:pos+60]))
        pos = m.end()
        if m.group('ws'): continue
        if m.group('dir'):
            m2 = re.compile(r'\s*([A-Za-z_][\w.-]*)?:\s*<([^>]*)>\s*\.' if m.group('dir') == '@prefix' else r'\s*<([^>]*)>\s*\.').match(text, pos)
            if m.group('dir') == '@prefix': pre[m2.group(1) or ''] = m2.group(2)
            pos = m2.end(); continue
        if m.group('p'):
            c = m.group('p')
            if c == '.': state = 0
            elif c == ';': state = 1
            elif c == ',': state = 2
            continue
        t = term(m)
        if state == 0: s = t; state = 1
        elif state == 1: p = t; state = 2
        else: yield s, p, t; state = 3
