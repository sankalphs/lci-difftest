CREATE VIEW balance AS SELECT a.name, coalesce(sum(e.cents), 0) AS cents FROM account a LEFT JOIN entry e ON e.account_id = a.id GROUP BY a.id;
