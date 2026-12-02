
import streamlit as st
import pandas as pd
import re
from openai import OpenAI

from sec_data import (
    get_company_tickers,
    get_latest_10k,
    get_company_facts
)

from financial_analysis import (
    build_balance_sheet,
    build_income_statement
)

from financial_summary import build_headline_metrics

from historical_performance import (
    display_historical_performance
)


# ==================================================
# PAGE SETTINGS
# ==================================================

st.set_page_config(
    page_title="FinAnalyzer | Sherlock Loans",
    page_icon="sherlock_loans_logo.png",
    layout="wide"
)

for key, default in {
    "show_dashboard": False,
    "selected_company": None,
    "generate_dashboard": False,
    "balance_sheet": None,
    "income_statement": None,
    "filing": None,
    "company_facts": None,
    "headline_metrics": None
}.items():

    if key not in st.session_state:
        st.session_state[key] = default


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
    padding-bottom: 3rem;
}

h1, h2, h3, h4, h5, h6 {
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

.homepage-prompt {
    background-color: #dceaf5;
    color: #071d30 !important;
    padding: 12px 16px;
    border-radius: 9px;
    font-weight: 600;
    margin-top: 10px;
}

.homepage-prompt p {
    color: #071d30 !important;
    margin: 0;
}

div.stButton > button {
    background-color: #147ac4;
    color: white;
    border: 1px solid #70c5f5;
    border-radius: 12px;
    min-height: 48px;
    font-weight: bold;
    transition: 0.2s ease;
}

div.stButton > button:hover {
    background-color: #2196e0;
    color: white;
    border-color: #ffffff;
}

div[data-testid="stTextInput"] input {
    border-radius: 10px;
}


/* COMPANY DROPDOWN */

div[data-testid="stSelectbox"] [data-baseweb="select"],
div[data-testid="stSelectbox"] [data-baseweb="select"] > div {
    background-color: #dceaf5 !important;
}

div[data-testid="stSelectbox"] [data-baseweb="select"] *,
div[data-testid="stSelectbox"] [role="combobox"],
div[data-testid="stSelectbox"] input {
    color: #071d30 !important;
    -webkit-text-fill-color: #071d30 !important;
}

div[data-testid="stSelectbox"] svg {
    fill: #071d30 !important;
    color: #071d30 !important;
}

div[data-baseweb="popover"],
div[data-baseweb="popover"] > div,
div[data-baseweb="popover"] ul,
div[data-baseweb="menu"] {
    background-color: #dceaf5 !important;
}

div[data-baseweb="popover"] [role="option"],
div[data-baseweb="popover"] [role="option"] *,
div[data-baseweb="popover"] li {
    color: #071d30 !important;
    -webkit-text-fill-color: #071d30 !important;
    background-color: #dceaf5 !important;
}

div[data-baseweb="popover"] [role="option"]:hover,
div[data-baseweb="popover"] li:hover {
    background-color: #b9d5e9 !important;
}

div[data-baseweb="popover"] input {
    color: #071d30 !important;
    -webkit-text-fill-color: #071d30 !important;
}


/* SUCCESS MESSAGES */

.custom-success-message {
    background-color: #dceaf5 !important;
    color: #071d30 !important;
    border: 1px solid #70c5f5;
    border-left: 5px solid #147ac4;
    border-radius: 9px;
    padding: 13px 17px;
    margin: 12px 0;
    font-size: 15px;
    font-weight: 700;
}

.custom-success-message p,
.custom-success-message span,
.custom-success-message strong {
    color: #071d30 !important;
    -webkit-text-fill-color: #071d30 !important;
}


/* METRIC CARDS */

div[data-testid="stMetric"] {
    background-color: #102f4b;
    border: 1px solid #426482;
    padding: 20px;
    border-radius: 14px;
    min-height: 115px;
}

div[data-testid="stMetricLabel"] {
    color: #b9d5e9;
    font-weight: 600;
}

div[data-testid="stMetricValue"] {
    color: #ffffff;
    font-weight: 800;
}

div[data-testid="stDataFrame"] {
    background-color: white;
    border-radius: 8px;
}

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

.dashboard-label {
    color: #70c5f5;
    font-size: 12px;
    font-weight: 700;
    letter-spacing: 2px;
    text-transform: uppercase;
}

.company-heading {
    color: #ffffff;
    font-size: 30px;
    font-weight: 800;
    margin-bottom: 4px;
}

.dashboard-subheading {
    color: #b9d5e9;
    font-size: 14px;
    margin-bottom: 18px;
}

.section-heading {
    color: #70c5f5;
    font-size: 13px;
    font-weight: 700;
    letter-spacing: 2px;
    text-transform: uppercase;
    margin-bottom: 10px;
}


/* SHERLOCK CHAT */

div[data-testid="stChatMessage"] * {
    color: #ffffff !important;
}

div[data-testid="stChatMessage"] p,
div[data-testid="stChatMessage"] li,
div[data-testid="stChatMessage"] span,
div[data-testid="stChatMessage"] strong,
div[data-testid="stChatMessage"] em,
div[data-testid="stChatMessage"] h1,
div[data-testid="stChatMessage"] h2,
div[data-testid="stChatMessage"] h3,
div[data-testid="stChatMessage"] h4 {
    color: #ffffff !important;
}

div[data-testid="stChatMessage"] {
    background-color: #102f4b;
    border: 1px solid #426482;
    border-radius: 12px;
    padding: 12px;
}


/* CHAT INPUT */

div[data-testid="stChatInput"] {
    background-color: #dceaf5 !important;
    border: 1px solid #70c5f5 !important;
    border-radius: 10px !important;
}

div[data-testid="stChatInput"] textarea,
div[data-testid="stChatInput"] textarea:focus,
div[data-testid="stChatInput"] textarea:hover,
[data-testid="stChatInput"] textarea {
    color: #071d30 !important;
    -webkit-text-fill-color: #071d30 !important;
    caret-color: #071d30 !important;
    background-color: #dceaf5 !important;
}

div[data-testid="stChatInput"] textarea::placeholder,
[data-testid="stChatInput"] textarea::placeholder {
    color: #52697d !important;
    -webkit-text-fill-color: #52697d !important;
    opacity: 1 !important;
}

div[data-testid="stChatInput"] button {
    color: #071d30 !important;
}


/* FINANCIAL RATIO CARDS */

.ratio-card {
    background-color: #102f4b;
    border: 1px solid #426482;
    border-radius: 12px;
    padding: 18px;
    min-height: 145px;
    margin-bottom: 12px;
}

.ratio-name {
    color: #b9d5e9;
    font-size: 14px;
    font-weight: 600;
    margin-bottom: 12px;
}

.ratio-value {
    color: #70c5f5;
    font-size: 28px;
    font-weight: 800;
    margin-bottom: 12px;
}

.ratio-formula {
    color: #d5e2ed;
    font-size: 12px;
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

required_columns = ["ticker", "title", "cik_str"]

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

    logo_col, name_col, tagline_col = st.columns(
        [0.8, 3, 2]
    )

    with logo_col:
        st.image("sherlock_loans_logo.png", width=95)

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

    st.markdown("<hr>", unsafe_allow_html=True)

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

            st.session_state.balance_sheet = None
            st.session_state.income_statement = None
            st.session_state.filing = None
            st.session_state.company_facts = None
            st.session_state.headline_metrics = None

            st.rerun()

    else:

        st.markdown("""
        <div class="homepage-prompt">
            Enter a company name or ticker symbol to get started.
        </div>
        """, unsafe_allow_html=True)

    st.markdown("---")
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
        st.image("sherlock_loans_logo.png", width=65)

    with footer_col2:
        st.caption(
            "FinAnalyzer | Financial analysis powered by SEC data"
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
        st.image("sherlock_loans_logo.png", width=65)

    with title_col:
        st.title("FinAnalyzer")
        st.caption("Financial Statement Analysis Dashboard")

with header_col2:

    if st.button("← Back to Home", use_container_width=True):

        st.session_state.show_dashboard = False
        st.session_state.selected_company = None
        st.session_state.generate_dashboard = False

        st.session_state.balance_sheet = None
        st.session_state.income_statement = None
        st.session_state.filing = None
        st.session_state.company_facts = None
        st.session_state.headline_metrics = None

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

def display_section(title, data, show_classification=False):

    if data is None or data.empty:
        return

    st.markdown(f"#### {title}")

    display = data.copy()

    display["Reported Value"] = display.apply(
        lambda row: format_value(
            row["Value"],
            row.get("Unit", None)
        ),
        axis=1
    )

    columns_to_show = ["Financial Statement Item"]

    if show_classification and "Classification" in display.columns:

        display["Account Classification"] = (
            display["Classification"]
            .fillna("Unclassified")
            .replace("", "Unclassified")
        )

        columns_to_show.append("Account Classification")

    columns_to_show.append("Reported Value")

    display = display[
        [
            column for column in columns_to_show
            if column in display.columns
        ]
    ]

    styled_display = display.style.apply(
        bold_totals,
        axis=1
    )

    column_config = {
        "Financial Statement Item": st.column_config.TextColumn(
            label="Financial Statement Item",
            width="large"
        ),
        "Account Classification": st.column_config.TextColumn(
            label="Account Classification",
            width="medium"
        ),
        "Reported Value": st.column_config.TextColumn(
            label="Reported Value",
            width="medium"
        )
    }

    st.dataframe(
        styled_display,
        use_container_width=True,
        hide_index=True,
        column_config=column_config
    )


# ==================================================
# BALANCE SHEET
# ==================================================

def display_balance_sheet(balance_sheet):

    if balance_sheet is None or balance_sheet.empty:

        st.warning(
            "No balance sheet information was found for this filing."
        )
        return

    st.markdown(
        "### Reported Balance Sheet Totals"
    )

    st.caption(
        "These are reported XBRL totals from the company's filing. "
        "They are not calculated estimates."
    )

    if "Category" in balance_sheet.columns:

        totals_data = balance_sheet[
            balance_sheet["Category"].astype(str).str.lower().isin(
                ["reported totals", "total", "totals"]
            )
        ].copy()

    else:
        totals_data = pd.DataFrame()

    if not totals_data.empty:

        display_section(
            "Key Totals",
            totals_data,
            show_classification=True
        )

    category_groups = [
        ("Current Assets", ["Current Assets"]),
        ("Non-Current Assets", ["Noncurrent Assets", "Non-Current Assets"]),
        ("Current Liabilities", ["Current Liabilities"]),
        ("Non-Current Liabilities", ["Noncurrent Liabilities", "Non-Current Liabilities"]),
        ("Shareholders' Equity", ["Equity", "Stockholders' Equity"])
    ]

    displayed_categories = [
        "reported totals",
        "total",
        "totals"
    ]

    for section_title, categories in category_groups:

        section_data = balance_sheet[
            balance_sheet["Category"].isin(categories)
        ].copy()

        if not section_data.empty:

            display_section(
                section_title,
                section_data,
                show_classification=True
            )

            displayed_categories.extend(
                [category.lower() for category in categories]
            )

    remaining_data = balance_sheet[
        ~balance_sheet["Category"].astype(str).str.lower().isin(
            displayed_categories
        )
    ].copy()

    if not remaining_data.empty:

        remaining_categories = (
            remaining_data["Category"]
            .dropna()
            .unique()
        )

        for category in remaining_categories:

            section_data = remaining_data[
                remaining_data["Category"] == category
            ].copy()

            if not section_data.empty:

                display_section(
                    str(category),
                    section_data,
                    show_classification=True
                )

    st.caption(
        "Account classifications are automated descriptions of "
        "the reported XBRL concepts. They should be checked against "
        "the original SEC filing when interpreting unusual accounts."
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

            display_section(section_title, section_data)
            displayed_items.extend(labels)

    remaining_data = income_statement[
        ~income_statement["Financial Statement Item"].isin(
            displayed_items
        )
    ].copy()

    if not remaining_data.empty:
        display_section("Other Income Statement Items", remaining_data)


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

    if data is None or data.empty:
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
        [
            "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest",
            "StockholdersEquity",
            "PartnersCapital",
            "MembersEquity"
        ],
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

    if (
        gross_profit is None
        and revenue is not None
        and cost_of_revenue is not None
    ):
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
        ("Liquidity", "Ability to meet short-term obligations"),
        ("Profitability", "Ability to generate profit"),
        ("Efficiency", "How effectively assets are used"),
        ("Solvency", "Ability to meet long-term obligations")
    ]

    for category, description in categories:

        category_data = ratios[
            ratios["Category"] == category
        ]

        st.markdown(f"### {category}")
        st.caption(description)

        columns = st.columns(3)

        for index, (_, ratio) in enumerate(
            category_data.iterrows()
        ):

            value = ratio["Value"]

            if pd.isna(value):
                display_value = "N/A"

            elif ratio["Format"] == "%":
                display_value = f"{value * 100:.2f}%"

            else:
                display_value = f"{value:.2f}x"

            with columns[index % 3]:

                st.markdown(
                    f"""
                    <div class="ratio-card">
                        <div class="ratio-name">
                            {ratio["Ratio"]}
                        </div>
                        <div class="ratio-value">
                            {display_value}
                        </div>
                        <div class="ratio-formula">
                            {ratio["Formula"]}
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True
                )

        st.markdown("")


# ==================================================
# SHERLOCK LOANS: BUILD COMPANY CONTEXT
# ==================================================

def build_sherlock_context(
    company,
    filing,
    balance_sheet,
    income_statement
):

    company_name = company.get("title", "Unknown company")
    ticker = company.get("ticker", "Unknown ticker")

    filing_date = filing.get("filing_date", "Unknown")
    report_date = filing.get("report_date", "Unknown")

    balance_text = "Balance sheet data unavailable."

    if balance_sheet is not None and not balance_sheet.empty:

        columns = [
            col for col in [
                "Financial Statement Item",
                "Value",
                "Unit",
                "Category",
                "XBRL Tag",
                "Classification"
            ]
            if col in balance_sheet.columns
        ]

        balance_text = balance_sheet[columns].head(100).to_string(
            index=False
        )

    income_text = "Income statement data unavailable."

    if income_statement is not None and not income_statement.empty:

        columns = [
            col for col in [
                "Financial Statement Item",
                "Value",
                "Unit",
                "Category",
                "XBRL Tag"
            ]
            if col in income_statement.columns
        ]

        income_text = income_statement[columns].head(100).to_string(
            index=False
        )

    ratio_text = "Ratio data unavailable."

    if (
        balance_sheet is not None
        and income_statement is not None
        and not balance_sheet.empty
        and not income_statement.empty
    ):

        ratios = calculate_ratios(
            balance_sheet,
            income_statement
        )

        ratio_text = ratios.to_string(index=False)

    context = f"""
COMPANY INFORMATION

Company: {company_name}
Ticker: {ticker}
SEC filing date: {filing_date}
Financial reporting date: {report_date}

BALANCE SHEET DATA

{balance_text}

INCOME STATEMENT DATA

{income_text}

PYTHON-CALCULATED FINANCIAL RATIOS

{ratio_text}
"""

    return context


# ==================================================
# SHERLOCK LOANS: AI RESPONSE
# ==================================================

def ask_sherlock(question, conversation_history, company_context):

    client = OpenAI(
        api_key=st.secrets["OPENAI_API_KEY"]
    )

    system_prompt = f"""
You are Sherlock Loans, the friendly British financial detective
and AI assistant for the FinAnalyzer website.

YOUR PERSONALITY

- You are a knowledgeable British financial detective.
- You are professional, friendly and approachable.
- You occasionally use phrases such as "Elementary!" and
  "Let's investigate."
- You explain complicated accounting topics in simple language.
- You are patient with beginners and students.
- Use clear examples where useful.

YOUR PURPOSE

Help users understand:

1. Company balance sheets.
2. Company income statements.
3. Financial ratios and their formulas.
4. Liquidity, profitability, efficiency and solvency.
5. US GAAP and accounting terminology.
6. Company financial performance.
7. Potential financial strengths and weaknesses.

IMPORTANT DATA RULES

- Use only the company information provided below when answering
  questions about the selected company.
- Never invent financial figures or ratios.
- The Python-calculated financial ratios below are the
  authoritative dashboard results.
- When a calculated ratio is supplied, use that exact value.
- Never introduce an alternative ratio from memory or external
  sources.
- Never contradict a supplied figure.
- Do not independently recalculate a supplied ratio and then
  present a conflicting answer.
- If a supplied ratio is unavailable, explicitly say so.
- If explaining a ratio, show its formula and the figures used.
- Ensure your explanation agrees with the supplied ratio.
- Distinguish between reported facts and your interpretation.
- The supplied ratios use closing balance sheet figures rather
  than average balances.
- Check the Unit column before interpreting financial values.
- Do not confuse raw USD figures with billions of USD.
- Do not assume missing figures are zero.
- If a supplied figure is calculated rather than reported,
  clearly describe it as calculated.
- If the user asks about another company, explain that this
  dashboard currently contains data for the selected company.
- If the supplied data does not support an answer, say so.

FINANCIAL ADVICE

- Explain financial information and accounting concepts.
- Do not give personalised investment recommendations.
- Do not tell users to buy or sell securities.
- Explain limitations and uncertainty where appropriate.

RESPONSE FORMATTING

- Use clear headings where helpful.
- Use bullet points for explanations.
- Show calculations clearly.
- Keep answers readable and educational.

MATHEMATICAL FORMATTING - IMPORTANT

- Always format standalone mathematical equations using
  LaTeX display math with $$ at the beginning and end.
- Use single dollar signs for short inline mathematical
  expressions.
- NEVER wrap a mathematical equation in ordinary square brackets.
- NEVER output raw LaTeX commands without mathematical delimiters.
- Do not put mathematical equations inside code blocks.
- Make sure every opening mathematical delimiter has a
  corresponding closing delimiter.

SELECTED COMPANY DATA

{company_context}
"""

    messages = [
        {
            "role": "system",
            "content": system_prompt
        }
    ]

    messages.extend(conversation_history[-12:])

    messages.append({
        "role": "user",
        "content": question
    })

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=messages,
        temperature=0.2
    )

    return response.choices[0].message.content


# ==================================================
# SHERLOCK LOANS: CHAT INTERFACE
# ==================================================

def display_sherlock_chat(
    company,
    filing,
    balance_sheet,
    income_statement
):

    ticker = company.get("ticker", "UNKNOWN")

    st.markdown("# 🔎 Ask Sherlock")
    st.markdown("### Your personal financial detective")

    st.write(
        f"Elementary! I'm ready to investigate "
        f"**{company.get('title', 'this company')}**."
    )

    st.caption(
        "Ask me about the company's financial statements, "
        "financial ratios or accounting concepts."
    )

    st.divider()

    company_context = build_sherlock_context(
        company,
        filing,
        balance_sheet,
        income_statement
    )

    history_key = f"sherlock_messages_{ticker}"

    if history_key not in st.session_state:
        st.session_state[history_key] = []

    st.markdown("#### Suggested questions")

    suggestion_columns = st.columns(3)

    suggestions = [
        "Explain this company's current ratio.",
        "What are the company's biggest financial strengths?",
        "Explain the difference between revenue and net income."
    ]

    selected_question = None

    for index, suggestion in enumerate(suggestions):

        with suggestion_columns[index]:

            if st.button(
                suggestion,
                key=f"sherlock_suggestion_{ticker}_{index}",
                use_container_width=True
            ):
                selected_question = suggestion

    for message in st.session_state[history_key]:

        avatar = (
            "sherlock_loans_logo.png"
            if message["role"] == "assistant"
            else None
        )

        with st.chat_message(
            message["role"],
            avatar=avatar
        ):
            st.markdown(message["content"])

    question = st.chat_input(
        f"Ask Sherlock about {ticker} or accounting..."
    )

    if selected_question:
        question = selected_question

    if question:

        st.session_state[history_key].append({
            "role": "user",
            "content": question
        })

        with st.chat_message("user"):
            st.markdown(question)

        with st.chat_message(
            "assistant",
            avatar="sherlock_loans_logo.png"
        ):

            with st.spinner("Sherlock is investigating..."):

                try:

                    answer = ask_sherlock(
                        question,
                        st.session_state[history_key][:-1],
                        company_context
                    )

                    st.markdown(answer)

                    st.session_state[history_key].append({
                        "role": "assistant",
                        "content": answer
                    })

                except Exception as error:

                    st.error(
                        f"Sherlock encountered a problem: {error}"
                    )

                    st.caption(
                        "Check your OpenAI API billing, API key "
                        "and model access in Streamlit Secrets."
                    )

                    st.session_state[history_key].pop()

    st.divider()

    if st.button(
        "Clear Sherlock conversation",
        key=f"clear_sherlock_{ticker}"
    ):

        st.session_state[history_key] = []
        st.rerun()


# ==================================================
# HEADLINE FINANCIAL METRICS DISPLAY
# ==================================================

def format_overview_amount(value):

    if value is None:
        return "N/A"

    try:
        value = float(value)
    except (ValueError, TypeError):
        return "N/A"

    if pd.isna(value):
        return "N/A"

    return f"${value / 1_000_000_000:,.2f}bn"


def display_breakdown_metric(label, value, source):

    st.metric(
        label=label,
        value=format_overview_amount(value)
    )

    st.caption(source or "Unavailable")


def display_headline_metrics(metrics):

    st.markdown("### Key Financial Position")

    st.caption(
        "The three headline figures are extracted from the "
        "selected annual filing. Reported and calculated figures "
        "are identified separately."
    )

    metric1, metric2, metric3 = st.columns(3)

    with metric1:

        st.metric(
            label="Total Assets",
            value=format_overview_amount(
                metrics.get("total_assets")
            )
        )

        st.caption(
            metrics.get("assets_source", "Unavailable")
        )

    with metric2:

        st.metric(
            label="Total Liabilities",
            value=format_overview_amount(
                metrics.get("total_liabilities")
            )
        )

        st.caption(
            metrics.get("liabilities_source", "Unavailable")
        )

    with metric3:

        st.metric(
            label="Total Equity",
            value=format_overview_amount(
                metrics.get("total_equity")
            )
        )

        st.caption(
            metrics.get("equity_source", "Unavailable")
        )

    # --------------------------------------------------
    # STANDARDISED ASSETS BREAKDOWN
    # --------------------------------------------------

    st.divider()

    st.markdown("### Standardised Balance Sheet Breakdown")

    st.caption(
        "The following sections separate the company's financial "
        "position into standard balance sheet categories."
    )

    st.markdown("#### Assets")

    asset_col1, asset_col2 = st.columns(2)

    with asset_col1:

        display_breakdown_metric(
            "Current Assets",
            metrics.get("current_assets"),
            metrics.get("current_assets_source", "Unavailable")
        )

    with asset_col2:

        display_breakdown_metric(
            "Non-Current Assets",
            metrics.get("noncurrent_assets"),
            metrics.get("noncurrent_assets_source", "Unavailable")
        )

    st.markdown("#### Liabilities")

    liability_col1, liability_col2 = st.columns(2)

    with liability_col1:

        display_breakdown_metric(
            "Current Liabilities",
            metrics.get("current_liabilities"),
            metrics.get("current_liabilities_source", "Unavailable")
        )

    with liability_col2:

        display_breakdown_metric(
            "Non-Current Liabilities",
            metrics.get("noncurrent_liabilities"),
            metrics.get("noncurrent_liabilities_source", "Unavailable")
        )

    # --------------------------------------------------
    # EQUITY BREAKDOWN
    # --------------------------------------------------

    st.markdown("#### Equity Breakdown")

    equity_components = metrics.get(
        "equity_components",
        []
    )

    if equity_components:

        equity_display = pd.DataFrame(equity_components)

        equity_display["Value"] = equity_display["value"].apply(
            format_overview_amount
        )

        equity_display = equity_display.rename(
            columns={
                "label": "Equity Component",
                "Value": "Reported Value",
                "source": "Source"
            }
        )

        equity_display = equity_display[
            [
                "Equity Component",
                "Reported Value",
                "Source"
            ]
        ]

        st.dataframe(
            equity_display,
            use_container_width=True,
            hide_index=True
        )

    else:

        st.info(
            "No separate equity components were identified "
            "in the selected filing."
        )

    st.caption(
        "Only equity components reported separately by the company "
        "are shown. Components may not add up to total equity because "
        "some categories can overlap or other components may not "
        "be separately reported."
    )

    # --------------------------------------------------
    # ACCOUNTING EQUATION CHECK
    # --------------------------------------------------

    st.markdown("#### Accounting equation check")

    reconciliation_status = metrics.get(
        "reconciliation_status",
        "Unable to check"
    )

    difference = metrics.get(
        "reconciliation_difference"
    )

    if reconciliation_status == "Reconciles":

        st.markdown("""
        <div class="custom-success-message">
            ✓ The accounting equation reconciles:
            Total Assets = Total Liabilities + Total Equity.
        </div>
        """, unsafe_allow_html=True)

    elif reconciliation_status == "Does not reconcile":

        st.warning(
            "The three figures do not reconcile within the "
            "current tolerance. Check the source figures and filing."
        )

    else:

        st.info(
            "The accounting equation could not be checked because "
            "one or more headline figures are unavailable."
        )

    if difference is not None:

        st.caption(
            "Difference (Assets minus Liabilities and Equity): "
            f"{format_overview_amount(difference)}"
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


# ==================================================
# RETRIEVE COMPANY DATA ONLY WHEN REQUIRED
# ==================================================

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

            headline_metrics = build_headline_metrics(
                company_facts,
                filing
            )

            st.session_state.filing = filing
            st.session_state.company_facts = company_facts
            st.session_state.balance_sheet = balance_sheet
            st.session_state.income_statement = income_statement
            st.session_state.headline_metrics = headline_metrics

        except Exception as e:

            st.error(
                f"An error occurred while analysing the company: {e}"
            )

            st.stop()


# ==================================================
# RETRIEVE SAVED DASHBOARD INFORMATION
# ==================================================

filing = st.session_state.filing
balance_sheet = st.session_state.balance_sheet
income_statement = st.session_state.income_statement
company_facts = st.session_state.company_facts
headline_metrics = st.session_state.headline_metrics

if (
    filing is None
    or balance_sheet is None
    or income_statement is None
    or company_facts is None
    or headline_metrics is None
):

    st.info(
        "Please return to the homepage and select a company "
        "to generate its financial dashboard."
    )

    st.stop()


# CUSTOM DASHBOARD SUCCESS MESSAGE

st.markdown("""
<div class="custom-success-message">
    ✓ Financial dashboard generated successfully.
</div>
""", unsafe_allow_html=True)


# ==================================================
# COMPANY OVERVIEW
# ==================================================

st.markdown(
    '<div class="dashboard-label">COMPANY PROFILE</div>',
    unsafe_allow_html=True
)

st.markdown(
    f'<div class="company-heading">'
    f'{selected_company["title"]} '
    f'({selected_company["ticker"]})'
    f'</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="dashboard-subheading">'
    'Financial overview based on the latest available annual SEC filing'
    '</div>',
    unsafe_allow_html=True
)


# ==================================================
# THREE MAIN FINANCIAL FIGURES AND BREAKDOWN
# ==================================================

display_headline_metrics(headline_metrics)


# ==================================================
# REPORTING INFORMATION
# ==================================================

report_date = filing.get("report_date", "N/A")
filing_date = filing.get("filing_date", "N/A")

info_col1, info_col2 = st.columns(2)

with info_col1:
    st.caption(
        f"Financial reporting date: {report_date}"
    )

with info_col2:
    st.caption(
        f"SEC filing date: {filing_date}"
    )

st.caption(
    "Source: SEC EDGAR Company Facts and annual Form 10-K. "
    "Financial amounts are displayed in US dollars (billions)."
)

st.divider()


# ==================================================
# FIVE DASHBOARD TABS
# ==================================================

ratio_tab, balance_tab, income_tab, history_tab, sherlock_tab = st.tabs([
    "📊 Financial Ratios",
    "📋 Balance Sheet",
    "📈 Income Statement",
    "📉 Historical Performance",
    "🔎 Ask Sherlock"
])


# ==================================================
# TAB 1: FINANCIAL RATIOS
# ==================================================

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


# ==================================================
# TAB 2: BALANCE SHEET
# ==================================================

with balance_tab:

    st.markdown("# Balance Sheet")

    st.caption(
        "A breakdown of the company's assets, liabilities "
        "and shareholders' equity."
    )

    display_balance_sheet(balance_sheet)


# ==================================================
# TAB 3: INCOME STATEMENT
# ==================================================

with income_tab:

    st.markdown("# Income Statement")

    st.caption(
        "A breakdown of the company's revenue, expenses "
        "and profitability."
    )

    display_income_statement(income_statement)


# ==================================================
# TAB 4: HISTORICAL PERFORMANCE
# ==================================================

with history_tab:

    try:

        display_historical_performance(company_facts)

    except Exception as error:

        st.error(
            f"Unable to display historical performance: {error}"
        )

        st.caption(
            "Please check the historical_performance.py module."
        )


# ==================================================
# TAB 5: ASK SHERLOCK
# ==================================================

with sherlock_tab:

    display_sherlock_chat(
        selected_company,
        filing,
        balance_sheet,
        income_statement
    )


# ==================================================
# SOURCE
# ==================================================

st.divider()

st.caption(
    "Source: SEC EDGAR Company Facts and latest annual Form 10-K."
)

st.caption(
    "Sherlock Loans AI responses are generated using OpenAI. "
    "Always verify important financial information against "
    "the original filing."
)
