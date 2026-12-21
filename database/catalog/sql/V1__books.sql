CREATE TABLE ingestion.author (
    id bigint PRIMARY KEY,
    name text NOT NULL
);

CREATE TABLE ingestion.book (
    id bigint PRIMARY KEY,
    title text NOT NULL,
    author_id bigint NOT NULL REFERENCES ingestion.author
);

CREATE TABLE ingestion.book_metadata (
    book_id bigint PRIMARY KEY REFERENCES ingestion.book,
    pages integer NOT NULL,
    price numeric(10,2) NOT NULL
);

CREATE VIEW catalog.book_v1 AS
SELECT b.id, b.title, b.author_id, a.name AS author_name, m.pages, m.price
FROM ingestion.book b
JOIN ingestion.author a ON a.id = b.author_id
LEFT JOIN ingestion.book_metadata m ON m.book_id = b.id;

GRANT USAGE ON SCHEMA ingestion TO catalog_runtime;
GRANT SELECT, INSERT, UPDATE, DELETE ON ingestion.author, ingestion.book, ingestion.book_metadata TO catalog_runtime;
GRANT USAGE ON SCHEMA catalog TO catalog_runtime, collections_runtime;
GRANT SELECT ON catalog.book_v1 TO catalog_runtime, collections_runtime;
