/* ============================================================================
   CLOUD SUBSCRIPTION EXPENSE OPTIMIZER (CSEO) DATABASE
   PHASE 2B: ADD CLOUD RESOURCES FOR NEW USERS
   ============================================================================
   
   PROJECT: DBMS Academic Project
   DATABASE: cseo_db
   VERSION: 1.0
   DATE: December 2024
   
   PURPOSE:
   This script adds 15 new cloud resources for users added in Phase 2A.
   Resources include VMs, Storage, Databases, and Snapshots across 
   AWS, Azure, and GCP with varied statuses (running, stopped, idle).
   
   PREREQUISITES:
   - Phase 1 (phase1_database_setup.sql) must be executed first
   - Phase 2A (phase2a_add_users.sql) must be executed first
   
   NEW RESOURCES:
   - Sarah (Student):  2 resources (AWS free tier)
   - DevTeam (Startup): 8 resources (AWS + Azure)
   - Alex (Freelancer): 5 resources (GCP)
   
============================================================================ */

-- Select the database
USE `cseo_db`;

/* ============================================================================
   SECTION 1: RESOURCES FOR SARAH STUDENT (AWS - Free Tier)
   Profile: University student with minimal resources
   Account: AWS (account_id from subquery)
============================================================================ */

/* ----------------------------------------------------------------------------
   Resource 1: t2-micro-webserver
   Small VM for learning and class projects
---------------------------------------------------------------------------- */
INSERT INTO `Resources` (`account_id`, `CPID`, `name`, `type`, `region`, `status`, `cost_per_hour`, `created_at`) VALUES
  (
    (SELECT `account_id` FROM `UserCloudAccount` 
     WHERE `UID` = (SELECT `UID` FROM `User` WHERE `email` = 'sarah.student@university.edu') 
     AND `CPID` = (SELECT `CPID` FROM `CloudProvider` WHERE `name` = 'AWS')),
    (SELECT `CPID` FROM `CloudProvider` WHERE `name` = 'AWS'),
    't2-micro-webserver',
    'VM',
    'us-east-1',
    'running',
    0.0100,
    DATE_SUB(NOW(), INTERVAL 7 DAY)
  );

/* ----------------------------------------------------------------------------
   Resource 2: student-projects-bucket
   S3 bucket for storing class project files
---------------------------------------------------------------------------- */
INSERT INTO `Resources` (`account_id`, `CPID`, `name`, `type`, `region`, `status`, `cost_per_hour`, `created_at`) VALUES
  (
    (SELECT `account_id` FROM `UserCloudAccount` 
     WHERE `UID` = (SELECT `UID` FROM `User` WHERE `email` = 'sarah.student@university.edu') 
     AND `CPID` = (SELECT `CPID` FROM `CloudProvider` WHERE `name` = 'AWS')),
    (SELECT `CPID` FROM `CloudProvider` WHERE `name` = 'AWS'),
    'student-projects-bucket',
    'Storage',
    'us-east-1',
    'running',
    0.0200,
    DATE_SUB(NOW(), INTERVAL 14 DAY)
  );

/* ============================================================================
   SECTION 2: RESOURCES FOR DEVTEAM STARTUP (AWS Account)
   Profile: Growing startup with production and test environments
   Account: AWS (account_id from subquery)
============================================================================ */

/* ----------------------------------------------------------------------------
   Resource 3: prod-api-server
   Main production API server - high utilization
---------------------------------------------------------------------------- */
INSERT INTO `Resources` (`account_id`, `CPID`, `name`, `type`, `region`, `status`, `cost_per_hour`, `created_at`) VALUES
  (
    (SELECT `account_id` FROM `UserCloudAccount` 
     WHERE `UID` = (SELECT `UID` FROM `User` WHERE `email` = 'team@devstartup.com') 
     AND `CPID` = (SELECT `CPID` FROM `CloudProvider` WHERE `name` = 'AWS')),
    (SELECT `CPID` FROM `CloudProvider` WHERE `name` = 'AWS'),
    'prod-api-server',
    'VM',
    'us-east-1',
    'running',
    1.2000,
    DATE_SUB(NOW(), INTERVAL 3 DAY)
  );

/* ----------------------------------------------------------------------------
   Resource 4: staging-server
   Staging environment - currently stopped (not in use)
---------------------------------------------------------------------------- */
INSERT INTO `Resources` (`account_id`, `CPID`, `name`, `type`, `region`, `status`, `cost_per_hour`, `created_at`) VALUES
  (
    (SELECT `account_id` FROM `UserCloudAccount` 
     WHERE `UID` = (SELECT `UID` FROM `User` WHERE `email` = 'team@devstartup.com') 
     AND `CPID` = (SELECT `CPID` FROM `CloudProvider` WHERE `name` = 'AWS')),
    (SELECT `CPID` FROM `CloudProvider` WHERE `name` = 'AWS'),
    'staging-server',
    'VM',
    'us-west-2',
    'stopped',
    0.5000,
    DATE_SUB(NOW(), INTERVAL 21 DAY)
  );

/* ----------------------------------------------------------------------------
   Resource 5: old-test-vm
   Old test VM - idle and likely forgotten (WASTE CANDIDATE)
---------------------------------------------------------------------------- */
INSERT INTO `Resources` (`account_id`, `CPID`, `name`, `type`, `region`, `status`, `cost_per_hour`, `created_at`) VALUES
  (
    (SELECT `account_id` FROM `UserCloudAccount` 
     WHERE `UID` = (SELECT `UID` FROM `User` WHERE `email` = 'team@devstartup.com') 
     AND `CPID` = (SELECT `CPID` FROM `CloudProvider` WHERE `name` = 'AWS')),
    (SELECT `CPID` FROM `CloudProvider` WHERE `name` = 'AWS'),
    'old-test-vm',
    'VM',
    'us-west-2',
    'idle',
    0.7500,
    DATE_SUB(NOW(), INTERVAL 60 DAY)
  );

/* ----------------------------------------------------------------------------
   Resource 6: prod-postgres
   Production PostgreSQL database - critical resource
---------------------------------------------------------------------------- */
INSERT INTO `Resources` (`account_id`, `CPID`, `name`, `type`, `region`, `status`, `cost_per_hour`, `created_at`) VALUES
  (
    (SELECT `account_id` FROM `UserCloudAccount` 
     WHERE `UID` = (SELECT `UID` FROM `User` WHERE `email` = 'team@devstartup.com') 
     AND `CPID` = (SELECT `CPID` FROM `CloudProvider` WHERE `name` = 'AWS')),
    (SELECT `CPID` FROM `CloudProvider` WHERE `name` = 'AWS'),
    'prod-postgres',
    'Database',
    'us-east-1',
    'running',
    1.5000,
    DATE_SUB(NOW(), INTERVAL 5 DAY)
  );

/* ----------------------------------------------------------------------------
   Resource 7: backup-storage
   S3 bucket for database and application backups
---------------------------------------------------------------------------- */
INSERT INTO `Resources` (`account_id`, `CPID`, `name`, `type`, `region`, `status`, `cost_per_hour`, `created_at`) VALUES
  (
    (SELECT `account_id` FROM `UserCloudAccount` 
     WHERE `UID` = (SELECT `UID` FROM `User` WHERE `email` = 'team@devstartup.com') 
     AND `CPID` = (SELECT `CPID` FROM `CloudProvider` WHERE `name` = 'AWS')),
    (SELECT `CPID` FROM `CloudProvider` WHERE `name` = 'AWS'),
    'backup-storage',
    'Storage',
    'us-east-1',
    'running',
    0.0500,
    DATE_SUB(NOW(), INTERVAL 10 DAY)
  );

/* ============================================================================
   SECTION 3: RESOURCES FOR DEVTEAM STARTUP (Azure Account)
   Profile: Secondary cloud for specific services and DR
   Account: Azure (account_id from subquery)
============================================================================ */

/* ----------------------------------------------------------------------------
   Resource 8: azure-dev-vm
   Development VM on Azure - currently idle (WASTE CANDIDATE)
---------------------------------------------------------------------------- */
INSERT INTO `Resources` (`account_id`, `CPID`, `name`, `type`, `region`, `status`, `cost_per_hour`, `created_at`) VALUES
  (
    (SELECT `account_id` FROM `UserCloudAccount` 
     WHERE `UID` = (SELECT `UID` FROM `User` WHERE `email` = 'team@devstartup.com') 
     AND `CPID` = (SELECT `CPID` FROM `CloudProvider` WHERE `name` = 'Azure')),
    (SELECT `CPID` FROM `CloudProvider` WHERE `name` = 'Azure'),
    'azure-dev-vm',
    'VM',
    'eastus',
    'idle',
    0.6000,
    DATE_SUB(NOW(), INTERVAL 45 DAY)
  );

/* ----------------------------------------------------------------------------
   Resource 9: old-logs-blob
   Azure blob storage with old log files - idle (WASTE CANDIDATE)
---------------------------------------------------------------------------- */
INSERT INTO `Resources` (`account_id`, `CPID`, `name`, `type`, `region`, `status`, `cost_per_hour`, `created_at`) VALUES
  (
    (SELECT `account_id` FROM `UserCloudAccount` 
     WHERE `UID` = (SELECT `UID` FROM `User` WHERE `email` = 'team@devstartup.com') 
     AND `CPID` = (SELECT `CPID` FROM `CloudProvider` WHERE `name` = 'Azure')),
    (SELECT `CPID` FROM `CloudProvider` WHERE `name` = 'Azure'),
    'old-logs-blob',
    'Storage',
    'eastus',
    'idle',
    0.0300,
    DATE_SUB(NOW(), INTERVAL 75 DAY)
  );

/* ----------------------------------------------------------------------------
   Resource 10: db-backup-old
   Old database snapshot - idle and outdated (WASTE CANDIDATE)
---------------------------------------------------------------------------- */
INSERT INTO `Resources` (`account_id`, `CPID`, `name`, `type`, `region`, `status`, `cost_per_hour`, `created_at`) VALUES
  (
    (SELECT `account_id` FROM `UserCloudAccount` 
     WHERE `UID` = (SELECT `UID` FROM `User` WHERE `email` = 'team@devstartup.com') 
     AND `CPID` = (SELECT `CPID` FROM `CloudProvider` WHERE `name` = 'Azure')),
    (SELECT `CPID` FROM `CloudProvider` WHERE `name` = 'Azure'),
    'db-backup-old',
    'Snapshot',
    'eastus',
    'idle',
    0.0200,
    DATE_SUB(NOW(), INTERVAL 90 DAY)
  );

/* ============================================================================
   SECTION 4: RESOURCES FOR ALEX FREELANCE (GCP Account)
   Profile: Freelancer with client and personal projects
   Account: GCP (account_id from subquery)
============================================================================ */

/* ---------------------------------------------------------------------------  -
   Resource 11: client-site-host
   VM hosting client's website - actively used
---------------------------------------------------------------------------- */
INSERT INTO `Resources` (`account_id`, `CPID`, `name`, `type`, `region`, `status`, `cost_per_hour`, `created_at`) VALUES
  (
    (SELECT `account_id` FROM `UserCloudAccount` 
     WHERE `UID` = (SELECT `UID` FROM `User` WHERE `email` = 'alex.dev@freelance.com') 
     AND `CPID` = (SELECT `CPID` FROM `CloudProvider` WHERE `name` = 'GCP')),
    (SELECT `CPID` FROM `CloudProvider` WHERE `name` = 'GCP'),
    'client-site-host',
    'VM',
    'us-central1',
    'running',
    0.4000,
    DATE_SUB(NOW(), INTERVAL 2 DAY)
  );

/* ----------------------------------------------------------------------------
   Resource 12: personal-dev-vm
   Personal development VM - idle when not working (WASTE CANDIDATE)
---------------------------------------------------------------------------- */
INSERT INTO `Resources` (`account_id`, `CPID`, `name`, `type`, `region`, `status`, `cost_per_hour`, `created_at`) VALUES
  (
    (SELECT `account_id` FROM `UserCloudAccount` 
     WHERE `UID` = (SELECT `UID` FROM `User` WHERE `email` = 'alex.dev@freelance.com') 
     AND `CPID` = (SELECT `CPID` FROM `CloudProvider` WHERE `name` = 'GCP')),
    (SELECT `CPID` FROM `CloudProvider` WHERE `name` = 'GCP'),
    'personal-dev-vm',
    'VM',
    'us-central1',
    'idle',
    0.3000,
    DATE_SUB(NOW(), INTERVAL 35 DAY)
  );

/* ----------------------------------------------------------------------------
   Resource 13: project-files
   Cloud storage for active project files
---------------------------------------------------------------------------- */
INSERT INTO `Resources` (`account_id`, `CPID`, `name`, `type`, `region`, `status`, `cost_per_hour`, `created_at`) VALUES
  (
    (SELECT `account_id` FROM `UserCloudAccount` 
     WHERE `UID` = (SELECT `UID` FROM `User` WHERE `email` = 'alex.dev@freelance.com') 
     AND `CPID` = (SELECT `CPID` FROM `CloudProvider` WHERE `name` = 'GCP')),
    (SELECT `CPID` FROM `CloudProvider` WHERE `name` = 'GCP'),
    'project-files',
    'Storage',
    'us-central1',
    'running',
    0.0200,
    DATE_SUB(NOW(), INTERVAL 8 DAY)
  );

/* ----------------------------------------------------------------------------
   Resource 14: freelance-db
   Cloud SQL database for freelance projects
---------------------------------------------------------------------------- */
INSERT INTO `Resources` (`account_id`, `CPID`, `name`, `type`, `region`, `status`, `cost_per_hour`, `created_at`) VALUES
  (
    (SELECT `account_id` FROM `UserCloudAccount` 
     WHERE `UID` = (SELECT `UID` FROM `User` WHERE `email` = 'alex.dev@freelance.com') 
     AND `CPID` = (SELECT `CPID` FROM `CloudProvider` WHERE `name` = 'GCP')),
    (SELECT `CPID` FROM `CloudProvider` WHERE `name` = 'GCP'),
    'freelance-db',
    'Database',
    'us-central1',
    'running',
    0.8000,
    DATE_SUB(NOW(), INTERVAL 4 DAY)
  );

/* ----------------------------------------------------------------------------
   Resource 15: empty-bucket-old
   Old storage bucket - empty and idle (WASTE CANDIDATE)
---------------------------------------------------------------------------- */
INSERT INTO `Resources` (`account_id`, `CPID`, `name`, `type`, `region`, `status`, `cost_per_hour`, `created_at`) VALUES
  (
    (SELECT `account_id` FROM `UserCloudAccount` 
     WHERE `UID` = (SELECT `UID` FROM `User` WHERE `email` = 'alex.dev@freelance.com') 
     AND `CPID` = (SELECT `CPID` FROM `CloudProvider` WHERE `name` = 'GCP')),
    (SELECT `CPID` FROM `CloudProvider` WHERE `name` = 'GCP'),
    'empty-bucket-old',
    'Storage',
    'us-central1',
    'idle',
    0.0100,
    DATE_SUB(NOW(), INTERVAL 80 DAY)
  );

/* ============================================================================
   SECTION 5: VERIFICATION QUERIES
============================================================================ */

-- Total resource count
SELECT '=== TOTAL RESOURCES ===' AS 'Verification';
SELECT COUNT(*) AS total_resources FROM `Resources`;

-- Resources per user
SELECT '=== RESOURCES PER USER ===' AS 'Verification';
SELECT 
  u.`name` AS user_name,
  COUNT(r.`resource_id`) AS resource_count
FROM `User` u
LEFT JOIN `UserCloudAccount` uca ON u.`UID` = uca.`UID`
LEFT JOIN `Resources` r ON uca.`account_id` = r.`account_id`
GROUP BY u.`UID`, u.`name`
ORDER BY resource_count DESC;

-- Resources by status
SELECT '=== RESOURCES BY STATUS ===' AS 'Verification';
SELECT 
  `status`,
  COUNT(*) AS count
FROM `Resources`
GROUP BY `status`
ORDER BY count DESC;

-- Resources by type
SELECT '=== RESOURCES BY TYPE ===' AS 'Verification';
SELECT 
  `type`,
  COUNT(*) AS count,
  ROUND(SUM(`cost_per_hour`), 2) AS total_hourly_cost
FROM `Resources`
GROUP BY `type`
ORDER BY total_hourly_cost DESC;

-- Resources by cloud provider
SELECT '=== RESOURCES BY PROVIDER ===' AS 'Verification';
SELECT 
  cp.`name` AS provider,
  COUNT(r.`resource_id`) AS resource_count,
  ROUND(SUM(r.`cost_per_hour`), 2) AS total_hourly_cost
FROM `CloudProvider` cp
LEFT JOIN `Resources` r ON cp.`CPID` = r.`CPID`
GROUP BY cp.`CPID`, cp.`name`
ORDER BY resource_count DESC;

-- List all resources with details
SELECT '=== ALL RESOURCES DETAIL ===' AS 'Verification';
SELECT 
  r.`resource_id`,
  r.`name` AS resource_name,
  r.`type`,
  r.`region`,
  r.`status`,
  r.`cost_per_hour`,
  cp.`name` AS provider,
  u.`name` AS owner,
  DATEDIFF(NOW(), r.`created_at`) AS days_old
FROM `Resources` r
JOIN `UserCloudAccount` uca ON r.`account_id` = uca.`account_id`
JOIN `CloudProvider` cp ON r.`CPID` = cp.`CPID`
JOIN `User` u ON uca.`UID` = u.`UID`
ORDER BY u.`name`, r.`resource_id`;

-- Identify waste candidates (idle resources)
SELECT '=== WASTE CANDIDATES (IDLE RESOURCES) ===' AS 'Verification';
SELECT 
  r.`name` AS resource_name,
  r.`type`,
  r.`status`,
  r.`cost_per_hour`,
  ROUND(r.`cost_per_hour` * 24 * 30, 2) AS monthly_cost,
  cp.`name` AS provider,
  u.`name` AS owner,
  DATEDIFF(NOW(), r.`created_at`) AS days_old
FROM `Resources` r
JOIN `UserCloudAccount` uca ON r.`account_id` = uca.`account_id`
JOIN `CloudProvider` cp ON r.`CPID` = cp.`CPID`
JOIN `User` u ON uca.`UID` = u.`UID`
WHERE r.`status` = 'idle'
ORDER BY monthly_cost DESC;

SELECT '=== PHASE 2B COMPLETED SUCCESSFULLY ===' AS 'Status';

/* ============================================================================
   END OF SCRIPT
   
   SUMMARY:
   - Added 15 new resources across 3 users
   - Sarah (Student): 2 AWS resources
   - DevTeam (Startup): 5 AWS + 3 Azure = 8 resources
   - Alex (Freelancer): 5 GCP resources
   - Total resources: 20 (was 5)
   
   RESOURCE STATUS BREAKDOWN:
   - Running: Active production resources
   - Stopped: Manually stopped resources
   - Idle: Potential waste candidates for optimization
   
   WASTE CANDIDATES IDENTIFIED:
   - old-test-vm (DevTeam AWS)
   - azure-dev-vm (DevTeam Azure)
   - old-logs-blob (DevTeam Azure)
   - db-backup-old (DevTeam Azure)
   - personal-dev-vm (Alex GCP)
   - empty-bucket-old (Alex GCP)
   
   NEXT STEPS:
   - Phase 2C: Add usage metrics for all resources
   - Phase 2D: Generate recommendations for waste candidates
============================================================================ */
