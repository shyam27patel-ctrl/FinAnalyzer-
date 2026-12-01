
import streamlit as st

from xbrl_taxonomy import (
    load_taxonomy,
    get_accounting_library,
    get_accounting_labels,
    build_accounting_library,
    get_balance_sheet_structure,
    get_usable_balance_sheet_tags
)

st.set_page_config(
    page_title="FinAnalyzer",
    page_icon="📊"
)

st.title("FinAnalyzer")

st.write("US GAAP Taxonomy Diagnostic")

if st.button("Run Taxonomy Test"):

    try:
        with st.spinner("Loading taxonomy..."):

            taxonomy = load_taxonomy()
            library = get_accounting_library()
            labels = get_accounting_labels()
            full_library = build_accounting_library()
            structure = get_balance_sheet_structure()
            balance_sheet_tags = get_usable_balance_sheet_tags()

        st.success("Taxonomy loaded successfully!")

        col1, col2 = st.columns(2)

        col1.metric("Taxonomy Files", len(taxonomy.namelist()))
        col2.metric("Accounting Concepts", len(library))

        col1.metric("Accounting Labels", len(labels))
        col2.metric("Presentation Relationships", len(structure))

        st.subheader("Balance Sheet Tags")

        st.metric("Usable Tags", len(balance_sheet_tags))

        st.dataframe(
            balance_sheet_tags,
            use_container_width=True
        )

    except Exception as e:
        st.error("Taxonomy test failed.")
        st.exception(e)
