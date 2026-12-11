- File:  sql/00_test.sql-- Makes: v_test, a view that only proves the runner works
USE hdfc_work;                -- every view goes here
DROP VIEW IF EXISTS v_test;   -- safe to run twice
CREATE VIEW v_test AS         -- the test view
SELECT COUNT(*) AS customers  -- one number
FROM hdfc_raw.customers;      -- the people
SELECT * FROM v_test;  -- one row, 28,000