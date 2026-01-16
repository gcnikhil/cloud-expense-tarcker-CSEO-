"""
============================================================================
CSEO - Cryptography Utilities
============================================================================

This module provides secure encryption/decryption for storing cloud credentials.
Uses Fernet symmetric encryption (AES-128-CBC with HMAC).

IMPORTANT: Keep ENCRYPTION_KEY secret and backed up!

Usage:
    from crypto_utils import encrypt_credential, decrypt_credential
    
    # Encrypt before storing in DB
    encrypted = encrypt_credential("my-secret-key")
    
    # Decrypt when using
    decrypted = decrypt_credential(encrypted)

============================================================================
"""

import os
import base64
import hashlib
from cryptography.fernet import Fernet
from dotenv import load_dotenv

load_dotenv()


# ============================================================================
# ENCRYPTION KEY MANAGEMENT
# ============================================================================

def get_or_create_encryption_key():
    """
    Get encryption key from environment or generate a new one.
    
    Returns:
        bytes: Fernet-compatible encryption key
    """
    key = os.getenv('ENCRYPTION_KEY')
    
    if key:
        # Ensure key is properly formatted
        try:
            # If it's a valid Fernet key, use it
            Fernet(key.encode())
            return key.encode()
        except Exception:
            # If not valid, derive from the provided key
            return derive_key_from_password(key)
    else:
        # Generate a new key (should be saved to .env!)
        new_key = Fernet.generate_key()
        print("⚠️  WARNING: No ENCRYPTION_KEY found in .env!")
        print(f"   Generated new key: {new_key.decode()}")
        print("   Add this to your .env file: ENCRYPTION_KEY={new_key.decode()}")
        return new_key


def derive_key_from_password(password):
    """
    Derive a Fernet key from a password string.
    Uses SHA-256 and base64 encoding.
    
    Args:
        password (str): Password to derive key from
    
    Returns:
        bytes: Fernet-compatible key
    """
    # Hash the password
    hashed = hashlib.sha256(password.encode()).digest()
    # Encode to base64 (Fernet needs 32 url-safe base64-encoded bytes)
    key = base64.urlsafe_b64encode(hashed)
    return key


# Initialize the cipher
ENCRYPTION_KEY = get_or_create_encryption_key()
cipher = Fernet(ENCRYPTION_KEY)


# ============================================================================
# ENCRYPTION FUNCTIONS
# ============================================================================

def encrypt_credential(plaintext):
    """
    Encrypt a credential for database storage.
    
    Args:
        plaintext (str): The credential to encrypt
    
    Returns:
        str: Base64-encoded encrypted string (safe for VARCHAR storage)
    """
    if not plaintext:
        return None
    
    try:
        encrypted = cipher.encrypt(plaintext.encode())
        return encrypted.decode('utf-8')  # Store as string in DB
    except Exception as e:
        print(f"❌ Encryption error: {e}")
        return None


def decrypt_credential(encrypted_text):
    """
    Decrypt a credential from database.
    
    Args:
        encrypted_text (str): The encrypted string from database
    
    Returns:
        str: Decrypted plaintext credential
    """
    if not encrypted_text:
        return None
    
    try:
        decrypted = cipher.decrypt(encrypted_text.encode())
        return decrypted.decode('utf-8')
    except Exception as e:
        print(f"❌ Decryption error: {e}")
        return None


# ============================================================================
# PASSWORD HASHING (for user passwords)
# ============================================================================

def hash_password(password):
    """
    Hash a password using bcrypt-style hashing.
    Uses PBKDF2 with SHA-256 for compatibility without bcrypt.
    
    Args:
        password (str): Plain text password
    
    Returns:
        str: Hashed password (safe for storage)
    """
    import hashlib
    import secrets
    
    # Generate salt
    salt = secrets.token_hex(16)
    
    # Hash with PBKDF2
    key = hashlib.pbkdf2_hmac(
        'sha256',
        password.encode('utf-8'),
        salt.encode('utf-8'),
        100000  # iterations
    )
    
    # Return salt:hash format
    return f"{salt}:{key.hex()}"


def verify_password(password, hashed):
    """
    Verify a password against its hash.
    
    Args:
        password (str): Plain text password to verify
        hashed (str): Stored hash from database
    
    Returns:
        bool: True if password matches
    """
    import hashlib
    
    try:
        salt, stored_hash = hashed.split(':')
        
        # Hash the provided password with the same salt
        key = hashlib.pbkdf2_hmac(
            'sha256',
            password.encode('utf-8'),
            salt.encode('utf-8'),
            100000
        )
        
        return key.hex() == stored_hash
    except Exception:
        return False


# ============================================================================
# JWT TOKEN FUNCTIONS
# ============================================================================

import jwt
from datetime import datetime, timedelta

JWT_SECRET = os.getenv('JWT_SECRET', 'cseo-super-secret-key-change-in-production')
JWT_EXPIRY_HOURS = int(os.getenv('JWT_EXPIRY_HOURS', 24))


def create_jwt_token(user_id, email):
    """
    Create a JWT token for authenticated user.
    
    Args:
        user_id (int): User's database ID
        email (str): User's email
    
    Returns:
        str: JWT token
    """
    payload = {
        'user_id': user_id,
        'email': email,
        'exp': datetime.utcnow() + timedelta(hours=JWT_EXPIRY_HOURS),
        'iat': datetime.utcnow()
    }
    
    return jwt.encode(payload, JWT_SECRET, algorithm='HS256')


def verify_jwt_token(token):
    """
    Verify and decode a JWT token.
    
    Args:
        token (str): JWT token to verify
    
    Returns:
        dict: Decoded payload if valid, None if invalid
    """
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=['HS256'])
        return payload
    except jwt.ExpiredSignatureError:
        print("❌ Token expired")
        return None
    except jwt.InvalidTokenError as e:
        print(f"❌ Invalid token: {e}")
        return None


def get_token_hash(token):
    """
    Create a hash of JWT token for database storage.
    Used to track/revoke sessions.
    
    Args:
        token (str): JWT token
    
    Returns:
        str: SHA-256 hash of token
    """
    return hashlib.sha256(token.encode()).hexdigest()


# ============================================================================
# TEST
# ============================================================================

if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("   🔐 Crypto Utils Test")
    print("=" * 60)
    
    # Test credential encryption
    test_secret = "my-azure-client-secret-12345"
    encrypted = encrypt_credential(test_secret)
    decrypted = decrypt_credential(encrypted)
    
    print(f"\n📝 Original:  {test_secret}")
    print(f"🔒 Encrypted: {encrypted[:50]}...")
    print(f"🔓 Decrypted: {decrypted}")
    print(f"✅ Match: {test_secret == decrypted}")
    
    # Test password hashing
    test_password = "MySecurePassword123!"
    hashed = hash_password(test_password)
    verified = verify_password(test_password, hashed)
    wrong = verify_password("WrongPassword", hashed)
    
    print(f"\n🔑 Password:  {test_password}")
    print(f"🔒 Hash:      {hashed[:50]}...")
    print(f"✅ Verify correct: {verified}")
    print(f"❌ Verify wrong:   {wrong}")
    
    # Test JWT
    token = create_jwt_token(1, "test@example.com")
    decoded = verify_jwt_token(token)
    
    print(f"\n🎫 JWT Token: {token[:50]}...")
    print(f"📋 Decoded:   {decoded}")
    
    print("\n" + "=" * 60)
