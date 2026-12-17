# HDFC Retail Banking — Products Dashboard

Zero-scroll, screen-fit interactive Streamlit dashboard organized into **2 tabs** with both **2-Chart Split** and **1-Chart Focus** modes so every chart fits on one screen without vertical scrolling.

## Run Locally

```powershell
streamlit run dashboard/app.py
```

## Key Features

- **No-Scroll Screen Fit**: Switch between `2-Chart Split` (one side-by-side row at a time) and `1-Chart Focus` (one full-width chart at a time), plus a sidebar `Screen-Fit Chart Height (px)` slider (`240–480 px`, default `300 px`).
- **Global & Per-Chart Filtering**: Sidebar multiselects default to empty (`All`) with a 1-click **Reset Global Filters** button, and every chart card includes its own compact local filter bar.
- **SQL Data Hygiene Alignment**:
  - **Total Balance Rollup (`sql/02_total_balance.sql`)**: Sums `balance_inr` across all accounts per customer.
  - **Holdings Hygiene (`sql/04_holdings.sql`)**: Toggles exclusion of loan rows (`Home Loan`, `Personal Loan`, `Auto Loan`) in `products` and flags/filters post-churn holdings (`is_churned = 1` and `start_date > churn_date`).

## 2-Tab Views & Chart Types

1. **📊 Portfolio & Segment Analytics**:
   - *Mix & Risk Bubble*: Category-to-Product Sunburst/Treemap + Risk–Value Bubble Matrix
   - *Trends & Balance Spread*: Stacked Area / Multi-Line Adoption Timeline + Balance Box/Violin Plot
   - *Heatmap & Radar*: Demographic Penetration Heatmap + Multi-Segment Radar Profile
   - *Geo & Churn Gap*: State–City Treemap / City Bubble + Active vs. Churned Dumbbell Gap
   - *Portfolio Scorecard*: Filterable KPI table
2. **🔗 Cross-Sell, Retention & Data Quality**:
   - *Stickiness & Co-Holding*: Dual-Axis Stickiness Combo + Co-Holding Matrix (Counts / % Overlap)
   - *Bundles & Prospects*: Top Bundles Lollipop Chart + Cross-Sell Prospect Pool Treemap / Bubble
   - *Hygiene Funnel & Defects*: SQL Cleaning Pipeline Funnel + Post-Churn Defect Timeline / Matrix
   - *Loan Audit & Explorer*: `products` vs. `loans` Slope Reconciliation + Searchable Holdings Explorer with CSV export
