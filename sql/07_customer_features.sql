-- File:   sql/07_customer_features.sql-- Reads:  v_customers, v_accounts, v_holdings, v_loans, v_transactions-- Makes:  customer_features, one row per customer on the books-- Rule:   every feature measured on 2024-10-15, for every customer
USE hdfc_work;                               -- the working database
DROP TABLE IF EXISTS customer_features;      -- safe to run twice
CREATE TABLE customer_features AS            -- a table, not a view
WITH a AS (SELECT customer_id,               -- accounts, rolled up
    COUNT(*) AS n_accounts,                  -- accounts held
    CAST(SUM(balance_inr) AS SIGNED)         -- rupees held, as a
      AS total_balance_inr                   -- whole number
  FROM v_accounts                            -- clean accounts
  WHERE open_date <= '2024-10-15'            -- the cut-off
  GROUP BY customer_id),                     -- one row per customer
h AS (SELECT customer_id,                    -- holdings, rolled up
    COUNT(*) AS n_holdings                   -- holdings held
  FROM v_holdings                            -- clean holdings
  WHERE start_date <= '2024-10-15'           -- the cut-off
  GROUP BY customer_id),                     -- one row per customer
l AS (SELECT customer_id, 1 AS has_loan      -- one loan at most
  FROM v_loans                               -- clean loans
  WHERE disbursal_date <= '2024-10-15'),     -- the cut-off
t AS (SELECT customer_id,                    -- transactions, rolled up
    COUNT(*) AS txn_15d,                     -- how many
    CAST(SUM(CASE WHEN direction = 'Debit'   -- debits only
      THEN amount_inr ELSE 0 END)            -- else zero
      AS SIGNED) AS debit_15d_inr,           -- rupees out
    CAST(SUM(channel = 'UPI') AS SIGNED)     -- how many by UPI
      AS upi_15d                             -- as a whole number
  FROM v_transactions                        -- clean transactions
  WHERE txn_date <= '2024-10-15'             -- the cut-off
  GROUP BY customer_id)                      -- one row per customer
SELECT c.customer_id, c.segment,             -- who they are
  c.income_band, c.age_band, c.gender,       -- the groups
  c.city, c.ab_group,                        -- place and label
  FLOOR(DATEDIFF('2024-10-15', c.join_date)  -- days to the cut-off
    / 30.4375) AS tenure_months,             -- whole months
  COALESCE(a.n_accounts, 0) AS n_accounts,   -- no account = 0
  COALESCE(a.total_balance_inr, 0)           -- no balance = 0
    AS total_balance_inr,                    -- rupees held
  COALESCE(h.n_holdings, 0) AS n_holdings,   -- no holding = 0
  COALESCE(l.has_loan, 0) AS has_loan,       -- no loan = 0
  COALESCE(t.txn_15d, 0) AS txn_15d,         -- no activity = 0
  COALESCE(t.debit_15d_inr, 0)               -- no spend = 0
    AS debit_15d_inr,                        -- rupees out
  COALESCE(t.upi_15d, 0) AS upi_15d,         -- no UPI = 0
  c.is_churned                               -- the outcome
FROM v_customers c                           -- every customer
LEFT JOIN a ON a.customer_id = c.customer_id -- accounts
LEFT JOIN h ON h.customer_id = c.customer_id -- holdings
LEFT JOIN l ON l.customer_id = c.customer_id -- loans
LEFT JOIN t ON t.customer_id = c.customer_id -- transactions
WHERE c.join_date <= '2024-10-15';           -- on the books
ALTER TABLE customer_features                -- give the table a key
  ADD PRIMARY KEY (customer_id);             -- one row per customer