import pandas as pd
from utils import (
    categorise_transactions,
    clean_loan_account,
    clean_offset_account,
    clean_westpac_accounts,
    loan_account_id,
    match_transfers,
    offset_account_id,
)


def main():
    # set the opening or closing balances
    dir_files = "ignore/csv"
    files = [
        f"{dir_files}/{loan_account_id}_20250114.csv",
        f"{dir_files}/{offset_account_id}_20250114.csv",
        f"{dir_files}/Data_export_13012025.csv",
    ]
    balances_open_close = {
        loan_account_id: ["0", "-513657.18"],
        offset_account_id: [None, "76494.14"],
        "032168012167": [None, "aoeu"],
        "032278927819": [None, ""],
        "732382839904": [None, ""],
        "732168513700": [None, ""],
        "1696": [None, ""],
        "032382556704": [None, ""],
    }
    df_total = pd.DataFrame()
    # identify which file
    for f in files:
        if loan_account_id in f:
            df = clean_loan_account(
                f,
                opening_balance=balances_open_close[loan_account_id][0],
                closing_balance=balances_open_close[loan_account_id][1],
            )
        elif offset_account_id in f:
            df = clean_offset_account(
                f,
                opening_balance=balances_open_close[offset_account_id][0],
                closing_balance=balances_open_close[offset_account_id][1],
            )
        elif "Data_export" in f:
            df = clean_westpac_accounts(f, balances_open_close)
        else:
            raise ValueError(f"Unrecognised filename: {f}")
        df_total = pd.concat([x for x in [df, df_total] if not x.empty])
    df_total = match_transfers(df_total)
    df_total = categorise_transactions(df_total)
    df_total[df_total["Date"] > pd.to_datetime("2024-06-30")].to_csv(
        f"{dir_files}/test_total.csv", index=False
    )
    df_total[
        (df_total["Date"] > pd.to_datetime("2024-06-30")) & df_total["match_id"].isna()
    ].to_csv(f"{dir_files}/ignore_transfers.csv", index=False)


if __name__ == "__main__":
    main()
