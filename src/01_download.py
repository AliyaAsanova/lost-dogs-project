"""Step 1 - Collect: download the raw data of the Long Beach Animal Shelter (2017-2024).

Original source: City of Long Beach open data portal,
https://data.longbeach.gov/explore/dataset/animal-shelter-intakes-and-outcomes/
We use the CSV copy published by the TidyTuesday project (week 2025-03-04).
Run from the project root:  python src/01_download.py
"""
from pathlib import Path
from urllib.request import urlretrieve

URL = "https://raw.githubusercontent.com/rfordatascience/tidytuesday/main/data/2025/2025-03-04/longbeach.csv"
TARGET = Path("data/raw/longbeach.csv")


def main():
    TARGET.parent.mkdir(parents=True, exist_ok=True)
    if TARGET.exists():
        print(f"already here: {TARGET}")
        return
    print("downloading ...")
    urlretrieve(URL, TARGET)
    print(f"saved: {TARGET} ({TARGET.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
