# ☁️ CSEO - Cloud Subscription Expense Optimizer

A comprehensive database management system project designed to help organizations monitor, analyze, and optimize their cloud infrastructure costs across multiple cloud providers (AWS, Azure, GCP).

![Dashboard Preview](https://img.shields.io/badge/Status-Active-success) ![Python](https://img.shields.io/badge/Python-3.x-blue) ![MySQL](https://img.shields.io/badge/MySQL-8.0-orange) ![Flask](https://img.shields.io/badge/Flask-API-lightgrey)

---

## 🎯 Problem Statement

Organizations using cloud services often face challenges with:
- **Cost visibility** across multiple cloud providers
- **Identifying idle or underutilized resources** that waste money
- **Lack of proactive alerts** before budgets are exceeded
- **No centralized dashboard** to track spending trends

---

## 💡 Solution

CSEO provides a unified platform that:

1. **Collects** resource usage data from multiple cloud accounts
2. **Analyzes** utilization patterns to identify waste
3. **Recommends** cost-saving actions (stop, delete, downgrade resources)
4. **Alerts** users via email when spending exceeds thresholds
5. **Visualizes** cost trends through an interactive dashboard

---

## ✨ Key Features

| Feature | Description |
|---------|-------------|
| 🌐 **Multi-Cloud Support** | Track resources across AWS, Azure, and GCP |
| 📊 **Real-Time Dashboard** | Interactive charts and summary cards |
| 💡 **Smart Recommendations** | AI-generated cost-saving suggestions |
| 📧 **Email Alerts** | Threshold-based notifications via SMTP |
| 📦 **Resource Management** | Filter, view, and manage cloud resources |

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                         Frontend                            │
│            HTML5 / CSS3 / JavaScript / Chart.js             │
└─────────────────────────────────────────────────────────────┘
                              ▲
                              │ REST API
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                    Python Flask Backend                     │
│     Data Collection │ Analysis │ Recommendations │ Email    │
└─────────────────────────────────────────────────────────────┘
                              ▲
                              │ SQL Queries
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                     MySQL Database                          │
│   Users │ Providers │ Resources │ Metrics │ Alerts │ Views  │
└─────────────────────────────────────────────────────────────┘
```

---

## 📊 Database Schema

| Table | Description |
|-------|-------------|
| `User` | System users with email for alerts |
| `CloudProvider` | AWS, Azure, GCP provider details |
| `UserCloudAccount` | User's cloud accounts |
| `CloudResource` | VMs, Storage, Databases being tracked |
| `UsageMetrics` | CPU, memory, storage utilization data |
| `CostHistory` | Daily cost breakdown by resource type |
| `Recommendation` | Cost-saving suggestions |
| `CostAlerts` | Budget threshold notifications |
| `ActionHistory` | Audit log of actions taken |

---

## 🛠️ Technology Stack

| Layer | Technology |
|-------|------------|
| **Database** | MySQL 8.0 |
| **Backend** | Python 3.x, Flask |
| **Frontend** | HTML5, CSS3, JavaScript |
| **Charts** | Chart.js |
| **Email** | SMTP (Gmail) |

---

## 📁 Project Structure

```
CSEO/
├── 📄 phase1_database_setup.sql      # Core tables
├── 📄 phase2a_add_users.sql          # Sample users
├── 📄 phase2b_add_resources.sql      # Cloud resources
├── 📄 phase2c_add_usage_metrics.sql  # Utilization data
├── 📄 phase2d_add_recommendations.sql # Savings suggestions
├── 📄 phase2e_add_cost_history.sql   # Historical costs
├── 📄 phase2f_add_alerts.sql         # Cost alerts
├── 📄 phase2g_create_views.sql       # Reporting views
├── 🐍 config.py                      # DB configuration
├── 🐍 database.py                    # DB helper functions
├── 🐍 collect_data.py                # Data simulation
├── 🐍 analyze.py                     # Usage analysis
├── 🐍 recommend.py                   # Recommendation engine
├── 🐍 email_service.py               # Email notifications
├── 🐍 app.py                         # Flask REST API
├── 🌐 templates/index.html           # Dashboard UI
├── 🎨 static/style.css               # Styling
├── ⚡ static/app.js                  # Frontend logic
├── 📋 requirements.txt               # Python dependencies
├── 📋 .env.example                   # Config template
└── 📖 README.md                      # This file
```

---

## 🚀 Installation & Setup

### Prerequisites
- Python 3.8+
- MySQL 8.0+
- Git

### Step 1: Clone the Repository
```bash
git clone https://github.com/yourusername/CSEO.git
cd CSEO
```

### Step 2: Install Python Dependencies
```bash
pip install -r requirements.txt
```

### Step 3: Set Up MySQL Database
```bash
# Login to MySQL and run the setup scripts
mysql -u root -p

# In MySQL:
source phase1_database_setup.sql;
source phase2a_add_users.sql;
source phase2b_add_resources.sql;
source phase2c_add_usage_metrics.sql;
source phase2d_add_recommendations.sql;
source phase2e_add_cost_history.sql;
source phase2f_add_alerts_and_history.sql;
source phase2g_create_views.sql;
```

### Step 4: Configure Environment
```bash
# Copy the example config
copy .env.example .env

# Edit .env with your credentials:
# - MySQL database credentials
# - SMTP email settings (for alerts)
```

### Step 5: Run the Application
```bash
python app.py
```

### Step 6: Open Dashboard
Visit: **http://localhost:5000**

---

## 📧 Email Configuration (Optional)

To enable email alerts, configure these in `.env`:

```env
EMAIL_ENABLED=true
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your-email@gmail.com
SMTP_PASSWORD=your-app-password
SMTP_FROM_EMAIL=your-email@gmail.com
SMTP_FROM_NAME=CSEO Alert System
```

> **Note:** For Gmail, use an [App Password](https://support.google.com/accounts/answer/185833), not your regular password.

---

## 📸 Screenshots

### Dashboard
- Summary cards showing total costs, resources, and potential savings
- Cost trend chart (last 30 days)
- Provider-wise cost breakdown

### Recommendations
- Smart suggestions to stop, delete, or downgrade resources
- Priority-based sorting (Critical, High, Medium, Low)
- One-click actions to apply recommendations

### Alerts
- Email notifications when budgets are exceeded
- Configurable thresholds per account
- Professional HTML email templates

---

## 🔌 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/summary` | Dashboard summary stats |
| GET | `/api/resources` | List all resources |
| GET | `/api/recommendations` | Get recommendations |
| GET | `/api/cost-trend` | Cost history for charts |
| GET | `/api/alerts` | List cost alerts |
| POST | `/api/alerts/:id/email` | Send alert email |
| GET | `/api/users` | List users |
| GET | `/api/providers` | List cloud providers |

---

## 👥 Team

- **Nikhil** - Database Design & Full-Stack Development

---

## 📚 Academic Context

This project was developed as part of the **Database Management Systems (DBMS) Lab** course to demonstrate:

- ✅ Relational database design and normalization (1NF, 2NF, 3NF)
- ✅ Complex SQL queries with JOINs, GROUP BY, and aggregations
- ✅ Database views for reporting
- ✅ Backend API development with Python Flask
- ✅ Full-stack web application integration
- ✅ Real-world problem solving with databases

---

## 📄 License

This project is for **academic purposes only**.

---

## 🙏 Acknowledgments

- Chart.js for beautiful charts
- Flask for the lightweight Python web framework
- MySQL for reliable database management

---

<p align="center">
  Made with ❤️ for DBMS Lab
</p>
