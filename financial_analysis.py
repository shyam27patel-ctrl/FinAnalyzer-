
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

    "StockholdersEquity": "Total Stockholders' Equity",
    "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest":
        "Total Equity Including Noncontrolling Interests",

    "LiabilitiesAndStockholdersEquity": "Total Liabilities and Equity",
    "LiabilitiesAndPartnersCapital": "Total Liabilities and Partners' Capital",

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
# REPORTED BALANCE SHEET TOTALS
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
    "LiabilitiesAndPartnersCapital",

    "TemporaryEquity",
    "TemporaryEquityCarryingAmountAttributableToParent",

    "MinorityInterest",
    "NoncontrollingInterestInConsolidatedEntity",

    "PartnersCapital",
    "PartnersCapitalAttributableToParent",
}


# ==================================================
# SEC FACT EXTRACTION
# ==================================================

def get_us_gaap_facts(company_facts):

    if not isinstance(company_facts, dict):
        return {}

    return (
        company_facts
        .get("facts", {})
        .get("us-gaap", {})
    )


def find_financial_fact(
    company_facts,
    filing,
    candidate_tags,
    statement_type
):

    gaap_facts = get_us_gaap_facts(company_facts)

    report_date = filing.get("report_date")
    accession = filing.get("accession_number")

    if not report_date or not accession:
        return None

    try:
        date.fromisoformat(report_date)
    except (ValueError, TypeError):
        return None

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

                if record.get("form") not in ["10-K", "10-K/A"]:
                    continue

                if statement_type == "instant":

                    if "start" in record:
                        continue

                    matching_records.append(record)

                elif statement_type == "duration":

                    start_date = record.get("start")

                    if not start_date:
                        continue

                    try:
                        start = date.fromisoformat(start_date)
                        end = date.fromisoformat(record["end"])
                    except (ValueError, TypeError):
                        continue

                    duration = (end - start).days

                    if 300 <= duration <= 380:
                        matching_records.append(record)

            if not matching_records:
                continue

            if statement_type == "duration":

                # Prefer the duration closest to one year.
                # If tied, prefer the most recently filed record.
                matching_records.sort(
                    key=lambda record: record.get("filed", ""),
                    reverse=True
                )

                matching_records.sort(
                    key=lambda record: abs(
                        (
                            date.fromisoformat(record["end"])
                            - date.fromisoformat(record["start"])
                        ).days - 365
                    )
                )

            else:

                matching_records.sort(
                    key=lambda record: record.get("filed", ""),
                    reverse=True
                )

            selected = matching_records[0]

            return {
                "value": selected["val"],
                "tag": tag,
                "unit": unit,
                "start": selected.get("start"),
                "end": selected.get("end"),
            }

    return None


# ==================================================
# ACCOUNT TEXT NORMALISATION
# ==================================================

def normalise_account_text(value):

    return "".join(
        character.lower()
        for character in str(value)
        if character.isalnum()
    )


# ==================================================
# FILTER OUT SUPPORTING DISCLOSURES
# ==================================================

def is_supporting_disclosure(tag, label=None):

    """
    Excludes obvious supporting disclosure facts that should not
    be presented as separate balance sheet accounts.

    This helps prevent double counting of gross and net balances.
    """

    tag_text = normalise_account_text(tag)
    label_text = normalise_account_text(label or "")

    combined = tag_text + label_text

    disclosure_markers = [
        "beginningbalance",
        "endingbalance",
        "beforeaccumulated",
        "accumulateddepreciation",
        "accumulatedamortization",
        "accumulatedamortisation",
    ]

    return any(
        marker in combined
        for marker in disclosure_markers
    )


# ==================================================
# BALANCE SHEET CLASSIFICATION
# ==================================================

def classify_balance_sheet_tag(tag, category, label=None):

    tag_text = normalise_account_text(tag)
    label_text = normalise_account_text(label or "")

    combined = tag_text + " " + label_text

    # Reported totals must never be ordinary accounts.
    if tag in TOTAL_TAGS:
        return "Reported Total"

    # --------------------------------------------------
    # CURRENT ASSETS
    # --------------------------------------------------

    if category == "Current Assets":

        if "cash" in combined:
            return "Cash and Cash Equivalents"

        if (
            "marketablesecurit" in combined
            or "shortterminvestment" in combined
        ):
            return "Short-Term Investments"

        if "receivable" in combined:
            return "Receivables"

        if "inventory" in combined:
            return "Inventory"

        if "prepaid" in combined:
            return "Prepaid Expenses"

        if "contractasset" in combined:
            return "Contract Assets"

        if (
            "taxasset" in combined
            or "incometaxreceivable" in combined
        ):
            return "Current Tax Assets"

        if "derivativeasset" in combined:
            return "Derivative Assets"

        return "Other Current Assets"

    # --------------------------------------------------
    # NONCURRENT ASSETS
    # --------------------------------------------------

    if category in ["Noncurrent Assets", "Non-Current Assets"]:

        # Check intangible assets BEFORE goodwill.
        # Some intangible asset labels contain the words
        # "excluding goodwill".
        if "intangible" in combined:
            return "Intangible Assets"

        if (
            tag_text == "goodwill"
            or label_text == "goodwill"
        ):
            return "Goodwill"

        if (
            "deferredtaxasset" in combined
            or (
                "deferred" in combined
                and "tax" in combined
                and "asset" in combined
            )
        ):
            return "Deferred Tax Assets"

        if (
            "propertyplantandequipment" in combined
            or "fixedasset" in combined
        ):
            return "Property, Plant and Equipment"

        if (
            "operatingleaserightofuse" in combined
            or "financeleaserightofuse" in combined
            or ("lease" in combined and "asset" in combined)
        ):
            return "Lease Assets"

        if (
            "investment" in combined
            or "marketablesecurit" in combined
        ):
            return "Long-Term Investments"

        if "equitymethod" in combined:
            return "Equity Method Investments"

        if "receivable" in combined:
            return "Long-Term Receivables"

        if "contractasset" in combined:
            return "Long-Term Contract Assets"

        if "pensionasset" in combined:
            return "Pension Assets"

        if "derivativeasset" in combined:
            return "Derivative Assets"

        return "Other Noncurrent Assets"

    # --------------------------------------------------
    # CURRENT LIABILITIES
    # --------------------------------------------------

    if category == "Current Liabilities":

        if "accountspayable" in combined:
            return "Accounts Payable"

        if (
            "shorttermdebt" in combined
            or "currentportionoflongtermdebt" in combined
            or "commercialpaper" in combined
            or "borrow" in combined
            or "debt" in combined
        ):
            return "Short-Term Debt"

        if "leaseliabilit" in combined:
            return "Current Lease Liabilities"

        if (
            "incometaxpayable" in combined
            or "taxpayable" in combined
        ):
            return "Current Tax Liabilities"

        if "accrued" in combined:
            return "Accrued Expenses"

        if "contractliabilit" in combined:
            return "Contract Liabilities"

        if "deferredrevenue" in combined:
            return "Deferred Revenue"

        if "dividendpayable" in combined:
            return "Dividends Payable"

        if "pension" in combined:
            return "Pension Liabilities"

        if "derivativeliabilit" in combined:
            return "Derivative Liabilities"

        return "Other Current Liabilities"

    # --------------------------------------------------
    # NONCURRENT LIABILITIES
    # --------------------------------------------------

    if category in ["Noncurrent Liabilities", "Non-Current Liabilities"]:

        if "leaseliabilit" in combined:
            return "Long-Term Lease Liabilities"

        if "deferredtaxliabilit" in combined:
            return "Deferred Tax Liabilities"

        if "taxliabilit" in combined:
            return "Tax Liabilities"

        if "debt" in combined or "borrow" in combined:
            return "Long-Term Debt"

        if "pension" in combined or "postretirement" in combined:
            return "Pension and Retirement Liabilities"

        if "contractliabilit" in combined:
            return "Long-Term Contract Liabilities"

        if "deferredrevenue" in combined:
            return "Long-Term Deferred Revenue"

        if "derivativeliabilit" in combined:
            return "Derivative Liabilities"

        if (
            "contingenc" in combined
            or "environmentalliabilit" in combined
        ):
            return "Other Long-Term Obligations"

        return "Other Noncurrent Liabilities"

    # --------------------------------------------------
    # EQUITY
    # --------------------------------------------------

    if category in ["Equity", "Stockholders' Equity"]:

        if "retainedearnings" in combined:
            return "Retained Earnings"

        if "additionalpaidincapital" in combined:
            return "Additional Paid-In Capital"

        if "commonstock" in combined:
            return "Common Stock"

        if "preferredstock" in combined:
            return "Preferred Stock"

        if "treasurystock" in combined:
            return "Treasury Stock"

        if "accumulatedothercomprehensiveincome" in combined:
            return "Accumulated Other Comprehensive Income"

        if (
            "noncontrollinginterest" in combined
            or "minorityinterest" in combined
        ):
            return "Noncontrolling Interests"

        if "partner" in combined or "member" in combined:
            return "Partners' or Members' Capital"

        return "Other Equity"

    return category or "Other / Specialist"


# ==================================================
# BUILD BALANCE SHEET
# ==================================================

def build_balance_sheet(company_facts, filing):

    usable_tags = get_usable_balance_sheet_tags()

    columns = [
        "Category",
        "Financial Statement Item",
        "Value",
        "XBRL Tag",
        "Unit",
        "Classification",
        "Source"
    ]

    if usable_tags is None or usable_tags.empty:
        return pd.DataFrame(columns=columns)

    rows = []

    for _, taxonomy_row in usable_tags.iterrows():

        tag = taxonomy_row.get("Tag")
        category = taxonomy_row.get("Category")

        if not isinstance(tag, str) or not tag:
            continue

        taxonomy_label = taxonomy_row.get("Label")

        if pd.isna(taxonomy_label) or not taxonomy_label:
            taxonomy_label = tag

        label = DISPLAY_LABELS.get(
            tag,
            taxonomy_label
        )

        # Exclude supporting note disclosures before fact extraction.
        if is_supporting_disclosure(tag, label):
            continue

        result = find_financial_fact(
            company_facts,
            filing,
            [tag],
            "instant"
        )

        if result is None:
            continue

        if tag in TOTAL_TAGS:

            display_category = "Reported Totals"
            classification = "Reported Total"

        else:

            display_category = category

            classification = classify_balance_sheet_tag(
                tag,
                category,
                label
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

    if not rows:
        return pd.DataFrame(columns=columns)

    balance_sheet = pd.DataFrame(rows)

    # Each standard XBRL concept appears only once.
    balance_sheet = balance_sheet.drop_duplicates(
        subset=["XBRL Tag"],
        keep="first"
    )

    # Put reported totals at the top.
    category_order = {
        "Reported Totals": 0,
        "Current Assets": 1,
        "Noncurrent Assets": 2,
        "Non-Current Assets": 2,
        "Current Liabilities": 3,
        "Noncurrent Liabilities": 4,
        "Non-Current Liabilities": 4,
        "Equity": 5,
        "Stockholders' Equity": 5,
        "Other / Specialist": 6,
    }

    balance_sheet["_sort_order"] = (
        balance_sheet["Category"]
        .map(category_order)
        .fillna(7)
    )

    balance_sheet = balance_sheet.sort_values(
        by=[
            "_sort_order",
            "Category",
            "Financial Statement Item"
        ],
        kind="stable"
    )

    balance_sheet = balance_sheet.drop(
        columns=["_sort_order"]
    )

    return balance_sheet.reset_index(drop=True)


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

        if balance_sheet is None or balance_sheet.empty:
            return None

        rows = balance_sheet[
            balance_sheet["XBRL Tag"] == tag
        ]

        if rows.empty:
            return None

        try:
            return float(rows.iloc[0]["Value"])
        except (ValueError, TypeError):
            return None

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
