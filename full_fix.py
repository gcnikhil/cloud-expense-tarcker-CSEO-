"""
Full investigation and fix for user-account associations
"""
from database import fetch_all, execute_query

print("=" * 70)
print("INVESTIGATION")
print("=" * 70)

# 1. Get all users
print("\n1. ALL USERS:")
users = fetch_all("SELECT UID, name, email FROM User ORDER BY UID")
for u in users:
    print(f"   UID={u['UID']}: {u['name']} ({u['email']})")

# Find Chirag and Neetha UIDs
chirag_uid = None
neetha_uid = None
for u in users:
    if 'chirag' in u['name'].lower():
        chirag_uid = u['UID']
    if 'neetha' in u['name'].lower():
        neetha_uid = u['UID']

print(f"\n   => Chirag UID = {chirag_uid}")
print(f"   => Neetha UID = {neetha_uid}")

# 2. Get all cloud accounts
print("\n2. ALL CLOUD ACCOUNTS:")
accounts = fetch_all("""
    SELECT uca.account_id, uca.UID, cp.name as provider
    FROM UserCloudAccount uca
    JOIN CloudProvider cp ON uca.CPID = cp.CPID
    ORDER BY uca.account_id
""")
for a in accounts:
    print(f"   account_id={a['account_id']}, UID={a['UID']}, provider={a['provider']}")

# 3. Resources per account
print("\n3. RESOURCES PER ACCOUNT:")
resources = fetch_all("""
    SELECT r.account_id, COUNT(*) as cnt
    FROM Resources r
    GROUP BY r.account_id
    ORDER BY r.account_id
""")
for r in resources:
    print(f"   account_id={r['account_id']}: {r['cnt']} resources")

# 4. Find which accounts have Azure resources (for Chirag)
print("\n4. AZURE ACCOUNTS (for Chirag):")
azure_accounts = [a for a in accounts if a['provider'] == 'Azure']
for a in azure_accounts:
    res_count = next((r['cnt'] for r in resources if r['account_id'] == a['account_id']), 0)
    print(f"   account_id={a['account_id']}, current UID={a['UID']}, resources={res_count}")

# 5. Find accounts with resources for Neetha
print("\n5. OTHER ACCOUNTS WITH RESOURCES (for Neetha):")
for a in accounts:
    if a['provider'] != 'Azure':
        res_count = next((r['cnt'] for r in resources if r['account_id'] == a['account_id']), 0)
        if res_count > 0:
            print(f"   account_id={a['account_id']}, provider={a['provider']}, current UID={a['UID']}, resources={res_count}")

print("\n" + "=" * 70)
print("FIXING ALL ACCOUNTS")
print("=" * 70)

# Assign ALL Azure accounts to Chirag
if chirag_uid:
    for a in azure_accounts:
        res_count = next((r['cnt'] for r in resources if r['account_id'] == a['account_id']), 0)
        if res_count > 0:
            print(f"\n   Assigning Azure account {a['account_id']} ({res_count} resources) to Chirag (UID={chirag_uid})")
            execute_query("UPDATE UserCloudAccount SET UID = %s WHERE account_id = %s", (chirag_uid, a['account_id']))

# Assign accounts with resources (non-Azure) to Neetha
if neetha_uid:
    for a in accounts:
        if a['provider'] != 'Azure':
            res_count = next((r['cnt'] for r in resources if r['account_id'] == a['account_id']), 0)
            if res_count > 0:
                print(f"\n   Assigning {a['provider']} account {a['account_id']} ({res_count} resources) to Neetha (UID={neetha_uid})")
                execute_query("UPDATE UserCloudAccount SET UID = %s WHERE account_id = %s", (neetha_uid, a['account_id']))

print("\n" + "=" * 70)
print("FINAL VERIFICATION")
print("=" * 70)

final = fetch_all("""
    SELECT u.name, uca.account_id, cp.name as provider,
           (SELECT COUNT(*) FROM Resources r WHERE r.account_id = uca.account_id) as resources
    FROM UserCloudAccount uca
    JOIN User u ON uca.UID = u.UID
    JOIN CloudProvider cp ON uca.CPID = cp.CPID
    ORDER BY u.name, uca.account_id
""")

print("\nFinal account assignments:")
for f in final:
    print(f"   {f['name']}: {f['provider']} (account {f['account_id']}) - {f['resources']} resources")

print("\n" + "=" * 70)
print("DONE! Refresh the portal page now.")
print("=" * 70)
