/**
 * ============================================================================
 * CSEO - Cloud Subscription Expense Optimizer
 * Frontend JavaScript Application
 * ============================================================================
 */

// ============================================================================
// Configuration
// ============================================================================
const API_BASE = 'http://localhost:5000/api';

// Chart instances (to destroy before recreating)
let costTrendChart = null;
let providerChart = null;

// Modal state
let currentModalAction = null;
let currentModalData = null;


// ============================================================================
// Initialization
// ============================================================================
document.addEventListener('DOMContentLoaded', () => {
    console.log('🚀 CSEO Dashboard Initialized');
    
    // Set up navigation
    setupNavigation();
    
    // Load initial data
    loadDashboard();
    
    // Update timestamp
    updateLastUpdated();
    
    // Handle window resize for charts
    window.addEventListener('resize', debounce(() => {
        if (costTrendChart) costTrendChart.resize();
        if (providerChart) providerChart.resize();
    }, 250));
});

// Debounce helper
function debounce(func, wait) {
    let timeout;
    return function executedFunction(...args) {
        const later = () => {
            clearTimeout(timeout);
            func(...args);
        };
        clearTimeout(timeout);
        timeout = setTimeout(later, wait);
    };
}


// ============================================================================
// Navigation
// ============================================================================
function setupNavigation() {
    const navItems = document.querySelectorAll('.nav-item');
    
    navItems.forEach(item => {
        item.addEventListener('click', () => {
            const page = item.dataset.page;
            showPage(page);
        });
    });
}

function showPage(pageName) {
    // Update nav active state
    document.querySelectorAll('.nav-item').forEach(item => {
        item.classList.remove('active');
        if (item.dataset.page === pageName) {
            item.classList.add('active');
        }
    });
    
    // Show/hide pages
    document.querySelectorAll('.page').forEach(page => {
        page.classList.remove('active');
    });
    document.getElementById(`page-${pageName}`).classList.add('active');
    
    // Update header
    const titles = {
        'dashboard': { title: 'Dashboard', subtitle: 'Overview of your cloud expenses' },
        'resources': { title: 'Resources', subtitle: 'Manage your cloud resources' },
        'recommendations': { title: 'Recommendations', subtitle: 'Cost-saving opportunities' },
        'alerts': { title: 'Alerts', subtitle: 'Cost threshold notifications' },
        'users': { title: 'Users', subtitle: 'User accounts and spending' }
    };
    
    document.getElementById('pageTitle').textContent = titles[pageName].title;
    document.getElementById('pageSubtitle').textContent = titles[pageName].subtitle;
    
    // Load page-specific data
    switch(pageName) {
        case 'dashboard':
            loadDashboard();
            break;
        case 'resources':
            loadResources();
            break;
        case 'recommendations':
            loadRecommendations();
            break;
        case 'alerts':
            loadAlerts();
            break;
        case 'users':
            loadUsers();
            break;
    }
}


// ============================================================================
// API Helpers
// ============================================================================
async function fetchAPI(endpoint, options = {}) {
    try {
        const response = await fetch(`${API_BASE}${endpoint}`, options);
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        return await response.json();
    } catch (error) {
        console.error(`API Error (${endpoint}):`, error);
        showToast('Failed to fetch data from server', 'error');
        return null;
    }
}

async function postAPI(endpoint, data = {}) {
    return fetchAPI(endpoint, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(data)
    });
}


// ============================================================================
// Dashboard
// ============================================================================
async function loadDashboard() {
    // Load summary
    const summary = await fetchAPI('/summary');
    if (summary) {
        document.getElementById('totalCost').textContent = formatCurrency(summary.total_cost);
        document.getElementById('activeResources').textContent = summary.active_resources;
        document.getElementById('pendingRecs').textContent = summary.pending_recommendations;
        document.getElementById('potentialSavings').textContent = formatCurrency(summary.potential_savings);
    }
    
    // Load cost trend chart
    loadCostTrendChart();
    
    // Load provider chart
    loadProviderChart();
    
    // Load top recommendations
    loadTopRecommendations();
}

async function loadCostTrendChart() {
    const data = await fetchAPI('/cost-trend?days=30');
    if (!data || !data.labels.length) return;
    
    const ctx = document.getElementById('costTrendChart').getContext('2d');
    
    // Destroy existing chart
    if (costTrendChart) {
        costTrendChart.destroy();
    }
    
    costTrendChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: data.labels,
            datasets: data.datasets.map(ds => ({
                ...ds,
                tension: 0.4,
                fill: false,
                borderWidth: 2,
                pointRadius: 0,
                pointHoverRadius: 4
            }))
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    position: 'top',
                    labels: {
                        color: '#94a3b8',
                        padding: 20,
                        usePointStyle: true
                    }
                },
                tooltip: {
                    mode: 'index',
                    intersect: false,
                    backgroundColor: '#1e293b',
                    titleColor: '#f8fafc',
                    bodyColor: '#94a3b8',
                    borderColor: '#334155',
                    borderWidth: 1,
                    callbacks: {
                        label: (context) => `${context.dataset.label}: ${formatCurrency(context.raw)}`
                    }
                }
            },
            scales: {
                x: {
                    grid: { color: '#334155', drawBorder: false },
                    ticks: { color: '#64748b' }
                },
                y: {
                    grid: { color: '#334155', drawBorder: false },
                    ticks: {
                        color: '#64748b',
                        callback: (value) => formatCurrency(value)
                    }
                }
            },
            interaction: {
                mode: 'nearest',
                axis: 'x',
                intersect: false
            }
        }
    });
}

async function loadProviderChart() {
    const providers = await fetchAPI('/providers');
    if (!providers || !providers.length) return;
    
    const ctx = document.getElementById('providerChart').getContext('2d');
    
    // Destroy existing chart
    if (providerChart) {
        providerChart.destroy();
    }
    
    const colors = {
        'AWS': '#ff9900',
        'Azure': '#0078d4',
        'GCP': '#4285f4'
    };
    
    providerChart = new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels: providers.map(p => p.name),
            datasets: [{
                data: providers.map(p => p.total_monthly_cost || 0),
                backgroundColor: providers.map(p => colors[p.name] || '#6366f1'),
                borderWidth: 0,
                hoverOffset: 4
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            cutout: '65%',
            plugins: {
                legend: {
                    position: 'bottom',
                    labels: {
                        color: '#94a3b8',
                        padding: 16,
                        usePointStyle: true
                    }
                },
                tooltip: {
                    backgroundColor: '#1e293b',
                    titleColor: '#f8fafc',
                    bodyColor: '#94a3b8',
                    borderColor: '#334155',
                    borderWidth: 1,
                    callbacks: {
                        label: (context) => {
                            const value = formatCurrency(context.raw);
                            const total = context.dataset.data.reduce((a, b) => a + b, 0);
                            const pct = ((context.raw / total) * 100).toFixed(1);
                            return `${context.label}: ${value} (${pct}%)`;
                        }
                    }
                }
            }
        }
    });
}

async function loadTopRecommendations() {
    const recs = await fetchAPI('/recommendations?status=pending');
    const tbody = document.getElementById('topRecommendationsTable');
    
    if (!recs || !recs.length) {
        tbody.innerHTML = '<tr><td colspan="6" class="loading">No pending recommendations</td></tr>';
        return;
    }
    
    // Show top 5
    const topRecs = recs.slice(0, 5);
    
    tbody.innerHTML = topRecs.map(rec => `
        <tr>
            <td><strong>${escapeHtml(rec.resource_name)}</strong></td>
            <td>${escapeHtml(rec.resource_type)}</td>
            <td><span class="badge badge-${rec.type}">${rec.type}</span></td>
            <td><span class="badge badge-${rec.priority}">${rec.priority}</span></td>
            <td class="text-success font-mono">${formatCurrency(rec.potential_savings)}/mo</td>
            <td>
                <button class="btn btn-success btn-sm" onclick="applyRecommendation(${rec.rec_id}, '${escapeHtml(rec.resource_name)}', ${rec.potential_savings}, '${rec.type}')">
                    ✓ Apply
                </button>
            </td>
        </tr>
    `).join('');
}


// ============================================================================
// Resources
// ============================================================================
async function loadResources() {
    const provider = document.getElementById('filterProvider').value;
    const status = document.getElementById('filterStatus').value;
    const type = document.getElementById('filterType').value;
    
    let endpoint = '/resources?';
    if (provider) endpoint += `provider=${provider}&`;
    if (status) endpoint += `status=${status}&`;
    if (type) endpoint += `type=${type}&`;
    
    const resources = await fetchAPI(endpoint);
    const tbody = document.getElementById('resourcesTable');
    
    if (!resources || !resources.length) {
        tbody.innerHTML = '<tr><td colspan="7" class="loading">No resources found</td></tr>';
        document.getElementById('resourceCount').textContent = '0 resources';
        return;
    }
    
    document.getElementById('resourceCount').textContent = `${resources.length} resources`;
    
    tbody.innerHTML = resources.map(r => `
        <tr>
            <td><strong>${escapeHtml(r.name)}</strong></td>
            <td>${escapeHtml(r.type)}</td>
            <td><span class="provider-badge provider-${r.provider}">${r.provider}</span></td>
            <td>${escapeHtml(r.region)}</td>
            <td><span class="badge badge-${r.status}">${r.status}</span></td>
            <td class="font-mono">${formatCurrency(r.monthly_cost)}</td>
            <td>${escapeHtml(r.owner_name)}</td>
        </tr>
    `).join('');
}


// ============================================================================
// Recommendations
// ============================================================================
async function loadRecommendations() {
    const status = document.getElementById('filterRecStatus').value;
    const priority = document.getElementById('filterRecPriority').value;
    const type = document.getElementById('filterRecType').value;
    
    let endpoint = '/recommendations?';
    if (status) endpoint += `status=${status}&`;
    if (priority) endpoint += `priority=${priority}&`;
    if (type) endpoint += `type=${type}&`;
    
    const recs = await fetchAPI(endpoint);
    const tbody = document.getElementById('recommendationsTable');
    
    if (!recs || !recs.length) {
        tbody.innerHTML = '<tr><td colspan="7" class="loading">No recommendations found</td></tr>';
        document.getElementById('recCount').textContent = '0 recommendations';
        document.getElementById('recPendingCount').textContent = '0';
        document.getElementById('recTotalSavings').textContent = '$0';
        return;
    }
    
    // Update counts
    document.getElementById('recCount').textContent = `${recs.length} recommendations`;
    
    const pending = recs.filter(r => r.status === 'pending');
    document.getElementById('recPendingCount').textContent = pending.length;
    
    const totalSavings = pending.reduce((sum, r) => sum + (r.potential_savings || 0), 0);
    document.getElementById('recTotalSavings').textContent = formatCurrency(totalSavings);
    
    tbody.innerHTML = recs.map(rec => `
        <tr>
            <td>
                <strong>${escapeHtml(rec.resource_name)}</strong>
                <br><span class="text-muted">${escapeHtml(rec.resource_type)}</span>
            </td>
            <td><span class="provider-badge provider-${rec.provider}">${rec.provider}</span></td>
            <td><span class="badge badge-${rec.type}">${rec.type}</span></td>
            <td><span class="badge badge-${rec.priority}">${rec.priority}</span></td>
            <td class="text-success font-mono">${formatCurrency(rec.potential_savings)}/mo</td>
            <td><span class="badge badge-${rec.status}">${rec.status}</span></td>
            <td>
                ${rec.status === 'pending' ? `
                    <button class="btn btn-success btn-sm" onclick="applyRecommendation(${rec.rec_id}, '${escapeHtml(rec.resource_name)}', ${rec.potential_savings}, '${rec.type}')">
                        ✓ Apply
                    </button>
                ` : '—'}
            </td>
        </tr>
    `).join('');
}


// ============================================================================
// Alerts
// ============================================================================
async function loadAlerts() {
    // Load email config status
    loadEmailConfig();
    
    const alerts = await fetchAPI('/alerts');
    const tbody = document.getElementById('alertsTable');
    
    if (!alerts || !alerts.length) {
        tbody.innerHTML = '<tr><td colspan="8" class="loading">No alerts found</td></tr>';
        document.getElementById('alertCount').textContent = '0 alerts';
        return;
    }
    
    document.getElementById('alertCount').textContent = `${alerts.length} alerts`;
    
    tbody.innerHTML = alerts.map(alert => `
        <tr>
            <td><strong>${escapeHtml(alert.user_name)}</strong></td>
            <td><span class="provider-badge provider-${alert.provider}">${alert.provider}</span></td>
            <td><span class="badge badge-${alert.alert_type === 'threshold_exceeded' ? 'danger' : 'warning'}">${escapeHtml(alert.alert_type)}</span></td>
            <td class="truncate" title="${escapeHtml(alert.message)}">${escapeHtml(alert.message)}</td>
            <td class="font-mono">${formatCurrency(alert.threshold_amount)}</td>
            <td class="font-mono ${alert.current_amount > alert.threshold_amount ? 'text-danger' : ''}">${formatCurrency(alert.current_amount)}</td>
            <td class="text-muted">${formatDate(alert.created_at)}</td>
            <td>
                <button class="btn btn-primary btn-sm" onclick="sendAlertEmail(${alert.alert_id}, '${escapeHtml(alert.user_email)}')">
                    📧 Send
                </button>
            </td>
        </tr>
    `).join('');
}

async function loadEmailConfig() {
    const config = await fetchAPI('/email/config');
    const banner = document.getElementById('emailConfigBanner');
    
    if (config) {
        banner.style.display = 'block';
        
        const icon = document.getElementById('emailStatusIcon');
        const text = document.getElementById('emailStatusText');
        
        if (config.enabled && config.configured) {
            icon.textContent = '✅';
            text.textContent = `Email enabled - Sending from ${config.from_email}`;
            text.style.color = '#10b981';
        } else if (config.enabled && !config.configured) {
            icon.textContent = '⚠️';
            text.textContent = 'Email enabled but not configured - Check SMTP settings in .env';
            text.style.color = '#f59e0b';
        } else {
            icon.textContent = '📧';
            text.textContent = 'Email disabled (simulation mode) - Set EMAIL_ENABLED=true in .env';
            text.style.color = '#94a3b8';
        }
    }
}

async function sendAlertEmail(alertId, userEmail) {
    showToast(`Sending email to ${userEmail}...`, 'info');
    
    const result = await postAPI(`/alerts/${alertId}/send-email`);
    
    if (result && result.success) {
        if (result.simulated) {
            showToast(`Email simulated (not actually sent) - Enable email in .env`, 'info');
        } else {
            showToast(`Email sent successfully to ${userEmail}`, 'success');
        }
    } else {
        showToast(result?.message || result?.error || 'Failed to send email', 'error');
    }
}

async function sendAllAlertEmails() {
    showToast('Sending all alert emails...', 'info');
    
    const result = await postAPI('/alerts/send-all');
    
    if (result && result.success) {
        showToast(`Sent ${result.sent} emails, ${result.failed} failed`, result.failed > 0 ? 'warning' : 'success');
    } else {
        showToast(result?.error || 'Failed to send emails', 'error');
    }
}


// ============================================================================
// Users
// ============================================================================
async function loadUsers() {
    const users = await fetchAPI('/users');
    const tbody = document.getElementById('usersTable');
    
    if (!users || !users.length) {
        tbody.innerHTML = '<tr><td colspan="5" class="loading">No users found</td></tr>';
        document.getElementById('userCount').textContent = '0 users';
        return;
    }
    
    document.getElementById('userCount').textContent = `${users.length} users`;
    
    tbody.innerHTML = users.map(user => `
        <tr>
            <td><strong>${escapeHtml(user.name || user.user_name)}</strong></td>
            <td>${escapeHtml(user.email)}</td>
            <td>${user.account_count || user.cloud_accounts || 0}</td>
            <td>${user.resource_count || user.total_resources || 0}</td>
            <td class="font-mono">${formatCurrency(user.total_monthly_cost)}</td>
        </tr>
    `).join('');
}


// ============================================================================
// Actions
// ============================================================================
function applyRecommendation(recId, resourceName, savings, actionType) {
    currentModalAction = 'apply_recommendation';
    currentModalData = { recId, resourceName, savings, actionType };
    
    const actionText = {
        'stop': 'stop this resource',
        'delete': 'terminate this resource',
        'downgrade': 'downgrade this resource to a smaller instance'
    };
    
    document.getElementById('modalTitle').textContent = 'Apply Recommendation';
    document.getElementById('modalBody').innerHTML = `
        <p>Are you sure you want to <span class="highlight">${actionText[actionType] || actionType}</span>?</p>
        <p><strong>Resource:</strong> ${escapeHtml(resourceName)}</p>
        <p><strong>Action:</strong> ${actionType.toUpperCase()}</p>
        <p><strong>Estimated Savings:</strong> <span class="text-success">${formatCurrency(savings)}/month</span></p>
        <p class="text-muted" style="margin-top: 16px;">This action will update the resource status and log the optimization.</p>
    `;
    document.getElementById('modalConfirmBtn').textContent = 'Apply';
    document.getElementById('modalConfirmBtn').className = 'btn btn-success';
    
    openModal();
}

async function confirmModalAction() {
    if (currentModalAction === 'apply_recommendation') {
        const { recId, resourceName, savings } = currentModalData;
        
        closeModal();
        showToast('Applying recommendation...', 'info');
        
        const result = await postAPI(`/recommendations/${recId}/apply`);
        
        if (result && result.success) {
            showToast(`Successfully applied! Saving ${formatCurrency(savings)}/month`, 'success');
            
            // Refresh data
            loadDashboard();
            loadRecommendations();
        } else {
            showToast(result?.error || 'Failed to apply recommendation', 'error');
        }
    }
    
    currentModalAction = null;
    currentModalData = null;
}


// ============================================================================
// Modal
// ============================================================================
function openModal() {
    document.getElementById('modal').classList.add('show');
}

function closeModal() {
    document.getElementById('modal').classList.remove('show');
}


// ============================================================================
// Toast Notifications
// ============================================================================
function showToast(message, type = 'info') {
    const toast = document.getElementById('toast');
    toast.textContent = message;
    toast.className = `toast ${type} show`;
    
    setTimeout(() => {
        toast.classList.remove('show');
    }, 4000);
}


// ============================================================================
// Utility Functions
// ============================================================================
function formatCurrency(value) {
    if (value === null || value === undefined) return '$0.00';
    return new Intl.NumberFormat('en-US', {
        style: 'currency',
        currency: 'USD',
        minimumFractionDigits: 2,
        maximumFractionDigits: 2
    }).format(value);
}

function formatDate(dateStr) {
    if (!dateStr) return '—';
    const date = new Date(dateStr);
    return date.toLocaleDateString('en-US', {
        month: 'short',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit'
    });
}

function escapeHtml(text) {
    if (!text) return '';
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

function updateLastUpdated() {
    const now = new Date();
    const timeStr = now.toLocaleTimeString('en-US', {
        hour: '2-digit',
        minute: '2-digit'
    });
    document.getElementById('lastUpdated').textContent = `Last updated: ${timeStr}`;
}

function refreshData() {
    updateLastUpdated();
    
    // Get current active page
    const activePage = document.querySelector('.nav-item.active');
    if (activePage) {
        showPage(activePage.dataset.page);
    }
    
    showToast('Data refreshed!', 'success');
}


// ============================================================================
// Keyboard Shortcuts
// ============================================================================
document.addEventListener('keydown', (e) => {
    // Escape to close modal
    if (e.key === 'Escape') {
        closeModal();
    }
    
    // R to refresh
    if (e.key === 'r' && !e.ctrlKey && !e.metaKey && document.activeElement.tagName !== 'INPUT') {
        refreshData();
    }
});


// ============================================================================
// Close modal on outside click
// ============================================================================
document.getElementById('modal').addEventListener('click', (e) => {
    if (e.target.id === 'modal') {
        closeModal();
    }
});
