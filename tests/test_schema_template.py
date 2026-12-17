"""init_db's schema template (src/db.py) gives the same store as the full path."""
import os
import sqlite3
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db  # noqa: E402


def schema(conn):
    return sorted(conn.execute("SELECT type, name, tbl_name, sql FROM sqlite_master"))


class SchemaTemplateTests(unittest.TestCase):
    def fresh(self, switch, path=":memory:"):
        conn = sqlite3.connect(path)
        with mock.patch.dict(os.environ, {"PM_SCHEMA_TEMPLATE": switch}):
            db.init_db(conn)
        return conn

    def test_the_copy_is_the_schema_built_in_full(self):
        self.assertEqual(schema(self.fresh("1")), schema(self.fresh("0")))

    def test_a_file_store_gets_the_same_schema(self):
        with tempfile.TemporaryDirectory() as tmp:
            conn = self.fresh("1", os.path.join(tmp, "s.db"))
            self.assertEqual(schema(conn), schema(self.fresh("0")))
            conn.close()

    def test_a_store_with_anything_in_it_takes_the_full_path(self):
        conn = sqlite3.connect(":memory:")
        conn.execute("CREATE TABLE mine (x)")
        with mock.patch.dict(os.environ, {"PM_SCHEMA_TEMPLATE": "1"}), \
                mock.patch.object(db, "_init_db", wraps=db._init_db) as full:
            db.init_db(conn)
        full.assert_called_once()
        self.assertIn(("mine",), conn.execute("SELECT name FROM sqlite_master").fetchall())

    def test_off_without_the_switch(self):
        conn = sqlite3.connect(":memory:")
        with mock.patch.dict(os.environ, {"PM_SCHEMA_TEMPLATE": ""}), \
                mock.patch.object(db, "_init_db", wraps=db._init_db) as full:
            db.init_db(conn)
        full.assert_called_once()


if __name__ == "__main__":
    unittest.main()
