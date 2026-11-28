"""One deploy's cache of the heavy read-only builds (28 November 2026, Chris:
"Do all 5" of the deploy speed-ups).

The deploy's steps each built the same things again from the same store:
make_country_votes and make_politicians both ran src/country_votes.build for
every country (about 150 s each), member_profiles.edition_items (85 s each)
and older_vote_pages.build (50 s each). With PM_RUN_CACHE naming a folder
(the deploy sets one in its work folder, removed when it ends), the first
step to build one keeps it there as a pickle and the later steps read it
back: a fresh copy each time, so no caller sees another's changes.

The key is the function, its arguments and the store file's identity (path,
size and modification time, the -wal file's too): a step that writes the
store between two reads is a miss, never a stale answer. Anything that will
not pickle is simply not kept. Unset (tests, GitHub, every other job):
nothing changes.
"""

from __future__ import annotations

import functools
import hashlib
import os
import pickle
import sqlite3

ENV = "PM_RUN_CACHE"


def _store_key(conn):
    try:
        rows = conn.execute("PRAGMA database_list").fetchall()
    except sqlite3.Error:
        return None
    path = next((r[2] for r in rows if r[1] == "main"), None)
    if not path:
        return None                                     # an in-memory store: never cached
    out = [path]
    for p in (path, path + "-wal"):
        try:
            st = os.stat(p)
            out += [st.st_size, st.st_mtime_ns]
        except OSError:
            out += [None, None]
    return tuple(out)


def cached(name, row_factory=None):
    """Decorate fn(conn, *args, **kw). `row_factory`: what fn sets on conn,
    set on a hit too, so a caller relying on it sees the same connection."""
    def deco(fn):
        @functools.wraps(fn)
        def wrapper(conn, *args, **kw):
            folder = os.environ.get(ENV)
            store = _store_key(conn) if folder else None
            if not store:
                return fn(conn, *args, **kw)
            try:
                key = hashlib.sha256(pickle.dumps((name, store, args, sorted(kw.items())),
                                                  protocol=4)).hexdigest()
            except (pickle.PicklingError, TypeError, AttributeError):
                return fn(conn, *args, **kw)
            path = os.path.join(folder, name, key + ".pickle")
            try:
                with open(path, "rb") as fh:
                    out = pickle.load(fh)
                if row_factory is not None:
                    conn.row_factory = row_factory
                return out
            except (OSError, EOFError, pickle.UnpicklingError, AttributeError, ImportError):
                pass
            out = fn(conn, *args, **kw)
            try:
                os.makedirs(os.path.dirname(path), exist_ok=True)
                tmp = "{0}.{1}.tmp".format(path, os.getpid())
                with open(tmp, "wb") as fh:
                    pickle.dump(out, fh, protocol=pickle.HIGHEST_PROTOCOL)
                os.replace(tmp, path)
            except (OSError, pickle.PicklingError, TypeError, AttributeError):
                try:
                    os.remove(tmp)
                except (OSError, UnboundLocalError):
                    pass
            return out
        wrapper.uncached = fn
        return wrapper
    return deco
