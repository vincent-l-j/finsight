import streamlit as st
import pandas as pd
from decimal import Decimal, getcontext
from io import BytesIO

# Set the context for Decimal (precision and rounding)
getcontext().prec = 10  # Set precision to 10 decimal places


def categorize_transactions(df, rules):
    """Categorize transactions based on user-defined rules."""
    df["category"] = "Uncategorized"  # Default category

    for rule in rules:
        if rule["rule_type"] == "Starts with":
            df.loc[
                df["description"].str.startswith(rule["value"], na=False), "category"
            ] = rule["category"]
        elif rule["rule_type"] == "Contains":
            df.loc[
                df["description"].str.contains(rule["value"], case=False, na=False),
                "category",
            ] = rule["category"]
        elif rule["rule_type"] == "Exact match":
            df.loc[df["description"] == rule["value"], "category"] = rule["category"]

    # Default uncategorized transactions to their description
    df.loc[df["category"] == "Uncategorized", "category"] = df["description"]

    return df


def aggregate_by_category(df):
    """Aggregate transactions by category and month using Decimal."""
    df["month"] = df["date"].dt.to_period("M").astype(str)

    # Convert amounts to Decimal for accurate arithmetic
    df["amount"] = df["amount"].apply(lambda x: Decimal(str(x)))  # Convert to Decimal

    # Perform aggregation
    pivot_table = df.pivot_table(
        index="category",
        columns="month",
        values="amount",
        aggfunc="sum",
        fill_value=Decimal("0"),
    )

    # Convert results back to float for final output and round to 2 decimal places
    pivot_table = pivot_table.applymap(
        lambda x: round(x, 2)
    )  # Round each value to 2 decimal places

    return pivot_table.reset_index()


def convert_df_to_csv(df):
    """Convert a DataFrame to a downloadable CSV file."""
    buffer = BytesIO()
    df.to_csv(buffer, index=False)
    buffer.seek(0)
    return buffer


def main():
    st.title("Transaction Categoriser & Aggregator")
    st.write(
        "Upload a CSV file of transactions with columns: `date`, `description`, and `amount`."
    )

    uploaded_file = st.file_uploader("Choose a CSV file", type=["csv"])

    if uploaded_file:
        # Read the CSV file, ensuring that the correct decimal and thousands separators are handled
        df = pd.read_csv(
            uploaded_file,
            parse_dates=["date"],
            dayfirst=True,
            thousands=",",
            decimal=".",
        )

        # Ensure required columns exist
        required_columns = {"date", "description", "amount"}
        if not required_columns.issubset(df.columns):
            st.error(
                f"The uploaded CSV file must contain these columns: {required_columns}"
            )
        else:
            st.write("### Define Categorization Rules")
            if "rules" not in st.session_state:
                st.session_state.rules = []

            # Dynamic Rule Management
            with st.form("categorization_rules"):
                st.write("### Current Rules")
                for idx, rule in enumerate(st.session_state.rules):
                    cols = st.columns([2, 2, 2, 1])
                    with cols[0]:
                        rule["category"] = st.text_input(
                            f"Category {idx+1}",
                            value=rule["category"],
                            key=f"category_{idx}",
                        )
                    with cols[1]:
                        rule["rule_type"] = st.selectbox(
                            f"Type {idx+1}",
                            options=["Starts with", "Contains", "Exact match"],
                            index=["Starts with", "Contains", "Exact match"].index(
                                rule["rule_type"]
                            ),
                            key=f"rule_type_{idx}",
                        )
                    with cols[2]:
                        rule["value"] = st.text_input(
                            f"Value {idx+1}", value=rule["value"], key=f"value_{idx}"
                        )
                    with cols[3]:
                        if st.button("Remove", key=f"remove_{idx}"):
                            st.session_state.rules.pop(idx)

                st.write("---")
                if st.button("Add Rule"):
                    st.session_state.rules.append(
                        {"category": "", "rule_type": "Starts with", "value": ""}
                    )

                submitted = st.form_submit_button("Apply Rules")

            # Apply Rules
            if submitted:
                if st.session_state.rules:
                    categorized_df = categorize_transactions(df, st.session_state.rules)
                    aggregated_data = aggregate_by_category(categorized_df)

                    st.write("### Categorized and Aggregated Results")
                    st.dataframe(aggregated_data)

                    # Option to download the aggregated results
                    csv_buffer = convert_df_to_csv(aggregated_data)
                    st.download_button(
                        label="Download Aggregated Results",
                        data=csv_buffer,
                        file_name="categorized_aggregated_expenses.csv",
                        mime="text/csv",
                    )
                else:
                    st.warning("No rules defined! Please add at least one rule.")


if __name__ == "__main__":
    main()
