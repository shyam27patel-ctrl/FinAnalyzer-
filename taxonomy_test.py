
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
    "annual financial statements."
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
        # FINANCIAL STATEMENTS
        # ------------------------------------------

        balance_tab, income_tab = st.tabs(
            ["Balance Sheet", "Income Statement"]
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
