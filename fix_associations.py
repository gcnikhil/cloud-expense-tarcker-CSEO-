"""
Fix user-account associations - corrected for actual schema
"""
from database import fetch_all, execute_query

print("=" * 70)
print("USERS")
print("=" * 70)
users = fetch_all("SELECT UID, name, email FROM User ORDER BY UID")
for u in users:
    print(f"  UID={u['UID']}: {u['name']}")

print("\n" + "=" * 70)
print("ACCOUNTS AND THEIR RESOURCES")
print("=" * 70)
accounts = fetch_all("""
    SELECT uca.account_id, uca.UID, uca.CPID, cp.name as provider,
           COUNT(r.resource_id) as resources
    FROM UserCloudAccount uca
    JOIN CloudProvider cp ON uca.CPID = cp.CPID
    LEFT JOIN Resources r ON uca.account_id = r.account_id
    GROUP BY uca.account_id, uca.UID, uca.CPID, cp.name
    ORDER BY uca.account_id
""")
for a in accounts:
    print(f"  account_id={a['account_id']}, current_UID={a['UID']}, {a['provider']}: {a['resources']} resources")

# Find Chirag and Neetha
chirag = next((u for u in users if 'chirag' in u['name'].lower()), None)
neetha = next((u for u in users if 'neetha' in u['name'].lower()), None)

print("\n" + "=" * 70)  
print("FIXING")
print("=" * 70)

if chirag:
    print(f"Chirag UID = {chirag['UID']}")
if neetha:
    print(f"Neetha UID = {neetha['UID']}")

# Find Azure account (CPID=2) and assign to Chirag
azure_accounts = [a for a in accounts if a['provider'] == 'Azure' and a['resources'] > 0]
if azure_accounts and chirag:
    azure_acc = azure_accounts[0]
    print(f"\nAssigning Azure account (id={azure_acc['account_id']}, {azure_acc['resources']} resources) to Chirag")
    execute_query("UPDATE UserCloudAccount SET UID = %s WHERE account_id = %s", 
                 (chirag['UID'], azure_acc['account_id']))
    print("  Done!")

# Find other accounts with resources for Neetha
if neetha:
    for a in accounts:
        # Skip Azure accounts we assigned to Chirag
        if a in azure_accounts:
            continue
        if a['resources'] > 0:
            print(f"\nAssigning {a['provider']} account (id={a['account_id']}, {a['resources']} resources) to Neetha")
            execute_query("UPDATE UserCloudAccount SET UID = %s WHERE account_id = %s", 
                         (neetha['UID'], a['account_id']))
            print("  Done!")
            break

print("\n" + "=" * 70)
print("FINAL STATE")
print("=" * 70)
final = fetch_all("""
    SELECT u.name, uca.account_id, cp.name as provider,
           COUNT(r.resource_id) as resources
    FROM UserCloudAccount uca
    JOIN User u ON uca.UID = u.UID
    JOIN CloudProvider cp ON uca.CPID = cp.CPID
    LEFT JOIN Resources r ON uca.account_id = r.account_id
    GROUP BY u.name, uca.account_id, cp.name
    ORDER BY u.name
""")
for f in final:
    print(f"  {f['name']}: {f['provider']} (account_id={f['account_id']}) - {f['resources']} resources")

print("\nDone! Try logging in now.")
