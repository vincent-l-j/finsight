import csv
from datetime import datetime

input_file = "statement.csv"
output_file = "clean_statement.csv"
col_date = 0
col_start = -2

with open(output_file, "w", newline="") as out_csv_file:
    writer = csv.writer(out_csv_file)

    with open(input_file, newline="") as in_csv_file:
        csv_reader = csv.reader(in_csv_file, delimiter=",")
        headers = next(csv_reader)
        # writer.writerow(headers)
        writer.writerows(
            [datetime.strptime(row[col_date], "%d/%m/%Y").strftime("%Y-%m-%d")]
            + row[col_date + 1 : col_start]
            + [
                (
                    ""
                    if row[col] == ""
                    else float(row[col].replace("$", "").replace(",", ""))
                )
                for col in range(col_start, 0)
            ]
            for row in csv_reader
        )
