"""Step 6 - Mine: will a stray dog be returned to its owner?

Task     : binary classification on stray dogs. Target = 1 if the stay ended with
           "return to owner", 0 for any other outcome (adoption, rescue, transfer ...).
Features : only what the shelter knows on the day the dog arrives.
Left out : the dog's name and "neutered/spayed" - they can be filled in AFTER the owner
           appears or the dog is prepared for adoption, so they would leak the answer.
Split    : by time. Train = 2017-2021, validation = 2022, test = 2023-2024 (the future).
Baselines: (1) "no dog is returned" (majority class),
           (2) rule without machine learning: "4 years or older, or was here before -> returned".
Models   : logistic regression and gradient boosted trees.
"""
import json
import sqlite3
from pathlib import Path

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.impute import SimpleImputer
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, average_precision_score, confusion_matrix, f1_score,
                             precision_recall_curve, precision_score, recall_score, roc_auc_score,
                             roc_curve)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, OrdinalEncoder, StandardScaler

DB = Path("data/shelter.db")
FIG = Path("figures")
MODELS = Path("models")
SEED = 42
NUMERIC = ["age_years", "previous_visits", "latitude", "longitude", "month", "weekday"]
CATEGORICAL = ["sex", "intake_condition", "intake_subtype", "primary_color", "jurisdiction"]
FEATURES = NUMERIC + CATEGORICAL


def load_dataset() -> pd.DataFrame:
    """One row per finished stay of a stray dog."""
    con = sqlite3.connect(DB)
    df = pd.read_sql_query(
        """
        SELECT i.intake_id, i.intake_date, i.age_years, i.previous_visits, i.latitude, i.longitude,
               i.intake_condition, i.intake_subtype, i.jurisdiction,
               a.sex, a.primary_color, a.animal_name, a.named_by_shelter,
               (o.outcome_type = 'return to owner') AS returned
        FROM intakes i
        JOIN animals a  ON a.animal_id = i.animal_id
        JOIN outcomes o ON o.intake_id = i.intake_id
        WHERE a.animal_type = 'dog' AND i.intake_type = 'stray'
        """,
        con, parse_dates=["intake_date"],
    )
    con.close()
    df["year"] = df["intake_date"].dt.year
    df["month"] = df["intake_date"].dt.month
    df["weekday"] = df["intake_date"].dt.dayofweek          # 0 = Monday
    for col in CATEGORICAL:
        df[col] = df[col].fillna("unknown")
    return df


def rule_predict(X: pd.DataFrame) -> np.ndarray:
    """Baseline 2: simple rule a shelter worker could apply without a computer."""
    return ((X["age_years"] >= 4) | (X["previous_visits"] > 0)).astype(int).values


def evaluate(name, y_true, y_pred, y_score=None):
    return {
        "model": name,
        "accuracy": accuracy_score(y_true, y_pred),
        "precision": precision_score(y_true, y_pred, zero_division=0),
        "recall": recall_score(y_true, y_pred),
        "f1": f1_score(y_true, y_pred),
        "roc_auc": roc_auc_score(y_true, y_score) if y_score is not None else np.nan,
        "pr_auc": average_precision_score(y_true, y_score) if y_score is not None else np.nan,
    }


def best_threshold(y_true, y_score):
    """Probability cut-off with the best F1, chosen on the VALIDATION year only."""
    precision, recall, thresholds = precision_recall_curve(y_true, y_score)
    f1 = 2 * precision * recall / np.clip(precision + recall, 1e-9, None)
    return float(thresholds[np.argmax(f1[:-1])])


def make_trees(extra_numeric=()):
    numeric = NUMERIC + list(extra_numeric)
    return Pipeline([
        ("prep", ColumnTransformer([
            ("num", "passthrough", numeric),          # trees handle missing values themselves
            ("cat", OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=np.nan), CATEGORICAL),
        ])),
        ("clf", HistGradientBoostingClassifier(
            categorical_features=list(range(len(numeric), len(numeric) + len(CATEGORICAL))),
            max_iter=300, learning_rate=0.05, max_depth=4, early_stopping=True, random_state=SEED)),
    ])


def main():
    FIG.mkdir(exist_ok=True)
    MODELS.mkdir(exist_ok=True)
    df = load_dataset()
    y_all = df["returned"].astype(int)
    print(f"stray dogs with a known outcome: {len(df):,}; returned to owner: {y_all.mean() * 100:.1f}%")

    train, val, test = df["year"] <= 2021, df["year"] == 2022, df["year"] >= 2023
    X_train, y_train = df.loc[train, FEATURES], y_all[train]
    X_val, y_val = df.loc[val, FEATURES], y_all[val]
    X_test, y_test = df.loc[test, FEATURES], y_all[test]
    for name, yy in [("train 2017-2021", y_train), ("validation 2022", y_val), ("test 2023-2024", y_test)]:
        print(f"  {name:16s} {len(yy):>5,} dogs, {yy.mean() * 100:.1f}% returned")

    results = []
    results.append(evaluate("Baseline 1: no dog is returned", y_test, np.zeros(len(y_test), dtype=int)))
    rule = rule_predict(X_test)
    results.append(evaluate("Baseline 2: age 4+ or was here before", y_test, rule, rule))

    # ---- Model 1: logistic regression ----
    logreg = Pipeline([
        ("prep", ColumnTransformer([
            ("num", Pipeline([("imp", SimpleImputer(strategy="median", add_indicator=True)),
                              ("scale", StandardScaler())]), NUMERIC),
            ("cat", OneHotEncoder(handle_unknown="ignore", min_frequency=20), CATEGORICAL),
        ])),
        ("clf", LogisticRegression(max_iter=2000)),
    ])
    logreg.fit(X_train, y_train)
    thr_lr = best_threshold(y_val, logreg.predict_proba(X_val)[:, 1])
    p_lr = logreg.predict_proba(X_test)[:, 1]
    results.append(evaluate("Model 1: logistic regression", y_test, (p_lr >= thr_lr).astype(int), p_lr))

    # ---- Model 2: gradient boosted trees ----
    gbt = make_trees().fit(X_train, y_train)
    thr_gbt = best_threshold(y_val, gbt.predict_proba(X_val)[:, 1])
    p_gbt = gbt.predict_proba(X_test)[:, 1]
    gbt_pred = (p_gbt >= thr_gbt).astype(int)
    results.append(evaluate("Model 2: gradient boosted trees", y_test, gbt_pred, p_gbt))

    table = pd.DataFrame(results).set_index("model").round(3)
    print("\n=== Results on the test years 2023-2024 (never used for training or tuning) ===")
    print(table.to_string())
    print(f"\nthresholds chosen on 2022: logistic {thr_lr:.3f}, trees {thr_gbt:.3f}")
    # Which model is final? We decide on the VALIDATION year, never on the test years.
    auc_val_lr = roc_auc_score(y_val, logreg.predict_proba(X_val)[:, 1])
    auc_val_gbt = roc_auc_score(y_val, gbt.predict_proba(X_val)[:, 1])
    print(f"validation 2022 ROC-AUC: logistic {auc_val_lr:.3f}, trees {auc_val_gbt:.3f} -> final model: trees")
    final, thr_final, p_final = gbt, thr_gbt, p_gbt
    cm = confusion_matrix(y_test, (p_final >= thr_final).astype(int))
    print("\nconfusion matrix, final model = trees (rows = truth, columns = prediction):\n", cm)

    # Practical view: the 200 dogs with the highest score - how many really went home?
    top200 = y_test.values[np.argsort(-p_final)[:200]].mean()
    print(f"\nreturned among the 200 dogs with the highest score: {top200 * 100:.0f}% "
          f"(all test dogs: {y_test.mean() * 100:.1f}%)")

    # ---- Leakage experiment: what if we add "has a real name"? (NOT used in the final model) ----
    df["has_real_name"] = (df["animal_name"].notna() & (df["named_by_shelter"] == 0)).astype(int)
    leak_cols = NUMERIC + ["has_real_name"] + CATEGORICAL
    leaky = make_trees(extra_numeric=["has_real_name"]).fit(df.loc[train, leak_cols], y_train)
    leak_auc = roc_auc_score(y_test, leaky.predict_proba(df.loc[test, leak_cols])[:, 1])
    print(f"\nLEAKAGE CHECK: with 'has a real name' the ROC-AUC jumps to {leak_auc:.3f} "
          f"(honest trees: {table['roc_auc'].iloc[3]:.3f}). Too good to be true -> feature rejected.")

    # ---- What matters? ----
    imp = permutation_importance(final, X_test, y_test, scoring="roc_auc", n_repeats=10, random_state=SEED)
    importance = pd.Series(imp.importances_mean, index=FEATURES).sort_values(ascending=False)
    print("\npermutation importance (drop in ROC-AUC):\n", importance.round(4).to_string())

    # ---- Charts ----
    plt.rcParams.update({"figure.dpi": 130, "axes.spines.top": False, "axes.spines.right": False,
                         "axes.grid": True, "grid.alpha": 0.25, "font.size": 10})
    fig, ax = plt.subplots(figsize=(6, 5))
    for label, score, color in [("Gradient boosted trees", p_gbt, "#2a6f97"),
                                ("Logistic regression", p_lr, "#e07a1f")]:
        fpr, tpr, _ = roc_curve(y_test, score)
        ax.plot(fpr, tpr, color=color, lw=2, label=f"{label} (AUC = {roc_auc_score(y_test, score):.3f})")
    fpr, tpr, _ = roc_curve(y_test, rule)
    ax.plot(fpr[1], tpr[1], "o", color="#8d99ae", ms=9, label="Rule: age 4+ or was here before")
    ax.plot([0, 1], [0, 1], color="black", ls=":", lw=1, label="random guess (AUC = 0.5)")
    ax.set(title="ROC curves on the test years (2023-2024)", xlabel="false positive rate",
           ylabel="true positive rate")
    ax.legend(loc="lower right", fontsize=8.5)
    fig.tight_layout(); fig.savefig(FIG / "09_roc_curves.png"); plt.close(fig)

    fig, ax = plt.subplots(figsize=(6.5, 4))
    importance.sort_values().plot.barh(ax=ax, color="#2a6f97")
    ax.set(title="What the model uses (permutation importance)", xlabel="drop in ROC-AUC when shuffled")
    ax.grid(axis="y", visible=False)
    fig.tight_layout(); fig.savefig(FIG / "10_feature_importance.png"); plt.close(fig)

    fig, ax = plt.subplots(figsize=(7, 4))
    short = ["Baseline 1\nnobody returned", "Baseline 2\nsimple rule", "Model 1\nlogistic", "Model 2\ntrees"]
    x = np.arange(len(short))
    ax.bar(x - 0.2, table["f1"], 0.4, label="F1", color="#2a6f97")
    ax.bar(x + 0.2, table["roc_auc"].fillna(0.5), 0.4, label="ROC-AUC", color="#e07a1f")
    for i, (f, a) in enumerate(zip(table["f1"], table["roc_auc"].fillna(0.5))):
        ax.text(i - 0.2, f + 0.01, f"{f:.2f}", ha="center", fontsize=9)
        ax.text(i + 0.2, a + 0.01, f"{a:.2f}", ha="center", fontsize=9)
    ax.set_xticks(x, short); ax.set_ylim(0, 1); ax.legend(loc="upper left")
    ax.set_title("Baselines vs models (test years 2023-2024)"); ax.grid(axis="x", visible=False)
    fig.tight_layout(); fig.savefig(FIG / "11_model_comparison.png"); plt.close(fig)

    # ---- Save everything the dashboard needs ----
    options = {c: sorted(df[c].unique().tolist()) for c in CATEGORICAL}
    joblib.dump({"model": final, "threshold": thr_final, "features": FEATURES, "options": options},
                MODELS / "return_model.joblib")
    table.reset_index().to_csv(MODELS / "metrics.csv", index=False)
    importance.rename("importance").rename_axis("feature").reset_index().to_csv(
        MODELS / "feature_importance.csv", index=False)
    scored = df.loc[test, ["intake_id"]].copy()
    scored["prob_returned"] = p_final.round(4)
    scored.to_csv(MODELS / "test_scores.csv", index=False)
    Path(MODELS / "summary.json").write_text(json.dumps({
        "n_dogs": int(len(df)), "returned_share": float(y_all.mean()),
        "test_returned_share": float(y_test.mean()), "n_test": int(len(y_test)),
        "threshold": thr_final, "confusion_matrix": cm.tolist(), "leak_auc": float(leak_auc),
        "top200": float(top200),
    }, indent=2))
    print("\nsaved: models/ and figures/09-11")


if __name__ == "__main__":
    main()
