-- name: Q1 - How many animals arrive each year and how many leave alive?
SELECT SUBSTR(i.intake_date, 1, 4)                    AS year,
       COUNT(*)                                       AS intakes,
       ROUND(100.0 * AVG(o.was_outcome_alive), 1)     AS left_alive_pct,
       ROUND(AVG(o.days_in_shelter), 1)               AS avg_days_in_shelter
FROM intakes i
LEFT JOIN outcomes o ON o.intake_id = i.intake_id
GROUP BY year
ORDER BY year;

-- name: Q2 - Which animals come to the shelter? (3-table JOIN)
SELECT a.animal_type,
       COUNT(*)                                                             AS intakes,
       ROUND(100.0 * SUM(o.outcome_type = 'return to owner') / COUNT(*), 1) AS returned_pct,
       ROUND(100.0 * SUM(o.outcome_type = 'adoption') / COUNT(*), 1)        AS adopted_pct,
       ROUND(100.0 * SUM(o.outcome_type = 'euthanasia') / COUNT(*), 1)      AS euthanasia_pct
FROM intakes i
JOIN animals a       ON a.animal_id = i.animal_id
LEFT JOIN outcomes o ON o.intake_id = i.intake_id
GROUP BY a.animal_type
ORDER BY intakes DESC;

-- name: Q3 - Stray dogs: what happens to them?
SELECT o.outcome_type,
       COUNT(*)                                             AS dogs,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1)   AS pct,
       ROUND(AVG(o.days_in_shelter), 1)                     AS avg_days
FROM intakes i
JOIN animals a  ON a.animal_id = i.animal_id
JOIN outcomes o ON o.intake_id = i.intake_id
WHERE a.animal_type = 'dog' AND i.intake_type = 'stray'
GROUP BY o.outcome_type
ORDER BY dogs DESC;

-- name: Q4 - Stray dogs returned to the owner, by age group (CASE)
SELECT CASE
           WHEN i.age_years IS NULL THEN '5) age unknown'
           WHEN i.age_years < 1  THEN '1) puppy (under 1)'
           WHEN i.age_years < 4  THEN '2) young (1-3)'
           WHEN i.age_years < 9  THEN '3) adult (4-8)'
           ELSE '4) senior (9+)'
       END AS age_group,
       COUNT(*)                                                             AS dogs,
       ROUND(100.0 * SUM(o.outcome_type = 'return to owner') / COUNT(*), 1) AS returned_pct
FROM intakes i
JOIN animals a  ON a.animal_id = i.animal_id
JOIN outcomes o ON o.intake_id = i.intake_id
WHERE a.animal_type = 'dog' AND i.intake_type = 'stray'
GROUP BY age_group
ORDER BY age_group;

-- name: Q5 - "Frequent visitors": animals with the most stays in the shelter (HAVING)
SELECT a.animal_id, a.animal_name, a.animal_type,
       COUNT(*)                                   AS stays,
       SUM(o.outcome_type = 'return to owner')    AS times_returned_to_owner,
       MIN(i.intake_date) AS first_intake, MAX(i.intake_date) AS last_intake
FROM animals a
JOIN intakes i       ON i.animal_id = a.animal_id
LEFT JOIN outcomes o ON o.intake_id = i.intake_id
GROUP BY a.animal_id
HAVING COUNT(*) >= 4
ORDER BY stays DESC, a.animal_id
LIMIT 10;

-- name: Q6 - Stray dogs by city: where are lost dogs returned most often?
SELECT i.jurisdiction,
       COUNT(*)                                                             AS stray_dogs,
       ROUND(100.0 * SUM(o.outcome_type = 'return to owner') / COUNT(*), 1) AS returned_pct
FROM intakes i
JOIN animals a  ON a.animal_id = i.animal_id
JOIN outcomes o ON o.intake_id = i.intake_id
WHERE a.animal_type = 'dog' AND i.intake_type = 'stray'
GROUP BY i.jurisdiction
HAVING COUNT(*) >= 50
ORDER BY returned_pct DESC;

-- name: Q7 - Busiest months for stray dogs and cats
SELECT SUBSTR(i.intake_date, 6, 2)         AS month,
       SUM(a.animal_type = 'dog')          AS stray_dogs,
       SUM(a.animal_type = 'cat')          AS stray_cats
FROM intakes i
JOIN animals a ON a.animal_id = i.animal_id
WHERE i.intake_type = 'stray'
GROUP BY month
ORDER BY month;

-- name: Q8 - Dogs that waited much longer than the average dog (subquery)
SELECT a.animal_name, i.intake_date, o.outcome_type, o.days_in_shelter
FROM outcomes o
JOIN intakes i ON i.intake_id = o.intake_id
JOIN animals a ON a.animal_id = i.animal_id
WHERE a.animal_type = 'dog'
  AND o.days_in_shelter > 20 * (SELECT AVG(o2.days_in_shelter)
                                FROM outcomes o2
                                JOIN intakes i2 ON i2.intake_id = o2.intake_id
                                JOIN animals a2 ON a2.animal_id = i2.animal_id
                                WHERE a2.animal_type = 'dog')
ORDER BY o.days_in_shelter DESC
LIMIT 10;
