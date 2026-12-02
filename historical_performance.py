
import pandas as pd


# ============================================================
# HISTORICAL DATA EXTRACTION
# ============================================================

def get_annual_history(
    company_facts,
    concept,
    years=5,
    unit=None,
    fact_type="duration"
):
    """
    Extract annual financial figures from SEC Company Facts.

    duration = Income statement
    instant = Balance sheet
    """

    facts = company_facts.get("facts", {})

    concept_data = None

    for taxonomy in facts.values():
        if concept in taxonomy:
            concept_data = taxonomy[concept]
            break

    if concept_data is None:
        return pd.DataFrame()

    units = concept_data.get("units", {})

    if not units:
        return pd.DataFrame()

    if unit is None:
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

        if fact_type not in ["duration", "instant"]:
            raise ValueError("Invalid fact_type")

        if fact_type == "duration":

            start = pd.to_datetime(record["start"])
            end = pd.to_datetime(record["end"])

            duration = (end - start).days

            if not 300 <= duration <= 400:
                continue

        annual_records.append({
            "Fiscal Year": record.get("fy"),
            "Period End": record.get("end"),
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

    df = df.sort_values("Filed")

    df = df.drop_duplicates(
        subset=["Period End"],
        keep="last"
    )

    df = df.sort_values("Period End")

    df = df.tail(years).reset_index(drop=True)

    df["Fiscal Year"] = df["Fiscal Year"].fillna(
        df["Period End"].dt.year
    )

    df["Fiscal Year"] = df["Fiscal Year"].astype(int)

    return df[
        ["Fiscal Year", "Period End", "Value", "Unit"]
    ]


# ============================================================
# FORMAT VALUES
# ============================================================

def format_historical_values(df):

    if df.empty:
        return df

    result = df.copy()

    if result["Unit"].iloc[0] == "USD":
        result["Value"] = result["Value"] / 1_000_000_000

    return result


# ============================================================
# BALANCE SHEET CONCEPTS
# ============================================================

BALANCE_SHEET_CONCEPTS = {
    "Total Assets": "Assets",
    "Current Assets": "AssetsCurrent",
    "Cash and Cash Equivalents": "CashAndCashEquivalentsAtCarryingValue",
    "Accounts Receivable": "AccountsReceivableNetCurrent",
    "Inventory": "InventoryNet",
    "Current Liabilities": "LiabilitiesCurrent",
    "Total Liabilities": "Liabilities",
    "Stockholders' Equity": "StockholdersEquity",
    "Accounts Payable": "AccountsPayableCurrent",
    "Long-Term Debt": "LongTermDebt"
}


# ============================================================
# INCOME STATEMENT CONCEPTS
# ============================================================

INCOME_STATEMENT_CONCEPTS = {
    "Revenue": "Revenues",
    "Cost of Revenue": "CostOfRevenue",
    "Gross Profit": "GrossProfit",
    "Operating Income": "OperatingIncomeLoss",
    "Net Income": "NetIncomeLoss",
    "Research and Development": "ResearchAndDevelopmentExpense",
    "Selling, General and Administrative": "SellingGeneralAndAdministrativeExpense",
    "Income Tax Expense": "IncomeTaxExpenseBenefit",
    "Interest Expense": "InterestExpenseNonOperating"
}


# ============================================================
# GET HISTORICAL BALANCE SHEET
# ============================================================

def get_historical_balance_sheet(company_facts, years=5):

    results = {}

    for name, concept in BALANCE_SHEET_CONCEPTS.items():

        df = get_annual_history(
            company_facts,
            concept,
            years=years,
            fact_type="instant"
        )

        if not df.empty:
            results[name] = format_historical_values(df)

    return results


# ============================================================
# GET HISTORICAL INCOME STATEMENT
# ============================================================

def get_historical_income_statement(company_facts, years=5):

    results = {}

    for name, concept in INCOME_STATEMENT_CONCEPTS.items():

        df = get_annual_history(
            company_facts,
            concept,
            years=years,
            fact_type="duration"
        )

        if not df.empty:
            results[name] = format_historical_values(df)

    return results

