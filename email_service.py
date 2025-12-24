"""
============================================================================
CLOUD SUBSCRIPTION EXPENSE OPTIMIZER (CSEO) - EMAIL SERVICE
============================================================================

This module provides email notification capabilities for cost alerts.
Supports SMTP-based email sending with HTML templates.

Usage:
    from email_service import send_alert_email, send_test_email
    
    # Send a test email
    send_test_email("user@example.com")
    
    # Send an alert email
    send_alert_email(alert_data)

Configuration:
    Set environment variables in .env file:
    - SMTP_HOST
    - SMTP_PORT
    - SMTP_USER
    - SMTP_PASSWORD
    - SMTP_FROM_EMAIL
    - SMTP_FROM_NAME

============================================================================
"""

import smtplib
import os
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


# ============================================================================
# EMAIL CONFIGURATION
# ============================================================================

class EmailConfig:
    """Email server configuration from environment variables."""
    
    # SMTP Settings (defaults for Gmail - update for your provider)
    SMTP_HOST = os.getenv('SMTP_HOST', 'smtp.gmail.com')
    SMTP_PORT = int(os.getenv('SMTP_PORT', 587))
    SMTP_USER = os.getenv('SMTP_USER', '')
    SMTP_PASSWORD = os.getenv('SMTP_PASSWORD', '')
    SMTP_FROM_EMAIL = os.getenv('SMTP_FROM_EMAIL', 'cseo-alerts@example.com')
    SMTP_FROM_NAME = os.getenv('SMTP_FROM_NAME', 'CSEO Alert System')
    
    # Toggle email sending (disable for testing)
    EMAIL_ENABLED = os.getenv('EMAIL_ENABLED', 'false').lower() == 'true'
    
    @classmethod
    def is_configured(cls):
        """Check if email is properly configured."""
        return bool(cls.SMTP_USER and cls.SMTP_PASSWORD)


# ============================================================================
# EMAIL TEMPLATES
# ============================================================================

def get_alert_html_template(alert_data):
    """
    Generate HTML email template for cost alerts.
    
    Args:
        alert_data (dict): Alert information
    
    Returns:
        str: HTML email content
    """
    # Safely get amounts with default of 0
    current_amount = float(alert_data.get('current_amount') or 0)
    threshold_amount = float(alert_data.get('threshold_amount') or 0)
    
    # Determine alert severity color
    if threshold_amount > 0 and current_amount > threshold_amount * 1.5:
        severity_color = '#ef4444'  # Red - Critical
        severity_text = 'CRITICAL'
    elif threshold_amount > 0 and current_amount > threshold_amount * 1.2:
        severity_color = '#f59e0b'  # Orange - Warning
        severity_text = 'WARNING'
    else:
        severity_color = '#3b82f6'  # Blue - Info
        severity_text = 'NOTICE'
    
    # Calculate overage safely
    overage = max(0, current_amount - threshold_amount)
    overage_pct = ((current_amount / threshold_amount) - 1) * 100 if threshold_amount > 0 else 0
    
    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
    </head>
    <body style="margin: 0; padding: 0; font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background-color: #f3f4f6;">
        <table width="100%" cellpadding="0" cellspacing="0" style="max-width: 600px; margin: 0 auto; background-color: #ffffff;">
            <!-- Header -->
            <tr>
                <td style="background: linear-gradient(135deg, #1e293b 0%, #334155 100%); padding: 30px; text-align: center;">
                    <h1 style="color: #ffffff; margin: 0; font-size: 24px;">☁️ CSEO Alert</h1>
                    <p style="color: #94a3b8; margin: 10px 0 0 0; font-size: 14px;">Cloud Subscription Expense Optimizer</p>
                </td>
            </tr>
            
            <!-- Alert Badge -->
            <tr>
                <td style="padding: 30px 30px 0 30px; text-align: center;">
                    <span style="display: inline-block; background-color: {severity_color}; color: white; padding: 8px 20px; border-radius: 20px; font-weight: bold; font-size: 14px;">
                        🚨 {severity_text}: {alert_data.get('alert_type', 'Cost Alert').upper().replace('_', ' ')}
                    </span>
                </td>
            </tr>
            
            <!-- Main Content -->
            <tr>
                <td style="padding: 30px;">
                    <h2 style="color: #1e293b; margin: 0 0 20px 0; font-size: 20px;">
                        Hello {alert_data.get('user_name', 'User')},
                    </h2>
                    
                    <p style="color: #475569; line-height: 1.6; margin: 0 0 20px 0;">
                        {alert_data.get('message', 'A cost alert has been triggered for your cloud account.')}
                    </p>
                    
                    <!-- Alert Details Card -->
                    <table width="100%" cellpadding="0" cellspacing="0" style="background-color: #f8fafc; border-radius: 12px; overflow: hidden; margin-bottom: 20px;">
                        <tr>
                            <td style="padding: 20px;">
                                <table width="100%" cellpadding="0" cellspacing="0">
                                    <tr>
                                        <td style="padding: 10px 0; border-bottom: 1px solid #e2e8f0;">
                                            <span style="color: #64748b; font-size: 14px;">Provider</span><br>
                                            <strong style="color: #1e293b; font-size: 16px;">{alert_data.get('provider', 'N/A')}</strong>
                                        </td>
                                        <td style="padding: 10px 0; border-bottom: 1px solid #e2e8f0; text-align: right;">
                                            <span style="color: #64748b; font-size: 14px;">Account ID</span><br>
                                            <strong style="color: #1e293b; font-size: 16px;">#{alert_data.get('account_id', 'N/A')}</strong>
                                        </td>
                                    </tr>
                                    <tr>
                                        <td style="padding: 10px 0;">
                                            <span style="color: #64748b; font-size: 14px;">Threshold</span><br>
                                            <strong style="color: #1e293b; font-size: 18px;">${threshold_amount:,.2f}</strong>
                                        </td>
                                        <td style="padding: 10px 0; text-align: right;">
                                            <span style="color: #64748b; font-size: 14px;">Current Amount</span><br>
                                            <strong style="color: {severity_color}; font-size: 18px;">${current_amount:,.2f}</strong>
                                        </td>
                                    </tr>
                                </table>
                            </td>
                        </tr>
                    </table>
                    
                    <!-- Overage Info -->
                    <table width="100%" cellpadding="0" cellspacing="0" style="background-color: #fef2f2; border-left: 4px solid {severity_color}; border-radius: 0 8px 8px 0; margin-bottom: 20px;">
                        <tr>
                            <td style="padding: 15px 20px;">
                                <p style="margin: 0; color: #991b1b; font-size: 14px;">
                                    <strong>⚠️ Over budget by:</strong> 
                                    ${overage:,.2f}
                                    ({overage_pct:.1f}% over threshold)
                                </p>
                            </td>
                        </tr>
                    </table>
                    
                    <!-- CTA Button -->
                    <table width="100%" cellpadding="0" cellspacing="0">
                        <tr>
                            <td style="text-align: center; padding: 20px 0;">
                                <a href="http://localhost:5000" style="display: inline-block; background-color: #3b82f6; color: white; padding: 14px 32px; border-radius: 8px; text-decoration: none; font-weight: bold; font-size: 14px;">
                                    View Dashboard →
                                </a>
                            </td>
                        </tr>
                    </table>
                    
                    <!-- Recommendations -->
                    <p style="color: #475569; line-height: 1.6; margin: 20px 0;">
                        <strong>💡 Recommended Actions:</strong>
                    </p>
                    <ul style="color: #475569; line-height: 1.8; margin: 0; padding-left: 20px;">
                        <li>Review your active resources for optimization opportunities</li>
                        <li>Check for idle resources that can be stopped or terminated</li>
                        <li>Consider downsizing underutilized instances</li>
                        <li>Set up additional budget alerts for early warnings</li>
                    </ul>
                </td>
            </tr>
            
            <!-- Footer -->
            <tr>
                <td style="background-color: #f8fafc; padding: 20px 30px; text-align: center; border-top: 1px solid #e2e8f0;">
                    <p style="color: #64748b; font-size: 12px; margin: 0 0 10px 0;">
                        This alert was generated on {datetime.now().strftime('%B %d, %Y at %I:%M %p')}
                    </p>
                    <p style="color: #94a3b8; font-size: 11px; margin: 0;">
                        CSEO - Cloud Subscription Expense Optimizer<br>
                        DBMS Academic Project
                    </p>
                </td>
            </tr>
        </table>
    </body>
    </html>
    """
    
    return html


def get_alert_text_template(alert_data):
    """
    Generate plain text email template for cost alerts.
    
    Args:
        alert_data (dict): Alert information
    
    Returns:
        str: Plain text email content
    """
    # Safely get amounts with default of 0
    current_amount = float(alert_data.get('current_amount') or 0)
    threshold_amount = float(alert_data.get('threshold_amount') or 0)
    overage = max(0, current_amount - threshold_amount)
    
    text = f"""
CSEO - Cloud Subscription Expense Optimizer
============================================

🚨 COST ALERT: {alert_data.get('alert_type', 'Cost Alert').upper().replace('_', ' ')}

Hello {alert_data.get('user_name', 'User')},

{alert_data.get('message', 'A cost alert has been triggered for your cloud account.')}

ALERT DETAILS
-------------
Provider:       {alert_data.get('provider', 'N/A')}
Account ID:     #{alert_data.get('account_id', 'N/A')}
Threshold:      ${threshold_amount:,.2f}
Current Amount: ${current_amount:,.2f}
Over Budget:    ${overage:,.2f}

RECOMMENDED ACTIONS
-------------------
• Review your active resources for optimization opportunities
• Check for idle resources that can be stopped or terminated
• Consider downsizing underutilized instances
• Set up additional budget alerts for early warnings

View your dashboard: http://localhost:5000

---
This alert was generated on {datetime.now().strftime('%B %d, %Y at %I:%M %p')}
CSEO - Cloud Subscription Expense Optimizer
    """
    
    return text


# ============================================================================
# EMAIL SENDING FUNCTIONS
# ============================================================================

def send_email(to_email, subject, html_content, text_content=None):
    """
    Send an email using SMTP.
    
    Args:
        to_email (str): Recipient email address
        subject (str): Email subject
        html_content (str): HTML email body
        text_content (str): Plain text alternative (optional)
    
    Returns:
        dict: Result with success status and message
    """
    # Check if email is enabled
    if not EmailConfig.EMAIL_ENABLED:
        print(f"📧 [EMAIL DISABLED] Would send to: {to_email}")
        print(f"   Subject: {subject}")
        return {
            'success': True,
            'message': 'Email sending is disabled (EMAIL_ENABLED=false)',
            'simulated': True
        }
    
    # Check configuration
    if not EmailConfig.is_configured():
        print(f"⚠️  Email not configured. Set SMTP_USER and SMTP_PASSWORD in .env")
        return {
            'success': False,
            'message': 'Email not configured. Set SMTP credentials in .env file.'
        }
    
    try:
        # Create message
        msg = MIMEMultipart('alternative')
        msg['Subject'] = subject
        msg['From'] = f"{EmailConfig.SMTP_FROM_NAME} <{EmailConfig.SMTP_FROM_EMAIL}>"
        msg['To'] = to_email
        
        # Attach text and HTML parts
        if text_content:
            part1 = MIMEText(text_content, 'plain')
            msg.attach(part1)
        
        part2 = MIMEText(html_content, 'html')
        msg.attach(part2)
        
        # Connect and send
        print(f"📧 Connecting to {EmailConfig.SMTP_HOST}:{EmailConfig.SMTP_PORT}...")
        
        with smtplib.SMTP(EmailConfig.SMTP_HOST, EmailConfig.SMTP_PORT) as server:
            server.ehlo()
            server.starttls()
            server.ehlo()
            server.login(EmailConfig.SMTP_USER, EmailConfig.SMTP_PASSWORD)
            server.sendmail(EmailConfig.SMTP_FROM_EMAIL, to_email, msg.as_string())
        
        print(f"✅ Email sent successfully to {to_email}")
        return {
            'success': True,
            'message': f'Email sent to {to_email}'
        }
    
    except smtplib.SMTPAuthenticationError:
        print(f"❌ SMTP Authentication failed. Check your credentials.")
        return {
            'success': False,
            'message': 'SMTP authentication failed. Check credentials.'
        }
    except smtplib.SMTPException as e:
        print(f"❌ SMTP error: {e}")
        return {
            'success': False,
            'message': f'SMTP error: {str(e)}'
        }
    except Exception as e:
        print(f"❌ Error sending email: {e}")
        return {
            'success': False,
            'message': f'Error: {str(e)}'
        }


def send_alert_email(alert_data):
    """
    Send a cost alert email to the user.
    
    Args:
        alert_data (dict): Alert information including:
            - user_name
            - user_email
            - provider
            - account_id
            - alert_type
            - threshold_amount
            - current_amount
            - message
    
    Returns:
        dict: Result with success status
    """
    to_email = alert_data.get('user_email')
    
    if not to_email:
        return {
            'success': False,
            'message': 'No email address provided'
        }
    
    # Generate subject
    provider = alert_data.get('provider', 'Cloud')
    alert_type = alert_data.get('alert_type', 'cost_alert').replace('_', ' ').title()
    subject = f"🚨 CSEO Alert: {alert_type} - {provider} Account"
    
    # Generate content
    html_content = get_alert_html_template(alert_data)
    text_content = get_alert_text_template(alert_data)
    
    # Send email
    return send_email(to_email, subject, html_content, text_content)


def send_test_email(to_email):
    """
    Send a test email to verify configuration.
    
    Args:
        to_email (str): Recipient email address
    
    Returns:
        dict: Result with success status
    """
    test_alert = {
        'user_name': 'Test User',
        'user_email': to_email,
        'provider': 'AWS',
        'account_id': 1,
        'alert_type': 'threshold_exceeded',
        'threshold_amount': 100.00,
        'current_amount': 125.50,
        'message': 'This is a test alert to verify your email configuration is working correctly.'
    }
    
    print(f"\n📧 Sending test email to {to_email}...")
    return send_alert_email(test_alert)


# ============================================================================
# BATCH ALERT FUNCTIONS
# ============================================================================

def send_pending_alerts():
    """
    Send emails for all pending alerts that haven't been emailed yet.
    
    This function queries the database for unsent alerts and sends emails.
    
    Returns:
        dict: Summary of sent emails
    """
    from database import fetch_all, execute_query
    
    print("\n📧 Processing pending alerts...")
    
    # Get alerts that need to be emailed
    # Note: You may want to add an 'emailed' flag to CostAlerts table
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
        LIMIT 10
    """)
    
    if not alerts:
        print("   No pending alerts to send")
        return {'sent': 0, 'failed': 0}
    
    sent_count = 0
    failed_count = 0
    
    for alert in alerts:
        result = send_alert_email(alert)
        if result.get('success'):
            sent_count += 1
        else:
            failed_count += 1
    
    print(f"\n📊 Alert Email Summary:")
    print(f"   ✅ Sent: {sent_count}")
    print(f"   ❌ Failed: {failed_count}")
    
    return {'sent': sent_count, 'failed': failed_count}


# ============================================================================
# MAIN: Test email functionality
# ============================================================================

if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("   📧 CSEO Email Service Test")
    print("=" * 60)
    
    # Check configuration
    print("\n📋 Configuration Status:")
    print(f"   SMTP Host: {EmailConfig.SMTP_HOST}")
    print(f"   SMTP Port: {EmailConfig.SMTP_PORT}")
    print(f"   SMTP User: {'✅ Set' if EmailConfig.SMTP_USER else '❌ Not set'}")
    print(f"   SMTP Password: {'✅ Set' if EmailConfig.SMTP_PASSWORD else '❌ Not set'}")
    print(f"   Email Enabled: {'✅ Yes' if EmailConfig.EMAIL_ENABLED else '❌ No (simulation mode)'}")
    
    # Create sample alert
    sample_alert = {
        'user_name': 'John Doe',
        'user_email': 'john@example.com',
        'provider': 'AWS',
        'account_id': 1,
        'alert_type': 'threshold_exceeded',
        'threshold_amount': 500.00,
        'current_amount': 687.50,
        'message': 'Your AWS account daily spend has exceeded the configured threshold of $500.00. Current spend is $687.50.'
    }
    
    print("\n📧 Simulating alert email...")
    result = send_alert_email(sample_alert)
    print(f"   Result: {result}")
    
    print("\n" + "=" * 60)
    print("   To enable email sending:")
    print("   1. Set EMAIL_ENABLED=true in .env")
    print("   2. Configure SMTP credentials in .env")
    print("   3. For Gmail, use App Password (not regular password)")
    print("=" * 60 + "\n")
