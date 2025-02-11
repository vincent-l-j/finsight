from datetime import datetime
import os
import re
import pandas as pd
from decimal import Decimal

account_column = "Account"
amount_column = "Amount"
balance_column = "Balance"
date_column = "Date"
description_column = "Description"
transfer_account_column = "Transfer"
match_col = "match_id"

column_order_std = [
    date_column,
    amount_column,
    balance_column,
    account_column,
    description_column,
]

loan_account_id = "0042881862YX01"
offset_account_id = "0042881862FX01"
joint_ev_id = "732382839904"
joint_savings_id = "032382556704"
credit_card_id = "1696"
fun_fund_id = "732168513700"
fun_savings_id = "032168012167"
bob_biller_id = "032278927819"
spouse_income_id = "Spouse Income"


def categorise_transactions(df: pd.DataFrame) -> pd.DataFrame:
    # for idx, row in df[df[match_col].isna()].iterrows():
    #     # Look for potential matches
    #     if pd.notna(df.at[idx, match_col]):
    #         # skip when already matched
    #         continue
    # TODO: move this to the outer function
    # Set rules: map exact description to corresponding account only when no matching transaction
    ruleset = {
        "ADVANCE                                  - SETTLEMENT": "Initial Loan",
        "LOAN PROCESSING FEE                      - 644001PQ3203A LOAN PROCESSING FEE": "Initial Loan",
        "DEBIT INTEREST": "Loan Interest",
        "MONTHLY ADMINISTRATION FEE": "Offset Account Fee",
        "TRANSPORTFORNSW OPAL CHIPPENDALE AUS": "Public Transport",
    }

    def category_rules(record: dict) -> str:
        transfer_account = record[transfer_account_column]
        if transfer_account:
            return transfer_account

        description: str = record[description_column]
        result = ruleset.get(description)
        if result is not None:
            return result

        account: str = record[account_column]
        amount = record[amount_column]
        date = record[date_column]
        if (
            (account == offset_account_id) and description.split()[-2] == "FRANCES"
        ) or ((not account.endswith("X01")) and ("TFR Fun Fund" in description)):
            return spouse_income_id
        elif any(x in description for x in ["Internet", "BPAY TANGERINE"]):
            return "Internet"
        elif (
            account == fun_fund_id
            or "WEST HQ" in description
            or description.endswith("Mikazuki eat out 12 JAN 2025")
            or any(
                description.startswith(x)
                for x in [
                    "SITTANOS BAR",
                    "BIG W",
                    "ShopBack Chatime",
                    "SQ *YAYOI TEISHOKU JAP",
                    "EZI*CHOOVIE MELBOURNE",
                    "BETTYS BURGERS",
                    "EVENT CINEMAS",
                ]
            )
        ):
            return "Fun Lally"
        elif (
            ("WOOLWORTHS" in description)
            or any(
                description.startswith(x)
                for x in [
                    "COSTCO WHOLESALE",
                    "TRIM'S FRESH PENRITH",
                    "TONGLI SUPERMARKET",
                    "NECRON PTY. LIMITED BLACKTOWN",
                    "FRUITOPIA MT DRUITT",
                    "Krispy Kreme",
                    "FRANGO MARSDEN PARK",
                ]
            )
            or any(
                description.endswith(x)
                for x in [
                    "PYMT Groceries",
                    "Groceries Groceries",
                    "Vincent Jadraque Groceries",
                ]
            )
            or (
                description.startswith("DEPOSIT-OSKO PAYMENT")
                and description.endswith("Vincent Jadraque")
            )
            or description == "AMAZON AU RETAIL SYDNEY AUS"
        ):
            return "Groceries"
        elif "7-ELEVEN" in description or any(
            description.startswith(x)
            for x in [
                "COSTCO MARSDEN PARK",
                "PEARL ENERGY",
            ]
        ):
            return "Petrol"
        elif description.endswith("Electricity"):
            return "Electricity"
        elif description.endswith("Mirrabooka"):
            return "Mirrabooka"
        elif description.startswith("INTEREST PAID") or description.startswith(
            "DEPOSIT SPEND AND SAVE"
        ):
            return "Savings Interest"
        elif description.startswith("DEPOSIT-SALARY"):
            return "Salary Income"
        elif description.startswith("FLICK PEST CONTROL"):
            return "Pest Control"
        elif description.startswith("CW PENRITH PLAZA"):
            return "Medicinal Supplements"
        elif "MEDIBANK" in description:
            return "Health Insurance"
        elif any(
            description.startswith(x) for x in ["WWW.LUXOLIVING.COM.AU", "BABY BUNTING"]
        ):
            return "Furnishing"
        elif "Annual Course" in description:
            return "Faith"
        elif "CMC" in description:
            return "Investment and Shares"
        elif (date == pd.to_datetime("2024-07-21")) and ("QANTAS" in description):
            return "Travel:Flights"
        elif "NZL FRGN AMT" in description:
            if any(x in description for x in ["PARKING", "Carpark"]):
                return "Travel:Parking"
            elif (
                description.startswith("TASMAN OMARAMA")
                or "fuel" in description.lower()
            ):
                return "Travel:Fuel"
            elif description.startswith("BUDGET RENT A CAR"):
                return "Travel:Car Rental"
            elif description.startswith("Intercitygroup") or description.startswith(
                "Onsen Hot Pools"
            ):
                return "Travel:Experiences"
        elif (
            any(
                description.endswith(x)
                for x in [
                    "Vincent Jadraque Rental car NZ",
                    "Jadraque Travel Cruise",
                    "Tour Hobbiton Tour",
                    "Vincent Jadraque Parking and petrol NZ",
                    "PYMT Vacation V",
                    "Vacation Vault       - Vincent Jadraque",
                ]
            )
            or ("Jadraque Accommodation" in description)
            or ((account == joint_ev_id) and date == pd.to_datetime("2024-07-22"))
        ):
            return "Travel:Savings"
        elif description.startswith("QANTAS081HQAH"):
            return "Travel:Accommodation"
        elif "FOREIGN FEE " in description:
            return "Travel:Fees"
        elif description.startswith("DEPOSIT ATO"):
            return "Tax:Refund"
        elif description.startswith("DEBIT CARD PURCHASE ATO PAYMENT"):
            return "Tax:Income"
        elif description.endswith("Groceries Tax"):
            return "Tax:Accounting"
        elif "BPAY DEFT PAYME" in description:
            return "Strata Levy"
        elif description in [
            "OUR LADY OF THE ROSARY ST MARYS AUS",
            "CATHOLIC PARISH OF ST ROOTY HILL AUS",
            "SCHOENSTATT SISTERS OF MULGOA AUS",
        ]:
            return "Parish Donation"
        elif description.endswith("Groceries Water") or (
            date == pd.to_datetime("2024-07-31") and (account == joint_ev_id)
        ):
            return "Water"
        elif "Groceries Supagas" in description:
            return "Supagas"
        elif any(
            description.startswith(x)
            for x in [
                "CRED VOUCHER BUNNINGS",
                "BUNNINGS",
                "PAYPAL *BUNNINGS",
                "PAYPAL *TEMPLWEBSTR",
            ]
        ):
            return "Home Improvement"
        elif description.startswith("PAYMENT BY AUTHORITY") or ("ETOLL" in description):
            return "Tolls"
        elif (
            (description.startswith("WILSON PARKING") and description.endswith("AUS"))
            or (description == "Westmead Hospital Westmead AUS")
            or description.startswith("SYD APRT EPARK")
            or description.startswith("NepeanHospital Kingswood")
        ):
            return "Parking"
        elif description.startswith(
            "PAYPAL *KOGAN.COM 0390685771"
        ) or description.startswith("PAYPAL *KOGAN.COM 4029357733"):
            return "Mobile"
        elif (
            (date == pd.to_datetime("2024-11-24"))
            or description.startswith("SP FILMNOTE NOBLE")
            or description.startswith("PAYPAL *TILE INC")
            or (
                (date == pd.to_datetime("2024-11-19"))
                and description.startswith("Myer Pty")
            )
        ):
            return "Christmas Gifts"
        elif (
            any(
                description.endswith(x)
                for x in [
                    "1962134 Maria Marron",
                    "Gift Bernadette wedding",
                ]
            )
            or any(
                description.startswith(x)
                for x in [
                    "KMART 109",
                    "CRED VOUCHER KMART",
                    "BWS LIQUOR",
                    "RHG PTY LTD",
                ]
            )
            or (
                description.startswith("OFFICEWORKS")
                and (date == pd.to_datetime("2024-09-21"))
            )
            or (
                date == pd.to_datetime("2024-08-06")
                and (account == credit_card_id)
                and (amount == Decimal("-69.99"))
            )
        ):
            return "Gifts"
        elif (date == pd.to_datetime("2024-11-01")) and (account == bob_biller_id):
            return "Faith"
        elif (
            any(
                description.endswith(x)
                for x in [
                    "und Nic",
                    "Fun Nic",
                    "1042831 TFR Westpac Cho",
                ]
            )
            or any(
                x in description
                for x in [
                    "1468452",
                    "1143379",
                    "1228584",
                    "1231821",
                ]
            )
            or (date == pd.to_datetime("2024-07-03") and account == credit_card_id)
        ):
            return "Fun Nicole"
        elif "BPAY PENRITH CI" in description or (
            date == pd.to_datetime("2024-07-10") and (account == joint_ev_id)
        ):
            return "Council Rates"
        elif (
            date == pd.to_datetime("2024-09-09")
            and (account == joint_ev_id)
            and (amount == Decimal("-76.51"))
        ):
            return "Petrol"
        elif description.startswith("DEPOSIT") and description.endswith(
            "Vincent L Jadraque Furnishing"
        ):
            return "Savings:Furnishing"

    df[transfer_account_column] = df.apply(category_rules, axis=1)

    return df.sort_values(
        by=[
            match_col,
            transfer_account_column,
            date_column,
            account_column,
            description_column,
            amount_column,
        ]
    )


def match_transfers(df: pd.DataFrame) -> pd.DataFrame:
    df = df.sort_values(by=[date_column, account_column])
    df = df.reset_index().drop(columns="index")
    # new column for counterparty account
    df[transfer_account_column] = None
    # new column for match id
    df[match_col] = None
    date_tolerance = pd.Timedelta(days=3)
    matched_count = 0
    unmatched_count = 0
    # Match transfer transactions (between westpac accounts)
    for idx, row in df[
        ~df[account_column].str.endswith("X01")
        & df[description_column].str.contains(" TFR")
    ].iterrows():
        # Look for potential matches
        if pd.notna(df.at[idx, match_col]):
            # skip when already matched
            continue
        potential_matches = df[
            ~df[account_column].str.endswith("X01")
            &
            # Only transfer transactions
            df[description_column].str.contains(" TFR")
            &
            # Equal and opposite amounts
            (df[amount_column] == -row[amount_column])
            # Different accounts
            & (df[account_column] != row[account_column])
            # Within tolerance range
            & (df[date_column] >= row[date_column] - date_tolerance)
            & (df[date_column] <= row[date_column] + date_tolerance)
            & df[transfer_account_column].isna()
        ].copy()
        if potential_matches.empty:
            continue

        if "Altitude Qa" in row[description_column]:
            potential_matches = potential_matches[
                potential_matches[account_column] == credit_card_id
            ]
        else:
            potential_matches = potential_matches[
                potential_matches[account_column] != credit_card_id
            ]
        if row[account_column] == credit_card_id:
            potential_matches = potential_matches[
                potential_matches[description_column].str.contains("Altitude Qa")
            ]
        else:
            potential_matches = potential_matches[
                ~potential_matches[description_column].str.contains("Altitude Qa")
            ]
        if potential_matches.shape[0] == 1:
            matched_account = potential_matches.iloc[0][account_column]
            df.at[idx, transfer_account_column] = matched_account
            df.at[potential_matches.index[0], transfer_account_column] = row[
                account_column
            ]
            df.at[idx, match_col] = matched_count
            df.at[potential_matches.index[0], match_col] = matched_count
            matched_count += 1
        else:
            similar_matches = df[
                ~df[account_column].str.endswith("X01")
                &
                # Only transfer transactions
                df[description_column].str.contains(" TFR")
                &
                # Equal amounts
                (df[amount_column] == row[amount_column])
                # Within tolerance range
                & (df[date_column] >= row[date_column] - date_tolerance)
                & (df[date_column] <= row[date_column] + date_tolerance)
                & df[match_col].isna()
            ].copy()

            if similar_matches.shape[0] != potential_matches.shape[0]:
                unmatched_count += 1
                continue

            # if all accounts in similar matches are the same AND all accounts in potential matches are the same
            if (similar_matches[account_column].nunique() == 1) and (
                potential_matches[account_column].nunique() == 1
            ):
                # Match them up and forget trying to figure out which credit card transfer actually matches
                for i, j in zip(potential_matches.index, similar_matches.index):
                    df.at[i, transfer_account_column] = df.at[j, account_column]
                    df.at[j, transfer_account_column] = df.at[i, account_column]
                    df.at[i, match_col] = matched_count
                    df.at[j, match_col] = matched_count
                    matched_count += 1
            # check that there are no credit card transactions then match by transfer receipt
            elif (not (credit_card_id in similar_matches[account_column].unique())) & (
                not (credit_card_id in potential_matches[account_column].unique())
            ):
                tx_col = "transfer_receipt"
                similar_matches[tx_col] = (
                    similar_matches[description_column]
                    .str.split()
                    .str[2]
                    .str[1:]
                    .astype(int)
                )
                potential_matches[tx_col] = (
                    potential_matches[description_column]
                    .str.split()
                    .str[2]
                    .str[1:]
                    .astype(int)
                )
                similar_matches = similar_matches.sort_values(by=[tx_col])
                potential_matches = potential_matches.sort_values(by=[tx_col])
                tx_receipt_matches = (
                    (
                        similar_matches[tx_col].reset_index()
                        - potential_matches[tx_col].reset_index()
                    )[tx_col]
                    .abs()
                    .to_list()
                )
                if all((x in [0, 1]) for x in tx_receipt_matches):
                    for i, j in zip(potential_matches.index, similar_matches.index):
                        df.at[i, transfer_account_column] = df.at[j, account_column]
                        df.at[j, transfer_account_column] = df.at[i, account_column]
                        df.at[i, match_col] = matched_count
                        df.at[j, match_col] = matched_count
                        matched_count += 1
            else:
                unmatched_count += 1

    # match transfers from offset
    for idx, row in df[
        (df[account_column] == offset_account_id)
        & df[description_column].str.startswith("ANYPAY")
        & df[match_col].isna()
    ].iterrows():
        if pd.notna(df.at[idx, match_col]):
            # skip when already matched
            continue
        # Look for potential matches
        potential_matches = df[
            # Equal and opposite amounts
            (df[amount_column] == -row[amount_column])
            # Different accounts
            & (df[account_column] != row[account_column])
            # Within tolerance range
            & (df[date_column] >= row[date_column] - date_tolerance)
            & (df[date_column] <= row[date_column] + date_tolerance)
            & df[match_col].isna()
        ]
        if not potential_matches.empty:
            if potential_matches.shape[0] == 1:
                matched_account = potential_matches.iloc[0][account_column]
                df.at[idx, transfer_account_column] = matched_account
                df.at[potential_matches.index[0], transfer_account_column] = row[
                    account_column
                ]
                df.at[idx, match_col] = matched_count
                df.at[potential_matches.index[0], match_col] = matched_count
                matched_count += 1
            else:
                unmatched_count += 1

    # match transfers between loan and offset
    for idx, row in df[
        (df[account_column] == offset_account_id)
        & df[description_column].str.startswith("STANDING ORDER AUTOPAY")
        & df[match_col].isna()
    ].iterrows():
        if pd.notna(df.at[idx, match_col]):
            # skip when already matched
            continue
        # Look for potential matches
        potential_matches = df[
            df[description_column].str.startswith("STANDING ORDER AUTOPAY")
            &
            # Equal and opposite amounts
            (df[amount_column] == -row[amount_column])
            # Different accounts
            & (df[account_column] != row[account_column])
            # Within tolerance range
            & (df[date_column] >= row[date_column] - date_tolerance)
            & (df[date_column] <= row[date_column] + date_tolerance)
            & df[match_col].isna()
        ]
        if not potential_matches.empty:
            if potential_matches.shape[0] == 1:
                matched_account = potential_matches.iloc[0][account_column]
                df.at[idx, transfer_account_column] = matched_account
                df.at[potential_matches.index[0], transfer_account_column] = row[
                    account_column
                ]
                df.at[idx, match_col] = matched_count
                df.at[potential_matches.index[0], match_col] = matched_count
                matched_count += 1
            else:
                unmatched_count += 1

    # match transfers from westpac accounts to offset
    for idx, row in df[
        (df[account_column].str.startswith("732"))
        & df[description_column].str.startswith("WITHDRAWAL")
        # PYMT Offset Acc
        & df[description_column].str.contains("PYMT Offset Acc")
        & ~df[description_column].str.contains(" TFR")
        & df[match_col].isna()
    ].iterrows():
        if pd.notna(df.at[idx, match_col]):
            # skip when already matched
            continue
        # Look for potential matches
        potential_matches = df[
            (df[account_column] == offset_account_id)
            & df[description_column].str.startswith("DIRECT CREDIT")
            & df[description_column].str.contains(row[description_column][42:])
            &
            # Equal and opposite amounts
            (df[amount_column] == -row[amount_column])
            # Different accounts
            & (df[account_column] != row[account_column])
            # Within tolerance range
            & (df[date_column] >= row[date_column] - date_tolerance)
            & (df[date_column] <= row[date_column] + date_tolerance)
            & df[match_col].isna()
        ]
        similar_matches = df[
            (df[account_column] != offset_account_id)
            & df[description_column].str.contains(row[description_column][42:])
            &
            # Equal amounts
            (df[amount_column] == row[amount_column])
            # Within tolerance range
            & (df[date_column] >= row[date_column] - date_tolerance)
            & (df[date_column] <= row[date_column] + date_tolerance)
            & df[match_col].isna()
        ].copy()
        if not potential_matches.empty:
            if potential_matches.shape[0] == 1:
                potential_tranfer_account = potential_matches.iloc[0][
                    transfer_account_column
                ]
                if (not pd.isna(potential_tranfer_account)) and (
                    potential_tranfer_account != row[account_column]
                ):
                    print(
                        f"MISMATCH! expected row: {row[account_column]} but given account: {potential_tranfer_account}"
                    )
                    continue
                matched_account = potential_matches.iloc[0][account_column]
                df.at[idx, transfer_account_column] = matched_account
                df.at[potential_matches.index[0], transfer_account_column] = row[
                    account_column
                ]
                df.at[idx, match_col] = matched_count
                df.at[potential_matches.index[0], match_col] = matched_count
                matched_count += 1
            else:
                if similar_matches.shape[0] != potential_matches.shape[0]:
                    unmatched_count += 1
                    continue
                # if all accounts in similar matches are the same AND all accounts in potential matches are the same
                if (similar_matches[account_column].nunique() == 1) and (
                    potential_matches[account_column].nunique() == 1
                ):
                    # Match them up and forget trying to figure out which account transfer actually matches
                    for i, j in zip(potential_matches.index, similar_matches.index):
                        df.at[i, transfer_account_column] = df.at[j, account_column]
                        df.at[j, transfer_account_column] = df.at[i, account_column]
                        df.at[i, match_col] = matched_count
                        df.at[j, match_col] = matched_count
                        matched_count += 1
    print(f"matched_count: {matched_count}")
    print(f"unmatched_count: {unmatched_count}")
    print(f"count transfer: {df[transfer_account_column].count()}")
    df = df.sort_values(by=[match_col, date_column])
    return df


def standardise_format(f: str) -> pd.DataFrame:
    if loan_account_id in f:
        df = clean_loan_account(f)
    elif offset_account_id in f:
        df = clean_offset_account(f)
    elif "Data_export" in f:
        df = clean_westpac_accounts(f)
    else:
        raise ValueError(f"Unrecognised filename: {f}")

    return df


def load_data(dir_files: str) -> pd.DataFrame:
    # Dictionary to store the latest file for each prefix
    latest_files = {}

    # Regular expressions for different formats
    # YYYYMMDD
    pattern_ab = re.compile(
        r"^("
        + re.escape(loan_account_id)
        + r"|"
        + re.escape(offset_account_id)
        + r")_(\d{8})"
    )
    # DDMMYYYY
    pattern_c = re.compile(r"^(Data_export)_(\d{8})")

    for file in os.listdir(dir_files):
        match_ab = pattern_ab.match(file)
        match_c = pattern_c.match(file)

        if match_ab:
            prefix, date_str = match_ab.groups()
            date_obj = datetime.strptime(date_str, "%Y%m%d")  # Convert YYYYMMDD

        elif match_c:
            prefix, date_str = match_c.groups()
            date_obj = datetime.strptime(date_str, "%d%m%Y")  # Convert DDMMYYYY

        else:
            # Skip files that don't match
            continue

        # Store the most recent file
        if prefix not in latest_files or date_obj > latest_files[prefix][1]:
            latest_files[prefix] = (file, date_obj)

    # Extract only filenames
    files = sorted(
        [os.path.join(dir_files, file_info[0]) for file_info in latest_files.values()]
    )

    df = pd.DataFrame()
    for f in files:
        df = pd.concat([x for x in [standardise_format(f), df] if not x.empty])
    return df


def clean_westpac_accounts(
    filename: str,
) -> pd.DataFrame:
    """Clean westpac account transaction csv

    Args:
        filename (str): name of file

    Returns:
        pd.DataFrame: cleaned and standardised dataframe
    """
    date_format = "%d/%m/%Y"
    col_types = {
        x: str
        for x in [
            "Bank Account",
            "Narrative",
            "Debit Amount",
            "Credit Amount",
            "Balance",
            "Categories",
            "Serial",
        ]
    }
    df = pd.read_csv(
        filename,
        date_format=date_format,
        parse_dates=[date_column],
        dtype=col_types,
    )
    df = df.rename(
        columns={
            "Bank Account": account_column,
            "Narrative": description_column,
        }
    )
    # clean amounts column
    df[amount_column] = df["Credit Amount"].apply(Decimal).fillna(0) - df[
        "Debit Amount"
    ].apply(Decimal).fillna(0)
    df = df.drop(columns=["Debit Amount", "Credit Amount"])
    return df


def clean_offset_account(filename: str) -> pd.DataFrame:
    """Clean the offset account transaction csv

    Args:
        filename (str): name of file

    Returns:
        pd.DataFrame: cleaned and standardised dataframe
    """
    df = _clean_mortgage_account(filename)

    return df[column_order_std]


def clean_loan_account(filename: str) -> pd.DataFrame:
    """Clean the loan account transaction csv

    Args:
        filename (str): name of file

    Returns:
        pd.DataFrame: cleaned and standardised dataframe
    """
    df = _clean_mortgage_account(filename)

    return df[column_order_std]


def _clean_mortgage_account(filename: str) -> pd.DataFrame:
    """Clean mortgage account transaction csv without corresponding account data

    Args:
        filename (str): name of file

    Returns:
        pd.DataFrame: cleaned dataframe without corresponding account data
    """
    date_format = "%d/%m/%Y"
    df = pd.read_csv(filename, date_format=date_format, parse_dates=[date_column])
    # clean amounts column
    df[amount_column] = (
        df["Debit/Credit"].str.replace("$", "").str.replace(",", "").apply(Decimal)
    )
    # drop Debit/Credit column
    df = df.drop(columns="Debit/Credit")

    # specify account
    df[account_column] = filename.split("/")[-1].split("_")[0]

    return df
