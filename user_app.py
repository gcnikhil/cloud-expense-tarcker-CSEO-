"""
============================================================================
CSEO - USER BACKEND SERVER
============================================================================

This is the User Backend running on PORT 5001.
Provides user authentication, profile management, and cloud account APIs.

Run with: python user_app.py
============================================================================
"""

from flask import Flask, jsonify, request, render_template
from flask_cors import CORS
from datetime import datetime
from functools import wraps

from database import fetch_all, fetch_one, execute_query
from config import HOURS_PER_MONTH
from crypto_utils import (
    hash_password, 
    verify_password, 
    create_jwt_token, 
    verify_jwt_token,
    encrypt_credential,
    decrypt_credential
)


# ============================================================================
# FLASK APP SETUP
# ============================================================================

app = Flask(__name__)
CORS(app)  # Enable CORS for frontend requests

# Provider ID mapping
PROVIDERS = {'aws': 1, 'azure': 2, 'gcp': 3}


# ============================================================================
# TOKEN AUTHENTICATION DECORATOR
# ============================================================================

def token_required(f):
    """Decorator to require valid JWT token."""
    @wraps(f)
    def decorated(*args, **kwargs):
        token = None
        auth_header = request.headers.get('Authorization')
        
        if auth_header and auth_header.startswith('Bearer '):
            token = auth_header.split(' ')[1]
        
        if not token:
            return jsonify({'error': 'Token required'}), 401
        
        payload = verify_jwt_token(token)
        if not payload:
            return jsonify({'error': 'Invalid or expired token'}), 401
        
        # Add user info to request context
        request.user_id = payload.get('user_id')
        request.user_email = payload.get('email')
        
        return f(*args, **kwargs)
    return decorated


# ============================================================================
# ROOT ROUTE: GET / - User Portal
# ============================================================================

@app.route('/', methods=['GET'])
def portal():
    """
    User portal for login, registration, and cloud account management.
    
    Returns:
        HTML: The user portal page
    """
    return render_template('portal.html')


@app.route('/api', methods=['GET'])
def api_info():
    """
    API information and available endpoints.
    
    Returns:
        JSON: API info and list of endpoints
    """
    return jsonify({
        "service": "CSEO - User Backend",
        "version": "1.0.0",
        "status": "running",
        "port": 5001,
        "documentation": {
            "endpoints": {
                "POST /api/auth/register": "Register new user",
                "POST /api/auth/login": "User login",
                "GET /api/auth/profile": "Get user profile (requires auth)",
                "POST /api/auth/cloud-accounts": "Add cloud account (requires auth)",
                "GET /api/auth/cloud-accounts": "List cloud accounts (requires auth)",
                "DELETE /api/auth/cloud-accounts/<id>": "Delete cloud account (requires auth)",
                "POST /api/auth/resources": "Get user's filtered resources (requires auth)",
                "GET /api/auth/filter-options": "Get filter options (requires auth)",
                "GET /api/health": "Health check endpoint"
            }
        },
        "timestamp": datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    })


# ============================================================================
# REGISTER
# ============================================================================

@app.route('/api/auth/register', methods=['POST'])
def register():
    """Register a new user."""
    try:
        data = request.get_json()
        name = data.get('name')
        email = data.get('email')
        password = data.get('password')
        
        if not all([name, email, password]):
            return jsonify({'error': 'Name, email, and password required'}), 400
        
        # Check if email exists
        existing = fetch_one("SELECT UID FROM User WHERE email = %s", (email,))
        if existing:
            return jsonify({'error': 'Email already registered'}), 400
        
        # Hash password and create user
        password_hash = hash_password(password)
        
        execute_query("""
            INSERT INTO User (name, email, password, created_at)
            VALUES (%s, %s, %s, NOW())
        """, (name, email, password_hash))
        
        # Get the new user
        user = fetch_one("SELECT UID, name, email FROM User WHERE email = %s", (email,))
        
        # Create JWT token
        token = create_jwt_token(user['UID'], user['email'])
        
        return jsonify({
            'success': True,
            'message': 'Registration successful',
            'token': token,
            'user': {
                'id': user['UID'],
                'name': user['name'],
                'email': user['email']
            }
        })
    
    except Exception as e:
        print(f"Registration error: {e}")
        return jsonify({'error': str(e)}), 500


# ============================================================================
# LOGIN
# ============================================================================

@app.route('/api/auth/login', methods=['POST'])
def login():
    """Authenticate user and return JWT token."""
    try:
        data = request.get_json()
        email = data.get('email')
        password = data.get('password')
        
        if not all([email, password]):
            return jsonify({'error': 'Email and password required'}), 400
        
        # Get user with password
        user = fetch_one("""
            SELECT UID, name, email, password 
            FROM User WHERE email = %s
        """, (email,))
        
        if not user or not verify_password(password, user['password']):
            return jsonify({'error': 'Invalid email or password'}), 401
        
        # Create JWT token
        token = create_jwt_token(user['UID'], user['email'])
        
        return jsonify({
            'success': True,
            'token': token,
            'user': {
                'id': user['UID'],
                'name': user['name'],
                'email': user['email']
            }
        })
    
    except Exception as e:
        print(f"Login error: {e}")
        return jsonify({'error': str(e)}), 500


# ============================================================================
# GET PROFILE
# ============================================================================

@app.route('/api/auth/profile', methods=['GET'])
@token_required
def get_profile():
    """Get user profile with cloud accounts."""
    try:
        user = fetch_one("""
            SELECT UID, name, email, created_at 
            FROM User WHERE UID = %s
        """, (request.user_id,))
        
        if not user:
            return jsonify({'error': 'User not found'}), 404
        
        # Get cloud accounts
        accounts = fetch_all("""
            SELECT 
                uca.account_id,
                CONCAT(cp.name, ' Account #', uca.account_id) as account_name,
                cp.name as provider,
                uca.added_at as created_at
            FROM UserCloudAccount uca
            JOIN CloudProvider cp ON uca.CPID = cp.CPID
            WHERE uca.UID = %s
        """, (request.user_id,))
        
        account_list = []
        for acc in (accounts or []):
            acc_dict = dict(acc)
            if acc_dict.get('created_at'):
                acc_dict['created_at'] = acc_dict['created_at'].strftime('%Y-%m-%d %H:%M:%S')
            account_list.append(acc_dict)
        
        return jsonify({
            'user': {
                'id': user['UID'],
                'name': user['name'],
                'email': user['email'],
                'created_at': user['created_at'].strftime('%Y-%m-%d %H:%M:%S') if user.get('created_at') else None
            },
            'cloud_accounts': account_list
        })
    
    except Exception as e:
        print(f"Profile error: {e}")
        return jsonify({'error': str(e)}), 500


# ============================================================================
# ADD CLOUD ACCOUNT
# ============================================================================

@app.route('/api/auth/cloud-accounts', methods=['POST'])
@token_required
def add_cloud_account():
    """Add cloud account with encrypted credentials."""
    try:
        data = request.get_json()
        provider = data.get('provider', '').lower()
        
        # Account name is optional - generate if not provided
        account_name = data.get('account_name', f'{provider.upper()} Account')
        
        # Credentials can be nested or flat in the request
        credentials = data.get('credentials', {})
        
        # If credentials not nested, extract from flat structure
        if not credentials:
            if provider == 'aws':
                credentials = {
                    'access_key_id': data.get('access_key', ''),
                    'secret_access_key': data.get('secret_key', ''),
                    'region': data.get('region', 'us-east-1')
                }
            elif provider == 'azure':
                credentials = {
                    'subscription_id': data.get('subscription_id', ''),
                    'tenant_id': data.get('tenant_id', ''),
                    'client_id': data.get('client_id', ''),
                    'client_secret': data.get('client_secret', '')
                }
            elif provider == 'gcp':
                credentials = {
                    'project_id': data.get('project_id', ''),
                    'service_account_json': data.get('service_account_json', '')
                }
        
        if not provider:
            return jsonify({'error': 'Provider required'}), 400
        
        if provider not in PROVIDERS:
            return jsonify({'error': f'Invalid provider. Use: {list(PROVIDERS.keys())}'}), 400
        
        # Validate credentials based on provider (just check they're not empty)
        required_creds = {
            'aws': ['access_key_id', 'secret_access_key'],
            'azure': ['subscription_id', 'tenant_id', 'client_id', 'client_secret'],
            'gcp': ['project_id', 'service_account_json']
        }
        
        missing = [c for c in required_creds.get(provider, []) if not credentials.get(c)]
        if missing:
            return jsonify({'error': f'Missing credentials: {missing}'}), 400
        
        # Encrypt credentials
        encrypted_creds = {}
        for key, value in credentials.items():
            encrypted_creds[key] = encrypt_credential(value)
        
        # Store in database - use access_key to store encrypted JSON credentials
        import json
        execute_query("""
            INSERT INTO UserCloudAccount 
            (UID, CPID, access_key, added_at)
            VALUES (%s, %s, %s, NOW())
        """, (request.user_id, PROVIDERS[provider], json.dumps(encrypted_creds)))
        
        # Get the new account
        account = fetch_one("""
            SELECT uca.account_id, CONCAT(cp.name, ' Account #', uca.account_id) as account_name, 
                   uca.added_at as created_at
            FROM UserCloudAccount uca
            JOIN CloudProvider cp ON uca.CPID = cp.CPID
            WHERE uca.UID = %s AND uca.CPID = %s
            ORDER BY uca.added_at DESC LIMIT 1
        """, (request.user_id, PROVIDERS[provider]))
        
        return jsonify({
            'success': True,
            'message': f'{provider.upper()} account added successfully',
            'account': {
                'id': account['account_id'],
                'name': account['account_name'],
                'provider': provider.upper(),
                'created_at': account['created_at'].strftime('%Y-%m-%d %H:%M:%S')
            }
        })
    
    except Exception as e:
        print(f"Add account error: {e}")
        return jsonify({'error': str(e)}), 500


# ============================================================================
# LIST CLOUD ACCOUNTS
# ============================================================================

@app.route('/api/auth/cloud-accounts', methods=['GET'])
@token_required
def list_cloud_accounts():
    """Get all cloud accounts for current user."""
    try:
        print(f"DEBUG: Fetching accounts for user_id = {request.user_id}")
        accounts = fetch_all("""
            SELECT 
                uca.account_id,
                CONCAT(cp.name, ' Account #', uca.account_id) as account_name,
                cp.name as provider,
                uca.added_at as created_at,
                COUNT(r.resource_id) as resource_count,
                ROUND(COALESCE(SUM(r.cost_per_hour * %s), 0), 2) as monthly_cost
            FROM UserCloudAccount uca
            JOIN CloudProvider cp ON uca.CPID = cp.CPID
            LEFT JOIN Resources r ON uca.account_id = r.account_id
            WHERE uca.UID = %s
            GROUP BY uca.account_id, cp.name, uca.added_at
        """, (HOURS_PER_MONTH, request.user_id))
        
        print(f"DEBUG: Found accounts = {accounts}")
        
        result = []
        for acc in (accounts or []):
            acc_dict = dict(acc)
            if acc_dict.get('created_at'):
                acc_dict['added_at'] = acc_dict['created_at'].strftime('%Y-%m-%d %H:%M:%S')
                del acc_dict['created_at']
            if acc_dict.get('monthly_cost'):
                acc_dict['monthly_cost'] = float(acc_dict['monthly_cost'])
            result.append(acc_dict)
        
        return jsonify({'success': True, 'accounts': result})
    
    except Exception as e:
        print(f"List accounts error: {e}")
        return jsonify({'error': str(e)}), 500


# ============================================================================
# DELETE CLOUD ACCOUNT
# ============================================================================

@app.route('/api/auth/cloud-accounts/<int:account_id>', methods=['DELETE'])
@token_required
def delete_cloud_account(account_id):
    """Delete a cloud account."""
    try:
        # Verify ownership
        account = fetch_one("""
            SELECT account_id FROM UserCloudAccount
            WHERE account_id = %s AND UID = %s
        """, (account_id, request.user_id))
        
        if not account:
            return jsonify({'error': 'Account not found'}), 404
        
        # Delete (cascade will handle related records)
        execute_query("DELETE FROM UserCloudAccount WHERE account_id = %s", (account_id,))
        
        return jsonify({
            'success': True,
            'message': 'Cloud account deleted'
        })
    
    except Exception as e:
        print(f"Delete account error: {e}")
        return jsonify({'error': str(e)}), 500


# ============================================================================
# GET USER RESOURCES WITH FILTERS
# ============================================================================

@app.route('/api/auth/resources', methods=['POST'])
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
        data = request.get_json() or {}
        
        # Extract filters
        resource_types = data.get('resource_types', [])
        providers = data.get('providers', [])
        usage_status = data.get('usage_status', [])
        cost_filters = data.get('cost_filters', [])
        regions = data.get('regions', [])
        status_filter = data.get('status', [])
        
        # Build base query
        query = """
            SELECT 
                r.resource_id,
                r.name,
                r.type,
                r.region,
                r.status,
                r.cost_per_hour,
                ROUND(r.cost_per_hour * %s, 2) as monthly_cost,
                ROUND(r.cost_per_hour * 24, 2) as daily_cost,
                r.created_at,
                cp.name as provider,
                CONCAT(cp.name, ' Account #', uca.account_id) as account_name,
                um.cpu_usage,
                um.memory_usage,
                um.last_active
            FROM Resources r
            JOIN UserCloudAccount uca ON r.account_id = uca.account_id
            JOIN CloudProvider cp ON r.CPID = cp.CPID
            LEFT JOIN (
                SELECT resource_id, cpu_usage, memory_usage, last_active,
                       ROW_NUMBER() OVER (PARTITION BY resource_id ORDER BY checked_at DESC) as rn
                FROM UsageMetrics
            ) um ON r.resource_id = um.resource_id AND um.rn = 1
            WHERE uca.UID = %s
        """
        params = [HOURS_PER_MONTH, request.user_id]
        
        # Apply filters
        if resource_types:
            placeholders = ','.join(['%s'] * len(resource_types))
            query += f" AND r.type IN ({placeholders})"
            params.extend(resource_types)
        
        if providers:
            placeholders = ','.join(['%s'] * len(providers))
            query += f" AND cp.name IN ({placeholders})"
            params.extend(providers)
        
        if regions:
            placeholders = ','.join(['%s'] * len(regions))
            query += f" AND r.region IN ({placeholders})"
            params.extend(regions)
        
        if status_filter:
            placeholders = ','.join(['%s'] * len(status_filter))
            query += f" AND r.status IN ({placeholders})"
            params.extend(status_filter)
        
        query += " ORDER BY r.cost_per_hour DESC"
        
        resources = fetch_all(query, tuple(params))
        
        if not resources:
            return jsonify({
                'success': True,
                'resources': [],
                'summary': get_empty_summary()
            })
        
        # Process resources and apply usage/cost filters
        result = []
        for r in resources:
            resource = dict(r)
            
            # Calculate usage status
            cpu = resource.get('cpu_usage') or 0
            if cpu < 10:
                resource['usage_status'] = 'idle'
            elif cpu < 30:
                resource['usage_status'] = 'underused'
            elif cpu < 80:
                resource['usage_status'] = 'normal'
            else:
                resource['usage_status'] = 'overused'
            
            # Apply usage filter
            if usage_status and resource['usage_status'] not in usage_status:
                continue
            
            # Apply cost filters
            daily_cost = float(resource.get('daily_cost') or 0)
            monthly_cost = float(resource.get('monthly_cost') or 0)
            
            if cost_filters:
                include = False
                if 'above_budget' in cost_filters and monthly_cost > 100:
                    include = True
                if 'high_daily' in cost_filters and daily_cost > 5:
                    include = True
                if 'low_cost' in cost_filters and monthly_cost < 50:
                    include = True
                if not include:
                    continue
            
            # Format datetime
            if resource.get('created_at'):
                resource['created_at'] = resource['created_at'].strftime('%Y-%m-%d %H:%M:%S')
            if resource.get('last_active'):
                resource['last_active'] = resource['last_active'].strftime('%Y-%m-%d %H:%M:%S')
            
            # Convert decimals
            for key in ['cost_per_hour', 'monthly_cost', 'daily_cost', 'cpu_usage', 'memory_usage']:
                if resource.get(key) is not None:
                    resource[key] = float(resource[key])
            
            result.append(resource)
        
        # Calculate summary
        summary = {
            'total_resources': len(result),
            'total_monthly_cost': round(sum(r.get('monthly_cost', 0) for r in result), 2),
            'by_type': {},
            'by_provider': {},
            'by_status': {}
        }
        
        for r in result:
            rtype = r.get('type', 'Unknown')
            provider = r.get('provider', 'Unknown')
            status = r.get('status', 'Unknown')
            cost = r.get('monthly_cost', 0)
            
            if rtype not in summary['by_type']:
                summary['by_type'][rtype] = {'count': 0, 'cost': 0}
            summary['by_type'][rtype]['count'] += 1
            summary['by_type'][rtype]['cost'] += cost
            
            if provider not in summary['by_provider']:
                summary['by_provider'][provider] = {'count': 0, 'cost': 0}
            summary['by_provider'][provider]['count'] += 1
            summary['by_provider'][provider]['cost'] += cost
            
            if status not in summary['by_status']:
                summary['by_status'][status] = {'count': 0, 'cost': 0}
            summary['by_status'][status]['count'] += 1
            summary['by_status'][status]['cost'] += cost
        
        return jsonify({
            'success': True,
            'resources': result,
            'summary': summary
        })
    
    except Exception as e:
        print(f"Get resources error: {e}")
        return jsonify({'error': str(e)}), 500


def get_empty_summary():
    """Return empty summary structure."""
    return {
        'total_resources': 0,
        'total_monthly_cost': 0,
        'by_type': {},
        'by_provider': {},
        'by_status': {}
    }


# ============================================================================
# DASHBOARD API
# ============================================================================

@app.route('/api/auth/dashboard', methods=['GET'])
@token_required
def get_dashboard_data():
    """Get dashboard data with charts and spending analytics."""
    try:
        user_id = request.user_id
        
        # Get total resources and costs
        summary = fetch_one("""
            SELECT 
                COUNT(DISTINCT r.resource_id) as total_resources,
                COALESCE(SUM(r.cost_per_hour * 24), 0) as total_daily_cost,
                COALESCE(SUM(r.cost_per_hour * 24 * 30), 0) as total_monthly_cost
            FROM Resources r
            JOIN UserCloudAccount uca ON r.account_id = uca.account_id
            WHERE uca.UID = %s
        """, (user_id,))
        
        # Get potential savings
        savings = fetch_one("""
            SELECT COALESCE(SUM(rec.potential_savings), 0) as total_savings
            FROM Recommendations rec
            JOIN Resources r ON rec.resource_id = r.resource_id
            JOIN UserCloudAccount uca ON r.account_id = uca.account_id
            WHERE uca.UID = %s AND rec.status = 'pending'
        """, (user_id,))
        
        # Get cost by provider
        by_provider = fetch_all("""
            SELECT 
                cp.name as provider,
                COALESCE(SUM(r.cost_per_hour * 24 * 30), 0) as monthly_cost
            FROM Resources r
            JOIN UserCloudAccount uca ON r.account_id = uca.account_id
            JOIN CloudProvider cp ON r.CPID = cp.CPID
            WHERE uca.UID = %s
            GROUP BY cp.name
        """, (user_id,))
        
        # Get cost by resource type
        by_type = fetch_all("""
            SELECT 
                r.type,
                COALESCE(SUM(r.cost_per_hour * 24 * 30), 0) as monthly_cost,
                COUNT(*) as count
            FROM Resources r
            JOIN UserCloudAccount uca ON r.account_id = uca.account_id
            WHERE uca.UID = %s
            GROUP BY r.type
            ORDER BY monthly_cost DESC
        """, (user_id,))
        
        # Get usage distribution
        usage_dist = fetch_all("""
            SELECT 
                CASE 
                    WHEN um.cpu_usage < 5 THEN 'Idle'
                    WHEN um.cpu_usage < 20 THEN 'Underused'
                    WHEN um.cpu_usage <= 80 THEN 'Normal'
                    ELSE 'Overused'
                END as usage_status,
                COUNT(*) as count
            FROM Resources r
            JOIN UserCloudAccount uca ON r.account_id = uca.account_id
            LEFT JOIN UsageMetrics um ON r.resource_id = um.resource_id
            WHERE uca.UID = %s
            GROUP BY usage_status
        """, (user_id,))
        
        # Get cost history (last 30 days)
        cost_history = fetch_all("""
            SELECT 
                ch.date,
                SUM(ch.total_cost) as total_cost
            FROM CostHistory ch
            JOIN UserCloudAccount uca ON ch.account_id = uca.account_id
            WHERE uca.UID = %s
            GROUP BY ch.date
            ORDER BY ch.date ASC
            LIMIT 30
        """, (user_id,))
        
        # If no cost history, generate from current costs
        if not cost_history:
            from datetime import date, timedelta
            today = date.today()
            daily_cost = float(summary['total_daily_cost'] or 0) if summary else 0
            cost_history = [
                {'date': (today - timedelta(days=29-i)), 'total_cost': daily_cost * (0.8 + 0.4 * (i/30))}
                for i in range(30)
            ]
        
        # Get top 5 expensive resources
        top_resources = fetch_all("""
            SELECT 
                r.resource_id,
                r.name,
                r.type,
                r.region,
                r.status,
                cp.name as provider,
                (r.cost_per_hour * 24) as daily_cost,
                (r.cost_per_hour * 24 * 30) as monthly_cost
            FROM Resources r
            JOIN UserCloudAccount uca ON r.account_id = uca.account_id
            JOIN CloudProvider cp ON r.CPID = cp.CPID
            WHERE uca.UID = %s
            ORDER BY r.cost_per_hour DESC
            LIMIT 5
        """, (user_id,))
        
        return jsonify({
            'success': True,
            'summary': {
                'total_resources': int(summary['total_resources'] or 0) if summary else 0,
                'total_daily_cost': float(summary['total_daily_cost'] or 0) if summary else 0,
                'total_monthly_cost': float(summary['total_monthly_cost'] or 0) if summary else 0,
                'total_savings': float(savings['total_savings'] or 0) if savings else 0
            },
            'by_provider': [
                {'provider': p['provider'], 'cost': float(p['monthly_cost'] or 0)}
                for p in (by_provider or [])
            ],
            'by_type': [
                {'type': t['type'], 'cost': float(t['monthly_cost'] or 0), 'count': t['count']}
                for t in (by_type or [])
            ],
            'usage_distribution': [
                {'status': u['usage_status'] or 'Unknown', 'count': u['count']}
                for u in (usage_dist or [])
            ],
            'cost_history': [
                {
                    'date': c['date'].strftime('%Y-%m-%d') if hasattr(c['date'], 'strftime') else str(c['date']),
                    'cost': float(c['total_cost'] or 0)
                }
                for c in (cost_history or [])
            ],
            'top_resources': [
                {
                    'id': r['resource_id'],
                    'name': r['name'],
                    'type': r['type'],
                    'region': r['region'],
                    'status': r['status'],
                    'provider': r['provider'],
                    'daily_cost': float(r['daily_cost'] or 0),
                    'monthly_cost': float(r['monthly_cost'] or 0)
                }
                for r in (top_resources or [])
            ]
        })
    
    except Exception as e:
        print(f"Dashboard error: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'message': str(e)}), 500


# ============================================================================
# RECOMMENDATIONS API
# ============================================================================

@app.route('/api/auth/recommendations', methods=['GET'])
@token_required
def get_recommendations():
    """Get all recommendations for the user's resources with detailed info."""
    try:
        # Get all recommendations with resource details
        recommendations = fetch_all("""
            SELECT 
                rec.rec_id,
                rec.type as rec_type,
                rec.text as recommendation,
                rec.potential_savings,
                rec.priority,
                rec.status as rec_status,
                rec.created_at as rec_created_at,
                r.resource_id,
                r.name as resource_name,
                r.type as resource_type,
                r.region,
                r.status as resource_status,
                r.cost_per_hour,
                (r.cost_per_hour * 24) as daily_cost,
                (r.cost_per_hour * 24 * 30) as monthly_cost,
                cp.name as provider,
                COALESCE(um.cpu_usage, 0) as cpu_usage,
                COALESCE(um.memory_usage, 0) as memory_usage,
                um.last_active
            FROM Recommendations rec
            JOIN Resources r ON rec.resource_id = r.resource_id
            JOIN UserCloudAccount uca ON r.account_id = uca.account_id
            JOIN CloudProvider cp ON r.CPID = cp.CPID
            LEFT JOIN UsageMetrics um ON r.resource_id = um.resource_id
            WHERE uca.UID = %s
            ORDER BY 
                CASE rec.priority 
                    WHEN 'critical' THEN 1 
                    WHEN 'high' THEN 2 
                    WHEN 'medium' THEN 3 
                    ELSE 4 
                END,
                rec.potential_savings DESC
        """, (request.user_id,))
        
        if not recommendations:
            recommendations = []
        
        # Calculate summary stats
        total_savings = sum(float(r['potential_savings'] or 0) for r in recommendations)
        by_priority = {}
        by_type = {}
        by_provider = {}
        
        for rec in recommendations:
            # By priority
            priority = rec['priority'] or 'low'
            by_priority[priority] = by_priority.get(priority, 0) + 1
            
            # By recommendation type
            rec_type = rec['rec_type'] or 'other'
            by_type[rec_type] = by_type.get(rec_type, 0) + 1
            
            # By provider
            provider = rec['provider']
            by_provider[provider] = by_provider.get(provider, 0) + 1
        
        # Get usage history for charts (last 7 days per resource that has recommendations)
        resource_ids = list(set([r['resource_id'] for r in recommendations]))
        usage_history = {}
        
        if resource_ids:
            for rid in resource_ids:
                history = fetch_all("""
                    SELECT 
                        cpu_usage,
                        memory_usage,
                        checked_at
                    FROM UsageMetrics 
                    WHERE resource_id = %s
                    ORDER BY checked_at DESC
                    LIMIT 7
                """, (rid,))
                if history:
                    usage_history[rid] = [
                        {
                            'cpu': float(h['cpu_usage'] or 0),
                            'memory': float(h['memory_usage'] or 0),
                            'timestamp': h['checked_at'].strftime('%Y-%m-%d %H:%M') if h['checked_at'] else None
                        }
                        for h in reversed(history)
                    ]
        
        # Format recommendations for response
        formatted_recs = []
        for rec in recommendations:
            cpu = float(rec['cpu_usage'] or 0)
            # Determine usage status
            if cpu < 5:
                usage_status = 'idle'
                usage_label = '🔴 Idle (<5% CPU)'
            elif cpu < 20:
                usage_status = 'underused'
                usage_label = '🟡 Underused (<20%)'
            elif cpu <= 80:
                usage_status = 'normal'
                usage_label = '🟢 Normal (20-80%)'
            else:
                usage_status = 'overused'
                usage_label = '🔥 Overused (>80%)'
            
            formatted_recs.append({
                'rec_id': rec['rec_id'],
                'rec_type': rec['rec_type'],
                'recommendation': rec['recommendation'],
                'potential_savings': float(rec['potential_savings'] or 0),
                'priority': rec['priority'],
                'rec_status': rec['rec_status'],
                'resource': {
                    'id': rec['resource_id'],
                    'name': rec['resource_name'],
                    'type': rec['resource_type'],
                    'region': rec['region'],
                    'status': rec['resource_status'],
                    'provider': rec['provider'],
                    'daily_cost': float(rec['daily_cost'] or 0),
                    'monthly_cost': float(rec['monthly_cost'] or 0),
                    'cpu_usage': cpu,
                    'memory_usage': float(rec['memory_usage'] or 0),
                    'usage_status': usage_status,
                    'usage_label': usage_label,
                    'last_active': rec['last_active'].strftime('%Y-%m-%d %H:%M') if rec['last_active'] else 'Never'
                },
                'usage_history': usage_history.get(rec['resource_id'], [])
            })
        
        return jsonify({
            'success': True,
            'recommendations': formatted_recs,
            'summary': {
                'total_recommendations': len(recommendations),
                'total_potential_savings': total_savings,
                'by_priority': by_priority,
                'by_type': by_type,
                'by_provider': by_provider
            }
        })
    
    except Exception as e:
        print(f"Recommendations error: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'message': str(e)}), 500


@app.route('/api/auth/recommendations/<int:rec_id>/action', methods=['POST'])
@token_required
def recommendation_action(rec_id):
    """Mark a recommendation as applied, dismissed, or pending."""
    try:
        data = request.get_json()
        action = data.get('action', 'pending')  # applied, dismissed, pending
        
        if action not in ['applied', 'dismissed', 'pending']:
            return jsonify({'success': False, 'message': 'Invalid action'}), 400
        
        # Verify the recommendation belongs to user's resources
        rec = fetch_one("""
            SELECT rec.rec_id
            FROM Recommendations rec
            JOIN Resources r ON rec.resource_id = r.resource_id
            JOIN UserCloudAccount uca ON r.account_id = uca.account_id
            WHERE rec.rec_id = %s AND uca.UID = %s
        """, (rec_id, request.user_id))
        
        if not rec:
            return jsonify({'success': False, 'message': 'Recommendation not found'}), 404
        
        # Update status
        execute_query("""
            UPDATE Recommendations SET status = %s WHERE rec_id = %s
        """, (action, rec_id))
        
        return jsonify({'success': True, 'message': f'Recommendation marked as {action}'})
    
    except Exception as e:
        print(f"Recommendation action error: {e}")
        return jsonify({'success': False, 'message': str(e)}), 500


@app.route('/api/auth/resource-usage/<int:resource_id>', methods=['GET'])
@token_required
def get_resource_usage(resource_id):
    """Get detailed usage history for a specific resource."""
    try:
        # Verify resource belongs to user
        resource = fetch_one("""
            SELECT r.*, cp.name as provider
            FROM Resources r
            JOIN UserCloudAccount uca ON r.account_id = uca.account_id
            JOIN CloudProvider cp ON r.CPID = cp.CPID
            WHERE r.resource_id = %s AND uca.UID = %s
        """, (resource_id, request.user_id))
        
        if not resource:
            return jsonify({'success': False, 'message': 'Resource not found'}), 404
        
        # Get usage history
        usage_history = fetch_all("""
            SELECT cpu_usage, memory_usage, checked_at
            FROM UsageMetrics
            WHERE resource_id = %s
            ORDER BY checked_at DESC
            LIMIT 30
        """, (resource_id,))
        
        # Get cost history if available
        cost_history = fetch_all("""
            SELECT date, total_cost, vm_cost, storage_cost, database_cost
            FROM CostHistory
            WHERE account_id = (SELECT account_id FROM Resources WHERE resource_id = %s)
            ORDER BY date DESC
            LIMIT 30
        """, (resource_id,))
        
        return jsonify({
            'success': True,
            'resource': {
                'id': resource['resource_id'],
                'name': resource['name'],
                'type': resource['type'],
                'region': resource['region'],
                'status': resource['status'],
                'provider': resource['provider'],
                'cost_per_hour': float(resource['cost_per_hour'] or 0)
            },
            'usage_history': [
                {
                    'cpu': float(u['cpu_usage'] or 0),
                    'memory': float(u['memory_usage'] or 0),
                    'timestamp': u['checked_at'].strftime('%Y-%m-%d %H:%M') if u['checked_at'] else None
                }
                for u in reversed(usage_history or [])
            ],
            'cost_history': [
                {
                    'date': c['date'].strftime('%Y-%m-%d') if c['date'] else None,
                    'total': float(c['total_cost'] or 0),
                    'vm': float(c['vm_cost'] or 0),
                    'storage': float(c['storage_cost'] or 0),
                    'database': float(c['database_cost'] or 0)
                }
                for c in reversed(cost_history or [])
            ]
        })
    
    except Exception as e:
        print(f"Resource usage error: {e}")
        return jsonify({'success': False, 'message': str(e)}), 500


# ============================================================================
# GET FILTER OPTIONS (for populating checkboxes)
# ============================================================================

@app.route('/api/auth/filter-options', methods=['GET'])
@token_required
def get_filter_options():
    """Get available filter options based on user's actual resources."""
    try:
        # Get unique values for each filter category
        types = fetch_all("""
            SELECT DISTINCT r.type
            FROM Resources r
            JOIN UserCloudAccount uca ON r.account_id = uca.account_id
            WHERE uca.UID = %s
        """, (request.user_id,))
        
        providers = fetch_all("""
            SELECT DISTINCT cp.name
            FROM Resources r
            JOIN UserCloudAccount uca ON r.account_id = uca.account_id
            JOIN CloudProvider cp ON r.CPID = cp.CPID
            WHERE uca.UID = %s
        """, (request.user_id,))
        
        regions = fetch_all("""
            SELECT DISTINCT r.region
            FROM Resources r
            JOIN UserCloudAccount uca ON r.account_id = uca.account_id
            WHERE uca.UID = %s
        """, (request.user_id,))
        
        statuses = fetch_all("""
            SELECT DISTINCT r.status
            FROM Resources r
            JOIN UserCloudAccount uca ON r.account_id = uca.account_id
            WHERE uca.UID = %s
        """, (request.user_id,))
        
        return jsonify({
            'resource_types': [t['type'] for t in (types or [])],
            'providers': [p['name'] for p in (providers or [])],
            'regions': [r['region'] for r in (regions or [])],
            'statuses': [s['status'] for s in (statuses or [])],
            'usage_status': ['idle', 'underused', 'normal', 'overused'],
            'cost_filters': ['above_budget', 'high_daily', 'low_cost']
        })
    
    except Exception as e:
        print(f"Filter options error: {e}")
        return jsonify({'error': str(e)}), 500


# ============================================================================
# ERROR HANDLERS
# ============================================================================

@app.errorhandler(404)
def not_found(error):
    """Handle 404 Not Found errors."""
    return jsonify({"error": "Not found"}), 404


@app.errorhandler(500)
def server_error(error):
    """Handle 500 Internal Server errors."""
    return jsonify({"error": "Server error"}), 500


@app.errorhandler(400)
def bad_request(error):
    """Handle 400 Bad Request errors."""
    return jsonify({"error": "Bad request"}), 400


# ============================================================================
# HEALTH CHECK
# ============================================================================

@app.route('/api/health', methods=['GET'])
def health_check():
    """
    Health check endpoint for monitoring.
    
    Returns:
        JSON: {"status": "healthy", "timestamp": "..."}
    """
    return jsonify({
        "status": "healthy",
        "timestamp": datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        "service": "CSEO User API",
        "port": 5001
    })


# ============================================================================
# MAIN: Start Flask server
# ============================================================================

if __name__ == '__main__':
    print("\n" + "=" * 60)
    print("   👤 CSEO - USER BACKEND")
    print("=" * 60)
    print("   🌐 Starting User Flask server on PORT 5001...")
    print("   📍 Portal:    http://localhost:5001")
    print("   📍 API Info:  http://localhost:5001/api")
    print("   📚 API Endpoints:")
    print("      POST /api/auth/register")
    print("      POST /api/auth/login")
    print("      GET  /api/auth/profile")
    print("      POST /api/auth/cloud-accounts")
    print("      GET  /api/auth/cloud-accounts")
    print("      DELETE /api/auth/cloud-accounts/<id>")
    print("      POST /api/auth/resources")
    print("      GET  /api/auth/filter-options")
    print("      GET  /api/health")
    print("=" * 60)
    print("   Press Ctrl+C to stop the server")
    print("=" * 60 + "\n")
    
    app.run(debug=True, host='0.0.0.0', port=5001)
