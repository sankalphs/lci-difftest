CREATE TABLE item (id INTEGER PRIMARY KEY, sku TEXT NOT NULL, qty INTEGER DEFAULT 0, state TEXT);
INSERT INTO item (sku, state) VALUES ('a', 'active'), ('b', 'gone');
CREATE VIEW active AS SELECT * FROM item WHERE state = "active";
