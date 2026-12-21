DO $$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'book_finder_migration') THEN
        CREATE ROLE book_finder_migration LOGIN PASSWORD 'local_book_finder_migration';
        CREATE ROLE book_finder_runtime LOGIN PASSWORD 'local_book_finder_runtime';
    END IF;
END $$;
GRANT CONNECT ON DATABASE library TO book_finder_migration, book_finder_runtime;
CREATE SCHEMA IF NOT EXISTS book_finder AUTHORIZATION book_finder_migration;
GRANT USAGE ON SCHEMA catalog TO book_finder_runtime;
GRANT SELECT ON catalog.book_v1 TO book_finder_runtime;
