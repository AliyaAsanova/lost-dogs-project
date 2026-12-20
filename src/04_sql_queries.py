"""Step 4 - Query: run every query from sql/queries.sql and print the result tables."""
import re
import sqlite3
from pathlib import Path

import pandas as pd

DB = Path("data/shelter.db")


def load_queries(path="sql/queries.sql"):
    """Split the file into (name, sql) pairs using the '-- name:' comment lines."""
    text = Path(path).read_text()
    parts = re.split(r"^-- name:\s*(.+)$", text, flags=re.MULTILINE)
    return [(parts[i].strip(), parts[i + 1].strip()) for i in range(1, len(parts), 2)]


def main():
    con = sqlite3.connect(DB)
    out = []
    for name, sql in load_queries():
        df = pd.read_sql_query(sql, con)
        block = f"\n=== {name} ===\n{df.to_string(index=False)}"
        print(block)
        out.append(block)
    con.close()
    Path("docs").mkdir(exist_ok=True)
    Path("docs/sql_results.txt").write_text("\n".join(out) + "\n")
    print("\nsaved: docs/sql_results.txt")


if __name__ == "__main__":
    main()
