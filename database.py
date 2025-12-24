"""
============================================================================
CLOUD SUBSCRIPTION EXPENSE OPTIMIZER (CSEO) - DATABASE HELPER
============================================================================

This module provides simple helper functions for MySQL database operations.
Uses mysql-connector-python for database connectivity.

Usage:
    from database import fetch_all, fetch_one, execute_query
    
    # Fetch multiple rows
    users = fetch_all("SELECT * FROM User")
    
    # Fetch single row
    user = fetch_one("SELECT * FROM User WHERE UID = %s", (1,))
    
    # Execute INSERT/UPDATE/DELETE
    rows_affected = execute_query("UPDATE User SET name = %s WHERE UID = %s", ("John", 1))

============================================================================
"""

import mysql.connector
from mysql.connector import Error
from config import DB_CONFIG


# ============================================================================
# FUNCTION 1: GET DATABASE CONNECTION
# ============================================================================

def get_connection():
    """
    Create and return a MySQL database connection.
    
    Returns:
        connection: MySQL connection object, or None if connection fails
    
    Example:
        conn = get_connection()
        if conn:
            # Use connection
            conn.close()
    """
    try:
        connection = mysql.connector.connect(**DB_CONFIG)
        
        if connection.is_connected():
            return connection
            
    except Error as e:
        print(f"Error connecting to MySQL: {e}")
        return None
    
    return None


# ============================================================================
# FUNCTION 2: EXECUTE QUERY (INSERT, UPDATE, DELETE)
# ============================================================================

def execute_query(query, params=None):
    """
    Execute an INSERT, UPDATE, or DELETE query.
    
    Args:
        query (str): SQL query with %s placeholders
        params (tuple): Parameters to substitute into query (optional)
    
    Returns:
        int: Number of rows affected, or -1 on error
    
    Examples:
        # Insert new user
        rows = execute_query(
            "INSERT INTO User (name, email, password) VALUES (%s, %s, %s)",
            ("Alice", "alice@example.com", "hashed_password")
        )
        
        # Update user
        rows = execute_query(
            "UPDATE User SET name = %s WHERE UID = %s",
            ("Alice Smith", 1)
        )
        
        # Delete user
        rows = execute_query(
            "DELETE FROM User WHERE UID = %s",
            (1,)
        )
    """
    connection = None
    cursor = None
    
    try:
        connection = get_connection()
        
        if connection is None:
            print("Failed to get database connection")
            return -1
        
        cursor = connection.cursor()
        
        if params:
            cursor.execute(query, params)
        else:
            cursor.execute(query)
        
        # Commit the transaction
        connection.commit()
        
        # Get number of affected rows
        rowcount = cursor.rowcount
        
        return rowcount
        
    except Error as e:
        print(f"Error executing query: {e}")
        print(f"Query: {query}")
        if params:
            print(f"Params: {params}")
        
        # Rollback on error
        if connection:
            connection.rollback()
        
        return -1
        
    finally:
        # Always close cursor and connection
        if cursor:
            cursor.close()
        if connection and connection.is_connected():
            connection.close()


# ============================================================================
# FUNCTION 3: FETCH ALL ROWS
# ============================================================================

def fetch_all(query, params=None):
    """
    Execute a SELECT query and return all rows as a list of dictionaries.
    
    Args:
        query (str): SQL SELECT query with %s placeholders
        params (tuple): Parameters to substitute into query (optional)
    
    Returns:
        list: List of dictionaries (one per row), or empty list on error
    
    Examples:
        # Fetch all users
        users = fetch_all("SELECT * FROM User")
        for user in users:
            print(user['name'], user['email'])
        
        # Fetch with condition
        resources = fetch_all(
            "SELECT * FROM Resources WHERE status = %s",
            ("running",)
        )
        
        # Fetch with JOIN
        data = fetch_all('''
            SELECT u.name, r.name as resource_name 
            FROM User u 
            JOIN UserCloudAccount uca ON u.UID = uca.UID
            JOIN Resources r ON uca.account_id = r.account_id
        ''')
    """
    connection = None
    cursor = None
    
    try:
        connection = get_connection()
        
        if connection is None:
            print("Failed to get database connection")
            return []
        
        # Use dictionary cursor to get results as dicts
        cursor = connection.cursor(dictionary=True)
        
        if params:
            cursor.execute(query, params)
        else:
            cursor.execute(query)
        
        # Fetch all results
        results = cursor.fetchall()
        
        return results if results else []
        
    except Error as e:
        print(f"Error fetching data: {e}")
        print(f"Query: {query}")
        if params:
            print(f"Params: {params}")
        
        return []
        
    finally:
        # Always close cursor and connection
        if cursor:
            cursor.close()
        if connection and connection.is_connected():
            connection.close()


# ============================================================================
# FUNCTION 4: FETCH ONE ROW
# ============================================================================

def fetch_one(query, params=None):
    """
    Execute a SELECT query and return a single row as a dictionary.
    
    Args:
        query (str): SQL SELECT query with %s placeholders
        params (tuple): Parameters to substitute into query (optional)
    
    Returns:
        dict: Single row as dictionary, or None if no results or error
    
    Examples:
        # Fetch single user by ID
        user = fetch_one("SELECT * FROM User WHERE UID = %s", (1,))
        if user:
            print(f"Found user: {user['name']}")
        
        # Fetch with multiple conditions
        resource = fetch_one(
            "SELECT * FROM Resources WHERE name = %s AND status = %s",
            ("web-server-01", "running")
        )
        
        # Fetch aggregate
        stats = fetch_one("SELECT COUNT(*) as total, SUM(cost_per_hour) as total_cost FROM Resources")
        print(f"Total resources: {stats['total']}")
    """
    connection = None
    cursor = None
    
    try:
        connection = get_connection()
        
        if connection is None:
            print("Failed to get database connection")
            return None
        
        # Use dictionary cursor to get result as dict
        cursor = connection.cursor(dictionary=True)
        
        if params:
            cursor.execute(query, params)
        else:
            cursor.execute(query)
        
        # Fetch single result
        result = cursor.fetchone()
        
        return result
        
    except Error as e:
        print(f"Error fetching data: {e}")
        print(f"Query: {query}")
        if params:
            print(f"Params: {params}")
        
        return None
        
    finally:
        # Always close cursor and connection
        if cursor:
            cursor.close()
        if connection and connection.is_connected():
            connection.close()


# ============================================================================
# BONUS: TEST CONNECTION FUNCTION
# ============================================================================

def test_connection():
    """
    Test the database connection and print status.
    
    Returns:
        bool: True if connection successful, False otherwise
    
    Example:
        if test_connection():
            print("Ready to use database!")
    """
    connection = None
    
    try:
        connection = get_connection()
        
        if connection and connection.is_connected():
            db_info = connection.get_server_info()
            cursor = connection.cursor()
            cursor.execute("SELECT DATABASE()")
            db_name = cursor.fetchone()[0]
            cursor.close()
            
            print(f"✓ Connected to MySQL Server version {db_info}")
            print(f"✓ Database: {db_name}")
            
            return True
        else:
            print("✗ Failed to connect to database")
            return False
            
    except Error as e:
        print(f"✗ Connection error: {e}")
        return False
        
    finally:
        if connection and connection.is_connected():
            connection.close()


# ============================================================================
# MAIN: Test the module when run directly
# ============================================================================

if __name__ == "__main__":
    print("=" * 50)
    print("CSEO Database Connection Test")
    print("=" * 50)
    
    # Test connection
    if test_connection():
        print("\n--- Testing fetch_all ---")
        users = fetch_all("SELECT UID, name, email FROM User LIMIT 3")
        for user in users:
            print(f"  User: {user['name']} ({user['email']})")
        
        print("\n--- Testing fetch_one ---")
        user = fetch_one("SELECT * FROM User WHERE UID = %s", (1,))
        if user:
            print(f"  Found: {user['name']}")
        
        print("\n--- Testing table counts ---")
        tables = ['User', 'CloudProvider', 'UserCloudAccount', 'Resources', 
                  'UsageMetrics', 'Recommendations', 'CostAlerts', 
                  'OptimizationHistory', 'CostHistory']
        
        for table in tables:
            result = fetch_one(f"SELECT COUNT(*) as count FROM {table}")
            if result:
                print(f"  {table}: {result['count']} rows")
    
    print("\n" + "=" * 50)
    print("Test complete!")
    print("=" * 50)
