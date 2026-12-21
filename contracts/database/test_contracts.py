import subprocess
import sys
import unittest
from pathlib import Path
from uuid import uuid4

from contracts import incompatible, inspect, sql


class Contracts(unittest.TestCase):
    def test_changes(self):
        db = "library_test_" + uuid4().hex
        sql("postgres", f"CREATE DATABASE {db}")
        self.addCleanup(sql, "postgres", f"DROP DATABASE {db}")
        docker = ["docker", "compose", "exec", "-T", "postgres"]
        ddl = subprocess.check_output(docker + ["pg_dump", "-U", "postgres", "--schema-only", "library"])
        subprocess.run(docker + ["psql", "-Xq", "-v", "ON_ERROR_STOP=1", "-U", "postgres", db],
                       input=ddl, check=True)
        original = inspect(db)
        script = Path(__file__).with_name("contracts.py")

        def check(action):
            return subprocess.run([sys.executable, script, action, "--database", db],
                                  capture_output=True, text=True)

        self.assertEqual(check("validate").returncode, 0)
        sql(db, "ALTER TABLE insights.snapshot ADD COLUMN note text")
        self.assertEqual(check("compatibility").returncode, 0)
        self.assertIn("Schema drift", check("validate").stderr)
        nullable = inspect(db)
        sql(db, """ALTER TABLE insights.snapshot
            ALTER COLUMN note SET NOT NULL,
            DROP COLUMN created_at,
            ALTER COLUMN collection_id TYPE integer,
            ADD COLUMN label text NOT NULL,
            ADD COLUMN rating integer NOT NULL DEFAULT 0""")
        self.assertCountEqual(incompatible(nullable, inspect(db)), [
            "nullability tightened: insights.snapshot.note",
            "removed: insights.snapshot.created_at",
            "type changed: insights.snapshot.collection_id",
            "required without default: insights.snapshot.label",
        ])
        result = check("compatibility")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("removed: insights.snapshot.created_at", result.stderr)
        self.assertEqual(inspect("library"), original)


if __name__ == "__main__":
    unittest.main()
