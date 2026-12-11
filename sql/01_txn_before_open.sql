USE hdfc_work;                     -- the working database
DROP VIEW IF EXISTS v_txn_open;    -- safe to run twice
CREATE VIEW v_txn_open AS          -- the rule, named
SELECT t.*,                        -- every column as it was
  (t.txn_date < a.open_date)       -- 1 if before the account
    AS before_open                 -- the new flag
FROM src_transactions t            -- every transaction
JOIN src_accounts a                -- and its account
  ON a.account_id = t.account_id;  -- on the key

SELECT COUNT(*) AS rows_,      -- all rows
  SUM(before_open) AS flagged  -- flagged rows
FROM v_txn_open;               -- the new view