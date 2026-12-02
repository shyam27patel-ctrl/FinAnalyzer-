
import pandas as pd

from datetime import date
from functools import lru_cache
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
    "Total Operating Expenses": ["OperatingExpenses"],
    "Operating Income": ["OperatingIncomeLoss"],
    "Other Income/(Expense), Net": [
        "NonoperatingIncomeExpense",
        "OtherNonoperatingIncomeExpense",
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
    "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest":
        "Total Equity Including Noncontrolling Interests",
    "LiabilitiesAndStockholdersEquity": "Total Liabilities and Equity",
    "CashAndCashEquivalentsAtCarryingValue": "Cash and Cash Equivalents",
    "CashCashEquivalentsAndShortTermInvestments":
        "Cash, Cash Equivalents, and Short-Term Investments",
    "AccountsReceivableNetCurrent": "Accounts Receivable, Net",
    "InventoryNet": "Inventory, Net",
    "ShortTermInvestments": "Short-Term Investments",
    "Goodwill": "Goodwill",
    "PropertyPlantAndEquipmentNet": "Property, Plant and Equipment, Net",
    "OperatingLeaseRightOfUseAsset": "Operating Lease Right-of-Use Assets",
    "RetainedEarningsAccumulatedDeficit": "Retained Earnings",
}


# ==================================================
# IMPORTANT BALANCE SHEET TOTAL TAGS
# ==================================================

TOTAL_TAGS = {
    "Assets",
    "AssetsCurrent",
    "AssetsNoncurrent",
    "Liabilities",
    "LiabilitiesCurrent",
    "LiabilitiesNoncurrent",
    "StockholdersEquity",
    "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest",
    "LiabilitiesAndStockholdersEquity",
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
# BALANCE SHEET CLASSIFICATION
# ==================================================

def classify_balance_sheet_tag(tag, category):

    tag_lower = tag.lower()

    # Main reported totals
    if tag in TOTAL_TAGS:
        return "Reported Total"

    # Current assets
    if category == "Current Assets":
        if "cash" in tag_lower:
            return "Cash and Cash Equivalents"
        if "receivable" in tag_lower:
            return "Receivables"
        if "inventory" in tag_lower:
            return "Inventory"
        if "prepaid" in tag_lower:
            return "Prepaid Expenses"
        if "investment" in tag_lower:
            return "Short-Term Investments"
        return "Other Current Assets"

    # Noncurrent assets
    if category == "Noncurrent Assets":
        if "propertyplantandequipment" in tag_lower:
            return "Property, Plant and Equipment"
        if "goodwill" in tag_lower:
            return "Goodwill"
        if "intangible" in tag_lower:
            return "Intangible Assets"
        if "lease" in tag_lower:
            return "Lease Assets"
        if "investment" in tag_lower:
            return "Long-Term Investments"
        return "Other Noncurrent Assets"

    # Current liabilities
    if category == "Current Liabilities":
        if "accountspayable" in tag_lower:
            return "Accounts Payable"
        if "debt" in tag_lower or "borrow" in tag_lower:
            return "Short-Term Debt"
        if "lease" in tag_lower:
            return "Current Lease Liabilities"
        if "tax" in tag_lower:
            return "Current Tax Liabilities"
        if "accrued" in tag_lower:
            return "Accrued Expenses"
        return "Other Current Liabilities"

    # Noncurrent liabilities
    if category == "Noncurrent Liabilities":
        if "debt" in tag_lower or "borrow" in tag_lower:
            return "Long-Term Debt"
        if "lease" in tag_lower:
            return "Long-Term Lease Liabilities"
        if "tax" in tag_lower:
            return "Deferred Tax Liabilities"
        return "Other Noncurrent Liabilities"

    if category == "Equity":
        if "retainedearnings" in tag_lower:
            return "Retained Earnings"
        if "commonstock" in tag_lower:
            return "Common Stock"
        if "additionalpaidincapital" in tag_lower:
            return "Additional Paid-In Capital"
        return "Other Equity"

    return category


# ==================================================
# BUILD BALANCE SHEET
# ==================================================

def build_balance_sheet(company_facts, filing):

    usable_tags = get_usable_balance_sheet_tags()

    rows = []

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

        # Keep reported totals distinct from their components
        if tag in TOTAL_TAGS:
            display_category = "Reported Totals"
            classification = "Reported Total"
        else:
            display_category = category
            classification = classify_balance_sheet_tag(
                tag,
                category
            )

        rows.append({
            "Category": display_category,
            "Financial Statement Item": label,
            "Value": result["value"],
            "XBRL Tag": tag,
            "Unit": result["unit"],
            "Classification": classification,
            "Source": "Reported"
        })

    columns = [
        "Category",
        "Financial Statement Item",
        "Value",
        "XBRL Tag",
        "Unit",
        "Classification",
        "Source"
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

    def add_check(name, calculation, actual, expected):

        difference = actual - expected

        results.append({
            "Accounting Check": name,
            "Calculation": calculation,
            "Difference": difference,
            "Status": (
                "PASS"
                if abs(difference) <= tolerance
                else "CHECK"
            )
        })

    def unavailable(name):

        results.append({
            "Accounting Check": name,
            "Calculation": "Required figures not available",
            "Difference": None,
            "Status": "Unavailable"
        })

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

    # ASSETS

    if (
        total_assets is not None
        and current_assets is not None
        and noncurrent_assets is not None
    ):
        add_check(
            "Total Assets",
            "Current Assets + Noncurrent Assets = Total Assets",
            current_assets + noncurrent_assets,
            total_assets
        )
    else:
        unavailable("Total Assets")

    # LIABILITIES

    if (
        total_liabilities is not None
        and current_liabilities is not None
        and noncurrent_liabilities is not None
    ):
        add_check(
            "Total Liabilities",
            "Current Liabilities + Noncurrent Liabilities = Total Liabilities",
            current_liabilities + noncurrent_liabilities,
            total_liabilities
        )
    else:
        unavailable("Total Liabilities")

    # ACCOUNTING EQUATION

    if (
        total_liabilities is not None
        and equity is not None
        and total_assets is not None
    ):
        add_check(
            "Accounting Equation",
            "Total Liabilities + Shareholders' Equity = Total Assets",
            total_liabilities + equity,
            total_assets
        )
    else:
        unavailable("Accounting Equation")

    # LIABILITIES AND EQUITY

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
