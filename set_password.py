from crypto_utils import hash_password
from database import execute_query

# Generate hash and update user
hashed = hash_password('neetha123')
print(f"Generated hash: {hashed}")

result = execute_query(
    "UPDATE User SET password = %s WHERE email = %s",
    (hashed, 'emanname888@gmail.com')
)
print(f"Update result: {result}")
print("Password set to: neetha123")
