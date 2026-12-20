"""Runs the whole pipeline in order: download -> clean -> database -> SQL -> charts -> mining."""
import subprocess
import sys

STEPS = ["src/01_download.py", "src/02_clean.py", "src/03_build_db.py", "src/04_sql_queries.py",
         "src/05_eda.py", "src/make_schema_picture.py", "src/06_mining.py"]

for step in STEPS:
    print(f"\n{'=' * 70}\n>>> {step}\n{'=' * 70}")
    subprocess.run([sys.executable, step], check=True)
print("\nAll steps finished. Start the dashboard with:  streamlit run app/dashboard.py")
