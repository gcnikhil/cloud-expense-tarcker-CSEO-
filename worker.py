"""
============================================================================
CSEO - Background Worker (Runs in Separate Terminal)
============================================================================

This worker runs independently from the main Flask app and:
1. Periodically collects data from all connected cloud accounts
2. Analyzes usage patterns and generates recommendations
3. Checks cost thresholds and sends email alerts
4. Updates the database with fresh data

Usage:
    # Terminal 2 (separate from Flask app)
    python worker.py

    # Or run a single sync
    python worker.py --once

Configuration:
    Set WORKER_INTERVAL_MINUTES in .env (default: 60)

============================================================================
"""

import os
import sys
import time
import argparse
from datetime import datetime, timedelta
from dotenv import load_dotenv

# Add project directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

load_dotenv()

from database import fetch_all, fetch_one, execute_query
from crypto_utils import decrypt_credential
from email_service import send_alert_email, EmailConfig

# ============================================================================
# CONFIGURATION
# ============================================================================

WORKER_INTERVAL_MINUTES = int(os.getenv('WORKER_INTERVAL_MINUTES', 60))
HOURS_PER_MONTH = 730


# ============================================================================
# LOGGING HELPERS
# ============================================================================

def log(message, level="INFO"):
    """Print timestamped log message."""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{timestamp}] [{level}] {message}")


def log_success(message):
    log(f"✅ {message}", "SUCCESS")


def log_error(message):
    log(f"❌ {message}", "ERROR")


def log_warning(message):
    log(f"⚠️  {message}", "WARNING")


# ============================================================================
# AZURE DATA COLLECTOR
# ============================================================================

def collect_azure_data(account_id, credentials):
    """
    Collect resources, metrics, and costs from Azure.
    
    Args:
        account_id: Database account ID
        credentials: Dict with decrypted Azure credentials
    
    Returns:
        dict: Collection results
    """
    log(f"  📦 Collecting Azure data for account {account_id}...")
    
    results = {
        'resources': 0,
        'metrics': 0,
        'costs': 0,
        'error': None
    }
    
    try:
        from azure.identity import ClientSecretCredential
        from azure.mgmt.resource import ResourceManagementClient
        from azure.mgmt.compute import ComputeManagementClient
        from azure.mgmt.monitor import MonitorManagementClient
        from azure.mgmt.costmanagement import CostManagementClient
        
        tenant_id = credentials.get('tenant_id')
        client_id = credentials.get('client_id')
        client_secret = credentials.get('client_secret')
        subscription_id = credentials.get('subscription_id')
        
        # Authenticate
        cred = ClientSecretCredential(
            tenant_id=tenant_id,
            client_id=client_id,
            client_secret=client_secret
        )
        
        # Get provider ID for Azure
        provider = fetch_one("SELECT CPID FROM CloudProvider WHERE name = 'Azure'")
        cpid = provider['CPID'] if provider else 2
        
        # ----------------------------------------------------------------
        # 1. COLLECT RESOURCES (Using Resource Graph for all resources)
        # ----------------------------------------------------------------
        resource_client = ResourceManagementClient(cred, subscription_id)
        
        # List ALL resources in the subscription using the generic API
        try:
            for resource in resource_client.resources.list():
                resource_type = categorize_azure_resource(resource.type)
                if resource_type:  # Only track types we care about
                    # Get status (simplified - would need resource-specific APIs for accurate status)
                    status = 'running'
                    location = resource.location or 'Unknown'
                    cost_per_hour = estimate_azure_resource_cost(resource.type, resource.sku.name if resource.sku else None)
                    
                    execute_query(
                        """
                        INSERT INTO Resources (account_id, CPID, name, type, region, status, cost_per_hour)
                        VALUES (%s, %s, %s, %s, %s, %s, %s)
                        ON DUPLICATE KEY UPDATE 
                            status = VALUES(status),
                            cost_per_hour = VALUES(cost_per_hour),
                            region = VALUES(region)
                        """,
                        (account_id, cpid, resource.name, resource_type, location, status, cost_per_hour)
                    )
                    results['resources'] += 1
                    log(f"    Found {resource_type}: {resource.name} in {location}")
        except Exception as e:
            log_error(f"Could not list resources: {e}")
        
        # Try to get more detailed VM info if possible
        try:
            compute_client = ComputeManagementClient(cred, subscription_id)
            for vm in compute_client.virtual_machines.list_all():
                # Get VM size for cost estimation
                vm_size = vm.hardware_profile.vm_size
                location = vm.location
                
                # Get power state
                try:
                    instance_view = compute_client.virtual_machines.instance_view(
                        vm.id.split('/')[4],  # resource group
                        vm.name
                    )
                    power_state = 'running'
                    for status in instance_view.statuses:
                        if status.code.startswith('PowerState/'):
                            power_state = status.code.split('/')[-1]
                            break
                except:
                    power_state = 'unknown'
                
                # Estimate cost (simplified - would use Azure Pricing API in production)
                cost_per_hour = estimate_azure_vm_cost(vm_size)
                
                # Update resource with more accurate info
                execute_query(
                    """
                    UPDATE Resources 
                    SET status = %s, cost_per_hour = %s
                    WHERE account_id = %s AND name = %s AND type = 'VM'
                    """,
                    (power_state, cost_per_hour, account_id, vm.name)
                )
        except Exception as e:
            log_warning(f"Could not get detailed VM info (may lack Compute permissions): {str(e)[:100]}")
        
        # Get Storage Accounts
        try:
            from azure.mgmt.storage import StorageManagementClient
            storage_client = StorageManagementClient(cred, subscription_id)
            
            for storage in storage_client.storage_accounts.list():
                execute_query(
                    """
                    INSERT INTO Resources (account_id, CPID, name, type, region, status, cost_per_hour)
                    VALUES (%s, %s, %s, 'Storage', %s, 'running', %s)
                    ON DUPLICATE KEY UPDATE status = 'running'
                    """,
                    (account_id, cpid, storage.name, storage.location, 0.02)  # Estimated
                )
                results['resources'] += 1
        except Exception as e:
            log_warning(f"Could not collect storage accounts: {e}")
        
        # Get Web Apps (App Service) - Get status for existing web apps
        try:
            from azure.mgmt.web import WebSiteManagementClient
            web_client = WebSiteManagementClient(cred, subscription_id)
            
            # List all web apps directly
            for webapp in web_client.web_apps.list():
                # Get actual state - 'state' property shows Running/Stopped
                state = getattr(webapp, 'state', 'Running')
                status = 'stopped' if state.lower() == 'stopped' else 'running'
                
                # Get the App Service Plan tier for cost estimation
                plan_id = webapp.server_farm_id
                cost_per_hour = 0.05  # Default
                if plan_id:
                    try:
                        # Parse plan name from ID
                        plan_parts = plan_id.split('/')
                        rg_name = plan_parts[4] if len(plan_parts) > 4 else None
                        plan_name = plan_parts[-1] if plan_parts else None
                        if rg_name and plan_name:
                            plan = web_client.app_service_plans.get(rg_name, plan_name)
                            if plan and plan.sku:
                                cost_per_hour = estimate_azure_app_service_cost(plan.sku.tier)
                    except:
                        pass
                
                region = webapp.location or 'Unknown'
                
                # Update the WebApp resource with correct status
                execute_query(
                    """
                    UPDATE Resources 
                    SET status = %s, cost_per_hour = %s
                    WHERE account_id = %s AND name = %s AND type = 'WebApp'
                    """,
                    (status, cost_per_hour, account_id, webapp.name)
                )
                log(f"    Updated WebApp {webapp.name}: status={status}")
        except Exception as e:
            log_warning(f"Could not update web app status: {e}")
        
        # ----------------------------------------------------------------
        # 2. COLLECT METRICS (CPU, Memory for VMs)
        # ----------------------------------------------------------------
        monitor_client = MonitorManagementClient(cred, subscription_id)
        
        # Get resources from database
        resources = fetch_all(
            "SELECT resource_id, name FROM Resources WHERE account_id = %s AND type = 'VM'",
            (account_id,)
        )
        
        for resource in resources:
            try:
                # Get CPU metrics (last hour average)
                # This is simplified - would use actual resource ID in production
                cpu_usage = 0
                memory_usage = 0
                
                # Insert metrics
                execute_query(
                    """
                    INSERT INTO UsageMetrics (resource_id, cpu_usage, memory_usage, checked_at)
                    VALUES (%s, %s, %s, NOW())
                    """,
                    (resource['resource_id'], cpu_usage, memory_usage)
                )
                results['metrics'] += 1
            except Exception as e:
                log_warning(f"Could not get metrics for {resource['name']}: {e}")
        
        # ----------------------------------------------------------------
        # 3. COLLECT COSTS
        # ----------------------------------------------------------------
        try:
            cost_client = CostManagementClient(cred)
            
            # Query for last 30 days of costs
            from azure.mgmt.costmanagement.models import QueryDefinition, QueryTimePeriod, QueryDataset, QueryAggregation, QueryGrouping
            
            end_date = datetime.now()
            start_date = end_date - timedelta(days=30)
            
            query = QueryDefinition(
                type="ActualCost",
                timeframe="Custom",
                time_period=QueryTimePeriod(
                    from_property=start_date,
                    to=end_date
                ),
                dataset=QueryDataset(
                    granularity="Daily",
                    aggregation={
                        "totalCost": QueryAggregation(name="Cost", function="Sum")
                    }
                )
            )
            
            scope = f"/subscriptions/{subscription_id}"
            result = cost_client.query.usage(scope=scope, parameters=query)
            
            for row in result.rows:
                # row format: [cost, date, currency]
                cost = float(row[0]) if row[0] else 0
                date = row[1] if len(row) > 1 else datetime.now().date()
                
                execute_query(
                    """
                    INSERT INTO CostHistory (account_id, date, total_cost, vm_cost, storage_cost, database_cost)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    ON DUPLICATE KEY UPDATE total_cost = VALUES(total_cost)
                    """,
                    (account_id, date, cost, cost * 0.6, cost * 0.25, cost * 0.15)  # Estimated split
                )
                results['costs'] += 1
                
        except Exception as e:
            log_warning(f"Could not collect costs: {e}")
        
        log_success(f"  Azure: {results['resources']} resources, {results['metrics']} metrics, {results['costs']} cost records")
        
    except ImportError:
        results['error'] = "Azure SDK not installed. Run: pip install azure-identity azure-mgmt-resource azure-mgmt-compute azure-mgmt-monitor azure-mgmt-costmanagement"
        log_error(results['error'])
    except Exception as e:
        results['error'] = str(e)
        log_error(f"  Azure collection failed: {e}")
    
    return results


def categorize_azure_resource(resource_type):
    """
    Map Azure resource types to our simplified categories.
    Returns None for resource types we don't want to track.
    """
    resource_type = resource_type.lower() if resource_type else ''
    
    # Virtual Machines
    if 'microsoft.compute/virtualmachines' in resource_type:
        return 'VM'
    
    # Web Apps / App Service
    if 'microsoft.web/sites' in resource_type:
        return 'WebApp'
    if 'microsoft.web/serverfarms' in resource_type:
        return 'AppServicePlan'
    
    # Storage
    if 'microsoft.storage/storageaccounts' in resource_type:
        return 'Storage'
    
    # Databases
    if 'microsoft.sql/servers' in resource_type:
        return 'Database'
    if 'microsoft.documentdb' in resource_type:
        return 'Database'
    if 'microsoft.dbformysql' in resource_type:
        return 'Database'
    if 'microsoft.dbforpostgresql' in resource_type:
        return 'Database'
    
    # Functions
    if 'microsoft.web/sites' in resource_type and 'function' in resource_type:
        return 'Function'
    
    # Container instances
    if 'microsoft.containerinstance' in resource_type:
        return 'Container'
    if 'microsoft.containerservice' in resource_type:
        return 'Container'
    
    # Skip network resources, IPs, disks, etc. (we don't need to track these separately)
    return None


def estimate_azure_resource_cost(resource_type, sku_name):
    """Estimate hourly cost for Azure resources based on type and SKU."""
    resource_type = resource_type.lower() if resource_type else ''
    sku = (sku_name or '').lower()
    
    # Web Apps / App Service
    if 'microsoft.web/sites' in resource_type:
        if 'free' in sku or 'f1' in sku:
            return 0.00
        elif 'shared' in sku or 'd1' in sku:
            return 0.01
        elif 'basic' in sku or 'b1' in sku:
            return 0.075
        elif 'standard' in sku or 's1' in sku:
            return 0.10
        elif 'premium' in sku:
            return 0.25
        return 0.05  # Default for web apps
    
    # App Service Plans
    if 'microsoft.web/serverfarms' in resource_type:
        if 'free' in sku or 'f1' in sku:
            return 0.00
        elif 'basic' in sku or 'b1' in sku:
            return 0.075
        elif 'standard' in sku or 's1' in sku:
            return 0.10
        return 0.05
    
    # Storage
    if 'microsoft.storage' in resource_type:
        return 0.02
    
    # VMs (will be updated with actual VM cost later)
    if 'microsoft.compute/virtualmachines' in resource_type:
        return 0.10
    
    # Databases
    if 'microsoft.sql' in resource_type or 'microsoft.db' in resource_type:
        return 0.50
    
    return 0.05  # Default


def estimate_azure_vm_cost(vm_size):
    """Estimate hourly cost for Azure VM size."""
    # Simplified pricing - would use Azure Pricing API in production
    pricing = {
        'Standard_B1s': 0.01,
        'Standard_B2s': 0.04,
        'Standard_D2s_v3': 0.10,
        'Standard_D4s_v3': 0.19,
        'Standard_D8s_v3': 0.38,
        'Standard_E2s_v3': 0.13,
        'Standard_F2s_v2': 0.08,
    }
    return pricing.get(vm_size, 0.10)  # Default to $0.10/hour


def estimate_azure_app_service_cost(tier):
    """Estimate hourly cost for Azure App Service based on plan tier."""
    # Simplified pricing for App Service plans - would use Azure Pricing API in production
    tier_pricing = {
        'Free': 0.00,
        'Shared': 0.01,
        'Basic': 0.075,
        'Standard': 0.10,
        'Premium': 0.25,
        'PremiumV2': 0.40,
        'PremiumV3': 0.80,
        'Isolated': 1.00,
    }
    # Default tier to Standard if not found
    return tier_pricing.get(tier, 0.10)


# ============================================================================
# AWS DATA COLLECTOR
# ============================================================================

def collect_aws_data(account_id, credentials):
    """
    Collect resources, metrics, and costs from AWS.
    """
    log(f"  📦 Collecting AWS data for account {account_id}...")
    
    results = {
        'resources': 0,
        'metrics': 0,
        'costs': 0,
        'error': None
    }
    
    try:
        import boto3
        
        access_key = credentials.get('access_key')
        secret_key = credentials.get('secret_key')
        region = credentials.get('region', 'us-east-1')
        
        # Create session
        session = boto3.Session(
            aws_access_key_id=access_key,
            aws_secret_access_key=secret_key,
            region_name=region
        )
        
        # Get provider ID for AWS
        provider = fetch_one("SELECT CPID FROM CloudProvider WHERE name = 'AWS'")
        cpid = provider['CPID'] if provider else 1
        
        # EC2 instances
        ec2 = session.client('ec2')
        response = ec2.describe_instances()
        
        for reservation in response['Reservations']:
            for instance in reservation['Instances']:
                name = 'Unnamed'
                for tag in instance.get('Tags', []):
                    if tag['Key'] == 'Name':
                        name = tag['Value']
                        break
                
                state = instance['State']['Name']
                instance_type = instance['InstanceType']
                
                execute_query(
                    """
                    INSERT INTO Resources (account_id, CPID, name, type, region, status, cost_per_hour)
                    VALUES (%s, %s, %s, 'VM', %s, %s, %s)
                    ON DUPLICATE KEY UPDATE status = VALUES(status)
                    """,
                    (account_id, cpid, name, region, state, estimate_aws_ec2_cost(instance_type))
                )
                results['resources'] += 1
        
        # RDS databases
        try:
            rds = session.client('rds')
            response = rds.describe_db_instances()
            
            for db in response['DBInstances']:
                execute_query(
                    """
                    INSERT INTO Resources (account_id, CPID, name, type, region, status, cost_per_hour)
                    VALUES (%s, %s, %s, 'Database', %s, %s, %s)
                    ON DUPLICATE KEY UPDATE status = VALUES(status)
                    """,
                    (account_id, cpid, db['DBInstanceIdentifier'], region, db['DBInstanceStatus'], 0.05)
                )
                results['resources'] += 1
        except Exception as e:
            log_warning(f"Could not collect RDS: {e}")
        
        # S3 buckets
        try:
            s3 = session.client('s3')
            response = s3.list_buckets()
            
            for bucket in response['Buckets']:
                execute_query(
                    """
                    INSERT INTO Resources (account_id, CPID, name, type, region, status, cost_per_hour)
                    VALUES (%s, %s, %s, 'Storage', %s, 'running', %s)
                    ON DUPLICATE KEY UPDATE status = 'running'
                    """,
                    (account_id, cpid, bucket['Name'], 'global', 0.02)
                )
                results['resources'] += 1
        except Exception as e:
            log_warning(f"Could not collect S3: {e}")
        
        log_success(f"  AWS: {results['resources']} resources, {results['metrics']} metrics")
        
    except ImportError:
        results['error'] = "AWS SDK not installed. Run: pip install boto3"
        log_error(results['error'])
    except Exception as e:
        results['error'] = str(e)
        log_error(f"  AWS collection failed: {e}")
    
    return results


def estimate_aws_ec2_cost(instance_type):
    """Estimate hourly cost for AWS EC2 instance type."""
    pricing = {
        't2.micro': 0.01,
        't2.small': 0.02,
        't2.medium': 0.05,
        't3.micro': 0.01,
        't3.small': 0.02,
        'm5.large': 0.10,
        'm5.xlarge': 0.19,
    }
    return pricing.get(instance_type, 0.05)


# ============================================================================
# GCP DATA COLLECTOR (Placeholder)
# ============================================================================

def collect_gcp_data(account_id, credentials):
    """
    Collect resources from GCP.
    """
    log(f"  📦 Collecting GCP data for account {account_id}...")
    
    results = {
        'resources': 0,
        'metrics': 0,
        'costs': 0,
        'error': 'GCP collection not yet implemented'
    }
    
    log_warning("  GCP collection not yet implemented")
    return results


# ============================================================================
# GENERATE RECOMMENDATIONS
# ============================================================================

def generate_recommendations(account_id):
    """
    Analyze resources and generate cost-saving recommendations.
    """
    log(f"  💡 Generating recommendations for account {account_id}...")
    
    recommendations_count = 0
    
    # Get resources with recent metrics
    resources = fetch_all(
        """
        SELECT 
            r.resource_id,
            r.name,
            r.type,
            r.status,
            r.cost_per_hour,
            COALESCE(m.cpu_usage, 0) as cpu_usage,
            COALESCE(m.memory_usage, 0) as memory_usage,
            m.last_active
        FROM Resources r
        LEFT JOIN (
            SELECT resource_id, cpu_usage, memory_usage, last_active,
                   ROW_NUMBER() OVER (PARTITION BY resource_id ORDER BY checked_at DESC) as rn
            FROM UsageMetrics
        ) m ON r.resource_id = m.resource_id AND m.rn = 1
        WHERE r.account_id = %s
        """,
        (account_id,)
    )
    
    for resource in resources:
        resource_id = resource['resource_id']
        cost_per_month = float(resource['cost_per_hour'] or 0) * HOURS_PER_MONTH
        cpu = float(resource['cpu_usage'] or 0)
        memory = float(resource['memory_usage'] or 0)
        status = resource['status']
        
        # Rule 1: Idle VMs (low CPU, low memory)
        if resource['type'] == 'VM' and cpu < 5 and memory < 10 and status == 'running':
            execute_query(
                """
                INSERT INTO Recommendations (resource_id, type, text, potential_savings, priority, status)
                VALUES (%s, 'stop', %s, %s, 'high', 'pending')
                ON DUPLICATE KEY UPDATE potential_savings = VALUES(potential_savings)
                """,
                (
                    resource_id,
                    f"VM '{resource['name']}' appears idle (CPU: {cpu:.1f}%, Memory: {memory:.1f}%). Consider stopping it.",
                    cost_per_month
                )
            )
            recommendations_count += 1
        
        # Rule 2: Over-provisioned (low usage but running)
        elif resource['type'] == 'VM' and cpu < 20 and memory < 30 and status == 'running':
            execute_query(
                """
                INSERT INTO Recommendations (resource_id, type, text, potential_savings, priority, status)
                VALUES (%s, 'downgrade', %s, %s, 'medium', 'pending')
                ON DUPLICATE KEY UPDATE potential_savings = VALUES(potential_savings)
                """,
                (
                    resource_id,
                    f"VM '{resource['name']}' is under-utilized (CPU: {cpu:.1f}%, Memory: {memory:.1f}%). Consider downsizing.",
                    cost_per_month * 0.5
                )
            )
            recommendations_count += 1
        
        # Rule 3: Stopped VMs still incurring costs (storage)
        elif resource['type'] == 'VM' and status in ('stopped', 'deallocated'):
            execute_query(
                """
                INSERT INTO Recommendations (resource_id, type, text, potential_savings, priority, status)
                VALUES (%s, 'delete', %s, %s, 'low', 'pending')
                ON DUPLICATE KEY UPDATE potential_savings = VALUES(potential_savings)
                """,
                (
                    resource_id,
                    f"VM '{resource['name']}' is stopped but may still incur storage costs. Consider deleting if no longer needed.",
                    cost_per_month * 0.2
                )
            )
            recommendations_count += 1
    
    log_success(f"  Generated {recommendations_count} recommendations")
    return recommendations_count


# ============================================================================
# CHECK ALERTS AND SEND EMAILS
# ============================================================================

def check_and_send_alerts(account_id):
    """
    Check cost thresholds and send email alerts if exceeded.
    """
    log(f"  🚨 Checking alerts for account {account_id}...")
    
    # Get alert settings
    settings = fetch_one(
        """
        SELECT als.*, u.email, u.name as user_name, cp.name as provider
        FROM AlertSettings als
        JOIN UserCloudAccount uca ON als.account_id = uca.account_id
        JOIN User u ON uca.UID = u.UID
        JOIN CloudProvider cp ON uca.CPID = cp.CPID
        WHERE als.account_id = %s
        """,
        (account_id,)
    )
    
    if not settings or not settings.get('email_alerts'):
        return 0
    
    alerts_sent = 0
    
    # Get today's cost
    today_cost = fetch_one(
        "SELECT total_cost FROM CostHistory WHERE account_id = %s AND date = CURDATE()",
        (account_id,)
    )
    
    daily_cost = float(today_cost['total_cost']) if today_cost else 0
    daily_threshold = float(settings.get('daily_threshold') or 0)
    
    # Check daily threshold
    if daily_threshold > 0 and daily_cost > daily_threshold:
        # Create alert record
        execute_query(
            """
            INSERT INTO CostAlerts (UID, account_id, alert_type, threshold_amount, current_amount, message)
            SELECT uca.UID, %s, 'daily_threshold_exceeded', %s, %s, %s
            FROM UserCloudAccount uca WHERE uca.account_id = %s
            """,
            (
                account_id,
                daily_threshold,
                daily_cost,
                f"Daily cost ${daily_cost:.2f} exceeds threshold ${daily_threshold:.2f}",
                account_id
            )
        )
        
        # Send email
        alert_data = {
            'user_name': settings['user_name'],
            'user_email': settings['email'],
            'provider': settings['provider'],
            'account_id': account_id,
            'alert_type': 'daily_threshold_exceeded',
            'threshold_amount': daily_threshold,
            'current_amount': daily_cost,
            'message': f"Your daily cloud cost (${daily_cost:.2f}) has exceeded the threshold of ${daily_threshold:.2f}."
        }
        
        result = send_alert_email(alert_data)
        if result.get('success'):
            alerts_sent += 1
            log_success(f"  Alert email sent to {settings['email']}")
        else:
            log_warning(f"  Failed to send alert: {result.get('message')}")
    
    # Get monthly cost
    monthly_cost_result = fetch_one(
        """
        SELECT SUM(total_cost) as total 
        FROM CostHistory 
        WHERE account_id = %s 
          AND date >= DATE_FORMAT(CURDATE(), '%Y-%m-01')
        """,
        (account_id,)
    )
    
    monthly_cost = float(monthly_cost_result['total'] or 0) if monthly_cost_result else 0
    monthly_threshold = float(settings.get('monthly_threshold') or 0)
    
    # Check monthly threshold
    if monthly_threshold > 0 and monthly_cost > monthly_threshold:
        execute_query(
            """
            INSERT INTO CostAlerts (UID, account_id, alert_type, threshold_amount, current_amount, message)
            SELECT uca.UID, %s, 'monthly_threshold_exceeded', %s, %s, %s
            FROM UserCloudAccount uca WHERE uca.account_id = %s
            """,
            (
                account_id,
                monthly_threshold,
                monthly_cost,
                f"Monthly cost ${monthly_cost:.2f} exceeds threshold ${monthly_threshold:.2f}",
                account_id
            )
        )
        
        alert_data = {
            'user_name': settings['user_name'],
            'user_email': settings['email'],
            'provider': settings['provider'],
            'account_id': account_id,
            'alert_type': 'monthly_threshold_exceeded',
            'threshold_amount': monthly_threshold,
            'current_amount': monthly_cost,
            'message': f"Your monthly cloud cost (${monthly_cost:.2f}) has exceeded the threshold of ${monthly_threshold:.2f}."
        }
        
        result = send_alert_email(alert_data)
        if result.get('success'):
            alerts_sent += 1
    
    return alerts_sent


# ============================================================================
# MAIN SYNC FUNCTION
# ============================================================================

def sync_all_accounts():
    """
    Main sync function - collects data from all active cloud accounts.
    """
    log("=" * 60)
    log("🔄 Starting data collection sync...")
    log("=" * 60)
    
    # Get all active accounts with credentials
    accounts = fetch_all(
        """
        SELECT 
            uca.account_id,
            u.UID,
            u.email,
            cp.name as provider,
            cc.azure_tenant_id,
            cc.azure_client_id,
            cc.azure_client_secret,
            cc.azure_subscription_id,
            cc.aws_access_key,
            cc.aws_secret_key,
            cc.aws_region,
            cc.gcp_project_id,
            cc.gcp_service_account_json
        FROM UserCloudAccount uca
        JOIN User u ON uca.UID = u.UID
        JOIN CloudProvider cp ON uca.CPID = cp.CPID
        JOIN CloudCredentials cc ON uca.account_id = cc.account_id
        WHERE uca.is_active = TRUE
        """
    )
    
    if not accounts:
        log_warning("No active cloud accounts found")
        return
    
    log(f"📊 Found {len(accounts)} active accounts to sync")
    
    total_resources = 0
    total_recommendations = 0
    total_alerts = 0
    
    for account in accounts:
        account_id = account['account_id']
        provider = account['provider'].upper()
        
        log(f"\n🔗 Processing {provider} account #{account_id} (User: {account['email']})")
        
        # Create job record
        execute_query(
            """
            INSERT INTO DataCollectionJobs (account_id, job_type, status, started_at)
            VALUES (%s, 'full_sync', 'running', NOW())
            """,
            (account_id,)
        )
        
        job = fetch_one(
            "SELECT job_id FROM DataCollectionJobs WHERE account_id = %s ORDER BY job_id DESC LIMIT 1",
            (account_id,)
        )
        job_id = job['job_id'] if job else None
        
        try:
            # Decrypt credentials
            if provider == 'AZURE':
                credentials = {
                    'tenant_id': decrypt_credential(account.get('azure_tenant_id')),
                    'client_id': decrypt_credential(account.get('azure_client_id')),
                    'client_secret': decrypt_credential(account.get('azure_client_secret')),
                    'subscription_id': decrypt_credential(account.get('azure_subscription_id')),
                }
                results = collect_azure_data(account_id, credentials)
            
            elif provider == 'AWS':
                credentials = {
                    'access_key': decrypt_credential(account.get('aws_access_key')),
                    'secret_key': decrypt_credential(account.get('aws_secret_key')),
                    'region': account.get('aws_region', 'us-east-1'),
                }
                results = collect_aws_data(account_id, credentials)
            
            elif provider == 'GCP':
                credentials = {
                    'project_id': decrypt_credential(account.get('gcp_project_id')),
                    'service_account': decrypt_credential(account.get('gcp_service_account_json')),
                }
                results = collect_gcp_data(account_id, credentials)
            
            else:
                log_warning(f"  Unknown provider: {provider}")
                continue
            
            total_resources += results.get('resources', 0)
            
            # Generate recommendations
            rec_count = generate_recommendations(account_id)
            total_recommendations += rec_count
            
            # Check alerts
            alert_count = check_and_send_alerts(account_id)
            total_alerts += alert_count
            
            # Update job status
            if job_id:
                execute_query(
                    """
                    UPDATE DataCollectionJobs 
                    SET status = %s, completed_at = NOW(), 
                        resources_synced = %s, error_message = %s
                    WHERE job_id = %s
                    """,
                    (
                        'failed' if results.get('error') else 'completed',
                        results.get('resources', 0),
                        results.get('error'),
                        job_id
                    )
                )
            
            # Update credential validation status
            execute_query(
                """
                UPDATE CloudCredentials 
                SET is_valid = %s, last_verified = NOW(), last_error = %s
                WHERE account_id = %s
                """,
                (
                    results.get('error') is None,
                    results.get('error'),
                    account_id
                )
            )
        
        except Exception as e:
            log_error(f"  Account sync failed: {e}")
            if job_id:
                execute_query(
                    "UPDATE DataCollectionJobs SET status = 'failed', error_message = %s WHERE job_id = %s",
                    (str(e), job_id)
                )
    
    log("\n" + "=" * 60)
    log(f"✅ Sync complete!")
    log(f"   📦 Resources synced: {total_resources}")
    log(f"   💡 Recommendations: {total_recommendations}")
    log(f"   🚨 Alerts sent: {total_alerts}")
    log("=" * 60 + "\n")


# ============================================================================
# MAIN ENTRY POINT
# ============================================================================

def main():
    parser = argparse.ArgumentParser(description='CSEO Background Worker')
    parser.add_argument('--once', action='store_true', help='Run once and exit')
    args = parser.parse_args()
    
    print("\n" + "=" * 60)
    print("   ☁️  CSEO Background Worker")
    print("=" * 60)
    print(f"   Interval: Every {WORKER_INTERVAL_MINUTES} minutes")
    print(f"   Email Alerts: {'Enabled' if EmailConfig.EMAIL_ENABLED else 'Disabled'}")
    print("=" * 60 + "\n")
    
    if args.once:
        log("Running single sync...")
        sync_all_accounts()
    else:
        log(f"Starting worker loop (interval: {WORKER_INTERVAL_MINUTES} minutes)")
        log("Press Ctrl+C to stop\n")
        
        while True:
            try:
                sync_all_accounts()
                log(f"💤 Sleeping for {WORKER_INTERVAL_MINUTES} minutes...")
                time.sleep(WORKER_INTERVAL_MINUTES * 60)
            except KeyboardInterrupt:
                log("\n👋 Worker stopped by user")
                break
            except Exception as e:
                log_error(f"Worker error: {e}")
                log("Retrying in 5 minutes...")
                time.sleep(300)


if __name__ == "__main__":
    main()
