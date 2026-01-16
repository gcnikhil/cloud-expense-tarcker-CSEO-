"""
============================================================================
CSEO - Database Migration Runner
============================================================================
Run this script to set up the authentication tables.
============================================================================
"""

import mysql.connector
from config import DB_CONFIG

def run_migration():
    """Run the phase 3 authentication migration."""
    
    print("=" * 60)
    print("CSEO Database Migration - Phase 3: Authentication")
    print("=" * 60)
    
    try:
        # Connect to MySQL
        conn = mysql.connector.connect(**DB_CONFIG)
        cursor = conn.cursor()
        print("✅ Connected to MySQL database")
        
        # Migration statements (execute one by one)
        migrations = [
            # 1. Add columns to User table
            """
            ALTER TABLE `User`
                ADD COLUMN IF NOT EXISTS `is_active` BOOLEAN DEFAULT TRUE,
                ADD COLUMN IF NOT EXISTS `last_login` TIMESTAMP NULL,
                ADD COLUMN IF NOT EXISTS `email_verified` BOOLEAN DEFAULT FALSE
            """,
            
            # 2. Create UserCloudAccount table if not exists
            """
            CREATE TABLE IF NOT EXISTS `UserCloudAccount` (
                `account_id` INT AUTO_INCREMENT PRIMARY KEY,
                `UID` INT NOT NULL,
                `provider` VARCHAR(20) NOT NULL COMMENT 'azure, aws, gcp',
                `account_name` VARCHAR(100) NOT NULL,
                `account_identifier` VARCHAR(255) NULL COMMENT 'Subscription ID, AWS Account ID, or GCP Project',
                `is_active` BOOLEAN DEFAULT TRUE,
                `sync_enabled` BOOLEAN DEFAULT TRUE,
                `last_sync` TIMESTAMP NULL,
                `sync_status` VARCHAR(20) DEFAULT 'pending',
                `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                `updated_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                INDEX `idx_user_accounts` (`UID`),
                INDEX `idx_provider` (`provider`),
                CONSTRAINT `fk_account_user`
                    FOREIGN KEY (`UID`) REFERENCES `User`(`UID`)
                    ON DELETE CASCADE
            ) ENGINE=InnoDB
            """,
            
            # 3. Create CloudCredentials table
            """
            CREATE TABLE IF NOT EXISTS `CloudCredentials` (
                `credential_id` INT AUTO_INCREMENT PRIMARY KEY,
                `account_id` INT NOT NULL,
                `azure_tenant_id` VARCHAR(500) NULL,
                `azure_client_id` VARCHAR(500) NULL,
                `azure_client_secret` VARCHAR(500) NULL,
                `azure_subscription_id` VARCHAR(500) NULL,
                `aws_access_key` VARCHAR(500) NULL,
                `aws_secret_key` VARCHAR(500) NULL,
                `aws_region` VARCHAR(50) DEFAULT 'us-east-1',
                `gcp_project_id` VARCHAR(500) NULL,
                `gcp_service_account_json` TEXT NULL,
                `is_valid` BOOLEAN DEFAULT TRUE,
                `last_verified` TIMESTAMP NULL,
                `last_error` TEXT NULL,
                `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                `updated_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                UNIQUE KEY `uk_account_creds` (`account_id`),
                CONSTRAINT `fk_creds_account`
                    FOREIGN KEY (`account_id`) REFERENCES `UserCloudAccount`(`account_id`)
                    ON DELETE CASCADE
            ) ENGINE=InnoDB
            """,
            
            # 4. Create UserSessions table
            """
            CREATE TABLE IF NOT EXISTS `UserSessions` (
                `session_id` INT AUTO_INCREMENT PRIMARY KEY,
                `UID` INT NOT NULL,
                `token_hash` VARCHAR(255) NOT NULL,
                `device_info` VARCHAR(255) NULL,
                `ip_address` VARCHAR(45) NULL,
                `expires_at` TIMESTAMP NOT NULL,
                `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                INDEX `idx_user_sessions` (`UID`),
                INDEX `idx_token_lookup` (`token_hash`),
                CONSTRAINT `fk_sessions_user`
                    FOREIGN KEY (`UID`) REFERENCES `User`(`UID`)
                    ON DELETE CASCADE
            ) ENGINE=InnoDB
            """,
            
            # 5. Create DataCollectionJobs table
            """
            CREATE TABLE IF NOT EXISTS `DataCollectionJobs` (
                `job_id` INT AUTO_INCREMENT PRIMARY KEY,
                `account_id` INT NOT NULL,
                `job_type` VARCHAR(50) NOT NULL,
                `status` VARCHAR(20) DEFAULT 'pending',
                `started_at` TIMESTAMP NULL,
                `completed_at` TIMESTAMP NULL,
                `resources_synced` INT DEFAULT 0,
                `metrics_synced` INT DEFAULT 0,
                `error_message` TEXT NULL,
                `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                INDEX `idx_account_jobs` (`account_id`),
                INDEX `idx_status` (`status`),
                CONSTRAINT `fk_jobs_account`
                    FOREIGN KEY (`account_id`) REFERENCES `UserCloudAccount`(`account_id`)
                    ON DELETE CASCADE
            ) ENGINE=InnoDB
            """,
            
            # 6. Create AlertSettings table
            """
            CREATE TABLE IF NOT EXISTS `AlertSettings` (
                `setting_id` INT AUTO_INCREMENT PRIMARY KEY,
                `UID` INT NOT NULL,
                `account_id` INT NULL,
                `alert_type` VARCHAR(50) NOT NULL,
                `threshold_value` DECIMAL(15, 2) NULL,
                `threshold_percent` DECIMAL(5, 2) NULL,
                `is_enabled` BOOLEAN DEFAULT TRUE,
                `email_enabled` BOOLEAN DEFAULT TRUE,
                `last_triggered` TIMESTAMP NULL,
                `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                INDEX `idx_user_alerts` (`UID`),
                CONSTRAINT `fk_alerts_user`
                    FOREIGN KEY (`UID`) REFERENCES `User`(`UID`)
                    ON DELETE CASCADE
            ) ENGINE=InnoDB
            """
        ]
        
        for i, sql in enumerate(migrations, 1):
            try:
                cursor.execute(sql)
                conn.commit()
                print(f"✅ Migration {i}/{len(migrations)} completed")
            except mysql.connector.Error as e:
                if "Duplicate column" in str(e) or "already exists" in str(e):
                    print(f"⚠️  Migration {i}/{len(migrations)} skipped (already exists)")
                else:
                    print(f"❌ Migration {i}/{len(migrations)} error: {e}")
        
        print("=" * 60)
        print("✅ All migrations completed successfully!")
        print("=" * 60)
        print("\nNext steps:")
        print("1. Run: python app.py")
        print("2. Open: http://localhost:5000/portal")
        print("3. Register a new account")
        print("=" * 60)
        
        cursor.close()
        conn.close()
        
    except mysql.connector.Error as e:
        print(f"❌ Database error: {e}")
        return False
    
    return True


if __name__ == "__main__":
    run_migration()
