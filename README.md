# Will this lost dog go home?

Final project for *Introduction to Data Mining and Storage*.

We take the open data of the **Long Beach Animal Shelter** (California, 2017-2024, about 29,800
shelter stays), clean it, store it in a SQLite database, explore it, and train a model that predicts
**whether a stray dog will be returned to its owner**. A Streamlit dashboard shows the results.

**Why it is useful:** a dog whose owner will probably come only needs a safe place for 2-3 days. A
dog whose owner will probably not come should be prepared for adoption as early as possible (adopted
dogs wait 36 days on average). Knowing the chance on day one helps the shelter plan.

**Main result (test years 2023-2024, 2,134 dogs; the models never saw these years):**

| Model | F1 | ROC-AUC |
|---|---|---|
| Baseline 1: "no dog is returned" | 0.00 | – |
| Baseline 2: rule "4 years or older, or was here before" | 0.46 | 0.64 |
| Logistic regression | 0.51 | 0.75 |
| **Gradient boosted trees (final model)** | **0.50** | **0.74** |

Of the 200 dogs with the highest model score, 68% really went home (all test dogs: 24.5%). The gain
over the simple rule is real but modest; see the limitations in `docs/report.md`.

## How to run

Python 3.10 or newer is needed.

```bash
# 1. install the libraries
pip install -r requirements.txt

# 2. run the whole pipeline (under 1 minute)
python run_all.py

# 3. open the dashboard
streamlit run app/dashboard.py
```

`run_all.py` runs the steps below in order. Each step can also be run alone from the project root,
for example `python src/02_clean.py`.

| Step | File | What it does | Output |
|---|---|---|---|
| 1 | `src/01_download.py` | downloads the raw CSV (skipped if it is already there) | `data/raw/` |
| 2 | `src/02_clean.py` | cleaning with pandas, split into 3 tables | `data/clean/*.csv` |
| 3 | `src/03_build_db.py` | creates the SQLite database from `sql/schema.sql` | `data/shelter.db` |
| 4 | `src/04_sql_queries.py` | runs the 8 queries from `sql/queries.sql` | `docs/sql_results.txt` |
| 5 | `src/05_eda.py` | exploration charts | `figures/01`–`08` |
| – | `src/make_schema_picture.py` | draws the database design | `docs/schema.png` |
| 6 | `src/06_mining.py` | baselines, models, metrics, leakage check | `models/`, `figures/09`–`11` |
| 7 | `app/dashboard.py` | Streamlit dashboard | – |

## Data

- **Source:** City of Long Beach open data, "Animal Shelter Intakes and Outcomes"
  (https://data.longbeach.gov/explore/dataset/animal-shelter-intakes-and-outcomes/). We use the CSV
  copy from the TidyTuesday project, week 2025-03-04
  (https://github.com/rfordatascience/tidytuesday/tree/main/data/2025/2025-03-04).
- **Size:** 29,787 rows, 22 columns. One row is one stay of one animal in the shelter.
- **Columns:** animal id, name, type, colours, sex, date of birth, intake date / type / condition,
  address and coordinates where the animal was found, outcome date / type.

## Database

![schema](docs/schema.png)

Three tables. `animals` describes the animal, `intakes` has one row for every arrival (a dog can be
brought in many times), `outcomes` says how each stay ended. We chose SQLite because it is a single
file, needs no server, and is more than fast enough for 30,000 rows.

## Folder structure

```
app/dashboard.py        Streamlit dashboard
data/raw/               raw CSV file
data/clean/             clean CSV files (made by step 2)
data/shelter.db         SQLite database (made by step 3)
docs/                   report, AI log, schema picture, SQL results
figures/                charts
models/                 saved model, metrics, scores of the test dogs
sql/schema.sql          CREATE TABLE statements
sql/queries.sql         8 analysis queries
src/                    pipeline scripts
run_all.py              runs everything
```

## More

- Report: `docs/report.md`
- AI log: `docs/AI_LOG.md`
