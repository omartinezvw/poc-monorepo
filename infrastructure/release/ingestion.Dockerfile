FROM library-spark:4.0.1
COPY --chmod=644 data-pipelines/catalog/ingest.py data-pipelines/catalog/producer.py contracts/database/v1/schemas.py /pipeline/
