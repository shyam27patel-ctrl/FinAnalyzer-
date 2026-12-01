
import pandas as pd


# ==========================================
# FINANCIAL STATEMENT TAG MAPPINGS
# ==========================================

BALANCE_SHEET_TAGS = {
    "Cash and Cash Equivalents": [
        "CashAndCashEquivalentsAtCarryingValue",
        "CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents"
    ],
    "Short-Term Investments": [
        "ShortTermInvestments",
        "AvailableForSaleSecuritiesCurrent"
    ],
    "Accounts Receivable": [
        "AccountsReceivableNetCurrent",
        "ReceivablesNetCurrent"
    ],
    "Inventory": [
        "InventoryNet"
    ],
    "Other Current Assets": [
        "OtherCurrentAssets"
    ],
    "Total Current Assets": [
        "AssetsCurrent"
    ],
    "Property, Plant and Equipment": [
        "PropertyPlantAndEquipmentNet"
    ],
    "Operating Lease Assets": [
        "OperatingLeaseRightOfUseAsset"
    ],
    "Goodwill": [
        "Goodwill"
    ],
    "Other Non-Current Assets": [
        "OtherAssetsNoncurrent"
    ],
    "Total Assets": [
        "Assets"
    ],
    "Accounts Payable": [
        "AccountsPayableCurrent"
    ],
    "Accrued Liabilities": [
        "AccruedLiabilitiesCurrent"
    ],
    "Short-Term Debt": [
        "ShortTermBorrowings",
        "ShortTermDebtCurrent",
        "LongTermDebtCurrent"
    ],
    "Total Current Liabilities": [
        "LiabilitiesCurrent"
    ],
    "Long-Term Debt": [
        "LongTermDebtNoncurrent",
        "LongTermDebt"
    ],
    "Other Non-Current Liabilities": [
        "OtherLiabilitiesNoncurrent"
    ],
    "Total Liabilities": [
        "Liabilities"
    ],
    "Stockholders' Equity": [
        "StockholdersEquity"
    ],
    "Total Liabilities and Equity": [
        "LiabilitiesAndStockholdersEquity"
    ]
}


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


# ==========================================
# SEC FACT EXTRACTION
# ==========================================

def get_us_gaap_facts(company_facts):
    """Return the US GAAP facts from SEC Company Facts."""

    return company_facts.get("facts", {}).get("us-gaap", {})


def find_financial_fact(
    company_facts,
    filing,
    candidate_tags,
    statement_type
):
    """
    Find a financial fact from the latest 10-K.

    Balance sheet: instant facts.
    Income statement: annual duration facts.
    """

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

                # Balance sheet facts are measured at a date.
                if statement_type == "instant":

                    if "start" in record:
                        continue

                    matching_records.append(record)

                # Income statement facts cover a period.
                elif statement_type == "duration":

                    start_date = record.get("start")

                    if not start_date:
                        continue

                    from datetime import date

                    start = date.fromisoformat(start_date)
                    end = date.fromisoformat(report_date)

                    duration = (end - start).days

                    if 300 <= duration <= 380:
                        matching_records.append(record)

            if matching_records:

                # Prefer the duration closest to one year.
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


# ==========================================
# BUILD BALANCE SHEET
# ==========================================

def build_balance_sheet(company_facts, filing):

    rows = []

    for label, tags in BALANCE_SHEET_TAGS.items():

        result = find_financial_fact(
            company_facts,
            filing,
            tags,
            "instant"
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


# ==========================================
# BUILD INCOME STATEMENT
# ==========================================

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
