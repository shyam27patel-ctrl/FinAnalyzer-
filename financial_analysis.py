
import pandas as pd

from xbrl_taxonomy import get_usable_balance_sheet_tags


# ==================================================
# INCOME STATEMENT TAG MAPPINGS
# ==================================================

INCOME_STATEMENT_TAGS = {
    "Revenue": [
        "RevenueFromContractWithCustomerExcludingAssessedTax",
        "SalesRevenueNet",
        "Revenues"
    ],
    "Cost of Revenue": [
        "CostOfGoodsAndServicesSold",
        "CostOfRevenue",
        "CostOfGoodsSold"
    ],
    "Gross Profit": [
        "GrossProfit"
    ],
    "Research and Development": [
        "ResearchAndDevelopmentExpense"
    ],
    "Selling, General and Administrative": [
        "SellingGeneralAndAdministrativeExpense",
        "SellingAndMarketingExpense"
    ],
    "Total Operating Expenses": [
        "OperatingExpenses"
    ],
    "Operating Income": [
        "OperatingIncomeLoss"
    ],
    "Non-Operating Income": [
        "NonoperatingIncomeExpense"
    ],
    "Income Before Tax": [
        "IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest",
        "IncomeLossFromContinuingOperationsBeforeIncomeTaxesMinorityInterestAndIncomeLossFromEquityMethodInvestments"
    ],
    "Income Tax Expense": [
        "IncomeTaxExpenseBenefit"
    ],
    "Net Income": [
        "NetIncomeLoss"
    ],
    "Basic EPS": [
        "EarningsPerShareBasic"
    ],
    "Diluted EPS": [
        "EarningsPerShareDiluted"
    ]
}


# ==================================================
# SEC FACT EXTRACTION
# ==================================================

def get_us_gaap_facts(company_facts):

    return company_facts.get("facts", {}).get("us-gaap", {})


def find_financial_fact(
    company_facts,
    filing,
    candidate_tags,
    statement_type
):

    from datetime import date

    gaap_facts = get_us_gaap_facts(company_facts)

    report_date = filing["report_date"]
    accession = filing["accession_number"]

    for tag in candidate_tags:

        if tag not in gaap_facts:
            continue

        fact = gaap_facts[tag]

        for unit, records in fact.get("units", {}).items():

            matching_records = []

            for record in records:

                if record.get("end") != report_date:
                    continue

                if record.get("accn") != accession:
                    continue

                if record.get("form") != "10-K":
                    continue

                # Balance sheet: point-in-time figures
                if statement_type == "instant":

                    if "start" in record:
                        continue

                    matching_records.append(record)

                # Income statement: annual figures
                elif statement_type == "duration":

                    start_date = record.get("start")

                    if not start_date:
                        continue

                    start = date.fromisoformat(start_date)
                    end = date.fromisoformat(report_date)

                    duration = (end - start).days

                    if 300 <= duration <= 380:
                        matching_records.append(record)

            if matching_records:

                if statement_type == "duration":

                    matching_records.sort(
                        key=lambda x: abs(
                            (
                                date.fromisoformat(x["end"])
                                - date.fromisoformat(x["start"])
                            ).days - 365
                        )
                    )

                else:

                    matching_records.sort(
                        key=lambda x: x.get("filed", ""),
                        reverse=True
                    )

                selected = matching_records[0]

                return {
                    "value": selected["val"],
                    "tag": tag,
                    "unit": unit
                }

    return None


# ==================================================
# BUILD DYNAMIC BALANCE SHEET
# ==================================================

def build_balance_sheet(company_facts, filing):

    rows = []

    gaap_facts = get_us_gaap_facts(company_facts)

    # Load the official taxonomy balance sheet tags
    taxonomy_tags = get_usable_balance_sheet_tags()

    for _, concept in taxonomy_tags.iterrows():

        tag = concept["Tag"]

        # Only check concepts actually reported by the company
        if tag not in gaap_facts:
            continue

        result = find_financial_fact(
            company_facts,
            filing,
            [tag],
            "instant"
        )

        if result is None:
            continue

        rows.append({
            "Category": concept["Category"],
            "Financial Statement Item": (
                concept["Label"]
                if pd.notna(concept["Label"])
                else tag
            ),
            "Value": result["value"],
            "XBRL Tag": result["tag"],
            "Unit": result["unit"]
        })

    balance_sheet = pd.DataFrame(rows)

    if not balance_sheet.empty:

        # Remove any duplicate XBRL concepts
        balance_sheet = balance_sheet.drop_duplicates(
            subset=["XBRL Tag"]
        )

        # Sort into balance sheet categories
        category_order = [
            "Current Assets",
            "Noncurrent Assets",
            "Total Assets",
            "Current Liabilities",
            "Noncurrent Liabilities",
            "Total Liabilities",
            "Temporary Equity",
            "Redeemable Noncontrolling Interests",
            "Noncontrolling Interests",
            "Equity",
            "Partnership and Member Equity",
            "Total Liabilities and Equity",
            "Other / Specialist"
        ]

        balance_sheet["Category Order"] = (
            balance_sheet["Category"].map(
                {
                    category: index
                    for index, category in enumerate(category_order)
                }
            ).fillna(len(category_order))
        )

        balance_sheet = (
            balance_sheet
            .sort_values(
                ["Category Order", "Financial Statement Item"]
            )
            .drop(columns=["Category Order"])
            .reset_index(drop=True)
        )

    return balance_sheet


# ==================================================
# BUILD INCOME STATEMENT
# ==================================================

def build_income_statement(company_facts, filing):

    rows = []

    for label, tags in INCOME_STATEMENT_TAGS.items():

        result = find_financial_fact(
            company_facts,
            filing,
            tags,
            "duration"
        )

        if result is None:
            continue

        rows.append({
            "Financial Statement Item": label,
            "Value": result["value"],
            "XBRL Tag": result["tag"],
            "Unit": result["unit"]
        })

    return pd.DataFrame(rows)
