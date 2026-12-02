
import streamlit as st
import pandas as pd

from sec_data import (
    get_latest_10k,
    get_company_facts
)

from financial_analysis import (
    build_balance_sheet,
    build_income_statement
)

from financial_summary import build_headline_metrics


# ==================================================
# RETRIEVE COMPARISON COMPANY DATA
# ==================================================

@st.cache_data(ttl=3600)
def load_comparison_data(cik):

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

    return (
        filing,
        balance_sheet,
        income_statement,
        headline_metrics
    )


# ==================================================
# FINANCIAL FIGURE EXTRACTION
# ==================================================

def normalise_text(value):

    import re

    return re.sub(
        r"[^a-z0-9]",
        "",
        str(value).lower()
    )


def get_fact_value(data, candidate_tags, candidate_labels):

    if data is None or data.empty:
        return None

    if "XBRL Tag" in data.columns:

        for candidate in candidate_tags:

            target = normalise_text(candidate)

            for _, row in data.iterrows():

                actual = normalise_text(row["XBRL Tag"])

                if actual == target or actual.endswith(target):

                    try:
                        return float(row["Value"])
                    except (ValueError, TypeError):
                        pass

    if "Financial Statement Item" in data.columns:

        for candidate in candidate_labels:

            target = normalise_text(candidate)

            for _, row in data.iterrows():

                actual = normalise_text(
                    row["Financial Statement Item"]
                )

                if actual == target:

                    try:
                        return float(row["Value"])
                    except (ValueError, TypeError):
                        pass

    return None


def get_financial_figures(balance_sheet, income_statement):

    return {
        "Total Assets": get_fact_value(
            balance_sheet,
            ["Assets"],
            ["Total Assets"]
        ),

        "Total Liabilities": get_fact_value(
            balance_sheet,
            ["Liabilities"],
            ["Total Liabilities"]
        ),

        "Total Equity": get_fact_value(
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
        ),

        "Revenue": get_fact_value(
            income_statement,
            [
                "RevenueFromContractWithCustomerExcludingAssessedTax",
                "SalesRevenueNet",
                "Revenues"
            ],
            ["Revenue", "Total Revenue", "Net Sales"]
        ),

        "Net Income": get_fact_value(
            income_statement,
            ["NetIncomeLoss"],
            ["Net Income"]
        )
    }


# ==================================================
# DIVERGING BAR CHART
# ==================================================

def display_diverging_chart(
    data,
    metric_column,
    value_column,
    company_a,
    company_b,
    number_format="number"
):

    if data.empty:
        st.info("There is no comparable data available for this chart.")
        return

    chart_data = data.copy()

    chart_data = chart_data.dropna(
        subset=[value_column]
    )

    if chart_data.empty:
        st.info("There are no available values to compare.")
        return

    rows = []

    for _, row in chart_data.iterrows():

        metric = row[metric_column]

        value_a = row.get(company_a)
        value_b = row.get(company_b)

        if pd.notna(value_a):

            rows.append({
                "Metric": metric,
                "Company": company_a,
                "PlotValue": -abs(float(value_a)),
                "ActualValue": float(value_a)
            })

        if pd.notna(value_b):

            rows.append({
                "Metric": metric,
                "Company": company_b,
                "PlotValue": abs(float(value_b)),
                "ActualValue": float(value_b)
            })

    plot_data = pd.DataFrame(rows)

    if plot_data.empty:
        st.info("There are no available values to compare.")
        return

    maximum = max(
        abs(plot_data["PlotValue"]).max(),
        0.01
    )

    axis_limit = maximum * 1.2

    if number_format == "billions":
        tooltip_format = "$,.2f"
        axis_format = "$,.2f"

    elif number_format == "percentage":
        tooltip_format = ".2f"
        axis_format = ".2f"

    else:
        tooltip_format = ".2f"
        axis_format = ".2f"

    chart_spec = {
        "width": "container",
        "height": max(160, len(chart_data) * 48),

        "layer": [
            {
                "mark": {
                    "type": "bar",
                    "cornerRadius": 4
                },

                "encoding": {
                    "y": {
                        "field": "Metric",
                        "type": "nominal",
                        "sort": None,
                        "axis": {
                            "title": None,
                            "labelColor": "#ffffff",
                            "labelFontSize": 12
                        }
                    },

                    "x": {
                        "field": "PlotValue",
                        "type": "quantitative",
                        "scale": {
                            "domain": [-axis_limit, axis_limit]
                        },
                        "axis": {
                            "title": None,
                            "format": axis_format,
                            "labelColor": "#ffffff",
                            "gridColor": "#426482",
                            "tickColor": "#426482"
                        }
                    },

                    "color": {
                        "field": "Company",
                        "type": "nominal",
                        "scale": {
                            "domain": [company_a, company_b],
                            "range": ["#70c5f5", "#f4a261"]
                        },
                        "legend": {
                            "title": None,
                            "labelColor": "#ffffff",
                            "orient": "top"
                        }
                    },

                    "tooltip": [
                        {
                            "field": "Company",
                            "type": "nominal",
                            "title": "Company"
                        },
                        {
                            "field": "Metric",
                            "type": "nominal",
                            "title": "Metric"
                        },
                        {
                            "field": "ActualValue",
                            "type": "quantitative",
                            "title": "Actual value",
                            "format": tooltip_format
                        }
                    ]
                }
            },

            {
                "mark": {
                    "type": "rule",
                    "color": "#ffffff",
                    "strokeWidth": 2
                },

                "encoding": {
                    "x": {
                        "datum": 0,
                        "type": "quantitative"
                    }
                }
            }
        ],

        "data": {
            "values": plot_data.to_dict("records")
        },

        "config": {
            "background": "#071d30",
            "view": {
                "stroke": None
            }
        }
    }

    st.vega_lite_chart(
        chart_spec,
        use_container_width=True
    )


# ==================================================
# DISPLAY COMPANY COMPARISON
# ==================================================

def display_company_comparison(companies_df, calculate_ratios):

    st.markdown("# ⚖️ Company Comparison")

    st.caption(
        "Compare two companies using their latest available "
        "annual SEC Form 10-K filings."
    )

    # UPDATED: Darker blue-grey explanatory text.

    st.markdown(
        """
        <div style="
            color: #b9d5e9;
            font-size: 14px;
            line-height: 1.6;
            margin-bottom: 16px;
        ">
            Company 1 is displayed on the left of the central zero line.
            Company 2 is displayed on the right. The direction indicates
            which company is being compared, not whether a figure is good
            or bad.
        </div>
        """,
        unsafe_allow_html=True
    )

    # --------------------------------------------------
    # PREPARE COMPANY LIST
    # --------------------------------------------------

    companies = companies_df.copy()

    companies["ticker"] = companies["ticker"].astype(str)
    companies["title"] = companies["title"].astype(str)

    companies["cik_normalised"] = (
        companies["cik_str"]
        .astype(str)
        .str.replace(r"\.0$", "", regex=True)
        .str.zfill(10)
    )

    companies = companies.drop_duplicates(
        subset=["cik_normalised"]
    )

    company_lookup = {}

    for _, row in companies.iterrows():

        label = (
            f"{row['title']} ({row['ticker']})"
        )

        company_lookup[label] = row.to_dict()

    company_options = list(company_lookup.keys())

    if len(company_options) < 2:

        st.error(
            "At least two companies are required for comparison."
        )

        return

    # --------------------------------------------------
    # COMPANY SELECTORS
    # --------------------------------------------------

    st.markdown("### Select the companies")

    col1, col2 = st.columns(2)

    with col1:

        company_a_label = st.selectbox(
            "Company 1 — left side",
            options=company_options,
            key="comparison_company_a"
        )

    with col2:

        available_company_b = [
            option for option in company_options
            if option != company_a_label
        ]

        company_b_label = st.selectbox(
            "Company 2 — right side",
            options=available_company_b,
            key="comparison_company_b"
        )

    company_a = company_lookup[company_a_label]
    company_b = company_lookup[company_b_label]

    st.divider()

    # --------------------------------------------------
    # LOAD COMPANY DATA
    # --------------------------------------------------

    company_data = {}

    try:

        with st.spinner(
            "Retrieving the latest annual SEC filings..."
        ):

            for label, company in [
                (company_a_label, company_a),
                (company_b_label, company_b)
            ]:

                cik = company["cik_normalised"]

                company_data[label] = load_comparison_data(cik)

    except Exception as error:

        st.error(
            f"Unable to retrieve comparison data: {error}"
        )

        st.caption(
            "Check whether both companies have an available "
            "annual SEC Form 10-K filing."
        )

        return

    filing_a, balance_a, income_a, headline_a = company_data[
        company_a_label
    ]

    filing_b, balance_b, income_b, headline_b = company_data[
        company_b_label
    ]

    # --------------------------------------------------
    # REPORTING DATES
    # --------------------------------------------------

    st.markdown("### Reporting periods")

    date_col1, date_col2 = st.columns(2)

    with date_col1:

        st.markdown(f"**{company_a_label}**")

        st.metric(
            "Financial reporting date",
            filing_a.get("report_date", "N/A")
        )

        st.caption(
            f"SEC filing date: {filing_a.get('filing_date', 'N/A')}"
        )

    with date_col2:

        st.markdown(f"**{company_b_label}**")

        st.metric(
            "Financial reporting date",
            filing_b.get("report_date", "N/A")
        )

        st.caption(
            f"SEC filing date: {filing_b.get('filing_date', 'N/A')}"
        )

    report_date_a = filing_a.get("report_date")
    report_date_b = filing_b.get("report_date")

    if report_date_a != report_date_b:

        st.warning(
            "These companies have different financial reporting dates. "
            "The comparison uses each company's latest available annual "
            "filing, so the reporting periods may not be directly aligned."
        )

        # UPDATED: Display the reporting-date explanation in blue-grey.

        st.markdown(
            """
            <div style="
                color: #b9d5e9;
                font-size: 14px;
                line-height: 1.6;
                margin-top: -12px;
                margin-bottom: 16px;
            ">
                These companies have different financial reporting dates.
                The comparison uses each company's latest available annual
                filing, so the reporting periods may not be directly aligned.
            </div>
            """,
            unsafe_allow_html=True
        )

    else:

        st.success(
            "Both companies have the same financial reporting date."
        )

    st.divider()

    # --------------------------------------------------
    # FINANCIAL FIGURES
    # --------------------------------------------------

    st.markdown("## Financial Statement Comparison")

    st.caption(
        "Amounts are displayed in US dollars (billions). "
        "Company 1 extends left; Company 2 extends right."
    )

    figures_a = get_financial_figures(
        balance_a,
        income_a
    )

    figures_b = get_financial_figures(
        balance_b,
        income_b
    )

    financial_rows = []

    for metric in figures_a:

        value_a = figures_a.get(metric)
        value_b = figures_b.get(metric)

        financial_rows.append({
            "Financial Metric": metric,

            company_a_label: (
                value_a / 1_000_000_000
                if value_a is not None else None
            ),

            company_b_label: (
                value_b / 1_000_000_000
                if value_b is not None else None
            )
        })

    financial_comparison = pd.DataFrame(
        financial_rows
    )

    display_diverging_chart(
        financial_comparison,
        "Financial Metric",
        company_a_label,
        company_a_label,
        company_b_label,
        "billions"
    )

    st.markdown("### Exact financial figures")

    financial_table = financial_comparison.copy()

    for label in [company_a_label, company_b_label]:

        financial_table[label] = financial_table[label].apply(
            lambda value: (
                f"${value:,.3f}bn"
                if pd.notna(value)
                else "N/A"
            )
        )

    st.dataframe(
        financial_table,
        use_container_width=True,
        hide_index=True
    )

    st.divider()

    # --------------------------------------------------
    # FINANCIAL RATIOS
    # --------------------------------------------------

    st.markdown("## Financial Ratio Comparison")

    st.caption(
        "The same 11 financial ratios used in the main dashboard "
        "are calculated for both companies."
    )

    ratios_a = calculate_ratios(
        balance_a,
        income_a
    )

    ratios_b = calculate_ratios(
        balance_b,
        income_b
    )

    ratio_comparison = ratios_a[
        ["Category", "Ratio", "Format", "Formula", "Value"]
    ].merge(
        ratios_b[["Ratio", "Value"]],
        on="Ratio",
        how="outer",
        suffixes=("_A", "_B")
    )

    ratio_comparison = ratio_comparison.rename(
        columns={
            "Value_A": company_a_label,
            "Value_B": company_b_label
        }
    )

    categories = [
        "Liquidity",
        "Profitability",
        "Efficiency",
        "Solvency"
    ]

    for category in categories:

        category_data = ratio_comparison[
            ratio_comparison["Category"] == category
        ].copy()

        if category_data.empty:
            continue

        st.markdown(f"### {category}")

        st.caption(
            {
                "Liquidity": "Ability to meet short-term obligations.",
                "Profitability": "Ability to generate profit.",
                "Efficiency": "How effectively the company uses its assets.",
                "Solvency": "Ability to meet long-term obligations."
            }[category]
        )

        # Separate percentage and multiple ratios.
        # This avoids mixing incompatible measurement units.

        for ratio_format, format_label in [
            ("%", "Percentage ratios"),
            ("x", "Multiple ratios")
        ]:

            chart_data = category_data[
                category_data["Format"] == ratio_format
            ].copy()

            if chart_data.empty:
                continue

            st.markdown(f"**{format_label}**")

            chart_data["Chart Metric"] = chart_data["Ratio"]

            if ratio_format == "%":

                chart_data[company_a_label] = (
                    chart_data[company_a_label] * 100
                )

                chart_data[company_b_label] = (
                    chart_data[company_b_label] * 100
                )

            display_diverging_chart(
                chart_data,
                "Chart Metric",
                company_a_label,
                company_a_label,
                company_b_label,
                "percentage" if ratio_format == "%" else "number"
            )

        # --------------------------------------------------
        # EXACT RATIO TABLE
        # --------------------------------------------------

        table = category_data[
            [
                "Ratio",
                company_a_label,
                company_b_label,
                "Formula"
            ]
        ].copy()

        # FIX: Make company columns capable of holding formatted text.
        # This prevents Pandas from raising a TypeError when strings
        # such as "12.50%" or "1.25x" replace numeric values.

        table[company_a_label] = table[
            company_a_label
        ].astype("object")

        table[company_b_label] = table[
            company_b_label
        ].astype("object")

        for _, row in category_data.iterrows():

            ratio_name = row["Ratio"]
            ratio_format = row["Format"]

            for label in [company_a_label, company_b_label]:

                value = row[label]

                if pd.isna(value):

                    formatted = "N/A"

                elif ratio_format == "%":

                    formatted = f"{value * 100:.2f}%"

                else:

                    formatted = f"{value:.2f}x"

                table.loc[
                    table["Ratio"] == ratio_name,
                    label
                ] = formatted

        st.dataframe(
            table,
            use_container_width=True,
            hide_index=True
        )

        st.markdown("")

    st.divider()

    st.caption(
        "Source: SEC EDGAR Company Facts and each company's latest "
        "available annual Form 10-K. Financial ratios are calculated "
        "using the same formulas as the main FinAnalyzer dashboard."
    )
