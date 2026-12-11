-- practice.db: the shared practice database for every Sem 3 OJT project.
-- Rebuild: sqlite3 practice.db < practice_db_build.sql
-- Rule: add tables or rows only when a new tool needs them; never change these.

-- Shop tables: Example 1 of every tool, shown by the trainer.
CREATE TABLE shop_customers (
  customer_id INTEGER PRIMARY KEY,   -- one row per customer
  name        TEXT,
  city        TEXT,
  joined_on   TEXT                   -- YYYY-MM-DD
);
INSERT INTO shop_customers VALUES
  (1, 'Asha',   'Kochi',   '2024-01-15'),
  (2, 'Ravi',   'Chennai', '2024-03-02'),
  (3, 'Meera',  'Kochi',   '2024-06-20'),
  (4, 'Arjun',  'Pune',    '2024-09-10'),
  (5, 'Fatima', 'Chennai', '2025-01-05'),
  (6, 'John',   'Pune',    '2025-02-14');   -- no orders: tools 2 and 5 find him

CREATE TABLE shop_orders (
  order_id    INTEGER PRIMARY KEY,   -- one row per order
  customer_id INTEGER,               -- no index: tool 9 adds one
  order_date  TEXT,                  -- YYYY-MM-DD
  amount      INTEGER                -- rupees
);
INSERT INTO shop_orders VALUES
  (101, 1, '2025-01-03',  450),
  (102, 1, '2025-01-20',  300),
  (103, 2, '2025-01-11', 1200),
  (104, 3, '2025-02-02',  250),
  (105, 1, '2025-02-15',  600),
  (106, 4, '2025-02-21',  900),
  (107, 2, '2025-03-05',  150),
  (108, 5, '2025-03-09',  700),
  (109, 3, '2025-03-18',  400),
  (110, 2, '2025-03-28',  350);

-- Library tables: members and loans. Example 2 of every tool, written by students.
-- This loans table is the practice library table. It is not the HDFC loans table.
CREATE TABLE members (
  member_id INTEGER PRIMARY KEY,     -- one row per member
  name      TEXT,
  joined_on TEXT                     -- YYYY-MM-DD
);
INSERT INTO members VALUES
  (1, 'Anil',    '2023-07-01'),
  (2, 'Divya',   '2024-02-10'),
  (3, 'Karthik', '2024-05-25'),
  (4, 'Lakshmi', '2024-11-30'),
  (5, 'Nisha',   '2025-01-12'),
  (6, 'Sameer',  '2025-03-01');      -- borrowed nothing: tools 2 and 5 find him

CREATE TABLE loans (
  loan_id     INTEGER PRIMARY KEY,   -- one row per loan
  member_id   INTEGER,               -- no index: tool 9 adds one
  book        TEXT,
  loan_date   TEXT,                  -- YYYY-MM-DD
  returned_on TEXT                   -- NULL while the book is still out
);
INSERT INTO loans VALUES
  (1,  1, 'Wings of Fire',      '2025-01-04', '2025-01-18'),
  (2,  2, 'Godan',              '2025-01-09', '2025-01-30'),
  (3,  1, 'Gitanjali',          '2025-01-22', '2025-02-05'),
  (4,  3, 'Malgudi Days',       '2025-02-03', NULL),
  (5,  2, 'The Guide',          '2025-02-11', '2025-02-25'),
  (6,  4, 'Train to Pakistan',  '2025-02-19', '2025-03-10'),
  (7,  1, 'Discovery of India', '2025-03-02', NULL),
  (8,  5, 'Ignited Minds',      '2025-03-06', '2025-03-20'),
  (9,  2, 'Wise and Otherwise', '2025-03-15', NULL),
  (10, 3, 'Swami and Friends',  '2025-03-27', '2025-04-08');
