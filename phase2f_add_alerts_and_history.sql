/* ============================================================================
   CLOUD SUBSCRIPTION EXPENSE OPTIMIZER (CSEO) DATABASE
   PHASE 2F: ADD COST ALERTS AND OPTIMIZATION HISTORY
   ============================================================================
   
   PROJECT: DBMS Academic Project
   DATABASE: cseo_db
   VERSION: 1.0
   DATE: December 2024
   
   PURPOSE:
   This script adds cost alerts and optimization history records to 
   demonstrate the alert system and track actions taken on recommendations.
   
   PREREQUISITES:
   - Phase 1 (phase1_database_setup.sql) must be executed first
   - Phase 2A-2E must be executed first
   
   CONTENTS:
   - Part 1: 5 Cost Alerts (threshold exceeded, spike detected)
   - Part 2: 6 Optimization History records (actions taken)
   
============================================================================ */

-- Select the database
USE `cseo_db`;

/* ============================================================================
   SECTION 0: CLEAR EXISTING DATA (for idempotent reruns)
============================================================================ */

-- Remove existing alerts (except any from Phase 1)
DELETE FROM `CostAlerts` WHERE `alert_id` > 0;

-- Remove existing optimization history
DELETE FROM `OptimizationHistory` WHERE `history_id` > 0;

/* ============================================================================
   PART 1: COST ALERTS
   Add 5 alerts demonstrating threshold exceeded and spike detection
============================================================================ */

/* ----------------------------------------------------------------------------
   Alert 1: DevTeam AWS - Threshold Exceeded
   Daily cost exceeded $100 threshold (was $120)
---------------------------------------------------------------------------- */
INSERT INTO `CostAlerts` 
  (`UID`, `account_id`, `alert_type`, `threshold_amount`, `current_amount`, `message`, `created_at`)
VALUES
  (
    (SELECT `UID` FROM `User` WHERE `email` = 'team@devstartup.com'),
    (SELECT uca.`account_id` FROM `UserCloudAccount` uca 
     JOIN `User` u ON uca.`UID` = u.`UID`
     JOIN `CloudProvider` cp ON uca.`CPID` = cp.`CPID`
     WHERE u.`email` = 'team@devstartup.com' AND cp.`name` = 'AWS'),
    'threshold_exceeded',
    100.00,
    120.00,
    'Your AWS daily cost exceeded $100 threshold. Current daily spend: $120.00. Consider reviewing active resources.',
    DATE_SUB(NOW(), INTERVAL 1 DAY)
  );

/* ----------------------------------------------------------------------------
   Alert 2: DevTeam AWS - Spike Detected (Day 15 incident)
   Cost spiked 35% due to forgotten staging VM
---------------------------------------------------------------------------- */
INSERT INTO `CostAlerts` 
  (`UID`, `account_id`, `alert_type`, `threshold_amount`, `current_amount`, `message`, `created_at`)
VALUES
  (
    (SELECT `UID` FROM `User` WHERE `email` = 'team@devstartup.com'),
    (SELECT uca.`account_id` FROM `UserCloudAccount` uca 
     JOIN `User` u ON uca.`UID` = u.`UID`
     JOIN `CloudProvider` cp ON uca.`CPID` = cp.`CPID`
     WHERE u.`email` = 'team@devstartup.com' AND cp.`name` = 'AWS'),
    'spike_detected',
    NULL,
    150.00,
    'Cost spike detected: 35% increase from previous day ($110 → $150). Check for forgotten running resources.',
    DATE_SUB(NOW(), INTERVAL 15 DAY)
  );

/* ----------------------------------------------------------------------------
   Alert 3: Alex GCP - Threshold Exceeded
   Daily cost exceeded $30 threshold during project deadline
---------------------------------------------------------------------------- */
INSERT INTO `CostAlerts` 
  (`UID`, `account_id`, `alert_type`, `threshold_amount`, `current_amount`, `message`, `created_at`)
VALUES
  (
    (SELECT `UID` FROM `User` WHERE `email` = 'alex.dev@freelance.com'),
    (SELECT uca.`account_id` FROM `UserCloudAccount` uca 
     JOIN `User` u ON uca.`UID` = u.`UID`
     JOIN `CloudProvider` cp ON uca.`CPID` = cp.`CPID`
     WHERE u.`email` = 'alex.dev@freelance.com' AND cp.`name` = 'GCP'),
    'threshold_exceeded',
    30.00,
    38.00,
    'Your GCP cost exceeded $30 threshold. Current spend: $38.00. Review if additional resources are still needed.',
    DATE_SUB(NOW(), INTERVAL 3 DAY)
  );

/* ----------------------------------------------------------------------------
   Alert 4: John - Threshold Exceeded (Monthly Projection)
   Monthly cost projection exceeds budget
---------------------------------------------------------------------------- */
INSERT INTO `CostAlerts` 
  (`UID`, `account_id`, `alert_type`, `threshold_amount`, `current_amount`, `message`, `created_at`)
VALUES
  (
    (SELECT `UID` FROM `User` WHERE `email` = 'john.doe@example.com'),
    (SELECT uca.`account_id` FROM `UserCloudAccount` uca 
     JOIN `User` u ON uca.`UID` = u.`UID`
     JOIN `CloudProvider` cp ON uca.`CPID` = cp.`CPID`
     WHERE u.`email` = 'john.doe@example.com' AND cp.`name` = 'AWS'),
    'threshold_exceeded',
    100.00,
    125.00,
    'Your monthly cost projection exceeds budget. Projected: $1,250/month vs Budget: $1,000/month.',
    DATE_SUB(NOW(), INTERVAL 7 DAY)
  );

/* ----------------------------------------------------------------------------
   Alert 5: Sarah AWS - Spike Detected
   Unusual 25% cost increase for student account
---------------------------------------------------------------------------- */
INSERT INTO `CostAlerts` 
  (`UID`, `account_id`, `alert_type`, `threshold_amount`, `current_amount`, `message`, `created_at`)
VALUES
  (
    (SELECT `UID` FROM `User` WHERE `email` = 'sarah.student@university.edu'),
    (SELECT uca.`account_id` FROM `UserCloudAccount` uca 
     JOIN `User` u ON uca.`UID` = u.`UID`
     JOIN `CloudProvider` cp ON uca.`CPID` = cp.`CPID`
     WHERE u.`email` = 'sarah.student@university.edu' AND cp.`name` = 'AWS'),
    'spike_detected',
    NULL,
    12.50,
    'Unusual cost increase detected: 25% spike from average. Daily cost: $12.50 vs Average: $10.00.',
    DATE_SUB(NOW(), INTERVAL 2 DAY)
  );

/* ============================================================================
   PART 2: OPTIMIZATION HISTORY
   Add 6 records showing actions taken on recommendations
============================================================================ */

/* ----------------------------------------------------------------------------
   History 1: John stopped 'backup-server'
   Applied the recommendation to stop idle backup server
---------------------------------------------------------------------------- */
INSERT INTO `OptimizationHistory` 
  (`resource_id`, `rec_id`, `action_taken`, `savings_achieved`, `applied_by`, `applied_at`)
VALUES
  (
    (SELECT `resource_id` FROM `Resources` WHERE `name` = 'backup-server'),
    (SELECT `rec_id` FROM `Recommendations` WHERE `resource_id` = 
      (SELECT `resource_id` FROM `Resources` WHERE `name` = 'backup-server') LIMIT 1),
    'stopped',
    540.00,
    (SELECT `UID` FROM `User` WHERE `email` = 'john.doe@example.com'),
    DATE_SUB(NOW(), INTERVAL 10 DAY)
  );

/* ----------------------------------------------------------------------------
   History 2: DevTeam deleted 'db-backup-old' snapshot
   Cleaned up old Azure snapshot
---------------------------------------------------------------------------- */
INSERT INTO `OptimizationHistory` 
  (`resource_id`, `rec_id`, `action_taken`, `savings_achieved`, `applied_by`, `applied_at`)
VALUES
  (
    (SELECT `resource_id` FROM `Resources` WHERE `name` = 'db-backup-old'),
    (SELECT `rec_id` FROM `Recommendations` WHERE `resource_id` = 
      (SELECT `resource_id` FROM `Resources` WHERE `name` = 'db-backup-old') LIMIT 1),
    'deleted',
    7.30,
    (SELECT `UID` FROM `User` WHERE `email` = 'team@devstartup.com'),
    DATE_SUB(NOW(), INTERVAL 8 DAY)
  );

/* ----------------------------------------------------------------------------
   History 3: Alex stopped 'personal-dev-vm'
   Stopped idle development VM to save costs
---------------------------------------------------------------------------- */
INSERT INTO `OptimizationHistory` 
  (`resource_id`, `rec_id`, `action_taken`, `savings_achieved`, `applied_by`, `applied_at`)
VALUES
  (
    (SELECT `resource_id` FROM `Resources` WHERE `name` = 'personal-dev-vm'),
    (SELECT `rec_id` FROM `Recommendations` WHERE `resource_id` = 
      (SELECT `resource_id` FROM `Resources` WHERE `name` = 'personal-dev-vm') LIMIT 1),
    'stopped',
    255.50,
    (SELECT `UID` FROM `User` WHERE `email` = 'alex.dev@freelance.com'),
    DATE_SUB(NOW(), INTERVAL 5 DAY)
  );

/* ----------------------------------------------------------------------------
   History 4: Alex deleted 'empty-bucket-old'
   Cleaned up empty storage bucket
---------------------------------------------------------------------------- */
INSERT INTO `OptimizationHistory` 
  (`resource_id`, `rec_id`, `action_taken`, `savings_achieved`, `applied_by`, `applied_at`)
VALUES
  (
    (SELECT `resource_id` FROM `Resources` WHERE `name` = 'empty-bucket-old'),
    (SELECT `rec_id` FROM `Recommendations` WHERE `resource_id` = 
      (SELECT `resource_id` FROM `Resources` WHERE `name` = 'empty-bucket-old') LIMIT 1),
    'deleted',
    14.60,
    (SELECT `UID` FROM `User` WHERE `email` = 'alex.dev@freelance.com'),
    DATE_SUB(NOW(), INTERVAL 12 DAY)
  );

/* ----------------------------------------------------------------------------
   History 5: John downsized 'web-server-01'
   Downsized VM during off-peak hours (hypothetical optimization)
---------------------------------------------------------------------------- */
INSERT INTO `OptimizationHistory` 
  (`resource_id`, `rec_id`, `action_taken`, `savings_achieved`, `applied_by`, `applied_at`)
VALUES
  (
    (SELECT `resource_id` FROM `Resources` WHERE `name` = 'web-server-01'),
    NULL,  -- No specific recommendation, proactive optimization
    'downgraded',
    180.00,
    (SELECT `UID` FROM `User` WHERE `email` = 'john.doe@example.com'),
    DATE_SUB(NOW(), INTERVAL 20 DAY)
  );

/* ----------------------------------------------------------------------------
   History 6: DevTeam stopped 'staging-server'
   Stopped staging server that was left running
---------------------------------------------------------------------------- */
INSERT INTO `OptimizationHistory` 
  (`resource_id`, `rec_id`, `action_taken`, `savings_achieved`, `applied_by`, `applied_at`)
VALUES
  (
    (SELECT `resource_id` FROM `Resources` WHERE `name` = 'staging-server'),
    (SELECT `rec_id` FROM `Recommendations` WHERE `resource_id` = 
      (SELECT `resource_id` FROM `Resources` WHERE `name` = 'staging-server') LIMIT 1),
    'stopped',
    365.00,
    (SELECT `UID` FROM `User` WHERE `email` = 'team@devstartup.com'),
    DATE_SUB(NOW(), INTERVAL 14 DAY)
  );

/* ============================================================================
   SECTION 3: UPDATE RECOMMENDATION STATUS
   Mark recommendations as 'applied' for those that have been acted upon
============================================================================ */

-- Update status of applied recommendations
UPDATE `Recommendations` r
SET r.`status` = 'applied'
WHERE r.`rec_id` IN (
  SELECT oh.`rec_id` FROM `OptimizationHistory` oh WHERE oh.`rec_id` IS NOT NULL
);

/* ============================================================================
   SECTION 4: VERIFICATION QUERIES
============================================================================ */

-- Total alerts count
SELECT '=== TOTAL COST ALERTS ===' AS 'Verification';
SELECT COUNT(*) AS total_alerts FROM `CostAlerts`;

-- All alerts with user details
SELECT '=== ALL COST ALERTS ===' AS 'Verification';
SELECT 
  u.`name` AS user_name,
  cp.`name` AS provider,
  ca.`alert_type`,
  ca.`threshold_amount`,
  ca.`current_amount`,
  ca.`message`,
  ca.`created_at`
FROM `CostAlerts` ca
JOIN `User` u ON ca.`UID` = u.`UID`
JOIN `UserCloudAccount` uca ON ca.`account_id` = uca.`account_id`
JOIN `CloudProvider` cp ON uca.`CPID` = cp.`CPID`
ORDER BY ca.`created_at` DESC;

-- Alerts by type
SELECT '=== ALERTS BY TYPE ===' AS 'Verification';
SELECT 
  `alert_type`,
  COUNT(*) AS alert_count,
  ROUND(AVG(`current_amount`), 2) AS avg_amount
FROM `CostAlerts`
GROUP BY `alert_type`;

-- Total optimization history count
SELECT '=== TOTAL OPTIMIZATION HISTORY ===' AS 'Verification';
SELECT COUNT(*) AS total_optimizations FROM `OptimizationHistory`;

-- All optimization history with details
SELECT '=== ALL OPTIMIZATION HISTORY ===' AS 'Verification';
SELECT 
  u.`name` AS applied_by,
  r.`name` AS resource_name,
  r.`type` AS resource_type,
  oh.`action_taken`,
  oh.`savings_achieved`,
  oh.`applied_at`
FROM `OptimizationHistory` oh
JOIN `User` u ON oh.`applied_by` = u.`UID`
JOIN `Resources` r ON oh.`resource_id` = r.`resource_id`
ORDER BY oh.`applied_at` DESC;

-- Total savings by user
SELECT '=== TOTAL SAVINGS BY USER ===' AS 'Verification';
SELECT 
  u.`name` AS user_name,
  COUNT(oh.`history_id`) AS optimizations_applied,
  ROUND(SUM(oh.`savings_achieved`), 2) AS total_savings
FROM `OptimizationHistory` oh
JOIN `User` u ON oh.`applied_by` = u.`UID`
GROUP BY u.`UID`, u.`name`
ORDER BY total_savings DESC;

-- Savings by action type
SELECT '=== SAVINGS BY ACTION TYPE ===' AS 'Verification';
SELECT 
  `action_taken`,
  COUNT(*) AS action_count,
  ROUND(SUM(`savings_achieved`), 2) AS total_savings
FROM `OptimizationHistory`
GROUP BY `action_taken`
ORDER BY total_savings DESC;

-- Recommendations status summary
SELECT '=== RECOMMENDATION STATUS SUMMARY ===' AS 'Verification';
SELECT 
  `status`,
  COUNT(*) AS count,
  ROUND(SUM(`potential_savings`), 2) AS total_potential_savings
FROM `Recommendations`
GROUP BY `status`;

-- Overall summary
SELECT '=== PHASE 2 COMPLETE - OVERALL SUMMARY ===' AS 'Status';
SELECT 
  (SELECT COUNT(*) FROM `User`) AS total_users,
  (SELECT COUNT(*) FROM `UserCloudAccount`) AS total_accounts,
  (SELECT COUNT(*) FROM `Resources`) AS total_resources,
  (SELECT COUNT(*) FROM `UsageMetrics`) AS usage_metrics,
  (SELECT COUNT(*) FROM `Recommendations`) AS recommendations,
  (SELECT COUNT(*) FROM `CostHistory`) AS cost_history_records,
  (SELECT COUNT(*) FROM `CostAlerts`) AS alerts,
  (SELECT COUNT(*) FROM `OptimizationHistory`) AS optimizations_applied;

-- Total savings achieved
SELECT '=== TOTAL SAVINGS ACHIEVED ===' AS 'Verification';
SELECT 
  ROUND(SUM(`savings_achieved`), 2) AS monthly_savings_achieved,
  ROUND(SUM(`savings_achieved`) * 12, 2) AS annual_savings_achieved
FROM `OptimizationHistory`;

SELECT '=== PHASE 2F COMPLETED SUCCESSFULLY ===' AS 'Status';
SELECT '=== ALL PHASE 2 DATA POPULATION COMPLETE ===' AS 'Final Status';

/* ============================================================================
   END OF SCRIPT
   
   SUMMARY:
   
   PART 1 - COST ALERTS (5 total):
   1. DevTeam AWS - Threshold exceeded ($120 > $100)
   2. DevTeam AWS - Spike detected (35% increase to $150)
   3. Alex GCP - Threshold exceeded ($38 > $30)
   4. John AWS - Monthly projection exceeds budget
   5. Sarah AWS - 25% spike detected ($12.50)
   
   PART 2 - OPTIMIZATION HISTORY (6 total):
   1. John stopped backup-server - $540.00 saved
   2. DevTeam deleted db-backup-old - $7.30 saved
   3. Alex stopped personal-dev-vm - $255.50 saved
   4. Alex deleted empty-bucket-old - $14.60 saved
   5. John downsized web-server-01 - $180.00 saved
   6. DevTeam stopped staging-server - $365.00 saved
   
   TOTAL SAVINGS ACHIEVED: $1,362.40/month (~$16,349/year)
   
   PHASE 2 COMPLETE DATA SUMMARY:
   - Users: 4 (John, Sarah, DevTeam, Alex)
   - Cloud Accounts: 6 (AWS, Azure, GCP)
   - Resources: 20 (VMs, Storage, Databases, Snapshots)
   - Usage Metrics: 20 (one per resource)
   - Recommendations: 12 (stop, delete, resize)
   - Cost History: 180 records (30 days × 6 accounts)
   - Alerts: 5 (threshold exceeded, spike detected)
   - Optimizations Applied: 6
   
   NEXT STEPS:
   - Phase 3: Create stored procedures for automated analysis
   - Phase 4: Create views for reporting dashboards
   - Phase 5: Create triggers for real-time alerts
============================================================================ */
