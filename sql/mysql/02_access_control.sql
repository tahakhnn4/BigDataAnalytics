-- Least privilege: the analyst reads an aggregate view and nothing else. Replace the password before use.
CREATE USER IF NOT EXISTS 'brt_analyst'@'localhost' IDENTIFIED BY '${ANALYST_PASSWORD}';
GRANT SELECT ON brt.v_monthly TO 'brt_analyst'@'localhost';
