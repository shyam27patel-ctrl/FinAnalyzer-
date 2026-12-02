
import pandas as pd

from xbrl_taxonomy import get_usable_balance_sheet_tags


# ==================================================
# 1. INCOME STATEMENT TAG MAPPINGS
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
# 2. DISPLAY LABEL IMPROVEMENTS
# ==================================================

DISPLAY_LABELS = {
    "CashAndCashEquivalentsAtCarryingValue":
        "Cash and Cash Equivalents",

    "AccountsReceivableNetCurrent":
        "Accounts Receivable, Net",

    "PropertyPlantAndEquipmentNet":
        "Property, Plant and Equipment, Net",

    "PropertyPlantAndEquipmentGross":
        "Property, Plant and Equipment, Gross",

    "AccumulatedDepreciationDepletionAndAmortizationPropertyPlantAndEquipment":
        "Accumulated Depreciation of Property, Plant and Equipment",

    "FiniteLivedIntangibleAssetsNet":
        "Finite-Lived Intangible Assets, Net",

    "FiniteLivedIntangibleAssetsGross":
        "Finite-Lived Intangible Assets, Gross",

    "FiniteLivedIntangibleAssetsAccumulatedAmortization":
        "Accumulated Amortization of Finite-Lived Intangible Assets",

    "StockholdersEquity":
        "Total Shareholders' Equity",

    "RetainedEarningsAccumulatedDeficit":
        "Retained Earnings",

    "LiabilitiesAndStockholdersEquity":
        "Total Liabilities and Equity",

    "Assets":
        "Total Assets",

    "Liabilities":
        "Total Liabilities",

    "AssetsCurrent":
        "Total Current Assets",

    "AssetsNoncurrent":
        "Total Noncurrent Assets",

    "LiabilitiesCurrent":
        "Total Current Liabilities",

    "LiabilitiesNoncurrent":
        "Total Noncurrent Liabilities"
}


# ==================================================
# 3. GET COMPANY US GAAP FACTS
# ==================================================

def get_us_gaap_facts(company_facts):

    return company_facts.get(
        "facts", {}
    ).get(
        "us-gaap", {}
    )


# ==================================================
# 4. FIND A REPORTED FINANCIAL FIGURE
# ==================================================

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

                # Balance sheet: instant figures
                if statement_type == "instant":

                    if "start" in record:
                        continue

                    matching_records.append(record)

                # Income statement: annual duration figures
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
# 5. BUILD BALANCE SHEET
# ==================================================

def build_balance_sheet(company_facts, filing):

    rows = []

    gaap_facts = get_us_gaap_facts(company_facts)

    taxonomy_tags = get_usable_balance_sheet_tags()

    for _, concept in taxonomy_tags.iterrows():

        tag = concept["Tag"]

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

        label = DISPLAY_LABELS.get(
            tag,
            concept["Label"] if pd.notna(concept["Label"]) else tag
        )

        rows.append({
            "Category": concept["Category"],
            "Financial Statement Item": label,
            "Value": result["value"],
            "XBRL Tag": result["tag"],
            "Unit": result["unit"]
        })

    balance_sheet = pd.DataFrame(rows)

    if not balance_sheet.empty:

        balance_sheet = balance_sheet.drop_duplicates(
            subset=["XBRL Tag"]
        )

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
# 6. BUILD INCOME STATEMENT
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


# ==================================================
# 7. BALANCE SHEET VALIDATION
# ==================================================

def validate_balance_sheet(balance_sheet):

    if balance_sheet.empty:

        return pd.DataFrame([{
            "Accounting Check": "Balance Sheet",
            "Calculation": "No balance sheet data available",
            "Difference": None,
            "Status": "Unavailable"
        }])

    # Retrieve a figure using its XBRL tag
    def get_value(tag):

        matching_rows = balance_sheet[
            balance_sheet["XBRL Tag"] == tag
        ]

        if matching_rows.empty:
            return None

        return float(matching_rows.iloc[0]["Value"])

    # Allow a small difference for rounding
    tolerance = 1_000_000

    checks = []

    def add_check(name, calculation, actual, expected):

        if actual is None or expected is None:

            checks.append({
                "Accounting Check": name,
                "Calculation": calculation,
                "Difference": None,
                "Status": "Unavailable"
            })

            return

        difference = actual - expected

        if abs(difference) <= tolerance:
            status = "PASS"
        else:
            status = "CHECK"

        checks.append({
            "Accounting Check": name,
            "Calculation": calculation,
            "Difference": difference,
            "Status": status
        })

    # CHECK 1: ASSETS
    current_assets = get_value("AssetsCurrent")
    noncurrent_assets = get_value("AssetsNoncurrent")
    total_assets = get_value("Assets")

    if (
        current_assets is not None
        and noncurrent_assets is not None
    ):

        add_check(
            "Total Assets",
            "Current Assets + Noncurrent Assets",
            current_assets + noncurrent_assets,
            total_assets
        )

    else:

        add_check(
            "Total Assets",
            "Current Assets + Noncurrent Assets",
            None,
            total_assets
        )

    # CHECK 2: LIABILITIES
    current_liabilities = get_value("LiabilitiesCurrent")
    noncurrent_liabilities = get_value("LiabilitiesNoncurrent")
    total_liabilities = get_value("Liabilities")

    if (
        current_liabilities is not None
        and noncurrent_liabilities is not None
    ):

        add_check(
            "Total Liabilities",
            "Current Liabilities + Noncurrent Liabilities",
            current_liabilities + noncurrent_liabilities,
            total_liabilities
        )

    else:

        add_check(
            "Total Liabilities",
            "Current Liabilities + Noncurrent Liabilities",
            None,
            total_liabilities
        )

    # CHECK 3: ACCOUNTING EQUATION
    equity = get_value("StockholdersEquity")
    liabilities_and_equity = get_value(
        "LiabilitiesAndStockholdersEquity"
    )

    if total_liabilities is not None and equity is not None:

        add_check(
            "Accounting Equation",
            "Total Liabilities + Shareholders' Equity",
            total_liabilities + equity,
            total_assets
        )

    else:

        add_check(
            "Accounting Equation",
            "Total Liabilities + Shareholders' Equity",
            None,
            total_assets
        )

    # CHECK 4: LIABILITIES AND EQUITY PRESENTATION
    if (
        liabilities_and_equity is not None
        and total_assets is not None
    ):

        add_check(
            "Liabilities and Equity",
            "Total Liabilities and Equity = Total Assets",
            liabilities_and_equity,
            total_assets
        )

    else:

        add_check(
            "Liabilities and Equity",
            "Total Liabilities and Equity = Total Assets",
            None,
            total_assets
        )

    return pd.DataFrame(checks)
