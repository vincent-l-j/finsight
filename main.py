import pandas as pd
from decimal import Decimal, getcontext

# Set the context for Decimal (precision and rounding)
getcontext().prec = 10  # Set precision to 10 decimal places


def aggregate_transactions(filename: str):
    # read csv
    df = pd.read_csv(filename)
    # aggregate by unique description and month
    # calculate subtotals column (and row?)
    # return aggregated df

    date_col = "Date"
    description_col = "Narrative"
    amount_col = "Amount"
    debit_amount = "Debit Amount"
    credit_amount = "Credit Amount"

    # Load the CSV file
    file_path = "transactions.csv"  # Replace with your CSV file path
    df = pd.read_csv(
        file_path, parse_dates=[date_col], date_format="%d/%m/%y", dayfirst=True
    )
    # fill empty cells with 0.0 amounts
    df[[debit_amount, credit_amount]] = df[[debit_amount, credit_amount]].fillna(
        value="0"
    )
    # Cast to Decimal
    df[debit_amount] = df[debit_amount].apply(lambda x: Decimal(str(x)))
    df[credit_amount] = df[credit_amount].apply(lambda x: Decimal(str(x)))
    # calculate amount
    df[amount_col] = df[debit_amount] - df[credit_amount]

    # Ensure the necessary columns exist
    # required_columns = {"date", "description", "amount"}
    required_columns = {date_col, description_col, amount_col}
    if not required_columns.issubset(df.columns):
        raise ValueError(f"The CSV file must contain these columns: {required_columns}")

    # Add a 'month' column in "YYYY-MM" format
    month_col = "month"
    df[month_col] = df[date_col].dt.to_period("M").astype(str)
    df.to_csv("test.csv", index=False)

    # Pivot the table to show unique expenses and monthly sums
    pivot_table = df.pivot_table(
        index=description_col,
        columns=month_col,
        values=amount_col,
        aggfunc="sum",
        fill_value=0,
    )

    # Reset the index to make the DataFrame easier to work with
    pivot_table = pivot_table.reset_index()

    # Save the result to a CSV file (optional)
    pivot_table.to_csv("aggregated_expenses.csv", index=False)

    # Print the resulting DataFrame
    print(pivot_table)


def main():
    # write streamlit
    # if csv loaded, show result
    # else ask to load csv
    filename = "transactions.csv"
    aggregate_transactions(filename)


if __name__ == "__main__":
    main()
