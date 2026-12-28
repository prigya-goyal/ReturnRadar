"""Runs a SQL file on returns.db and prints the result.

Example:  python run_sql.py sql/01_overall.sql
The database is opened read-only, so a query can never change the data.
"""
import sqlite3
import sys
from pathlib import Path

import pandas as pd

DATABASE = Path(__file__).parent / "returns.db"

if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage: python run_sql.py sql/01_overall.sql")
    if not DATABASE.exists():
        sys.exit("returns.db is missing. Run build_database.py first.")
    query = Path(sys.argv[1]).read_text(encoding="utf-8-sig")
    if not any(line.strip() and not line.strip().startswith("--") for line in query.splitlines()):
        sys.exit("This file has no query yet. Write it below the comments and save the file.")
    connection = sqlite3.connect(f"{DATABASE.resolve().as_uri()}?mode=ro", uri=True)
    try:
        result = pd.read_sql_query(query, connection)
        print(result.to_string(index=False, max_rows=50))
    except pd.errors.DatabaseError as error:
        sys.exit(f"That did not work: {error}")
