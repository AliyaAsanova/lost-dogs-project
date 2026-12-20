"""Step 3 - Store: load the clean CSV files into a SQLite database (data/shelter.db)."""
import sqlite3
from pathlib import Path

import pandas as pd

CLEAN = Path("data/clean")
DB = Path("data/shelter.db")


def main():
    con = sqlite3.connect(DB)
    con.execute("PRAGMA foreign_keys = ON")
    con.executescript(Path("sql/schema.sql").read_text())   # create empty tables

    # Order matters: animals first, then intakes (uses animals), then outcomes (uses intakes).
    for table in ["animals", "intakes", "outcomes"]:
        df = pd.read_csv(CLEAN / f"{table}.csv")
        df.to_sql(table, con, if_exists="append", index=False)
        n = con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        print(f"{table:16s} {n:>8,} rows")

    # Integrity checks: every foreign key must point to an existing row.
    broken = con.execute("PRAGMA foreign_key_check").fetchall()
    print("foreign key problems:", len(broken))
    con.commit()
    con.close()
    print(f"database ready: {DB} ({DB.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
