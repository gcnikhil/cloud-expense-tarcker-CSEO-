/* ============================================================================
   CLOUD SUBSCRIPTION EXPENSE OPTIMIZER (CSEO) DATABASE
   PHASE 2G: CREATE HELPER VIEWS FOR EASIER QUERYING
   ============================================================================
   
   PROJECT: DBMS Academic Project
   DATABASE: cseo_db
   VERSION: 1.0
   DATE: December 2024
   
   PURPOSE:
   This script creates 4 useful views to simplify common queries and provide
   quick access to summary statistics, idle resources, recommendations, and
   daily cost data.
   
   PREREQUISITES:
   - Phase 1 (phase1_database_setup.sql) must be executed first
   - Phase 2A-2F must be executed first (all data populated)
   
   VIEWS CREATED:
   1. v_user_summary         - Per-user statistics and cost summary
   2. v_idle_resources       - All idle resources with waste details
   3. v_top_recommendations  - Pending recommendations ranked by savings
   4. v_daily_costs          - Daily cost totals across all accounts
   
============================================================================ */

-- Select the database
USE `cseo_db`;

/* ============================================================================
   VIEW 1: v_user_summary
   ============================================================================
   PURPOSE:
   Provides a comprehensive summary for each user including their total
   resources, running costs, pending recommendations, and potential savings.
   
   USE CASES:
   - Dashboard overview of user activity
   - Identify users with highest costs or most waste
   - Quick lookup of user statistics
   
   JOINS:
   User → UserCloudAccount → Resources → Recommendations
============================================================================ */

DROP VIEW IF EXISTS `v_user_summary`;

CREATE VIEW `v_user_summary` AS
SELECT 
  u.`UID`,
  u.`name` AS user_name,
  u.`email`,
  
  -- Total resources owned by this user (across all accounts)
  (SELECT COUNT(*) 
   FROM `Resources` r 
   JOIN `UserCloudAccount` uca ON r.`account_id` = uca.`account_id`
   WHERE uca.`UID` = u.`UID`
  ) AS total_resources,
  
  -- Total monthly cost for RUNNING resources only (cost_per_hour * 730 hours/month)
  COALESCE(
    (SELECT ROUND(SUM(r.`cost_per_hour` * 730), 2)
     FROM `Resources` r 
     JOIN `UserCloudAccount` uca ON r.`account_id` = uca.`account_id`
     WHERE uca.`UID` = u.`UID` AND r.`status` = 'running'
    ), 0
  ) AS total_monthly_cost,
  
  -- Count of pending recommendations for this user's resources
  COALESCE(
    (SELECT COUNT(*) 
     FROM `Recommendations` rec
     JOIN `Resources` r ON rec.`resource_id` = r.`resource_id`
     JOIN `UserCloudAccount` uca ON r.`account_id` = uca.`account_id`
     WHERE uca.`UID` = u.`UID` AND rec.`status` = 'pending'
    ), 0
  ) AS pending_recommendations,
  
  -- Total potential savings from pending recommendations
  COALESCE(
    (SELECT ROUND(SUM(rec.`potential_savings`), 2)
     FROM `Recommendations` rec
     JOIN `Resources` r ON rec.`resource_id` = r.`resource_id`
     JOIN `UserCloudAccount` uca ON r.`account_id` = uca.`account_id`
     WHERE uca.`UID` = u.`UID` AND rec.`status` = 'pending'
    ), 0
  ) AS potential_savings

FROM `User` u
ORDER BY total_monthly_cost DESC;

/* ============================================================================
   VIEW 2: v_idle_resources
   ============================================================================
   PURPOSE:
   Identifies all idle resources (CPU < 10%, inactive > 2 days) with detailed
   information about waste and ownership.
   
   USE CASES:
   - Quick identification of wasteful resources
   - Generate reports for cost optimization
   - Alert users about their idle resources
   
   FILTER CRITERIA:
   - CPU usage below 10%
   - Last active more than 2 days ago
============================================================================ */

DROP VIEW IF EXISTS `v_idle_resources`;

CREATE VIEW `v_idle_resources` AS
SELECT 
  r.`resource_id`,
  r.`name` AS resource_name,
  r.`type` AS resource_type,
  u.`name` AS owner_name,
  u.`email` AS owner_email,
  cp.`name` AS provider_name,
  r.`region`,
  r.`status`,
  um.`cpu_usage`,
  um.`memory_usage`,
  um.`last_active`,
  
  -- Calculate days since last activity
  DATEDIFF(NOW(), um.`last_active`) AS idle_days,
  
  -- Calculate monthly wasted cost (cost_per_hour * 730 hours/month)
  ROUND(r.`cost_per_hour` * 730, 2) AS wasted_cost_monthly,
  
  -- Calculate daily wasted cost
  ROUND(r.`cost_per_hour` * 24, 2) AS wasted_cost_daily

FROM `Resources` r
JOIN `UserCloudAccount` uca ON r.`account_id` = uca.`account_id`
JOIN `User` u ON uca.`UID` = u.`UID`
JOIN `CloudProvider` cp ON r.`CPID` = cp.`CPID`
JOIN `UsageMetrics` um ON r.`resource_id` = um.`resource_id`

-- Filter for idle resources: low CPU and inactive for 2+ days
WHERE um.`cpu_usage` < 10 
  AND um.`last_active` < DATE_SUB(NOW(), INTERVAL 2 DAY)

ORDER BY wasted_cost_monthly DESC;

/* ============================================================================
   VIEW 3: v_top_recommendations
   ============================================================================
   PURPOSE:
   Shows all pending recommendations with full context including user,
   resource, and potential savings, ordered by savings potential.
   
   USE CASES:
   - Prioritize which recommendations to act on
   - Generate actionable reports for users
   - Track recommendation effectiveness
   
   FILTER:
   - Only pending recommendations (not applied or dismissed)
============================================================================ */

DROP VIEW IF EXISTS `v_top_recommendations`;

CREATE VIEW `v_top_recommendations` AS
SELECT 
  rec.`rec_id`,
  u.`name` AS user_name,
  u.`email` AS user_email,
  r.`name` AS resource_name,
  r.`type` AS resource_type,
  cp.`name` AS provider_name,
  rec.`type` AS recommendation_type,
  rec.`text` AS recommendation_text,
  rec.`potential_savings`,
  rec.`priority`,
  rec.`status`,
  rec.`created_at`,
  
  -- Days since recommendation was created
  DATEDIFF(NOW(), rec.`created_at`) AS days_pending

FROM `Recommendations` rec
JOIN `Resources` r ON rec.`resource_id` = r.`resource_id`
JOIN `UserCloudAccount` uca ON r.`account_id` = uca.`account_id`
JOIN `User` u ON uca.`UID` = u.`UID`
JOIN `CloudProvider` cp ON r.`CPID` = cp.`CPID`

-- Only show pending recommendations
WHERE rec.`status` = 'pending'

ORDER BY rec.`potential_savings` DESC, rec.`priority` ASC;

/* ============================================================================
   VIEW 4: v_daily_costs
   ============================================================================
   PURPOSE:
   Aggregates daily cost totals across all accounts, broken down by
   cost category (VM, storage, database).
   
   USE CASES:
   - Track daily spending trends
   - Identify cost anomalies or spikes
   - Generate cost reports and charts
============================================================================ */

DROP VIEW IF EXISTS `v_daily_costs`;

CREATE VIEW `v_daily_costs` AS
SELECT 
  ch.`date`,
  
  -- Total cost across all accounts for this day
  ROUND(SUM(ch.`total_cost`), 2) AS total_cost,
  
  -- Breakdown by cost category
  ROUND(SUM(ch.`vm_cost`), 2) AS vm_cost,
  ROUND(SUM(ch.`storage_cost`), 2) AS storage_cost,
  ROUND(SUM(ch.`database_cost`), 2) AS database_cost,
  
  -- Count of accounts with data for this day
  COUNT(DISTINCT ch.`account_id`) AS accounts_reporting,
  
  -- Calculate percentage breakdown
  ROUND(SUM(ch.`vm_cost`) / NULLIF(SUM(ch.`total_cost`), 0) * 100, 1) AS vm_pct,
  ROUND(SUM(ch.`storage_cost`) / NULLIF(SUM(ch.`total_cost`), 0) * 100, 1) AS storage_pct,
  ROUND(SUM(ch.`database_cost`) / NULLIF(SUM(ch.`total_cost`), 0) * 100, 1) AS database_pct

FROM `CostHistory` ch

GROUP BY ch.`date`

ORDER BY ch.`date` DESC;

/* ============================================================================
   SECTION 2: VERIFICATION QUERIES
   Test each view to ensure they work correctly with existing data
============================================================================ */

-- Test View 1: User Summary
SELECT '=== VIEW 1: v_user_summary ===' AS 'Verification';
SELECT * FROM `v_user_summary`;

-- Test View 2: Idle Resources
SELECT '=== VIEW 2: v_idle_resources ===' AS 'Verification';
SELECT 
  resource_name,
  resource_type,
  owner_name,
  provider_name,
  cpu_usage,
  idle_days,
  wasted_cost_monthly
FROM `v_idle_resources` 
LIMIT 10;

-- Test View 3: Top Recommendations
SELECT '=== VIEW 3: v_top_recommendations ===' AS 'Verification';
SELECT 
  user_name,
  resource_name,
  recommendation_type,
  potential_savings,
  priority,
  days_pending
FROM `v_top_recommendations` 
LIMIT 10;

-- Test View 4: Daily Costs (Last 7 Days)
SELECT '=== VIEW 4: v_daily_costs (Last 7 Days) ===' AS 'Verification';
SELECT 
  `date`,
  total_cost,
  vm_cost,
  storage_cost,
  database_cost,
  accounts_reporting
FROM `v_daily_costs` 
WHERE `date` >= DATE_SUB(CURDATE(), INTERVAL 7 DAY)
ORDER BY `date` DESC;

/* ============================================================================
   SECTION 3: ADDITIONAL USEFUL QUERIES USING VIEWS
============================================================================ */

-- Users with highest potential savings
SELECT '=== USERS BY POTENTIAL SAVINGS ===' AS 'Analysis';
SELECT 
  user_name,
  total_resources,
  total_monthly_cost,
  pending_recommendations,
  potential_savings,
  ROUND(potential_savings / NULLIF(total_monthly_cost, 0) * 100, 1) AS savings_pct
FROM `v_user_summary`
WHERE potential_savings > 0
ORDER BY potential_savings DESC;

-- Total waste from idle resources
SELECT '=== TOTAL WASTE FROM IDLE RESOURCES ===' AS 'Analysis';
SELECT 
  COUNT(*) AS idle_resource_count,
  ROUND(SUM(wasted_cost_monthly), 2) AS total_monthly_waste,
  ROUND(SUM(wasted_cost_monthly) * 12, 2) AS total_annual_waste,
  ROUND(AVG(idle_days), 1) AS avg_idle_days
FROM `v_idle_resources`;

-- Recommendations summary by priority
SELECT '=== PENDING RECOMMENDATIONS BY PRIORITY ===' AS 'Analysis';
SELECT 
  priority,
  COUNT(*) AS count,
  ROUND(SUM(potential_savings), 2) AS total_potential_savings
FROM `v_top_recommendations`
GROUP BY priority
ORDER BY 
  CASE priority 
    WHEN 'critical' THEN 1 
    WHEN 'high' THEN 2 
    WHEN 'medium' THEN 3 
    WHEN 'low' THEN 4 
  END;

-- Cost trend: Average daily cost by week
SELECT '=== WEEKLY COST TREND ===' AS 'Analysis';
SELECT 
  YEARWEEK(`date`, 1) AS year_week,
  COUNT(*) AS days,
  ROUND(AVG(total_cost), 2) AS avg_daily_cost,
  ROUND(SUM(total_cost), 2) AS weekly_total
FROM `v_daily_costs`
GROUP BY YEARWEEK(`date`, 1)
ORDER BY year_week DESC;

-- Summary of all views
SELECT '=== VIEWS SUMMARY ===' AS 'Status';
SELECT 
  'v_user_summary' AS view_name,
  (SELECT COUNT(*) FROM `v_user_summary`) AS row_count,
  'Per-user statistics and costs' AS description
UNION ALL
SELECT 
  'v_idle_resources',
  (SELECT COUNT(*) FROM `v_idle_resources`),
  'Idle resources with waste details'
UNION ALL
SELECT 
  'v_top_recommendations',
  (SELECT COUNT(*) FROM `v_top_recommendations`),
  'Pending recommendations by savings'
UNION ALL
SELECT 
  'v_daily_costs',
  (SELECT COUNT(*) FROM `v_daily_costs`),
  'Daily cost aggregates';

SELECT '=== PHASE 2G COMPLETED SUCCESSFULLY ===' AS 'Status';

/* ============================================================================
   END OF SCRIPT
   
   VIEWS CREATED:
   
   1. v_user_summary
      - Shows UID, name, email, total_resources, total_monthly_cost,
        pending_recommendations, potential_savings
      - Use: Dashboard overview, user statistics
   
   2. v_idle_resources  
      - Shows resource details, owner, cpu_usage, idle_days, wasted_cost
      - Filter: CPU < 10% AND inactive > 2 days
      - Use: Waste identification, alert generation
   
   3. v_top_recommendations
      - Shows pending recommendations with user/resource context
      - Ordered by potential_savings DESC
      - Use: Prioritization, actionable reports
   
   4. v_daily_costs
      - Shows daily cost aggregates with category breakdown
      - Includes percentage breakdown
      - Use: Trend analysis, cost reporting
   
   EXAMPLE QUERIES:
   
   -- Find user with most waste:
   SELECT * FROM v_user_summary ORDER BY potential_savings DESC LIMIT 1;
   
   -- Get all idle VMs:
   SELECT * FROM v_idle_resources WHERE resource_type = 'VM';
   
   -- Get high-priority recommendations:
   SELECT * FROM v_top_recommendations WHERE priority IN ('critical', 'high');
   
   -- Get last week's costs:
   SELECT * FROM v_daily_costs WHERE date >= DATE_SUB(CURDATE(), INTERVAL 7 DAY);
   
   PHASE 2 NOW COMPLETE:
   - 4 Users with cloud accounts
   - 20 Resources across AWS, Azure, GCP
   - Usage metrics for all resources
   - 12 Cost-saving recommendations
   - 180 Cost history records (30 days × 6 accounts)
   - 5 Cost alerts
   - 6 Optimization history records
   - 4 Helper views for easy querying
   
   READY FOR PHASE 3:
   - Stored procedures for automated analysis
   - Triggers for real-time alerts
   - Advanced reporting procedures
============================================================================ */
