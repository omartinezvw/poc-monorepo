CREATE TABLE insights.snapshot (
    id bigint PRIMARY KEY,
    collection_id bigint NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now()
);

GRANT USAGE ON SCHEMA insights TO insights_runtime;
GRANT SELECT, INSERT, UPDATE, DELETE ON insights.snapshot TO insights_runtime;
