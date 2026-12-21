CREATE TABLE reviews.rating (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    book_id bigint NOT NULL,
    score integer NOT NULL CHECK (score BETWEEN 1 AND 5)
);

GRANT USAGE ON SCHEMA reviews TO reviews_runtime;
GRANT SELECT, INSERT ON reviews.rating TO reviews_runtime;
