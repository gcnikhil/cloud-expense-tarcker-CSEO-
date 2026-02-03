"""
Debug user-account relationships
"""
from database import fetch_all

print("=" * 70)
print("USERS")
print("=" * 70)
users = fetch_all("SELECT UID, name, email FROM User")
for u in users:
    print(f"  UID={u['UID']}: {u['name']} ({u['email']})")

print("\n" + "=" * 70)
print("CLOUD ACCOUNTS")
print("=" * 70)
accounts = fetch_all("""
    SELECT uca.account_id, uca.UID, uca.account_name, cp.name as provider
    FROM UserCloudAccount uca
    JOIN CloudProvider cp ON uca.CPID = cp.CPID
""")
for a in accounts:
    print(f"  account_id={a['account_id']}, UID={a['UID']}, name={a['account_name']}, provider={a['provider']}")

print("\n" + "=" * 70)
print("RESOURCES COUNT BY ACCOUNT")
print("=" * 70)
resources = fetch_all("""
    SELECT uca.account_id, uca.account_name, uca.UID, COUNT(r.resource_id) as resource_count
    FROM UserCloudAccount uca
    LEFT JOIN Resources r ON uca.account_id = r.account_id
    GROUP BY uca.account_id, uca.account_name, uca.UID
""")
for r in resources:
    print(f"  account_id={r['account_id']}, UID={r['UID']}, name={r['account_name']}: {r['resource_count']} resources")

print("\n" + "=" * 70)
print("FINDING CHIRAG AND NEETHA")
print("=" * 70)
chirag = next((u for u in users if 'chirag' in u['name'].lower()), None)
neetha = next((u for u in users if 'neetha' in u['name'].lower()), None)

if chirag:
    print(f"Chirag: UID={chirag['UID']}")
    chirag_accounts = [a for a in accounts if a['UID'] == chirag['UID']]
    print(f"  Accounts: {chirag_accounts}")
else:
    print("Chirag not found!")

if neetha:
    print(f"Neetha: UID={neetha['UID']}")
    neetha_accounts = [a for a in accounts if a['UID'] == neetha['UID']]
    print(f"  Accounts: {neetha_accounts}")
else:
    print("Neetha not found!")
