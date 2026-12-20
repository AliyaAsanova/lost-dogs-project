"""Step 5 - Explore: charts that describe the data. All data is read from the database."""
import sqlite3
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

DB = Path("data/shelter.db")
FIG = Path("figures")
BLUE, ORANGE, GREY = "#2a6f97", "#e07a1f", "#8d99ae"
plt.rcParams.update({"figure.dpi": 130, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.alpha": 0.25, "font.size": 10})


def save(fig, name):
    fig.tight_layout()
    fig.savefig(FIG / name)
    plt.close(fig)
    print("saved:", FIG / name)


def pct_bar(ax, series, color=BLUE):
    """Horizontal bars with the value written at the end of each bar."""
    ax.barh(series.index.astype(str), series.values, color=color)
    for i, v in enumerate(series.values):
        ax.text(v + 0.6, i, f"{v:.0f}%", va="center", fontsize=9)
    ax.grid(axis="y", visible=False)


def main():
    FIG.mkdir(exist_ok=True)
    con = sqlite3.connect(DB)
    df = pd.read_sql_query(
        """
        SELECT i.*, a.animal_type, a.sex, a.animal_name, a.named_by_shelter,
               o.outcome_type, o.days_in_shelter, o.was_outcome_alive
        FROM intakes i
        JOIN animals a       ON a.animal_id = i.animal_id
        LEFT JOIN outcomes o ON o.intake_id = i.intake_id
        """,
        con, parse_dates=["intake_date"],
    )
    con.close()
    df["year"] = df["intake_date"].dt.year
    df["returned"] = (df["outcome_type"] == "return to owner").astype(int)
    print(f"stays in the shelter: {len(df):,}")
    print(df[["age_years", "previous_visits", "days_in_shelter"]].describe().round(2).to_string())

    # 1. Intakes per year
    per_year = df.groupby(["year", df["animal_type"].where(df["animal_type"].isin(["cat", "dog"]), "other")]
                          ).size().unstack()[["cat", "dog", "other"]]
    fig, ax = plt.subplots(figsize=(7, 4))
    per_year.plot.bar(stacked=True, ax=ax, color=[BLUE, ORANGE, GREY], width=0.75)
    ax.set(title="Animals arriving at the shelter per year (drop in 2020-2021: COVID)",
           xlabel="", ylabel="intakes")
    ax.tick_params(axis="x", rotation=0); ax.grid(axis="x", visible=False); ax.legend(title="")
    save(fig, "01_intakes_per_year.png")

    # 2. Outcomes for cats and dogs
    top = ["return to owner", "adoption", "rescue", "transfer", "euthanasia"]
    cd = df[df["animal_type"].isin(["cat", "dog"])].copy()
    cd["outcome"] = cd["outcome_type"].where(cd["outcome_type"].isin(top), "other / none")
    share = (cd.groupby("animal_type")["outcome"].value_counts(normalize=True).unstack() * 100)[top + ["other / none"]]
    fig, ax = plt.subplots(figsize=(7.5, 3.2))
    share.plot.barh(stacked=True, ax=ax, width=0.6,
                    color=[ORANGE, BLUE, "#61a5c2", "#a9d6e5", "#6c757d", "#d9d9d9"])
    ax.set(title="How does a stay end? Cats vs dogs", xlabel="% of stays", ylabel="")
    ax.legend(ncol=3, fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.28), frameon=False)
    ax.grid(axis="y", visible=False)
    save(fig, "02_outcomes_cats_dogs.png")

    # From here on: stray dogs only (the group used in the mining task)
    dogs = df[(df["animal_type"] == "dog") & (df["intake_type"] == "stray") & df["outcome_type"].notna()].copy()
    base = dogs["returned"].mean() * 100
    print(f"\nstray dogs with a known outcome: {len(dogs):,}; returned to owner: {base:.1f}%")

    # 3. Age
    bins = [-0.01, 1, 2, 4, 6, 9, 12, 40]
    labels = ["<1", "1", "2-3", "4-5", "6-8", "9-11", "12+"]
    by_age = dogs.groupby(pd.cut(dogs["age_years"], bins, labels=labels), observed=True)["returned"].mean() * 100
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.bar(by_age.index.astype(str), by_age.values, color=BLUE)
    ax.axhline(base, color=ORANGE, ls="--", label=f"all stray dogs = {base:.0f}%")
    ax.set(title="Older stray dogs go home much more often", xlabel="age at intake (years)",
           ylabel="% returned to owner")
    ax.legend(); ax.grid(axis="x", visible=False)
    save(fig, "03_return_by_age.png")

    # 4. Condition at intake
    cond = dogs.groupby("intake_condition")["returned"].agg(["mean", "size"])
    cond = (cond[cond["size"] >= 40]["mean"] * 100).sort_values()
    fig, ax = plt.subplots(figsize=(7, 4))
    pct_bar(ax, cond)
    ax.set(title="Stray dogs returned to owner, by condition at intake", xlabel="% returned to owner")
    save(fig, "04_return_by_condition.png")

    # 5. Previous visits
    pv = dogs.groupby(dogs["previous_visits"].clip(upper=3))["returned"].mean() * 100
    fig, ax = plt.subplots(figsize=(6, 4))
    ax.bar(["first time", "2nd time", "3rd time", "4th time or more"], pv.values, color=BLUE)
    for i, v in enumerate(pv.values):
        ax.text(i, v + 1, f"{v:.0f}%", ha="center")
    ax.set(title='"Regular runaways" are returned most often', ylabel="% returned to owner")
    ax.grid(axis="x", visible=False)
    save(fig, "05_return_by_previous_visits.png")

    # 6. Days in the shelter by outcome
    fig, ax = plt.subplots(figsize=(7, 4))
    data = [dogs.loc[dogs["outcome_type"] == o, "days_in_shelter"].clip(upper=90) for o in top]
    ax.boxplot(data, vert=False, showfliers=False, patch_artist=True,
               boxprops=dict(facecolor="#a9d6e5", color=BLUE), medianprops=dict(color=ORANGE, lw=2))
    ax.set_yticks(range(1, len(top) + 1), top)
    ax.set(title="Stray dogs: days in the shelter by outcome", xlabel="days (clipped at 90)")
    ax.grid(axis="y", visible=False)
    save(fig, "06_days_in_shelter.png")

    # 7. Map: where stray dogs were found, and how often they went home
    m = dogs.dropna(subset=["latitude", "longitude"])
    fig, ax = plt.subplots(figsize=(7, 5.5))
    hb = ax.hexbin(m["longitude"], m["latitude"], C=m["returned"] * 100, gridsize=28, mincnt=15,
                   cmap="viridis", vmin=10, vmax=60)
    fig.colorbar(hb, label="% returned to owner")
    ax.set(title="Where stray dogs were found (areas with 15+ dogs)", xlabel="longitude", ylabel="latitude")
    ax.set_aspect(1.2); ax.grid(False)
    save(fig, "07_map_return_rate.png")

    # 8. The trap: a name looks like a great predictor
    dogs["name_kind"] = "no name"
    dogs.loc[dogs["animal_name"].notna() & (dogs["named_by_shelter"] == 1), "name_kind"] = "named by shelter (*)"
    dogs.loc[dogs["animal_name"].notna() & (dogs["named_by_shelter"] == 0), "name_kind"] = "real name"
    nm = (dogs.groupby("name_kind")["returned"].mean() * 100).sort_values()
    print("\nreturn rate by name kind:\n", nm.round(1).to_string())
    fig, ax = plt.subplots(figsize=(6.5, 3))
    pct_bar(ax, nm, color=ORANGE)
    ax.set(title="Trap: the name is often learned FROM the owner (leakage)", xlabel="% returned to owner")
    save(fig, "08_name_leakage.png")


if __name__ == "__main__":
    main()
