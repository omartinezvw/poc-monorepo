BEGIN;

DO $$
DECLARE
    module text;
    owner_name text;
BEGIN
    FOREACH module IN ARRAY ARRAY['catalog', 'collections', 'insights', 'ingestion', 'reviews', 'book_finder'] LOOP
        owner_name := CASE WHEN module = 'ingestion' THEN 'catalog' ELSE module END || '_migration';
        ASSERT (SELECT nspowner = owner_name::regrole FROM pg_namespace WHERE nspname = module), module;
    END LOOP;
END $$;

CREATE FUNCTION pg_temp.denied(statement text) RETURNS void LANGUAGE plpgsql AS $$
BEGIN
    EXECUTE statement;
    RAISE EXCEPTION '% unexpectedly allowed for %', statement, current_user;
EXCEPTION WHEN insufficient_privilege THEN
    RETURN;
END $$;

SET LOCAL ROLE catalog_migration;
SELECT pg_temp.denied('SELECT * FROM collections.collection');
SET LOCAL ROLE collections_migration;
SELECT pg_temp.denied('DELETE FROM ingestion.book');
SET LOCAL ROLE insights_migration;
SELECT pg_temp.denied('DELETE FROM collections.collection');

SET LOCAL ROLE catalog_runtime;
SELECT pg_temp.denied('DELETE FROM catalog.flyway_schema_history');
INSERT INTO ingestion.author VALUES (-1, 'Mira Quill');
INSERT INTO ingestion.book VALUES (-1, 'The Moon Archive', -1);
INSERT INTO ingestion.book_metadata VALUES (-1, 120, 9.50);
SELECT pg_temp.denied('CREATE TABLE ingestion.forbidden(id int)');
SELECT pg_temp.denied('CREATE TABLE catalog.forbidden(id int)');
SELECT pg_temp.denied('DELETE FROM insights.snapshot');

SET LOCAL ROLE collections_runtime;
DO $$ BEGIN
    ASSERT EXISTS (SELECT FROM catalog.book_v1 WHERE id = -1 AND author_name = 'Mira Quill' AND pages = 120);
END $$;
INSERT INTO collections.collection VALUES (-1, 'Moon Shelf', -1);
SELECT pg_temp.denied('SELECT * FROM ingestion.book');
SELECT pg_temp.denied('UPDATE ingestion.book SET title = NULL');
SELECT pg_temp.denied('CREATE TABLE collections.forbidden(id int)');

SET LOCAL ROLE insights_runtime;
DO $$ BEGIN
    ASSERT EXISTS (SELECT FROM collections.collection_v1 WHERE id = -1 AND book_id = -1);
END $$;
INSERT INTO insights.snapshot (id, collection_id) VALUES (-1, -1);
SELECT pg_temp.denied('SELECT * FROM collections.collection');
SELECT pg_temp.denied('SELECT * FROM catalog.book_v1');
SELECT pg_temp.denied('DELETE FROM collections.collection');
SELECT pg_temp.denied('DELETE FROM collections.collection_v1');
SELECT pg_temp.denied('CREATE TABLE insights.forbidden(id int)');
SELECT pg_temp.denied('CREATE TEMP TABLE forbidden(id int)');
SET LOCAL ROLE reviews_runtime;
INSERT INTO reviews.rating (book_id, score) SELECT id, 4 FROM catalog.book_v1 WHERE id = -1;
DO $$ BEGIN
    ASSERT EXISTS (SELECT FROM reviews.rating WHERE book_id = -1 AND score = 4);
END $$;
SELECT pg_temp.denied('CREATE TABLE reviews.forbidden(id int)');
SELECT pg_temp.denied('SELECT * FROM ingestion.book');
SELECT pg_temp.denied('DELETE FROM ingestion.book');
SELECT pg_temp.denied('DELETE FROM reviews.flyway_schema_history');
SET LOCAL ROLE book_finder_runtime;
DO $$ BEGIN
    ASSERT EXISTS (SELECT FROM catalog.book_v1 WHERE id = -1);
    ASSERT NOT has_table_privilege('catalog.book_v1', 'INSERT,UPDATE,DELETE');
END $$;
SELECT pg_temp.denied('SELECT * FROM ingestion.book');
SELECT pg_temp.denied('CREATE TABLE book_finder.forbidden(id int)');
SELECT pg_temp.denied('DELETE FROM book_finder.flyway_schema_history');
ROLLBACK;
