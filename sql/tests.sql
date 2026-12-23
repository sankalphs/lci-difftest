.bail on
.headers on
.mode csv
PRAGMA foreign_keys = ON;
INSERT INTO account(name) VALUES ('cash'), ('sales');
INSERT INTO entry(account_id, cents) VALUES (1, 1010), (2, -1010);
SELECT name, cents FROM balance ORDER BY name;
