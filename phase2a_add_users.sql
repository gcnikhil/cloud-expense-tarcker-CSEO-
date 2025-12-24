/* ============================================================================
   CLOUD SUBSCRIPTION EXPENSE OPTIMIZER (CSEO) DATABASE
   PHASE 2A: ADD ADDITIONAL USERS AND CLOUD ACCOUNTS
   ============================================================================
   
   PROJECT: DBMS Academic Project
   DATABASE: cseo_db
   VERSION: 1.0
   DATE: December 2024
   
   PURPOSE:
   This script adds 3 new users and their associated cloud accounts to 
   demonstrate multi-user functionality and diverse cloud provider usage.
   
   PREREQUISITES:
   - Phase 1 (phase1_database_setup.sql) must be executed first
   - Database cseo_db must exist with User, CloudProvider, and UserCloudAccount tables
   
   NEW USERS:
   1. Sarah Student   - University student with AWS account
   2. DevTeam Startup - Startup team with AWS + Azure accounts
   3. Alex Freelance  - Freelancer with GCP account
   
============================================================================ */

-- Select the database
USE `cseo_db`;

/* ============================================================================
   SECTION 1: INSERT NEW USERS
============================================================================ */

/* ----------------------------------------------------------------------------
   User 1: Sarah Student
   Profile: University student learning cloud computing
   Use Case: Small-scale projects, learning AWS services
---------------------------------------------------------------------------- */
INSERT INTO `User` (`name`, `email`, `password`) VALUES
  ('Sarah Student', 'sarah.student@university.edu', 'hashed_student_pass');

/* ----------------------------------------------------------------------------
   User 2: DevTeam Startup
   Profile: Small startup development team
   Use Case: Multi-cloud strategy using AWS and Azure for redundancy
---------------------------------------------------------------------------- */
INSERT INTO `User` (`name`, `email`, `password`) VALUES
  ('DevTeam Startup', 'team@devstartup.com', 'hashed_team_pass');

/* ----------------------------------------------------------------------------
   User 3: Alex Freelance
   Profile: Independent freelance developer
   Use Case: Using GCP for client projects and personal apps
---------------------------------------------------------------------------- */
INSERT INTO `User` (`name`, `email`, `password`) VALUES
  ('Alex Freelance', 'alex.dev@freelance.com', 'hashed_freelance_pass');

/* ============================================================================
   SECTION 2: INSERT CLOUD ACCOUNTS FOR NEW USERS
   
   Note: We use subqueries to get the correct UID for each user
         and CPID for each cloud provider to ensure referential integrity.
============================================================================ */

/* ----------------------------------------------------------------------------
   Cloud Account for Sarah Student
   - 1 AWS account for university projects
---------------------------------------------------------------------------- */
INSERT INTO `UserCloudAccount` (`UID`, `CPID`, `access_key`, `secret_key`, `is_active`) VALUES
  (
    (SELECT `UID` FROM `User` WHERE `email` = 'sarah.student@university.edu'),
    (SELECT `CPID` FROM `CloudProvider` WHERE `name` = 'AWS'),
    'STUDENT_AWS_KEY_2024',
    'STUDENT_SECRET_2024',
    TRUE
  );

/* ----------------------------------------------------------------------------
   Cloud Accounts for DevTeam Startup
   - 1 AWS account (primary infrastructure)
   - 1 Azure account (backup and specific services)
---------------------------------------------------------------------------- */
-- AWS Account
INSERT INTO `UserCloudAccount` (`UID`, `CPID`, `access_key`, `secret_key`, `is_active`) VALUES
  (
    (SELECT `UID` FROM `User` WHERE `email` = 'team@devstartup.com'),
    (SELECT `CPID` FROM `CloudProvider` WHERE `name` = 'AWS'),
    'STARTUP_AWS_KEY',
    'STARTUP_AWS_SECRET',
    TRUE
  );

-- Azure Account
INSERT INTO `UserCloudAccount` (`UID`, `CPID`, `access_key`, `secret_key`, `is_active`) VALUES
  (
    (SELECT `UID` FROM `User` WHERE `email` = 'team@devstartup.com'),
    (SELECT `CPID` FROM `CloudProvider` WHERE `name` = 'Azure'),
    'STARTUP_AZURE_KEY',
    'STARTUP_AZURE_SECRET',
    TRUE
  );

/* ----------------------------------------------------------------------------
   Cloud Account for Alex Freelance
   - 1 GCP account for freelance projects
---------------------------------------------------------------------------- */
INSERT INTO `UserCloudAccount` (`UID`, `CPID`, `access_key`, `secret_key`, `is_active`) VALUES
  (
    (SELECT `UID` FROM `User` WHERE `email` = 'alex.dev@freelance.com'),
    (SELECT `CPID` FROM `CloudProvider` WHERE `name` = 'GCP'),
    'FREELANCE_GCP_KEY',
    'FREELANCE_GCP_SECRET',
    TRUE
  );

/* ============================================================================
   SECTION 3: VERIFICATION QUERIES
============================================================================ */

-- Verify all users in the system
SELECT '=== ALL USERS ===' AS 'Verification';
SELECT 
  `UID`, 
  `name`, 
  `email`,
  `created_at`
FROM `User`
ORDER BY `UID`;

-- Verify all cloud accounts with user and provider details
SELECT '=== ALL CLOUD ACCOUNTS ===' AS 'Verification';
SELECT 
  u.`name` AS user_name,
  u.`email`,
  cp.`name` AS provider,
  cp.`cloud_provider_name` AS provider_full_name,
  uca.`is_active`,
  uca.`added_at`
FROM `UserCloudAccount` uca
JOIN `User` u ON uca.`UID` = u.`UID`
JOIN `CloudProvider` cp ON uca.`CPID` = cp.`CPID`
ORDER BY u.`UID`, cp.`CPID`;

-- Summary statistics
SELECT '=== SUMMARY ===' AS 'Verification';
SELECT 
  (SELECT COUNT(*) FROM `User`) AS total_users,
  (SELECT COUNT(*) FROM `UserCloudAccount`) AS total_cloud_accounts,
  (SELECT COUNT(*) FROM `UserCloudAccount` WHERE `is_active` = TRUE) AS active_accounts;

-- Count accounts per provider
SELECT '=== ACCOUNTS PER PROVIDER ===' AS 'Verification';
SELECT 
  cp.`name` AS provider,
  COUNT(uca.`account_id`) AS account_count
FROM `CloudProvider` cp
LEFT JOIN `UserCloudAccount` uca ON cp.`CPID` = uca.`CPID`
GROUP BY cp.`CPID`, cp.`name`
ORDER BY account_count DESC;

SELECT '=== PHASE 2A COMPLETED SUCCESSFULLY ===' AS 'Status';

/* ============================================================================
   END OF SCRIPT
   
   SUMMARY:
   - Added 3 new users (Sarah, DevTeam, Alex)
   - Added 4 new cloud accounts:
     * Sarah: 1 AWS account
     * DevTeam: 1 AWS + 1 Azure account
     * Alex: 1 GCP account
   - Total users: 5 (was 2)
   - Total cloud accounts: 6 (was 2)
   
   NEXT STEPS:
   - Phase 2B: Add resources for new users
   - Phase 2C: Add usage metrics and recommendations
============================================================================ */
