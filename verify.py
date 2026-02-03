"""
Quick verification of account assignments
"""
from database import fetch_all

print("User Account Summary:")
print("=" * 50)

result = fetch_all("""
    SELECT u.name, COUNT(uca.account_id) as accts
    FROM User u 
    LEFT JOIN UserCloudAccount uca ON u.UID = uca.UID 
    GROUP BY u.UID, u.name
    ORDER BY u.name
""")

for r in result:
    print(f"  {r['name']}: {r['accts']} account(s)")
