"""
============================================================================
CLOUD SUBSCRIPTION EXPENSE OPTIMIZER (CSEO) - CONFIGURATION
============================================================================

This file contains all configuration settings for the CSEO backend.
Keep sensitive data (passwords, API keys) in environment variables for production.

Usage:
    from config import DB_CONFIG, IDLE_CPU_THRESHOLD

============================================================================
"""

import os
from dotenv import load_dotenv

# Load environment variables from .env file (if exists)
load_dotenv()

# ============================================================================
# DATABASE CONFIGURATION
# ============================================================================
# Connection settings for MySQL database
# For production: Use environment variables instead of hardcoded values
#
# Example .env file:
#   DB_HOST=localhost
#   DB_USER=root
#   DB_PASSWORD=your_secure_password
#   DB_NAME=cseo_db

DB_CONFIG = {
    'host': os.getenv('DB_HOST', 'localhost'),
    'user': os.getenv('DB_USER', 'root'),
    'password': os.getenv('DB_PASSWORD', 'Mysql@9876'),  # Replace with your MySQL password
    'database': os.getenv('DB_NAME', 'cseo_db')
}

# ============================================================================
# IDLE RESOURCE THRESHOLDS
# ============================================================================
# These thresholds determine when a resource is considered "idle" or wasteful

# CPU usage percentage below which a resource is considered idle
# Resources with CPU < 10% are likely not being used effectively
IDLE_CPU_THRESHOLD = 10

# Hours of inactivity before a resource is flagged as idle
# 48 hours = 2 days without activity
IDLE_HOURS_THRESHOLD = 48

# Memory usage threshold for underutilization detection
IDLE_MEMORY_THRESHOLD = 20

# ============================================================================
# COST CALCULATION CONSTANTS
# ============================================================================

# Average hours in a month (365 days / 12 months * 24 hours)
# Used to calculate monthly costs from hourly rates
HOURS_PER_MONTH = 730

# Hours in a day (for daily cost calculations)
HOURS_PER_DAY = 24

# ============================================================================
# RECOMMENDATION PRIORITY THRESHOLDS
# ============================================================================
# Monthly savings thresholds for recommendation priority levels

PRIORITY_CRITICAL_THRESHOLD = 400  # Savings > $400/month = Critical
PRIORITY_HIGH_THRESHOLD = 150      # Savings $150-$400 = High
PRIORITY_MEDIUM_THRESHOLD = 50     # Savings $50-$150 = Medium
# Below $50 = Low priority

# ============================================================================
# ALERT THRESHOLDS
# ============================================================================

# Percentage increase that triggers a cost spike alert
COST_SPIKE_THRESHOLD = 25  # 25% increase from average

# Default daily budget threshold (can be overridden per user)
DEFAULT_DAILY_BUDGET = 100.00

# ============================================================================
# APPLICATION SETTINGS
# ============================================================================

# Flask settings
DEBUG_MODE = os.getenv('FLASK_DEBUG', 'True').lower() == 'true'
SECRET_KEY = os.getenv('SECRET_KEY', 'dev-secret-key-change-in-production')

# API settings
API_PREFIX = '/api/v1'

# ============================================================================
# NOTES FOR PRODUCTION DEPLOYMENT
# ============================================================================
#
# 1. Create a .env file with your production settings:
#    DB_HOST=your-database-host
#    DB_USER=your-username
#    DB_PASSWORD=your-secure-password
#    DB_NAME=cseo_db
#    FLASK_DEBUG=False
#    SECRET_KEY=generate-a-random-secret-key
#
# 2. Never commit .env file to version control
#
# 3. Add .env to your .gitignore file
#
# 4. For cloud deployment, use the platform's environment variable settings
#
# ============================================================================
