/* ============================================================================
   CLOUD SUBSCRIPTION EXPENSE OPTIMIZER (CSEO) DATABASE
   PHASE 2C: ADD USAGE METRICS FOR ALL RESOURCES
   ============================================================================
   
   PROJECT: DBMS Academic Project
   DATABASE: cseo_db
   VERSION: 1.0
   DATE: December 2024
   
   PURPOSE:
   This script adds usage metrics for all 20 resources to enable waste 
   detection and cost optimization recommendations. Metrics simulate 
   real-world CPU/Memory utilization patterns.
   
   PREREQUISITES:
   - Phase 1 (phase1_database_setup.sql) must be executed first
   - Phase 2A (phase2a_add_users.sql) must be executed first
   - Phase 2B (phase2b_add_resources.sql) must be executed first
   
   METRICS PATTERN:
   - RUNNING resources: High CPU (60-85%), High Memory (55-75%), Recently active
   - IDLE resources: Low CPU (0-8%), Low Memory (5-15%), Inactive for days
   - STOPPED resources: Zero CPU/Memory, Inactive for weeks
   
============================================================================ */

-- Select the database
USE `cseo_db`;

/* ============================================================================
   SECTION 0: CLEAR EXISTING METRICS (for idempotent reruns)
   This ensures we can rerun the script without duplicate data
============================================================================ */

-- Remove existing metrics to avoid duplicates on rerun
-- Using WHERE clause to satisfy Safe Update Mode
DELETE FROM `UsageMetrics` WHERE `metric_id` > 0;

/* ============================================================================
   SECTION 1: USAGE METRICS FOR PHASE 1 RESOURCES (John's Resources)
   These are the original 5 resources from Phase 1
============================================================================ */

/* ----------------------------------------------------------------------------
   Resource: web-server-01 (John's AWS VM - RUNNING)
   High utilization web server - actively serving traffic
---------------------------------------------------------------------------- */
INSERT INTO `UsageMetrics` (`resource_id`, `cpu_usage`, `memory_usage`, `last_active`, `checked_at`) VALUES
  (
    (SELECT `resource_id` FROM `Resources` WHERE `name` = 'web-server-01'),
    85.00,
    60.00,
    NOW(),
    NOW()
  );

/* ----------------------------------------------------------------------------
   Resource: backup-server (John's AWS VM - should be IDLE)
   Backup server with very low usage - WASTE CANDIDATE
---------------------------------------------------------------------------- */
INSERT INTO `UsageMetrics` (`resource_id`, `cpu_usage`, `memory_usage`, `last_active`, `checked_at`) VALUES
  (
    (SELECT `resource_id` FROM `Resources` WHERE `name` = 'backup-server'),
    5.00,
    10.00,
    DATE_SUB(NOW(), INTERVAL 2 DAY),
    NOW()
  );

/* ----------------------------------------------------------------------------
   Resource: log-bucket-2024 (John's AWS Storage - IDLE)
   Empty storage bucket - WASTE CANDIDATE
---------------------------------------------------------------------------- */
INSERT INTO `UsageMetrics` (`resource_id`, `cpu_usage`, `memory_usage`, `last_active`, `checked_at`) VALUES
  (
    (SELECT `resource_id` FROM `Resources` WHERE `name` = 'log-bucket-2024'),
    0.00,
    0.00,
    DATE_SUB(NOW(), INTERVAL 60 DAY),
    NOW()
  );

/* ----------------------------------------------------------------------------
   Resource: prod-sql-db (John's Azure Database - RUNNING)
   Production database with moderate-high utilization
---------------------------------------------------------------------------- */
INSERT INTO `UsageMetrics` (`resource_id`, `cpu_usage`, `memory_usage`, `last_active`, `checked_at`) VALUES
  (
    (SELECT `resource_id` FROM `Resources` WHERE `name` = 'prod-sql-db'),
    45.00,
    75.00,
    NOW(),
    NOW()
  );

/* ----------------------------------------------------------------------------
   Resource: db-backup-snap (John's Azure Snapshot - IDLE)
   Old snapshot not accessed recently - WASTE CANDIDATE
---------------------------------------------------------------------------- */
INSERT INTO `UsageMetrics` (`resource_id`, `cpu_usage`, `memory_usage`, `last_active`, `checked_at`) VALUES
  (
    (SELECT `resource_id` FROM `Resources` WHERE `name` = 'db-backup-snap'),
    0.00,
    0.00,
    DATE_SUB(NOW(), INTERVAL 30 DAY),
    NOW()
  );

/* ============================================================================
   SECTION 2: USAGE METRICS FOR SARAH'S RESOURCES (Student - AWS)
   2 resources from Phase 2B
============================================================================ */

/* ----------------------------------------------------------------------------
   Resource: t2-micro-webserver (Sarah's AWS VM - RUNNING)
   Small student VM with moderate usage for learning
---------------------------------------------------------------------------- */
INSERT INTO `UsageMetrics` (`resource_id`, `cpu_usage`, `memory_usage`, `last_active`, `checked_at`) VALUES
  (
    (SELECT `resource_id` FROM `Resources` WHERE `name` = 't2-micro-webserver'),
    62.00,
    55.00,
    NOW(),
    NOW()
  );

/* ----------------------------------------------------------------------------
   Resource: student-projects-bucket (Sarah's AWS Storage - RUNNING)
   Active storage for class projects
---------------------------------------------------------------------------- */
INSERT INTO `UsageMetrics` (`resource_id`, `cpu_usage`, `memory_usage`, `last_active`, `checked_at`) VALUES
  (
    (SELECT `resource_id` FROM `Resources` WHERE `name` = 'student-projects-bucket'),
    15.00,
    25.00,
    DATE_SUB(NOW(), INTERVAL 1 DAY),
    NOW()
  );

/* ============================================================================
   SECTION 3: USAGE METRICS FOR DEVTEAM'S AWS RESOURCES (Startup)
   5 AWS resources from Phase 2B
============================================================================ */

/* ----------------------------------------------------------------------------
   Resource: prod-api-server (DevTeam AWS VM - RUNNING)
   Main production API - high utilization
---------------------------------------------------------------------------- */
INSERT INTO `UsageMetrics` (`resource_id`, `cpu_usage`, `memory_usage`, `last_active`, `checked_at`) VALUES
  (
    (SELECT `resource_id` FROM `Resources` WHERE `name` = 'prod-api-server'),
    78.00,
    72.00,
    NOW(),
    NOW()
  );

/* ----------------------------------------------------------------------------
   Resource: staging-server (DevTeam AWS VM - STOPPED)
   Staging environment stopped - zero utilization
---------------------------------------------------------------------------- */
INSERT INTO `UsageMetrics` (`resource_id`, `cpu_usage`, `memory_usage`, `last_active`, `checked_at`) VALUES
  (
    (SELECT `resource_id` FROM `Resources` WHERE `name` = 'staging-server'),
    0.00,
    0.00,
    DATE_SUB(NOW(), INTERVAL 14 DAY),
    NOW()
  );

/* ----------------------------------------------------------------------------
   Resource: old-test-vm (DevTeam AWS VM - IDLE)
   Forgotten test VM - WASTE CANDIDATE
---------------------------------------------------------------------------- */
INSERT INTO `UsageMetrics` (`resource_id`, `cpu_usage`, `memory_usage`, `last_active`, `checked_at`) VALUES
  (
    (SELECT `resource_id` FROM `Resources` WHERE `name` = 'old-test-vm'),
    3.00,
    8.00,
    DATE_SUB(NOW(), INTERVAL 5 DAY),
    NOW()
  );

/* ----------------------------------------------------------------------------
   Resource: prod-postgres (DevTeam AWS Database - RUNNING)
   Production database - high utilization
---------------------------------------------------------------------------- */
INSERT INTO `UsageMetrics` (`resource_id`, `cpu_usage`, `memory_usage`, `last_active`, `checked_at`) VALUES
  (
    (SELECT `resource_id` FROM `Resources` WHERE `name` = 'prod-postgres'),
    65.00,
    80.00,
    NOW(),
    NOW()
  );

/* ----------------------------------------------------------------------------
   Resource: backup-storage (DevTeam AWS Storage - RUNNING)
   Backup storage - moderate usage during backup windows
---------------------------------------------------------------------------- */
INSERT INTO `UsageMetrics` (`resource_id`, `cpu_usage`, `memory_usage`, `last_active`, `checked_at`) VALUES
  (
    (SELECT `resource_id` FROM `Resources` WHERE `name` = 'backup-storage'),
    25.00,
    30.00,
    DATE_SUB(NOW(), INTERVAL 6 HOUR),
    NOW()
  );

/* ============================================================================
   SECTION 4: USAGE METRICS FOR DEVTEAM'S AZURE RESOURCES (Startup)
   3 Azure resources from Phase 2B
============================================================================ */

/* ----------------------------------------------------------------------------
   Resource: azure-dev-vm (DevTeam Azure VM - IDLE)
   Development VM not used recently - WASTE CANDIDATE
---------------------------------------------------------------------------- */
INSERT INTO `UsageMetrics` (`resource_id`, `cpu_usage`, `memory_usage`, `last_active`, `checked_at`) VALUES
  (
    (SELECT `resource_id` FROM `Resources` WHERE `name` = 'azure-dev-vm'),
    2.00,
    12.00,
    DATE_SUB(NOW(), INTERVAL 4 DAY),
    NOW()
  );

/* ----------------------------------------------------------------------------
   Resource: old-logs-blob (DevTeam Azure Storage - IDLE)
   Old log storage - not accessed in months - WASTE CANDIDATE
---------------------------------------------------------------------------- */
INSERT INTO `UsageMetrics` (`resource_id`, `cpu_usage`, `memory_usage`, `last_active`, `checked_at`) VALUES
  (
    (SELECT `resource_id` FROM `Resources` WHERE `name` = 'old-logs-blob'),
    0.00,
    5.00,
    DATE_SUB(NOW(), INTERVAL 45 DAY),
    NOW()
  );

/* ----------------------------------------------------------------------------
   Resource: db-backup-old (DevTeam Azure Snapshot - IDLE)
   Outdated database snapshot - WASTE CANDIDATE
---------------------------------------------------------------------------- */
INSERT INTO `UsageMetrics` (`resource_id`, `cpu_usage`, `memory_usage`, `last_active`, `checked_at`) VALUES
  (
    (SELECT `resource_id` FROM `Resources` WHERE `name` = 'db-backup-old'),
    0.00,
    0.00,
    DATE_SUB(NOW(), INTERVAL 60 DAY),
    NOW()
  );

/* ============================================================================
   SECTION 5: USAGE METRICS FOR ALEX'S GCP RESOURCES (Freelancer)
   5 GCP resources from Phase 2B
============================================================================ */

/* ----------------------------------------------------------------------------
   Resource: client-site-host (Alex GCP VM - RUNNING)
   Client website hosting - actively serving traffic
---------------------------------------------------------------------------- */
INSERT INTO `UsageMetrics` (`resource_id`, `cpu_usage`, `memory_usage`, `last_active`, `checked_at`) VALUES
  (
    (SELECT `resource_id` FROM `Resources` WHERE `name` = 'client-site-host'),
    72.00,
    65.00,
    NOW(),
    NOW()
  );

/* ----------------------------------------------------------------------------
   Resource: personal-dev-vm (Alex GCP VM - IDLE)
   Personal dev VM not used recently - WASTE CANDIDATE
---------------------------------------------------------------------------- */
INSERT INTO `UsageMetrics` (`resource_id`, `cpu_usage`, `memory_usage`, `last_active`, `checked_at`) VALUES
  (
    (SELECT `resource_id` FROM `Resources` WHERE `name` = 'personal-dev-vm'),
    4.00,
    10.00,
    DATE_SUB(NOW(), INTERVAL 3 DAY),
    NOW()
  );

/* ----------------------------------------------------------------------------
   Resource: project-files (Alex GCP Storage - RUNNING)
   Active project file storage
---------------------------------------------------------------------------- */
INSERT INTO `UsageMetrics` (`resource_id`, `cpu_usage`, `memory_usage`, `last_active`, `checked_at`) VALUES
  (
    (SELECT `resource_id` FROM `Resources` WHERE `name` = 'project-files'),
    18.00,
    22.00,
    DATE_SUB(NOW(), INTERVAL 2 HOUR),
    NOW()
  );

/* ----------------------------------------------------------------------------
   Resource: freelance-db (Alex GCP Database - RUNNING)
   Freelance project database - moderate-high usage
---------------------------------------------------------------------------- */
INSERT INTO `UsageMetrics` (`resource_id`, `cpu_usage`, `memory_usage`, `last_active`, `checked_at`) VALUES
  (
    (SELECT `resource_id` FROM `Resources` WHERE `name` = 'freelance-db'),
    58.00,
    68.00,
    NOW(),
    NOW()
  );

/* ----------------------------------------------------------------------------
   Resource: empty-bucket-old (Alex GCP Storage - IDLE)
   Empty old storage bucket - WASTE CANDIDATE
---------------------------------------------------------------------------- */
INSERT INTO `UsageMetrics` (`resource_id`, `cpu_usage`, `memory_usage`, `last_active`, `checked_at`) VALUES
  (
    (SELECT `resource_id` FROM `Resources` WHERE `name` = 'empty-bucket-old'),
    0.00,
    0.00,
    DATE_SUB(NOW(), INTERVAL 50 DAY),
    NOW()
  );

/* ============================================================================
   SECTION 6: VERIFICATION QUERIES
============================================================================ */

-- Total metrics count
SELECT '=== TOTAL USAGE METRICS ===' AS 'Verification';
SELECT COUNT(*) AS total_metrics FROM `UsageMetrics`;

-- All resources with their metrics
SELECT '=== RESOURCES WITH METRICS ===' AS 'Verification';
SELECT 
  r.`name` AS resource_name,
  r.`type`,
  r.`status`,
  um.`cpu_usage`,
  um.`memory_usage`,
  um.`last_active`,
  DATEDIFF(NOW(), um.`last_active`) AS days_since_active
FROM `Resources` r
JOIN `UsageMetrics` um ON r.`resource_id` = um.`resource_id`
ORDER BY r.`status`, um.`cpu_usage` DESC;

-- Activity level distribution
SELECT '=== ACTIVITY LEVEL DISTRIBUTION ===' AS 'Verification';
SELECT 
  CASE 
    WHEN `cpu_usage` < 10 THEN 'Idle (< 10% CPU)'
    WHEN `cpu_usage` >= 60 THEN 'Active (>= 60% CPU)'
    ELSE 'Moderate (10-59% CPU)'
  END AS activity_level,
  COUNT(*) AS resource_count
FROM `UsageMetrics`
GROUP BY 
  CASE 
    WHEN `cpu_usage` < 10 THEN 'Idle (< 10% CPU)'
    WHEN `cpu_usage` >= 60 THEN 'Active (>= 60% CPU)'
    ELSE 'Moderate (10-59% CPU)'
  END
ORDER BY resource_count DESC;

-- Resources by last active time
SELECT '=== RESOURCES BY LAST ACTIVE TIME ===' AS 'Verification';
SELECT 
  CASE 
    WHEN DATEDIFF(NOW(), `last_active`) = 0 THEN 'Active Today'
    WHEN DATEDIFF(NOW(), `last_active`) <= 7 THEN 'Active This Week'
    WHEN DATEDIFF(NOW(), `last_active`) <= 30 THEN 'Inactive 1-30 Days'
    ELSE 'Inactive 30+ Days'
  END AS activity_period,
  COUNT(*) AS resource_count
FROM `UsageMetrics`
GROUP BY 
  CASE 
    WHEN DATEDIFF(NOW(), `last_active`) = 0 THEN 'Active Today'
    WHEN DATEDIFF(NOW(), `last_active`) <= 7 THEN 'Active This Week'
    WHEN DATEDIFF(NOW(), `last_active`) <= 30 THEN 'Inactive 1-30 Days'
    ELSE 'Inactive 30+ Days'
  END
ORDER BY resource_count DESC;

-- Waste candidates summary (low CPU + inactive)
SELECT '=== WASTE CANDIDATES (Low CPU + Inactive) ===' AS 'Verification';
SELECT 
  r.`name` AS resource_name,
  r.`type`,
  r.`status`,
  um.`cpu_usage`,
  um.`memory_usage`,
  DATEDIFF(NOW(), um.`last_active`) AS days_inactive,
  r.`cost_per_hour`,
  ROUND(r.`cost_per_hour` * 24 * 30, 2) AS monthly_cost,
  u.`name` AS owner
FROM `Resources` r
JOIN `UsageMetrics` um ON r.`resource_id` = um.`resource_id`
JOIN `UserCloudAccount` uca ON r.`account_id` = uca.`account_id`
JOIN `User` u ON uca.`UID` = u.`UID`
WHERE um.`cpu_usage` < 10 
  AND DATEDIFF(NOW(), um.`last_active`) > 1
ORDER BY monthly_cost DESC;

-- Average CPU/Memory by resource status
SELECT '=== AVERAGE METRICS BY STATUS ===' AS 'Verification';
SELECT 
  r.`status`,
  COUNT(*) AS resource_count,
  ROUND(AVG(um.`cpu_usage`), 2) AS avg_cpu,
  ROUND(AVG(um.`memory_usage`), 2) AS avg_memory,
  ROUND(AVG(DATEDIFF(NOW(), um.`last_active`)), 1) AS avg_days_inactive
FROM `Resources` r
JOIN `UsageMetrics` um ON r.`resource_id` = um.`resource_id`
GROUP BY r.`status`
ORDER BY avg_cpu DESC;

SELECT '=== PHASE 2C COMPLETED SUCCESSFULLY ===' AS 'Status';

/* ============================================================================
   END OF SCRIPT
   
   SUMMARY:
   - Added usage metrics for all 20 resources
   - Metrics reflect actual resource status (running/idle/stopped)
   - Waste candidates identified by low CPU + days inactive
   
   METRICS BREAKDOWN:
   - Active (>=60% CPU): Production resources in use
   - Moderate (10-59% CPU): Resources with periodic usage
   - Idle (<10% CPU): Potential waste candidates
   
   WASTE CANDIDATES IDENTIFIED (Low CPU + Inactive):
   - backup-server (John) - 5% CPU, 2 days inactive
   - log-bucket-2024 (John) - 0% CPU, 60 days inactive
   - db-backup-snap (John) - 0% CPU, 30 days inactive
   - old-test-vm (DevTeam) - 3% CPU, 5 days inactive
   - azure-dev-vm (DevTeam) - 2% CPU, 4 days inactive
   - old-logs-blob (DevTeam) - 0% CPU, 45 days inactive
   - db-backup-old (DevTeam) - 0% CPU, 60 days inactive
   - personal-dev-vm (Alex) - 4% CPU, 3 days inactive
   - empty-bucket-old (Alex) - 0% CPU, 50 days inactive
   - staging-server (DevTeam) - 0% CPU, 14 days inactive (stopped)
   
   NEXT STEPS:
   - Phase 2D: Generate recommendations for waste candidates
   - Phase 3: Create stored procedures for automated analysis
============================================================================ */
