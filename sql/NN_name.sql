 -- File:   sql/NN_name.sql-- Fixes:  tab 3 row n, defect n-- Reads:  the tables or views it uses-- Makes:  the view or table it creates-- Rule:   the rule in one sentence
USE hdfc_work;               -- the working database
DROP VIEW IF EXISTS v_name;  -- safe to run twice
CREATE VIEW v_name AS        -- the rule, named
SELECT ...                   -- the query