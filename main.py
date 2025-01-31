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
    dir_files = "ignore/csv"
    files = [
        f"{dir_files}/{loan_account_id}_20250114.csv",
        f"{dir_files}/{offset_account_id}_20250114.csv",
        f"{dir_files}/Data_export_13012025.csv",
    ]
    df_total = pd.DataFrame()
    # identify which file
    for f in files:
        if loan_account_id in f:
            df = clean_loan_account(f)
        elif offset_account_id in f:
            df = clean_offset_account(f)
        elif "Data_export" in f:
            df = clean_westpac_accounts(f)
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
