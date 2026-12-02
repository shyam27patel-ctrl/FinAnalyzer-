
"""
financial_summary.py

Extracts standardised financial position figures from SEC Company Facts.

Includes:
    1. Total assets
    2. Current assets
    3. Non-current assets
    4. Total liabilities
    5. Current liabilities
    6. Non-current liabilities
    7. Total equity
    8. Reported equity components

Figures are matched to the selected annual filing wherever possible.

Reported and calculated figures are clearly distinguished.
"""

# ==================================================
# FILING HELPERS
# ==================================================

def _normalise_accession(value):
    """Remove hyphens and spaces from an SEC accession number."""

    if value is None:
        return ""

    return str(value).replace("-", "").replace(" ", "").strip()


def _get_filing_details(filing):
    """Read the relevant filing information."""

    report_date = (
        filing.get("report_date")
        or filing.get("reportDate")
        or filing.get("period_of_report")
    )

    filing_date = (
        filing.get("filing_date")
        or filing.get("filingDate")
        or filing.get("filed")
    )

    accession = (
        filing.get("accession_number")
        or filing.get("accessionNumber")
        or filing.get("accession")
        or filing.get("accn")
    )

    return report_date, filing_date, accession


# ==================================================
# SEC FACT EXTRACTION
# ==================================================

def _get_instant_fact(company_facts, filing, tag):
    """
    Retrieve one USD instant fact from the selected filing.

    Instant facts have an end date but no start date.
    Only annual 10-K filings are considered.
    """

    if not isinstance(company_facts, dict):
        return None

    report_date, filing_date, accession = _get_filing_details(filing)

    if not report_date:
        return None

    facts = (
        company_facts
        .get("facts", {})
        .get("us-gaap", {})
    )

    concept = facts.get(tag)

    if not isinstance(concept, dict):
        return None

    units = concept.get("units", {})

    # Balance sheet monetary figures are normally reported in USD.
    entries = units.get("USD", [])

    if not entries:
        return None

    matching_entries = []

    for entry in entries:

        if entry.get("end") != report_date:
            continue

        # Instant facts must not have a start date.
        if entry.get("start"):
            continue

        if entry.get("form") not in ["10-K", "10-K/A"]:
            continue

        matching_entries.append(entry)

    if not matching_entries:
        return None

    # Prefer exact accession number.
    if accession:

        target_accession = _normalise_accession(accession)

        accession_matches = [
            entry for entry in matching_entries
            if _normalise_accession(entry.get("accn"))
            == target_accession
        ]

        if accession_matches:
            matching_entries = accession_matches

    # Otherwise prefer the supplied filing date.
    if filing_date:

        date_matches = [
            entry for entry in matching_entries
            if entry.get("filed") == filing_date
        ]

        if date_matches:
            matching_entries = date_matches

    matching_entries.sort(
        key=lambda entry: entry.get("filed", ""),
        reverse=True
    )

    try:
        return float(matching_entries[0]["val"])

    except (ValueError, TypeError, KeyError):
        return None


def _find_first_fact(company_facts, filing, candidate_tags):
    """Find the first available fact from a list of candidate tags."""

    for tag in candidate_tags:

        value = _get_instant_fact(
            company_facts,
            filing,
            tag
        )

        if value is not None:

            return {
                "value": value,
                "tag": tag
            }

    return None


def _make_result(fact, calculated_value=None, calculated_source=None):
    """Create a consistent result structure for a financial figure."""

    if fact is not None:

        return {
            "value": fact["value"],
            "source": f"Reported: {fact['tag']}",
            "tag": fact["tag"],
            "reported": True
        }

    if calculated_value is not None:

        return {
            "value": calculated_value,
            "source": calculated_source or "Calculated",
            "tag": None,
            "reported": False
        }

    return {
        "value": None,
        "source": "Unavailable",
        "tag": None,
        "reported": False
    }


# ==================================================
# EQUITY COMPONENTS
# ==================================================

def _get_equity_components(company_facts, filing):
    """
    Extract individual reported equity components.

    These components are displayed individually.
    They are not automatically added together because some
    concepts can overlap or have company-specific meanings.
    """

    equity_candidates = {

        "Common Stock": [
            "CommonStocksIncludingAdditionalPaidInCapital",
            "CommonStockValue",
            "CommonStocksIncludingAdditionalPaidInCapitalMember"
        ],

        "Additional Paid-in Capital": [
            "AdditionalPaidInCapital",
            "AdditionalPaidInCapitalCommonStock",
            "AdditionalPaidInCapitalPreferredStock"
        ],

        "Retained Earnings": [
            "RetainedEarningsAccumulatedDeficit",
            "RetainedEarnings"
        ],

        "Accumulated Other Comprehensive Income": [
            "AccumulatedOtherComprehensiveIncomeLossNetOfTax",
            "AccumulatedOtherComprehensiveIncomeLossNetOfTaxIncludingPortionAttributableToNoncontrollingInterest"
        ],

        "Treasury Stock": [
            "TreasuryStockValue",
            "TreasuryStockCommonValue"
        ],

        "Non-Controlling Interests": [
            "MinorityInterest",
            "MinorityInterestInSubsidiaries",
            "RedeemableNoncontrollingInterestEquityCarryingAmount"
        ],

        "Preferred Stock": [
            "PreferredStocksIncludingAdditionalPaidInCapital",
            "PreferredStockValue"
        ]
    }

    components = []

    for label, tags in equity_candidates.items():

        fact = _find_first_fact(
            company_facts,
            filing,
            tags
        )

        if fact is not None:

            components.append({
                "label": label,
                "value": fact["value"],
                "source": f"Reported: {fact['tag']}",
                "tag": fact["tag"],
                "reported": True
            })

    return components


# ==================================================
# MAIN FINANCIAL SUMMARY
# ==================================================

def build_headline_metrics(company_facts, filing):
    """
    Build the standardised financial position summary.

    Returns:
        total assets
        current assets
        non-current assets
        total liabilities
        current liabilities
        non-current liabilities
        total equity
        equity components
        reconciliation information
    """

    report_date, filing_date, accession = _get_filing_details(filing)

    # --------------------------------------------------
    # TOTAL ASSETS
    # --------------------------------------------------

    assets_fact = _find_first_fact(
        company_facts,
        filing,
        [
            "Assets"
        ]
    )

    total_assets = _make_result(assets_fact)

    # --------------------------------------------------
    # CURRENT ASSETS
    # --------------------------------------------------

    current_assets_fact = _find_first_fact(
        company_facts,
        filing,
        [
            "AssetsCurrent"
        ]
    )

    current_assets = _make_result(current_assets_fact)

    # --------------------------------------------------
    # NON-CURRENT ASSETS
    # --------------------------------------------------

    noncurrent_assets_fact = _find_first_fact(
        company_facts,
        filing,
        [
            "AssetsNoncurrent"
        ]
    )

    if noncurrent_assets_fact is not None:

        noncurrent_assets = _make_result(
            noncurrent_assets_fact
        )

    elif (
        total_assets["value"] is not None
        and current_assets["value"] is not None
    ):

        noncurrent_assets = _make_result(
            None,
            calculated_value=(
                total_assets["value"]
                - current_assets["value"]
            ),
            calculated_source=(
                "Calculated: Total Assets minus Current Assets"
            )
        )

    else:

        noncurrent_assets = _make_result(None)

    # --------------------------------------------------
    # TOTAL LIABILITIES
    # --------------------------------------------------

    liabilities_fact = _find_first_fact(
        company_facts,
        filing,
        [
            "Liabilities"
        ]
    )

    total_liabilities = _make_result(liabilities_fact)

    # --------------------------------------------------
    # CURRENT LIABILITIES
    # --------------------------------------------------

    current_liabilities_fact = _find_first_fact(
        company_facts,
        filing,
        [
            "LiabilitiesCurrent"
        ]
    )

    current_liabilities = _make_result(
        current_liabilities_fact
    )

    # --------------------------------------------------
    # NON-CURRENT LIABILITIES
    # --------------------------------------------------

    noncurrent_liabilities_fact = _find_first_fact(
        company_facts,
        filing,
        [
            "LiabilitiesNoncurrent"
        ]
    )

    if noncurrent_liabilities_fact is not None:

        noncurrent_liabilities = _make_result(
            noncurrent_liabilities_fact
        )

    elif (
        total_liabilities["value"] is not None
        and current_liabilities["value"] is not None
    ):

        noncurrent_liabilities = _make_result(
            None,
            calculated_value=(
                total_liabilities["value"]
                - current_liabilities["value"]
            ),
            calculated_source=(
                "Calculated: Total Liabilities minus Current Liabilities"
            )
        )

    else:

        noncurrent_liabilities = _make_result(None)

    # --------------------------------------------------
    # TOTAL EQUITY
    # --------------------------------------------------

    equity_tags = [
        "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest",
        "StockholdersEquity",
        "PartnersCapitalIncludingPortionAttributableToNoncontrollingInterest",
        "PartnersCapital",
        "MembersEquityIncludingPortionAttributableToNoncontrollingInterest",
        "MembersEquity",
        "PermanentEquity"
    ]

    equity_facts = []

    for tag in equity_tags:

        value = _get_instant_fact(
            company_facts,
            filing,
            tag
        )

        if value is not None:

            equity_facts.append({
                "value": value,
                "tag": tag
            })

    # --------------------------------------------------
    # TOTAL LIABILITIES AND EQUITY
    # --------------------------------------------------

    liabilities_and_equity_fact = _find_first_fact(
        company_facts,
        filing,
        [
            "LiabilitiesAndStockholdersEquity",
            "LiabilitiesAndPartnersCapital",
            "LiabilitiesAndMembersEquity"
        ]
    )

    liabilities_and_equity = (
        liabilities_and_equity_fact["value"]
        if liabilities_and_equity_fact
        else None
    )

    # If total liabilities are missing, attempt to calculate
    # them using liabilities and equity less reported equity.

    if (
        total_liabilities["value"] is None
        and liabilities_and_equity is not None
        and equity_facts
    ):

        selected_equity = equity_facts[0]

        total_liabilities = _make_result(
            None,
            calculated_value=(
                liabilities_and_equity
                - selected_equity["value"]
            ),
            calculated_source=(
                "Calculated: Total Liabilities and Equity "
                "less reported equity"
            )
        )

    # --------------------------------------------------
    # SELECT TOTAL EQUITY
    # --------------------------------------------------

    total_equity = _make_result(None)

    if (
        total_assets["value"] is not None
        and total_liabilities["value"] is not None
        and equity_facts
    ):

        expected_equity = (
            total_assets["value"]
            - total_liabilities["value"]
        )

        selected_equity = min(
            equity_facts,
            key=lambda item: abs(
                item["value"] - expected_equity
            )
        )

        difference = abs(
            selected_equity["value"] - expected_equity
        )

        tolerance = max(
            1_000_000,
            abs(total_assets["value"]) * 0.005
        )

        if difference <= tolerance:

            total_equity = _make_result(
                selected_equity
            )

        else:

            total_equity = _make_result(
                None,
                calculated_value=expected_equity,
                calculated_source=(
                    "Calculated: Total Assets minus Total Liabilities"
                )
            )

    elif equity_facts:

        total_equity = _make_result(
            equity_facts[0]
        )

    elif (
        total_assets["value"] is not None
        and total_liabilities["value"] is not None
    ):

        total_equity = _make_result(
            None,
            calculated_value=(
                total_assets["value"]
                - total_liabilities["value"]
            ),
            calculated_source=(
                "Calculated: Total Assets minus Total Liabilities"
            )
        )

    # --------------------------------------------------
    # EQUITY COMPONENTS
    # --------------------------------------------------

    equity_components = _get_equity_components(
        company_facts,
        filing
    )

    # --------------------------------------------------
    # ACCOUNTING EQUATION CHECK
    # --------------------------------------------------

    reconciliation_difference = None
    reconciliation_status = "Unable to check"

    if (
        total_assets["value"] is not None
        and total_liabilities["value"] is not None
        and total_equity["value"] is not None
    ):

        reconciliation_difference = (
            total_assets["value"]
            - total_liabilities["value"]
            - total_equity["value"]
        )

        tolerance = max(
            1_000_000,
            abs(total_assets["value"]) * 0.005
        )

        if abs(reconciliation_difference) <= tolerance:

            reconciliation_status = "Reconciles"

        else:

            reconciliation_status = "Does not reconcile"

    # --------------------------------------------------
    # RETURN RESULTS
    # --------------------------------------------------

    return {

        # Original headline figures.
        "total_assets": total_assets["value"],
        "total_liabilities": total_liabilities["value"],
        "total_equity": total_equity["value"],

        "assets_source": total_assets["source"],
        "liabilities_source": total_liabilities["source"],
        "equity_source": total_equity["source"],

        # New asset breakdown.
        "current_assets": current_assets["value"],
        "current_assets_source": current_assets["source"],

        "noncurrent_assets": noncurrent_assets["value"],
        "noncurrent_assets_source": noncurrent_assets["source"],

        # New liability breakdown.
        "current_liabilities": current_liabilities["value"],
        "current_liabilities_source": current_liabilities["source"],

        "noncurrent_liabilities": noncurrent_liabilities["value"],
        "noncurrent_liabilities_source": noncurrent_liabilities["source"],

        # New equity breakdown.
        "equity_components": equity_components,

        # Reconciliation.
        "reconciliation_difference": reconciliation_difference,
        "reconciliation_status": reconciliation_status,

        # Filing details.
        "report_date": report_date,
        "filing_date": filing_date
    }
