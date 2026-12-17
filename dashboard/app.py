"""HDFC Retail Banking Analytics — Products Dashboard.

Zero-scroll, screen-fit interactive Streamlit dashboard with 2 consolidated tabs,
Side-by-Side / Single-Chart Focus modes, diverse Plotly charts, and independent
per-chart filter controls.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# ---------------------------------------------------------------------------
# Page & Theme Configuration
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="HDFC Products Analytics Dashboard",
    page_icon="🏦",
    layout="wide",
    initial_sidebar_state="expanded",
)

PRIMARY_NAVY = "#004C8F"
SECONDARY_BLUE = "#1E73BE"
ACCENT_RED = "#ED232A"
TEAL = "#0D9488"
AMBER = "#D97706"
PURPLE = "#7C3AED"

LOAN_PRODUCTS = ("Home Loan", "Personal Loan", "Auto Loan")

PRODUCT_CATEGORIES = {
    "Savings Account": "Core Banking",
    "Fixed Deposit": "Deposits & Wealth",
    "Mutual Fund": "Deposits & Wealth",
    "Demat Account": "Deposits & Wealth",
    "Credit Card": "Cards & Protection",
    "Insurance": "Cards & Protection",
    "Home Loan": "Loans (Products Table)",
    "Personal Loan": "Loans (Products Table)",
    "Auto Loan": "Loans (Products Table)",
}

CATEGORY_COLORS = {
    "Core Banking": PRIMARY_NAVY,
    "Deposits & Wealth": TEAL,
    "Cards & Protection": AMBER,
    "Loans (Products Table)": ACCENT_RED,
}

SEGMENT_COLORS = [PRIMARY_NAVY, TEAL, AMBER, ACCENT_RED, PURPLE]
INCOME_ORDER = ["<3L", "3-6L", "6-10L", "10-20L", "20L+"]
AGE_ORDER = ["18-24", "25-34", "35-44", "45-54", "55-64", "65+"]

ROOT_DIR = Path(__file__).resolve().parents[1]


# ---------------------------------------------------------------------------
# Styling & Formatting Helpers
# ---------------------------------------------------------------------------
def inject_custom_css() -> None:
    """Apply compact viewport-fit styling so charts fit on one screen without scrolling."""
    st.markdown(
        f"""
        <style>
        header[data-testid="stHeader"] {{
            height: 2.1rem;
            background: transparent;
        }}
        .block-container {{
            padding-top: 0.6rem;
            padding-bottom: 0.35rem;
            padding-left: 1.4rem;
            padding-right: 1.4rem;
        }}
        .hero-bar {{
            background: linear-gradient(120deg, {PRIMARY_NAVY} 0%, #0A2E5C 70%, #163F73 100%);
            color: #FFFFFF;
            padding: 0.55rem 1.1rem;
            border-radius: 10px;
            border-left: 5px solid {ACCENT_RED};
            margin-bottom: 0.5rem;
            display: flex;
            align-items: center;
            justify-content: space-between;
            flex-wrap: wrap;
            gap: 0.5rem;
        }}
        .hero-title {{
            font-size: 1.18rem;
            font-weight: 700;
            margin: 0;
            color: #FFFFFF;
        }}
        .hygiene-badge {{
            padding: 0.16rem 0.6rem;
            border-radius: 999px;
            font-size: 0.74rem;
            font-weight: 600;
            background: rgba(255, 255, 255, 0.16);
            color: #FFFFFF;
        }}
        .kpi-card {{
            background: var(--secondary-background-color, #F8FAFC);
            border: 1px solid rgba(148, 163, 184, 0.28);
            border-top: 3px solid {PRIMARY_NAVY};
            border-radius: 8px;
            padding: 0.42rem 0.7rem;
        }}
        .kpi-label {{
            font-size: 0.68rem;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.04em;
            color: #64748B;
            line-height: 1.1;
        }}
        .kpi-value {{
            font-size: 1.22rem;
            font-weight: 700;
            color: var(--text-color, #0F172A);
            line-height: 1.2;
            margin: 0.1rem 0;
        }}
        .kpi-sub {{
            font-size: 0.69rem;
            color: #64748B;
            line-height: 1.1;
        }}
        .chart-title {{
            font-size: 0.94rem;
            font-weight: 700;
            margin-bottom: 0.05rem;
            line-height: 1.2;
        }}
        .chart-subtitle {{
            font-size: 0.75rem;
            color: #64748B;
            margin-bottom: 0.35rem;
            line-height: 1.2;
        }}
        div[data-testid="stTabs"] > div:first-child {{
            margin-bottom: 0.25rem;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def format_inr_compact(value: float | int) -> str:
    """Format INR amounts cleanly in Cr / L / standard notation."""
    if pd.isna(value):
        return "₹0"
    val = float(value)
    abs_val = abs(val)
    sign = "-" if val < 0 else ""
    if abs_val >= 1e7:
        return f"{sign}₹{abs_val / 1e7:,.2f} Cr"
    if abs_val >= 1e5:
        return f"{sign}₹{abs_val / 1e5:,.2f} L"
    return f"{sign}₹{abs_val:,.0f}"


def style_plotly_fig(fig: go.Figure, height: int = 310) -> go.Figure:
    """Apply compact, zero-waste margins so charts fit cleanly inside one screen."""
    fig.update_layout(
        height=height,
        margin=dict(l=8, r=10, t=24, b=10),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(size=11),
        legend=dict(orientation="h", yanchor="bottom", y=1.01, xanchor="right", x=1),
    )
    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(gridcolor="rgba(148, 163, 184, 0.18)")
    return fig


def chart_header(title: str, subtitle: str) -> None:
    """Render compact chart header inside a bordered card."""
    st.markdown(
        f'<div class="chart-title">{title}</div>'
        f'<div class="chart-subtitle">{subtitle}</div>',
        unsafe_allow_html=True,
    )


def filter_subset(
    df: pd.DataFrame,
    *,
    products: list[str] | None = None,
    segments: list[str] | None = None,
    incomes: list[str] | None = None,
    ages: list[str] | None = None,
    churn_status: str = "All",
    ab_group: str = "All",
    exclude_savings: bool = False,
) -> pd.DataFrame:
    """Apply per-chart local filters where empty list means no restriction."""
    mask = pd.Series(True, index=df.index)
    if exclude_savings and "product" in df.columns:
        mask &= df["product"] != "Savings Account"
    if products and "product" in df.columns:
        mask &= df["product"].isin(products)
    if segments and "segment" in df.columns:
        mask &= df["segment"].isin(segments)
    if incomes and "income_band" in df.columns:
        mask &= df["income_band"].isin(incomes)
    if ages and "age_band" in df.columns:
        mask &= df["age_band"].isin(ages)
    if churn_status == "Active Only":
        mask &= df["is_churned"] == 0
    elif churn_status == "Churned Only":
        mask &= df["is_churned"] == 1
    if ab_group != "All" and "ab_group" in df.columns:
        mask &= df["ab_group"] == ab_group
    return df.loc[mask]


# ---------------------------------------------------------------------------
# Data Loading & Caching
# ---------------------------------------------------------------------------
def resolve_data_paths() -> tuple[str, Path]:
    """Locate SQLite database or raw CSV directory."""
    db_candidates = [
        ROOT_DIR / "data" / "raw" / "hdfc.db",
        ROOT_DIR / "notebooks" / "hdfc.db",
    ]
    for db_path in db_candidates:
        if db_path.exists():
            return "sqlite", db_path

    raw_dir = ROOT_DIR / "data" / "raw"
    required_csvs = ["products.csv", "customers.csv", "accounts.csv", "loans.csv"]
    if all((raw_dir / f).exists() for f in required_csvs):
        return "csv", raw_dir

    raise FileNotFoundError(
        "Could not find `data/raw/hdfc.db`, `notebooks/hdfc.db`, or raw CSV files in `data/raw/`."
    )


@st.cache_data(show_spinner="Loading HDFC product portfolio data...")
def load_data() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, str]:
    """Load products, customers, accounts rollups, and loans summary."""
    source_type, source_path = resolve_data_paths()

    if source_type == "sqlite":
        con = sqlite3.connect(source_path)
        try:
            products = pd.read_sql("SELECT * FROM products", con)
            customers = pd.read_sql("SELECT * FROM customers", con)
            acct_rollup = pd.read_sql(
                """
                SELECT customer_id,
                       COUNT(*) AS n_accounts,
                       SUM(balance_inr) AS total_balance_inr
                FROM accounts
                GROUP BY customer_id
                """,
                con,
            )
            loans_raw = pd.read_sql(
                "SELECT customer_id, loan_type, principal_inr, default_flag FROM loans",
                con,
            )
        finally:
            con.close()
        source_label = f"SQLite ({source_path.relative_to(ROOT_DIR).as_posix()})"
    else:
        products = pd.read_csv(source_path / "products.csv")
        customers = pd.read_csv(source_path / "customers.csv")
        accounts = pd.read_csv(
            source_path / "accounts.csv", usecols=["account_id", "customer_id", "balance_inr"]
        )
        acct_rollup = accounts.groupby("customer_id", as_index=False).agg(
            n_accounts=("account_id", "count"),
            total_balance_inr=("balance_inr", "sum"),
        )
        loans_raw = pd.read_csv(
            source_path / "loans.csv",
            usecols=["customer_id", "loan_type", "principal_inr", "default_flag"],
        )
        source_label = "Raw CSVs (data/raw/)"

    products["start_date"] = pd.to_datetime(products["start_date"])
    customers["join_date"] = pd.to_datetime(customers["join_date"])
    customers["churn_date"] = pd.to_datetime(customers["churn_date"], errors="coerce")
    customers["is_churned"] = customers["is_churned"].fillna(0).astype(int)

    loans_cust = loans_raw.groupby("customer_id", as_index=False).agg(
        loan_count=("loan_type", "count"),
        loan_principal_inr=("principal_inr", "sum"),
        has_defaulted_loan=("default_flag", "max"),
    )

    customers = customers.merge(acct_rollup, on="customer_id", how="left")
    customers = customers.merge(loans_cust, on="customer_id", how="left")
    customers["n_accounts"] = customers["n_accounts"].fillna(0).astype(int)
    customers["total_balance_inr"] = customers["total_balance_inr"].fillna(0.0)
    customers["loan_count"] = customers["loan_count"].fillna(0).astype(int)
    customers["loan_principal_inr"] = customers["loan_principal_inr"].fillna(0.0)
    customers["has_defaulted_loan"] = customers["has_defaulted_loan"].fillna(0).astype(int)

    raw_counts = products.groupby("customer_id")["holding_id"].count().rename("raw_holdings_count")
    non_loan_counts = (
        products[~products["product"].isin(LOAN_PRODUCTS)]
        .groupby("customer_id")["holding_id"]
        .count()
        .rename("non_loan_holdings_count")
    )
    customers = customers.merge(raw_counts, on="customer_id", how="left")
    customers = customers.merge(non_loan_counts, on="customer_id", how="left")
    customers["raw_holdings_count"] = customers["raw_holdings_count"].fillna(0).astype(int)
    customers["non_loan_holdings_count"] = customers["non_loan_holdings_count"].fillna(0).astype(int)

    cust_cols = [
        "customer_id",
        "join_date",
        "city",
        "state",
        "age_band",
        "gender",
        "segment",
        "income_band",
        "num_products",
        "ab_group",
        "is_churned",
        "churn_date",
        "n_accounts",
        "total_balance_inr",
        "loan_count",
        "non_loan_holdings_count",
    ]
    holdings = products.merge(customers[cust_cols], on="customer_id", how="left")
    holdings["is_loan_product"] = holdings["product"].isin(LOAN_PRODUCTS)
    holdings["after_churn"] = (
        (holdings["is_churned"] == 1)
        & holdings["churn_date"].notna()
        & (holdings["start_date"] > holdings["churn_date"])
    )
    holdings["product_category"] = holdings["product"].map(PRODUCT_CATEGORIES).fillna("Other")
    holdings["start_month"] = holdings["start_date"].dt.to_period("M").dt.to_timestamp()
    holdings["start_quarter"] = holdings["start_date"].dt.to_period("Q").dt.to_timestamp()
    holdings["start_year"] = holdings["start_date"].dt.year

    return holdings, customers, loans_raw, source_label


# ---------------------------------------------------------------------------
# Sidebar Global Controls
# ---------------------------------------------------------------------------
def reset_sidebar_filters() -> None:
    """Reset global sidebar filters to unrestricted defaults."""
    for key in ["sb_products", "sb_segments", "sb_incomes", "sb_ages", "sb_states"]:
        st.session_state[key] = []
    st.session_state["sb_churn"] = "All Customers"
    st.session_state["sb_ab"] = "All"


def render_sidebar(holdings: pd.DataFrame, customers: pd.DataFrame) -> dict:
    """Render global hygiene, cohort filters, and screen-fit height control."""
    st.sidebar.markdown("### 🧹 Data Hygiene Rules")
    hygiene_mode = st.sidebar.radio(
        "Holdings Scope (`sql/04_holdings.sql`)",
        options=[
            "Cleaned Holdings (Excl. Loan Rows)",
            "All Raw Products (9 Products)",
        ],
        index=0,
        key="sb_hygiene",
    )
    exclude_after_churn = st.sidebar.checkbox(
        "Exclude post-churn holdings (`after_churn = 1`)",
        value=True,
        key="sb_after_churn",
    )

    chart_height = st.sidebar.slider(
        "Screen-Fit Chart Height (px)",
        min_value=240,
        max_value=480,
        value=300,
        step=20,
        key="sb_chart_height",
        help="Tune chart height so everything fits your screen with zero vertical scroll.",
    )

    st.sidebar.divider()
    st.sidebar.markdown("### 🌐 Global Cohort Filters")
    st.sidebar.caption("Empty = **All**. Each chart also has its own local filters.")

    available_products = sorted(holdings["product"].unique().tolist())
    if hygiene_mode.startswith("Cleaned"):
        available_products = [p for p in available_products if p not in LOAN_PRODUCTS]

    st.session_state.setdefault("sb_products", [])
    st.session_state["sb_products"] = [
        p for p in st.session_state["sb_products"] if p in available_products
    ]

    selected_products = st.sidebar.multiselect(
        "Products (All if empty)", options=available_products, key="sb_products"
    )
    selected_segments = st.sidebar.multiselect(
        "Segment (All if empty)",
        options=sorted(customers["segment"].unique().tolist()),
        default=[],
        key="sb_segments",
    )
    selected_incomes = st.sidebar.multiselect(
        "Income Band (All if empty)",
        options=[b for b in INCOME_ORDER if b in customers["income_band"].unique()],
        default=[],
        key="sb_incomes",
    )
    selected_ages = st.sidebar.multiselect(
        "Age Band (All if empty)",
        options=[a for a in AGE_ORDER if a in customers["age_band"].unique()],
        default=[],
        key="sb_ages",
    )
    selected_states = st.sidebar.multiselect(
        "States (All if empty)",
        options=sorted(customers["state"].unique().tolist()),
        default=[],
        key="sb_states",
    )
    churn_filter = st.sidebar.selectbox(
        "Customer Status", ["All Customers", "Active Only", "Churned Only"], key="sb_churn"
    )
    ab_filter = st.sidebar.selectbox("A/B Group", ["All", "A", "B"], key="sb_ab")

    min_date = holdings["start_date"].min().date()
    max_date = holdings["start_date"].max().date()
    date_range = st.sidebar.date_input(
        "Start Date Range",
        value=(min_date, max_date),
        min_value=min_date,
        max_value=max_date,
        key="sb_dates",
    )
    if isinstance(date_range, tuple) and len(date_range) == 2:
        start_dt, end_dt = pd.Timestamp(date_range[0]), pd.Timestamp(date_range[1])
    else:
        start_dt, end_dt = pd.Timestamp(min_date), pd.Timestamp(max_date)

    st.sidebar.button("🔄 Reset Global Filters", on_click=reset_sidebar_filters, width="stretch")

    return {
        "hygiene_mode": hygiene_mode,
        "exclude_after_churn": exclude_after_churn,
        "chart_height": chart_height,
        "selected_products": selected_products,
        "selected_segments": selected_segments,
        "selected_incomes": selected_incomes,
        "selected_ages": selected_ages,
        "selected_states": selected_states,
        "churn_filter": churn_filter,
        "ab_filter": ab_filter,
        "start_dt": start_dt,
        "end_dt": end_dt,
    }


def apply_global_filters(
    holdings: pd.DataFrame, customers: pd.DataFrame, cfg: dict
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Filter customer cohort and holdings; empty lists mean unrestricted."""
    cust_mask = pd.Series(True, index=customers.index)
    if cfg["selected_segments"]:
        cust_mask &= customers["segment"].isin(cfg["selected_segments"])
    if cfg["selected_incomes"]:
        cust_mask &= customers["income_band"].isin(cfg["selected_incomes"])
    if cfg["selected_ages"]:
        cust_mask &= customers["age_band"].isin(cfg["selected_ages"])
    if cfg["selected_states"]:
        cust_mask &= customers["state"].isin(cfg["selected_states"])
    if cfg["churn_filter"] == "Active Only":
        cust_mask &= customers["is_churned"] == 0
    elif cfg["churn_filter"] == "Churned Only":
        cust_mask &= customers["is_churned"] == 1
    if cfg["ab_filter"] != "All":
        cust_mask &= customers["ab_group"] == cfg["ab_filter"]

    f_cust = customers.loc[cust_mask].copy()

    hold_mask = (
        holdings["customer_id"].isin(f_cust["customer_id"])
        & (holdings["start_date"] >= cfg["start_dt"])
        & (holdings["start_date"] <= cfg["end_dt"])
    )
    if cfg["selected_products"]:
        hold_mask &= holdings["product"].isin(cfg["selected_products"])
    if cfg["hygiene_mode"].startswith("Cleaned"):
        hold_mask &= ~holdings["is_loan_product"]
    if cfg["exclude_after_churn"]:
        hold_mask &= ~holdings["after_churn"]

    f_hold = holdings.loc[hold_mask].copy()
    return f_hold, f_cust


# ---------------------------------------------------------------------------
# Compact KPI Strip
# ---------------------------------------------------------------------------
def render_kpi_strip(
    f_hold: pd.DataFrame, f_cust: pd.DataFrame, all_cust: pd.DataFrame
) -> None:
    """Render compact 5-card KPI row."""
    total_holdings = len(f_hold)
    unique_cust_in_hold = f_hold["customer_id"].nunique()
    cohort_size = len(f_cust)
    coverage_pct = (unique_cust_in_hold / cohort_size * 100) if cohort_size else 0.0
    avg_prods = (total_holdings / cohort_size) if cohort_size else 0.0

    cohort_churn = f_cust["is_churned"].mean() * 100 if cohort_size else 0.0
    base_churn = all_cust["is_churned"].mean() * 100 if len(all_cust) else 0.0
    churn_diff = cohort_churn - base_churn

    avg_bal = f_cust["total_balance_inr"].mean() if cohort_size else 0.0
    total_bal = f_cust["total_balance_inr"].sum() if cohort_size else 0.0

    c1, c2, c3, c4, c5 = st.columns(5)
    cards = [
        (c1, "Holdings", f"{total_holdings:,}", f"{f_hold['product'].nunique()} product lines"),
        (c2, "Customers", f"{unique_cust_in_hold:,}", f"{coverage_pct:.1f}% of {cohort_size:,}"),
        (c3, "Products / Cust", f"{avg_prods:.2f}", "Avg active holdings"),
        (c4, "Churn Rate", f"{cohort_churn:.2f}%", f"{churn_diff:+.2f} pp vs. {base_churn:.2f}%"),
        (c5, "Avg Balance", format_inr_compact(avg_bal), f"Pool: {format_inr_compact(total_bal)}"),
    ]
    for col, label, val, sub in cards:
        col.markdown(
            f"""
            <div class="kpi-card">
                <div class="kpi-label">{label}</div>
                <div class="kpi-value">{val}</div>
                <div class="kpi-sub">{sub}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    st.markdown("<div style='height: 0.35rem;'></div>", unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Tab 1 Charts (Portfolio & Segment Analytics)
# ---------------------------------------------------------------------------
def render_chart_hierarchy(f_hold: pd.DataFrame, height: int) -> None:
    with st.container(border=True):
        chart_header("Portfolio Hierarchy (Sunburst / Treemap)", "Category-to-product share.")
        fc1, fc2, fc3 = st.columns([1.0, 1.0, 1.0])
        hier_style = fc1.radio("Style", ["Sunburst", "Treemap"], horizontal=True, key="ov_hier_style", label_visibility="collapsed")
        hier_status = fc2.selectbox("Status", ["All", "Active Only", "Churned Only"], key="ov_hier_status", label_visibility="collapsed")
        hier_excl_sav = fc3.checkbox("Hide Savings", value=False, key="ov_hier_excl_sav")

        sub = filter_subset(f_hold, churn_status=hier_status, exclude_savings=hier_excl_sav)
        if sub.empty:
            st.info("No holdings match local filter.")
            return
        agg = sub.groupby(["product_category", "product"], as_index=False).agg(
            holdings=("holding_id", "count"),
            churn_pct=("is_churned", lambda s: s.mean() * 100),
        )
        if hier_style == "Sunburst":
            fig = px.sunburst(
                agg, path=["product_category", "product"], values="holdings",
                color="product_category", color_discrete_map=CATEGORY_COLORS,
                hover_data={"churn_pct": ":.2f"},
            )
            fig.update_traces(textinfo="label+percent parent")
        else:
            fig = px.treemap(
                agg, path=["product_category", "product"], values="holdings",
                color="product_category", color_discrete_map=CATEGORY_COLORS,
                hover_data={"churn_pct": ":.2f"},
            )
            fig.update_traces(textinfo="label+value+percent root")
        style_plotly_fig(fig, height=height)
        st.plotly_chart(fig, width="stretch")


def render_chart_bubble(f_hold: pd.DataFrame, f_cust: pd.DataFrame, height: int) -> None:
    with st.container(border=True):
        chart_header("Risk–Value Bubble Matrix", "Penetration vs. churn or balance, sized by holdings.")
        all_segments = sorted(f_cust["segment"].unique().tolist())
        fb1, fb2 = st.columns([1.3, 1.0])
        bub_segs = fb1.multiselect("Segment", options=all_segments, default=[], placeholder="All Segments", key="ov_bub_segs", label_visibility="collapsed")
        bub_y = fb2.selectbox("Y-Axis", ["Holder Churn Rate (%)", "Avg Customer Balance (₹)"], key="ov_bub_y", label_visibility="collapsed")

        sub_c = filter_subset(f_cust, segments=bub_segs)
        sub_h = filter_subset(f_hold, segments=bub_segs)
        if sub_c.empty or sub_h.empty:
            st.info("No data matches local segment filter.")
            return
        denom = max(len(sub_c), 1)
        bub_df = sub_h.groupby(["product", "product_category"], as_index=False).agg(
            holdings=("holding_id", "count"),
            customers=("customer_id", "nunique"),
            churn_pct=("is_churned", lambda s: s.mean() * 100),
            avg_bal=("total_balance_inr", "mean"),
        )
        bub_df["penetration_pct"] = bub_df["customers"] / denom * 100
        y_col = "churn_pct" if bub_y.startswith("Holder") else "avg_bal"

        fig_bub = px.scatter(
            bub_df, x="penetration_pct", y=y_col, size="holdings",
            color="product_category", text="product", size_max=40,
            color_discrete_map=CATEGORY_COLORS,
            labels={"penetration_pct": "Penetration (%)", "churn_pct": "Churn (%)", "avg_bal": "Avg Balance (₹)", "product_category": "Category"},
        )
        fig_bub.update_traces(textposition="top center")
        fig_bub.add_vline(x=bub_df["penetration_pct"].mean(), line_dash="dot", line_color="rgba(100,116,139,0.55)")
        fig_bub.add_hline(y=bub_df[y_col].mean(), line_dash="dot", line_color="rgba(100,116,139,0.55)")
        style_plotly_fig(fig_bub, height=height)
        st.plotly_chart(fig_bub, width="stretch")


def render_chart_timeline(f_hold: pd.DataFrame, height: int) -> None:
    with st.container(border=True):
        chart_header("Adoption Velocity (Area / Multi-Line)", "New openings vs. cumulative growth.")
        all_products = sorted(f_hold["product"].unique().tolist())
        ft1, ft2, ft3, ft4 = st.columns([1.3, 0.85, 1.05, 0.9])
        tr_prods = ft1.multiselect("Products", options=all_products, default=[], placeholder="All Products", key="ov_tr_prods", label_visibility="collapsed")
        tr_gran = ft2.radio("Granularity", ["Monthly", "Quarterly"], horizontal=True, key="ov_tr_gran", label_visibility="collapsed")
        tr_style = ft3.selectbox("Style", ["Stacked Area (New)", "Multi-Line (Cumul.)"], key="ov_tr_style", label_visibility="collapsed")
        years = sorted(f_hold["start_year"].unique().tolist())
        if len(years) >= 2:
            yr_min, yr_max = ft4.select_slider("Years", options=years, value=(years[0], years[-1]), key="ov_tr_years", label_visibility="collapsed")
        else:
            yr_min = yr_max = years[0]

        sub_t = filter_subset(f_hold, products=tr_prods)
        sub_t = sub_t[(sub_t["start_year"] >= yr_min) & (sub_t["start_year"] <= yr_max)]
        if sub_t.empty:
            st.info("No holdings match local timeline filters.")
            return
        t_col = "start_month" if tr_gran == "Monthly" else "start_quarter"
        tdf = sub_t.groupby([t_col, "product"], as_index=False)["holding_id"].count().rename(columns={"holding_id": "new_holdings"}).sort_values(t_col)
        if tr_style.startswith("Stacked"):
            fig_t = px.area(tdf, x=t_col, y="new_holdings", color="product", labels={t_col: "Period", "new_holdings": "New Holdings", "product": "Product"})
        else:
            tdf["cum_holdings"] = tdf.groupby("product")["new_holdings"].cumsum()
            fig_t = px.line(tdf, x=t_col, y="cum_holdings", color="product", labels={t_col: "Period", "cum_holdings": "Cumulative", "product": "Product"})
        style_plotly_fig(fig_t, height=height)
        st.plotly_chart(fig_t, width="stretch")


def render_chart_balance_dist(f_hold: pd.DataFrame, f_cust: pd.DataFrame, height: int) -> None:
    with st.container(border=True):
        chart_header("Balance Spread by Product (Box / Violin)", "Medians, quartiles, and tails.")
        all_incomes = [b for b in INCOME_ORDER if b in f_cust["income_band"].unique()]
        fd1, fd2, fd3 = st.columns([0.95, 1.25, 0.95])
        dist_type = fd1.radio("Type", ["Box Plot", "Violin Plot"], horizontal=True, key="ov_dist_type", label_visibility="collapsed")
        dist_inc = fd2.multiselect("Income", options=all_incomes, default=[], placeholder="All Incomes", key="ov_dist_inc", label_visibility="collapsed")
        dist_scale = fd3.selectbox("Scale", ["Cap at 95th Pct", "Log Scale"], key="ov_dist_scale", label_visibility="collapsed")

        sub_d = filter_subset(f_hold, incomes=dist_inc)
        if sub_d.empty:
            st.info("No holdings match local income filter.")
            return
        plot_d = sub_d[["product", "product_category", "total_balance_inr"]].copy()
        if len(plot_d) > 15_000:
            plot_d = plot_d.sample(15_000, random_state=42)
        if dist_scale == "Cap at 95th Pct":
            cap = float(plot_d["total_balance_inr"].quantile(0.95))
            plot_d = plot_d[plot_d["total_balance_inr"] <= cap]

        if dist_type == "Box Plot":
            fig_d = px.box(plot_d, x="product", y="total_balance_inr", color="product_category", color_discrete_map=CATEGORY_COLORS, points=False, labels={"product": "", "total_balance_inr": "Balance (₹)", "product_category": "Category"})
        else:
            fig_d = px.violin(plot_d, x="product", y="total_balance_inr", color="product_category", color_discrete_map=CATEGORY_COLORS, box=True, points=False, labels={"product": "", "total_balance_inr": "Balance (₹)", "product_category": "Category"})
        if dist_scale == "Log Scale":
            fig_d.update_yaxes(type="log")
        style_plotly_fig(fig_d, height=height)
        st.plotly_chart(fig_d, width="stretch")


def render_chart_heatmap(f_hold: pd.DataFrame, f_cust: pd.DataFrame, height: int) -> None:
    dim_map = {
        "Customer Segment": ("segment", None),
        "Income Band": ("income_band", INCOME_ORDER),
        "Age Band": ("age_band", AGE_ORDER),
        "Gender": ("gender", None),
        "A/B Group": ("ab_group", ["A", "B"]),
    }
    with st.container(border=True):
        chart_header("Demographic Penetration Heatmap", "% of cohort holding each product.")
        fh1, fh2, fh3 = st.columns([1.2, 1.0, 1.0])
        hm_dim_label = fh1.selectbox("Dimension", options=list(dim_map.keys()), key="seg_hm_dim", label_visibility="collapsed")
        hm_status = fh2.selectbox("Status", ["All", "Active Only", "Churned Only"], key="seg_hm_status", label_visibility="collapsed")
        hm_excl_sav = fh3.checkbox("Hide Savings", value=True, key="seg_hm_excl_sav")

        dim_col, dim_order = dim_map[hm_dim_label]
        sub_c = filter_subset(f_cust, churn_status=hm_status)
        sub_h = filter_subset(f_hold, churn_status=hm_status, exclude_savings=hm_excl_sav)
        if sub_c.empty or sub_h.empty:
            st.info("No data matches local heatmap filters.")
            return
        cohort_cnt = sub_c.groupby(dim_col)["customer_id"].nunique().rename("cohort_n")
        seg_prod = sub_h.groupby([dim_col, "product"], as_index=False)["customer_id"].nunique().rename(columns={"customer_id": "holders"}).merge(cohort_cnt, on=dim_col, how="left")
        seg_prod["pen_pct"] = seg_prod["holders"] / seg_prod["cohort_n"] * 100
        piv = seg_prod.pivot(index=dim_col, columns="product", values="pen_pct").fillna(0)
        if dim_order:
            piv = piv.reindex([x for x in dim_order if x in piv.index])

        fig_hm = px.imshow(piv.round(1), text_auto=".1f", aspect="auto", color_continuous_scale="Blues", labels=dict(x="Product", y=hm_dim_label, color="%"))
        style_plotly_fig(fig_hm, height=height)
        st.plotly_chart(fig_hm, width="stretch")


def render_chart_radar(f_hold: pd.DataFrame, f_cust: pd.DataFrame, height: int) -> None:
    with st.container(border=True):
        chart_header("Segment Product Radar Profile", "Overlay product penetration shapes across segments.")
        all_segments = sorted(f_cust["segment"].unique().tolist())
        all_incomes = [b for b in INCOME_ORDER if b in f_cust["income_band"].unique()]
        fr1, fr2, fr3 = st.columns([1.3, 1.1, 0.9])
        default_segs = all_segments[:3] if len(all_segments) >= 3 else all_segments
        rad_segs = fr1.multiselect("Segments", options=all_segments, default=default_segs, key="seg_rad_segs", label_visibility="collapsed")
        rad_inc = fr2.multiselect("Income", options=all_incomes, default=[], placeholder="All Incomes", key="seg_rad_inc", label_visibility="collapsed")
        rad_excl_sav = fr3.checkbox("Hide Savings", value=True, key="seg_rad_excl_sav")

        chosen_segs = rad_segs if rad_segs else all_segments
        sub_rc = filter_subset(f_cust, segments=chosen_segs, incomes=rad_inc)
        sub_rh = filter_subset(f_hold, segments=chosen_segs, incomes=rad_inc, exclude_savings=rad_excl_sav)
        if sub_rc.empty or sub_rh.empty or sub_rh["product"].nunique() < 3:
            st.info("Need at least 3 active product axes for Radar.")
            return
        axes_prods = sorted(sub_rh["product"].unique().tolist())
        seg_totals = sub_rc.groupby("segment")["customer_id"].nunique()
        fig_rad = go.Figure()
        for idx, seg_name in enumerate(chosen_segs):
            if seg_name not in seg_totals.index:
                continue
            denom = seg_totals[seg_name]
            seg_counts = sub_rh[sub_rh["segment"] == seg_name].groupby("product")["customer_id"].nunique().reindex(axes_prods, fill_value=0)
            vals = (seg_counts / denom * 100).tolist()
            fig_rad.add_trace(
                go.Scatterpolar(
                    r=vals + [vals[0]],
                    theta=axes_prods + [axes_prods[0]],
                    fill="toself",
                    opacity=0.62,
                    name=seg_name,
                    line=dict(color=SEGMENT_COLORS[idx % len(SEGMENT_COLORS)], width=2),
                )
            )
        fig_rad.update_layout(polar=dict(radialaxis=dict(visible=True, ticksuffix="%")))
        style_plotly_fig(fig_rad, height=height)
        st.plotly_chart(fig_rad, width="stretch")


def render_chart_geo(f_hold: pd.DataFrame, height: int) -> None:
    with st.container(border=True):
        chart_header("Geographic Distribution (Treemap / City Bubble)", "Regional concentration, balance, and churn.")
        all_products = sorted(f_hold["product"].unique().tolist())
        fg1, fg2, fg3 = st.columns([1.15, 1.15, 0.9])
        geo_mode = fg1.radio("View", ["State → City Treemap", "City Bubble"], horizontal=True, key="seg_geo_mode", label_visibility="collapsed")
        geo_prods = fg2.multiselect("Products", options=all_products, default=[], placeholder="All Products", key="seg_geo_prods", label_visibility="collapsed")
        geo_top_n = fg3.slider("Top Cities", 5, 20, 15, key="seg_geo_topn", label_visibility="collapsed")

        sub_g = filter_subset(f_hold, products=geo_prods)
        if sub_g.empty:
            st.info("No geographic data matches local filter.")
            return
        city_agg = sub_g.groupby(["state", "city"], as_index=False).agg(
            holdings=("holding_id", "count"),
            customers=("customer_id", "nunique"),
            avg_bal=("total_balance_inr", "mean"),
            churn_pct=("is_churned", lambda s: s.mean() * 100),
        ).sort_values("holdings", ascending=False).head(geo_top_n)

        if geo_mode.startswith("State"):
            fig_geo = px.treemap(city_agg, path=["state", "city"], values="holdings", color="churn_pct", color_continuous_scale="RdYlBu_r", hover_data={"customers": True, "avg_bal": ":,.0f"}, labels={"churn_pct": "Churn %"})
            fig_geo.update_traces(textinfo="label+value")
        else:
            fig_geo = px.scatter(city_agg, x="avg_bal", y="churn_pct", size="holdings", color="state", text="city", size_max=36, labels={"avg_bal": "Avg Balance (₹)", "churn_pct": "Churn (%)", "state": "State"})
            fig_geo.update_traces(textposition="top center")
        style_plotly_fig(fig_geo, height=height)
        st.plotly_chart(fig_geo, width="stretch")


def render_chart_dumbbell(f_hold: pd.DataFrame, f_cust: pd.DataFrame, height: int) -> None:
    with st.container(border=True):
        chart_header("Active vs. Churned Gap (Dumbbell Chart)", "Penetration or balance gap between retained & churned.")
        all_incomes = [b for b in INCOME_ORDER if b in f_cust["income_band"].unique()]
        fd1, fd2, fd3 = st.columns([1.0, 1.05, 1.15])
        db_axis = fd1.selectbox("Group", ["Product", "Customer Segment"], key="seg_db_axis", label_visibility="collapsed")
        db_metric = fd2.selectbox("Metric", ["Penetration (%)", "Avg Balance (₹)"], key="seg_db_metric", label_visibility="collapsed")
        db_inc = fd3.multiselect("Income", options=all_incomes, default=[], placeholder="All Incomes", key="seg_db_inc", label_visibility="collapsed")

        sub_dc = filter_subset(f_cust, incomes=db_inc)
        sub_dh = filter_subset(f_hold, incomes=db_inc)
        if sub_dc.empty or sub_dh.empty:
            st.info("No data matches local dumbbell filter.")
            return
        group_col = "product" if db_axis == "Product" else "segment"
        active_c = sub_dc[sub_dc["is_churned"] == 0]
        churn_c = sub_dc[sub_dc["is_churned"] == 1]

        if db_metric == "Penetration (%)":
            n_act, n_chk = max(len(active_c), 1), max(len(churn_c), 1)
            act_s = sub_dh[sub_dh["is_churned"] == 0].groupby(group_col)["customer_id"].nunique() / n_act * 100
            chk_s = sub_dh[sub_dh["is_churned"] == 1].groupby(group_col)["customer_id"].nunique() / n_chk * 100
            unit_lbl = "Penetration (%)"
        else:
            act_s = sub_dh[sub_dh["is_churned"] == 0].groupby(group_col)["total_balance_inr"].mean()
            chk_s = sub_dh[sub_dh["is_churned"] == 1].groupby(group_col)["total_balance_inr"].mean()
            unit_lbl = "Avg Balance (₹)"

        db_df = pd.DataFrame({"Active": act_s, "Churned": chk_s}).dropna().reset_index()
        if db_df.empty:
            st.info("Need both active & churned records for comparison.")
            return
        db_df = db_df.sort_values("Active", ascending=True)
        fig_db = go.Figure()
        for _, r in db_df.iterrows():
            fig_db.add_trace(go.Scatter(x=[r["Churned"], r["Active"]], y=[r[group_col], r[group_col]], mode="lines", line=dict(color="rgba(148,163,184,0.65)", width=3), showlegend=False, hoverinfo="skip"))
        fig_db.add_trace(go.Scatter(x=db_df["Active"], y=db_df[group_col], mode="markers", name="Active", marker=dict(color=PRIMARY_NAVY, size=10)))
        fig_db.add_trace(go.Scatter(x=db_df["Churned"], y=db_df[group_col], mode="markers", name="Churned", marker=dict(color=ACCENT_RED, size=10)))
        fig_db.update_xaxes(title_text=unit_lbl)
        style_plotly_fig(fig_db, height=height)
        st.plotly_chart(fig_db, width="stretch")


def render_chart_scorecard(f_hold: pd.DataFrame, f_cust: pd.DataFrame, height: int) -> None:
    with st.container(border=True):
        chart_header("Product Portfolio Scorecard", "Filterable KPI table by product line.")
        cats = sorted(f_hold["product_category"].unique().tolist())
        segs = sorted(f_cust["segment"].unique().tolist())
        fs1, fs2 = st.columns(2)
        sc_cats = fs1.multiselect("Category", options=cats, default=[], placeholder="All Categories", key="ov_sc_cats", label_visibility="collapsed")
        sc_segs = fs2.multiselect("Segment", options=segs, default=[], placeholder="All Segments", key="ov_sc_segs", label_visibility="collapsed")

        sub_c = filter_subset(f_cust, segments=sc_segs)
        sub_h = filter_subset(f_hold, segments=sc_segs)
        if sc_cats:
            sub_h = sub_h[sub_h["product_category"].isin(sc_cats)]
        if sub_h.empty or sub_c.empty:
            st.info("No records match scorecard filters.")
            return

        denom = max(len(sub_c), 1)
        scorecard = (
            sub_h.groupby(["product", "product_category"], as_index=False)
            .agg(
                Holdings=("holding_id", "count"),
                Unique_Customers=("customer_id", "nunique"),
                Churn_Pct=("is_churned", lambda s: s.mean() * 100),
                Avg_Balance=("total_balance_inr", "mean"),
                Median_Balance=("total_balance_inr", "median"),
                Post_Churn_Flagged=("after_churn", "sum"),
            )
            .sort_values("Holdings", ascending=False)
        )
        scorecard["Penetration_Pct"] = scorecard["Unique_Customers"] / denom * 100
        scorecard = scorecard.rename(columns={
            "product": "Product", "product_category": "Category", "Unique_Customers": "Unique Customers",
            "Penetration_Pct": "Penetration (%)", "Churn_Pct": "Holder Churn (%)",
            "Avg_Balance": "Avg Balance (₹)", "Median_Balance": "Median Balance (₹)",
            "Post_Churn_Flagged": "Post-Churn Flagged",
        })
        st.dataframe(
            scorecard,
            hide_index=True,
            width="stretch",
            height=height,
            column_config={
                "Holdings": st.column_config.NumberColumn(format="%d"),
                "Unique Customers": st.column_config.NumberColumn(format="%d"),
                "Penetration (%)": st.column_config.ProgressColumn(format="%.1f%%", min_value=0, max_value=100),
                "Holder Churn (%)": st.column_config.NumberColumn(format="%.2f%%"),
                "Avg Balance (₹)": st.column_config.NumberColumn(format="₹%,.0f"),
                "Median Balance (₹)": st.column_config.NumberColumn(format="₹%,.0f"),
                "Post-Churn Flagged": st.column_config.NumberColumn(format="%d"),
            },
        )


# ---------------------------------------------------------------------------
# Tab 2 Charts (Cross-Sell, Retention & Data Quality)
# ---------------------------------------------------------------------------
def render_chart_stickiness(f_hold: pd.DataFrame, f_cust: pd.DataFrame, height: int) -> None:
    with st.container(border=True):
        chart_header("Multi-Product Stickiness (Dual-Axis Combo)", "Products held vs. churn rate & balance.")
        all_segments = sorted(f_cust["segment"].unique().tolist())
        all_incomes = [b for b in INCOME_ORDER if b in f_cust["income_band"].unique()]
        fs1, fs2, fs3 = st.columns([1.1, 1.1, 1.0])
        st_segs = fs1.multiselect("Segment", options=all_segments, default=[], placeholder="All Segments", key="cs_st_segs", label_visibility="collapsed")
        st_inc = fs2.multiselect("Income", options=all_incomes, default=[], placeholder="All Incomes", key="cs_st_inc", label_visibility="collapsed")
        st_bar = fs3.selectbox("Secondary", ["Avg Balance (₹)", "Customer Count"], key="cs_st_bar", label_visibility="collapsed")

        sub_sc = filter_subset(f_cust, segments=st_segs, incomes=st_inc)
        sub_sh = filter_subset(f_hold, segments=st_segs, incomes=st_inc)
        prod_cnt = sub_sh.groupby("customer_id")["product"].nunique().rename("n_prod")
        merged = sub_sc.merge(prod_cnt, on="customer_id", how="left")
        merged["n_prod"] = merged["n_prod"].fillna(0).astype(int)
        stick = (
            merged[merged["n_prod"] > 0]
            .groupby("n_prod", as_index=False)
            .agg(customers=("customer_id", "count"), churn_pct=("is_churned", lambda s: s.mean() * 100), avg_bal=("total_balance_inr", "mean"))
            .sort_values("n_prod")
        )
        if stick.empty:
            st.info("No holdings match local stickiness filters.")
            return
        sec_col = "avg_bal" if st_bar.startswith("Avg") else "customers"
        fig_st = go.Figure()
        fig_st.add_trace(go.Bar(x=stick["n_prod"], y=stick[sec_col], name=st_bar, marker_color="rgba(13, 148, 136, 0.30)", yaxis="y2"))
        fig_st.add_trace(go.Scatter(x=stick["n_prod"], y=stick["churn_pct"], name="Churn Rate (%)", mode="lines+markers+text", text=stick["churn_pct"].map(lambda v: f"{v:.1f}%"), textposition="top center", line=dict(color=ACCENT_RED, width=3), marker=dict(size=8)))
        fig_st.update_layout(xaxis_title="Distinct Products Held", yaxis=dict(title="Churn Rate (%)", rangemode="tozero"), yaxis2=dict(title=st_bar, overlaying="y", side="right", showgrid=False))
        style_plotly_fig(fig_st, height=height)
        st.plotly_chart(fig_st, width="stretch")


def render_chart_coholding(f_hold: pd.DataFrame, height: int) -> None:
    with st.container(border=True):
        chart_header("Product Co-Holding Matrix (Heatmap)", "Natural product pairs held by the same customer.")
        all_products = sorted(f_hold["product"].unique().tolist())
        fco1, fco2, fco3 = st.columns([1.15, 0.95, 1.1])
        co_norm = fco1.radio("Metric", ["Shared Customers", "Row Overlap (%)"], horizontal=True, key="cs_co_norm", label_visibility="collapsed")
        co_status = fco2.selectbox("Status", ["All", "Active Only", "Churned Only"], key="cs_co_status", label_visibility="collapsed")
        co_prods = fco3.multiselect("Products", options=[p for p in all_products if p != "Savings Account"], default=[], placeholder="All Non-Savings", key="cs_co_prods", label_visibility="collapsed")

        sub_co = filter_subset(f_hold, products=co_prods, churn_status=co_status, exclude_savings=True)
        if sub_co["product"].nunique() < 2:
            st.info("Need at least 2 non-Savings products for Co-Holding Matrix.")
            return

        ct = pd.crosstab(sub_co["customer_id"], sub_co["product"])
        co_mat = ct.T.dot(ct)
        arr = co_mat.to_numpy(dtype=float, copy=True)
        if co_norm == "Row Overlap (%)":
            diag = np.diag(arr).copy()
            arr = np.divide(arr, diag[:, None], out=np.zeros_like(arr), where=diag[:, None] != 0) * 100.0
            np.fill_diagonal(arr, 0.0)
            co_disp = pd.DataFrame(arr.round(1), index=co_mat.index, columns=co_mat.columns)
            fmt, lbl = ".1f", "Overlap %"
        else:
            np.fill_diagonal(arr, 0.0)
            co_disp = pd.DataFrame(arr.astype(int), index=co_mat.index, columns=co_mat.columns)
            fmt, lbl = True, "Shared Customers"

        fig_co = px.imshow(co_disp, text_auto=fmt, aspect="auto", color_continuous_scale="YlGnBu", labels=dict(x="Also Holds", y="Base Product", color=lbl))
        style_plotly_fig(fig_co, height=height)
        st.plotly_chart(fig_co, width="stretch")


def render_chart_bundles(f_hold: pd.DataFrame, f_cust: pd.DataFrame, height: int) -> None:
    with st.container(border=True):
        chart_header("Top Product Bundles (Lollipop Chart)", "Common exact combinations & churn rates.")
        all_segments = sorted(f_cust["segment"].unique().tolist())
        fbu1, fbu2, fbu3 = st.columns([1.2, 0.9, 1.0])
        bun_segs = fbu1.multiselect("Segment", options=all_segments, default=[], placeholder="All Segments", key="cs_bun_segs", label_visibility="collapsed")
        bun_min = fbu2.selectbox("Min Size", [2, 3, 1], format_func=lambda n: f"{n}+ Prods", key="cs_bun_min", label_visibility="collapsed")
        bun_top = fbu3.slider("Top N", 5, 15, 10, key="cs_bun_top", label_visibility="collapsed")

        sub_bh = filter_subset(f_hold, segments=bun_segs, exclude_savings=True)
        if sub_bh.empty:
            st.info("No non-Savings holdings match local bundle filters.")
            return
        cust_bundles = sub_bh.sort_values("product").groupby("customer_id").agg(
            bundle=("product", lambda s: " + ".join(dict.fromkeys(s))),
            size=("product", "nunique"),
            is_churned=("is_churned", "first"),
        )
        cust_bundles = cust_bundles[cust_bundles["size"] >= bun_min]
        if cust_bundles.empty:
            st.info(f"No customers hold {bun_min}+ non-Savings products.")
            return
        bun_agg = cust_bundles.groupby("bundle", as_index=False).agg(customers=("is_churned", "count"), churn_pct=("is_churned", lambda s: s.mean() * 100)).sort_values("customers", ascending=False).head(bun_top).sort_values("customers", ascending=True)

        fig_lol = go.Figure()
        for _, r in bun_agg.iterrows():
            fig_lol.add_trace(go.Scatter(x=[0, r["customers"]], y=[r["bundle"], r["bundle"]], mode="lines", line=dict(color="rgba(0, 76, 143, 0.35)", width=3), showlegend=False, hoverinfo="skip"))
        fig_lol.add_trace(
            go.Scatter(
                x=bun_agg["customers"], y=bun_agg["bundle"], mode="markers+text",
                text=bun_agg.apply(lambda r: f"{int(r['customers']):,} ({r['churn_pct']:.1f}%)", axis=1),
                textposition="middle right",
                marker=dict(size=10, color=bun_agg["churn_pct"], colorscale="RdYlGn_r", showscale=True, colorbar=dict(title="Churn %")),
                showlegend=False,
            )
        )
        fig_lol.update_xaxes(title_text="Customers", range=[0, max(bun_agg["customers"].max() * 1.45, 1)])
        style_plotly_fig(fig_lol, height=height)
        st.plotly_chart(fig_lol, width="stretch")


def render_chart_prospects(f_hold: pd.DataFrame, f_cust: pd.DataFrame, height: int) -> None:
    with st.container(border=True):
        chart_header("Cross-Sell Prospect Pool (Treemap / Bubble)", "Active customers without the target product.")
        all_products = sorted(f_hold["product"].unique().tolist())
        candidates = [p for p in all_products if p != "Savings Account"] or all_products
        fo1, fo2, fo3 = st.columns([1.2, 0.95, 1.0])
        target_prod = fo1.selectbox("Target", options=candidates, key="cs_opp_target", label_visibility="collapsed")
        opp_style = fo2.radio("Chart", ["Treemap", "Bubble"], horizontal=True, key="cs_opp_style", label_visibility="collapsed")
        min_bal_lakh = fo3.slider("Min ₹L", 0.0, 10.0, 1.0, 0.5, key="cs_opp_bal", label_visibility="collapsed")

        holders = set(f_hold.loc[f_hold["product"] == target_prod, "customer_id"].unique())
        prospects = f_cust[(f_cust["is_churned"] == 0) & (~f_cust["customer_id"].isin(holders)) & (f_cust["total_balance_inr"] >= min_bal_lakh * 100_000)]
        if prospects.empty:
            st.info("No active prospects match this balance threshold.")
            return
        pros_agg = prospects.groupby(["segment", "income_band"], as_index=False).agg(
            prospects=("customer_id", "count"),
            avg_balance=("total_balance_inr", "mean"),
            total_pool=("total_balance_inr", "sum"),
        )
        if opp_style == "Treemap":
            fig_opp = px.treemap(pros_agg, path=["segment", "income_band"], values="prospects", color="avg_balance", color_continuous_scale="Teal", hover_data={"total_pool": ":,.0f"}, labels={"avg_balance": "Avg Bal (₹)"})
            fig_opp.update_traces(textinfo="label+value")
        else:
            fig_opp = px.scatter(pros_agg, x="avg_balance", y="prospects", size="total_pool", color="segment", text="income_band", size_max=36, labels={"avg_balance": "Avg Balance (₹)", "prospects": "Prospects", "segment": "Segment"})
            fig_opp.update_traces(textposition="top center")
        style_plotly_fig(fig_opp, height=height)
        st.plotly_chart(fig_opp, width="stretch")


def render_chart_funnel(raw_holdings: pd.DataFrame, customers: pd.DataFrame, height: int) -> None:
    with st.container(border=True):
        chart_header("SQL Cleaning Pipeline (Funnel Chart)", "Impact of sql/04_holdings.sql rules.")
        fun_segs = st.multiselect("Segment", options=sorted(customers["segment"].unique().tolist()), default=[], placeholder="All Segments", key="dq_fun_segs", label_visibility="collapsed")
        sub_raw = filter_subset(raw_holdings, segments=fun_segs)
        if sub_raw.empty:
            st.info("No records match local funnel filter.")
            return
        s1 = len(sub_raw)
        sub_no_loan = sub_raw[~sub_raw["is_loan_product"]]
        s2 = len(sub_no_loan)
        s3 = int((~sub_no_loan["after_churn"]).sum())
        funnel_df = pd.DataFrame({"Stage": ["1. Raw `products`", "2. Excl. Loan Rows", "3. Excl. Post-Churn"], "Holdings": [s1, s2, s3]})
        fig_fun = go.Figure(go.Funnel(y=funnel_df["Stage"], x=funnel_df["Holdings"], textinfo="value+percent initial", marker=dict(color=[ACCENT_RED, SECONDARY_BLUE, TEAL])))
        style_plotly_fig(fig_fun, height=height)
        st.plotly_chart(fig_fun, width="stretch")


def render_chart_defects(raw_holdings: pd.DataFrame, height: int) -> None:
    with st.container(border=True):
        chart_header("Post-Churn Defect Trend (Line / Matrix)", "Active holdings started after churn_date.")
        fdq1, fdq2 = st.columns([1.3, 1.0])
        dq_view = fdq1.radio("View", ["Monthly Spike Line", "Product × Segment Heatmap"], horizontal=True, key="dq_def_view", label_visibility="collapsed")
        dq_incl_loans = fdq2.checkbox("Include Loan Rows", value=True, key="dq_def_loans")

        def_df = raw_holdings[raw_holdings["after_churn"]].copy()
        if not dq_incl_loans:
            def_df = def_df[~def_df["is_loan_product"]]
        if def_df.empty:
            st.info("No post-churn anomalies under current filter.")
            return
        if dq_view.startswith("Monthly"):
            m_def = def_df.groupby(["start_month", "product_category"], as_index=False)["holding_id"].count().rename(columns={"holding_id": "flagged_rows"})
            fig_def = px.line(m_def, x="start_month", y="flagged_rows", color="product_category", markers=True, color_discrete_map=CATEGORY_COLORS, labels={"start_month": "Month", "flagged_rows": "Post-Churn Rows", "product_category": "Category"})
        else:
            hm_def = pd.crosstab(def_df["segment"], def_df["product"])
            fig_def = px.imshow(hm_def, text_auto=True, aspect="auto", color_continuous_scale="Reds", labels=dict(x="Product", y="Segment", color="Flagged"))
        style_plotly_fig(fig_def, height=height)
        st.plotly_chart(fig_def, width="stretch")


def render_chart_loan_reconciliation(raw_holdings: pd.DataFrame, loans_raw: pd.DataFrame, height: int) -> None:
    with st.container(border=True):
        chart_header("Loan Table Reconciliation (Slope Chart)", "Compare `products` loan rows vs. `loans` table.")
        prod_loans = raw_holdings[raw_holdings["is_loan_product"]].groupby("product", as_index=False)["holding_id"].count().rename(columns={"product": "loan_type", "holding_id": "products_table"})
        loans_tbl = loans_raw.groupby("loan_type", as_index=False)["customer_id"].count().rename(columns={"customer_id": "loans_table"})
        loan_cmp = prod_loans.merge(loans_tbl, on="loan_type", how="outer").fillna(0)

        selected_ltypes = st.multiselect("Loan Types", options=sorted(loan_cmp["loan_type"].unique().tolist()), default=[], placeholder="All Loan Types", key="dq_ltypes", label_visibility="collapsed")
        if selected_ltypes:
            loan_cmp = loan_cmp[loan_cmp["loan_type"].isin(selected_ltypes)]
        if loan_cmp.empty:
            st.info("Select at least one loan type.")
            return
        fig_sl = go.Figure()
        for _, r in loan_cmp.iterrows():
            fig_sl.add_trace(
                go.Scatter(
                    x=["`products` Table", "`loans` Table"], y=[r["products_table"], r["loans_table"]],
                    mode="lines+markers+text", name=r["loan_type"],
                    text=[f"{int(r['products_table']):,}", f"{int(r['loans_table']):,}"],
                    textposition="top center", line=dict(width=3), marker=dict(size=10),
                )
            )
        fig_sl.update_yaxes(title_text="Row Count", rangemode="tozero")
        style_plotly_fig(fig_sl, height=height)
        st.plotly_chart(fig_sl, width="stretch")


def render_chart_explorer(f_hold: pd.DataFrame, height: int) -> None:
    with st.container(border=True):
        chart_header("Holdings Record Explorer", "Search, filter, and download holding records.")
        fe1, fe2, fe3, fe4 = st.columns([1.2, 1.1, 0.9, 0.9])
        search_cust = fe1.text_input("Search", placeholder="Customer ID or City", key="dq_search", label_visibility="collapsed")
        exp_prods = fe2.multiselect("Products", options=sorted(f_hold["product"].unique().tolist()), default=[], placeholder="All Products", key="dq_exp_prods", label_visibility="collapsed")
        exp_only_post = fe3.checkbox("Post-Churn Only", value=False, key="dq_exp_post")

        exp_df = filter_subset(f_hold, products=exp_prods)
        if exp_only_post:
            exp_df = exp_df[exp_df["after_churn"]]
        if search_cust.strip():
            q = search_cust.strip()
            if q.isdigit():
                exp_df = exp_df[exp_df["customer_id"] == int(q)]
            else:
                exp_df = exp_df[exp_df["city"].str.contains(q, case=False, na=False) | exp_df["state"].str.contains(q, case=False, na=False)]

        display_df = exp_df[["holding_id", "customer_id", "product", "start_date", "segment", "income_band", "city", "total_balance_inr", "is_churned", "after_churn"]].copy()
        display_df["start_date"] = display_df["start_date"].dt.strftime("%Y-%m-%d")

        fe4.download_button(
            label="⬇️ CSV (10k)",
            data=display_df.head(10_000).to_csv(index=False).encode("utf-8"),
            file_name="hdfc_products_filtered.csv",
            mime="text/csv",
            key="dq_download",
            width="stretch",
        )
        st.dataframe(
            display_df.head(500),
            hide_index=True,
            width="stretch",
            height=height,
            column_config={
                "total_balance_inr": st.column_config.NumberColumn("Balance (₹)", format="₹%,.0f"),
                "is_churned": st.column_config.CheckboxColumn("Churned"),
                "after_churn": st.column_config.CheckboxColumn("Post-Churn"),
            },
        )


# ---------------------------------------------------------------------------
# Tab View Switchers (Zero-Scroll Single-Row Rendering)
# ---------------------------------------------------------------------------
def render_tab1(f_hold: pd.DataFrame, f_cust: pd.DataFrame, base_height: int) -> None:
    """Tab 1: Portfolio & Segment Analytics — single viewport row at a time."""
    ctrl_l, ctrl_r = st.columns([3.3, 1.1])
    layout_mode = ctrl_r.segmented_control(
        "Layout",
        options=["2-Chart Split", "1-Chart Focus"],
        default="2-Chart Split",
        key="t1_layout",
        label_visibility="collapsed",
    ) or "2-Chart Split"

    if layout_mode == "2-Chart Split":
        views = [
            "Mix & Risk Bubble",
            "Trends & Balance Spread",
            "Heatmap & Radar",
            "Geo & Churn Gap",
            "Portfolio Scorecard",
        ]
        chosen = ctrl_l.segmented_control(
            "View", options=views, default=views[0], key="t1_pair_view", label_visibility="collapsed"
        ) or views[0]

        if chosen == "Mix & Risk Bubble":
            c1, c2 = st.columns(2)
            with c1:
                render_chart_hierarchy(f_hold, base_height)
            with c2:
                render_chart_bubble(f_hold, f_cust, base_height)
        elif chosen == "Trends & Balance Spread":
            c1, c2 = st.columns(2)
            with c1:
                render_chart_timeline(f_hold, base_height)
            with c2:
                render_chart_balance_dist(f_hold, f_cust, base_height)
        elif chosen == "Heatmap & Radar":
            c1, c2 = st.columns(2)
            with c1:
                render_chart_heatmap(f_hold, f_cust, base_height)
            with c2:
                render_chart_radar(f_hold, f_cust, base_height)
        elif chosen == "Geo & Churn Gap":
            c1, c2 = st.columns(2)
            with c1:
                render_chart_geo(f_hold, base_height)
            with c2:
                render_chart_dumbbell(f_hold, f_cust, base_height)
        else:
            render_chart_scorecard(f_hold, f_cust, base_height + 40)
    else:
        single_views = [
            "1. Hierarchy",
            "2. Risk Bubble",
            "3. Adoption Trend",
            "4. Balance Spread",
            "5. Heatmap",
            "6. Radar",
            "7. Geo Map",
            "8. Churn Gap",
            "9. Scorecard",
        ]
        chosen = ctrl_l.segmented_control(
            "Chart", options=single_views, default=single_views[0], key="t1_single_view", label_visibility="collapsed"
        ) or single_views[0]
        full_h = base_height + 70
        if chosen == "1. Hierarchy":
            render_chart_hierarchy(f_hold, full_h)
        elif chosen == "2. Risk Bubble":
            render_chart_bubble(f_hold, f_cust, full_h)
        elif chosen == "3. Adoption Trend":
            render_chart_timeline(f_hold, full_h)
        elif chosen == "4. Balance Spread":
            render_chart_balance_dist(f_hold, f_cust, full_h)
        elif chosen == "5. Heatmap":
            render_chart_heatmap(f_hold, f_cust, full_h)
        elif chosen == "6. Radar":
            render_chart_radar(f_hold, f_cust, full_h)
        elif chosen == "7. Geo Map":
            render_chart_geo(f_hold, full_h)
        elif chosen == "8. Churn Gap":
            render_chart_dumbbell(f_hold, f_cust, full_h)
        else:
            render_chart_scorecard(f_hold, f_cust, full_h)


def render_tab2(
    raw_holdings: pd.DataFrame,
    f_hold: pd.DataFrame,
    f_cust: pd.DataFrame,
    customers: pd.DataFrame,
    loans_raw: pd.DataFrame,
    base_height: int,
) -> None:
    """Tab 2: Cross-Sell, Retention & Data Quality — single viewport row at a time."""
    ctrl_l, ctrl_r = st.columns([3.3, 1.1])
    layout_mode = ctrl_r.segmented_control(
        "Layout",
        options=["2-Chart Split", "1-Chart Focus"],
        default="2-Chart Split",
        key="t2_layout",
        label_visibility="collapsed",
    ) or "2-Chart Split"

    if layout_mode == "2-Chart Split":
        views = [
            "Stickiness & Co-Holding",
            "Bundles & Prospects",
            "Hygiene Funnel & Defects",
            "Loan Audit & Explorer",
        ]
        chosen = ctrl_l.segmented_control(
            "View", options=views, default=views[0], key="t2_pair_view", label_visibility="collapsed"
        ) or views[0]

        if chosen == "Stickiness & Co-Holding":
            c1, c2 = st.columns(2)
            with c1:
                render_chart_stickiness(f_hold, f_cust, base_height)
            with c2:
                render_chart_coholding(f_hold, base_height)
        elif chosen == "Bundles & Prospects":
            c1, c2 = st.columns(2)
            with c1:
                render_chart_bundles(f_hold, f_cust, base_height)
            with c2:
                render_chart_prospects(f_hold, f_cust, base_height)
        elif chosen == "Hygiene Funnel & Defects":
            c1, c2 = st.columns(2)
            with c1:
                render_chart_funnel(raw_holdings, customers, base_height)
            with c2:
                render_chart_defects(raw_holdings, base_height)
        else:
            c1, c2 = st.columns([1.0, 1.25])
            with c1:
                render_chart_loan_reconciliation(raw_holdings, loans_raw, base_height)
            with c2:
                render_chart_explorer(f_hold, base_height)
    else:
        single_views = [
            "1. Stickiness",
            "2. Co-Holding",
            "3. Bundles",
            "4. Prospect Pool",
            "5. Hygiene Funnel",
            "6. Defect Trend",
            "7. Loan Audit",
            "8. Explorer",
        ]
        chosen = ctrl_l.segmented_control(
            "Chart", options=single_views, default=single_views[0], key="t2_single_view", label_visibility="collapsed"
        ) or single_views[0]
        full_h = base_height + 70
        if chosen == "1. Stickiness":
            render_chart_stickiness(f_hold, f_cust, full_h)
        elif chosen == "2. Co-Holding":
            render_chart_coholding(f_hold, full_h)
        elif chosen == "3. Bundles":
            render_chart_bundles(f_hold, f_cust, full_h)
        elif chosen == "4. Prospect Pool":
            render_chart_prospects(f_hold, f_cust, full_h)
        elif chosen == "5. Hygiene Funnel":
            render_chart_funnel(raw_holdings, customers, full_h)
        elif chosen == "6. Defect Trend":
            render_chart_defects(raw_holdings, full_h)
        elif chosen == "7. Loan Audit":
            render_chart_loan_reconciliation(raw_holdings, loans_raw, full_h)
        else:
            render_chart_explorer(f_hold, full_h)


# ---------------------------------------------------------------------------
# Main App
# ---------------------------------------------------------------------------
def main() -> None:
    inject_custom_css()

    try:
        holdings, customers, loans_raw, source_label = load_data()
    except FileNotFoundError as exc:
        st.error(str(exc))
        st.stop()

    cfg = render_sidebar(holdings, customers)
    f_hold, f_cust = apply_global_filters(holdings, customers, cfg)

    hygiene_summary = (
        f"{cfg['hygiene_mode']}"
        + (" • Post-churn excluded" if cfg["exclude_after_churn"] else " • Post-churn included")
        + f" • {source_label}"
    )

    st.markdown(
        f"""
        <div class="hero-bar">
            <div class="hero-title">🏦 HDFC Retail Banking — Products Analytics Dashboard</div>
            <span class="hygiene-badge">{hygiene_summary}</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if f_cust.empty or f_hold.empty:
        st.warning("No holdings match the active global sidebar filters.")
        st.button("🔄 Reset Global Filters", on_click=reset_sidebar_filters)
        st.stop()

    render_kpi_strip(f_hold, f_cust, customers)

    tab1, tab2 = st.tabs(
        [
            "📊 Portfolio & Segment Analytics",
            "🔗 Cross-Sell, Retention & Data Quality",
        ]
    )

    with tab1:
        render_tab1(f_hold, f_cust, cfg["chart_height"])

    with tab2:
        render_tab2(holdings, f_hold, f_cust, customers, loans_raw, cfg["chart_height"])


if __name__ == "__main__":
    main()
