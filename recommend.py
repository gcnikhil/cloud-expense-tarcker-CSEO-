"""
============================================================================
CLOUD SUBSCRIPTION EXPENSE OPTIMIZER (CSEO) - RECOMMENDATION ENGINE
============================================================================

This module generates cost-saving recommendations based on resource usage
patterns. It identifies resources that can be stopped, deleted, or downsized.

Usage:
    python recommend.py
    
    Or import functions:
    from recommend import generate_stop_recommendations, run_all_recommendations

============================================================================
"""

from datetime import datetime, timedelta
from database import fetch_all, fetch_one, execute_query
from config import HOURS_PER_MONTH


# ============================================================================
# PRIORITY THRESHOLDS
# ============================================================================

# Monthly savings thresholds for determining priority
CRITICAL_THRESHOLD = 500  # > $500/month = critical
HIGH_THRESHOLD = 200      # > $200/month = high
MEDIUM_THRESHOLD = 50     # > $50/month = medium
# Below $50 = low priority


# ============================================================================
# HELPER: Determine priority based on savings
# ============================================================================

def get_priority(monthly_savings):
    """
    Determine recommendation priority based on potential monthly savings.
    
    Args:
        monthly_savings (float): Potential savings in dollars per month
    
    Returns:
        str: Priority level ('critical', 'high', 'medium', 'low')
    """
    if monthly_savings > CRITICAL_THRESHOLD:
        return 'critical'
    elif monthly_savings > HIGH_THRESHOLD:
        return 'high'
    elif monthly_savings > MEDIUM_THRESHOLD:
        return 'medium'
    else:
        return 'low'


# ============================================================================
# HELPER: Check if recommendation already exists
# ============================================================================

def recommendation_exists(resource_id, rec_type):
    """
    Check if a pending recommendation already exists for this resource.
    
    Args:
        resource_id (int): Resource ID
        rec_type (str): Recommendation type ('stop', 'delete', 'downgrade')
    
    Returns:
        bool: True if exists, False otherwise
    """
    existing = fetch_one("""
        SELECT rec_id FROM Recommendations 
        WHERE resource_id = %s AND type = %s AND status = 'pending'
    """, (resource_id, rec_type))
    
    return existing is not None


# ============================================================================
# FUNCTION 1: GENERATE STOP RECOMMENDATIONS
# ============================================================================

def generate_stop_recommendations():
    """
    Generate recommendations to STOP idle VMs.
    
    Criteria:
    - Resource type: VM
    - CPU usage < 5%
    - Idle for > 72 hours (3 days)
    - Status: 'running' or 'idle'
    
    Returns:
        int: Number of recommendations created
        
    Example:
        count = generate_stop_recommendations()
        print(f"Created {count} stop recommendations")
    """
    print("\n🔴 Generating STOP recommendations...")
    
    # Calculate the idle cutoff (72 hours ago)
    idle_cutoff = datetime.now() - timedelta(hours=72)
    
    # Find idle VMs
    idle_vms = fetch_all("""
        SELECT 
            r.resource_id,
            r.name,
            r.type,
            r.cost_per_hour,
            r.status,
            um.cpu_usage,
            um.memory_usage,
            um.last_active,
            DATEDIFF(NOW(), um.last_active) as idle_days
        FROM Resources r
        JOIN UsageMetrics um ON r.resource_id = um.resource_id
        WHERE r.type = 'VM'
          AND um.cpu_usage < 5
          AND um.last_active < %s
          AND r.status IN ('running', 'idle')
        ORDER BY r.cost_per_hour DESC
    """, (idle_cutoff,))
    
    if not idle_vms:
        print("   No idle VMs found for stop recommendations")
        return 0
    
    created_count = 0
    
    for vm in idle_vms:
        resource_id = vm['resource_id']
        name = vm['name']
        cpu = vm['cpu_usage']
        idle_days = vm['idle_days']
        cost_per_hour = float(vm['cost_per_hour'])
        
        # Calculate monthly savings
        monthly_savings = round(cost_per_hour * HOURS_PER_MONTH, 2)
        
        # Determine priority
        priority = get_priority(monthly_savings)
        
        # Check if recommendation already exists
        if recommendation_exists(resource_id, 'stop'):
            print(f"   ⏭️  Skipping {name}: recommendation already exists")
            continue
        
        # Create recommendation text
        text = (
            f"Stop '{name}': Idle for {idle_days} days with only {cpu}% CPU usage. "
            f"This VM is not being utilized and costs ${monthly_savings:.2f}/month. "
            f"Consider stopping it to save costs."
        )
        
        # Insert recommendation
        result = execute_query("""
            INSERT INTO Recommendations 
            (resource_id, type, text, potential_savings, priority, status, created_at)
            VALUES (%s, %s, %s, %s, %s, 'pending', NOW())
        """, (resource_id, 'stop', text, monthly_savings, priority))
        
        if result > 0:
            created_count += 1
            print(f"   ✅ {name}: ${monthly_savings:.2f}/month ({priority})")
        else:
            print(f"   ❌ Failed to create recommendation for {name}")
    
    print(f"   Created {created_count} STOP recommendations")
    return created_count


# ============================================================================
# FUNCTION 2: GENERATE DELETE RECOMMENDATIONS
# ============================================================================

def generate_delete_recommendations():
    """
    Generate recommendations to DELETE old storage and snapshots.
    
    Criteria:
    - Storage: last_active > 60 days ago
    - Snapshots: created > 90 days ago
    
    Returns:
        int: Number of recommendations created
        
    Example:
        count = generate_delete_recommendations()
        print(f"Created {count} delete recommendations")
    """
    print("\n🗑️  Generating DELETE recommendations...")
    
    created_count = 0
    
    # ---- Part 1: Old Storage ----
    storage_cutoff = datetime.now() - timedelta(days=60)
    
    old_storage = fetch_all("""
        SELECT 
            r.resource_id,
            r.name,
            r.type,
            r.cost_per_hour,
            um.last_active,
            DATEDIFF(NOW(), um.last_active) as inactive_days
        FROM Resources r
        JOIN UsageMetrics um ON r.resource_id = um.resource_id
        WHERE r.type = 'Storage'
          AND um.last_active < %s
        ORDER BY r.cost_per_hour DESC
    """, (storage_cutoff,))
    
    for storage in old_storage:
        resource_id = storage['resource_id']
        name = storage['name']
        inactive_days = storage['inactive_days']
        cost_per_hour = float(storage['cost_per_hour'])
        monthly_savings = round(cost_per_hour * HOURS_PER_MONTH, 2)
        priority = get_priority(monthly_savings)
        
        if recommendation_exists(resource_id, 'delete'):
            continue
        
        text = (
            f"Delete '{name}': Storage inactive for {inactive_days} days. "
            f"No data access detected. Consider archiving or deleting to save ${monthly_savings:.2f}/month."
        )
        
        result = execute_query("""
            INSERT INTO Recommendations 
            (resource_id, type, text, potential_savings, priority, status, created_at)
            VALUES (%s, %s, %s, %s, %s, 'pending', NOW())
        """, (resource_id, 'delete', text, monthly_savings, priority))
        
        if result > 0:
            created_count += 1
            print(f"   ✅ Storage: {name} - ${monthly_savings:.2f}/month")
    
    # ---- Part 2: Old Snapshots ----
    snapshot_cutoff = datetime.now() - timedelta(days=90)
    
    old_snapshots = fetch_all("""
        SELECT 
            r.resource_id,
            r.name,
            r.type,
            r.cost_per_hour,
            r.created_at,
            DATEDIFF(NOW(), r.created_at) as age_days
        FROM Resources r
        WHERE r.type = 'Snapshot'
          AND r.created_at < %s
        ORDER BY r.cost_per_hour DESC
    """, (snapshot_cutoff,))
    
    for snapshot in old_snapshots:
        resource_id = snapshot['resource_id']
        name = snapshot['name']
        age_days = snapshot['age_days']
        cost_per_hour = float(snapshot['cost_per_hour'])
        monthly_savings = round(cost_per_hour * HOURS_PER_MONTH, 2)
        priority = get_priority(monthly_savings)
        
        if recommendation_exists(resource_id, 'delete'):
            continue
        
        text = (
            f"Delete '{name}': Snapshot is {age_days} days old. "
            f"Old snapshots are rarely needed. Delete to save ${monthly_savings:.2f}/month."
        )
        
        result = execute_query("""
            INSERT INTO Recommendations 
            (resource_id, type, text, potential_savings, priority, status, created_at)
            VALUES (%s, %s, %s, %s, %s, 'pending', NOW())
        """, (resource_id, 'delete', text, monthly_savings, priority))
        
        if result > 0:
            created_count += 1
            print(f"   ✅ Snapshot: {name} - ${monthly_savings:.2f}/month")
    
    print(f"   Created {created_count} DELETE recommendations")
    return created_count


# ============================================================================
# FUNCTION 3: GENERATE DOWNGRADE RECOMMENDATIONS
# ============================================================================

def generate_downgrade_recommendations():
    """
    Generate recommendations to DOWNGRADE underutilized resources.
    
    Criteria:
    - CPU usage < 20%
    - Memory usage < 25%
    - Status: 'running'
    
    Estimate: 50% cost reduction from downsizing
    
    Returns:
        int: Number of recommendations created
        
    Example:
        count = generate_downgrade_recommendations()
        print(f"Created {count} downgrade recommendations")
    """
    print("\n📉 Generating DOWNGRADE recommendations...")
    
    # Find underutilized running resources
    underutilized = fetch_all("""
        SELECT 
            r.resource_id,
            r.name,
            r.type,
            r.cost_per_hour,
            r.status,
            um.cpu_usage,
            um.memory_usage
        FROM Resources r
        JOIN UsageMetrics um ON r.resource_id = um.resource_id
        WHERE um.cpu_usage < 20
          AND um.memory_usage < 25
          AND r.status = 'running'
          AND r.type IN ('VM', 'Database')
        ORDER BY r.cost_per_hour DESC
    """)
    
    if not underutilized:
        print("   No underutilized resources found for downgrade")
        return 0
    
    created_count = 0
    
    for resource in underutilized:
        resource_id = resource['resource_id']
        name = resource['name']
        rtype = resource['type']
        cpu = resource['cpu_usage']
        memory = resource['memory_usage']
        cost_per_hour = float(resource['cost_per_hour'])
        
        # Estimate 50% savings from downsizing
        monthly_cost = cost_per_hour * HOURS_PER_MONTH
        monthly_savings = round(monthly_cost * 0.5, 2)  # 50% reduction
        priority = get_priority(monthly_savings)
        
        if recommendation_exists(resource_id, 'downgrade'):
            continue
        
        text = (
            f"Downgrade '{name}': This {rtype} is underutilized with only {cpu}% CPU "
            f"and {memory}% memory usage. Consider switching to a smaller instance size "
            f"to save approximately ${monthly_savings:.2f}/month (50% of current cost)."
        )
        
        result = execute_query("""
            INSERT INTO Recommendations 
            (resource_id, type, text, potential_savings, priority, status, created_at)
            VALUES (%s, %s, %s, %s, %s, 'pending', NOW())
        """, (resource_id, 'downgrade', text, monthly_savings, priority))
        
        if result > 0:
            created_count += 1
            print(f"   ✅ {rtype}: {name} - ${monthly_savings:.2f}/month potential")
        else:
            print(f"   ❌ Failed to create recommendation for {name}")
    
    print(f"   Created {created_count} DOWNGRADE recommendations")
    return created_count


# ============================================================================
# FUNCTION 4: RUN ALL RECOMMENDATIONS
# ============================================================================

def run_all_recommendations():
    """
    Run all recommendation generators and display summary.
    
    Returns:
        int: Total recommendations created
        
    Example:
        total = run_all_recommendations()
    """
    print("\n" + "=" * 60)
    print("     💡 CSEO RECOMMENDATION ENGINE")
    print("=" * 60)
    print(f"   Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)
    
    # Run each generator
    stop_count = generate_stop_recommendations()
    delete_count = generate_delete_recommendations()
    downgrade_count = generate_downgrade_recommendations()
    
    total = stop_count + delete_count + downgrade_count
    
    # Summary
    print("\n" + "=" * 60)
    print("     📊 RECOMMENDATION SUMMARY")
    print("=" * 60)
    print(f"   🔴 Stop recommendations:      {stop_count}")
    print(f"   🗑️  Delete recommendations:    {delete_count}")
    print(f"   📉 Downgrade recommendations: {downgrade_count}")
    print("-" * 60)
    print(f"   📝 TOTAL NEW RECOMMENDATIONS: {total}")
    print("=" * 60)
    
    # Show pending recommendations summary
    pending = fetch_one("""
        SELECT 
            COUNT(*) as count,
            ROUND(SUM(potential_savings), 2) as total_savings
        FROM Recommendations
        WHERE status = 'pending'
    """)
    
    if pending and pending['count'] > 0:
        print(f"\n   📋 Total Pending Recommendations: {pending['count']}")
        print(f"   💰 Total Potential Savings: ${pending['total_savings']:,.2f}/month")
        print(f"   📅 Annual Savings Potential: ${pending['total_savings'] * 12:,.2f}")
    
    print("\n✅ Recommendation generation complete!")
    
    return total


# ============================================================================
# BONUS: Get Recommendations Summary
# ============================================================================

def get_recommendations_summary():
    """
    Get a summary of all recommendations for API/dashboard use.
    
    Returns:
        dict: Summary statistics
    """
    # By status
    by_status = fetch_all("""
        SELECT status, COUNT(*) as count, ROUND(SUM(potential_savings), 2) as savings
        FROM Recommendations
        GROUP BY status
    """)
    
    # By type
    by_type = fetch_all("""
        SELECT type, COUNT(*) as count, ROUND(SUM(potential_savings), 2) as savings
        FROM Recommendations
        WHERE status = 'pending'
        GROUP BY type
    """)
    
    # By priority
    by_priority = fetch_all("""
        SELECT priority, COUNT(*) as count, ROUND(SUM(potential_savings), 2) as savings
        FROM Recommendations
        WHERE status = 'pending'
        GROUP BY priority
        ORDER BY FIELD(priority, 'critical', 'high', 'medium', 'low')
    """)
    
    # Top 5 pending
    top_5 = fetch_all("""
        SELECT 
            rec.rec_id,
            r.name as resource_name,
            r.type as resource_type,
            rec.type as rec_type,
            rec.potential_savings,
            rec.priority,
            rec.text
        FROM Recommendations rec
        JOIN Resources r ON rec.resource_id = r.resource_id
        WHERE rec.status = 'pending'
        ORDER BY rec.potential_savings DESC
        LIMIT 5
    """)
    
    return {
        'by_status': {s['status']: {'count': s['count'], 'savings': s['savings']} for s in by_status},
        'by_type': {t['type']: {'count': t['count'], 'savings': t['savings']} for t in by_type},
        'by_priority': {p['priority']: {'count': p['count'], 'savings': p['savings']} for p in by_priority},
        'top_5': top_5
    }


# ============================================================================
# MAIN: Run recommendation engine when script is executed directly
# ============================================================================

if __name__ == "__main__":
    run_all_recommendations()
    
    # Show top recommendations
    print("\n" + "=" * 60)
    print("     🔥 TOP 5 PENDING RECOMMENDATIONS")
    print("=" * 60)
    
    top_recs = fetch_all("""
        SELECT 
            rec.rec_id,
            r.name,
            r.type as resource_type,
            rec.type as action,
            rec.potential_savings,
            rec.priority
        FROM Recommendations rec
        JOIN Resources r ON rec.resource_id = r.resource_id
        WHERE rec.status = 'pending'
        ORDER BY rec.potential_savings DESC
        LIMIT 5
    """)
    
    for i, rec in enumerate(top_recs, 1):
        print(f"\n   {i}. {rec['name']} ({rec['resource_type']})")
        print(f"      Action: {rec['action'].upper()}")
        print(f"      Savings: ${rec['potential_savings']:,.2f}/month")
        print(f"      Priority: {rec['priority'].upper()}")
    
    print("\n" + "=" * 60)
