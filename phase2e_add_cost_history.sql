/* ============================================================================
   CLOUD SUBSCRIPTION EXPENSE OPTIMIZER (CSEO) DATABASE
   PHASE 2E: ADD 30-DAY COST HISTORY FOR ALL ACCOUNTS
   ============================================================================
   
   PROJECT: DBMS Academic Project
   DATABASE: cseo_db
   VERSION: 1.0
   DATE: December 2024
   
   PURPOSE:
   This script adds 30 days of cost history for all 6 cloud accounts to 
   demonstrate spending trends, growth patterns, and cost anomalies.
   
   PREREQUISITES:
   - Phase 1 (phase1_database_setup.sql) must be executed first
   - Phase 2A (phase2a_add_users.sql) must be executed first
   - Phase 2B (phase2b_add_resources.sql) must be executed first
   - Phase 2C (phase2c_add_usage_metrics.sql) must be executed first
   - Phase 2D (phase2d_add_recommendations.sql) must be executed first
   
   COST PATTERNS:
   - Sarah's AWS: Low, stable ($8-12/day) - Student usage
   - John's AWS: Moderate, stable ($35-45/day) - Small business
   - John's Azure: Stable ($28-32/day) - Database-heavy
   - DevTeam's AWS: High, growing ($80-120/day) - Startup scaling
   - DevTeam's Azure: Variable ($15-25/day) - Dev/test workloads
   - Alex's GCP: Variable/spiky ($25-40/day) - Freelancer projects
   
============================================================================ */

-- Select the database
USE `cseo_db`;

/* ============================================================================
   SECTION 0: CLEAR EXISTING COST HISTORY (for idempotent reruns)
============================================================================ */

-- Remove existing cost history to avoid duplicates on rerun
DELETE FROM `CostHistory` WHERE `cost_id` > 0;

/* ============================================================================
   SECTION 1: SARAH'S AWS ACCOUNT - STUDENT (Low, Stable)
   Pattern: Flat $8-12/day, minimal variation
   - vm_cost: $5-7 (t2.micro instance)
   - storage_cost: $2-3 (small S3 bucket)
   - database_cost: $0 (no database)
============================================================================ */

INSERT INTO `CostHistory` (`account_id`, `date`, `vm_cost`, `storage_cost`, `database_cost`, `total_cost`, `recorded_at`)
SELECT 
  (SELECT uca.`account_id` FROM `UserCloudAccount` uca 
   JOIN `User` u ON uca.`UID` = u.`UID`
   JOIN `CloudProvider` cp ON uca.`CPID` = cp.`CPID`
   WHERE u.`email` = 'sarah.student@university.edu' AND cp.`name` = 'AWS') AS account_id,
  DATE_SUB(CURDATE(), INTERVAL n DAY) AS date,
  ROUND(5 + RAND() * 2, 2) AS vm_cost,
  ROUND(2 + RAND() * 1, 2) AS storage_cost,
  0.00 AS database_cost,
  0.00 AS total_cost,
  DATE_SUB(CURDATE(), INTERVAL n DAY) AS recorded_at
FROM (
  SELECT 29 AS n UNION SELECT 28 UNION SELECT 27 UNION SELECT 26 UNION SELECT 25 
  UNION SELECT 24 UNION SELECT 23 UNION SELECT 22 UNION SELECT 21 UNION SELECT 20
  UNION SELECT 19 UNION SELECT 18 UNION SELECT 17 UNION SELECT 16 UNION SELECT 15
  UNION SELECT 14 UNION SELECT 13 UNION SELECT 12 UNION SELECT 11 UNION SELECT 10
  UNION SELECT 9 UNION SELECT 8 UNION SELECT 7 UNION SELECT 6 UNION SELECT 5
  UNION SELECT 4 UNION SELECT 3 UNION SELECT 2 UNION SELECT 1 UNION SELECT 0
) AS days;

-- Update total_cost for Sarah's AWS
UPDATE `CostHistory` ch
JOIN `UserCloudAccount` uca ON ch.`account_id` = uca.`account_id`
JOIN `User` u ON uca.`UID` = u.`UID`
JOIN `CloudProvider` cp ON uca.`CPID` = cp.`CPID`
SET ch.`total_cost` = ch.`vm_cost` + ch.`storage_cost` + ch.`database_cost`
WHERE u.`email` = 'sarah.student@university.edu' AND cp.`name` = 'AWS';

/* ============================================================================
   SECTION 2: JOHN'S AWS ACCOUNT (Moderate, Stable)
   Pattern: $35-45/day with slight fluctuation
   - vm_cost: $25-30 (web-server, backup-server)
   - storage_cost: $3-5 (log-bucket)
   - database_cost: $5-8 (no direct DB, but some RDS-like usage)
============================================================================ */

INSERT INTO `CostHistory` (`account_id`, `date`, `vm_cost`, `storage_cost`, `database_cost`, `total_cost`, `recorded_at`)
SELECT 
  (SELECT uca.`account_id` FROM `UserCloudAccount` uca 
   JOIN `User` u ON uca.`UID` = u.`UID`
   JOIN `CloudProvider` cp ON uca.`CPID` = cp.`CPID`
   WHERE u.`email` = 'john.doe@example.com' AND cp.`name` = 'AWS') AS account_id,
  DATE_SUB(CURDATE(), INTERVAL n DAY) AS date,
  ROUND(25 + RAND() * 5, 2) AS vm_cost,
  ROUND(3 + RAND() * 2, 2) AS storage_cost,
  ROUND(5 + RAND() * 3, 2) AS database_cost,
  0.00 AS total_cost,
  DATE_SUB(CURDATE(), INTERVAL n DAY) AS recorded_at
FROM (
  SELECT 29 AS n UNION SELECT 28 UNION SELECT 27 UNION SELECT 26 UNION SELECT 25 
  UNION SELECT 24 UNION SELECT 23 UNION SELECT 22 UNION SELECT 21 UNION SELECT 20
  UNION SELECT 19 UNION SELECT 18 UNION SELECT 17 UNION SELECT 16 UNION SELECT 15
  UNION SELECT 14 UNION SELECT 13 UNION SELECT 12 UNION SELECT 11 UNION SELECT 10
  UNION SELECT 9 UNION SELECT 8 UNION SELECT 7 UNION SELECT 6 UNION SELECT 5
  UNION SELECT 4 UNION SELECT 3 UNION SELECT 2 UNION SELECT 1 UNION SELECT 0
) AS days;

-- Update total_cost for John's AWS
UPDATE `CostHistory` ch
JOIN `UserCloudAccount` uca ON ch.`account_id` = uca.`account_id`
JOIN `User` u ON uca.`UID` = u.`UID`
JOIN `CloudProvider` cp ON uca.`CPID` = cp.`CPID`
SET ch.`total_cost` = ch.`vm_cost` + ch.`storage_cost` + ch.`database_cost`
WHERE u.`email` = 'john.doe@example.com' AND cp.`name` = 'AWS';

/* ============================================================================
   SECTION 3: JOHN'S AZURE ACCOUNT (Stable, Database-Heavy)
   Pattern: $28-32/day, very stable
   - vm_cost: $0 (no VMs on Azure)
   - storage_cost: $2-3 (snapshot storage)
   - database_cost: $25-28 (prod-sql-db)
============================================================================ */

INSERT INTO `CostHistory` (`account_id`, `date`, `vm_cost`, `storage_cost`, `database_cost`, `total_cost`, `recorded_at`)
SELECT 
  (SELECT uca.`account_id` FROM `UserCloudAccount` uca 
   JOIN `User` u ON uca.`UID` = u.`UID`
   JOIN `CloudProvider` cp ON uca.`CPID` = cp.`CPID`
   WHERE u.`email` = 'john.doe@example.com' AND cp.`name` = 'Azure') AS account_id,
  DATE_SUB(CURDATE(), INTERVAL n DAY) AS date,
  0.00 AS vm_cost,
  ROUND(2 + RAND() * 1, 2) AS storage_cost,
  ROUND(25 + RAND() * 3, 2) AS database_cost,
  0.00 AS total_cost,
  DATE_SUB(CURDATE(), INTERVAL n DAY) AS recorded_at
FROM (
  SELECT 29 AS n UNION SELECT 28 UNION SELECT 27 UNION SELECT 26 UNION SELECT 25 
  UNION SELECT 24 UNION SELECT 23 UNION SELECT 22 UNION SELECT 21 UNION SELECT 20
  UNION SELECT 19 UNION SELECT 18 UNION SELECT 17 UNION SELECT 16 UNION SELECT 15
  UNION SELECT 14 UNION SELECT 13 UNION SELECT 12 UNION SELECT 11 UNION SELECT 10
  UNION SELECT 9 UNION SELECT 8 UNION SELECT 7 UNION SELECT 6 UNION SELECT 5
  UNION SELECT 4 UNION SELECT 3 UNION SELECT 2 UNION SELECT 1 UNION SELECT 0
) AS days;

-- Update total_cost for John's Azure
UPDATE `CostHistory` ch
JOIN `UserCloudAccount` uca ON ch.`account_id` = uca.`account_id`
JOIN `User` u ON uca.`UID` = u.`UID`
JOIN `CloudProvider` cp ON uca.`CPID` = cp.`CPID`
SET ch.`total_cost` = ch.`vm_cost` + ch.`storage_cost` + ch.`database_cost`
WHERE u.`email` = 'john.doe@example.com' AND cp.`name` = 'Azure';

/* ============================================================================
   SECTION 4: DEVTEAM'S AWS ACCOUNT (High, Growing with Spike)
   Pattern: Growing from $80 to $120 over 30 days
   Special: Spike on day 15 (forgot to stop VM) - jumps to $150
   - vm_cost: $50-80 (growing trend)
   - storage_cost: $5-8
   - database_cost: $25-35
============================================================================ */

-- First, insert base data with growth pattern
INSERT INTO `CostHistory` (`account_id`, `date`, `vm_cost`, `storage_cost`, `database_cost`, `total_cost`, `recorded_at`)
SELECT 
  (SELECT uca.`account_id` FROM `UserCloudAccount` uca 
   JOIN `User` u ON uca.`UID` = u.`UID`
   JOIN `CloudProvider` cp ON uca.`CPID` = cp.`CPID`
   WHERE u.`email` = 'team@devstartup.com' AND cp.`name` = 'AWS') AS account_id,
  DATE_SUB(CURDATE(), INTERVAL n DAY) AS date,
  -- VM cost grows from 50 to 80 over 30 days: 50 + (30 * (29-n)/29)
  ROUND(50 + (30 * (29 - n) / 29) + RAND() * 5, 2) AS vm_cost,
  ROUND(5 + RAND() * 3, 2) AS storage_cost,
  ROUND(25 + RAND() * 10, 2) AS database_cost,
  0.00 AS total_cost,
  DATE_SUB(CURDATE(), INTERVAL n DAY) AS recorded_at
FROM (
  SELECT 29 AS n UNION SELECT 28 UNION SELECT 27 UNION SELECT 26 UNION SELECT 25 
  UNION SELECT 24 UNION SELECT 23 UNION SELECT 22 UNION SELECT 21 UNION SELECT 20
  UNION SELECT 19 UNION SELECT 18 UNION SELECT 17 UNION SELECT 16 UNION SELECT 15
  UNION SELECT 14 UNION SELECT 13 UNION SELECT 12 UNION SELECT 11 UNION SELECT 10
  UNION SELECT 9 UNION SELECT 8 UNION SELECT 7 UNION SELECT 6 UNION SELECT 5
  UNION SELECT 4 UNION SELECT 3 UNION SELECT 2 UNION SELECT 1 UNION SELECT 0
) AS days;

-- Update total_cost for DevTeam's AWS
UPDATE `CostHistory` ch
JOIN `UserCloudAccount` uca ON ch.`account_id` = uca.`account_id`
JOIN `User` u ON uca.`UID` = u.`UID`
JOIN `CloudProvider` cp ON uca.`CPID` = cp.`CPID`
SET ch.`total_cost` = ch.`vm_cost` + ch.`storage_cost` + ch.`database_cost`
WHERE u.`email` = 'team@devstartup.com' AND cp.`name` = 'AWS';

-- Add the spike on day 15 (forgot to stop staging VM)
UPDATE `CostHistory` ch
JOIN `UserCloudAccount` uca ON ch.`account_id` = uca.`account_id`
JOIN `User` u ON uca.`UID` = u.`UID`
JOIN `CloudProvider` cp ON uca.`CPID` = cp.`CPID`
SET 
  ch.`vm_cost` = 110.00,
  ch.`storage_cost` = 8.00,
  ch.`database_cost` = 32.00,
  ch.`total_cost` = 150.00
WHERE u.`email` = 'team@devstartup.com' AND cp.`name` = 'AWS'
  AND ch.`date` = DATE_SUB(CURDATE(), INTERVAL 15 DAY);

/* ============================================================================
   SECTION 5: DEVTEAM'S AZURE ACCOUNT (Variable)
   Pattern: $15-25/day with variation
   - vm_cost: $10-18 (dev VM, variable usage)
   - storage_cost: $3-5 (blob storage)
   - database_cost: $0 (no Azure DB)
============================================================================ */

INSERT INTO `CostHistory` (`account_id`, `date`, `vm_cost`, `storage_cost`, `database_cost`, `total_cost`, `recorded_at`)
SELECT 
  (SELECT uca.`account_id` FROM `UserCloudAccount` uca 
   JOIN `User` u ON uca.`UID` = u.`UID`
   JOIN `CloudProvider` cp ON uca.`CPID` = cp.`CPID`
   WHERE u.`email` = 'team@devstartup.com' AND cp.`name` = 'Azure') AS account_id,
  DATE_SUB(CURDATE(), INTERVAL n DAY) AS date,
  ROUND(10 + RAND() * 8, 2) AS vm_cost,
  ROUND(3 + RAND() * 2, 2) AS storage_cost,
  0.00 AS database_cost,
  0.00 AS total_cost,
  DATE_SUB(CURDATE(), INTERVAL n DAY) AS recorded_at
FROM (
  SELECT 29 AS n UNION SELECT 28 UNION SELECT 27 UNION SELECT 26 UNION SELECT 25 
  UNION SELECT 24 UNION SELECT 23 UNION SELECT 22 UNION SELECT 21 UNION SELECT 20
  UNION SELECT 19 UNION SELECT 18 UNION SELECT 17 UNION SELECT 16 UNION SELECT 15
  UNION SELECT 14 UNION SELECT 13 UNION SELECT 12 UNION SELECT 11 UNION SELECT 10
  UNION SELECT 9 UNION SELECT 8 UNION SELECT 7 UNION SELECT 6 UNION SELECT 5
  UNION SELECT 4 UNION SELECT 3 UNION SELECT 2 UNION SELECT 1 UNION SELECT 0
) AS days;

-- Update total_cost for DevTeam's Azure
UPDATE `CostHistory` ch
JOIN `UserCloudAccount` uca ON ch.`account_id` = uca.`account_id`
JOIN `User` u ON uca.`UID` = u.`UID`
JOIN `CloudProvider` cp ON uca.`CPID` = cp.`CPID`
SET ch.`total_cost` = ch.`vm_cost` + ch.`storage_cost` + ch.`database_cost`
WHERE u.`email` = 'team@devstartup.com' AND cp.`name` = 'Azure';

/* ============================================================================
   SECTION 6: ALEX'S GCP ACCOUNT (Freelancer - Spiky/Variable)
   Pattern: $25-40/day with spikes when working on projects
   Spikes on: days 25, 20, 12, 5 (project deadlines)
   - vm_cost: $15-28 (variable based on project work)
   - database_cost: $8-12
   - storage_cost: $2-3
============================================================================ */

INSERT INTO `CostHistory` (`account_id`, `date`, `vm_cost`, `storage_cost`, `database_cost`, `total_cost`, `recorded_at`)
SELECT 
  (SELECT uca.`account_id` FROM `UserCloudAccount` uca 
   JOIN `User` u ON uca.`UID` = u.`UID`
   JOIN `CloudProvider` cp ON uca.`CPID` = cp.`CPID`
   WHERE u.`email` = 'alex.dev@freelance.com' AND cp.`name` = 'GCP') AS account_id,
  DATE_SUB(CURDATE(), INTERVAL n DAY) AS date,
  ROUND(15 + RAND() * 13, 2) AS vm_cost,
  ROUND(2 + RAND() * 1, 2) AS storage_cost,
  ROUND(8 + RAND() * 4, 2) AS database_cost,
  0.00 AS total_cost,
  DATE_SUB(CURDATE(), INTERVAL n DAY) AS recorded_at
FROM (
  SELECT 29 AS n UNION SELECT 28 UNION SELECT 27 UNION SELECT 26 UNION SELECT 25 
  UNION SELECT 24 UNION SELECT 23 UNION SELECT 22 UNION SELECT 21 UNION SELECT 20
  UNION SELECT 19 UNION SELECT 18 UNION SELECT 17 UNION SELECT 16 UNION SELECT 15
  UNION SELECT 14 UNION SELECT 13 UNION SELECT 12 UNION SELECT 11 UNION SELECT 10
  UNION SELECT 9 UNION SELECT 8 UNION SELECT 7 UNION SELECT 6 UNION SELECT 5
  UNION SELECT 4 UNION SELECT 3 UNION SELECT 2 UNION SELECT 1 UNION SELECT 0
) AS days;

-- Update total_cost for Alex's GCP
UPDATE `CostHistory` ch
JOIN `UserCloudAccount` uca ON ch.`account_id` = uca.`account_id`
JOIN `User` u ON uca.`UID` = u.`UID`
JOIN `CloudProvider` cp ON uca.`CPID` = cp.`CPID`
SET ch.`total_cost` = ch.`vm_cost` + ch.`storage_cost` + ch.`database_cost`
WHERE u.`email` = 'alex.dev@freelance.com' AND cp.`name` = 'GCP';

-- Add spikes on project deadline days (25, 20, 12, 5 days ago)
UPDATE `CostHistory` ch
JOIN `UserCloudAccount` uca ON ch.`account_id` = uca.`account_id`
JOIN `User` u ON uca.`UID` = u.`UID`
JOIN `CloudProvider` cp ON uca.`CPID` = cp.`CPID`
SET 
  ch.`vm_cost` = 35.00,
  ch.`database_cost` = 12.00,
  ch.`storage_cost` = 3.00,
  ch.`total_cost` = 50.00
WHERE u.`email` = 'alex.dev@freelance.com' AND cp.`name` = 'GCP'
  AND ch.`date` IN (
    DATE_SUB(CURDATE(), INTERVAL 25 DAY),
    DATE_SUB(CURDATE(), INTERVAL 20 DAY),
    DATE_SUB(CURDATE(), INTERVAL 12 DAY),
    DATE_SUB(CURDATE(), INTERVAL 5 DAY)
  );

/* ============================================================================
   SECTION 7: VERIFICATION QUERIES
============================================================================ */

-- Total cost history records
SELECT '=== TOTAL COST HISTORY RECORDS ===' AS 'Verification';
SELECT COUNT(*) AS total_records FROM `CostHistory`;

-- Records per account with monthly totals
SELECT '=== COST SUMMARY BY ACCOUNT ===' AS 'Verification';
SELECT 
  CONCAT(u.`name`, ' - ', cp.`name`) AS account_name,
  cp.`name` AS provider,
  u.`name` AS owner,
  COUNT(*) AS days,
  ROUND(SUM(ch.`total_cost`), 2) AS monthly_total,
  ROUND(AVG(ch.`total_cost`), 2) AS daily_average,
  ROUND(MIN(ch.`total_cost`), 2) AS min_daily,
  ROUND(MAX(ch.`total_cost`), 2) AS max_daily
FROM `CostHistory` ch
JOIN `UserCloudAccount` uca ON ch.`account_id` = uca.`account_id`
JOIN `User` u ON uca.`UID` = u.`UID`
JOIN `CloudProvider` cp ON uca.`CPID` = cp.`CPID`
GROUP BY uca.`account_id`, u.`name`, cp.`name`
ORDER BY monthly_total DESC;

-- Last 7 days daily totals
SELECT '=== LAST 7 DAYS - DAILY TOTALS (All Accounts) ===' AS 'Verification';
SELECT 
  `date`,
  ROUND(SUM(`total_cost`), 2) AS daily_total,
  COUNT(*) AS accounts_count
FROM `CostHistory`
WHERE `date` >= DATE_SUB(CURDATE(), INTERVAL 7 DAY)
GROUP BY `date`
ORDER BY `date` DESC;

-- Cost trend analysis (first week vs last week)
SELECT '=== COST TREND: FIRST WEEK vs LAST WEEK ===' AS 'Verification';
SELECT 
  CONCAT(u.`name`, ' - ', cp.`name`) AS account_name,
  ROUND(SUM(CASE WHEN ch.`date` BETWEEN DATE_SUB(CURDATE(), INTERVAL 29 DAY) 
                                     AND DATE_SUB(CURDATE(), INTERVAL 23 DAY) 
            THEN ch.`total_cost` ELSE 0 END), 2) AS first_week_cost,
  ROUND(SUM(CASE WHEN ch.`date` >= DATE_SUB(CURDATE(), INTERVAL 6 DAY) 
            THEN ch.`total_cost` ELSE 0 END), 2) AS last_week_cost,
  ROUND(
    (SUM(CASE WHEN ch.`date` >= DATE_SUB(CURDATE(), INTERVAL 6 DAY) 
         THEN ch.`total_cost` ELSE 0 END) -
     SUM(CASE WHEN ch.`date` BETWEEN DATE_SUB(CURDATE(), INTERVAL 29 DAY) 
                                  AND DATE_SUB(CURDATE(), INTERVAL 23 DAY) 
         THEN ch.`total_cost` ELSE 0 END)) /
    NULLIF(SUM(CASE WHEN ch.`date` BETWEEN DATE_SUB(CURDATE(), INTERVAL 29 DAY) 
                                        AND DATE_SUB(CURDATE(), INTERVAL 23 DAY) 
               THEN ch.`total_cost` ELSE 0 END), 0) * 100, 2
  ) AS growth_percentage
FROM `CostHistory` ch
JOIN `UserCloudAccount` uca ON ch.`account_id` = uca.`account_id`
JOIN `User` u ON uca.`UID` = u.`UID`
JOIN `CloudProvider` cp ON uca.`CPID` = cp.`CPID`
GROUP BY uca.`account_id`, u.`name`, cp.`name`
ORDER BY growth_percentage DESC;

-- Detect cost spikes (days where cost > 1.5x average)
SELECT '=== DETECTED COST SPIKES (> 1.5x Average) ===' AS 'Verification';
SELECT 
  CONCAT(u.`name`, ' - ', cp.`name`) AS account_name,
  ch.`date`,
  ch.`total_cost`,
  ROUND(avg_costs.avg_cost, 2) AS account_avg,
  ROUND(ch.`total_cost` / avg_costs.avg_cost, 2) AS spike_multiplier
FROM `CostHistory` ch
JOIN `UserCloudAccount` uca ON ch.`account_id` = uca.`account_id`
JOIN `User` u ON uca.`UID` = u.`UID`
JOIN `CloudProvider` cp ON uca.`CPID` = cp.`CPID`
JOIN (
  SELECT `account_id`, AVG(`total_cost`) AS avg_cost
  FROM `CostHistory`
  GROUP BY `account_id`
) avg_costs ON ch.`account_id` = avg_costs.`account_id`
WHERE ch.`total_cost` > avg_costs.avg_cost * 1.5
ORDER BY spike_multiplier DESC;

-- Cost breakdown by component
SELECT '=== COST BREAKDOWN BY COMPONENT (30-Day Total) ===' AS 'Verification';
SELECT 
  CONCAT(u.`name`, ' - ', cp.`name`) AS account_name,
  ROUND(SUM(ch.`vm_cost`), 2) AS total_vm_cost,
  ROUND(SUM(ch.`storage_cost`), 2) AS total_storage_cost,
  ROUND(SUM(ch.`database_cost`), 2) AS total_database_cost,
  ROUND(SUM(ch.`total_cost`), 2) AS grand_total,
  ROUND(SUM(ch.`vm_cost`) / SUM(ch.`total_cost`) * 100, 1) AS vm_pct,
  ROUND(SUM(ch.`storage_cost`) / SUM(ch.`total_cost`) * 100, 1) AS storage_pct,
  ROUND(SUM(ch.`database_cost`) / SUM(ch.`total_cost`) * 100, 1) AS db_pct
FROM `CostHistory` ch
JOIN `UserCloudAccount` uca ON ch.`account_id` = uca.`account_id`
JOIN `User` u ON uca.`UID` = u.`UID`
JOIN `CloudProvider` cp ON uca.`CPID` = cp.`CPID`
GROUP BY uca.`account_id`, u.`name`, cp.`name`
ORDER BY grand_total DESC;

-- Overall spending summary
SELECT '=== OVERALL SPENDING SUMMARY ===' AS 'Verification';
SELECT 
  COUNT(DISTINCT `account_id`) AS accounts,
  COUNT(*) AS total_records,
  ROUND(SUM(`total_cost`), 2) AS total_30day_spend,
  ROUND(AVG(`total_cost`), 2) AS avg_daily_cost_per_account,
  ROUND(SUM(`vm_cost`), 2) AS total_vm_spend,
  ROUND(SUM(`storage_cost`), 2) AS total_storage_spend,
  ROUND(SUM(`database_cost`), 2) AS total_database_spend
FROM `CostHistory`;

SELECT '=== PHASE 2E COMPLETED SUCCESSFULLY ===' AS 'Status';

/* ============================================================================
   END OF SCRIPT
   
   SUMMARY:
   - Added 30 days of cost history for all 6 cloud accounts
   - Total records: 180 (30 days × 6 accounts)
   
   COST PATTERNS IMPLEMENTED:
   
   1. Sarah's AWS (Student): 
      - Flat ~$8-12/day
      - No database costs
      - 30-day total: ~$280-360
   
   2. John's AWS (Small Business):
      - Stable ~$35-45/day
      - Balanced VM/DB costs
      - 30-day total: ~$1,050-1,350
   
   3. John's Azure (Database-Heavy):
      - Stable ~$28-32/day
      - 85% database costs
      - 30-day total: ~$840-960
   
   4. DevTeam's AWS (Startup - Growing):
      - Growing from $80 → $120/day
      - SPIKE on day 15: $150 (forgot to stop VM)
      - 30-day total: ~$2,850-3,300
   
   5. DevTeam's Azure (Dev/Test):
      - Variable $15-25/day
      - VM-heavy costs
      - 30-day total: ~$450-750
   
   6. Alex's GCP (Freelancer):
      - Spiky $25-40/day
      - SPIKES on project deadlines (days 25, 20, 12, 5)
      - 30-day total: ~$900-1,200
   
   ANOMALIES ADDED:
   - DevTeam AWS day 15: $150 spike (VM not stopped)
   - Alex GCP project spikes: $50 on deadline days
   
   NEXT STEPS:
   - Phase 3: Create stored procedures for cost analysis
   - Phase 4: Create views for reporting dashboards
   - Phase 5: Create triggers for cost alerts
============================================================================ */
