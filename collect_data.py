"""
============================================================================
CLOUD SUBSCRIPTION EXPENSE OPTIMIZER (CSEO) - DATA COLLECTION SIMULATOR
============================================================================

This module simulates collecting cloud resource data from providers.
In a production system, this would connect to real AWS/Azure/GCP APIs.
For now, it generates realistic mock data for testing and demonstration.

Usage:
    python collect_data.py
    
    Or import and use functions:
    from collect_data import simulate_aws_resources, collect_all_accounts

============================================================================
"""

import random
from datetime import datetime, timedelta
from database import fetch_all, fetch_one, execute_query


# ============================================================================
# CONFIGURATION: Mock data options
# ============================================================================

# Resource types available in cloud
RESOURCE_TYPES = ['VM', 'Storage', 'Database']

# Cloud regions for simulation
AWS_REGIONS = ['us-east-1', 'us-west-2', 'eu-west-1']
AZURE_REGIONS = ['eastus', 'westus', 'westeurope']
GCP_REGIONS = ['us-central1', 'us-east1', 'europe-west1']

# Resource statuses
STATUSES = ['running', 'idle', 'stopped']

# Cost ranges per resource type ($ per hour)
COST_RANGES = {
    'VM': (0.10, 1.50),        # VMs are more expensive
    'Storage': (0.01, 0.10),   # Storage is cheap
    'Database': (0.20, 1.00)   # Databases are moderately expensive
}

# Resource name prefixes
NAME_PREFIXES = {
    'VM': ['web-server', 'api-server', 'worker', 'dev-vm', 'test-instance'],
    'Storage': ['data-bucket', 'backup-storage', 'logs-bucket', 'assets'],
    'Database': ['prod-db', 'staging-db', 'analytics-db', 'cache-db']
}


# ============================================================================
# FUNCTION 1: SIMULATE AWS RESOURCES
# ============================================================================

def simulate_aws_resources(account_id, cpid=None):
    """
    Generate and insert mock cloud resources for an account.
    
    Args:
        account_id (int): The UserCloudAccount ID to add resources to
        cpid (int): Cloud Provider ID (optional, will be fetched if not provided)
    
    Returns:
        list: List of newly created resource IDs
    
    Example:
        new_resources = simulate_aws_resources(1)
        print(f"Added {len(new_resources)} resources")
    """
    # Get CPID if not provided
    if cpid is None:
        account = fetch_one(
            "SELECT CPID FROM UserCloudAccount WHERE account_id = %s",
            (account_id,)
        )
        if not account:
            print(f"  ✗ Account {account_id} not found")
            return []
        cpid = account['CPID']
    
    # Get provider name for region selection
    provider = fetch_one("SELECT name FROM CloudProvider WHERE CPID = %s", (cpid,))
    provider_name = provider['name'] if provider else 'AWS'
    
    # Select appropriate regions based on provider
    if provider_name == 'Azure':
        regions = AZURE_REGIONS
    elif provider_name == 'GCP':
        regions = GCP_REGIONS
    else:
        regions = AWS_REGIONS
    
    # Generate 3-5 random resources
    num_resources = random.randint(3, 5)
    new_resource_ids = []
    
    print(f"  → Generating {num_resources} resources for account {account_id} ({provider_name})...")
    
    for i in range(num_resources):
        # Random resource attributes
        resource_type = random.choice(RESOURCE_TYPES)
        region = random.choice(regions)
        status = random.choice(STATUSES)
        
        # Get cost range for this type
        cost_min, cost_max = COST_RANGES[resource_type]
        cost_per_hour = round(random.uniform(cost_min, cost_max), 4)
        
        # Generate unique name
        prefix = random.choice(NAME_PREFIXES[resource_type])
        suffix = random.randint(100, 999)
        name = f"{prefix}-{suffix}"
        
        # Random created_at within last 90 days
        days_ago = random.randint(1, 90)
        created_at = datetime.now() - timedelta(days=days_ago)
        
        # Insert into database
        query = """
            INSERT INTO Resources 
            (account_id, CPID, name, type, region, status, cost_per_hour, created_at)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """
        params = (account_id, cpid, name, resource_type, region, status, cost_per_hour, created_at)
        
        result = execute_query(query, params)
        
        if result > 0:
            # Get the ID of the newly inserted resource
            new_resource = fetch_one(
                "SELECT resource_id FROM Resources WHERE name = %s AND account_id = %s ORDER BY resource_id DESC LIMIT 1",
                (name, account_id)
            )
            if new_resource:
                new_resource_ids.append(new_resource['resource_id'])
                print(f"    + Added {resource_type}: {name} ({status}) - ${cost_per_hour}/hr")
        else:
            print(f"    ✗ Failed to add resource: {name}")
    
    return new_resource_ids


# ============================================================================
# FUNCTION 2: SIMULATE USAGE METRICS
# ============================================================================

def simulate_usage_metrics(resource_id):
    """
    Generate and insert usage metrics for a resource based on its status.
    
    Status-based logic:
    - running: High CPU/Memory, recently active
    - idle: Low CPU/Memory, inactive for 2-5 days
    - stopped: Zero CPU/Memory, inactive for 10-30 days
    
    Args:
        resource_id (int): The resource ID to add metrics for
    
    Returns:
        bool: True if metrics added successfully, False otherwise
    
    Example:
        success = simulate_usage_metrics(15)
    """
    # Get resource status
    resource = fetch_one(
        "SELECT resource_id, name, status FROM Resources WHERE resource_id = %s",
        (resource_id,)
    )
    
    if not resource:
        print(f"    ✗ Resource {resource_id} not found")
        return False
    
    status = resource['status']
    name = resource['name']
    
    # Generate metrics based on status
    if status == 'running':
        # Active resource: high usage, recently active
        cpu_usage = round(random.uniform(60, 90), 2)
        memory_usage = round(random.uniform(60, 80), 2)
        # Active within last few hours
        hours_ago = random.randint(0, 4)
        last_active = datetime.now() - timedelta(hours=hours_ago)
        
    elif status == 'idle':
        # Idle resource: low usage, inactive for days
        cpu_usage = round(random.uniform(0, 8), 2)
        memory_usage = round(random.uniform(5, 15), 2)
        # Inactive for 2-5 days
        days_ago = random.randint(2, 5)
        last_active = datetime.now() - timedelta(days=days_ago)
        
    else:  # stopped
        # Stopped resource: zero usage, long inactive
        cpu_usage = 0.0
        memory_usage = 0.0
        # Inactive for 10-30 days
        days_ago = random.randint(10, 30)
        last_active = datetime.now() - timedelta(days=days_ago)
    
    # Check if metrics already exist for this resource
    existing = fetch_one(
        "SELECT metric_id FROM UsageMetrics WHERE resource_id = %s",
        (resource_id,)
    )
    
    if existing:
        # Update existing metrics
        query = """
            UPDATE UsageMetrics 
            SET cpu_usage = %s, memory_usage = %s, last_active = %s
            WHERE resource_id = %s
        """
        params = (cpu_usage, memory_usage, last_active, resource_id)
    else:
        # Insert new metrics
        query = """
            INSERT INTO UsageMetrics 
            (resource_id, cpu_usage, memory_usage, last_active)
            VALUES (%s, %s, %s, %s)
        """
        params = (resource_id, cpu_usage, memory_usage, last_active)
    
    result = execute_query(query, params)
    
    if result >= 0:
        print(f"    📊 Metrics for {name}: CPU {cpu_usage}%, Memory {memory_usage}%")
        return True
    else:
        print(f"    ✗ Failed to add metrics for {name}")
        return False


# ============================================================================
# FUNCTION 3: COLLECT ALL ACCOUNTS
# ============================================================================

def collect_all_accounts():
    """
    Collect simulated data for all active cloud accounts.
    
    Process:
    1. Query all active UserCloudAccounts
    2. For each account, generate mock resources
    3. For each new resource, generate usage metrics
    
    Returns:
        int: Total number of resources collected
    
    Example:
        total = collect_all_accounts()
        print(f"Collected {total} resources")
    """
    print("\n" + "=" * 50)
    print("CSEO Data Collection")
    print("=" * 50)
    
    # Get all active accounts with user and provider info
    accounts = fetch_all("""
        SELECT 
            uca.account_id,
            uca.CPID,
            u.name as user_name,
            cp.name as provider_name
        FROM UserCloudAccount uca
        JOIN User u ON uca.UID = u.UID
        JOIN CloudProvider cp ON uca.CPID = cp.CPID
        WHERE uca.is_active = TRUE
    """)
    
    if not accounts:
        print("No active accounts found!")
        return 0
    
    print(f"\nFound {len(accounts)} active cloud accounts\n")
    
    total_resources = 0
    
    for account in accounts:
        account_id = account['account_id']
        user_name = account['user_name']
        provider_name = account['provider_name']
        cpid = account['CPID']
        
        print(f"📡 Collecting data for {user_name}'s {provider_name} account (ID: {account_id})...")
        
        # Generate resources for this account
        new_resource_ids = simulate_aws_resources(account_id, cpid)
        
        # Generate metrics for each new resource
        for resource_id in new_resource_ids:
            simulate_usage_metrics(resource_id)
        
        total_resources += len(new_resource_ids)
        print(f"  ✓ Added {len(new_resource_ids)} resources\n")
    
    return total_resources


# ============================================================================
# BONUS: QUICK STATS FUNCTION
# ============================================================================

def print_collection_stats():
    """
    Print summary statistics after data collection.
    """
    print("\n" + "=" * 50)
    print("Collection Statistics")
    print("=" * 50)
    
    # Total resources by status
    stats = fetch_all("""
        SELECT status, COUNT(*) as count, 
               ROUND(SUM(cost_per_hour * 730), 2) as monthly_cost
        FROM Resources 
        GROUP BY status
    """)
    
    print("\nResources by Status:")
    for stat in stats:
        print(f"  {stat['status']}: {stat['count']} resources (${stat['monthly_cost']}/month)")
    
    # Total resources by provider
    provider_stats = fetch_all("""
        SELECT cp.name as provider, COUNT(*) as count
        FROM Resources r
        JOIN CloudProvider cp ON r.CPID = cp.CPID
        GROUP BY cp.name
    """)
    
    print("\nResources by Provider:")
    for stat in provider_stats:
        print(f"  {stat['provider']}: {stat['count']} resources")
    
    # Overall totals
    totals = fetch_one("""
        SELECT 
            COUNT(*) as total_resources,
            ROUND(SUM(cost_per_hour * 730), 2) as total_monthly_cost
        FROM Resources
    """)
    
    print(f"\nTotal: {totals['total_resources']} resources")
    print(f"Total Monthly Cost: ${totals['total_monthly_cost']}")


# ============================================================================
# MAIN: Run data collection when script is executed directly
# ============================================================================

if __name__ == "__main__":
    print("\n" + "=" * 50)
    print("🚀 Starting CSEO Data Collection Simulator")
    print("=" * 50)
    
    # Run collection for all accounts
    total = collect_all_accounts()
    
    # Print statistics
    print_collection_stats()
    
    print("\n" + "=" * 50)
    print(f"✅ Completed! Collected {total} new resources")
    print("=" * 50 + "\n")
