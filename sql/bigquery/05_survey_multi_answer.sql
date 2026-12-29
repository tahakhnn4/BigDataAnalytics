-- One comma-separated multi-answer column -> one row per answer
CREATE OR REPLACE TABLE survey.where_drink AS
SELECT submission_id, TRIM(answer) AS answer FROM survey.responses, UNNEST(SPLIT(where_drink, ',')) AS answer WHERE where_drink IS NOT NULL;
SELECT answer, COUNT(*) AS respondents, ROUND(100 * COUNT(*) / (SELECT COUNT(DISTINCT submission_id) FROM survey.where_drink), 1) AS pct_of_respondents
FROM survey.where_drink GROUP BY answer ORDER BY respondents DESC;
