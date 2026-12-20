# Report: Will this lost dog go home?

## 1. Problem

The Long Beach Animal Shelter takes in about 4,000 animals a year. Stray dogs are a special case:
31% of them are lost pets that go back to their owner, usually within 2-3 days. The others stay much
longer (36 days on average before adoption). We ask:

> On the day a stray dog arrives, can we predict whether its owner will come for it?

Who could use it: shelter staff, to decide early which dogs to hold for an owner and which dogs to
prepare for adoption.

## 2. Data and cleaning

Source: City of Long Beach open data (intakes and outcomes 2017-2024), CSV copy from TidyTuesday.
29,787 rows, 22 columns, one row per stay.

| Problem found | What we did | Rows |
|---|---|---|
| Rows the shelter itself marked as `duplicate` | removed | 31 |
| Same animal entered twice on the same day | kept the row with the latest outcome | 16 |
| Date of birth later than the intake date | date of birth set to missing | 149 |
| Age above 30 years | date of birth set to missing | 1 |
| Coordinates far outside the area (for example New York) | coordinates set to missing | 87 |
| Typos and double spaces (`ill moderatete`, `injured  severe`, `euthenasia`) | fixed | – |
| Junk characters at the start of addresses (`[2600 BLK ...`) | removed | – |
| Names starting with `*` (name invented by the shelter) | star removed, flag `named_by_shelter` added | 9,951 |
| Column `reason_for_intake` 93% empty | column dropped | – |
| `sex` mixes sex and sterilisation (`neutered`, `spayed`) | split into `sex` and `sex_at_intake` | – |
| Stays with no outcome yet | kept in `intakes`, no row in `outcomes` | 186 |

After cleaning: 29,740 stays of 28,731 animals. We also computed age at intake, days in the shelter,
and the number of previous visits of the same animal.

## 3. Storage

SQLite database `data/shelter.db`, three tables (picture: `docs/schema.png`):

- `animals` (28,731 rows): one row per animal.
- `intakes` (29,740 rows): one row per arrival; `animal_id` points to `animals`.
- `outcomes` (29,554 rows): one row per finished stay; `intake_id` points to `intakes`.

Why this design: 843 animals came to the shelter more than once. With one big table their name and
colour would be repeated on every row. With three tables an animal is stored once, and its history
is a simple JOIN. The foreign key check finds 0 problems.

SQL queries are in `sql/queries.sql` (8 queries: GROUP BY, JOIN of 3 tables, LEFT JOIN, a window
function, CASE, HAVING, a subquery). Results: `docs/sql_results.txt`.

## 4. Exploration

Charts are in `figures/`.

- Intakes fell by half in 2020-2021 (COVID) and came back by 2024.
- Dogs and cats end very differently: 29% of all dogs but only 2% of cats are returned to an owner.
- **Age matters most.** Stray puppies under 1 year: 12% returned. Dogs of 1-3 years: 27%. 4-8
  years: 38%. 9 years and older: 59%.
- **Regular runaways.** A dog on its first visit is returned in 29% of cases, on a second visit in
  76%. One dog, Rifle, was brought in 8 times and picked up by its owner 8 times.
- Condition: dogs marked "under age/weight" are almost never returned (3%); "aged" dogs often (56%).
- Dogs picked up in the field are returned more often (37%) than dogs brought to the counter (28%).
- Returned dogs stay 2.3 days on average, adopted dogs 35.5 days.
- The share of returned stray dogs changes over time: about 32-35% in 2017-2019, 24% in 2023-2024.

## 5. Mining task

Binary classification on the 7,289 stray dogs with a known outcome. Target: outcome is "return to
owner" (31.3%).

Features (all known on the intake day): age, previous visits, coordinates, month, weekday, sex,
condition, intake subtype, main colour, city.

**Left out on purpose (data leakage).** The dog's name and the neutered/spayed status. Dogs with a
real name are returned in 70% of cases, dogs without one in 2%. But the shelter usually learns the
name *from the owner*, so the name is partly the answer itself. With this one feature ROC-AUC jumps
from 0.74 to 0.92. We reject it.

**Split by time**, not at random: train 2017-2021 (4,329 dogs), validation 2022 (826), test
2023-2024 (2,134). This is how the model would really be used: learn from the past, predict the
future.

| Model | Accuracy | Precision | Recall | F1 | ROC-AUC | PR-AUC |
|---|---|---|---|---|---|---|
| Baseline 1: no dog is returned | 0.755 | 0.000 | 0.000 | 0.000 | – | – |
| Baseline 2: age 4+ or was here before | 0.708 | 0.418 | 0.498 | 0.455 | 0.637 | 0.331 |
| Model 1: logistic regression | 0.709 | 0.433 | 0.623 | 0.511 | 0.745 | 0.535 |
| Model 2: gradient boosted trees (final) | 0.706 | 0.428 | 0.600 | 0.499 | 0.742 | 0.523 |

How to read it:

- **Accuracy is misleading.** "No dog is returned" has the best accuracy (75.5%) and is useless.
- Both models beat the simple rule: F1 about 0.50 against 0.46, ROC-AUC 0.74 against 0.64. They find
  60% of the dogs that go home (the rule: 50%) with slightly better precision.
- **The gain is modest.** At the point where the rule works, the models are only a little better.
  Their main advantage is ranking: they give every dog a score. Of the 200 dogs with the highest
  score, 68% went home, against 24.5% for all test dogs.
- The two models are equal on the test years. We chose the final model on the validation year
  (trees 0.735, logistic 0.717), not on the test years.
- Most important feature: age, far ahead. Then condition, previous visits, intake subtype. Colour,
  month and weekday add nothing.

Confusion matrix of the final model: 1,193 correct "not returned", 313 correct "returned", 419 false
alarms, 209 missed.

## 6. Application

`app/dashboard.py` (Streamlit), five tabs: overview, map of stray dogs, calculator for a new dog,
check on 2023-2024 (ranked list with the real outcome), model quality.

## 7. Limitations and mistakes

- **One shelter, one city.** The result may not hold elsewhere.
- **The world changed.** 35% of stray dogs were returned in the training years, 24.5% in the test
  years. The model was trained on a slightly different situation, which hurts its precision.
- **Missing signals.** We do not know if the dog had a microchip, a collar or a tag. These are
  probably the strongest predictors, and they are known on day one.
- **Modest improvement.** Precision 0.43: more than half of the dogs the model flags do not go home.
  It can help to prioritise, not to decide.
- **The rule was tuned by eye.** We picked "4 years" for the baseline after looking at charts of all
  years. This slightly helps the baseline, not the model.
- **Age is an estimate** made by shelter staff for most stray dogs.
- **A mistake we fixed.** A cleaning line (`outcome_type == "duplicate"`) silently deleted the 186
  animals with no outcome, because a comparison with a missing value is neither true nor false.
- **An idea we dropped.** With cats and dogs together the model looked excellent (ROC-AUC 0.90), but
  only because it learned "cats are not returned". We kept dogs only.
