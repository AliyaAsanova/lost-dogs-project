"""Step 2 - Clean the raw shelter data with pandas and split it into three tables.

Input : data/raw/longbeach.csv  (one row = one stay of one animal in the shelter)
Output: data/clean/animals.csv, data/clean/intakes.csv, data/clean/outcomes.csv
Every cleaning decision is printed, so the numbers can be quoted in the report.
"""
from pathlib import Path

import pandas as pd

RAW = Path("data/raw/longbeach.csv")
CLEAN = Path("data/clean")

# Area served by the shelter (Long Beach and neighbour cities). Points outside are wrong.
LAT_MIN, LAT_MAX = 33.60, 34.00
LON_MIN, LON_MAX = -118.40, -117.90

TYPO_FIXES = {
    "ill moderatete": "ill moderate",
    "euthenasia required": "euthanasia required",
}


def tidy_text(s: pd.Series) -> pd.Series:
    """Lower case, no spaces at the ends, single spaces inside ('injured  severe' -> 'injured severe')."""
    return s.astype("string").str.strip().str.lower().str.replace(r"\s+", " ", regex=True)


def main():
    CLEAN.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(RAW, parse_dates=["dob", "intake_date", "outcome_date"])
    print(f"raw rows: {len(df):,}, columns: {df.shape[1]}")

    # 1. Columns we do not need.
    #    reason_for_intake is 93% empty; geopoint repeats latitude/longitude;
    #    outcome_is_dead is the opposite of was_outcome_alive.
    df = df.drop(columns=["reason_for_intake", "geopoint", "outcome_is_dead"])

    # 2. Text columns: one spelling for one value.
    for col in ["animal_type", "primary_color", "secondary_color", "sex", "intake_condition",
                "intake_type", "intake_subtype", "outcome_type", "outcome_subtype"]:
        df[col] = tidy_text(df[col]).replace(TYPO_FIXES)
    df["jurisdiction"] = df["jurisdiction"].astype("string").str.strip()

    # 3. Rows that the shelter itself marked as duplicates.
    marked = (df["outcome_type"] == "duplicate").fillna(False)   # fillna: keep rows with no outcome
    print(f"rows with outcome 'duplicate' removed: {marked.sum()}")
    df = df[~marked]

    # 4. The same animal entered twice on the same day: keep the row with the latest outcome.
    df = df.sort_values(["animal_id", "intake_date", "outcome_date"])
    same_day = df.duplicated(["animal_id", "intake_date"], keep="last")
    print(f"second records of the same animal on the same day removed: {same_day.sum()}")
    df = df[~same_day]

    # 5. Names. A star in front ('*charlien') means the SHELTER invented the name.
    name = df["animal_name"].astype("string").str.strip()
    df["named_by_shelter"] = name.str.startswith("*").fillna(False).astype(int)
    df["animal_name"] = name.str.lstrip("*").str.strip().str.title()
    print(f"animals without a name: {df['animal_name'].isna().sum():,}; "
          f"named by the shelter: {df['named_by_shelter'].sum():,}")

    # 6. Address: remove stray characters typed by mistake at the start ('[2600 BLK...', '`600 BLK...').
    df["crossing"] = (df["crossing"].astype("string").str.replace(r"^[^0-9A-Za-z]+", "", regex=True)
                      .str.replace(r"\s+", " ", regex=True).str.strip())

    # 7. Impossible dates.
    born_later = df["dob"] > df["intake_date"]
    print(f"date of birth after the intake date -> set to missing: {born_later.sum()}")
    df.loc[born_later, "dob"] = pd.NaT
    too_old = (df["intake_date"] - df["dob"]).dt.days > 30 * 365
    print(f"age above 30 years -> date of birth set to missing: {too_old.sum()}")
    df.loc[too_old, "dob"] = pd.NaT
    out_before_in = df["outcome_date"] < df["intake_date"]
    print(f"outcome before intake (rows removed): {out_before_in.sum()}")
    df = df[~out_before_in]

    # 8. Coordinates far away from the shelter's area (for example New York) are wrong.
    outside = ~(df["latitude"].between(LAT_MIN, LAT_MAX) & df["longitude"].between(LON_MIN, LON_MAX))
    print(f"coordinates outside the service area -> set to missing: {outside.sum()}")
    df.loc[outside, ["latitude", "longitude"]] = None

    # 9. Sex column mixes two facts: sex and whether the animal is sterilised. Split them.
    df["sex_at_intake"] = df["sex"]
    df["sex"] = df["sex"].map({"male": "male", "neutered": "male", "female": "female",
                               "spayed": "female", "unknown": "unknown"})

    # 10. New columns that are easy to compute now.
    df = df.sort_values(["intake_date", "animal_id"]).reset_index(drop=True)
    df["intake_id"] = df.index + 1
    df["age_years"] = ((df["intake_date"] - df["dob"]).dt.days / 365.25).round(2)
    df["previous_visits"] = df.groupby("animal_id").cumcount()      # 0 = first time in the shelter
    df["days_in_shelter"] = (df["outcome_date"] - df["intake_date"]).dt.days

    # ---- Table 1: animals (one row per animal; facts that describe the animal itself) ----
    animals = (df.sort_values("intake_date").groupby("animal_id", as_index=False).last()
               [["animal_id", "animal_name", "named_by_shelter", "animal_type", "primary_color",
                 "secondary_color", "sex", "dob"]])

    # ---- Table 2: intakes (one row per arrival at the shelter) ----
    intakes = df[["intake_id", "animal_id", "intake_date", "intake_type", "intake_subtype",
                  "intake_condition", "sex_at_intake", "age_years", "previous_visits",
                  "jurisdiction", "crossing", "latitude", "longitude"]]

    # ---- Table 3: outcomes (how the stay ended; empty for animals still in the shelter) ----
    has_outcome = df["outcome_type"].notna()
    print(f"stays without an outcome yet (no row in outcomes): {(~has_outcome).sum()}")
    outcomes = df.loc[has_outcome, ["intake_id", "outcome_date", "outcome_type", "outcome_subtype",
                                    "was_outcome_alive", "days_in_shelter"]].copy()
    outcomes["was_outcome_alive"] = outcomes["was_outcome_alive"].astype(int)

    animals.to_csv(CLEAN / "animals.csv", index=False, date_format="%Y-%m-%d")
    intakes.to_csv(CLEAN / "intakes.csv", index=False, date_format="%Y-%m-%d")
    outcomes.to_csv(CLEAN / "outcomes.csv", index=False, date_format="%Y-%m-%d")

    print("\nSaved:")
    for name_, t in [("animals", animals), ("intakes", intakes), ("outcomes", outcomes)]:
        print(f"  {name_ + '.csv':14s} {len(t):>7,} rows")
    print("\nMissing values in intakes (share):")
    print(intakes.isna().mean().round(3).to_string())


if __name__ == "__main__":
    main()
