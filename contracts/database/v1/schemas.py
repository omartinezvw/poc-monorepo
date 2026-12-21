from pyspark.sql import types as T

schemas = {
    'catalog.book_v1': T.StructType([
        T.StructField('id', T.LongType(), True),
        T.StructField('title', T.StringType(), True),
        T.StructField('author_id', T.LongType(), True),
        T.StructField('author_name', T.StringType(), True),
        T.StructField('pages', T.IntegerType(), True),
        T.StructField('price', T.DecimalType(10, 2), True),
    ]),
    'collections.collection': T.StructType([
        T.StructField('id', T.LongType(), False),
        T.StructField('name', T.StringType(), False),
        T.StructField('book_id', T.LongType(), False),
    ]),
    'collections.collection_v1': T.StructType([
        T.StructField('id', T.LongType(), True),
        T.StructField('name', T.StringType(), True),
        T.StructField('book_id', T.LongType(), True),
    ]),
    'ingestion.author': T.StructType([
        T.StructField('id', T.LongType(), False),
        T.StructField('name', T.StringType(), False),
    ]),
    'ingestion.book': T.StructType([
        T.StructField('id', T.LongType(), False),
        T.StructField('title', T.StringType(), False),
        T.StructField('author_id', T.LongType(), False),
    ]),
    'ingestion.book_metadata': T.StructType([
        T.StructField('book_id', T.LongType(), False),
        T.StructField('pages', T.IntegerType(), False),
        T.StructField('price', T.DecimalType(10, 2), False),
    ]),
    'insights.snapshot': T.StructType([
        T.StructField('id', T.LongType(), False),
        T.StructField('collection_id', T.LongType(), False),
        T.StructField('created_at', T.TimestampType(), False),
    ]),
    'reviews.rating': T.StructType([
        T.StructField('id', T.LongType(), False),
        T.StructField('book_id', T.LongType(), False),
        T.StructField('score', T.IntegerType(), False),
    ]),
}
