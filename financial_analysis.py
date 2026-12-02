
import pandas as pd

from datetime import date
from xbrl_taxonomy import get_usable_balance_sheet_tags


# ==================================================
# INCOME STATEMENT TAGS
# ==================================================

INCOME_STATEMENT_TAGS = {
    "Revenue": [
        "RevenueFromContractWithCustomerExcludingAssessedTax",
        "Revenues",
        "SalesRevenueNet",
        "SalesRevenueGoodsNet",
    ],
    "Cost of Revenue": [
        "CostOfRevenue",
        "CostOfGoodsAndServicesSold",
        "CostOfGoodsSold",
    ],
    "Gross Profit": ["GrossProfit"],
    "Research and Development": [
        "ResearchAndDevelopmentExpense",
    ],
    "Selling, General and Administrative": [
        "SellingGeneralAndAdministrativeExpense",
    ],
    "Operating Income": ["OperatingIncomeLoss"],
    "Interest Expense": [
        "InterestExpenseNonOperating",
        "InterestAndDebtExpense",
    ],
    "Other Non-Operating Income": [
        "OtherNonoperatingIncomeExpense",
        "NonoperatingIncomeExpense",
    ],
    "Income Before Tax": [
        "IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest",
        "IncomeLossFromContinuingOperationsBeforeIncomeTaxesMinorityInterestAndIncomeLossFromEquityMethodInvestments",
        "IncomeLossFromContinuingOperationsBeforeIncomeTaxes",
    ],
    "Income Tax Expense": ["IncomeTaxExpenseBenefit"],
    "Net Income": ["NetIncomeLoss", "ProfitLoss"],
    "Earnings Per Share - Basic": ["EarningsPerShareBasic"],
    "Earnings Per Share - Diluted": ["EarningsPerShareDiluted"],
}


# ==================================================
# DISPLAY LABELS
# ==================================================

DISPLAY_LABELS = {
    "Assets": "Total Assets",
    "AssetsCurrent": "Total Current Assets",
    "AssetsNoncurrent": "Total Noncurrent Assets",
    "Liabilities": "Total Liabilities",
    "LiabilitiesCurrent": "Total Current Liabilities",
    "LiabilitiesNoncurrent": "Total Noncurrent Liabilities",
    "StockholdersEquity": "Total Shareholders' Equity",
    "LiabilitiesAndStockholdersEquity": "Total Liabilities and Equity",
    "CashAndCashEquivalentsAtCarryingValue": "Cash and Cash Equivalents",
    "CashCashEquivalentsAndShortTermInvestments": "Cash, Cash Equivalents, and Short-Term Investments",
    "AccountsReceivableNetCurrent": "Accounts Receivable, Net",
    "InventoryNet": "Inventory, Net",
    "ShortTermInvestments": "Short-Term Investments",
    "Goodwill": "Goodwill, Ending Balance",
    "PropertyPlantAndEquipmentNet": "Property, Plant and Equipment, Net",
    "PropertyPlantAndEquipmentGross": "Property, Plant and Equipment, Gross",
    "OperatingLeaseRightOfUseAsset": "Operating Lease, Right-of-Use Asset",
    "RetainedEarningsAccumulatedDeficit": "Retained Earnings",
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

                if statement_type == "instant":

                    if "start" in record:
                        continue

                    matching_records.append(record)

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
# BUILD BALANCE SHEET
# ==================================================

def build_balance_sheet(company_facts, filing):

    rows = []

    usable_tags = get_usable_balance_sheet_tags()

    for _, taxonomy_row in usable_tags.iterrows():

        tag = taxonomy_row["Tag"]
        category = taxonomy_row["Category"]

        result = find_financial_fact(
            company_facts,
            filing,
            [tag],
            "instant"
        )

        if result is None:
            continue

        taxonomy_label = taxonomy_row.get("Label")

        label = DISPLAY_LABELS.get(
            tag,
            taxonomy_label if pd.notna(taxonomy_label) else tag
        )

        rows.append({
            "Category": category,
            "Financial Statement Item": label,
            "Value": result["value"],
            "XBRL Tag": result["tag"],
            "Unit": result["unit"]
        })

    columns = [
        "Category",
        "Financial Statement Item",
        "Value",
        "XBRL Tag",
        "Unit"
    ]

    if not rows:
        return pd.DataFrame(columns=columns)

    balance_sheet = pd.DataFrame(rows)

    balance_sheet = balance_sheet.drop_duplicates(
        subset=["XBRL Tag"]
    )

    balance_sheet = balance_sheet.sort_values(
        by=["Category", "Financial Statement Item"]
    ).reset_index(drop=True)

    return balance_sheet


# ==================================================
# BUILD INCOME STATEMENT
# ==================================================

def build_income_statement(company_facts, filing):

    rows = []

    for display_name, candidate_tags in INCOME_STATEMENT_TAGS.items():

        result = find_financial_fact(
            company_facts,
            filing,
            candidate_tags,
            "duration"
        )

        if result is None:
            continue

        rows.append({
            "Financial Statement Item": display_name,
            "Value": result["value"],
            "XBRL Tag": result["tag"],
            "Unit": result["unit"]
        })

    return pd.DataFrame(rows)


# ==================================================
# VALIDATE BALANCE SHEET
# ==================================================

def validate_balance_sheet(balance_sheet):

    tolerance = 1_000_000
    results = []

    def get_value(tag):

        rows = balance_sheet[
            balance_sheet["XBRL Tag"] == tag
        ]

        if rows.empty:
            return None

        return float(rows.iloc[0]["Value"])

    def add_check(
        name,
        calculation,
        actual,
        expected,
        status=None
    ):

        difference = actual - expected

        if status is None:
            status = (
                "PASS"
                if abs(difference) <= tolerance
                else "CHECK"
            )

        results.append({
            "Accounting Check": name,
            "Calculation": calculation,
            "Difference": difference,
            "Status": status
        })

    def unavailable(name):

        results.append({
            "Accounting Check": name,
            "Calculation": "Required figures not available",
            "Difference": None,
            "Status": "Unavailable"
        })

    # ------------------------------------------
    # GET REPORTED TOTALS
    # ------------------------------------------

    total_assets = get_value("Assets")
    current_assets = get_value("AssetsCurrent")
    noncurrent_assets = get_value("AssetsNoncurrent")

    total_liabilities = get_value("Liabilities")
    current_liabilities = get_value("LiabilitiesCurrent")
    noncurrent_liabilities = get_value("LiabilitiesNoncurrent")

    equity = get_value("StockholdersEquity")

    liabilities_equity = get_value(
        "LiabilitiesAndStockholdersEquity"
    )

    # ------------------------------------------
    # ASSETS
    # ------------------------------------------

    if total_assets is not None and current_assets is not None:

        if noncurrent_assets is not None:

            add_check(
                "Total Assets",
                "Current + Noncurrent = Total",
                current_assets + noncurrent_assets,
                total_assets
            )

        else:

            inferred = total_assets - current_assets

            results.append({
                "Accounting Check": "Total Assets",
                "Calculation": (
                    f"Reported current assets: "
                    f"${current_assets / 1e9:,.3f}bn + "
                    f"Inferred noncurrent assets: "
                    f"${inferred / 1e9:,.3f}bn"
                ),
                "Difference": 0,
                "Status": "INFERRED"
            })

    else:
        unavailable("Total Assets")

    # ------------------------------------------
    # INFER TOTAL LIABILITIES IF NECESSARY
    # ------------------------------------------

    liabilities_inferred = False

    if (
        total_liabilities is None
        and total_assets is not None
        and equity is not None
    ):

        total_liabilities = total_assets - equity
        liabilities_inferred = True

    # ------------------------------------------
    # NONCURRENT LIABILITIES
    # ------------------------------------------

    noncurrent_inferred = False

    if (
        noncurrent_liabilities is None
        and total_liabilities is not None
        and current_liabilities is not None
    ):

        noncurrent_liabilities = (
            total_liabilities - current_liabilities
        )

        noncurrent_inferred = True

    # ------------------------------------------
    # TOTAL LIABILITIES CHECK
    # ------------------------------------------

    if (
        total_liabilities is not None
        and current_liabilities is not None
    ):

        if liabilities_inferred:

            results.append({
                "Accounting Check": "Total Liabilities",
                "Calculation": (
                    "Total assets - Shareholders' equity = "
                    f"${total_liabilities / 1e9:,.3f}bn "
                    "(inferred)"
                ),
                "Difference": 0,
                "Status": "INFERRED"
            })

        elif noncurrent_liabilities is not None:

            add_check(
                "Total Liabilities",
                "Current + Noncurrent = Total",
                current_liabilities + noncurrent_liabilities,
                total_liabilities
            )

        else:

            inferred = (
                total_liabilities - current_liabilities
            )

            results.append({
                "Accounting Check": "Total Liabilities",
                "Calculation": (
                    f"Reported current liabilities: "
                    f"${current_liabilities / 1e9:,.3f}bn + "
                    f"Inferred noncurrent liabilities: "
                    f"${inferred / 1e9:,.3f}bn"
                ),
                "Difference": 0,
                "Status": "INFERRED"
            })

    else:
        unavailable("Total Liabilities")

    # ------------------------------------------
    # ACCOUNTING EQUATION
    # ------------------------------------------

    if (
        total_liabilities is not None
        and equity is not None
        and total_assets is not None
    ):

        add_check(
            "Accounting Equation",
            "Total Liabilities + Shareholders' Equity = Total Assets",
            total_liabilities + equity,
            total_assets,
            status=(
                "INFERRED"
                if liabilities_inferred
                else None
            )
        )

    else:
        unavailable("Accounting Equation")

    # ------------------------------------------
    # LIABILITIES AND EQUITY
    # ------------------------------------------

    if (
        liabilities_equity is not None
        and total_assets is not None
    ):

        add_check(
            "Liabilities and Equity",
            "Total Liabilities and Equity = Total Assets",
            liabilities_equity,
            total_assets
        )

    else:
        unavailable("Liabilities and Equity")

    return pd.DataFrame(results)
