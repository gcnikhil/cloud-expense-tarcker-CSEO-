"""
============================================================================
CLOUD SUBSCRIPTION EXPENSE OPTIMIZER (CSEO) - USAGE ANALYSIS
============================================================================

This module analyzes cloud resource usage to detect waste and calculate
potential savings. It identifies idle resources, calculates wasted costs,
and generates actionable reports.

Usage:
    python analyze.py
    
    Or import functions:
    from analyze import find_idle_resources, calculate_wasted_cost

============================================================================
"""

from datetime import datetime, timedelta
from database import fetch_all, fetch_one
from config import IDLE_CPU_THRESHOLD, IDLE_HOURS_THRESHOLD, HOURS_PER_MONTH


# ============================================================================
# FUNCTION 1: FIND IDLE RESOURCES
# ============================================================================

def find_idle_resources():
    """
    Find all resources that are considered "idle" based on usage metrics.
    
    Criteria for idle:
    - CPU usage below threshold (default: 10%)
    - Last active more than 48 hours ago
    - Status is 'running' or 'idle' (not 'stopped')
    
    Returns:
        list: List of dicts with idle resource details
        
    Example:
        idle = find_idle_resources()
        for r in idle:
            print(f"{r['name']}: {r['cpu_usage']}% CPU, ${r['monthly_cost']}/month")
    """
    # Calculate the cutoff time for "idle" (48 hours ago)
    idle_cutoff = datetime.now() - timedelta(hours=IDLE_HOURS_THRESHOLD)
    
    query = """
        SELECT 
            r.resource_id,
            r.name,
            r.type,
            r.region,
            r.status,
            r.cost_per_hour,
            ROUND(r.cost_per_hour * %s, 2) as monthly_cost,
            u.name as owner_name,
            u.email as owner_email,
            cp.name as provider,
            um.cpu_usage,
            um.memory_usage,
            um.last_active,
            DATEDIFF(NOW(), um.last_active) as idle_days
        FROM Resources r
        JOIN UserCloudAccount uca ON r.account_id = uca.account_id
        JOIN User u ON uca.UID = u.UID
        JOIN CloudProvider cp ON r.CPID = cp.CPID
        JOIN UsageMetrics um ON r.resource_id = um.resource_id
        WHERE um.cpu_usage < %s
          AND um.last_active < %s
          AND r.status IN ('running', 'idle')
        ORDER BY monthly_cost DESC
    """
    
    params = (HOURS_PER_MONTH, IDLE_CPU_THRESHOLD, idle_cutoff)
    results = fetch_all(query, params)
    
    return results if results else []


# ============================================================================
# FUNCTION 2: CALCULATE WASTED COST
# ============================================================================

def calculate_wasted_cost(print_summary=True):
    """
    Calculate total monthly cost wasted on idle resources.
    
    Formula: SUM(cost_per_hour * 730) for all idle resources
    
    Args:
        print_summary (bool): Whether to print the summary
    
    Returns:
        float: Total monthly waste in dollars
        
    Example:
        waste = calculate_wasted_cost()
        # Output: 💸 Total Monthly Waste: $2,456.78
    """
    idle_resources = find_idle_resources()
    
    if not idle_resources:
        if print_summary:
            print("✅ No idle resources found! Great job!")
        return 0.0
    
    # Sum up all monthly costs
    total_waste = sum(r['monthly_cost'] for r in idle_resources)
    
    if print_summary:
        print(f"\n💸 Total Monthly Waste: ${total_waste:,.2f}")
        print(f"   Annual Waste: ${total_waste * 12:,.2f}")
        print(f"   Idle Resources: {len(idle_resources)}")
    
    return total_waste


# ============================================================================
# FUNCTION 3: ANALYZE COST TREND
# ============================================================================

def analyze_cost_trend(account_id, days=30):
    """
    Analyze cost trends for a specific cloud account.
    
    Calculates:
    - Average, min, max daily costs
    - Trend direction (increasing/decreasing/stable)
    - Week-over-week comparison
    
    Args:
        account_id (int): The cloud account ID to analyze
        days (int): Number of days to analyze (default: 30)
    
    Returns:
        dict: Cost statistics and trend info
        
    Example:
        stats = analyze_cost_trend(1, days=30)
        print(f"Trend: {stats['trend']}")
    """
    # Get account info
    account_info = fetch_one("""
        SELECT 
            uca.account_id,
            u.name as user_name,
            cp.name as provider
        FROM UserCloudAccount uca
        JOIN User u ON uca.UID = u.UID
        JOIN CloudProvider cp ON uca.CPID = cp.CPID
        WHERE uca.account_id = %s
    """, (account_id,))
    
    if not account_info:
        print(f"Account {account_id} not found")
        return None
    
    # Get cost history
    cost_history = fetch_all("""
        SELECT 
            date,
            total_cost,
            vm_cost,
            storage_cost,
            database_cost
        FROM CostHistory
        WHERE account_id = %s
          AND date >= DATE_SUB(CURDATE(), INTERVAL %s DAY)
        ORDER BY date ASC
    """, (account_id, days))
    
    if not cost_history:
        print(f"No cost history found for account {account_id}")
        return None
    
    # Calculate statistics
    costs = [record['total_cost'] for record in cost_history]
    
    avg_cost = sum(costs) / len(costs)
    min_cost = min(costs)
    max_cost = max(costs)
    total_cost = sum(costs)
    
    # Calculate first week vs last week average for trend
    week_size = min(7, len(costs) // 2)
    
    if len(costs) >= 14:
        first_week_avg = sum(costs[:week_size]) / week_size
        last_week_avg = sum(costs[-week_size:]) / week_size
        
        # Determine trend
        change_pct = ((last_week_avg - first_week_avg) / first_week_avg) * 100 if first_week_avg > 0 else 0
        
        if change_pct > 10:
            trend = "📈 INCREASING"
            trend_desc = f"+{change_pct:.1f}%"
        elif change_pct < -10:
            trend = "📉 DECREASING"
            trend_desc = f"{change_pct:.1f}%"
        else:
            trend = "➡️ STABLE"
            trend_desc = f"{change_pct:+.1f}%"
    else:
        trend = "📊 INSUFFICIENT DATA"
        trend_desc = "Need 14+ days"
        first_week_avg = avg_cost
        last_week_avg = avg_cost
        change_pct = 0
    
    # Build result
    result = {
        'account_id': account_id,
        'user_name': account_info['user_name'],
        'provider': account_info['provider'],
        'days_analyzed': len(costs),
        'total_cost': round(total_cost, 2),
        'avg_daily_cost': round(avg_cost, 2),
        'min_daily_cost': round(float(min_cost), 2),
        'max_daily_cost': round(float(max_cost), 2),
        'first_week_avg': round(first_week_avg, 2),
        'last_week_avg': round(last_week_avg, 2),
        'change_pct': round(change_pct, 2),
        'trend': trend,
        'trend_desc': trend_desc
    }
    
    # Print summary
    print(f"\n{'='*50}")
    print(f"📊 Cost Trend Analysis: {account_info['user_name']}'s {account_info['provider']}")
    print(f"{'='*50}")
    print(f"   Period: Last {len(costs)} days")
    print(f"   Total Spend: ${total_cost:,.2f}")
    print(f"   Daily Average: ${avg_cost:,.2f}")
    print(f"   Range: ${float(min_cost):,.2f} - ${float(max_cost):,.2f}")
    print(f"   Trend: {trend} ({trend_desc})")
    
    return result


# ============================================================================
# FUNCTION 4: GENERATE USAGE REPORT
# ============================================================================

def generate_usage_report():
    """
    Generate a comprehensive usage analysis report.
    
    Includes:
    - Summary of idle resources
    - Total wasted cost
    - Top 5 most wasteful resources
    - Recommendations
    
    Example:
        generate_usage_report()
    """
    print("\n" + "=" * 60)
    print("          🔍 CSEO USAGE ANALYSIS REPORT")
    print("=" * 60)
    print(f"   Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)
    
    # Get idle resources
    idle_resources = find_idle_resources()
    
    # Calculate waste
    total_waste = calculate_wasted_cost(print_summary=False)
    
    # Summary section
    print("\n📋 SUMMARY")
    print("-" * 40)
    print(f"   Total Idle Resources: {len(idle_resources)}")
    print(f"   Monthly Waste: ${total_waste:,.2f}")
    print(f"   Annual Waste: ${total_waste * 12:,.2f}")
    
    if not idle_resources:
        print("\n✅ No idle resources detected! Your cloud is optimized.")
        return
    
    # Breakdown by status
    running_idle = [r for r in idle_resources if r['status'] == 'running']
    status_idle = [r for r in idle_resources if r['status'] == 'idle']
    
    print(f"\n   Running but Idle: {len(running_idle)}")
    print(f"   Marked as Idle: {len(status_idle)}")
    
    # Breakdown by provider
    print("\n📊 WASTE BY PROVIDER")
    print("-" * 40)
    
    providers = {}
    for r in idle_resources:
        provider = r['provider']
        if provider not in providers:
            providers[provider] = {'count': 0, 'waste': 0}
        providers[provider]['count'] += 1
        providers[provider]['waste'] += r['monthly_cost']
    
    for provider, data in sorted(providers.items(), key=lambda x: x[1]['waste'], reverse=True):
        print(f"   {provider}: {data['count']} resources, ${data['waste']:,.2f}/month")
    
    # Breakdown by owner
    print("\n👤 WASTE BY OWNER")
    print("-" * 40)
    
    owners = {}
    for r in idle_resources:
        owner = r['owner_name']
        if owner not in owners:
            owners[owner] = {'count': 0, 'waste': 0}
        owners[owner]['count'] += 1
        owners[owner]['waste'] += r['monthly_cost']
    
    for owner, data in sorted(owners.items(), key=lambda x: x[1]['waste'], reverse=True):
        print(f"   {owner}: {data['count']} resources, ${data['waste']:,.2f}/month")
    
    # Top 5 most wasteful resources
    print("\n🔥 TOP 5 MOST WASTEFUL RESOURCES")
    print("-" * 40)
    
    top_5 = idle_resources[:5]
    for i, r in enumerate(top_5, 1):
        print(f"   {i}. {r['name']} ({r['type']})")
        print(f"      Owner: {r['owner_name']} | Provider: {r['provider']}")
        print(f"      CPU: {r['cpu_usage']}% | Idle: {r['idle_days']} days")
        print(f"      💰 Wasted: ${r['monthly_cost']:,.2f}/month")
        print()
    
    # Breakdown by resource type
    print("📦 WASTE BY RESOURCE TYPE")
    print("-" * 40)
    
    types = {}
    for r in idle_resources:
        rtype = r['type']
        if rtype not in types:
            types[rtype] = {'count': 0, 'waste': 0}
        types[rtype]['count'] += 1
        types[rtype]['waste'] += r['monthly_cost']
    
    for rtype, data in sorted(types.items(), key=lambda x: x[1]['waste'], reverse=True):
        print(f"   {rtype}: {data['count']} resources, ${data['waste']:,.2f}/month")
    
    # Recommendations
    print("\n💡 RECOMMENDATIONS")
    print("-" * 40)
    
    if len(running_idle) > 0:
        print(f"   ⚠️  Stop {len(running_idle)} running-but-idle resources")
        print(f"      Potential savings: ${sum(r['monthly_cost'] for r in running_idle):,.2f}/month")
    
    long_idle = [r for r in idle_resources if r['idle_days'] > 7]
    if len(long_idle) > 0:
        print(f"   🗑️  Consider deleting {len(long_idle)} resources idle > 7 days")
    
    # Final summary
    print("\n" + "=" * 60)
    print(f"   💸 TOTAL RECOVERABLE: ${total_waste:,.2f}/month")
    print(f"   📅 ANNUAL SAVINGS: ${total_waste * 12:,.2f}")
    print("=" * 60 + "\n")


# ============================================================================
# BONUS: QUICK STATS
# ============================================================================

def get_quick_stats():
    """
    Get quick statistics for dashboard display.
    
    Returns:
        dict: Key statistics
    """
    # Total resources
    total = fetch_one("SELECT COUNT(*) as count FROM Resources")
    
    # Resources by status
    by_status = fetch_all("""
        SELECT status, COUNT(*) as count 
        FROM Resources 
        GROUP BY status
    """)
    
    # Idle resources
    idle = find_idle_resources()
    
    # Total monthly cost
    cost = fetch_one("""
        SELECT ROUND(SUM(cost_per_hour * 730), 2) as total 
        FROM Resources
    """)
    
    return {
        'total_resources': total['count'] if total else 0,
        'by_status': {s['status']: s['count'] for s in by_status},
        'idle_count': len(idle),
        'total_monthly_cost': cost['total'] if cost else 0,
        'wasted_monthly': sum(r['monthly_cost'] for r in idle)
    }


# ============================================================================
# MAIN: Run analysis when script is executed directly
# ============================================================================

if __name__ == "__main__":
    # Generate the full report
    generate_usage_report()
    
    # Optionally analyze trends for each account
    print("\n" + "=" * 60)
    print("          📈 COST TREND ANALYSIS BY ACCOUNT")
    print("=" * 60)
    
    # Get all accounts
    accounts = fetch_all("""
        SELECT DISTINCT uca.account_id
        FROM UserCloudAccount uca
        JOIN CostHistory ch ON uca.account_id = ch.account_id
    """)
    
    for account in accounts[:3]:  # Analyze first 3 accounts
        analyze_cost_trend(account['account_id'], days=30)
    
    print("\n✅ Analysis complete!")
