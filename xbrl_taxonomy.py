
import requests
import pandas as pd
import zipfile
import io
import xml.etree.ElementTree as ET
from functools import lru_cache

# --------------------------------------------------
# 1. DOWNLOAD THE US GAAP TAXONOMY
# --------------------------------------------------

TAXONOMY_URL = "https://xbrl.fasb.org/us-gaap/2026/us-gaap-2026.zip"


@lru_cache(maxsize=1)
def load_taxonomy():
    response = requests.get(TAXONOMY_URL, timeout=60)
    response.raise_for_status()

    taxonomy_zip = zipfile.ZipFile(io.BytesIO(response.content))

    return taxonomy_zip


# --------------------------------------------------
# 2. BUILD THE ACCOUNTING CONCEPT LIBRARY
# --------------------------------------------------

@lru_cache(maxsize=1)
def get_accounting_library():

    taxonomy_zip = load_taxonomy()

    xsd_path = "us-gaap-2026/elts/us-gaap-2026.xsd"

    root = ET.fromstring(taxonomy_zip.read(xsd_path))

    xs = "{http://www.w3.org/2001/XMLSchema}"
    xbrli = "{http://www.xbrl.org/2003/instance}"

    concepts = []

    for element in root.findall(f".//{xs}element"):

        concepts.append({
            "Tag": element.get("name"),
            "ID": element.get("id"),
            "Data Type": element.get("type"),
            "Abstract": element.get("abstract"),
            "Period Type": element.get(f"{xbrli}periodType"),
            "Balance": element.get(f"{xbrli}balance")
        })

    accounting_library = pd.DataFrame(concepts)

    accounting_library = (
        accounting_library
        .drop_duplicates(subset=["Tag"])
        .reset_index(drop=True)
    )

    return accounting_library


# --------------------------------------------------
# 3. GET ACCOUNTING LABELS
# --------------------------------------------------

@lru_cache(maxsize=1)
def get_accounting_labels():

    taxonomy_zip = load_taxonomy()

    label_path = "us-gaap-2026/elts/us-gaap-lab-2026.xml"

    root = ET.fromstring(taxonomy_zip.read(label_path))

    link = "{http://www.xbrl.org/2003/linkbase}"
    xlink = "{http://www.w3.org/1999/xlink}"

    labels = {}

    for link_element in root.findall(f".//{link}labelLink"):

        locators = {}
        resources = {}

        for locator in link_element.findall(f"{link}loc"):

            href = locator.get(f"{xlink}href")
            label_id = locator.get(f"{xlink}label")

            if href and label_id:
                locators[label_id] = href.split("#")[-1]

        for resource in link_element.findall(f"{link}label"):

            resource_id = resource.get(f"{xlink}label")

            if resource_id and resource.text:
                resources[resource_id] = resource.text.strip()

        for arc in link_element.findall(f"{link}labelArc"):

            from_id = arc.get(f"{xlink}from")
            to_id = arc.get(f"{xlink}to")

            if from_id in locators and to_id in resources:

                concept = locators[from_id]
                label = resources[to_id]

                if concept not in labels:
                    labels[concept] = label

    clean_labels = {
        tag.replace("us-gaap_", "", 1): label
        for tag, label in labels.items()
    }

    return clean_labels


# --------------------------------------------------
# 4. COMBINE ACCOUNTING CONCEPTS AND LABELS
# --------------------------------------------------

@lru_cache(maxsize=1)
def build_accounting_library():

    library = get_accounting_library().copy()

    labels = get_accounting_labels()

    library["Label"] = library["Tag"].map(labels)

    columns = [
        "Tag",
        "Label",
        "ID",
        "Data Type",
        "Abstract",
        "Period Type",
        "Balance"
    ]

    return library[columns]


# --------------------------------------------------
# 5. SEARCH ACCOUNTING TAGS
# --------------------------------------------------

def search_accounting_tags(keyword):

    library = build_accounting_library()

    results = library[
        library["Tag"].str.contains(
            keyword,
            case=False,
            na=False
        )
        |
        library["Label"].str.contains(
            keyword,
            case=False,
            na=False
        )
    ]

    return results[
        ["Tag", "Label", "Period Type", "Balance"]
    ]


# --------------------------------------------------
# 6. EXTRACT BALANCE SHEET PRESENTATION STRUCTURE
# --------------------------------------------------

@lru_cache(maxsize=1)
def get_balance_sheet_structure():

    taxonomy_zip = load_taxonomy()

    presentation_path = (
        "us-gaap-2026/stm/"
        "us-gaap-stm-sfp-cls-pre-2026.xml"
    )

    root = ET.fromstring(
        taxonomy_zip.read(presentation_path)
    )

    link = "{http://www.xbrl.org/2003/linkbase}"
    xlink = "{http://www.w3.org/1999/xlink}"

    relationships = []

    presentation_links = root.findall(
        f".//{link}presentationLink"
    )

    for presentation_link in presentation_links:

        locator_tags = {}

        for locator in presentation_link.findall(
            f"{link}loc"
        ):

            locator_id = locator.get(f"{xlink}label")
            href = locator.get(f"{xlink}href")

            if locator_id and href and "#" in href:

                tag = href.split("#")[-1]

                tag = tag.replace("us-gaap_", "", 1)

                locator_tags[locator_id] = tag

        for arc in presentation_link.findall(
            f"{link}presentationArc"
        ):

            parent_id = arc.get(f"{xlink}from")
            child_id = arc.get(f"{xlink}to")

            if (
                parent_id in locator_tags
                and child_id in locator_tags
            ):

                relationships.append({
                    "Parent": locator_tags[parent_id],
                    "Child": locator_tags[child_id],
                    "Order": float(arc.get("order", 0))
                })

    structure = pd.DataFrame(relationships)

    labels = get_accounting_labels()

    if not structure.empty:

        structure["Parent Label"] = (
            structure["Parent"].map(labels)
        )

        structure["Child Label"] = (
            structure["Child"].map(labels)
        )

    return structure


# --------------------------------------------------
# 7. IDENTIFY USABLE BALANCE SHEET TAGS
# --------------------------------------------------

@lru_cache(maxsize=1)
def get_usable_balance_sheet_tags():

    library = build_accounting_library()

    structure = get_balance_sheet_structure()

    # Keep monetary concepts measured at a specific date
    usable = library[
        (library["Period Type"] == "instant")
        & (library["Abstract"].isna())
        & (
            library["Data Type"]
            == "xbrli:monetaryItemType"
        )
    ].copy()

    # Keep only concepts in the official balance sheet presentation
    presentation_tags = (
        set(structure["Parent"])
        | set(structure["Child"])
    )

    usable = usable[
        usable["Tag"].isin(presentation_tags)
    ].copy()

    usable = usable[
        ["Tag", "Label", "Period Type", "Balance"]
    ].reset_index(drop=True)

    # Balance sheet categories
    category_sections = {

        "Current Assets":
            "AssetsCurrentAbstract",

        "Noncurrent Assets":
            "AssetsNoncurrentAbstract",

        "Current Liabilities":
            "LiabilitiesCurrentAbstract",

        "Noncurrent Liabilities":
            "LiabilitiesNoncurrentAbstract",

        "Equity":
            "StockholdersEquityAbstract"
    }

    # Recursively identify all descendants of a category
    def get_all_descendants(parent_tag):

        descendants = []

        children = structure[
            structure["Parent"] == parent_tag
        ].sort_values("Order")

        for _, row in children.iterrows():

            child_tag = row["Child"]

            descendants.append(child_tag)

            descendants.extend(
                get_all_descendants(child_tag)
            )

        return descendants

    category_descendants = {

        category: get_all_descendants(parent)

        for category, parent in category_sections.items()
    }

    # Assign each concept to a balance sheet category
    def assign_category(tag):

        for category, descendants in category_descendants.items():

            if tag in descendants:
                return category

        if tag == "Assets":
            return "Total Assets"

        elif tag == "Liabilities":
            return "Total Liabilities"

        elif "TemporaryEquity" in tag:
            return "Temporary Equity"

        elif "RedeemableNoncontrollingInterest" in tag:
            return "Redeemable Noncontrolling Interests"

        elif tag in [
            "MinorityInterest",
            "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest"
        ]:
            return "Noncontrolling Interests"

        elif any(
            word in tag
            for word in [
                "PartnersCapital",
                "MembersEquity",
                "MembersCapital",
                "OtherPartnersCapital",
                "GeneralPartnersCapital",
                "LimitedPartnersCapital"
            ]
        ):
            return "Partnership and Member Equity"

        elif tag == "LiabilitiesAndStockholdersEquity":
            return "Total Liabilities and Equity"

        return "Other / Specialist"

    usable["Category"] = usable["Tag"].apply(
        assign_category
    )

    return usable
