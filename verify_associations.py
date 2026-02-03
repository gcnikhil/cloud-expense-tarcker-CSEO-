"""
Verify and display current user-account associations
"""
from database import fetch_all

print("Current user-account-resource associations:")
print("=" * 70)

result = fetch_all("""
    SELECT u.name as user_name, 
           CONCAT(cp.name, ' Account #', uca.account_id) as account_name,
           cp.name as provider,
           COUNT(res.resource_id) as resource_count
    FROM UserCloudAccount uca 
    JOIN User u ON uca.UID = u.UID
    JOIN CloudProvider cp ON uca.CPID = cp.CPID
    LEFT JOIN Resources res ON uca.account_id = res.account_id
    GROUP BY u.name, uca.account_id, cp.name
    ORDER BY u.name
""")

if result:
    for r in result:
        print(f"  {r['user_name']}: {r['account_name']} ({r['provider']}) - {r['resource_count']} resources")
else:
    print("  No associations found!")
