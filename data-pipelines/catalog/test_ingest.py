from decimal import Decimal
import unittest

import psycopg2
from pyspark.sql import SparkSession

from ingest import KEYS, ingest, validated_rows
from schemas import schemas
from producer import EVENTS, publish


class SnapshotTest(unittest.TestCase):
    def test_replay(self):
        spark = SparkSession.builder.master("local[2]").appName("Replay").getOrCreate()
        self.addCleanup(spark.stop)
        db = psycopg2.connect("")
        self.addCleanup(db.close)
        missing = spark.sql("""SELECT '{"id": "101"}' AS value""")
        with self.assertRaisesRegex(ValueError, "Missing required field name"):
            validated_rows(missing, schemas["ingestion.author"])
        publish(EVENTS)
        publish(EVENTS)
        first = None
        for _ in range(2):
            counts = ingest(spark, db, KEYS)
            self.assertTrue(all(counts[t] >= 2 for t in EVENTS))
            print("Consumed", counts)
            if first is None:
                first = counts
            self.assertEqual(counts, first)
            with db, db.cursor() as cursor:
                cursor.execute("SELECT title, author_name, pages, price FROM catalog.book_v1 WHERE id = 201")
                self.assertEqual(cursor.fetchall(), [("The Moon Archive", "Mira Quill", 120, Decimal("9.50"))])
                cursor.execute("SELECT * FROM ingestion.author WHERE id = 101")
                self.assertEqual(cursor.fetchall(), [(101, "Mira Quill")])
                cursor.execute("SELECT * FROM ingestion.book WHERE id = 201")
                self.assertEqual(cursor.fetchall(), [(201, "The Moon Archive", 101)])
                cursor.execute("SELECT * FROM ingestion.book_metadata WHERE book_id = 201")
                self.assertEqual(cursor.fetchall(), [(201, 120, Decimal("9.50"))])


if __name__ == "__main__":
    unittest.main()
