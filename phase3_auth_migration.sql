-- ============================================================================
-- CSEO Phase 3: User Authentication & Multi-Cloud Credentials Migration
-- ============================================================================
-- This migration adds fields needed for:
-- 1. User authentication (password hash, tokens)
-- 2. Multi-cloud credentials storage (Azure, AWS, GCP)
-- 3. User session management
-- ============================================================================

USE `cseo_db`;

-- ============================================================================
-- 1. ALTER USER TABLE - Add authentication fields
-- ============================================================================

-- Add password_hash column if using bcrypt (existing password column can be reused)
-- Add session/token management fields
ALTER TABLE `User`
    ADD COLUMN IF NOT EXISTS `is_active` BOOLEAN DEFAULT TRUE COMMENT 'Account active status',
    ADD COLUMN IF NOT EXISTS `last_login` TIMESTAMP NULL COMMENT 'Last successful login',
    ADD COLUMN IF NOT EXISTS `email_verified` BOOLEAN DEFAULT FALSE COMMENT 'Email verified status';

-- ============================================================================
-- 2. CREATE CLOUD CREDENTIALS TABLE - Store encrypted provider credentials
-- ============================================================================

DROP TABLE IF EXISTS `CloudCredentials`;

CREATE TABLE `CloudCredentials` (
    `credential_id` INT AUTO_INCREMENT,
    `account_id` INT NOT NULL COMMENT 'Links to UserCloudAccount',
    
    -- Azure Credentials
    `azure_tenant_id` VARCHAR(500) NULL COMMENT 'Encrypted Azure Tenant ID',
    `azure_client_id` VARCHAR(500) NULL COMMENT 'Encrypted Azure App Client ID',
    `azure_client_secret` VARCHAR(500) NULL COMMENT 'Encrypted Azure Client Secret',
    `azure_subscription_id` VARCHAR(500) NULL COMMENT 'Encrypted Azure Subscription ID',
    
    -- AWS Credentials
    `aws_access_key` VARCHAR(500) NULL COMMENT 'Encrypted AWS Access Key ID',
    `aws_secret_key` VARCHAR(500) NULL COMMENT 'Encrypted AWS Secret Access Key',
    `aws_region` VARCHAR(50) DEFAULT 'us-east-1' COMMENT 'Default AWS region',
    
    -- GCP Credentials
    `gcp_project_id` VARCHAR(500) NULL COMMENT 'Encrypted GCP Project ID',
    `gcp_service_account_json` TEXT NULL COMMENT 'Encrypted GCP Service Account JSON',
    
    -- Status
    `is_valid` BOOLEAN DEFAULT TRUE COMMENT 'Are credentials valid/working',
    `last_verified` TIMESTAMP NULL COMMENT 'Last successful API connection',
    `last_error` TEXT NULL COMMENT 'Last error message if any',
    `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    `updated_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    
    PRIMARY KEY (`credential_id`),
    UNIQUE KEY `uk_account_creds` (`account_id`),
    
    CONSTRAINT `fk_creds_account`
        FOREIGN KEY (`account_id`) REFERENCES `UserCloudAccount`(`account_id`)
        ON DELETE CASCADE
) ENGINE=InnoDB COMMENT='Encrypted cloud provider credentials';

-- ============================================================================
-- 3. CREATE USER SESSIONS TABLE - For JWT token management
-- ============================================================================

DROP TABLE IF EXISTS `UserSessions`;

CREATE TABLE `UserSessions` (
    `session_id` INT AUTO_INCREMENT,
    `UID` INT NOT NULL,
    `token_hash` VARCHAR(255) NOT NULL COMMENT 'Hashed JWT token for verification',
    `device_info` VARCHAR(255) NULL COMMENT 'Browser/device identifier',
    `ip_address` VARCHAR(45) NULL COMMENT 'Client IP address',
    `expires_at` TIMESTAMP NOT NULL COMMENT 'Token expiration time',
    `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    PRIMARY KEY (`session_id`),
    INDEX `idx_user_sessions` (`UID`),
    INDEX `idx_token_lookup` (`token_hash`),
    
    CONSTRAINT `fk_sessions_user`
        FOREIGN KEY (`UID`) REFERENCES `User`(`UID`)
        ON DELETE CASCADE
) ENGINE=InnoDB COMMENT='Active user sessions for token management';

-- ============================================================================
-- 4. CREATE DATA COLLECTION JOBS TABLE - Track background worker status
-- ============================================================================

DROP TABLE IF EXISTS `DataCollectionJobs`;

CREATE TABLE `DataCollectionJobs` (
    `job_id` INT AUTO_INCREMENT,
    `account_id` INT NOT NULL,
    `job_type` VARCHAR(50) NOT NULL COMMENT 'full_sync, metrics_only, costs_only',
    `status` VARCHAR(20) DEFAULT 'pending' COMMENT 'pending, running, completed, failed',
    `started_at` TIMESTAMP NULL,
    `completed_at` TIMESTAMP NULL,
    `resources_synced` INT DEFAULT 0,
    `metrics_synced` INT DEFAULT 0,
    `costs_synced` INT DEFAULT 0,
    `error_message` TEXT NULL,
    `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    PRIMARY KEY (`job_id`),
    INDEX `idx_job_account` (`account_id`),
    INDEX `idx_job_status` (`status`),
    
    CONSTRAINT `fk_jobs_account`
        FOREIGN KEY (`account_id`) REFERENCES `UserCloudAccount`(`account_id`)
        ON DELETE CASCADE
) ENGINE=InnoDB COMMENT='Background data collection job tracking';

-- ============================================================================
-- 5. CREATE ALERT SETTINGS TABLE - User-defined alert thresholds
-- ============================================================================

DROP TABLE IF EXISTS `AlertSettings`;

CREATE TABLE `AlertSettings` (
    `setting_id` INT AUTO_INCREMENT,
    `account_id` INT NOT NULL,
    `daily_threshold` DECIMAL(10, 2) NULL COMMENT 'Daily cost alert threshold',
    `monthly_threshold` DECIMAL(10, 2) NULL COMMENT 'Monthly cost alert threshold',
    `spike_percentage` INT DEFAULT 50 COMMENT 'Alert if cost spikes by this %',
    `email_alerts` BOOLEAN DEFAULT TRUE COMMENT 'Send email notifications',
    `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    `updated_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    
    PRIMARY KEY (`setting_id`),
    UNIQUE KEY `uk_account_settings` (`account_id`),
    
    CONSTRAINT `fk_settings_account`
        FOREIGN KEY (`account_id`) REFERENCES `UserCloudAccount`(`account_id`)
        ON DELETE CASCADE
) ENGINE=InnoDB COMMENT='User-defined alert thresholds per account';

-- ============================================================================
-- 6. INSERT DEFAULT CLOUD PROVIDERS (if not exist)
-- ============================================================================

INSERT IGNORE INTO `CloudProvider` (`CPID`, `name`, `cloud_provider_name`) VALUES
(1, 'AWS', 'Amazon Web Services'),
(2, 'Azure', 'Microsoft Azure'),
(3, 'GCP', 'Google Cloud Platform');

-- ============================================================================
-- DONE! Run this after phase1 and phase2 scripts
-- ============================================================================

SELECT 'Phase 3 Migration Complete!' AS status;
SELECT 'New tables created: CloudCredentials, UserSessions, DataCollectionJobs, AlertSettings' AS info;
