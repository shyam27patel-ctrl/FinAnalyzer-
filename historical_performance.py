
import pandas as pd


# ============================================================
# FINANCIAL STATEMENT CONCEPTS
# ============================================================

BALANCE_SHEET_CONCEPTS = {
    "Total Assets": [
        "Assets"
    ],
    "Current Assets": [
        "AssetsCurrent"
    ],
    "Cash and Cash Equivalents": [
        "CashAndCashEquivalentsAtCarryingValue",
        "CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents"
    ],
    "Accounts Receivable": [
        "AccountsReceivableNetCurrent",
        "AccountsReceivableNet"
    ],
    "Inventory": [
        "InventoryNet"
    ],
    "Current Liabilities": [
        "LiabilitiesCurrent"
    ],
    "Total Liabilities": [
        "Liabilities"
    ],
    "Stockholders' Equity": [
        "StockholdersEquity",
        "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest"
    ],
    "Accounts Payable": [
        "AccountsPayableCurrent"
    ],
    "Long-Term Debt": [
        "LongTermDebt",
        "LongTermDebtCurrentAndNoncurrent"
    ]
}


INCOME_STATEMENT_CONCEPTS = {
    "Revenue": [
        "RevenueFromContractWithCustomerExcludingAssessedTax",
        "Revenues",
        "SalesRevenueNet",
        "SalesRevenueGoodsNet",
        "SalesRevenueServicesNet"
    ],
    "Cost of Revenue": [
        "CostOfRevenue",
        "CostOfGoodsAndServicesSold"
    ],
    "Gross Profit": [
        "GrossProfit"
    ],
    "Operating Income": [
        "OperatingIncomeLoss"
    ],
    "Net Income": [
        "NetIncomeLoss",
        "ProfitLoss"
    ],
    "Research and Development": [
        "ResearchAndDevelopmentExpense"
    ],
    "Selling, General and Administrative": [
        "SellingGeneralAndAdministrativeExpense"
    ],
    "Income Tax Expense": [
        "IncomeTaxExpenseBenefit"
    ],
    "Interest Expense": [
        "InterestExpenseNonOperating",
        "InterestAndDebtExpense"
    ]
}


# ============================================================
# FIND CONCEPT IN SEC COMPANY FACTS
# ============================================================

def find_concept(company_facts, possible_concepts):

    facts = company_facts.get("facts", {})

    for taxonomy in ["us-gaap", "ifrs-full"]:

        taxonomy_facts = facts.get(taxonomy, {})

        for concept in possible_concepts:

            if concept in taxonomy_facts:
                return taxonomy_facts[concept], concept

    # Search other taxonomies if necessary
    for taxonomy, taxonomy_facts in facts.items():

        for concept in possible_concepts:

            if concept in taxonomy_facts:
                return taxonomy_facts[concept], concept

    return None, None


# ============================================================
# EXTRACT ANNUAL FINANCIAL HISTORY
# ============================================================

def get_annual_history(
    company_facts,
    concept,
    years=3,
    unit=None,
    fact_type="duration"
):

    concept_data, selected_concept = find_concept(
        company_facts,
        [concept]
    )

    if concept_data is None:
        return pd.DataFrame()

    units = concept_data.get("units", {})

    if not units:
        return pd.DataFrame()

    if unit is None:

        if "USD" in units:
            unit = "USD"
        else:
            unit = next(iter(units))

    if unit not in units:
        return pd.DataFrame()

    annual_records = []

    for record in units[unit]:

        if record.get("form") != "10-K":
            continue

        has_start = "start" in record

        if fact_type == "duration" and not has_start:
            continue

        if fact_type == "instant" and has_start:
            continue

        if fact_type == "duration":

            start = pd.to_datetime(record["start"])
            end = pd.to_datetime(record["end"])

            duration_days = (end - start).days

            if not 300 <= duration_days <= 400:
                continue

        annual_records.append({
            "Fiscal Year": record.get("fy"),
            "Period End": record.get("end"),
            "Start": record.get("start"),
            "Value": record.get("val"),
            "Filed": record.get("filed"),
            "Unit": unit
        })

    if not annual_records:
        return pd.DataFrame()

    df = pd.DataFrame(annual_records)

    df["Period End"] = pd.to_datetime(df["Period End"])
    df["Filed"] = pd.to_datetime(df["Filed"])
    df["Value"] = pd.to_numeric(df["Value"])

    if fact_type == "duration":
        df["Start"] = pd.to_datetime(df["Start"])

    # Prefer the most recent filing for each annual period.
    # Require a full financial year for duration facts.
    df = df.sort_values("Filed")

    if fact_type == "duration":
        df = df.sort_values(
            ["Period End", "Start", "Filed"]
        )

        df = df.drop_duplicates(
            subset=["Period End", "Start"],
            keep="last"
        )

        # Keep full-year records only
        df = df[
            df.apply(
                lambda row: 300 <= (
                    row["Period End"] - row["Start"]
                ).days <= 400,
                axis=1
            )
        ]

    else:
        df = df.drop_duplicates(
            subset=["Period End"],
            keep="last"
        )

    df = df.sort_values("Period End")

    # Return latest three reporting periods
    df = df.tail(years).reset_index(drop=True)

    df["Fiscal Year"] = df["Period End"].dt.year

    return df[
        ["Fiscal Year", "Period End", "Value", "Unit"]
    ]


# ============================================================
# GET HISTORY USING ALTERNATIVE XBRL CONCEPTS
# ============================================================

def get_metric_history(
    company_facts,
    possible_concepts,
    years=3,
    fact_type="duration"
):

    for concept in possible_concepts:

        df = get_annual_history(
            company_facts=company_facts,
            concept=concept,
            years=years,
            fact_type=fact_type
        )

        if not df.empty:
            df = df.copy()
            df["Value"] = df["Value"] / (
                1_000_000_000
                if df["Unit"].iloc[0] == "USD"
                else 1
            )

            df.attrs["concept"] = concept

            return df

    return pd.DataFrame()


# ============================================================
# HISTORICAL BALANCE SHEET
# ============================================================

def get_historical_balance_sheet(company_facts, years=3):

    results = {}

    for name, concepts in BALANCE_SHEET_CONCEPTS.items():

        df = get_metric_history(
            company_facts,
            concepts,
            years=years,
            fact_type="instant"
        )

        if not df.empty:
            results[name] = df

    return results


# ============================================================
# HISTORICAL INCOME STATEMENT
# ============================================================

def get_historical_income_statement(company_facts, years=3):

    results = {}

    for name, concepts in INCOME_STATEMENT_CONCEPTS.items():

        df = get_metric_history(
            company_facts,
            concepts,
            years=years,
            fact_type="duration"
        )

        if not df.empty:
            results[name] = df

    return results
