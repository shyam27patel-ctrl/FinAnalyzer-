
import requests
import streamlit as st

# SEC requires a descriptive User-Agent
HEADERS = {
    "User-Agent": "FinAnalyzer sp62357@my.utexas.edu"
}

SEC_TICKER_URL = (
    "https://www.sec.gov/files/company_tickers.json"
)

SEC_SUBMISSIONS_URL = (
    "https://data.sec.gov/submissions/CIK{}.json"
)

SEC_COMPANYFACTS_URL = (
    "https://data.sec.gov/api/xbrl/companyfacts/CIK{}.json"
)


@st.cache_data(ttl=86400)
def get_company_tickers():
    """Retrieve the SEC company ticker directory."""

    response = requests.get(
        SEC_TICKER_URL,
        headers=HEADERS,
        timeout=30
    )

    response.raise_for_status()

    return response.json()


def get_company_cik(ticker):
    """Find a company's SEC CIK using its ticker."""

    ticker = ticker.strip().upper()

    companies = get_company_tickers()

    for company in companies.values():

        if company["ticker"].upper() == ticker:

            return str(company["cik_str"]).zfill(10)

    return None


def get_company_submissions(cik):
    """Retrieve SEC filing information."""

    url = SEC_SUBMISSIONS_URL.format(cik)

    response = requests.get(
        url,
        headers=HEADERS,
        timeout=30
    )

    response.raise_for_status()

    return response.json()


def get_latest_10k(cik):
    """Find the latest 10-K filing."""

    submissions = get_company_submissions(cik)

    filings = submissions["filings"]["recent"]

    for i, form in enumerate(filings["form"]):

        if form == "10-K":

            return {
                "filing_date": filings["filingDate"][i],
                "report_date": filings["reportDate"][i],
                "accession_number": filings["accessionNumber"][i],
                "primary_document": filings["primaryDocument"][i]
            }

    return None


def get_company_facts(cik):
    """Retrieve company XBRL financial facts."""

    url = SEC_COMPANYFACTS_URL.format(cik)

    response = requests.get(
        url,
        headers=HEADERS,
        timeout=60
    )

    response.raise_for_status()

    return response.json()
