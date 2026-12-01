
import streamlit as st
import pandas as pd

from sec_data import (
    get_company_cik,
    get_latest_10k,
    get_company_facts
)

from financial_analysis import (
    build_balance_sheet,
    build_income_statement
)


# ==========================================
# PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="FinAnalyzer",
    page_icon="📊",
    layout="wide"
)


# ==========================================
# WEBSITE HEADER
# ==========================================

st.title("📊 FinAnalyzer")

st.markdown(
    """
    ### Financial Statement Analysis Platform

    Analyse publicly listed US companies using financial
    information retrieved directly from SEC EDGAR.
    """
)

st.divider()


# ==========================================
# COMPANY SEARCH
# ==========================================

st.subheader("Company Search")

ticker = st.text_input(
    "Enter company ticker",
    placeholder="e.g. AAPL, MSFT, AMZN"
)

search_button = st.button(
    "Analyse Company",
    type="primary"
)


# ==========================================
# FINANCIAL STATEMENT EXTRACTION
# ==========================================

if search_button:

    if not ticker.strip():

        st.warning("Please enter a company ticker.")

    else:

        try:

            with st.spinner("Retrieving company financial data..."):

                # Find company CIK
                cik = get_company_cik(ticker)

                if not cik:
                    st.error("Company ticker not found.")
                    st.stop()

                # Retrieve latest annual filing
                filing = get_latest_10k(cik)

                if not filing:
                    st.error("No annual 10-K filing found.")
                    st.stop()

                # Retrieve SEC financial facts
                company_facts = get_company_facts(cik)

                # Build financial statements
                balance_sheet = build_balance_sheet(
                    company_facts,
                    filing
                )

                income_statement = build_income_statement(
                    company_facts,
                    filing
                )

            # ==================================
            # COMPANY INFORMATION
            # ==================================

            st.success("Company data retrieved successfully!")

            st.subheader(ticker.upper())

            col1, col2, col3 = st.columns(3)

            col1.metric("SEC CIK", cik)
            col2.metric("Filing Date", filing["filing_date"])
            col3.metric("Financial Year End", filing["report_date"])

            st.divider()

            # ==================================
            # BALANCE SHEET
            # ==================================

            st.header("Balance Sheet")

            if not balance_sheet.empty:

                st.dataframe(
                    balance_sheet[
                        ["Financial Statement Item", "Value", "Unit"]
                    ],
                    use_container_width=True,
                    hide_index=True
                )

            else:

                st.warning("No balance sheet data found.")

            st.divider()

            # ==================================
            # INCOME STATEMENT
            # ==================================

            st.header("Income Statement")

            if not income_statement.empty:

                st.dataframe(
                    income_statement[
                        ["Financial Statement Item", "Value", "Unit"]
                    ],
                    use_container_width=True,
                    hide_index=True
                )

            else:

                st.warning("No income statement data found.")

        except Exception as e:

            st.error(
                f"An error occurred while retrieving company data: {e}"
            )


# ==========================================
# FOOTER
# ==========================================

st.divider()

st.caption(
    "FinAnalyzer | Financial information sourced from SEC EDGAR. "
    "For educational and informational purposes."
)
