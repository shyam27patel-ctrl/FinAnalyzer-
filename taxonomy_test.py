
import streamlit as st
import pandas as pd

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
st.subheader("Financial Statement Analyser")

st.write(
    "Search for a US-listed company to retrieve its latest "
    "annual financial statements and calculate financial ratios."
)


# ==================================================
# LOAD COMPANY DIRECTORY
# ==================================================

@st.cache_data(ttl=86400)
def load_companies():
    companies = get_company_tickers()
    return list(companies.values())


try:
    companies = load_companies()

except Exception as e:
    st.error("Unable to load the SEC company directory.")
    st.exception(e)
    st.stop()


# ==================================================
# COMPANY SEARCH
# ==================================================

company_search = st.text_input(
    "Search by company name or ticker",
    placeholder="Try Apple or AAPL"
)

selected_company = None

if company_search.strip():

    query = company_search.strip().upper()

    exact_ticker = [
        company for company in companies
        if company["ticker"].upper() == query
    ]

    if exact_ticker:
        selected_company = exact_ticker[0]

    else:
        matching_companies = [
            company for company in companies
            if query in company["title"].upper()
        ]

        if matching_companies:

            matching_companies = sorted(
                matching_companies,
                key=lambda x: x["title"]
            )

            options = {
                f'{company["title"]} ({company["ticker"]})': company
                for company in matching_companies
            }

            selected_option = st.selectbox(
                "Select the company",
                list(options.keys())
            )

            selected_company = options[selected_option]

        else:
            st.warning("No matching company found.")


# ==================================================
# FORMAT FINANCIAL STATEMENTS
# ==================================================

def format_statement(data):

    if data.empty:
        return data

    display = data.copy()

    def format_value(row):

        value = row["Value"]
        unit = row["Unit"]

        if unit == "USD":
            return f"${value / 1_000_000_000:,.3f}bn"

        elif "share" in unit.lower():

            if "usd" in unit.lower():
                return f"${value:,.2f}"

            return f"{value:,.0f}"

        else:
            return f"{value:,.2f} {unit}"

    display["Reported Value"] = display.apply(
        format_value,
        axis=1
    )

    return display[
        [
            "Financial Statement Item",
            "Reported Value",
            "XBRL Tag"
        ]
    ]


# ==================================================
# FINANCIAL RATIO HELPERS
# ==================================================

def get_financial_value(data, possible_tags=None, possible_names=None):

    if data.empty:
        return None

    possible_tags = possible_tags or []
    possible_names = possible_names or []

    # Search using XBRL tags first
    if "XBRL Tag" in data.columns:

        for tag in possible_tags:

            matches = data[
                data["XBRL Tag"].astype(str) == tag
            ]

            if not matches.empty:
                return float(matches.iloc[0]["Value"])

    # Search using financial statement item names
    if "Financial Statement Item" in data.columns:

        for name in possible_names:

            matches = data[
                data["Financial Statement Item"]
                .astype(str)
                .str.lower() == name.lower()
            ]

            if not matches.empty:
                return float(matches.iloc[0]["Value"])

    return None


def calculate_ratio(numerator, denominator):

    if numerator is None or denominator is None:
        return None

    if denominator == 0:
        return None

    return numerator / denominator


def format_ratio(value, percentage=False):

    if value is None:
        return "Unavailable"

    if percentage:
        return f"{value * 100:.2f}%"

    return f"{value:.2f}x"


# ==================================================
# BUILD FINANCIAL RATIOS
# ==================================================

def build_financial_ratios(balance_sheet, income_statement):

    # Balance sheet figures

    current_assets = get_financial_value(
        balance_sheet,
        ["AssetsCurrent"],
        ["Current Assets"]
    )

    current_liabilities = get_financial_value(
        balance_sheet,
        ["LiabilitiesCurrent"],
        ["Current Liabilities"]
    )

    total_assets = get_financial_value(
        balance_sheet,
        ["Assets"],
        ["Total Assets"]
    )

    total_liabilities = get_financial_value(
        balance_sheet,
        ["Liabilities"],
        ["Total Liabilities"]
    )

    equity = get_financial_value(
        balance_sheet,
        ["StockholdersEquity"],
        ["Stockholders' Equity", "Total Stockholders' Equity"]
    )

    cash = get_financial_value(
        balance_sheet,
        ["CashAndCashEquivalentsAtCarryingValue"],
        ["Cash and Cash Equivalents"]
    )

    marketable_securities = get_financial_value(
        balance_sheet,
        [
            "MarketableSecuritiesCurrent",
            "ShortTermInvestments",
            "CurrentMarketableSecurities"
        ],
        ["Current Marketable Securities", "Short-Term Investments"]
    )

    receivables = get_financial_value(
        balance_sheet,
        [
            "AccountsReceivableNetCurrent",
            "AccountsNotesAndLoansReceivableNetCurrent"
        ],
        ["Accounts Receivable", "Accounts Receivable, Net"]
    )

    inventory = get_financial_value(
        balance_sheet,
        ["InventoryNet"],
        ["Inventory"]
    )

    # Income statement figures

    revenue = get_financial_value(
        income_statement,
        ["RevenueFromContractWithCustomerExcludingAssessedTax"],
        ["Revenue"]
    )

    cost_of_revenue = get_financial_value(
        income_statement,
        ["CostOfGoodsAndServicesSold"],
        ["Cost of Revenue"]
    )

    gross_profit = get_financial_value(
        income_statement,
        ["GrossProfit"],
        ["Gross Profit"]
    )

    operating_income = get_financial_value(
        income_statement,
        ["OperatingIncomeLoss"],
        ["Operating Income"]
    )

    net_income = get_financial_value(
        income_statement,
        ["NetIncomeLoss"],
        ["Net Income"]
    )

    # Calculate quick assets only when all three components are available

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

    # Calculate cash and short-term investment balance

    cash_and_securities = None

    if cash is not None and marketable_securities is not None:
        cash_and_securities = cash + marketable_securities

    # Calculate ratios

    ratios = [

        {
            "Category": "Liquidity",
            "Ratio": "Current Ratio",
            "Value": calculate_ratio(
                current_assets,
                current_liabilities
            ),
            "Percentage": False,
            "Formula": "Current Assets ÷ Current Liabilities"
        },

        {
            "Category": "Liquidity",
            "Ratio": "Quick Ratio",
            "Value": calculate_ratio(
                quick_assets,
                current_liabilities
            ),
            "Percentage": False,
            "Formula": "Cash + Marketable Securities + Receivables ÷ Current Liabilities"
        },

        {
            "Category": "Liquidity",
            "Ratio": "Cash Ratio",
            "Value": calculate_ratio(
                cash_and_securities,
                current_liabilities
            ),
            "Percentage": False,
            "Formula": "Cash + Current Marketable Securities ÷ Current Liabilities"
        },

        {
            "Category": "Profitability",
            "Ratio": "Gross Profit Margin",
            "Value": calculate_ratio(
                gross_profit,
                revenue
            ),
            "Percentage": True,
            "Formula": "Gross Profit ÷ Revenue"
        },

        {
            "Category": "Profitability",
            "Ratio": "Operating Profit Margin",
            "Value": calculate_ratio(
                operating_income,
                revenue
            ),
            "Percentage": True,
            "Formula": "Operating Income ÷ Revenue"
        },

        {
            "Category": "Profitability",
            "Ratio": "Net Profit Margin",
            "Value": calculate_ratio(
                net_income,
                revenue
            ),
            "Percentage": True,
            "Formula": "Net Income ÷ Revenue"
        },

        {
            "Category": "Profitability",
            "Ratio": "Return on Assets (ROA)",
            "Value": calculate_ratio(
                net_income,
                total_assets
            ),
            "Percentage": True,
            "Formula": "Net Income ÷ Total Assets"
        },

        {
            "Category": "Profitability",
            "Ratio": "Return on Equity (ROE)",
            "Value": calculate_ratio(
                net_income,
                equity
            ),
            "Percentage": True,
            "Formula": "Net Income ÷ Shareholders' Equity"
        },

        {
            "Category": "Efficiency",
            "Ratio": "Total Asset Turnover",
            "Value": calculate_ratio(
                revenue,
                total_assets
            ),
            "Percentage": False,
            "Formula": "Revenue ÷ Total Assets"
        },

        {
            "Category": "Efficiency",
            "Ratio": "Inventory Turnover",
            "Value": calculate_ratio(
                cost_of_revenue,
                inventory
            ),
            "Percentage": False,
            "Formula": "Cost of Revenue ÷ Inventory"
        },

        {
            "Category": "Solvency",
            "Ratio": "Liabilities-to-Equity",
            "Value": calculate_ratio(
                total_liabilities,
                equity
            ),
            "Percentage": False,
            "Formula": "Total Liabilities ÷ Shareholders' Equity"
        },

        {
            "Category": "Solvency",
            "Ratio": "Liabilities-to-Assets",
            "Value": calculate_ratio(
                total_liabilities,
                total_assets
            ),
            "Percentage": True,
            "Formula": "Total Liabilities ÷ Total Assets"
        }
    ]

    # Format results for the website

    for ratio in ratios:

        ratio["Result"] = format_ratio(
            ratio["Value"],
            ratio["Percentage"]
        )

    return pd.DataFrame(ratios)


# ==================================================
# ANALYSE COMPANY
# ==================================================

if st.button(
    "Analyse Company",
    type="primary",
    disabled=selected_company is None
):

    try:

        with st.spinner(
            "Retrieving SEC filings and financial statements..."
        ):

            cik = str(
                selected_company["cik_str"]
            ).zfill(10)

            filing = get_latest_10k(cik)

            if filing is None:

                st.error("No recent 10-K filing was found.")
                st.stop()

            company_facts = get_company_facts(cik)

            balance_sheet = build_balance_sheet(
                company_facts,
                filing
            )

            income_statement = build_income_statement(
                company_facts,
                filing
            )

        # ------------------------------------------
        # COMPANY INFORMATION
        # ------------------------------------------

        company_name = company_facts.get(
            "entityName",
            selected_company["title"]
        )

        st.success("Company data retrieved successfully!")

        st.header(company_name)

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Ticker",
            selected_company["ticker"]
        )

        col2.metric(
            "Latest 10-K filing",
            filing["filing_date"]
        )

        col3.metric(
            "Financial year end",
            filing["report_date"]
        )

        st.divider()

        # ------------------------------------------
        # FINANCIAL STATEMENTS AND RATIOS
        # ------------------------------------------

        balance_tab, income_tab, ratios_tab = st.tabs(
            [
                "Balance Sheet",
                "Income Statement",
                "Financial Ratios"
            ]
        )

        with balance_tab:

            st.subheader("Balance Sheet")

            st.caption(
                f"As at {filing['report_date']} | Latest 10-K"
            )

            if balance_sheet.empty:

                st.warning(
                    "No balance sheet figures were found."
                )

            else:

                st.dataframe(
                    format_statement(balance_sheet),
                    use_container_width=True,
                    hide_index=True
                )

                st.caption(
                    f"{len(balance_sheet)} financial statement items found."
                )

        with income_tab:

            st.subheader("Income Statement")

            st.caption(
                f"Financial year ended {filing['report_date']}"
            )

            if income_statement.empty:

                st.warning(
                    "No income statement figures were found."
                )

            else:

                st.dataframe(
                    format_statement(income_statement),
                    use_container_width=True,
                    hide_index=True
                )

                st.caption(
                    f"{len(income_statement)} financial statement items found."
                )

        with ratios_tab:

            st.subheader("Financial Ratio Analysis")

            st.write(
                "FinAnalyzer calculates key financial ratios using "
                "the figures extracted from the company's annual filing."
            )

            if balance_sheet.empty or income_statement.empty:

                st.warning(
                    "Both financial statements are required to calculate ratios."
                )

            else:

                ratios = build_financial_ratios(
                    balance_sheet,
                    income_statement
                )

                # Key ratio metrics

                key_ratios = [
                    "Current Ratio",
                    "Net Profit Margin",
                    "Return on Equity (ROE)"
                ]

                metric_columns = st.columns(3)

                for column, ratio_name in zip(
                    metric_columns,
                    key_ratios
                ):

                    result = ratios.loc[
                        ratios["Ratio"] == ratio_name,
                        "Result"
                    ].iloc[0]

                    column.metric(
                        ratio_name,
                        result
                    )

                st.divider()

                # Display ratios by category

                categories = [
                    "Liquidity",
                    "Profitability",
                    "Efficiency",
                    "Solvency"
                ]

                for category in categories:

                    st.markdown(f"### {category}")

                    category_ratios = ratios[
                        ratios["Category"] == category
                    ]

                    st.dataframe(
                        category_ratios[
                            [
                                "Ratio",
                                "Result",
                                "Formula"
                            ]
                        ],
                        use_container_width=True,
                        hide_index=True
                    )

                st.caption(
                    "ROA, ROE, total asset turnover and inventory turnover "
                    "currently use year-end balance sheet figures rather "
                    "than average balances. Comparative-year averages can "
                    "be added in a later improvement."
                )

        # ------------------------------------------
        # BALANCE SHEET VALIDATION
        # ------------------------------------------

        st.divider()

        st.subheader("Balance Sheet Validation")

        st.write(
            "FinAnalyzer checks whether the reported balance sheet "
            "figures satisfy key accounting relationships."
        )

        validation = validate_balance_sheet(balance_sheet)

        if validation.empty:

            st.warning(
                "Unable to perform balance sheet validation."
            )

        else:

            for _, check in validation.iterrows():

                status = check["Status"]
                check_name = check["Accounting Check"]
                calculation = check["Calculation"]

                if status == "PASS":

                    st.success(
                        f"✓ {check_name}: {calculation}"
                    )

                elif status == "INFERRED":

                    st.info(
                        f"ℹ️ {check_name}: {calculation} "
                        "(Noncurrent figure inferred, not separately reported.)"
                    )

                elif status == "CHECK":

                    difference = check["Difference"]

                    st.warning(
                        f"Check {check_name}: {calculation} "
                        f"— Difference: ${difference:,.0f}"
                    )

                else:

                    st.info(
                        f"{check_name}: Not enough reported figures to test."
                    )

        # ------------------------------------------
        # SOURCE
        # ------------------------------------------

        st.divider()

        st.caption(
            "Source: SEC EDGAR Company Facts and company filings. "
            "Figures are retrieved from reported XBRL data."
        )

    except Exception as e:

        st.error("Unable to analyse this company.")
        st.exception(e)
