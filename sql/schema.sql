-- Database design: 3 tables.
-- animals  : one row per animal (what the animal is)
-- intakes  : one row per arrival at the shelter (an animal can arrive several times)
-- outcomes : one row per finished stay (how it ended)

DROP TABLE IF EXISTS outcomes;
DROP TABLE IF EXISTS intakes;
DROP TABLE IF EXISTS animals;

CREATE TABLE animals (
    animal_id         TEXT PRIMARY KEY,        -- shelter id, e.g. A693708
    animal_name       TEXT,                    -- NULL = no name
    named_by_shelter  INTEGER NOT NULL CHECK (named_by_shelter IN (0, 1)),
    animal_type       TEXT NOT NULL,           -- dog, cat, bird, wild ...
    primary_color     TEXT,
    secondary_color   TEXT,
    sex               TEXT NOT NULL CHECK (sex IN ('male', 'female', 'unknown')),
    dob               TEXT                     -- date of birth, NULL = unknown
);

CREATE TABLE intakes (
    intake_id         INTEGER PRIMARY KEY,
    animal_id         TEXT NOT NULL REFERENCES animals (animal_id),
    intake_date       TEXT NOT NULL,           -- YYYY-MM-DD
    intake_type       TEXT NOT NULL,           -- stray, wildlife, owner surrender ...
    intake_subtype    TEXT,                    -- field (picked up outside), otc (brought to the counter) ...
    intake_condition  TEXT NOT NULL,           -- normal, injured severe ...
    sex_at_intake     TEXT,                    -- male / neutered / female / spayed / unknown
    age_years         REAL,                    -- age on the intake day, NULL = unknown
    previous_visits   INTEGER NOT NULL,        -- 0 = first time in this shelter
    jurisdiction      TEXT,
    crossing          TEXT,                    -- street address where the animal was found
    latitude          REAL,
    longitude         REAL
);

CREATE TABLE outcomes (
    intake_id          INTEGER PRIMARY KEY REFERENCES intakes (intake_id),
    outcome_date       TEXT NOT NULL,
    outcome_type       TEXT NOT NULL,          -- adoption, return to owner, rescue, euthanasia ...
    outcome_subtype    TEXT,
    was_outcome_alive  INTEGER NOT NULL CHECK (was_outcome_alive IN (0, 1)),
    days_in_shelter    INTEGER NOT NULL
);

CREATE INDEX idx_intakes_animal ON intakes (animal_id);
CREATE INDEX idx_intakes_date ON intakes (intake_date);
