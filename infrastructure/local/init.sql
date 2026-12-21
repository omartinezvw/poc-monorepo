REVOKE ALL ON DATABASE library FROM PUBLIC;
REVOKE ALL ON SCHEMA public FROM PUBLIC;

CREATE ROLE catalog_migration LOGIN PASSWORD 'local_catalog_migration';
CREATE ROLE catalog_runtime LOGIN PASSWORD 'local_catalog_runtime';
GRANT CONNECT ON DATABASE library TO catalog_migration, catalog_runtime;
CREATE SCHEMA catalog AUTHORIZATION catalog_migration;
CREATE SCHEMA ingestion AUTHORIZATION catalog_migration;

CREATE ROLE collections_migration LOGIN PASSWORD 'local_collections_migration';
CREATE ROLE collections_runtime LOGIN PASSWORD 'local_collections_runtime';
GRANT CONNECT ON DATABASE library TO collections_migration, collections_runtime;
CREATE SCHEMA collections AUTHORIZATION collections_migration;

CREATE ROLE insights_migration LOGIN PASSWORD 'local_insights_migration';
CREATE ROLE insights_runtime LOGIN PASSWORD 'local_insights_runtime';
GRANT CONNECT ON DATABASE library TO insights_migration, insights_runtime;
CREATE SCHEMA insights AUTHORIZATION insights_migration;
