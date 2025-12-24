"""
============================================================================
CLOUD SUBSCRIPTION EXPENSE OPTIMIZER (CSEO) - FLASK API SERVER
============================================================================

This module provides RESTful API endpoints for the CSEO frontend dashboard.
It serves data from the MySQL database and handles recommendation actions.

Usage:
    python app.py
    
    API will be available at: http://localhost:5000

Endpoints:
    GET  /api/summary                    - Dashboard summary stats
    GET  /api/resources                  - List all resources (with filters)
    GET  /api/resources/<id>             - Get single resource details
    GET  /api/recommendations            - List recommendations (with filters)
    POST /api/recommendations/<id>/apply - Apply a recommendation
    GET  /api/cost-trend                 - Cost history for charts
    GET  /api/alerts                     - List cost alerts
    GET  /api/users                      - List users with summaries

============================================================================
"""

from flask import Flask, jsonify, request, render_template
from flask_cors import CORS
from datetime import datetime, timedelta
from database import fetch_all, fetch_one, execute_query
from config import HOURS_PER_MONTH
from email_service import send_alert_email, send_test_email, EmailConfig


# ============================================================================
# FLASK APP SETUP
# ============================================================================

app = Flask(__name__)
CORS(app)  # Enable CORS for frontend requests


# ============================================================================
# ROOT ROUTE: GET / - API Welcome/Info
# ============================================================================

@app.route('/', methods=['GET'])
def index():
    """
    Root endpoint - Serve the dashboard UI.
    
    Returns:
        HTML: The main dashboard page
    """
    return render_template('index.html')


@app.route('/api', methods=['GET'])
def api_info():
    """
    API information and available endpoints.
    
    Returns:
        JSON: API info and list of endpoints
    """
    return jsonify({
        "service": "CSEO - Cloud Subscription Expense Optimizer",
        "version": "1.0.0",
        "status": "running",
        "documentation": {
            "endpoints": {
                "GET /api/summary": "Dashboard summary statistics",
                "GET /api/resources": "List all resources (supports ?provider=, ?status=, ?type=, ?sort=, ?order=)",
                "GET /api/resources/<id>": "Get single resource with usage and recommendations",
                "GET /api/recommendations": "List recommendations (supports ?status=, ?priority=, ?type=)",
                "POST /api/recommendations/<id>/apply": "Apply a recommendation",
                "GET /api/cost-trend": "Cost history for charts (supports ?account_id=, ?days=)",
                "GET /api/alerts": "List cost alerts (supports ?user_id=, ?status=)",
                "GET /api/users": "List users with account summaries",
                "GET /api/providers": "List cloud providers with stats",
                "GET /api/health": "Health check endpoint"
            }
        },
        "timestamp": datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    })


# ============================================================================
# ROUTE 1: GET /api/summary - Dashboard Summary
# ============================================================================

@app.route('/api/summary', methods=['GET'])
def get_summary():
    """
    Get dashboard summary statistics.
    
    Returns:
        JSON: {
            "total_cost": float,
            "active_resources": int,
            "pending_recommendations": int,
            "potential_savings": float
        }
    """
    try:
        print("📊 Fetching dashboard summary...")
        
        # Get total monthly cost from all resources
        cost_result = fetch_one("""
            SELECT ROUND(SUM(cost_per_hour * %s), 2) as total_cost
            FROM Resources
            WHERE status IN ('running', 'idle')
        """, (HOURS_PER_MONTH,))
        total_cost = float(cost_result['total_cost']) if cost_result and cost_result['total_cost'] else 0.0
        
        # Count active resources
        resource_result = fetch_one("""
            SELECT COUNT(*) as count
            FROM Resources
            WHERE status IN ('running', 'idle')
        """)
        active_resources = resource_result['count'] if resource_result else 0
        
        # Count pending recommendations and sum potential savings
        rec_result = fetch_one("""
            SELECT 
                COUNT(*) as count,
                ROUND(COALESCE(SUM(potential_savings), 0), 2) as savings
            FROM Recommendations
            WHERE status = 'pending'
        """)
        pending_recommendations = rec_result['count'] if rec_result else 0
        potential_savings = float(rec_result['savings']) if rec_result and rec_result['savings'] else 0.0
        
        summary = {
            "total_cost": total_cost,
            "active_resources": active_resources,
            "pending_recommendations": pending_recommendations,
            "potential_savings": potential_savings
        }
        
        print(f"   ✅ Summary: ${total_cost:,.2f} cost, {active_resources} resources, {pending_recommendations} recommendations")
        return jsonify(summary)
    
    except Exception as e:
        print(f"   ❌ Error fetching summary: {e}")
        return jsonify({"error": str(e)}), 500


# ============================================================================
# ROUTE 2: GET /api/resources - List Resources
# ============================================================================

@app.route('/api/resources', methods=['GET'])
def get_resources():
    """
    Get list of resources with optional filtering and sorting.
    
    Query Params:
        provider: Filter by cloud provider (AWS, Azure, GCP)
        status: Filter by status (running, idle, stopped, terminated)
        type: Filter by resource type (VM, Storage, Database, etc.)
        sort: Field to sort by (cost_per_hour, name, created_at)
        order: Sort order (asc, desc)
    
    Returns:
        JSON: Array of resource objects
    """
    try:
        print("📦 Fetching resources...")
        
        # Get query parameters
        provider = request.args.get('provider')
        status = request.args.get('status')
        resource_type = request.args.get('type')
        sort_by = request.args.get('sort', 'cost_per_hour')
        order = request.args.get('order', 'desc').upper()
        
        # Validate sort order
        if order not in ('ASC', 'DESC'):
            order = 'DESC'
        
        # Validate sort field (prevent SQL injection)
        valid_sort_fields = ['cost_per_hour', 'name', 'created_at', 'type', 'status']
        if sort_by not in valid_sort_fields:
            sort_by = 'cost_per_hour'
        
        # Build query with filters
        query = """
            SELECT 
                r.resource_id,
                r.name,
                r.type,
                r.region,
                r.status,
                r.cost_per_hour,
                ROUND(r.cost_per_hour * %s, 2) as monthly_cost,
                r.created_at,
                cp.name as provider,
                u.name as owner_name,
                u.email as owner_email
            FROM Resources r
            JOIN UserCloudAccount uca ON r.account_id = uca.account_id
            JOIN User u ON uca.UID = u.UID
            JOIN CloudProvider cp ON r.CPID = cp.CPID
            WHERE 1=1
        """
        params = [HOURS_PER_MONTH]
        
        # Add filters
        if provider:
            query += " AND cp.name = %s"
            params.append(provider)
        
        if status:
            query += " AND r.status = %s"
            params.append(status)
        
        if resource_type:
            query += " AND r.type = %s"
            params.append(resource_type)
        
        # Add sorting (using string formatting for column name - validated above)
        query += f" ORDER BY r.{sort_by} {order}"
        
        resources = fetch_all(query, tuple(params))
        
        # Convert datetime objects to strings for JSON serialization
        result = []
        for r in (resources or []):
            resource_dict = dict(r)
            if resource_dict.get('created_at'):
                resource_dict['created_at'] = resource_dict['created_at'].strftime('%Y-%m-%d %H:%M:%S')
            result.append(resource_dict)
        
        print(f"   ✅ Found {len(result)} resources")
        return jsonify(result)
    
    except Exception as e:
        print(f"   ❌ Error fetching resources: {e}")
        return jsonify({"error": str(e)}), 500


# ============================================================================
# ROUTE 3: GET /api/resources/<id> - Get Single Resource
# ============================================================================

@app.route('/api/resources/<int:resource_id>', methods=['GET'])
def get_resource(resource_id):
    """
    Get detailed information for a single resource.
    
    Includes:
        - Resource details
        - Latest usage metrics
        - Related recommendations
    
    Returns:
        JSON: Resource object with usage and recommendations
    """
    try:
        print(f"🔍 Fetching resource {resource_id}...")
        
        # Get resource details
        resource = fetch_one("""
            SELECT 
                r.resource_id,
                r.name,
                r.type,
                r.region,
                r.status,
                r.cost_per_hour,
                ROUND(r.cost_per_hour * %s, 2) as monthly_cost,
                r.created_at,
                cp.name as provider,
                cp.CPID as provider_id,
                u.name as owner_name,
                u.email as owner_email,
                u.UID as owner_id,
                uca.account_id
            FROM Resources r
            JOIN UserCloudAccount uca ON r.account_id = uca.account_id
            JOIN User u ON uca.UID = u.UID
            JOIN CloudProvider cp ON r.CPID = cp.CPID
            WHERE r.resource_id = %s
        """, (HOURS_PER_MONTH, resource_id))
        
        if not resource:
            print(f"   ❌ Resource {resource_id} not found")
            return jsonify({"error": "Resource not found"}), 404
        
        # Convert to dict and format datetime
        result = dict(resource)
        if result.get('created_at'):
            result['created_at'] = result['created_at'].strftime('%Y-%m-%d %H:%M:%S')
        
        # Get latest usage metrics
        usage = fetch_one("""
            SELECT 
                cpu_usage,
                memory_usage,
                network_in,
                network_out,
                last_active
            FROM UsageMetrics
            WHERE resource_id = %s
            ORDER BY recorded_at DESC
            LIMIT 1
        """, (resource_id,))
        
        if usage:
            usage_dict = dict(usage)
            if usage_dict.get('last_active'):
                usage_dict['last_active'] = usage_dict['last_active'].strftime('%Y-%m-%d %H:%M:%S')
            result['usage'] = usage_dict
        else:
            result['usage'] = None
        
        # Get recommendations for this resource
        recommendations = fetch_all("""
            SELECT 
                rec_id,
                type,
                text,
                potential_savings,
                priority,
                status,
                created_at
            FROM Recommendations
            WHERE resource_id = %s
            ORDER BY created_at DESC
        """, (resource_id,))
        
        rec_list = []
        for rec in (recommendations or []):
            rec_dict = dict(rec)
            if rec_dict.get('created_at'):
                rec_dict['created_at'] = rec_dict['created_at'].strftime('%Y-%m-%d %H:%M:%S')
            rec_list.append(rec_dict)
        result['recommendations'] = rec_list
        
        print(f"   ✅ Found resource: {result['name']}")
        return jsonify(result)
    
    except Exception as e:
        print(f"   ❌ Error fetching resource: {e}")
        return jsonify({"error": str(e)}), 500


# ============================================================================
# ROUTE 4: GET /api/recommendations - List Recommendations
# ============================================================================

@app.route('/api/recommendations', methods=['GET'])
def get_recommendations():
    """
    Get list of recommendations with optional filtering.
    
    Query Params:
        status: Filter by status (pending, applied, dismissed)
        priority: Filter by priority (critical, high, medium, low)
        type: Filter by type (stop, delete, downgrade)
    
    Returns:
        JSON: Array of recommendation objects ordered by potential_savings DESC
    """
    try:
        print("💡 Fetching recommendations...")
        
        # Get query parameters
        status = request.args.get('status')
        priority = request.args.get('priority')
        rec_type = request.args.get('type')
        
        # Build query with filters
        query = """
            SELECT 
                rec.rec_id,
                rec.resource_id,
                r.name as resource_name,
                r.type as resource_type,
                cp.name as provider,
                rec.type,
                rec.text,
                rec.potential_savings,
                rec.priority,
                rec.status,
                rec.created_at
            FROM Recommendations rec
            JOIN Resources r ON rec.resource_id = r.resource_id
            JOIN UserCloudAccount uca ON r.account_id = uca.account_id
            JOIN CloudProvider cp ON r.CPID = cp.CPID
            WHERE 1=1
        """
        params = []
        
        # Add filters
        if status:
            query += " AND rec.status = %s"
            params.append(status)
        
        if priority:
            query += " AND rec.priority = %s"
            params.append(priority)
        
        if rec_type:
            query += " AND rec.type = %s"
            params.append(rec_type)
        
        # Order by potential savings
        query += " ORDER BY rec.potential_savings DESC"
        
        recommendations = fetch_all(query, tuple(params) if params else None)
        
        # Convert datetime objects to strings
        result = []
        for rec in (recommendations or []):
            rec_dict = dict(rec)
            if rec_dict.get('created_at'):
                rec_dict['created_at'] = rec_dict['created_at'].strftime('%Y-%m-%d %H:%M:%S')
            result.append(rec_dict)
        
        print(f"   ✅ Found {len(result)} recommendations")
        return jsonify(result)
    
    except Exception as e:
        print(f"   ❌ Error fetching recommendations: {e}")
        return jsonify({"error": str(e)}), 500


# ============================================================================
# ROUTE 5: POST /api/recommendations/<id>/apply - Apply Recommendation
# ============================================================================

@app.route('/api/recommendations/<int:rec_id>/apply', methods=['POST'])
def apply_recommendation(rec_id):
    """
    Apply a recommendation (stop, delete, or downgrade a resource).
    
    Actions:
        - 'stop': Set resource status to 'stopped'
        - 'delete': Set resource status to 'terminated'
        - 'downgrade': Keep running, log the action
    
    Also:
        - Inserts record into OptimizationHistory
        - Updates recommendation status to 'applied'
    
    Returns:
        JSON: {"success": true, "message": "...", "savings": float}
    """
    try:
        print(f"🔧 Applying recommendation {rec_id}...")
        
        # Get the recommendation
        rec = fetch_one("""
            SELECT 
                rec.rec_id,
                rec.resource_id,
                rec.type,
                rec.potential_savings,
                rec.status,
                r.name as resource_name,
                r.account_id
            FROM Recommendations rec
            JOIN Resources r ON rec.resource_id = r.resource_id
            WHERE rec.rec_id = %s
        """, (rec_id,))
        
        if not rec:
            print(f"   ❌ Recommendation {rec_id} not found")
            return jsonify({"error": "Recommendation not found"}), 404
        
        if rec['status'] != 'pending':
            print(f"   ❌ Recommendation {rec_id} already {rec['status']}")
            return jsonify({"error": f"Recommendation already {rec['status']}"}), 400
        
        resource_id = rec['resource_id']
        rec_type = rec['type']
        savings = float(rec['potential_savings'])
        resource_name = rec['resource_name']
        account_id = rec['account_id']
        
        # Determine new status based on recommendation type
        if rec_type == 'stop':
            new_status = 'stopped'
            action_desc = f"Stopped resource '{resource_name}'"
        elif rec_type == 'delete':
            new_status = 'terminated'
            action_desc = f"Terminated resource '{resource_name}'"
        elif rec_type == 'downgrade':
            new_status = 'running'  # Keep running, just log the downgrade
            action_desc = f"Downsized resource '{resource_name}'"
        else:
            new_status = 'stopped'
            action_desc = f"Applied recommendation for '{resource_name}'"
        
        # Update resource status
        execute_query("""
            UPDATE Resources
            SET status = %s
            WHERE resource_id = %s
        """, (new_status, resource_id))
        
        # Insert into OptimizationHistory
        execute_query("""
            INSERT INTO OptimizationHistory 
            (account_id, action, description, savings, applied_at)
            VALUES (%s, %s, %s, %s, NOW())
        """, (account_id, rec_type, action_desc, savings))
        
        # Update recommendation status
        execute_query("""
            UPDATE Recommendations
            SET status = 'applied'
            WHERE rec_id = %s
        """, (rec_id,))
        
        message = f"Successfully applied '{rec_type}' recommendation for {resource_name}"
        print(f"   ✅ {message}")
        
        return jsonify({
            "success": True,
            "message": message,
            "savings": savings,
            "new_status": new_status
        })
    
    except Exception as e:
        print(f"   ❌ Error applying recommendation: {e}")
        return jsonify({"error": str(e)}), 500


# ============================================================================
# ROUTE 6: GET /api/cost-trend - Cost History for Charts
# ============================================================================

@app.route('/api/cost-trend', methods=['GET'])
def get_cost_trend():
    """
    Get cost history formatted for Chart.js.
    
    Query Params:
        account_id: Filter by account (optional, returns all if not specified)
        days: Number of days to fetch (default: 30)
    
    Returns:
        JSON: {
            "labels": ["Dec 1", "Dec 2", ...],
            "datasets": [
                {"label": "Total", "data": [100, 105, ...]},
                {"label": "VM", "data": [60, 65, ...]},
                {"label": "Storage", "data": [20, 22, ...]},
                {"label": "Database", "data": [20, 18, ...]}
            ]
        }
    """
    try:
        print("📈 Fetching cost trend data...")
        
        # Get query parameters
        account_id = request.args.get('account_id', type=int)
        days = request.args.get('days', default=30, type=int)
        
        # Build query
        if account_id:
            query = """
                SELECT 
                    date,
                    total_cost,
                    vm_cost,
                    storage_cost,
                    database_cost
                FROM CostHistory
                WHERE account_id = %s
                  AND date >= DATE_SUB(CURDATE(), INTERVAL %s DAY)
                ORDER BY date ASC
            """
            params = (account_id, days)
        else:
            # Aggregate across all accounts
            query = """
                SELECT 
                    date,
                    ROUND(SUM(total_cost), 2) as total_cost,
                    ROUND(SUM(vm_cost), 2) as vm_cost,
                    ROUND(SUM(storage_cost), 2) as storage_cost,
                    ROUND(SUM(database_cost), 2) as database_cost
                FROM CostHistory
                WHERE date >= DATE_SUB(CURDATE(), INTERVAL %s DAY)
                GROUP BY date
                ORDER BY date ASC
            """
            params = (days,)
        
        history = fetch_all(query, params)
        
        if not history:
            print("   ⚠️ No cost history found")
            return jsonify({
                "labels": [],
                "datasets": []
            })
        
        # Format for Chart.js - format date in Python to avoid SQL escaping issues
        def format_date_label(date_val):
            """Format date to 'Dec 24' style label."""
            if hasattr(date_val, 'strftime'):
                return date_val.strftime('%b %d')
            return str(date_val)
        
        labels = [format_date_label(row['date']) for row in history]
        
        datasets = [
            {
                "label": "Total",
                "data": [float(row['total_cost']) for row in history],
                "borderColor": "#3b82f6",
                "backgroundColor": "rgba(59, 130, 246, 0.1)"
            },
            {
                "label": "VM",
                "data": [float(row['vm_cost']) for row in history],
                "borderColor": "#10b981",
                "backgroundColor": "rgba(16, 185, 129, 0.1)"
            },
            {
                "label": "Storage",
                "data": [float(row['storage_cost']) for row in history],
                "borderColor": "#f59e0b",
                "backgroundColor": "rgba(245, 158, 11, 0.1)"
            },
            {
                "label": "Database",
                "data": [float(row['database_cost']) for row in history],
                "borderColor": "#ef4444",
                "backgroundColor": "rgba(239, 68, 68, 0.1)"
            }
        ]
        
        result = {
            "labels": labels,
            "datasets": datasets
        }
        
        print(f"   ✅ Returning {len(labels)} days of cost data")
        return jsonify(result)
    
    except Exception as e:
        print(f"   ❌ Error fetching cost trend: {e}")
        return jsonify({"error": str(e)}), 500


# ============================================================================
# ROUTE 7: GET /api/alerts - List Cost Alerts
# ============================================================================

@app.route('/api/alerts', methods=['GET'])
def get_alerts():
    """
    Get list of cost alerts.
    
    Query Params:
        user_id: Filter by user ID (optional)
    
    Returns:
        JSON: Array of alert objects ordered by created_at DESC
    """
    try:
        print("🚨 Fetching alerts...")
        
        # Get query parameters
        user_id = request.args.get('user_id', type=int)
        
        # Build query - using actual CostAlerts schema
        query = """
            SELECT 
                ca.alert_id,
                ca.account_id,
                ca.UID as user_id,
                u.name as user_name,
                u.email as user_email,
                cp.name as provider,
                ca.alert_type,
                ca.message,
                ca.threshold_amount,
                ca.current_amount,
                ca.created_at
            FROM CostAlerts ca
            JOIN User u ON ca.UID = u.UID
            JOIN UserCloudAccount uca ON ca.account_id = uca.account_id
            JOIN CloudProvider cp ON uca.CPID = cp.CPID
            WHERE 1=1
        """
        params = []
        
        # Add filters
        if user_id:
            query += " AND ca.UID = %s"
            params.append(user_id)
        
        # Order by most recent
        query += " ORDER BY ca.created_at DESC"
        
        alerts = fetch_all(query, tuple(params) if params else None)
        
        # Convert datetime objects
        result = []
        for alert in (alerts or []):
            alert_dict = dict(alert)
            if alert_dict.get('created_at'):
                alert_dict['created_at'] = alert_dict['created_at'].strftime('%Y-%m-%d %H:%M:%S')
            # Convert Decimal to float for JSON
            if alert_dict.get('threshold_amount'):
                alert_dict['threshold_amount'] = float(alert_dict['threshold_amount'])
            if alert_dict.get('current_amount'):
                alert_dict['current_amount'] = float(alert_dict['current_amount'])
            result.append(alert_dict)
        
        print(f"   ✅ Found {len(result)} alerts")
        return jsonify(result)
    
    except Exception as e:
        print(f"   ❌ Error fetching alerts: {e}")
        return jsonify({"error": str(e)}), 500


# ============================================================================
# ROUTE 8: GET /api/users - List Users with Summaries
# ============================================================================

@app.route('/api/users', methods=['GET'])
def get_users():
    """
    Get list of users with their cloud account summaries.
    
    Uses the v_user_summary view for aggregated data.
    
    Returns:
        JSON: Array of user objects with account summaries
    """
    try:
        print("👥 Fetching users...")
        
        # Try to use the view first
        users = fetch_all("""
            SELECT * FROM v_user_summary
            ORDER BY total_monthly_cost DESC
        """)
        
        if not users:
            # Fallback if view doesn't exist
            users = fetch_all("""
                SELECT 
                    u.UID as user_id,
                    u.name,
                    u.email,
                    COUNT(DISTINCT uca.account_id) as account_count,
                    COUNT(DISTINCT r.resource_id) as resource_count,
                    ROUND(SUM(r.cost_per_hour * %s), 2) as total_monthly_cost
                FROM User u
                LEFT JOIN UserCloudAccount uca ON u.UID = uca.UID
                LEFT JOIN Resources r ON uca.account_id = r.account_id
                GROUP BY u.UID, u.name, u.email
                ORDER BY total_monthly_cost DESC
            """, (HOURS_PER_MONTH,))
        
        result = []
        for user in (users or []):
            user_dict = dict(user)
            # Convert any Decimal types to float for JSON
            for key in user_dict:
                if hasattr(user_dict[key], '__float__'):
                    user_dict[key] = float(user_dict[key])
            result.append(user_dict)
        
        print(f"   ✅ Found {len(result)} users")
        return jsonify(result)
    
    except Exception as e:
        print(f"   ❌ Error fetching users: {e}")
        return jsonify({"error": str(e)}), 500


# ============================================================================
# BONUS: GET /api/providers - List Cloud Providers
# ============================================================================

@app.route('/api/providers', methods=['GET'])
def get_providers():
    """
    Get list of cloud providers with resource counts.
    
    Returns:
        JSON: Array of provider objects
    """
    try:
        print("☁️ Fetching providers...")
        
        providers = fetch_all("""
            SELECT 
                cp.CPID as provider_id,
                cp.name,
                COUNT(r.resource_id) as resource_count,
                ROUND(SUM(r.cost_per_hour * %s), 2) as total_monthly_cost
            FROM CloudProvider cp
            LEFT JOIN Resources r ON cp.CPID = r.CPID
            GROUP BY cp.CPID, cp.name
            ORDER BY total_monthly_cost DESC
        """, (HOURS_PER_MONTH,))
        
        result = []
        for provider in (providers or []):
            provider_dict = dict(provider)
            if provider_dict.get('total_monthly_cost'):
                provider_dict['total_monthly_cost'] = float(provider_dict['total_monthly_cost'])
            result.append(provider_dict)
        
        print(f"   ✅ Found {len(result)} providers")
        return jsonify(result)
    
    except Exception as e:
        print(f"   ❌ Error fetching providers: {e}")
        return jsonify({"error": str(e)}), 500


# ============================================================================
# EMAIL ROUTES
# ============================================================================

@app.route('/api/alerts/<int:alert_id>/send-email', methods=['POST'])
def send_alert_email_route(alert_id):
    """
    Send an email notification for a specific alert.
    
    Returns:
        JSON: {"success": true/false, "message": "..."}
    """
    try:
        print(f"📧 Sending email for alert {alert_id}...")
        
        # Get alert details
        alert = fetch_one("""
            SELECT 
                ca.alert_id,
                ca.account_id,
                ca.UID as user_id,
                u.name as user_name,
                u.email as user_email,
                cp.name as provider,
                ca.alert_type,
                ca.message,
                ca.threshold_amount,
                ca.current_amount,
                ca.created_at
            FROM CostAlerts ca
            JOIN User u ON ca.UID = u.UID
            JOIN UserCloudAccount uca ON ca.account_id = uca.account_id
            JOIN CloudProvider cp ON uca.CPID = cp.CPID
            WHERE ca.alert_id = %s
        """, (alert_id,))
        
        if not alert:
            return jsonify({"error": "Alert not found"}), 404
        
        # Convert to dict and format
        alert_data = dict(alert)
        if alert_data.get('threshold_amount'):
            alert_data['threshold_amount'] = float(alert_data['threshold_amount'])
        if alert_data.get('current_amount'):
            alert_data['current_amount'] = float(alert_data['current_amount'])
        
        # Send email
        result = send_alert_email(alert_data)
        
        if result.get('success'):
            print(f"   ✅ Email sent to {alert_data.get('user_email')}")
            return jsonify({
                "success": True,
                "message": f"Alert email sent to {alert_data.get('user_email')}",
                "simulated": result.get('simulated', False)
            })
        else:
            print(f"   ❌ Failed to send email: {result.get('message')}")
            return jsonify({
                "success": False,
                "message": result.get('message', 'Failed to send email')
            }), 500
    
    except Exception as e:
        print(f"   ❌ Error sending alert email: {e}")
        return jsonify({"error": str(e)}), 500


@app.route('/api/alerts/send-all', methods=['POST'])
def send_all_alert_emails():
    """
    Send email notifications for all recent alerts.
    
    Returns:
        JSON: {"success": true, "sent": count, "failed": count}
    """
    try:
        print("📧 Sending emails for all alerts...")
        
        # Get all alerts
        alerts = fetch_all("""
            SELECT 
                ca.alert_id,
                ca.account_id,
                ca.UID as user_id,
                u.name as user_name,
                u.email as user_email,
                cp.name as provider,
                ca.alert_type,
                ca.message,
                ca.threshold_amount,
                ca.current_amount,
                ca.created_at
            FROM CostAlerts ca
            JOIN User u ON ca.UID = u.UID
            JOIN UserCloudAccount uca ON ca.account_id = uca.account_id
            JOIN CloudProvider cp ON uca.CPID = cp.CPID
            ORDER BY ca.created_at DESC
        """)
        
        if not alerts:
            return jsonify({
                "success": True,
                "message": "No alerts to send",
                "sent": 0,
                "failed": 0
            })
        
        sent_count = 0
        failed_count = 0
        
        for alert in alerts:
            alert_data = dict(alert)
            if alert_data.get('threshold_amount'):
                alert_data['threshold_amount'] = float(alert_data['threshold_amount'])
            if alert_data.get('current_amount'):
                alert_data['current_amount'] = float(alert_data['current_amount'])
            
            result = send_alert_email(alert_data)
            if result.get('success'):
                sent_count += 1
            else:
                failed_count += 1
        
        print(f"   ✅ Sent: {sent_count}, Failed: {failed_count}")
        return jsonify({
            "success": True,
            "message": f"Processed {len(alerts)} alerts",
            "sent": sent_count,
            "failed": failed_count
        })
    
    except Exception as e:
        print(f"   ❌ Error sending alert emails: {e}")
        return jsonify({"error": str(e)}), 500


@app.route('/api/email/test', methods=['POST'])
def test_email_route():
    """
    Send a test email to verify configuration.
    
    Request body: {"email": "user@example.com"}
    
    Returns:
        JSON: {"success": true/false, "message": "..."}
    """
    try:
        data = request.get_json() or {}
        to_email = data.get('email')
        
        if not to_email:
            return jsonify({"error": "Email address required"}), 400
        
        print(f"📧 Sending test email to {to_email}...")
        result = send_test_email(to_email)
        
        return jsonify(result)
    
    except Exception as e:
        print(f"   ❌ Error sending test email: {e}")
        return jsonify({"error": str(e)}), 500


@app.route('/api/email/config', methods=['GET'])
def get_email_config():
    """
    Get email configuration status (without sensitive data).
    
    Returns:
        JSON: Email configuration status
    """
    return jsonify({
        "enabled": EmailConfig.EMAIL_ENABLED,
        "configured": EmailConfig.is_configured(),
        "smtp_host": EmailConfig.SMTP_HOST,
        "smtp_port": EmailConfig.SMTP_PORT,
        "from_email": EmailConfig.SMTP_FROM_EMAIL,
        "from_name": EmailConfig.SMTP_FROM_NAME
    })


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
        "service": "CSEO API"
    })


# ============================================================================
# MAIN: Start Flask server
# ============================================================================

if __name__ == '__main__':
    print("\n" + "=" * 60)
    print("   🚀 CSEO - Cloud Subscription Expense Optimizer")
    print("=" * 60)
    print("   🌐 Starting Flask API server...")
    print("   📍 Dashboard: http://localhost:5000")
    print("   📍 API Info:  http://localhost:5000/api")
    print("   📚 API Endpoints:")
    print("      GET  /api/summary")
    print("      GET  /api/resources")
    print("      GET  /api/resources/<id>")
    print("      GET  /api/recommendations")
    print("      POST /api/recommendations/<id>/apply")
    print("      GET  /api/cost-trend")
    print("      GET  /api/alerts")
    print("      GET  /api/users")
    print("      GET  /api/providers")
    print("      GET  /api/health")
    print("=" * 60)
    print("   Press Ctrl+C to stop the server")
    print("=" * 60 + "\n")
    
    app.run(debug=True, host='0.0.0.0', port=5000)
