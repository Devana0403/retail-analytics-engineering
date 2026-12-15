import argparse
import os
from pathlib import Path

import pandas as pd
import snowflake.connector
from snowflake.connector.pandas_tools import write_pandas
from dotenv import load_dotenv

TABLES = ["customers", "products", "stores", "orders", "order_items", "inventory"]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input-dir", required=True)
    args = parser.parse_args()

    conn = snowflake.connector.connect(
        account=os.environ["SNOWFLAKE_ACCOUNT"],
        user=os.environ["SNOWFLAKE_USER"],
        password=os.environ["SNOWFLAKE_LOADER_PASSWORD"],
        role=os.environ.get("SNOWFLAKE_LOADER_ROLE", "LOADER"),
        warehouse=os.environ["SNOWFLAKE_WAREHOUSE"],
        database=os.environ["SNOWFLAKE_DATABASE"],
        schema="RAW",
    )
    try:
        for table in TABLES:
            df = pd.read_csv(Path(args.input_dir) / f"{table}.csv", dtype=str)
            df.columns = [c.upper() for c in df.columns]
            ok, _, nrows, _ = write_pandas(
                conn,
                df,
                table.upper(),
                auto_create_table=True,
                overwrite=True,
            )

            expected_rows = len(df)

            if not ok or nrows != expected_rows:
                raise RuntimeError(
                    f"Failed to load {table}: "
                    f"expected {expected_rows:,} rows, "
                    f"loaded {nrows:,} rows, success={ok}"
                )

            print(f"{table}: successfully loaded {nrows:,} rows")
    finally:
        conn.close()


if __name__ == "__main__":
    load_dotenv()
    main()