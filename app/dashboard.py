"""Step 7 - Show: Streamlit dashboard.

Run from the project root:  streamlit run app/dashboard.py
The dashboard reads the SQLite database (data/shelter.db) and the saved model (models/).
"""
import json
import sqlite3
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "shelter.db"
MODELS = ROOT / "models"
FIG = ROOT / "figures"

st.set_page_config(page_title="Will this lost dog go home?", page_icon="🐕", layout="wide")

if not DB.exists() or not (MODELS / "return_model.joblib").exists():
    st.error("Database or model not found. Run `python run_all.py` first (see README).")
    st.stop()


@st.cache_data
def sql(query: str, params: tuple = ()) -> pd.DataFrame:
    """Run a SQL query against the database and return a table."""
    con = sqlite3.connect(DB)
    try:
        return pd.read_sql_query(query, con, params=params)
    finally:
        con.close()


@st.cache_resource
def load_model():
    return joblib.load(MODELS / "return_model.joblib")


STRAY_DOGS = """
    FROM intakes i
    JOIN animals a  ON a.animal_id = i.animal_id
    JOIN outcomes o ON o.intake_id = i.intake_id
    WHERE a.animal_type = 'dog' AND i.intake_type = 'stray'
"""

bundle = load_model()
summary = json.loads((MODELS / "summary.json").read_text())
metrics = pd.read_csv(MODELS / "metrics.csv")
THRESHOLD = bundle["threshold"]
OPTIONS = bundle["options"]

st.title("🐕 Will this lost dog go home?")
st.caption("Long Beach Animal Shelter (California), 2017-2024 · predicting which stray dogs "
           "will be returned to their owners")

tab_over, tab_map, tab_calc, tab_check, tab_model = st.tabs(
    ["Overview", "Map of stray dogs", "Calculator for a new dog", "Check on 2023-2024", "Model quality"])

# ------------------------------------------------------------------ Overview
with tab_over:
    k = sql("""SELECT COUNT(*) AS stays, COUNT(DISTINCT i.animal_id) AS animals
               FROM intakes i""").iloc[0]
    d = sql(f"""SELECT COUNT(*) AS dogs, AVG(o.outcome_type = 'return to owner') AS returned,
                       AVG(CASE WHEN o.outcome_type = 'return to owner' THEN o.days_in_shelter END) AS days_ret,
                       AVG(CASE WHEN o.outcome_type = 'adoption' THEN o.days_in_shelter END) AS days_adopt
                {STRAY_DOGS}""").iloc[0]
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Stays in the shelter", f"{int(k['stays']):,}", f"{int(k['animals']):,} different animals",
              delta_color="off")
    c2.metric("Stray dogs", f"{int(d['dogs']):,}")
    c3.metric("Stray dogs returned to owner", f"{d['returned'] * 100:.1f}%")
    c4.metric("Days in shelter: returned vs adopted", f"{d['days_ret']:.0f} vs {d['days_adopt']:.0f}")

    st.info("**Main finding:** about 3 of 10 stray dogs go back to their owner, usually within 2-3 days. "
            "Older dogs and dogs that have been in the shelter before go home far more often than puppies.")

    left, right = st.columns(2)
    with left:
        st.subheader("Animals arriving per year")
        per_year = sql("""SELECT SUBSTR(i.intake_date, 1, 4) AS year,
                                 SUM(a.animal_type = 'cat') AS cats, SUM(a.animal_type = 'dog') AS dogs,
                                 SUM(a.animal_type NOT IN ('cat', 'dog')) AS other
                          FROM intakes i JOIN animals a ON a.animal_id = i.animal_id
                          GROUP BY year ORDER BY year""")
        st.bar_chart(per_year, x="year", y=["cats", "dogs", "other"], y_label="intakes")
    with right:
        st.subheader("Stray dogs returned to owner, by age")
        by_age = sql(f"""SELECT MIN(CAST(i.age_years AS INTEGER), 14) AS age,
                                100.0 * AVG(o.outcome_type = 'return to owner') AS returned_pct
                         {STRAY_DOGS} AND i.age_years IS NOT NULL
                         GROUP BY age ORDER BY age""")
        st.bar_chart(by_age, x="age", y="returned_pct", x_label="age at intake, years (14 = 14 or older)",
                     y_label="% returned to owner")

    st.subheader("What happens to each kind of animal")
    species = sql("""SELECT a.animal_type AS animal, COUNT(*) AS stays,
                            ROUND(100.0 * SUM(o.outcome_type = 'return to owner') / COUNT(*), 1) AS returned_pct,
                            ROUND(100.0 * SUM(o.outcome_type = 'adoption') / COUNT(*), 1) AS adopted_pct,
                            ROUND(100.0 * SUM(o.outcome_type = 'euthanasia') / COUNT(*), 1) AS euthanasia_pct,
                            ROUND(AVG(o.days_in_shelter), 1) AS avg_days
                     FROM intakes i JOIN animals a ON a.animal_id = i.animal_id
                     LEFT JOIN outcomes o ON o.intake_id = i.intake_id
                     GROUP BY a.animal_type ORDER BY stays DESC""")
    st.dataframe(species, hide_index=True)

# ------------------------------------------------------------------ Map
with tab_map:
    c1, c2 = st.columns([1, 2])
    years = c1.slider("Years", 2017, 2024, (2023, 2024))
    show = c2.radio("Show", ["all stray dogs", "returned to owner", "not returned"], horizontal=True)
    pts = sql(f"""SELECT i.latitude, i.longitude, (o.outcome_type = 'return to owner') AS returned
                  {STRAY_DOGS} AND i.latitude IS NOT NULL
                  AND CAST(SUBSTR(i.intake_date, 1, 4) AS INTEGER) BETWEEN ? AND ?""", years)
    if show == "returned to owner":
        pts = pts[pts["returned"] == 1]
    elif show == "not returned":
        pts = pts[pts["returned"] == 0]
    pts = pts.assign(color=np.where(pts["returned"] == 1, "#e07a1f", "#2a6f97"))
    if pts.empty:
        st.warning("No dogs for this selection.")
    else:
        c1, c2 = st.columns(2)
        c1.metric("Dogs on the map", f"{len(pts):,}")
        c2.metric("Returned to owner", f"{pts['returned'].mean() * 100:.1f}%")
        st.map(pts, latitude="latitude", longitude="longitude", color="color", size=40)
        st.caption("Each point is the place where a stray dog was found. Orange = went back to the owner, "
                   "blue = did not.")

# ------------------------------------------------------------------ Calculator
with tab_calc:
    st.markdown("**Use case:** a dog has just arrived. The shelter wants to know how likely an owner is to "
                "come for it: if the chance is high, hold the dog and search for the owner; if it is low, "
                "start preparing the dog for adoption earlier.")
    centers = sql(f"""SELECT i.jurisdiction, AVG(i.latitude) AS lat, AVG(i.longitude) AS lon
                      {STRAY_DOGS} AND i.latitude IS NOT NULL GROUP BY i.jurisdiction""").set_index("jurisdiction")
    c1, c2, c3 = st.columns(3)
    age_known = c1.checkbox("Age is known", value=True)
    w_age = c1.slider("Age (years)", 0.0, 18.0, 3.0, step=0.5, disabled=not age_known)
    w_prev = c1.slider("Times in this shelter before", 0, 5, 0)

    def pick(col, label, default):
        opts = OPTIONS[col]
        return st.selectbox(label, opts, index=opts.index(default) if default in opts else 0, key=col)

    with c2:
        w_cond = pick("intake_condition", "Condition at intake", "normal")
        w_sub = pick("intake_subtype", "How it arrived (field = picked up outside, otc = brought in)", "field")
        w_sex = pick("sex", "Sex", "male")
    with c3:
        w_color = pick("primary_color", "Main colour", "black")
        w_jur = pick("jurisdiction", "City", "Long Beach")
        w_month = st.slider("Month", 1, 12, 6)
    lat = centers["lat"].get(w_jur, centers["lat"].mean())
    lon = centers["lon"].get(w_jur, centers["lon"].mean())
    row = pd.DataFrame([{"age_years": w_age if age_known else np.nan, "previous_visits": w_prev,
                         "latitude": lat, "longitude": lon, "month": w_month, "weekday": 2,
                         "sex": w_sex, "intake_condition": w_cond, "intake_subtype": w_sub,
                         "primary_color": w_color, "jurisdiction": w_jur}])[bundle["features"]]
    prob = float(bundle["model"].predict_proba(row)[0, 1])
    c1, c2 = st.columns([1, 2])
    c1.metric("Chance to be returned to the owner", f"{prob * 100:.0f}%",
              f"{(prob - summary['returned_share']) * 100:+.0f} pts vs average stray dog")
    verdict = "an owner will probably come" if prob >= THRESHOLD else "an owner will probably not come"
    c2.info(f"Model decision: **{verdict}** (decision threshold {THRESHOLD * 100:.0f}%). "
            "The location used is the centre of the chosen city.")
    st.progress(min(prob, 1.0))

# ------------------------------------------------------------------ Check on test years
with tab_check:
    st.markdown("Dogs that arrived in **2023-2024**. The model was trained only on 2017-2021, so these "
                "dogs are new to it. The list is sorted by the model's score; the last column shows what "
                "really happened.")
    scores = pd.read_csv(MODELS / "test_scores.csv")
    info = sql(f"""SELECT i.intake_id, a.animal_name AS name, i.intake_date, ROUND(i.age_years, 1) AS age,
                          i.intake_condition AS condition, i.previous_visits, o.outcome_type AS outcome
                   {STRAY_DOGS}""")
    view = scores.merge(info, on="intake_id").sort_values("prob_returned", ascending=False)
    top_n = st.slider("How many dogs to show", 20, 500, 100, step=20)
    order = st.radio("Which end of the list", ["highest chance", "lowest chance"], horizontal=True)
    part = (view.head(top_n) if order == "highest chance" else view.tail(top_n).iloc[::-1]).copy()
    part["returned?"] = np.where(part["outcome"] == "return to owner", "✅ yes", "— no")
    part["chance, %"] = (part["prob_returned"] * 100).round(0)
    c1, c2 = st.columns(2)
    c1.metric("Really returned, among the dogs shown", f"{(part['outcome'] == 'return to owner').mean() * 100:.0f}%")
    c2.metric("Really returned, among all 2023-2024 stray dogs", f"{summary['test_returned_share'] * 100:.0f}%")
    st.dataframe(part[["name", "intake_date", "age", "condition", "previous_visits", "chance, %",
                       "outcome", "returned?"]], hide_index=True,
                 column_config={"chance, %": st.column_config.ProgressColumn(
                     "chance, %", min_value=0, max_value=100, format="%.0f")})

# ------------------------------------------------------------------ Model quality
with tab_model:
    st.subheader(f"Baselines vs models (test years 2023-2024, {summary['n_test']:,} dogs)")
    st.dataframe(metrics.rename(columns={"model": "Model", "accuracy": "Accuracy", "precision": "Precision",
                                         "recall": "Recall", "f1": "F1", "roc_auc": "ROC-AUC",
                                         "pr_auc": "PR-AUC"}), hide_index=True)
    st.markdown(
        f"""
- **Why not accuracy?** "No dog is returned" already gets {metrics['accuracy'].iloc[0] * 100:.0f}% accuracy
  and finds nobody. F1 and ROC-AUC show the real difference.
- **Result:** the models beat the simple rule (F1 **{metrics['f1'].iloc[3]:.2f}** / **{metrics['f1'].iloc[2]:.2f}**
  against **{metrics['f1'].iloc[1]:.2f}**; ROC-AUC **{metrics['roc_auc'].iloc[3]:.2f}** against
  **{metrics['roc_auc'].iloc[1]:.2f}**). The gain is real but modest.
- **In practice:** of the 200 dogs with the highest score, **{summary['top200'] * 100:.0f}%** really went home
  (all test dogs: {summary['test_returned_share'] * 100:.0f}%).
- **A trap we avoided:** adding "the dog has a real name" lifts ROC-AUC to **{summary['leak_auc']:.2f}**, but
  the name is often learned from the owner, so this would be cheating (data leakage).
""")
    c1, c2 = st.columns(2)
    for col, name in [(c1, "09_roc_curves.png"), (c2, "10_feature_importance.png")]:
        if (FIG / name).exists():
            col.image(str(FIG / name))
    st.subheader("Confusion matrix of the final model (test years)")
    st.dataframe(pd.DataFrame(np.array(summary["confusion_matrix"]),
                              index=["really not returned", "really returned"],
                              columns=["predicted: not returned", "predicted: returned"]))
    st.caption("Limits: one shelter in one city; the share of returned dogs fell from 35% (2017-2021) to "
               "24% (2023-2024), so the model is trained on a slightly different world; the model does not "
               "know about microchips or collars, which are probably the strongest signals.")
