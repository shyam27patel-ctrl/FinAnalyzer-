
import streamlit as st
import pandas as pd
import re

from sec_data import (
    get_company_tickers,
    get_latest_10k,
    get_company_facts
)

from financial_analysis import (
    build_balance_sheet,
    build_income_statement,
    validate_balance_sheet
)


# ==================================================
# PAGE SETTINGS
# ==================================================

st.set_page_config(
    page_title="FinAnalyzer | Sherlock Loans",
    page_icon="sherlock_loans_logo.png",
    layout="wide"
)

if "show_dashboard" not in st.session_state:
    st.session_state.show_dashboard = False

if "selected_company" not in st.session_state:
    st.session_state.selected_company = None

if "generate_dashboard" not in st.session_state:
    st.session_state.generate_dashboard = False


# ==================================================
# WEBSITE DESIGN
# ==================================================

st.markdown("""
<style>
.stApp {
    background-color: #071d30;
    color: #ffffff;
}

.block-container {
    max-width: 1450px;
    padding-top: 1.5rem;
    padding-bottom: 2rem;
}

h1, h2, h3, h4 {
    color: #ffffff;
}

p, label, .stCaption {
    color: #e4edf5;
}

hr {
    border-color: #426482;
}

.hero-eyebrow {
    color: #70c5f5;
    font-size: 15px;
    font-weight: 700;
    letter-spacing: 3px;
    margin-bottom: 18px;
}

.hero-title {
    color: #ffffff;
    font-size: clamp(30px, 3.5vw, 48px);
    font-weight: 800;
    line-height: 1.15;
    margin-bottom: 22px;
}

.hero-blue {
    color: #70c5f5;
}

.hero-description {
    color: #e4edf5;
    font-size: 19px;
    line-height: 1.5;
}

.feature-card {
    background: #102f4b;
    border: 1px solid #426482;
    border-radius: 15px;
    padding: 24px;
    min-height: 160px;
    height: 100%;
}

.feature-card h3 {
    color: #ffffff;
    font-size: 21px;
    margin-bottom: 12px;
}

.feature-card p {
    color: #e4edf5;
    font-size: 15px;
    line-height: 1.5;
}

.brand-name {
    color: #ffffff;
    font-size: 38px;
    font-weight: 800;
    margin-top: 8px;
}

.brand-blue {
    color: #70c5f5;
}

.brand-tagline {
    color: #d5e2ed;
    font-size: 13px;
    letter-spacing: 3px;
    text-align: right;
    padding-top: 18px;
}

div.stButton > button {
    background-color: #147ac4;
    color: white;
    border: 1px solid #70c5f5;
    border-radius: 12px;
    min-height: 48px;
    font-weight: bold;
}

div.stButton > button:hover {
    background-color: #2196e0;
    color: white;
    border-color: #ffffff;
}

div[data-testid="stTextInput"] input {
    border-radius: 10px;
}

div[data-testid="stMetric"] {
    background-color: #102f4b;
    padding: 15px;
    border-radius: 12px;
}

div[data-testid="stDataFrame"] {
    background-color: white;
    border-radius: 8px;
}

/* Dashboard tab styling */

.stTabs [data-baseweb="tab-list"] {
    gap: 12px;
    border-bottom: 1px solid #426482;
}

.stTabs [data-baseweb="tab"] {
    background-color: #102f4b;
    color: #e4edf5;
    border-radius: 10px 10px 0 0;
    padding: 14px 24px;
    font-weight: 700;
}

.stTabs [aria-selected="true"] {
    background-color: #147ac4;
    color: white;
}

</style>
""", unsafe_allow_html=True)


# ==================================================
# LOAD COMPANY DATA
# ==================================================

@st.cache_data(ttl=86400)
def load_companies():

    raw_companies = get_company_tickers()

    if isinstance(raw_companies, dict):
        companies_df = pd.DataFrame(
            list(raw_companies.values())
        )

    elif isinstance(raw_companies, pd.DataFrame):
        companies_df = raw_companies.copy()

    else:
        companies_df = pd.DataFrame(raw_companies)

    return companies_df


try:
    companies_df = load_companies()

except Exception as e:
    st.error(f"Unable to load company data: {e}")
    st.stop()


# ==================================================
# PREPARE COMPANY DATA
# ==================================================

column_mapping = {
    "symbol": "ticker",
    "name": "title",
    "cik": "cik_str"
}

for old_name, new_name in column_mapping.items():

    if new_name not in companies_df.columns and old_name in companies_df.columns:

        companies_df = companies_df.rename(
            columns={old_name: new_name}
        )

required_columns = [
    "ticker",
    "title",
    "cik_str"
]

missing_columns = [
    column for column in required_columns
    if column not in companies_df.columns
]

if missing_columns:
    st.error(
        f"Company data is missing columns: {missing_columns}"
    )
    st.stop()

companies_df["ticker"] = companies_df["ticker"].astype(str)
companies_df["title"] = companies_df["title"].astype(str)


# ==================================================
# HOMEPAGE
# ==================================================

if not st.session_state.show_dashboard:

    # HEADER AND LOGO

    logo_col, name_col, tagline_col = st.columns(
        [0.8, 3, 2]
    )

    with logo_col:
        st.image(
            "sherlock_loans_logo.png",
            width=95
        )

    with name_col:
        st.markdown("""
        <div class="brand-name">
            Fin<span class="brand-blue">Analyzer</span>
        </div>
        """, unsafe_allow_html=True)

    with tagline_col:
        st.markdown("""
        <div class="brand-tagline">
            FINANCIAL ANALYSIS PLATFORM
        </div>
        """, unsafe_allow_html=True)

    st.markdown(
        "<hr>",
        unsafe_allow_html=True
    )

    # MAIN HERO SECTION

    hero_text, hero_image = st.columns(
        [1.15, 1],
        gap="large"
    )

    with hero_text:

        st.markdown("""
        <div class="hero-eyebrow">
            YOUR FINANCIAL ANALYSIS TOOL
        </div>

        <div class="hero-title">
            Understand the numbers.<br>
            <span class="hero-blue">
                Analyse the business.
            </span>
        </div>

        <div class="hero-description">
            Explore company financial statements and calculate
            key financial ratios using information from official
            SEC filings.
        </div>
        """, unsafe_allow_html=True)

    with hero_image:

        st.image(
            "sherlock_loans_hero.png",
            use_container_width=True
        )

    st.markdown("---")

    # COMPANY SEARCH

    st.markdown("## Start analysing a company")

    st.caption(
        "Search by company name or ticker symbol to get started."
    )

    search_term = st.text_input(
        "Company search",
        placeholder="Search for a company (e.g. Apple or AAPL)",
        label_visibility="collapsed"
    )

    selected_company = None

    if search_term:

        search_upper = search_term.upper().strip()

        exact_match = companies_df[
            companies_df["ticker"].str.upper() == search_upper
        ]

        if not exact_match.empty:

            selected_company = exact_match.iloc[0].to_dict()

        else:

            matching_companies = companies_df[
                companies_df["title"].str.contains(
                    search_term,
                    case=False,
                    na=False,
                    regex=False
                )
            ].head(50)

            if not matching_companies.empty:

                company_options = {
                    f"{row['title']} ({row['ticker']})": row.to_dict()
                    for _, row in matching_companies.iterrows()
                }

                selected_label = st.selectbox(
                    "Choose the company you want to analyse",
                    options=list(company_options.keys())
                )

                selected_company = company_options[selected_label]

            else:
                st.warning("No matching company found.")

    if selected_company:

        st.success(
            f"Selected: {selected_company['title']} "
            f"({selected_company['ticker']})"
        )

        if st.button(
            "Analyse Company →",
            type="primary",
            use_container_width=True
        ):

            st.session_state.selected_company = selected_company
            st.session_state.show_dashboard = True
            st.session_state.generate_dashboard = True
            st.rerun()

    else:

        st.info(
            "Enter a company name or ticker symbol to get started."
        )

    st.markdown("---")

    # FEATURES

    st.markdown("## What you can analyse")

    feature1, feature2, feature3 = st.columns(3)

    with feature1:
        st.markdown("""
        <div class="feature-card">
            <h3>▤ Financial Statements</h3>
            <p>
                Explore company balance sheets and income
                statements to understand financial position
                and performance.
            </p>
        </div>
        """, unsafe_allow_html=True)

    with feature2:
        st.markdown("""
        <div class="feature-card">
            <h3>▥ Financial Ratios</h3>
            <p>
                Calculate 12 key financial ratios across
                liquidity, profitability, efficiency and solvency.
            </p>
        </div>
        """, unsafe_allow_html=True)

    with feature3:
        st.markdown("""
        <div class="feature-card">
            <h3>▥ SEC Filings</h3>
            <p>
                Use official company financial information
                sourced from SEC EDGAR filings.
            </p>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("---")

    footer_col1, footer_col2 = st.columns([1, 3])

    with footer_col1:
        st.image(
            "sherlock_loans_logo.png",
            width=65
        )

    with footer_col2:
        st.caption(
            "FinAnalyzer | Financial statement analysis powered by SEC data"
        )

    st.stop()


# ==================================================
# DASHBOARD PAGE HEADER
# ==================================================

selected_company = st.session_state.selected_company

if selected_company is None:

    st.session_state.show_dashboard = False
    st.rerun()

header_col1, header_col2 = st.columns([5, 1])

with header_col1:

    logo_col, title_col = st.columns([0.7, 5])

    with logo_col:
        st.image(
            "sherlock_loans_logo.png",
            width=65
        )

    with title_col:
        st.title("FinAnalyzer")
        st.caption("Financial Statement Analysis Dashboard")

with header_col2:

    if st.button("← Back to Home", use_container_width=True):

        st.session_state.show_dashboard = False
        st.session_state.selected_company = None
        st.session_state.generate_dashboard = False
        st.rerun()

st.divider()


# ==================================================
# FORMATTING FUNCTIONS
# ==================================================

def format_value(value, unit):

    if pd.isna(value):
        return "N/A"

    try:
        value = float(value)

    except (ValueError, TypeError):
        return str(value)

    if unit == "USD":
        return f"${value / 1_000_000_000:,.3f} bn"

    elif unit == "shares":
        return f"{value:,.0f}"

    elif unit in ["USD/shares", "USD per share"]:
        return f"${value:,.2f}"

    else:
        return f"{value:,.2f}"


def bold_totals(row):

    item = str(
        row["Financial Statement Item"]
    ).lower().strip()

    important_items = [

        "total assets",
        "total current assets",
        "total noncurrent assets",
        "total non-current assets",
        "total liabilities",
        "total current liabilities",
        "total noncurrent liabilities",
        "total non-current liabilities",
        "total stockholders' equity",
        "total stockholders’ equity",
        "total shareholders' equity",
        "total liabilities and stockholders' equity",
        "total liabilities and stockholders’ equity",
        "total liabilities and shareholders' equity",
        "total liabilities and shareholders’ equity",

        "gross profit",
        "total operating expenses",
        "operating income",
        "income before tax",
        "net income"
    ]

    if item in important_items:
        return ["font-weight: bold"] * len(row)

    return [""] * len(row)


# ==================================================
# DISPLAY FINANCIAL STATEMENT SECTION
# ==================================================

def display_section(title, data):

    if data.empty:
        return

    st.markdown(f"#### {title}")

    display = data.copy()

    display["Reported Value"] = display.apply(
        lambda row: format_value(
            row["Value"],
            row["Unit"]
        ),
        axis=1
    )

    display = display[
        [
            "Financial Statement Item",
            "Reported Value"
        ]
    ]

    styled_display = display.style.apply(
        bold_totals,
        axis=1
    )

    st.dataframe(
        styled_display,
        use_container_width=True,
        hide_index=True,
        column_config={
            "Financial Statement Item": st.column_config.TextColumn(
                label=" ",
                width="large"
            ),
            "Reported Value": st.column_config.TextColumn(
                label=" ",
                width="medium"
            )
        }
    )


# ==================================================
# BALANCE SHEET
# ==================================================

def display_balance_sheet(balance_sheet):

    category_groups = [

        ("Current Assets", ["Current Assets"]),

        ("Non-Current Assets", [
            "Noncurrent Assets",
            "Non-Current Assets"
        ]),

        ("Current Liabilities", ["Current Liabilities"]),

        ("Non-Current Liabilities", [
            "Noncurrent Liabilities",
            "Non-Current Liabilities"
        ]),

        ("Shareholders' Equity", [
            "Equity",
            "Stockholders' Equity"
        ])

    ]

    displayed_categories = []

    for section_title, categories in category_groups:

        section_data = balance_sheet[
            balance_sheet["Category"].isin(categories)
        ].copy()

        if not section_data.empty:

            display_section(
                section_title,
                section_data
            )

            displayed_categories.extend(categories)

    remaining_categories = (
        balance_sheet[
            ~balance_sheet["Category"].isin(displayed_categories)
        ]["Category"]
        .dropna()
        .unique()
    )

    for category in remaining_categories:

        section_data = balance_sheet[
            balance_sheet["Category"] == category
        ].copy()

        display_section(
            str(category),
            section_data
        )


# ==================================================
# INCOME STATEMENT
# ==================================================

def display_income_statement(income_statement):

    sections = [

        ("Revenue", ["Revenue"]),

        ("Cost of Sales", [
            "Cost of Revenue",
            "Cost of Goods and Services Sold"
        ]),

        ("Gross Profit", ["Gross Profit"]),

        ("Operating Expenses", [
            "Research and Development",
            "Selling, General and Administrative",
            "Total Operating Expenses",
            "Operating Expenses"
        ]),

        ("Operating Income", ["Operating Income"]),

        ("Non-Operating Items", [
            "Other Income/(Expense), Net",
            "Non-Operating Income/Expense"
        ]),

        ("Income Before Tax", ["Income Before Tax"]),

        ("Income Tax and Net Income", [
            "Income Tax Expense",
            "Net Income"
        ]),

        ("Earnings Per Share", [
            "Earnings Per Share - Basic",
            "Earnings Per Share - Diluted",
            "EPS Basic",
            "EPS Diluted"
        ])

    ]

    displayed_items = []

    for section_title, labels in sections:

        section_data = income_statement[
            income_statement["Financial Statement Item"].isin(labels)
        ].copy()

        if not section_data.empty:

            display_section(
                section_title,
                section_data
            )

            displayed_items.extend(labels)

    remaining_data = income_statement[
        ~income_statement["Financial Statement Item"].isin(
            displayed_items
        )
    ].copy()

    if not remaining_data.empty:

        display_section(
            "Other Income Statement Items",
            remaining_data
        )


# ==================================================
# RATIO DATA EXTRACTION
# ==================================================

def normalize_text(value):

    return re.sub(
        r"[^a-z0-9]",
        "",
        str(value).lower()
    )


def get_fact_value(data, candidate_tags, candidate_labels=None):

    if candidate_labels is None:
        candidate_labels = []

    if data.empty:
        return None

    if "XBRL Tag" in data.columns:

        for candidate in candidate_tags:

            target = normalize_text(candidate)

            for _, row in data.iterrows():

                actual = normalize_text(row["XBRL Tag"])

                if actual == target or actual.endswith(target):

                    try:
                        return float(row["Value"])
                    except (ValueError, TypeError):
                        pass

    if "Financial Statement Item" in data.columns:

        for candidate in candidate_labels:

            target = normalize_text(candidate)

            for _, row in data.iterrows():

                actual = normalize_text(
                    row["Financial Statement Item"]
                )

                if actual == target:

                    try:
                        return float(row["Value"])
                    except (ValueError, TypeError):
                        pass

    return None


def safe_divide(numerator, denominator):

    if numerator is None or denominator is None:
        return None

    if denominator == 0:
        return None

    return numerator / denominator


# ==================================================
# CALCULATE FINANCIAL RATIOS
# ==================================================

def calculate_ratios(balance_sheet, income_statement):

    current_assets = get_fact_value(
        balance_sheet,
        ["AssetsCurrent"],
        ["Current Assets", "Total Current Assets"]
    )

    current_liabilities = get_fact_value(
        balance_sheet,
        ["LiabilitiesCurrent"],
        ["Current Liabilities", "Total Current Liabilities"]
    )

    cash = get_fact_value(
        balance_sheet,
        ["CashAndCashEquivalentsAtCarryingValue"],
        ["Cash and Cash Equivalents"]
    )

    marketable_securities = get_fact_value(
        balance_sheet,
        [
            "MarketableSecuritiesCurrent",
            "ShortTermInvestments",
            "ShortTermInvestmentsCurrent",
            "AvailableForSaleSecuritiesCurrent"
        ],
        [
            "Current Marketable Securities",
            "Short-Term Investments",
            "Marketable Securities, Current"
        ]
    )

    receivables = get_fact_value(
        balance_sheet,
        [
            "AccountsReceivableNetCurrent",
            "AccountsNotesAndLoansReceivableNetCurrent"
        ],
        [
            "Accounts Receivable",
            "Accounts Receivable, Net, Current"
        ]
    )

    total_assets = get_fact_value(
        balance_sheet,
        ["Assets"],
        ["Total Assets"]
    )

    total_liabilities = get_fact_value(
        balance_sheet,
        ["Liabilities"],
        ["Total Liabilities"]
    )

    equity = get_fact_value(
        balance_sheet,
        ["StockholdersEquity"],
        [
            "Total Stockholders' Equity",
            "Total Stockholders’ Equity",
            "Stockholders' Equity",
            "Shareholders' Equity"
        ]
    )

    inventory = get_fact_value(
        balance_sheet,
        [
            "InventoryNet",
            "InventoriesNet",
            "InventoryFinishedGoodsNetOfReserves"
        ],
        [
            "Inventory",
            "Inventories",
            "Inventory, Net"
        ]
    )

    revenue = get_fact_value(
        income_statement,
        [
            "RevenueFromContractWithCustomerExcludingAssessedTax",
            "SalesRevenueNet",
            "Revenues"
        ],
        ["Revenue", "Total Revenue", "Net Sales"]
    )

    cost_of_revenue = get_fact_value(
        income_statement,
        [
            "CostOfGoodsAndServicesSold",
            "CostOfRevenue",
            "CostOfGoodsSold"
        ],
        ["Cost of Revenue", "Cost of Goods and Services Sold"]
    )

    gross_profit = get_fact_value(
        income_statement,
        ["GrossProfit"],
        ["Gross Profit"]
    )

    operating_income = get_fact_value(
        income_statement,
        ["OperatingIncomeLoss"],
        ["Operating Income"]
    )

    net_income = get_fact_value(
        income_statement,
        ["NetIncomeLoss"],
        ["Net Income"]
    )

    if gross_profit is None and revenue is not None and cost_of_revenue is not None:
        gross_profit = revenue - cost_of_revenue

    quick_assets = None

    if (
        cash is not None
        and marketable_securities is not None
        and receivables is not None
    ):
        quick_assets = (
            cash
            + marketable_securities
            + receivables
        )

    cash_assets = None

    if cash is not None and marketable_securities is not None:
        cash_assets = cash + marketable_securities

    ratios = [

        {
            "Category": "Liquidity",
            "Ratio": "Current Ratio",
            "Value": safe_divide(current_assets, current_liabilities),
            "Format": "x",
            "Formula": "Current Assets ÷ Current Liabilities"
        },

        {
            "Category": "Liquidity",
            "Ratio": "Quick Ratio",
            "Value": safe_divide(quick_assets, current_liabilities),
            "Format": "x",
            "Formula": "(Cash + Securities + Receivables) ÷ Current Liabilities"
        },

        {
            "Category": "Liquidity",
            "Ratio": "Cash Ratio",
            "Value": safe_divide(cash_assets, current_liabilities),
            "Format": "x",
            "Formula": "(Cash + Current Securities) ÷ Current Liabilities"
        },

        {
            "Category": "Profitability",
            "Ratio": "Gross Profit Margin",
            "Value": safe_divide(gross_profit, revenue),
            "Format": "%",
            "Formula": "Gross Profit ÷ Revenue"
        },

        {
            "Category": "Profitability",
            "Ratio": "Operating Profit Margin",
            "Value": safe_divide(operating_income, revenue),
            "Format": "%",
            "Formula": "Operating Income ÷ Revenue"
        },

        {
            "Category": "Profitability",
            "Ratio": "Net Profit Margin",
            "Value": safe_divide(net_income, revenue),
            "Format": "%",
            "Formula": "Net Income ÷ Revenue"
        },

        {
            "Category": "Profitability",
            "Ratio": "Return on Assets (ROA)",
            "Value": safe_divide(net_income, total_assets),
            "Format": "%",
            "Formula": "Net Income ÷ Total Assets"
        },

        {
            "Category": "Profitability",
            "Ratio": "Return on Equity (ROE)",
            "Value": safe_divide(net_income, equity),
            "Format": "%",
            "Formula": "Net Income ÷ Shareholders' Equity"
        },

        {
            "Category": "Efficiency",
            "Ratio": "Total Asset Turnover",
            "Value": safe_divide(revenue, total_assets),
            "Format": "x",
            "Formula": "Revenue ÷ Total Assets"
        },

        {
            "Category": "Efficiency",
            "Ratio": "Inventory Turnover",
            "Value": safe_divide(cost_of_revenue, inventory),
            "Format": "x",
            "Formula": "Cost of Revenue ÷ Inventory"
        },

        {
            "Category": "Solvency",
            "Ratio": "Liabilities-to-Equity",
            "Value": safe_divide(total_liabilities, equity),
            "Format": "x",
            "Formula": "Total Liabilities ÷ Shareholders' Equity"
        },

        {
            "Category": "Solvency",
            "Ratio": "Liabilities-to-Assets",
            "Value": safe_divide(total_liabilities, total_assets),
            "Format": "%",
            "Formula": "Total Liabilities ÷ Total Assets"
        }

    ]

    return pd.DataFrame(ratios)


# ==================================================
# RATIO DASHBOARD DISPLAY
# ==================================================

def display_ratios(balance_sheet, income_statement):

    ratios = calculate_ratios(
        balance_sheet,
        income_statement
    )

    categories = [
        "Liquidity",
        "Profitability",
        "Efficiency",
        "Solvency"
    ]

    for category in categories:

        st.markdown(f"#### {category}")

        category_data = ratios[
            ratios["Category"] == category
        ]

        columns = st.columns(3)

        for index, (_, ratio) in enumerate(
            category_data.iterrows()
        ):

            with columns[index % 3]:

                value = ratio["Value"]

                if pd.isna(value):
                    display_value = "Unavailable"

                elif ratio["Format"] == "%":
                    display_value = f"{value * 100:.2f}%"

                else:
                    display_value = f"{value:.2f}x"

                st.metric(
                    label=ratio["Ratio"],
                    value=display_value
                )

                st.caption(
                    f"Formula: {ratio['Formula']}"
                )


# ==================================================
# MAIN FINANCIAL DASHBOARD
# ==================================================

st.markdown(
    f"## {selected_company['title']}"
)

st.caption(
    f"Ticker: {selected_company['ticker']}"
)

generate_dashboard = st.session_state.pop(
    "generate_dashboard",
    False
)

if generate_dashboard:

    cik = str(
        selected_company["cik_str"]
    ).zfill(10)

    with st.spinner(
        "Retrieving SEC filing and building financial dashboard..."
    ):

        try:

            filing = get_latest_10k(cik)

            company_facts = get_company_facts(cik)

            balance_sheet = build_balance_sheet(
                company_facts,
                filing
            )

            income_statement = build_income_statement(
                company_facts,
                filing
            )

        except Exception as e:

            st.error(
                f"An error occurred while analysing the company: {e}"
            )

            st.stop()

    st.success("Financial dashboard generated successfully.")

    # COMPANY OVERVIEW

    st.markdown("### Company Overview")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric(
            "Company",
            selected_company["title"]
        )

    with col2:
        st.metric(
            "Ticker",
            selected_company["ticker"]
        )

    with col3:
        st.metric(
            "Filing Date",
            filing.get("filing_date", "N/A")
        )

    st.caption(
        f"Financial year end: {filing.get('report_date', 'N/A')}"
    )

    st.divider()

    # ==================================================
    # THREE SEPARATE DASHBOARD TABS
    # ==================================================

    ratio_tab, balance_tab, income_tab = st.tabs([
        "📊 Financial Ratios",
        "📋 Balance Sheet",
        "📈 Income Statement"
    ])

    # TAB 1: FINANCIAL RATIOS

    with ratio_tab:

        st.markdown("# Financial Ratios")

        st.caption(
            "12 key financial ratios calculated from extracted SEC "
            "financial statement figures. Closing balance sheet "
            "figures are used rather than averages."
        )

        display_ratios(
            balance_sheet,
            income_statement
        )

    # TAB 2: BALANCE SHEET

    with balance_tab:

        st.markdown("# Balance Sheet")

        st.caption(
            "A breakdown of the company's assets, liabilities "
            "and shareholders' equity."
        )

        display_balance_sheet(
            balance_sheet
        )

    # TAB 3: INCOME STATEMENT

    with income_tab:

        st.markdown("# Income Statement")

        st.caption(
            "A breakdown of the company's revenue, expenses "
            "and profitability."
        )

        display_income_statement(
            income_statement
        )

    # ==================================================
    # BALANCE SHEET VALIDATION
    # ==================================================

    st.divider()

    st.markdown("# Balance Sheet Validation")

    validation = validate_balance_sheet(
        balance_sheet
    )

    st.write(validation)

    # ==================================================
    # SOURCE
    # ==================================================

    st.divider()

    st.caption(
        "Source: SEC EDGAR Company Facts and latest annual Form 10-K."
    )
