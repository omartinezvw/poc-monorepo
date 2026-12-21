DO $$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'reviews_migration') THEN
        CREATE ROLE reviews_migration LOGIN PASSWORD 'local_reviews_migration';
        CREATE ROLE reviews_runtime LOGIN PASSWORD 'local_reviews_runtime';
    END IF;
END $$;
GRANT CONNECT ON DATABASE library TO reviews_migration, reviews_runtime;
CREATE SCHEMA IF NOT EXISTS reviews AUTHORIZATION reviews_migration;
GRANT USAGE ON SCHEMA catalog TO reviews_runtime;
GRANT SELECT ON catalog.book_v1 TO reviews_runtime;
