
def display_section(title, data):

    if data.empty:
        return

    st.markdown(f"#### {title}")

    display = data.copy()

    display["Reported Value"] = display.apply(
        lambda row: format_value(
            row["Value"],
            row["Unit"]
        ),
        axis=1
    )

    display = display[
        [
            "Financial Statement Item",
            "Reported Value"
        ]
    ]

    html = """
    <style>
    .financial-table {
        width: 100%;
        border-collapse: collapse;
        margin-bottom: 15px;
        color: #ffffff;
        font-size: 15px;
    }

    .financial-table td {
        padding: 11px 14px;
        border-bottom: 1px solid #426482;
    }

    .financial-table td:first-child {
        width: 75%;
        text-align: left;
    }

    .financial-table td:last-child {
        width: 25%;
        text-align: right;
        font-weight: 600;
    }

    .financial-table tr:hover {
        background-color: #102f4b;
    }
    </style>
    <table class="financial-table">
    """

    for _, row in display.iterrows():

        item = str(row["Financial Statement Item"])
        value = str(row["Reported Value"])

        important_items = [
            "total assets",
            "total current assets",
            "total noncurrent assets",
            "total non-current assets",
            "total liabilities",
            "total current liabilities",
            "total noncurrent liabilities",
            "total non-current liabilities",
            "total stockholders' equity",
            "total stockholders’ equity",
            "total shareholders' equity",
            "total liabilities and stockholders' equity",
            "total liabilities and stockholders’ equity",
            "total liabilities and shareholders' equity",
            "total liabilities and shareholders’ equity",
            "gross profit",
            "total operating expenses",
            "operating income",
            "income before tax",
            "net income"
        ]

        bold = item.lower().strip() in important_items

        if bold:
            html += f"""
            <tr>
                <td><strong>{item}</strong></td>
                <td><strong>{value}</strong></td>
            </tr>
            """
        else:
            html += f"""
            <tr>
                <td>{item}</td>
                <td>{value}</td>
            </tr>
            """

    html += "</table>"

    st.markdown(
        html,
        unsafe_allow_html=True
    )
