-- File:   sql/06_accounts.sql-- Fixes:  tab 3 defects 3 and 6 (accounts)-- Reads:  src_accounts, src_customers-- Makes:  v_accounts-- Rule:   no status column; flag an account opened after churn
USE hdfc_work;                       -- the working database
DROP VIEW IF EXISTS v_accounts;      -- safe to run twice
CREATE VIEW v_accounts AS            -- the rule, named
SELECT a.account_id, a.customer_id,  -- the keys
  a.account_type, a.open_date,       -- type and date
  a.balance_inr, a.branch_city,      -- balance and branch
  (COALESCE(c.is_churned, 0) = 1     -- left (no status = not left)
   AND a.open_date > c.churn_date)   -- and this came later
    AS after_churn                   -- the new flag
FROM src_accounts a                  -- every account
JOIN src_customers c                 -- and its owner
  ON c.customer_id = a.customer_id;  -- on the key