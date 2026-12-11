-- File:   sql/03_loans_after_churn.sql-- Fixes:  tab 3 defect 3 (loans)-- Reads:  src_loans, src_customers-- Makes:  v_loans-- Rule:   flag a loan paid out after the customer's churn_date
USE hdfc_work;                           -- the working database
DROP VIEW IF EXISTS v_loans;             -- safe to run twice
CREATE VIEW v_loans AS                   -- the rule, named
SELECT l.*,                              -- every column as it was
  (COALESCE(c.is_churned, 0) = 1         -- left (no status = not left)
   AND l.disbursal_date > c.churn_date)  -- and this came later
    AS after_churn                       -- the new flag
FROM src_loans l                         -- every loan
JOIN src_customers c                     -- and its borrower
  ON c.customer_id = l.customer_id;      -- on the key