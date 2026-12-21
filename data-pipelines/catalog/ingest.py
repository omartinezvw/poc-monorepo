import argparse
import os
from contextlib import closing

import psycopg2
from psycopg2.extras import execute_batch
from pyspark.sql import SparkSession, functions as F, types as T
from schemas import schemas

KEYS = {"author": "id", "book": "id", "book-metadata": "book_id"}


def transform(events, schema):
    raw = T.StructType([T.StructField(f.name, T.StringType()) for f in schema])
    parsed = events.select(F.from_json(F.col("value").cast("string"), raw,
                                      {"mode": "FAILFAST"}).alias("event"))
    return parsed.select(*(F.col(f"event.{f.name}").cast(f.dataType).alias(f.name)
                           for f in schema))


def validated_rows(events, schema):
    rows = transform(events, schema).collect()
    for row in rows:
        for field in schema:
            if not field.nullable and row[field.name] is None:
                raise ValueError(f"Missing required field {field.name}")
    return rows


def ingest(spark, connection, topics):
    counts = {}
    with connection, connection.cursor() as cursor:
        for topic in topics:
            table = "ingestion." + topic.replace("-", "_")
            schema = schemas[table]
            key = KEYS[topic]
            events = (spark.read.format("kafka")
                      .option("kafka.bootstrap.servers", os.getenv("KAFKA_BOOTSTRAP", "127.0.0.1:9092"))
                      .option("subscribe", topic).load())
            rows = validated_rows(events, schema)
            columns = schema.names
            updates = ", ".join(f"{c} = EXCLUDED.{c}" for c in columns if c != key)
            query = (f"INSERT INTO {table} ({', '.join(columns)}) "
                     f"VALUES ({', '.join(['%s'] * len(columns))}) "
                     f"ON CONFLICT ({key}) DO UPDATE SET {updates}")
            execute_batch(cursor, query, rows)
            counts[topic] = len(rows)
    return counts


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--topic", choices=KEYS)
    topic = parser.parse_args().topic
    spark = SparkSession.builder.master("local[2]").appName("Catalog").getOrCreate()
    try:
        with closing(psycopg2.connect("")) as db:
            print(ingest(spark, db, [topic] if topic else KEYS))
    finally:
        spark.stop()
