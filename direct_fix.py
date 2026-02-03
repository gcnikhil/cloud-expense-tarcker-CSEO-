"""
Direct fix - assign accounts to Chirag and Neetha
"""
from database import execute_query, fetch_all

# Account 9 has Azure resources -> assign to Chirag (UID=6)
# Account 5 has other resources -> assign to Neetha (UID=7)

print("Assigning account 9 to Chirag (UID=6)...")
execute_query("UPDATE UserCloudAccount SET UID = 6 WHERE account_id = 9")

print("Assigning account 5 to Neetha (UID=7)...")
execute_query("UPDATE UserCloudAccount SET UID = 7 WHERE account_id = 5")

print("\nVerifying...")
result = fetch_all("""
    SELECT uca.account_id, uca.UID, u.name, cp.name as provider,
           COUNT(r.resource_id) as resources
    FROM UserCloudAccount uca
    JOIN User u ON uca.UID = u.UID
    JOIN CloudProvider cp ON uca.CPID = cp.CPID
    LEFT JOIN Resources r ON uca.account_id = r.account_id
    GROUP BY uca.account_id, uca.UID, u.name, cp.name
""")

print("\nCurrent state:")
for r in result:
    print(f"  Account {r['account_id']}: {r['name']} ({r['provider']}) - {r['resources']} resources")

print("\nDone!")
