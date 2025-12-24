/* ============================================================================
   CLOUD SUBSCRIPTION EXPENSE OPTIMIZER (CSEO) DATABASE
   PHASE 2D: ADD COST-SAVING RECOMMENDATIONS
   ============================================================================
   
   PROJECT: DBMS Academic Project
   DATABASE: cseo_db
   VERSION: 1.0
   DATE: December 2024
   
   PURPOSE:
   This script generates cost-saving recommendations based on resource usage
   metrics. Recommendations are created for idle VMs, old snapshots, empty
   storage, and underutilized resources.
   
   PREREQUISITES:
   - Phase 1 (phase1_database_setup.sql) must be executed first
   - Phase 2A (phase2a_add_users.sql) must be executed first
   - Phase 2B (phase2b_add_resources.sql) must be executed first
   - Phase 2C (phase2c_add_usage_metrics.sql) must be executed first
   
   RECOMMENDATION PRIORITY LOGIC:
   - CRITICAL: Savings > $400/month (high-cost idle VMs)
   - HIGH: Savings $150-$400/month (medium-cost idle VMs, old snapshots)
   - MEDIUM: Savings $50-$150/month (low-cost VMs, empty storage)
   - LOW: Savings < $50/month (small resources, underutilized active)
   
   SAVINGS CALCULATION:
   potential_savings = cost_per_hour * 730 (hours per month)
   
============================================================================ */

-- Select the database
USE `cseo_db`;

/* ============================================================================
   SECTION 0: CLEAR EXISTING RECOMMENDATIONS (for idempotent reruns)
============================================================================ */

-- Remove existing recommendations to avoid duplicates on rerun
-- Using WHERE clause to satisfy Safe Update Mode
DELETE FROM `Recommendations` WHERE `rec_id` > 0;

/* ============================================================================
   SECTION 1: HIGH PRIORITY RECOMMENDATIONS
   Target: Idle VMs with cost > $0.50/hr, savings $150-$600/month
============================================================================ */

/* ----------------------------------------------------------------------------
   Recommendation 1: backup-server (John's AWS VM)
   - Status: IDLE (5% CPU, inactive 2+ days)
   - Cost: $0.75/hr = $547.50/month
   - Action: STOP the VM
---------------------------------------------------------------------------- */
INSERT INTO `Recommendations` 
  (`resource_id`, `type`, `text`, `potential_savings`, `priority`, `status`, `created_at`)
VALUES
  (
    (SELECT `resource_id` FROM `Resources` WHERE `name` = 'backup-server'),
    'stop',
    'Stop backup-server: Idle for 48+ hours with CPU usage below 10%. This backup server has minimal activity and is incurring unnecessary costs. Consider scheduling backups instead of running 24/7.',
    540.00,
    'high',
    'pending',
    NOW()
  );

/* ----------------------------------------------------------------------------
   Recommendation 2: old-test-vm (DevTeam's AWS VM)
   - Status: IDLE (3% CPU, inactive 5+ days)
   - Cost: $0.75/hr = $547.50/month
   - Action: STOP or DELETE the VM
---------------------------------------------------------------------------- */
INSERT INTO `Recommendations` 
  (`resource_id`, `type`, `text`, `potential_savings`, `priority`, `status`, `created_at`)
VALUES
  (
    (SELECT `resource_id` FROM `Resources` WHERE `name` = 'old-test-vm'),
    'stop',
    'Stop old-test-vm: Forgotten test VM idle for 5+ days with only 3% CPU usage. This resource appears abandoned and is wasting $547/month. Consider terminating if no longer needed.',
    547.50,
    'high',
    'pending',
    NOW()
  );

/* ----------------------------------------------------------------------------
   Recommendation 3: azure-dev-vm (DevTeam's Azure VM)
   - Status: IDLE (2% CPU, inactive 4+ days)
   - Cost: $0.60/hr = $438/month
   - Action: STOP the VM
---------------------------------------------------------------------------- */
INSERT INTO `Recommendations` 
  (`resource_id`, `type`, `text`, `potential_savings`, `priority`, `status`, `created_at`)
VALUES
  (
    (SELECT `resource_id` FROM `Resources` WHERE `name` = 'azure-dev-vm'),
    'stop',
    'Stop azure-dev-vm: Development VM idle for 4+ days with 2% CPU usage. This dev environment is not being actively used. Stop when not in use or consider using spot instances.',
    438.00,
    'high',
    'pending',
    NOW()
  );

/* ----------------------------------------------------------------------------
   Recommendation 4: personal-dev-vm (Alex's GCP VM)
   - Status: IDLE (4% CPU, inactive 3+ days)
   - Cost: $0.35/hr = $255.50/month
   - Action: STOP the VM
---------------------------------------------------------------------------- */
INSERT INTO `Recommendations` 
  (`resource_id`, `type`, `text`, `potential_savings`, `priority`, `status`, `created_at`)
VALUES
  (
    (SELECT `resource_id` FROM `Resources` WHERE `name` = 'personal-dev-vm'),
    'stop',
    'Stop personal-dev-vm: Personal development VM idle for 3+ days with minimal CPU usage. Consider stopping during non-work hours to save costs.',
    255.50,
    'high',
    'pending',
    NOW()
  );

/* ----------------------------------------------------------------------------
   Recommendation 5: staging-server (DevTeam's AWS VM - STOPPED)
   - Status: STOPPED (0% CPU, inactive 14+ days)
   - Cost: $0.50/hr = $365/month (when running)
   - Action: DELETE (if stopped for extended period)
---------------------------------------------------------------------------- */
INSERT INTO `Recommendations` 
  (`resource_id`, `type`, `text`, `potential_savings`, `priority`, `status`, `created_at`)
VALUES
  (
    (SELECT `resource_id` FROM `Resources` WHERE `name` = 'staging-server'),
    'delete',
    'Delete staging-server: Stopped for 14+ days. If no longer needed, terminate to release associated storage and reserved capacity. Still incurring EBS storage costs.',
    182.50,
    'high',
    'pending',
    NOW()
  );

/* ============================================================================
   SECTION 2: MEDIUM PRIORITY RECOMMENDATIONS
   Target: Old storage, empty buckets, old snapshots - savings $50-$150/month
============================================================================ */

/* ----------------------------------------------------------------------------
   Recommendation 6: old-logs-blob (DevTeam's Azure Storage)
   - Status: IDLE (0% CPU, inactive 45+ days)
   - Cost: $0.03/hr = $21.90/month
   - Action: DELETE old log storage
---------------------------------------------------------------------------- */
INSERT INTO `Recommendations` 
  (`resource_id`, `type`, `text`, `potential_savings`, `priority`, `status`, `created_at`)
VALUES
  (
    (SELECT `resource_id` FROM `Resources` WHERE `name` = 'old-logs-blob'),
    'delete',
    'Delete old-logs-blob: Old log storage not accessed in 45+ days. Archive to cold storage or delete if logs are no longer needed for compliance.',
    21.90,
    'medium',
    'pending',
    NOW()
  );

/* ----------------------------------------------------------------------------
   Recommendation 7: log-bucket-2024 (John's AWS Storage)
   - Status: IDLE (0% CPU, inactive 60+ days)
   - Cost: $0.02/hr = $14.60/month
   - Action: DELETE empty bucket
---------------------------------------------------------------------------- */
INSERT INTO `Recommendations` 
  (`resource_id`, `type`, `text`, `potential_savings`, `priority`, `status`, `created_at`)
VALUES
  (
    (SELECT `resource_id` FROM `Resources` WHERE `name` = 'log-bucket-2024'),
    'delete',
    'Delete log-bucket-2024: Empty S3 bucket with no activity for 60+ days. Delete to avoid unnecessary storage costs and reduce clutter.',
    14.60,
    'medium',
    'pending',
    NOW()
  );

/* ----------------------------------------------------------------------------
   Recommendation 8: empty-bucket-old (Alex's GCP Storage)
   - Status: IDLE (0% CPU, inactive 50+ days)
   - Cost: $0.02/hr = $14.60/month
   - Action: DELETE empty bucket
---------------------------------------------------------------------------- */
INSERT INTO `Recommendations` 
  (`resource_id`, `type`, `text`, `potential_savings`, `priority`, `status`, `created_at`)
VALUES
  (
    (SELECT `resource_id` FROM `Resources` WHERE `name` = 'empty-bucket-old'),
    'delete',
    'Delete empty-bucket-old: Unused GCP storage bucket inactive for 50+ days. Clean up to reduce cloud sprawl and minor costs.',
    14.60,
    'medium',
    'pending',
    NOW()
  );

/* ============================================================================
   SECTION 3: LOW PRIORITY RECOMMENDATIONS
   Target: Old snapshots, small savings < $50/month
============================================================================ */

/* ----------------------------------------------------------------------------
   Recommendation 9: db-backup-snap (John's Azure Snapshot)
   - Status: IDLE (0% CPU, inactive 30+ days)
   - Cost: $0.01/hr = $7.30/month
   - Action: DELETE old snapshot
---------------------------------------------------------------------------- */
INSERT INTO `Recommendations` 
  (`resource_id`, `type`, `text`, `potential_savings`, `priority`, `status`, `created_at`)
VALUES
  (
    (SELECT `resource_id` FROM `Resources` WHERE `name` = 'db-backup-snap'),
    'delete',
    'Delete db-backup-snap: Database snapshot over 30 days old. Consider implementing a snapshot retention policy to automatically delete old snapshots.',
    7.30,
    'low',
    'pending',
    NOW()
  );

/* ----------------------------------------------------------------------------
   Recommendation 10: db-backup-old (DevTeam's Azure Snapshot)
   - Status: IDLE (0% CPU, inactive 60+ days)
   - Cost: $0.01/hr = $7.30/month
   - Action: DELETE old snapshot
---------------------------------------------------------------------------- */
INSERT INTO `Recommendations` 
  (`resource_id`, `type`, `text`, `potential_savings`, `priority`, `status`, `created_at`)
VALUES
  (
    (SELECT `resource_id` FROM `Resources` WHERE `name` = 'db-backup-old'),
    'delete',
    'Delete db-backup-old: Outdated database snapshot from 60+ days ago. Keep only recent backups and archive older ones to reduce costs.',
    7.30,
    'low',
    'pending',
    NOW()
  );

/* ============================================================================
   SECTION 4: OPTIMIZATION RECOMMENDATIONS (Resize/Rightsizing)
   Target: Running resources that could be optimized
============================================================================ */

/* ----------------------------------------------------------------------------
   Recommendation 11: prod-sql-db (John's Azure Database)
   - Status: RUNNING (45% CPU, 75% Memory)
   - Cost: $1.20/hr = $876/month
   - Action: RESIZE - could potentially downsize during off-peak
---------------------------------------------------------------------------- */
INSERT INTO `Recommendations` 
  (`resource_id`, `type`, `text`, `potential_savings`, `priority`, `status`, `created_at`)
VALUES
  (
    (SELECT `resource_id` FROM `Resources` WHERE `name` = 'prod-sql-db'),
    'resize',
    'Resize prod-sql-db: Database running at 45% CPU average. Consider downsizing during off-peak hours or implementing auto-scaling to optimize costs.',
    175.20,
    'medium',
    'pending',
    NOW()
  );

/* ----------------------------------------------------------------------------
   Recommendation 12: backup-storage (DevTeam's AWS Storage)
   - Status: RUNNING (25% usage)
   - Cost: $0.05/hr = $36.50/month
   - Action: RESIZE - move to infrequent access tier
---------------------------------------------------------------------------- */
INSERT INTO `Recommendations` 
  (`resource_id`, `type`, `text`, `potential_savings`, `priority`, `status`, `created_at`)
VALUES
  (
    (SELECT `resource_id` FROM `Resources` WHERE `name` = 'backup-storage'),
    'resize',
    'Resize backup-storage: Consider moving to S3 Infrequent Access tier for backup data accessed less than once per month. Potential 40% cost reduction.',
    14.60,
    'low',
    'pending',
    NOW()
  );

/* ============================================================================
   SECTION 5: VERIFICATION QUERIES
============================================================================ */

-- Total recommendations count
SELECT '=== TOTAL RECOMMENDATIONS ===' AS 'Verification';
SELECT COUNT(*) AS total_recommendations FROM `Recommendations`;

-- All recommendations with resource details
SELECT '=== ALL RECOMMENDATIONS WITH DETAILS ===' AS 'Verification';
SELECT 
  r.`name` AS resource_name,
  r.`type` AS resource_type,
  rec.`type` AS action_type,
  rec.`priority`,
  rec.`potential_savings`,
  rec.`status`,
  u.`name` AS owner
FROM `Recommendations` rec
JOIN `Resources` r ON rec.`resource_id` = r.`resource_id`
JOIN `UserCloudAccount` uca ON r.`account_id` = uca.`account_id`
JOIN `User` u ON uca.`UID` = u.`UID`
ORDER BY rec.`potential_savings` DESC;

-- Recommendations by priority with totals
SELECT '=== RECOMMENDATIONS BY PRIORITY ===' AS 'Verification';
SELECT 
  `priority`,
  COUNT(*) AS recommendation_count,
  ROUND(SUM(`potential_savings`), 2) AS total_savings,
  ROUND(AVG(`potential_savings`), 2) AS avg_savings
FROM `Recommendations`
WHERE `status` = 'pending'
GROUP BY `priority`
ORDER BY 
  CASE `priority` 
    WHEN 'critical' THEN 1 
    WHEN 'high' THEN 2 
    WHEN 'medium' THEN 3 
    WHEN 'low' THEN 4 
  END;

-- Recommendations by type
SELECT '=== RECOMMENDATIONS BY ACTION TYPE ===' AS 'Verification';
SELECT 
  `type` AS action_type,
  COUNT(*) AS count,
  ROUND(SUM(`potential_savings`), 2) AS total_savings
FROM `Recommendations`
GROUP BY `type`
ORDER BY total_savings DESC;

-- Recommendations by owner
SELECT '=== RECOMMENDATIONS BY OWNER ===' AS 'Verification';
SELECT 
  u.`name` AS owner,
  COUNT(rec.`rec_id`) AS recommendation_count,
  ROUND(SUM(rec.`potential_savings`), 2) AS total_potential_savings
FROM `Recommendations` rec
JOIN `Resources` r ON rec.`resource_id` = r.`resource_id`
JOIN `UserCloudAccount` uca ON r.`account_id` = uca.`account_id`
JOIN `User` u ON uca.`UID` = u.`UID`
GROUP BY u.`UID`, u.`name`
ORDER BY total_potential_savings DESC;

-- Total potential savings
SELECT '=== TOTAL POTENTIAL SAVINGS ===' AS 'Verification';
SELECT 
  ROUND(SUM(`potential_savings`), 2) AS total_monthly_savings,
  ROUND(SUM(`potential_savings`) * 12, 2) AS total_annual_savings
FROM `Recommendations`
WHERE `status` = 'pending';

-- Top 5 recommendations by savings
SELECT '=== TOP 5 RECOMMENDATIONS BY SAVINGS ===' AS 'Verification';
SELECT 
  r.`name` AS resource_name,
  rec.`type` AS action,
  rec.`text` AS recommendation_text,
  rec.`potential_savings`,
  rec.`priority`
FROM `Recommendations` rec
JOIN `Resources` r ON rec.`resource_id` = r.`resource_id`
ORDER BY rec.`potential_savings` DESC
LIMIT 5;

SELECT '=== PHASE 2D COMPLETED SUCCESSFULLY ===' AS 'Status';

/* ============================================================================
   END OF SCRIPT
   
   SUMMARY:
   - Added 12 cost-saving recommendations
   - Targeted idle VMs, empty storage, old snapshots, and optimization opportunities
   
   RECOMMENDATIONS BREAKDOWN:
   
   HIGH PRIORITY (5 recommendations):
   1. backup-server (stop) - $540.00/month
   2. old-test-vm (stop) - $547.50/month
   3. azure-dev-vm (stop) - $438.00/month
   4. personal-dev-vm (stop) - $255.50/month
   5. staging-server (delete) - $182.50/month
   
   MEDIUM PRIORITY (4 recommendations):
   6. old-logs-blob (delete) - $21.90/month
   7. log-bucket-2024 (delete) - $14.60/month
   8. empty-bucket-old (delete) - $14.60/month
   9. prod-sql-db (resize) - $175.20/month
   
   LOW PRIORITY (3 recommendations):
   10. db-backup-snap (delete) - $7.30/month
   11. db-backup-old (delete) - $7.30/month
   12. backup-storage (resize) - $14.60/month
   
   TOTAL POTENTIAL SAVINGS:
   - Monthly: ~$2,219/month
   - Annual: ~$26,628/year
   
   NEXT STEPS:
   - Phase 2E: Add 30-day cost history for spending trends
   - Phase 3: Create stored procedures for automated analysis
   - Phase 4: Create views for reporting dashboards
============================================================================ */
