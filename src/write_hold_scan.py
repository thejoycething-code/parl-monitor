"""Static check: a collector that holds SQLite's write lock across a network
request (24 October 2026: Chris, "fix the Ecuador lock issue now").

The parallel history backfill (src/backfill_pool.py) runs several collectors
on one WAL store. SQLite allows ONE writer: a connection that has executed an
INSERT/UPDATE/DELETE holds the write lock until it commits. A collector that
writes inside a loop and only commits after the loop keeps the lock across
every paced request in it -- minutes, at the backfill's pace -- and every
other plan's writes wait out their busy timeout and die with "database is
locked" (ec:votes, twice, on the night of 23 October).

scan_source() walks each function in order and reports every loop whose body,
run twice in a row, can reach a network request after a write with no commit
in between: the write transaction is still open when the request is sent.
Heuristic and module-local (calls into this module's own functions are
followed; a call elsewhere that is handed the connection and has a writing
name counts as a write, one handed the HTTP client counts as a request), so
it is a guard for the collectors the backfill runs, not a proof.
"""

from __future__ import annotations

import ast
import os
import re
import warnings

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_MODULES = {}

NET_ATTRS = {"get_json", "get_text", "get_bytes", "post_json", "post_form", "urlopen",
             "fetch", "fetch_json", "fetch_text", "fetch_bytes", "get_xml", "get_html"}
NET_ARGS = {"client", "http", "search", "fetcher", "session", "api"}
CONN_NAMES = {"conn", "db_conn", "connection", "con", "store"}
WRITE_SQL = re.compile(r"^\s*(INSERT|UPDATE|DELETE|REPLACE)\b", re.I)
WRITE_NAME = re.compile(r"(upsert|store|save|insert|record|write|mark|replace|delete|_gap$|^gap$|"
                        r"^add_|put_|set_|log_gap|note_)", re.I)


def _parse(source):
    with warnings.catch_warnings():          # a collector's own escape-sequence warnings
        warnings.simplefilter("ignore")
        return ast.parse(source)


def _name(node):
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return node.attr
    return ""


def _is_sql_write(call):
    for arg in call.args[:1]:
        if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
            return bool(WRITE_SQL.match(arg.value))
        if isinstance(arg, ast.JoinedStr) and arg.values and isinstance(arg.values[0], ast.Constant):
            return bool(WRITE_SQL.match(str(arg.values[0].value)))
        if isinstance(arg, ast.BinOp):            # "INSERT ..." + "..."
            left = arg
            while isinstance(left, ast.BinOp):
                left = left.left
            if isinstance(left, ast.Constant) and isinstance(left.value, str):
                return bool(WRITE_SQL.match(left.value))
        if isinstance(arg, ast.Call) and isinstance(arg.func, ast.Attribute) \
                and arg.func.attr == "format" and isinstance(arg.func.value, ast.Constant):
            return bool(WRITE_SQL.match(str(arg.func.value.value)))
    return False


def _module(name):
    """The scanner of src/<name>.py (cached), or None."""
    if name not in _MODULES:
        path = os.path.join(ROOT, "src", name.replace(".", os.sep) + ".py")
        _MODULES[name] = None
        if os.path.exists(path):
            with open(path, encoding="utf-8") as fh:
                _MODULES[name] = _Scanner(_parse(fh.read()))
    return _MODULES[name]


class _Scanner:
    def __init__(self, tree):
        self.funcs = {n.name: n for n in ast.walk(tree)
                      if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
        self.memo = {}
        self.stack = set()
        # Imports from src/: module aliases and imported function names, so a
        # helper that commits (or fetches) is followed into its module.
        self.mods, self.names = {}, {}
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.module == "src":
                for a in node.names:
                    self.mods[a.asname or a.name] = a.name
            elif isinstance(node, ast.ImportFrom) and (node.module or "").startswith("src."):
                for a in node.names:
                    self.names[a.asname or a.name] = (node.module[4:], a.name)
            elif isinstance(node, ast.Import):
                for a in node.names:
                    if a.name.startswith("src.") and a.asname:
                        self.mods[a.asname] = a.name[4:]

    def _external(self, func):
        """Events of a call into another src module, or None if unknown."""
        mod = fname = None
        if isinstance(func, ast.Attribute) and isinstance(func.value, ast.Name) \
                and func.value.id in self.mods:
            mod, fname = self.mods[func.value.id], func.attr
        elif isinstance(func, ast.Name) and func.id in self.names:
            mod, fname = self.names[func.id]
        if not mod:
            return None
        sc = _module(mod)
        if sc is None or fname not in sc.funcs or sc is self:
            return None
        return sc.func_events(fname)

    def call_events(self, call):
        func = call.func
        attr = _name(func)
        if attr == "commit":
            return ["C"]
        if attr in ("execute", "executemany", "executescript"):
            return ["W"] if (attr == "executescript" or _is_sql_write(call)) else []
        if attr in NET_ATTRS:
            return ["N"]
        if attr == "post" and isinstance(func, ast.Attribute) and _name(func.value) in NET_ARGS:
            return ["N"]
        if isinstance(func, ast.Name) and func.id in self.funcs:
            return self.func_events(func.id)
        ext = self._external(func)
        if ext is not None:
            return ext
        if isinstance(func, ast.Attribute) and isinstance(func.value, ast.Name):
            # A method: self.x() / obj.x() of a class in this module, or the
            # chamber framework's Run (run.read() commits, run.speech() writes).
            if func.value.id in ("self", "cls") and func.attr in self.funcs:
                return self.func_events(func.attr)
            if func.value.id == "run":
                cs = _module("chamber_store")
                if cs is not None and func.attr in cs.funcs and cs is not self:
                    return cs.func_events(func.attr)
        argnames = {_name(a) for a in call.args} | {_name(k.value) for k in call.keywords}
        out = []
        if argnames & CONN_NAMES and WRITE_NAME.search(attr or ""):
            out.append("W")
        if argnames & NET_ARGS:
            out.append("N")
        return out

    def func_events(self, name):
        if name in self.memo:
            return self.memo[name]
        if name in self.stack:
            return []
        self.stack.add(name)
        ev = self.body_events(self.funcs[name].body)
        self.stack.discard(name)
        self.memo[name] = ev
        return ev

    def body_events(self, stmts):
        out = []
        for st in stmts:
            out.extend(self.node_events(st))
        return out

    def node_events(self, node):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)):
            return []
        if isinstance(node, ast.Call):
            out = []
            for child in ast.iter_child_nodes(node):    # arguments are evaluated first
                out.extend(self.node_events(child))
            return out + self.call_events(node)
        out = []
        for child in ast.iter_child_nodes(node):
            out.extend(self.node_events(child))
        return out

    def loops(self):
        """(function, line) of every loop holding a write across a request."""
        found = []
        for fname, fn in self.funcs.items():
            for node in ast.walk(fn):
                if not isinstance(node, (ast.For, ast.While, ast.AsyncFor)):
                    continue
                seq = self.body_events(node.body)
                if _holds(seq + seq):
                    found.append((fname, node.lineno))
        return sorted(set(found), key=lambda t: t[1])


def _holds(seq):
    open_write = False
    for ev in seq:
        if ev == "W":
            open_write = True
        elif ev == "C":
            open_write = False
        elif ev == "N" and open_write:
            return True
    return False


def scan_source(source):
    """[(function, line)] of loops that send a request with a write open."""
    return _Scanner(_parse(source)).loops()


def scan_file(path):
    with open(path, encoding="utf-8") as fh:
        return scan_source(fh.read())
