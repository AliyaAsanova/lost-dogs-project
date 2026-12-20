# AI log

**Tool:** Claude (Anthropic), chat with code execution, December 2026.

> Note for the team: this log was drafted from the real working session. Read it, check it against
> your own memory of the work, and add your own entries (questions you asked later, things you
> changed yourself). The log must stay honest.

## How AI was used

| # | Our question | What AI did | What we changed or rejected |
|---|---|---|---|
| 1 | Find a dataset that other teams will not have | Proposed shipwrecks, sea birds, tortoises, Repair Cafés, UFC, chess ratings, animal shelter | We first chose chess and AI built that project; then we changed to the Long Beach animal shelter |
| 2 | Choose the question | Proposed: returned to owner / wild animals / days in shelter | Took "returned to owner". Rejected cats + dogs together (case 2) |
| 3 | Clean the data | Wrote `02_clean.py` | Fixed a line that silently deleted rows (case 1) |
| 4 | Design the database | Proposed animals / intakes / outcomes | Kept |
| 5 | Build models | Baselines, logistic regression, gradient boosted trees | Rejected the name feature (case 3); reduced `neutered`/`spayed` to male/female because that status can change after intake; changed how the final model is chosen (case 4) |
| 6 | Build the dashboard | Streamlit app with 5 tabs | Kept; checked the numbers against the SQL results |

## Cases where AI was wrong

1. **Rows deleted silently.** AI wrote `df[~(df["outcome_type"] == "duplicate")]`. For the 186
   animals with no outcome the comparison gives "missing", not False, and pandas dropped them too.
   We noticed because 29,787 − 31 − 16 should be 29,740, but the table had 29,554 rows. Fixed with
   `.fillna(False)`.
2. **A model that only looked good.** AI's first test used stray cats and dogs together and got
   ROC-AUC 0.90. But only 1.4% of stray cats are returned, so the rule "it is a dog" alone already
   gives 0.82. The model had mostly learned to tell cats from dogs. We kept dogs only; the honest
   ROC-AUC is 0.74.
3. **Leakage through the name.** In the same first test AI included "has a name" and got ROC-AUC
   0.97. The name is often learned from the owner who comes for the dog, so it leaks the answer. We
   removed it and kept the experiment in the report as a warning (0.92 with the name, 0.74 without).
4. **Choosing the model on the test set.** Logistic regression was slightly better on the test
   years, and AI made it the final model with a comment that it was "not worse on validation",
   without checking. On the validation year trees were better (0.735 against 0.717). Choosing by
   test results is not allowed, so the final model is the one chosen on validation.

## What we checked ourselves

- (fill in: which numbers you re-ran, which SQL queries you wrote or changed, what you tested in
  the dashboard)
