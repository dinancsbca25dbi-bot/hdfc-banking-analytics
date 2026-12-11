--File:   sql/05_txn_fd.sql-- Fixes:  tab 3 defect 5-- Reads:  v_txn_open (from 01), src_accounts-- Makes:  v_transactions-- Rule:   flag a transaction on a Fixed Deposit account
USE hdfc_work;                        -- the working database
DROP VIEW IF EXISTS v_transactions;   -- safe to run twice
CREATE VIEW v_transactions AS         -- the rule, named
SELECT v.*,                           -- includes before_open
  a.customer_id,                      -- the customer
  a.account_type,                     -- the type of account
  (a.account_type = 'Fixed Deposit')  -- 1 if a fixed deposit
    AS fd_account                     -- the new flag
FROM v_txn_open v                     -- the view from FIX 1
JOIN src_accounts a                   -- and its account
  ON a.account_id = v.account_id;     -- on the key