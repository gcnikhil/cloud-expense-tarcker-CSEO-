"""
============================================================================
CSEO - Authentication & User Management Routes
============================================================================
REST API endpoints for user auth and cloud account management.
============================================================================
"""

from flask import Blueprint, request, jsonify, g
from functools import wraps
from database import fetch_one, fetch_all, execute_query
from crypto_utils import (
    hash_password, 
    verify_password, 
    create_jwt_token, 
    verify_jwt_token,
    encrypt_credential,
    decrypt_credential
)

auth_bp = Blueprint('auth', __name__)

# Provider ID mapping
PROVIDERS = {'aws': 1, 'azure': 2, 'gcp': 3}


def token_required(f):
    """Decorator to require valid JWT token."""
    @wraps(f)
    def decorated(*args, **kwargs):
        token = None
        auth_header = request.headers.get('Authorization')
        if auth_header and auth_header.startswith('Bearer '):
            token = auth_header.split(' ')[1]
        
        if not token:
            return jsonify({'success': False, 'message': 'Authentication required'}), 401
        
        payload = verify_jwt_token(token)
        if not payload:
            return jsonify({'success': False, 'message': 'Invalid or expired token'}), 401
        
        user = fetch_one("SELECT UID, name, email FROM User WHERE UID = %s", (payload['user_id'],))
        if not user:
            return jsonify({'success': False, 'message': 'User not found'}), 401
        
        g.current_user = user
        g.current_user_id = user['UID']
        return f(*args, **kwargs)
    return decorated


# ============================================================================
# REGISTER
# ============================================================================
@auth_bp.route('/register', methods=['POST'])
def register():
    """Register a new user."""
    try:
        data = request.get_json()
        if not data:
            return jsonify({'success': False, 'message': 'No data provided'}), 400
        
        name = data.get('name', '').strip()
        email = data.get('email', '').strip().lower()
        password = data.get('password', '')
        
        if not name or not email or not password:
            return jsonify({'success': False, 'message': 'Name, email, and password required'}), 400
        
        if len(password) < 6:
            return jsonify({'success': False, 'message': 'Password must be at least 6 characters'}), 400
        
        # Check if email exists
        existing = fetch_one("SELECT UID FROM User WHERE email = %s", (email,))
        if existing:
            return jsonify({'success': False, 'message': 'Email already registered'}), 409
        
        # Hash and insert
        password_hash = hash_password(password)
        result = execute_query(
            "INSERT INTO User (name, email, password) VALUES (%s, %s, %s)",
            (name, email, password_hash)
        )
        
        if result and result > 0:
            new_user = fetch_one("SELECT UID FROM User WHERE email = %s", (email,))
            print(f"✅ New user registered: {email}")
            return jsonify({
                'success': True,
                'message': 'Registration successful! Please login.',
                'user_id': new_user['UID']
            }), 201
        else:
            return jsonify({'success': False, 'message': 'Registration failed'}), 500
            
    except Exception as e:
        print(f"❌ Registration error: {e}")
        return jsonify({'success': False, 'message': str(e)}), 500


# ============================================================================
# LOGIN
# ============================================================================
@auth_bp.route('/login', methods=['POST'])
def login():
    """Authenticate user and return JWT token."""
    try:
        data = request.get_json()
        if not data:
            return jsonify({'success': False, 'message': 'No data provided'}), 400
        
        email = data.get('email', '').strip().lower()
        password = data.get('password', '')
        
        if not email or not password:
            return jsonify({'success': False, 'message': 'Email and password required'}), 400
        
        user = fetch_one("SELECT UID, name, email, password FROM User WHERE email = %s", (email,))
        if not user:
            return jsonify({'success': False, 'message': 'Invalid email or password'}), 401
        
        if not verify_password(password, user['password']):
            return jsonify({'success': False, 'message': 'Invalid email or password'}), 401
        
        token = create_jwt_token(user['UID'], user['email'])
        print(f"✅ User logged in: {email}")
        
        return jsonify({
            'success': True,
            'message': 'Login successful',
            'token': token,
            'user': {'id': user['UID'], 'name': user['name'], 'email': user['email']}
        })
        
    except Exception as e:
        print(f"❌ Login error: {e}")
        return jsonify({'success': False, 'message': str(e)}), 500


# ============================================================================
# GET PROFILE
# ============================================================================
@auth_bp.route('/profile', methods=['GET'])
@token_required
def get_profile():
    """Get user profile with cloud accounts."""
    try:
        user_id = g.current_user_id
        
        user = fetch_one("SELECT UID, name, email, created_at FROM User WHERE UID = %s", (user_id,))
        
        accounts = fetch_all("""
            SELECT 
                uca.account_id,
                cp.name as provider,
                uca.is_active,
                uca.added_at,
                cc.is_valid,
                cc.last_verified,
                cc.last_error
            FROM UserCloudAccount uca
            JOIN CloudProvider cp ON uca.CPID = cp.CPID
            LEFT JOIN CloudCredentials cc ON uca.account_id = cc.account_id
            WHERE uca.UID = %s
            ORDER BY uca.added_at DESC
        """, (user_id,))
        
        formatted_accounts = []
        for acc in (accounts or []):
            formatted_accounts.append({
                'account_id': acc['account_id'],
                'provider': acc['provider'],
                'is_active': bool(acc['is_active']),
                'added_at': str(acc['added_at']) if acc['added_at'] else None,
                'credentials_valid': bool(acc['is_valid']) if acc['is_valid'] is not None else None,
                'last_verified': str(acc['last_verified']) if acc['last_verified'] else None,
                'last_error': acc['last_error']
            })
        
        return jsonify({
            'success': True,
            'user': {
                'id': user['UID'],
                'name': user['name'],
                'email': user['email'],
                'created_at': str(user['created_at']) if user['created_at'] else None
            },
            'cloud_accounts': formatted_accounts
        })
        
    except Exception as e:
        print(f"❌ Profile error: {e}")
        return jsonify({'success': False, 'message': str(e)}), 500


# ============================================================================
# ADD CLOUD ACCOUNT
# ============================================================================
@auth_bp.route('/cloud-accounts', methods=['POST'])
@token_required
def add_cloud_account():
    """Add cloud account with encrypted credentials."""
    try:
        user_id = g.current_user_id
        data = request.get_json()
        
        if not data:
            return jsonify({'success': False, 'message': 'No data provided'}), 400
        
        provider = data.get('provider', '').lower()
        if provider not in PROVIDERS:
            return jsonify({'success': False, 'message': 'Invalid provider. Use: aws, azure, or gcp'}), 400
        
        cpid = PROVIDERS[provider]
        
        # Check if already has this provider
        existing = fetch_one(
            "SELECT account_id FROM UserCloudAccount WHERE UID = %s AND CPID = %s",
            (user_id, cpid)
        )
        if existing:
            return jsonify({'success': False, 'message': f'You already have an {provider.upper()} account'}), 409
        
        # Create account
        result = execute_query(
            "INSERT INTO UserCloudAccount (UID, CPID, is_active, added_at) VALUES (%s, %s, TRUE, NOW())",
            (user_id, cpid)
        )
        
        if not result or result < 0:
            return jsonify({'success': False, 'message': 'Failed to create account'}), 500
        
        # Get new account ID
        account = fetch_one(
            "SELECT account_id FROM UserCloudAccount WHERE UID = %s AND CPID = %s",
            (user_id, cpid)
        )
        account_id = account['account_id']
        
        # Store encrypted credentials
        if provider == 'azure':
            tenant_id = data.get('tenant_id', '')
            client_id = data.get('client_id', '')
            client_secret = data.get('client_secret', '')
            subscription_id = data.get('subscription_id', '')
            
            if not all([tenant_id, client_id, client_secret, subscription_id]):
                return jsonify({'success': False, 'message': 'All Azure fields are required'}), 400
            
            execute_query("""
                INSERT INTO CloudCredentials 
                (account_id, azure_tenant_id, azure_client_id, azure_client_secret, azure_subscription_id)
                VALUES (%s, %s, %s, %s, %s)
            """, (
                account_id,
                encrypt_credential(tenant_id),
                encrypt_credential(client_id),
                encrypt_credential(client_secret),
                encrypt_credential(subscription_id)
            ))
            
        elif provider == 'aws':
            access_key = data.get('access_key', '')
            secret_key = data.get('secret_key', '')
            region = data.get('region', 'us-east-1')
            
            if not all([access_key, secret_key]):
                return jsonify({'success': False, 'message': 'AWS Access Key and Secret Key are required'}), 400
            
            execute_query("""
                INSERT INTO CloudCredentials (account_id, aws_access_key, aws_secret_key, aws_region)
                VALUES (%s, %s, %s, %s)
            """, (
                account_id,
                encrypt_credential(access_key),
                encrypt_credential(secret_key),
                region
            ))
            
        elif provider == 'gcp':
            project_id = data.get('project_id', '')
            service_account = data.get('service_account_json', '')
            
            if not all([project_id, service_account]):
                return jsonify({'success': False, 'message': 'GCP Project ID and Service Account JSON are required'}), 400
            
            execute_query("""
                INSERT INTO CloudCredentials (account_id, gcp_project_id, gcp_service_account_json)
                VALUES (%s, %s, %s)
            """, (
                account_id,
                encrypt_credential(project_id),
                encrypt_credential(service_account)
            ))
        
        print(f"✅ Cloud account added: {provider.upper()} for user {user_id}")
        
        return jsonify({
            'success': True,
            'message': f'{provider.upper()} account connected successfully!',
            'account_id': account_id
        }), 201
        
    except Exception as e:
        print(f"❌ Add cloud account error: {e}")
        return jsonify({'success': False, 'message': str(e)}), 500


# ============================================================================
# LIST CLOUD ACCOUNTS
# ============================================================================
@auth_bp.route('/cloud-accounts', methods=['GET'])
@token_required
def list_cloud_accounts():
    """Get all cloud accounts for current user."""
    try:
        user_id = g.current_user_id
        
        accounts = fetch_all("""
            SELECT 
                uca.account_id,
                cp.name as provider,
                uca.is_active,
                uca.added_at,
                cc.is_valid,
                cc.last_verified,
                cc.last_error,
                (SELECT COUNT(*) FROM Resources r WHERE r.account_id = uca.account_id) as resource_count
            FROM UserCloudAccount uca
            JOIN CloudProvider cp ON uca.CPID = cp.CPID
            LEFT JOIN CloudCredentials cc ON uca.account_id = cc.account_id
            WHERE uca.UID = %s
            ORDER BY uca.added_at DESC
        """, (user_id,))
        
        formatted = []
        for acc in (accounts or []):
            formatted.append({
                'account_id': acc['account_id'],
                'provider': acc['provider'],
                'is_active': bool(acc['is_active']),
                'added_at': str(acc['added_at']) if acc['added_at'] else None,
                'credentials_valid': bool(acc['is_valid']) if acc['is_valid'] is not None else None,
                'last_verified': str(acc['last_verified']) if acc['last_verified'] else None,
                'last_error': acc['last_error'],
                'resource_count': acc['resource_count'] or 0
            })
        
        return jsonify({'success': True, 'accounts': formatted})
        
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500


# ============================================================================
# DELETE CLOUD ACCOUNT
# ============================================================================
@auth_bp.route('/cloud-accounts/<int:account_id>', methods=['DELETE'])
@token_required
def delete_cloud_account(account_id):
    """Delete a cloud account."""
    try:
        user_id = g.current_user_id
        
        # Verify ownership
        account = fetch_one(
            "SELECT account_id FROM UserCloudAccount WHERE account_id = %s AND UID = %s",
            (account_id, user_id)
        )
        if not account:
            return jsonify({'success': False, 'message': 'Account not found'}), 404
        
        # Delete credentials first
        execute_query("DELETE FROM CloudCredentials WHERE account_id = %s", (account_id,))
        # Delete account
        execute_query("DELETE FROM UserCloudAccount WHERE account_id = %s", (account_id,))
        
        return jsonify({'success': True, 'message': 'Account deleted successfully'})
        
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500


# ============================================================================
# GET USER RESOURCES WITH FILTERS
# ============================================================================
@auth_bp.route('/resources', methods=['POST'])
@token_required
def get_user_resources():
    """
    Get filtered resources for current user.
    
    Request JSON (all optional):
    {
        "resource_types": ["VM", "Storage", "Database"],
        "providers": ["Azure", "AWS", "GCP"],
        "usage_status": ["idle", "underused", "normal", "overused"],
        "cost_filters": ["above_budget", "high_daily", "low_cost"],
        "regions": ["eastus", "westus", ...],
        "status": ["running", "stopped", "deallocated"]
    }
    """
    try:
        user_id = g.current_user_id
        data = request.get_json() or {}
        
        # Get user's account IDs first
        user_accounts = fetch_all(
            "SELECT account_id FROM UserCloudAccount WHERE UID = %s",
            (user_id,)
        )
        
        if not user_accounts:
            return jsonify({'success': True, 'resources': [], 'summary': get_empty_summary()})
        
        account_ids = [a['account_id'] for a in user_accounts]
        
        # Build dynamic query
        base_query = """
            SELECT 
                r.resource_id,
                r.name,
                r.type,
                r.region,
                r.status,
                r.cost_per_hour,
                r.cost_per_hour * 730 as monthly_cost,
                r.cost_per_hour * 24 as daily_cost,
                cp.name as provider,
                uca.account_id,
                COALESCE(m.cpu_usage, 0) as cpu_usage,
                COALESCE(m.memory_usage, 0) as memory_usage,
                CASE 
                    WHEN COALESCE(m.cpu_usage, 0) < 5 AND COALESCE(m.memory_usage, 0) < 10 THEN 'idle'
                    WHEN COALESCE(m.cpu_usage, 0) < 20 AND COALESCE(m.memory_usage, 0) < 30 THEN 'underused'
                    WHEN COALESCE(m.cpu_usage, 0) > 80 OR COALESCE(m.memory_usage, 0) > 80 THEN 'overused'
                    ELSE 'normal'
                END as usage_status,
                rec.rec_id as recommendation_id,
                rec.type as recommendation_type,
                rec.text as recommendation_text,
                rec.potential_savings
            FROM Resources r
            JOIN UserCloudAccount uca ON r.account_id = uca.account_id
            JOIN CloudProvider cp ON r.CPID = cp.CPID
            LEFT JOIN (
                SELECT resource_id, cpu_usage, memory_usage,
                       ROW_NUMBER() OVER (PARTITION BY resource_id ORDER BY checked_at DESC) as rn
                FROM UsageMetrics
            ) m ON r.resource_id = m.resource_id AND m.rn = 1
            LEFT JOIN (
                SELECT resource_id, rec_id, type, text, potential_savings,
                       ROW_NUMBER() OVER (PARTITION BY resource_id ORDER BY created_at DESC) as rn
                FROM Recommendations WHERE status = 'pending'
            ) rec ON r.resource_id = rec.resource_id AND rec.rn = 1
            WHERE uca.UID = %s
        """
        
        params = [user_id]
        conditions = []
        
        # Filter by resource types
        resource_types = data.get('resource_types', [])
        if resource_types:
            placeholders = ', '.join(['%s'] * len(resource_types))
            conditions.append(f"r.type IN ({placeholders})")
            params.extend(resource_types)
        
        # Filter by providers
        providers = data.get('providers', [])
        if providers:
            placeholders = ', '.join(['%s'] * len(providers))
            conditions.append(f"cp.name IN ({placeholders})")
            params.extend(providers)
        
        # Filter by regions
        regions = data.get('regions', [])
        if regions:
            placeholders = ', '.join(['%s'] * len(regions))
            conditions.append(f"r.region IN ({placeholders})")
            params.extend(regions)
        
        # Filter by status
        statuses = data.get('status', [])
        if statuses:
            placeholders = ', '.join(['%s'] * len(statuses))
            conditions.append(f"r.status IN ({placeholders})")
            params.extend(statuses)
        
        # Add conditions to query
        if conditions:
            base_query += " AND " + " AND ".join(conditions)
        
        base_query += " ORDER BY r.cost_per_hour DESC"
        
        # Execute query
        resources = fetch_all(base_query, tuple(params))
        
        if not resources:
            return jsonify({'success': True, 'resources': [], 'summary': get_empty_summary()})
        
        # Post-process for usage_status and cost filters (can't do HAVING with calculated fields easily)
        usage_status_filter = data.get('usage_status', [])
        cost_filters = data.get('cost_filters', [])
        
        # Define thresholds
        DAILY_BUDGET = float(data.get('daily_budget', 10))  # Default $10/day
        MONTHLY_BUDGET = float(data.get('monthly_budget', 300))  # Default $300/month
        HIGH_DAILY_THRESHOLD = 5  # $5/day considered high
        LOW_COST_THRESHOLD = 1  # Less than $1/day is low cost
        
        filtered_resources = []
        for r in resources:
            # Apply usage status filter
            if usage_status_filter and r['usage_status'] not in usage_status_filter:
                continue
            
            # Apply cost filters
            daily_cost = float(r['daily_cost'] or 0)
            monthly_cost = float(r['monthly_cost'] or 0)
            
            if cost_filters:
                passes_cost_filter = False
                
                if 'above_budget' in cost_filters and monthly_cost > MONTHLY_BUDGET:
                    passes_cost_filter = True
                if 'high_daily' in cost_filters and daily_cost > HIGH_DAILY_THRESHOLD:
                    passes_cost_filter = True
                if 'low_cost' in cost_filters and daily_cost < LOW_COST_THRESHOLD:
                    passes_cost_filter = True
                if 'medium_cost' in cost_filters and LOW_COST_THRESHOLD <= daily_cost <= HIGH_DAILY_THRESHOLD:
                    passes_cost_filter = True
                if 'has_savings' in cost_filters and r['potential_savings'] and float(r['potential_savings']) > 0:
                    passes_cost_filter = True
                
                if not passes_cost_filter:
                    continue
            
            filtered_resources.append({
                'resource_id': r['resource_id'],
                'name': r['name'],
                'type': r['type'],
                'region': r['region'],
                'status': r['status'],
                'provider': r['provider'],
                'cost_per_hour': float(r['cost_per_hour'] or 0),
                'daily_cost': round(daily_cost, 2),
                'monthly_cost': round(monthly_cost, 2),
                'cpu_usage': round(float(r['cpu_usage'] or 0), 1),
                'memory_usage': round(float(r['memory_usage'] or 0), 1),
                'usage_status': r['usage_status'],
                'has_recommendation': r['recommendation_id'] is not None,
                'recommendation': {
                    'type': r['recommendation_type'],
                    'text': r['recommendation_text'],
                    'potential_savings': float(r['potential_savings'] or 0)
                } if r['recommendation_id'] else None
            })
        
        # Build summary
        summary = {
            'total_resources': len(filtered_resources),
            'total_monthly_cost': round(sum(r['monthly_cost'] for r in filtered_resources), 2),
            'total_daily_cost': round(sum(r['daily_cost'] for r in filtered_resources), 2),
            'by_type': {},
            'by_provider': {},
            'by_status': {},
            'by_usage': {},
            'potential_savings': round(sum(
                r['recommendation']['potential_savings'] 
                for r in filtered_resources 
                if r['recommendation']
            ), 2)
        }
        
        for r in filtered_resources:
            # By type
            summary['by_type'][r['type']] = summary['by_type'].get(r['type'], 0) + 1
            # By provider
            summary['by_provider'][r['provider']] = summary['by_provider'].get(r['provider'], 0) + 1
            # By status
            summary['by_status'][r['status']] = summary['by_status'].get(r['status'], 0) + 1
            # By usage
            summary['by_usage'][r['usage_status']] = summary['by_usage'].get(r['usage_status'], 0) + 1
        
        return jsonify({
            'success': True,
            'resources': filtered_resources,
            'summary': summary
        })
        
    except Exception as e:
        print(f"❌ Get resources error: {e}")
        return jsonify({'success': False, 'message': str(e)}), 500


def get_empty_summary():
    """Return empty summary structure."""
    return {
        'total_resources': 0,
        'total_monthly_cost': 0,
        'total_daily_cost': 0,
        'by_type': {},
        'by_provider': {},
        'by_status': {},
        'by_usage': {},
        'potential_savings': 0
    }


# ============================================================================
# GET FILTER OPTIONS (for populating checkboxes)
# ============================================================================
@auth_bp.route('/resources/filter-options', methods=['GET'])
@token_required
def get_filter_options():
    """Get available filter options based on user's actual resources."""
    try:
        user_id = g.current_user_id
        
        # Get distinct types
        types = fetch_all("""
            SELECT DISTINCT r.type 
            FROM Resources r
            JOIN UserCloudAccount uca ON r.account_id = uca.account_id
            WHERE uca.UID = %s
        """, (user_id,))
        
        # Get distinct providers
        providers = fetch_all("""
            SELECT DISTINCT cp.name as provider
            FROM UserCloudAccount uca
            JOIN CloudProvider cp ON uca.CPID = cp.CPID
            WHERE uca.UID = %s
        """, (user_id,))
        
        # Get distinct regions
        regions = fetch_all("""
            SELECT DISTINCT r.region
            FROM Resources r
            JOIN UserCloudAccount uca ON r.account_id = uca.account_id
            WHERE uca.UID = %s AND r.region IS NOT NULL
        """, (user_id,))
        
        # Get distinct statuses
        statuses = fetch_all("""
            SELECT DISTINCT r.status
            FROM Resources r
            JOIN UserCloudAccount uca ON r.account_id = uca.account_id
            WHERE uca.UID = %s AND r.status IS NOT NULL
        """, (user_id,))
        
        return jsonify({
            'success': True,
            'options': {
                'resource_types': [t['type'] for t in (types or [])],
                'providers': [p['provider'] for p in (providers or [])],
                'regions': [r['region'] for r in (regions or [])],
                'statuses': [s['status'] for s in (statuses or [])],
                'usage_status': ['idle', 'underused', 'normal', 'overused'],
                'cost_filters': [
                    {'id': 'above_budget', 'label': 'Above Monthly Budget'},
                    {'id': 'high_daily', 'label': 'High Daily Cost (>$5)'},
                    {'id': 'medium_cost', 'label': 'Medium Cost ($1-$5/day)'},
                    {'id': 'low_cost', 'label': 'Low Cost (<$1/day)'},
                    {'id': 'has_savings', 'label': 'Has Optimization Opportunity'}
                ]
            }
        })
        
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500
