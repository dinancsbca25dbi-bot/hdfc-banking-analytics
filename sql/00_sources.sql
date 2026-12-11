-- File:   sql/00_sources.sql-- Fixes:  none; it names where every fix reads from-- Reads:  hdfc_raw.customers, accounts, loans, products, transactions-- Makes:  src_customers, src_accounts, src_loans, src_products,--         src_transactions-- Rule:   a fix reads a source view, never a raw table
USE hdfc_work;                         -- the working database
DROP VIEW IF EXISTS src_customers;     -- safe to run twice
CREATE VIEW src_customers AS           -- the source of customer rows
SELECT * FROM hdfc_raw.customers;      -- today, only the raw table
DROP VIEW IF EXISTS src_accounts;      -- safe to run twice
CREATE VIEW src_accounts AS            -- the source of account rows
SELECT * FROM hdfc_raw.accounts;       -- today, only the raw table
DROP VIEW IF EXISTS src_loans;         -- safe to run twice
CREATE VIEW src_loans AS               -- the source of loan rows
SELECT * FROM hdfc_raw.loans;          -- today, only the raw table
DROP VIEW IF EXISTS src_products;      -- safe to run twice
CREATE VIEW src_products AS            -- the source of holding rows
SELECT * FROM hdfc_raw.products;       -- today, only the raw table
DROP VIEW IF EXISTS src_transactions;  -- safe to run twice
CREATE VIEW src_transactions AS        -- the source of transaction rows
SELECT * FROM hdfc_raw.transactions;   -- today, only the raw table