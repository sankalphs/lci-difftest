-- Up Migration
CREATE TABLE items (name text NOT NULL);
-- Down Migration
DROP TABLE items;
