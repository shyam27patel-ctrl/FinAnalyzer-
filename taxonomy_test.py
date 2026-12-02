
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

    # Support alternative column names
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

    companies_df["ticker"] = (
        companies_df["ticker"].astype(str)
    )

    companies_df["title"] = (
        companies_df["title"].astype(str)
    )

    # Exact ticker search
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

        # Balance sheet totals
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

        # Income statement subtotals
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
# BALANCE SHEET
# ==================================================

def display_balance_sheet(balance_sheet):

    st.markdown("## Balance Sheet")

    category_groups = [

        (
            "Current Assets",
            ["Current Assets"]
        ),

        (
            "Non-Current Assets",
            ["Noncurrent Assets", "Non-Current Assets"]
        ),

        (
            "Current Liabilities",
            ["Current Liabilities"]
        ),

        (
            "Non-Current Liabilities",
            ["Noncurrent Liabilities", "Non-Current Liabilities"]
        ),

        (
            "Shareholders' Equity",
            ["Equity", "Stockholders' Equity"]
        )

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

    # Display any remaining categories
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

    st.markdown("## Income Statement")

    sections = [

        (
            "Revenue",
            ["Revenue"]
        ),

        (
            "Cost of Sales",
            [
                "Cost of Revenue",
                "Cost of Goods and Services Sold"
            ]
        ),

        (
            "Gross Profit",
            ["Gross Profit"]
        ),

        (
            "Operating Expenses",
            [
                "Research and Development",
                "Selling, General and Administrative",
                "Total Operating Expenses",
                "Operating Expenses"
            ]
        ),

        (
            "Operating Income",
            ["Operating Income"]
        ),

        (
            "Non-Operating Items",
            [
                "Other Income/(Expense), Net",
                "Non-Operating Income/Expense"
            ]
        ),

        (
            "Income Before Tax",
            ["Income Before Tax"]
        ),

        (
            "Income Tax and Net Income",
            [
                "Income Tax Expense",
                "Net Income"
            ]
        ),

        (
            "Earnings Per Share",
            [
                "Earnings Per Share - Basic",
                "Earnings Per Share - Diluted",
                "EPS Basic",
                "EPS Diluted"
            ]
        )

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

    # Display remaining items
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
        # FINANCIAL STATEMENT TABS
        # ------------------------------------------

        balance_tab, income_tab = st.tabs(
            [
                "Balance Sheet",
                "Income Statement"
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
