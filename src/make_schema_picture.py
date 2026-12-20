"""Draws the database design (schema picture) -> docs/schema.png"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

TABLES = {
    "animals": (0.2, ["animal_id  TEXT  PK", "animal_name  TEXT", "named_by_shelter  INTEGER", "animal_type  TEXT",
                      "primary_color  TEXT", "secondary_color  TEXT", "sex  TEXT", "dob  TEXT"]),
    "intakes": (4.4, ["intake_id  INTEGER  PK", "animal_id  TEXT  FK", "intake_date  TEXT", "intake_type  TEXT",
                      "intake_subtype  TEXT", "intake_condition  TEXT", "sex_at_intake  TEXT", "age_years  REAL",
                      "previous_visits  INTEGER", "jurisdiction  TEXT", "crossing  TEXT", "latitude  REAL",
                      "longitude  REAL"]),
    "outcomes": (8.6, ["intake_id  INTEGER  PK, FK", "outcome_date  TEXT", "outcome_type  TEXT",
                       "outcome_subtype  TEXT", "was_outcome_alive  INTEGER", "days_in_shelter  INTEGER"]),
}
W, ROW, TOP = 3.3, 0.42, 6.6

fig, ax = plt.subplots(figsize=(12.5, 7.2))
ax.set_xlim(0, 12.3); ax.set_ylim(0, 7.4); ax.axis("off")
pos = {}
for name, (x, cols) in TABLES.items():
    h = ROW * (len(cols) + 1)
    ax.add_patch(FancyBboxPatch((x, TOP - h), W, h, boxstyle="round,pad=0.02", fc="white", ec="#2a6f97", lw=1.6))
    ax.add_patch(FancyBboxPatch((x, TOP - ROW), W, ROW, boxstyle="round,pad=0.02", fc="#2a6f97", ec="#2a6f97"))
    ax.text(x + W / 2, TOP - ROW / 2, name, color="white", weight="bold", ha="center", va="center", fontsize=12)
    for i, col in enumerate(cols):
        y = TOP - ROW * (i + 1.5)
        ax.text(x + 0.12, y, col, va="center", fontsize=9.5, family="monospace",
                weight="bold" if "PK" in col else "normal")
        pos[(name, col.split()[0])] = y

def link(t1, c1, t2, c2, label):
    x1 = TABLES[t1][0] + W; x2 = TABLES[t2][0]
    ax.annotate("", xy=(x2 - 0.03, pos[(t2, c2)]), xytext=(x1 + 0.03, pos[(t1, c1)]),
                arrowprops=dict(arrowstyle="-", color="#e07a1f", lw=1.8))
    ax.text((x1 + x2) / 2, max(pos[(t1, c1)], pos[(t2, c2)]) + 0.22, label, ha="center", color="#e07a1f", fontsize=10)

link("animals", "animal_id", "intakes", "animal_id", "1 : many")
link("intakes", "intake_id", "outcomes", "intake_id", "1 : 0 or 1")
ax.text(0.2, 7.05, "Database design: shelter.db (SQLite)", fontsize=14, weight="bold")
ax.text(0.3, 0.25, "PK = primary key, FK = foreign key.  One animal -> many intakes (stays).  One intake -> one outcome, or none yet.",
        fontsize=9.5, color="#555")
fig.savefig("docs/schema.png", dpi=150, bbox_inches="tight")
print("saved: docs/schema.png")
