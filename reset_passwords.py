"""
Check users and reset passwords
"""
from database import fetch_all, execute_query
from crypto_utils import hash_password

# Show all users
print("=" * 60)
print("Current users in database:")
print("=" * 60)
users = fetch_all("SELECT UID, name, email, password FROM User")
if users:
    for u in users:
        has_pwd = "YES" if u['password'] else "NO"
        print(f"  {u['UID']}: {u['name']:<20} | {u['email']:<35} | has_password={has_pwd}")
else:
    print("  No users found!")

# Now reset password for Chirag
print("\n" + "=" * 60)
print("Setting passwords...")
print("=" * 60)

# Find Chirag
chirag = None
neetha = None
for u in (users or []):
    if 'chirag' in u['name'].lower() or 'chirag' in u['email'].lower():
        chirag = u
    if 'neetha' in u['name'].lower() or 'emanname' in u['email'].lower():
        neetha = u

if chirag:
    h = hash_password('chirag123')
    execute_query("UPDATE User SET password = %s WHERE UID = %s", (h, chirag['UID']))
    print(f"  Chirag (UID={chirag['UID']}): password set to 'chirag123'")
else:
    print("  Chirag not found!")

if neetha:
    h = hash_password('neetha123')
    execute_query("UPDATE User SET password = %s WHERE UID = %s", (h, neetha['UID']))
    print(f"  Neetha (UID={neetha['UID']}): password set to 'neetha123'")
else:
    print("  Neetha not found!")

print("\nDone!")
