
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
    page_title="FinAnalyzer",
    page_icon="📊",
    layout="wide"
)

st.title("📊 FinAnalyzer")
st.subheader("Financial Statement Analysis")

st.write(
    "Search for a company to retrieve and analyse its "
    "latest annual financial statements from SEC filings."
)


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
# COMPANY SEARCH
# ==================================================

st.markdown("### Company Search")

search_term = st.text_input(
    "Enter a company name or ticker symbol",
    placeholder="e.g. Apple or AAPL"
)

selected_company = None

if search_term:

    search_upper = search_term.upper().strip()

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
                "Select a company",
                options=list(company_options.keys())
            )

            selected_company = company_options[selected_label]

        else:
            st.warning("No matching company found.")


# ==================================================
# VALUE FORMATTING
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


# ==================================================
# BOLD FORMATTING
# ==================================================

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

    st.markdown(f"### {title}")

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
        hide_index=True
    )


# ==================================================
# BALANCE SHEET DISPLAY
# ==================================================

def display_balance_sheet(balance_sheet):

    st.markdown("## Balance Sheet")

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
# INCOME STATEMENT DISPLAY
# ==================================================

def display_income_statement(income_statement):

    st.markdown("## Income Statement")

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

    # Find using the XBRL tag first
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

    # Fall back to the displayed financial statement label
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

    # Balance sheet figures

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

    # Income statement figures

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

    # If gross profit is not separately available, calculate it
    if gross_profit is None and revenue is not None and cost_of_revenue is not None:
        gross_profit = revenue - cost_of_revenue

    # Quick ratio components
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

    # Cash ratio components
    cash_assets = None

    if cash is not None and marketable_securities is not None:
        cash_assets = cash + marketable_securities

    # Calculate all ratios
    ratios = [

        {
            "Category": "Liquidity",
            "Ratio": "Current Ratio",
            "Value": safe_divide(
                current_assets,
                current_liabilities
            ),
            "Format": "x",
            "Formula": "Current Assets ÷ Current Liabilities"
        },

        {
            "Category": "Liquidity",
            "Ratio": "Quick Ratio",
            "Value": safe_divide(
                quick_assets,
                current_liabilities
            ),
            "Format": "x",
            "Formula": "(Cash + Marketable Securities + Receivables) ÷ Current Liabilities"
        },

        {
            "Category": "Liquidity",
            "Ratio": "Cash Ratio",
            "Value": safe_divide(
                cash_assets,
                current_liabilities
            ),
            "Format": "x",
            "Formula": "(Cash + Current Marketable Securities) ÷ Current Liabilities"
        },

        {
            "Category": "Profitability",
            "Ratio": "Gross Profit Margin",
            "Value": safe_divide(
                gross_profit,
                revenue
            ),
            "Format": "%",
            "Formula": "Gross Profit ÷ Revenue"
        },

        {
            "Category": "Profitability",
            "Ratio": "Operating Profit Margin",
            "Value": safe_divide(
                operating_income,
                revenue
            ),
            "Format": "%",
            "Formula": "Operating Income ÷ Revenue"
        },

        {
            "Category": "Profitability",
            "Ratio": "Net Profit Margin",
            "Value": safe_divide(
                net_income,
                revenue
            ),
            "Format": "%",
            "Formula": "Net Income ÷ Revenue"
        },

        {
            "Category": "Profitability",
            "Ratio": "Return on Assets (ROA)",
            "Value": safe_divide(
                net_income,
                total_assets
            ),
            "Format": "%",
            "Formula": "Net Income ÷ Total Assets"
        },

        {
            "Category": "Profitability",
            "Ratio": "Return on Equity (ROE)",
            "Value": safe_divide(
                net_income,
                equity
            ),
            "Format": "%",
            "Formula": "Net Income ÷ Shareholders' Equity"
        },

        {
            "Category": "Efficiency",
            "Ratio": "Total Asset Turnover",
            "Value": safe_divide(
                revenue,
                total_assets
            ),
            "Format": "x",
            "Formula": "Revenue ÷ Total Assets"
        },

        {
            "Category": "Efficiency",
            "Ratio": "Inventory Turnover",
            "Value": safe_divide(
                cost_of_revenue,
                inventory
            ),
            "Format": "x",
            "Formula": "Cost of Revenue ÷ Inventory"
        },

        {
            "Category": "Solvency",
            "Ratio": "Liabilities-to-Equity",
            "Value": safe_divide(
                total_liabilities,
                equity
            ),
            "Format": "x",
            "Formula": "Total Liabilities ÷ Shareholders' Equity"
        },

        {
            "Category": "Solvency",
            "Ratio": "Liabilities-to-Assets",
            "Value": safe_divide(
                total_liabilities,
                total_assets
            ),
            "Format": "%",
            "Formula": "Total Liabilities ÷ Total Assets"
        }

    ]

    return pd.DataFrame(ratios)


# ==================================================
# DISPLAY FINANCIAL RATIOS
# ==================================================

def display_ratios(balance_sheet, income_statement):

    st.markdown("## Financial Ratios")

    st.caption(
        "Ratios are calculated using figures extracted from "
        "the latest annual SEC filing. Closing balance sheet "
        "figures are used rather than average balances."
    )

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

        st.markdown(f"### {category}")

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

        st.divider()

    # Full ratio table
    st.markdown("### Ratio Summary")

    summary = ratios.copy()

    summary["Result"] = summary.apply(
        lambda row: (
            "Unavailable"
            if pd.isna(row["Value"])
            else (
                f"{row['Value'] * 100:.2f}%"
                if row["Format"] == "%"
                else f"{row['Value']:.2f}x"
            )
        ),
        axis=1
    )

    st.dataframe(
        summary[
            [
                "Category",
                "Ratio",
                "Result",
                "Formula"
            ]
        ],
        use_container_width=True,
        hide_index=True
    )


# ==================================================
# ANALYSE COMPANY
# ==================================================

if selected_company:

    st.divider()

    st.markdown("### Selected Company")

    st.write(
        f"**Company:** {selected_company['title']}"
    )

    st.write(
        f"**Ticker:** {selected_company['ticker']}"
    )

    if st.button(
        "Analyse Company",
        type="primary"
    ):

        cik = str(
            selected_company["cik_str"]
        ).zfill(10)

        with st.spinner(
            "Retrieving SEC filing and financial statements..."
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

        # ------------------------------------------
        # COMPANY INFORMATION
        # ------------------------------------------

        st.success(
            "Financial statements retrieved successfully."
        )

        st.markdown("## Company Information")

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
            f"Financial year end: "
            f"{filing.get('report_date', 'N/A')}"
        )

        # ------------------------------------------
        # THREE MAIN TABS
        # ------------------------------------------

        balance_tab, income_tab, ratios_tab = st.tabs(
            [
                "Balance Sheet",
                "Income Statement",
                "Financial Ratios"
            ]
        )

        with balance_tab:

            display_balance_sheet(
                balance_sheet
            )

        with income_tab:

            display_income_statement(
                income_statement
            )

        with ratios_tab:

            display_ratios(
                balance_sheet,
                income_statement
            )

        # ------------------------------------------
        # BALANCE SHEET VALIDATION
        # ------------------------------------------

        st.divider()

        st.markdown("## Balance Sheet Validation")

        validation = validate_balance_sheet(
            balance_sheet
        )

        st.write(validation)

        # ------------------------------------------
        # SOURCE
        # ------------------------------------------

        st.divider()

        st.caption(
            "Source: SEC EDGAR Company Facts and latest annual Form 10-K."
        )
