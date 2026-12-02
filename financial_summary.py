
"""
financial_summary.py

Extracts the three headline balance sheet figures directly from
SEC Company Facts for the selected annual filing:

    1. Total Assets
    2. Total Liabilities
    3. Total Equity

It matches the facts to the filing's reporting date and accession
number wherever that information is available.

If total equity is not reported in a suitable form, it calculates
equity as Total Assets minus Total Liabilities and labels it as
calculated rather than reported.
"""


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


def _get_instant_fact(company_facts, filing, tag):
    """
    Retrieve one USD instant fact from the selected filing.

    Instant facts have an end date but no start date.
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

    entries = concept.get("units", {}).get("USD", [])

    if not entries:
        return None

    matching_entries = []

    for entry in entries:

        # The fact must relate to the selected reporting date.
        if entry.get("end") != report_date:
            continue

        # Balance sheet figures are instant facts, not duration facts.
        if entry.get("start"):
            continue

        # Only annual filings are considered.
        if entry.get("form") not in ["10-K", "10-K/A"]:
            continue

        matching_entries.append(entry)

    if not matching_entries:
        return None

    # Prefer the exact accession number when available.
    if accession:

        target_accession = _normalise_accession(accession)

        accession_matches = [
            entry for entry in matching_entries
            if _normalise_accession(entry.get("accn"))
            == target_accession
        ]

        if accession_matches:
            matching_entries = accession_matches

    # Otherwise, prefer the filing date supplied by get_latest_10k().
    if filing_date:

        date_matches = [
            entry for entry in matching_entries
            if entry.get("filed") == filing_date
        ]

        if date_matches:
            matching_entries = date_matches

    # Use the most recently filed matching fact.
    matching_entries.sort(
        key=lambda entry: entry.get("filed", ""),
        reverse=True
    )

    try:
        return float(matching_entries[0]["val"])
    except (ValueError, TypeError, KeyError):
        return None


def _find_first_fact(company_facts, filing, candidate_tags):
    """Find the first available fact from a list of possible tags."""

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


def build_headline_metrics(company_facts, filing):
    """
    Build the three headline balance sheet figures.

    Returns a dictionary containing:
        total_assets
        total_liabilities
        total_equity
        source labels
        reconciliation information
        reporting date

    Reported and calculated figures are distinguished.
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

    total_assets = (
        assets_fact["value"]
        if assets_fact
        else None
    )

    assets_source = (
        f"Reported: {assets_fact['tag']}"
        if assets_fact
        else "Unavailable"
    )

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

    total_liabilities = (
        liabilities_fact["value"]
        if liabilities_fact
        else None
    )

    liabilities_source = (
        f"Reported: {liabilities_fact['tag']}"
        if liabilities_fact
        else "Unavailable"
    )

    # --------------------------------------------------
    # TOTAL EQUITY
    # --------------------------------------------------

    # Companies can report equity using different standard
    # US GAAP concepts. We check several possible tags.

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

    # If total liabilities are unavailable, attempt to derive
    # them from total liabilities and equity less reported equity.

    if (
        total_liabilities is None
        and liabilities_and_equity is not None
        and equity_facts
    ):

        selected_equity = equity_facts[0]

        total_liabilities = (
            liabilities_and_equity
            - selected_equity["value"]
        )

        liabilities_source = (
            "Calculated: Total Liabilities and Equity "
            "less reported equity"
        )

    # --------------------------------------------------
    # SELECT THE MOST APPROPRIATE EQUITY FIGURE
    # --------------------------------------------------

    total_equity = None
    equity_source = "Unavailable"

    if (
        total_assets is not None
        and total_liabilities is not None
        and equity_facts
    ):

        # The accounting equation gives us the expected total equity.
        expected_equity = total_assets - total_liabilities

        # Prefer the reported equity figure that most closely
        # agrees with the accounting equation.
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
            abs(total_assets) * 0.005
        )

        if difference <= tolerance:

            total_equity = selected_equity["value"]

            equity_source = (
                f"Reported: {selected_equity['tag']}"
            )

        else:

            # Do not present a potentially incomplete equity
            # figure as total equity.
            total_equity = expected_equity

            equity_source = (
                "Calculated: Total Assets minus Total Liabilities"
            )

    elif equity_facts:

        # If the other headline figures are unavailable,
        # retain the reported equity figure but identify it.
        selected_equity = equity_facts[0]

        total_equity = selected_equity["value"]

        equity_source = (
            f"Reported: {selected_equity['tag']}"
        )

    elif (
        total_assets is not None
        and total_liabilities is not None
    ):

        # If no suitable reported equity fact is available,
        # calculate the balancing figure.
        total_equity = total_assets - total_liabilities

        equity_source = (
            "Calculated: Total Assets minus Total Liabilities"
        )

    # --------------------------------------------------
    # ACCOUNTING EQUATION CHECK
    # --------------------------------------------------

    reconciliation_difference = None
    reconciliation_status = "Unable to check"

    if (
        total_assets is not None
        and total_liabilities is not None
        and total_equity is not None
    ):

        reconciliation_difference = (
            total_assets
            - total_liabilities
            - total_equity
        )

        tolerance = max(
            1_000_000,
            abs(total_assets) * 0.005
        )

        if abs(reconciliation_difference) <= tolerance:

            reconciliation_status = "Reconciles"

        else:

            reconciliation_status = "Does not reconcile"

    # --------------------------------------------------
    # RETURN RESULTS
    # --------------------------------------------------

    return {
        "total_assets": total_assets,
        "total_liabilities": total_liabilities,
        "total_equity": total_equity,

        "assets_source": assets_source,
        "liabilities_source": liabilities_source,
        "equity_source": equity_source,

        "reconciliation_difference": reconciliation_difference,
        "reconciliation_status": reconciliation_status,

        "report_date": report_date,
        "filing_date": filing_date
    }
