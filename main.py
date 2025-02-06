import pandas as pd
from utils import (
    categorise_transactions,
    load_data,
    match_transfers,
)


def main():
    dir_files = "ignore/csv"
    df_total = load_data(dir_files)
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
