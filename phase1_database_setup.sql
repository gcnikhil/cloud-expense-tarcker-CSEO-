/* ============================================================================
   CLOUD SUBSCRIPTION EXPENSE OPTIMIZER (CSEO) DATABASE
   ============================================================================
   
   PROJECT: DBMS Academic Project
   DATABASE: cseo_db
   VERSION: 1.0
   DATE: December 2024
   
   PURPOSE:
   This database tracks cloud resources across AWS, Azure, and GCP to detect
   waste and recommend cost optimizations.
   
   NORMALIZATION EXPLANATION:
   - Started with one table containing all data (User, Provider, Resources mixed)
   - Applied 2NF: Separated Resources from Accounts to remove partial dependencies
   - Applied 3NF: Separated Users and CloudProviders to eliminate transitive dependencies
   - Result: 9 normalized tables with clear relationships
   
   TABLES (in creation order respecting foreign key dependencies):
   1. User                 - System users
   2. CloudProvider        - AWS, Azure, GCP providers
   3. UserCloudAccount     - Links users to their cloud accounts
   4. Resources            - Cloud resources (VMs, Storage, etc.)
   5. UsageMetrics         - Resource utilization data
   6. Recommendations      - Cost optimization suggestions
   7. CostAlerts           - Budget threshold alerts
   8. OptimizationHistory  - History of applied optimizations
   9. CostHistory          - Daily cost tracking
   
============================================================================ */

/* ============================================================================
   SECTION 1: DATABASE CREATION
============================================================================ */

-- Drop existing database if exists for clean setup
DROP DATABASE IF EXISTS `cseo_db`;

-- Create fresh database
CREATE DATABASE `cseo_db`
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

-- Select the database for use
USE `cseo_db`;

/* ============================================================================
   SECTION 2: DROP EXISTING TABLES (for idempotent reruns)
   Order: Reverse of creation order to respect foreign key constraints
============================================================================ */

DROP TABLE IF EXISTS `CostHistory`;
DROP TABLE IF EXISTS `OptimizationHistory`;
DROP TABLE IF EXISTS `CostAlerts`;
DROP TABLE IF EXISTS `Recommendations`;
DROP TABLE IF EXISTS `UsageMetrics`;
DROP TABLE IF EXISTS `Resources`;
DROP TABLE IF EXISTS `UserCloudAccount`;
DROP TABLE IF EXISTS `CloudProvider`;
DROP TABLE IF EXISTS `User`;

/* ============================================================================
   SECTION 3: CREATE TABLES
============================================================================ */

/* ----------------------------------------------------------------------------
   TABLE 1: User
   Purpose: Stores system user information
   Normalization: Base entity, no dependencies - satisfies 3NF
---------------------------------------------------------------------------- */
CREATE TABLE `User` (
  `UID` INT AUTO_INCREMENT,
  `name` VARCHAR(100) NOT NULL,
  `email` VARCHAR(150) NOT NULL,
  `password` VARCHAR(255) NOT NULL COMMENT 'Stores hashed passwords only',
  `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  
  -- Constraints
  PRIMARY KEY (`UID`),
  UNIQUE KEY `uk_user_email` (`email`)
) ENGINE=InnoDB COMMENT='System users who manage cloud accounts';

/* ----------------------------------------------------------------------------
   TABLE 2: CloudProvider
   Purpose: Stores cloud provider information (AWS, Azure, GCP)
   Normalization: Separated from UserCloudAccount to eliminate transitive 
                  dependency - provider details don't depend on user
---------------------------------------------------------------------------- */
CREATE TABLE `CloudProvider` (
  `CPID` INT AUTO_INCREMENT,
  `name` VARCHAR(50) NOT NULL COMMENT 'Short name: AWS, Azure, GCP',
  `cloud_provider_name` VARCHAR(100) COMMENT 'Full name: Amazon Web Services, etc.',
  `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  
  -- Constraints
  PRIMARY KEY (`CPID`)
) ENGINE=InnoDB COMMENT='Cloud service providers (AWS, Azure, GCP)';

/* ----------------------------------------------------------------------------
   TABLE 3: UserCloudAccount
   Purpose: Links users to their cloud provider accounts
   Normalization: Junction table implementing M:N relationship between 
                  User and CloudProvider, with additional account details
   Foreign Keys:
   - UID → User.UID (CASCADE delete: if user deleted, remove their accounts)
   - CPID → CloudProvider.CPID (RESTRICT: prevent deleting providers in use)
---------------------------------------------------------------------------- */
CREATE TABLE `UserCloudAccount` (
  `account_id` INT AUTO_INCREMENT,
  `UID` INT NOT NULL,
  `CPID` INT NOT NULL,
  `access_key` VARCHAR(255) COMMENT 'Encrypted cloud access key',
  `secret_key` VARCHAR(255) COMMENT 'Encrypted cloud secret key',
  `is_active` BOOLEAN DEFAULT TRUE,
  `added_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  
  -- Constraints
  PRIMARY KEY (`account_id`),
  
  -- Foreign Keys
  CONSTRAINT `fk_uca_user` 
    FOREIGN KEY (`UID`) REFERENCES `User`(`UID`) 
    ON DELETE CASCADE,
  CONSTRAINT `fk_uca_provider` 
    FOREIGN KEY (`CPID`) REFERENCES `CloudProvider`(`CPID`) 
    ON DELETE RESTRICT
) ENGINE=InnoDB COMMENT='User cloud account credentials and settings';

/* ----------------------------------------------------------------------------
   TABLE 4: Resources
   Purpose: Stores cloud resources (VMs, Storage, Databases, Snapshots)
   Normalization: Separated from UserCloudAccount in 2NF to remove partial 
                  dependencies - resource details depend only on resource_id
   Foreign Keys:
   - account_id → UserCloudAccount.account_id (CASCADE: delete resources with account)
   - CPID → CloudProvider.CPID (RESTRICT: prevent orphan provider references)
---------------------------------------------------------------------------- */
CREATE TABLE `Resources` (
  `resource_id` INT AUTO_INCREMENT,
  `account_id` INT NOT NULL,
  `CPID` INT NOT NULL,
  `name` VARCHAR(200) NOT NULL COMMENT 'Resource identifier/name',
  `type` VARCHAR(50) COMMENT 'VM, Storage, Database, Snapshot',
  `region` VARCHAR(50) COMMENT 'Cloud region: us-east-1, westus, etc.',
  `status` VARCHAR(20) DEFAULT 'running' COMMENT 'running, stopped, idle',
  `cost_per_hour` DECIMAL(10, 4) COMMENT 'Hourly cost in USD',
  `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  
  -- Constraints
  PRIMARY KEY (`resource_id`),
  
  -- Foreign Keys
  CONSTRAINT `fk_resources_account` 
    FOREIGN KEY (`account_id`) REFERENCES `UserCloudAccount`(`account_id`) 
    ON DELETE CASCADE,
  CONSTRAINT `fk_resources_provider` 
    FOREIGN KEY (`CPID`) REFERENCES `CloudProvider`(`CPID`) 
    ON DELETE RESTRICT
) ENGINE=InnoDB COMMENT='Cloud resources across all providers';

/* ----------------------------------------------------------------------------
   TABLE 5: UsageMetrics
   Purpose: Stores resource utilization metrics (CPU, Memory, activity)
   Normalization: Separated from Resources - metrics are time-series data
                  that change frequently while resource info is static
   Foreign Keys:
   - resource_id → Resources.resource_id (CASCADE: delete metrics with resource)
---------------------------------------------------------------------------- */
CREATE TABLE `UsageMetrics` (
  `metric_id` INT AUTO_INCREMENT,
  `resource_id` INT NOT NULL,
  `cpu_usage` DECIMAL(5, 2) COMMENT 'CPU usage percentage (0-100)',
  `memory_usage` DECIMAL(5, 2) COMMENT 'Memory usage percentage (0-100)',
  `last_active` TIMESTAMP NULL COMMENT 'Last time resource was actively used',
  `checked_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT 'When metrics were collected',
  
  -- Constraints
  PRIMARY KEY (`metric_id`),
  
  -- Foreign Keys
  CONSTRAINT `fk_metrics_resource` 
    FOREIGN KEY (`resource_id`) REFERENCES `Resources`(`resource_id`) 
    ON DELETE CASCADE
) ENGINE=InnoDB COMMENT='Resource utilization metrics for waste detection';

/* ----------------------------------------------------------------------------
   TABLE 6: Recommendations
   Purpose: Stores cost optimization recommendations
   Normalization: Separated entity - recommendations are generated based on
                  metrics analysis but stored independently for tracking
   Foreign Keys:
   - resource_id → Resources.resource_id (CASCADE: delete recs with resource)
---------------------------------------------------------------------------- */
CREATE TABLE `Recommendations` (
  `rec_id` INT AUTO_INCREMENT,
  `resource_id` INT NOT NULL,
  `type` VARCHAR(50) COMMENT 'stop, delete, downgrade, resize',
  `text` TEXT NOT NULL COMMENT 'Human-readable recommendation message',
  `potential_savings` DECIMAL(10, 2) COMMENT 'Estimated monthly savings in USD',
  `priority` VARCHAR(20) DEFAULT 'medium' COMMENT 'low, medium, high, critical',
  `status` VARCHAR(20) DEFAULT 'pending' COMMENT 'pending, applied, ignored',
  `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  
  -- Constraints
  PRIMARY KEY (`rec_id`),
  
  -- Foreign Keys
  CONSTRAINT `fk_recommendations_resource` 
    FOREIGN KEY (`resource_id`) REFERENCES `Resources`(`resource_id`) 
    ON DELETE CASCADE
) ENGINE=InnoDB COMMENT='Cost optimization recommendations';

/* ----------------------------------------------------------------------------
   TABLE 7: CostAlerts
   Purpose: Stores budget threshold alerts for users
   Normalization: Separated from User - alerts are transactional data
                  with different lifecycle than user profile data
   Foreign Keys:
   - UID → User.UID (CASCADE: delete alerts with user)
   - account_id → UserCloudAccount.account_id (CASCADE: delete alerts with account)
---------------------------------------------------------------------------- */
CREATE TABLE `CostAlerts` (
  `alert_id` INT AUTO_INCREMENT,
  `UID` INT NOT NULL,
  `account_id` INT NOT NULL,
  `alert_type` VARCHAR(50) COMMENT 'threshold_exceeded, spike_detected',
  `threshold_amount` DECIMAL(10, 2) COMMENT 'User-defined cost threshold',
  `current_amount` DECIMAL(10, 2) COMMENT 'Actual current cost',
  `message` TEXT COMMENT 'Alert message to display',
  `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  
  -- Constraints
  PRIMARY KEY (`alert_id`),
  
  -- Foreign Keys
  CONSTRAINT `fk_alerts_user` 
    FOREIGN KEY (`UID`) REFERENCES `User`(`UID`) 
    ON DELETE CASCADE,
  CONSTRAINT `fk_alerts_account` 
    FOREIGN KEY (`account_id`) REFERENCES `UserCloudAccount`(`account_id`) 
    ON DELETE CASCADE
) ENGINE=InnoDB COMMENT='Budget threshold and cost spike alerts';

/* ----------------------------------------------------------------------------
   TABLE 8: OptimizationHistory
   Purpose: Tracks history of applied optimizations
   Normalization: Audit table linking recommendations to actions taken
   Foreign Keys:
   - resource_id → Resources.resource_id (CASCADE: delete history with resource)
   - rec_id → Recommendations.rec_id (SET NULL: keep history even if rec deleted)
   - applied_by → User.UID (SET NULL: keep history even if user deleted)
---------------------------------------------------------------------------- */
CREATE TABLE `OptimizationHistory` (
  `history_id` INT AUTO_INCREMENT,
  `resource_id` INT NOT NULL,
  `rec_id` INT NULL,
  `action_taken` VARCHAR(50) COMMENT 'stopped, deleted, downgraded, no_action',
  `savings_achieved` DECIMAL(10, 2) COMMENT 'Actual savings in USD',
  `applied_by` INT NULL COMMENT 'User who applied the action',
  `applied_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  
  -- Constraints
  PRIMARY KEY (`history_id`),
  
  -- Foreign Keys
  CONSTRAINT `fk_history_resource` 
    FOREIGN KEY (`resource_id`) REFERENCES `Resources`(`resource_id`) 
    ON DELETE CASCADE,
  CONSTRAINT `fk_history_recommendation` 
    FOREIGN KEY (`rec_id`) REFERENCES `Recommendations`(`rec_id`) 
    ON DELETE SET NULL,
  CONSTRAINT `fk_history_user` 
    FOREIGN KEY (`applied_by`) REFERENCES `User`(`UID`) 
    ON DELETE SET NULL
) ENGINE=InnoDB COMMENT='History of applied cost optimizations';

/* ----------------------------------------------------------------------------
   TABLE 9: CostHistory
   Purpose: Stores daily cost breakdown by category
   Normalization: Time-series cost data separated from UserCloudAccount
                  for efficient historical analysis and reporting
   Foreign Keys:
   - account_id → UserCloudAccount.account_id (CASCADE: delete history with account)
---------------------------------------------------------------------------- */
CREATE TABLE `CostHistory` (
  `cost_id` INT AUTO_INCREMENT,
  `account_id` INT NOT NULL,
  `date` DATE NOT NULL COMMENT 'Date of cost record',
  `total_cost` DECIMAL(10, 2) COMMENT 'Total cost for that day',
  `vm_cost` DECIMAL(10, 2) COMMENT 'Cost from VMs',
  `storage_cost` DECIMAL(10, 2) COMMENT 'Cost from storage',
  `database_cost` DECIMAL(10, 2) COMMENT 'Cost from databases',
  `recorded_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  
  -- Constraints
  PRIMARY KEY (`cost_id`),
  
  -- Foreign Keys
  CONSTRAINT `fk_costhistory_account` 
    FOREIGN KEY (`account_id`) REFERENCES `UserCloudAccount`(`account_id`) 
    ON DELETE CASCADE
) ENGINE=InnoDB COMMENT='Daily cost tracking by category';

/* ============================================================================
   SECTION 4: CREATE INDEXES
   Purpose: Optimize frequently queried columns for better performance
============================================================================ */

-- Index on Resources.status for filtering running/stopped/idle resources
CREATE INDEX `idx_resources_status` ON `Resources`(`status`);

-- Index on Resources.cost_per_hour for cost-based sorting and filtering
CREATE INDEX `idx_resources_cost` ON `Resources`(`cost_per_hour`);

-- Index on UsageMetrics.cpu_usage for identifying underutilized resources
CREATE INDEX `idx_metrics_cpu` ON `UsageMetrics`(`cpu_usage`);

-- Index on Recommendations.status for filtering pending/applied recommendations
CREATE INDEX `idx_recommendations_status` ON `Recommendations`(`status`);

-- Index on Recommendations.priority for sorting by urgency
CREATE INDEX `idx_recommendations_priority` ON `Recommendations`(`priority`);

-- Index on CostHistory.date for date-range queries and trend analysis
CREATE INDEX `idx_costhistory_date` ON `CostHistory`(`date`);

/* ============================================================================
   SECTION 5: INSERT SAMPLE DATA
============================================================================ */

/* ----------------------------------------------------------------------------
   5.1: Insert Users
---------------------------------------------------------------------------- */
INSERT INTO `User` (`name`, `email`, `password`) VALUES
  ('Admin User', 'admin@cseo.com', 'hashed_admin_123'),
  ('John Doe', 'john.doe@example.com', 'hashed_john_456');

/* ----------------------------------------------------------------------------
   5.2: Insert Cloud Providers
---------------------------------------------------------------------------- */
INSERT INTO `CloudProvider` (`name`, `cloud_provider_name`) VALUES
  ('AWS', 'Amazon Web Services'),
  ('Azure', 'Microsoft Azure'),
  ('GCP', 'Google Cloud Platform');

/* ----------------------------------------------------------------------------
   5.3: Insert User Cloud Accounts
   - John (UID=2) has AWS account (CPID=1) and Azure account (CPID=2)
---------------------------------------------------------------------------- */
INSERT INTO `UserCloudAccount` (`UID`, `CPID`, `access_key`, `secret_key`, `is_active`) VALUES
  (2, 1, 'AKIAIOSFODNN7EXAMPLE', 'wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY', TRUE),
  (2, 2, 'azure_key_123', 'azure_secret_456', TRUE);

/* ----------------------------------------------------------------------------
   5.4: Insert Resources
   - AWS resources (account_id=1, CPID=1)
   - Azure resources (account_id=2, CPID=2)
---------------------------------------------------------------------------- */
INSERT INTO `Resources` (`account_id`, `CPID`, `name`, `type`, `region`, `status`, `cost_per_hour`) VALUES
  -- AWS Resources (account_id=1, CPID=1)
  (1, 1, 'web-server-01', 'VM', 'us-east-1', 'running', 0.5000),
  (1, 1, 'backup-server', 'VM', 'us-west-2', 'running', 0.7500),
  (1, 1, 'log-bucket-2024', 'Storage', 'us-east-1', 'idle', 0.0200),
  -- Azure Resources (account_id=2, CPID=2)
  (2, 2, 'prod-sql-db', 'Database', 'eastus', 'running', 1.2000),
  (2, 2, 'db-backup-snap', 'Snapshot', 'eastus', 'idle', 0.0100);

/* ----------------------------------------------------------------------------
   5.5: Insert Usage Metrics
   - Metrics for each resource showing utilization patterns
---------------------------------------------------------------------------- */
INSERT INTO `UsageMetrics` (`resource_id`, `cpu_usage`, `memory_usage`, `last_active`) VALUES
  -- web-server-01 (resource_id=1): High utilization, recently active
  (1, 85.00, 60.00, DATE_SUB(NOW(), INTERVAL 5 MINUTE)),
  
  -- backup-server (resource_id=2): Low utilization, idle for 48 hours
  (2, 5.00, 10.00, DATE_SUB(NOW(), INTERVAL 48 HOUR)),
  
  -- log-bucket-2024 (resource_id=3): No utilization, idle for 60 days
  (3, 0.00, 0.00, DATE_SUB(NOW(), INTERVAL 60 DAY)),
  
  -- prod-sql-db (resource_id=4): Moderate utilization, recently active
  (4, 45.00, 75.00, DATE_SUB(NOW(), INTERVAL 10 MINUTE)),
  
  -- db-backup-snap (resource_id=5): No utilization, idle for 30 days
  (5, 0.00, 0.00, DATE_SUB(NOW(), INTERVAL 30 DAY));

/* ----------------------------------------------------------------------------
   5.6: Insert Recommendations
   - Cost optimization suggestions based on usage metrics
---------------------------------------------------------------------------- */
INSERT INTO `Recommendations` (`resource_id`, `type`, `text`, `potential_savings`, `priority`, `status`) VALUES
  -- Recommendation for backup-server (resource_id=2)
  (2, 'stop', 
   'Server "backup-server" has been idle for 48 hours with only 5% CPU usage. Consider stopping this instance to save costs. You can restart it when needed.', 
   540.00, 'high', 'pending'),
  
  -- Recommendation for log-bucket-2024 (resource_id=3)
  (3, 'delete', 
   'Storage bucket "log-bucket-2024" has been empty and unused for 60 days. Consider deleting this resource if logs are no longer needed.', 
   14.40, 'medium', 'pending'),
  
  -- Recommendation for db-backup-snap (resource_id=5)
  (5, 'delete', 
   'Snapshot "db-backup-snap" is 30 days old and may no longer be needed for recovery. Review and delete if obsolete.', 
   7.20, 'low', 'pending');

/* ----------------------------------------------------------------------------
   5.7: Insert Cost Alerts
   - Alert for John when AWS costs exceed threshold
---------------------------------------------------------------------------- */
INSERT INTO `CostAlerts` (`UID`, `account_id`, `alert_type`, `threshold_amount`, `current_amount`, `message`) VALUES
  (2, 1, 'threshold_exceeded', 100.00, 125.00, 
   'ALERT: Your AWS account cost has exceeded your threshold of $100.00. Current spending: $125.00. Review your resources to identify potential savings.');

/* ----------------------------------------------------------------------------
   5.8: Insert Cost History
   - Last 7 days of cost data for John's AWS account showing increasing trend
---------------------------------------------------------------------------- */
INSERT INTO `CostHistory` (`account_id`, `date`, `total_cost`, `vm_cost`, `storage_cost`, `database_cost`) VALUES
  (1, DATE_SUB(CURDATE(), INTERVAL 7 DAY), 28.50, 25.00, 2.50, 1.00),
  (1, DATE_SUB(CURDATE(), INTERVAL 6 DAY), 30.25, 26.50, 2.75, 1.00),
  (1, DATE_SUB(CURDATE(), INTERVAL 5 DAY), 32.00, 28.00, 3.00, 1.00),
  (1, DATE_SUB(CURDATE(), INTERVAL 4 DAY), 35.75, 31.50, 3.25, 1.00),
  (1, DATE_SUB(CURDATE(), INTERVAL 3 DAY), 38.50, 34.00, 3.50, 1.00),
  (1, DATE_SUB(CURDATE(), INTERVAL 2 DAY), 42.00, 37.50, 3.50, 1.00),
  (1, DATE_SUB(CURDATE(), INTERVAL 1 DAY), 45.50, 40.50, 4.00, 1.00);

/* ============================================================================
   SECTION 6: VERIFICATION QUERIES
   Purpose: Verify successful database setup and data insertion
============================================================================ */

-- Display all tables in the database
SELECT '=== VERIFICATION: SHOW ALL TABLES ===' AS 'Section';
SHOW TABLES;

-- Count records in key tables
SELECT '=== VERIFICATION: RECORD COUNTS ===' AS 'Section';

SELECT COUNT(*) AS user_count FROM `User`;
SELECT COUNT(*) AS provider_count FROM `CloudProvider`;
SELECT COUNT(*) AS account_count FROM `UserCloudAccount`;
SELECT COUNT(*) AS resource_count FROM `Resources`;
SELECT COUNT(*) AS metrics_count FROM `UsageMetrics`;
SELECT COUNT(*) AS recommendation_count FROM `Recommendations`;
SELECT COUNT(*) AS alert_count FROM `CostAlerts`;
SELECT COUNT(*) AS cost_history_count FROM `CostHistory`;

-- Display table structures
SELECT '=== VERIFICATION: TABLE STRUCTURES ===' AS 'Section';

DESCRIBE `User`;
DESCRIBE `CloudProvider`;
DESCRIBE `UserCloudAccount`;
DESCRIBE `Resources`;
DESCRIBE `UsageMetrics`;
DESCRIBE `Recommendations`;
DESCRIBE `CostAlerts`;
DESCRIBE `OptimizationHistory`;
DESCRIBE `CostHistory`;

-- Sample data verification queries
SELECT '=== VERIFICATION: SAMPLE DATA ===' AS 'Section';

-- Show all users
SELECT 'Users:' AS 'Data';
SELECT `UID`, `name`, `email`, `created_at` FROM `User`;

-- Show all cloud providers
SELECT 'Cloud Providers:' AS 'Data';
SELECT * FROM `CloudProvider`;

-- Show resources with their accounts and providers
SELECT 'Resources with Account Info:' AS 'Data';
SELECT 
  r.`resource_id`,
  r.`name` AS resource_name,
  r.`type`,
  r.`region`,
  r.`status`,
  r.`cost_per_hour`,
  cp.`name` AS provider,
  u.`name` AS owner
FROM `Resources` r
JOIN `UserCloudAccount` uca ON r.`account_id` = uca.`account_id`
JOIN `CloudProvider` cp ON r.`CPID` = cp.`CPID`
JOIN `User` u ON uca.`UID` = u.`UID`;

-- Show pending recommendations with resource details
SELECT 'Pending Recommendations:' AS 'Data';
SELECT 
  rec.`rec_id`,
  r.`name` AS resource_name,
  rec.`type` AS recommendation_type,
  rec.`potential_savings`,
  rec.`priority`,
  rec.`status`
FROM `Recommendations` rec
JOIN `Resources` r ON rec.`resource_id` = r.`resource_id`
WHERE rec.`status` = 'pending'
ORDER BY 
  CASE rec.`priority` 
    WHEN 'critical' THEN 1 
    WHEN 'high' THEN 2 
    WHEN 'medium' THEN 3 
    WHEN 'low' THEN 4 
  END;

-- Show cost trend for last 7 days
SELECT 'Cost History (Last 7 Days):' AS 'Data';
SELECT 
  `date`,
  `total_cost`,
  `vm_cost`,
  `storage_cost`,
  `database_cost`
FROM `CostHistory`
ORDER BY `date`;

SELECT '=== DATABASE SETUP COMPLETED SUCCESSFULLY ===' AS 'Status';

/* ============================================================================
   END OF SCRIPT
   
   SUMMARY:
   - Created database: cseo_db
   - Created 9 tables following 3NF normalization
   - Added indexes on frequently queried columns
   - Inserted sample data for testing
   - Verified setup with sample queries
   
   NEXT STEPS:
   - Phase 2: Create stored procedures and functions
   - Phase 3: Create views for reporting
   - Phase 4: Implement triggers for automation
============================================================================ */
