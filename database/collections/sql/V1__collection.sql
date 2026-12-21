CREATE TABLE collections.collection (
    id bigint PRIMARY KEY,
    name text NOT NULL,
    book_id bigint NOT NULL
);

CREATE VIEW collections.collection_v1 AS
SELECT id, name, book_id FROM collections.collection;

GRANT USAGE ON SCHEMA collections TO collections_runtime, insights_runtime;
GRANT SELECT, INSERT, UPDATE, DELETE ON collections.collection TO collections_runtime;
GRANT SELECT ON collections.collection_v1 TO collections_runtime, insights_runtime;
