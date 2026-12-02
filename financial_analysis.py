
import pandas as pd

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

    "Gross Profit": [
        "GrossProfit",
    ],

    "Research and Development": [
        "ResearchAndDevelopmentExpense",
    ],

    "Selling, General and Administrative": [
        "SellingGeneralAndAdministrativeExpense",
    ],

    "Operating Income": [
        "OperatingIncomeLoss",
    ],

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
        "IncomeLossFromContinuingOperationsBeforeIncomeTaxesDomestic",
        "IncomeLossFromContinuingOperationsBeforeIncomeTaxes",
    ],

    "Income Tax Expense": [
        "IncomeTaxExpenseBenefit",
    ],

    "Net Income": [
        "NetIncomeLoss",
        "ProfitLoss",
    ],

    "Earnings Per Share - Basic": [
        "EarningsPerShareBasic",
    ],

    "Earnings Per Share - Diluted": [
        "EarningsPerShareDiluted",
    ],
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
# RETRIEVE US GAAP FACTS
# ==================================================

def get_us_gaap_facts(company_facts):

    return (
        company_facts
        .get("facts", {})
        .get("us-gaap", {})
    )


# ==================================================
# FIND A FINANCIAL FACT
# ==================================================

def find_financial_fact(
    company_facts,
    filing,
    candidate_tags,
    statement_type="instant"
):

    facts = get_us_gaap_facts(company_facts)

    accession = filing.get("accession_number")
    report_date = filing.get("report_date")

    for tag in candidate_tags:

        if tag not in facts:
            continue

        units = facts[tag].get("units", {})

        for unit, observations in units.items():

            matching = []

            for observation in observations:

                if observation.get("form") != "10-K":
                    continue

                if observation.get("end") != report_date:
                    continue

                if accession and observation.get("accn") != accession:
                    continue

                start = observation.get("start")

                if statement_type == "instant":

                    if start is not None:
                        continue

                elif statement_type == "duration":

                    if start is None:
                        continue

                    from datetime import date

                    try:
                        start_date = date.fromisoformat(start)
                        end_date = date.fromisoformat(report_date)

                        days = (end_date - start_date).days

                        if not 300 <= days <= 380:
                            continue

                    except (ValueError, TypeError):
                        continue

                matching.append(observation)

            if matching:

                matching.sort(
                    key=lambda x: x.get("filed", ""),
                    reverse=True
                )

                return {
                    "Tag": tag,
                    "Value": matching[0]["val"],
                    "Unit": unit,
                    "Description": facts[tag].get(
                        "label",
                        tag
                    )
                }

    return None


# ==================================================
# BUILD BALANCE SHEET
# ==================================================

def build_balance_sheet(company_facts, filing):

    facts = get_us_gaap_facts(company_facts)

    usable_tags = get_usable_balance_sheet_tags()

    rows = []

    for tag in usable_tags:

        if tag not in facts:
            continue

        result = find_financial_fact(
            company_facts,
            filing,
            [tag],
            statement_type="instant"
        )

        if result is None:
            continue

        label = DISPLAY_LABELS.get(
            tag,
            result["Description"]
        )

        rows.append({
            "Financial Statement Item": label,
            "Value": result["Value"],
            "Unit": result["Unit"],
            "XBRL Tag": tag
        })

    if not rows:

        return pd.DataFrame(
            columns=[
                "Financial Statement Item",
                "Value",
                "Unit",
                "XBRL Tag"
            ]
        )

    balance_sheet = pd.DataFrame(rows)

    balance_sheet = balance_sheet.drop_duplicates(
        subset=["XBRL Tag"]
    )

    balance_sheet = balance_sheet.sort_values(
        by="Financial Statement Item"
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
            statement_type="duration"
        )

        if result is None:
            continue

        rows.append({
            "Financial Statement Item": display_name,
            "Value": result["Value"],
            "Unit": result["Unit"],
            "XBRL Tag": result["Tag"]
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
        expected
    ):

        difference = actual - expected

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
    # CHECK TOTAL ASSETS
    # ------------------------------------------

    def validate_total(
        name,
        total_tag,
        current_tag,
        noncurrent_tag
    ):

        total = get_value(total_tag)
        current = get_value(current_tag)
        noncurrent = get_value(noncurrent_tag)

        if total is None or current is None:

            unavailable(name)
            return

        if noncurrent is not None:

            add_check(
                name,
                "Current + Noncurrent = Total",
                current + noncurrent,
                total
            )

        else:

            implied_noncurrent = total - current

            results.append({
                "Accounting Check": name,
                "Calculation": (
                    f"Current: ${current / 1e9:,.3f}bn + "
                    f"Implied Noncurrent: "
                    f"${implied_noncurrent / 1e9:,.3f}bn = "
                    f"Total: ${total / 1e9:,.3f}bn"
                ),
                "Difference": 0,
                "Status": "INFERRED"
            })

    # ------------------------------------------
    # 1. ASSETS
    # ------------------------------------------

    validate_total(
        "Total Assets",
        "Assets",
        "AssetsCurrent",
        "AssetsNoncurrent"
    )

    # ------------------------------------------
    # 2. LIABILITIES
    # ------------------------------------------

    validate_total(
        "Total Liabilities",
        "Liabilities",
        "LiabilitiesCurrent",
        "LiabilitiesNoncurrent"
    )

    # ------------------------------------------
    # 3. ACCOUNTING EQUATION
    # ------------------------------------------

    total_liabilities = get_value("Liabilities")
    equity = get_value("StockholdersEquity")
    total_assets = get_value("Assets")

    if (
        total_liabilities is not None
        and equity is not None
        and total_assets is not None
    ):

        add_check(
            "Accounting Equation",
            "Total Liabilities + Shareholders' Equity",
            total_liabilities + equity,
            total_assets
        )

    else:

        unavailable("Accounting Equation")

    # ------------------------------------------
    # 4. LIABILITIES AND EQUITY
    # ------------------------------------------

    liabilities_equity = get_value(
        "LiabilitiesAndStockholdersEquity"
    )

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
