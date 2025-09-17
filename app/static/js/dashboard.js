/**
 * AI Music Empire - Main Dashboard
 * Real-time overview of the entire AI Music Empire system
 */

// Global state
let dashboardUpdateInterval = null;
let lastDashboardUpdate = null;

// Initialize when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    initializeDashboard();
});

function initializeDashboard() {
    console.log('Dashboard initialized');

    // Load initial data
    loadDashboardStats();

    // Setup auto-refresh every 15 seconds
    dashboardUpdateInterval = setInterval(loadDashboardStats, 15000);

    // Setup quick action buttons
    setupQuickActions();
}

function setupQuickActions() {
    // Quick generate button
    const quickGenerateBtn = document.getElementById('quickGenerateBtn');
    if (quickGenerateBtn) {
        quickGenerateBtn.addEventListener('click', () => {
            window.location.href = '/music-generator';
        });
    }

    // View gallery button
    const viewGalleryBtn = document.getElementById('viewGalleryBtn');
    if (viewGalleryBtn) {
        viewGalleryBtn.addEventListener('click', () => {
            window.location.href = '/gallery';
        });
    }

    // Automation control button
    const automationControlBtn = document.getElementById('automationControlBtn');
    if (automationControlBtn) {
        automationControlBtn.addEventListener('click', () => {
            window.location.href = '/automation-control-center';
        });
    }

    // View channels button
    const viewChannelsBtn = document.getElementById('viewChannelsBtn');
    if (viewChannelsBtn) {
        viewChannelsBtn.addEventListener('click', () => {
            window.location.href = '/channels';
        });
    }
}

async function loadDashboardStats() {
    try {
        const response = await fetch('/api/dashboard/stats');
        const data = await response.json();

        if (data.success) {
            updateDashboardUI(data);
            lastDashboardUpdate = new Date();
            updateLastRefreshTime();
        } else {
            console.error('Failed to load dashboard stats:', data.error);
            showDashboardError('Failed to load dashboard data');
        }
    } catch (error) {
        console.error('Error loading dashboard stats:', error);
        showDashboardError('Connection error');
    }
}

function updateDashboardUI(data) {
    // Update main statistics cards
    updateProjectStats(data.stats.project);
    updateAutomationStats(data.stats.automation);
    updateContentStats(data.stats.content);
    updateFinancialStats(data.stats.financial);

    // Update system health
    updateSystemHealth(data.system_health);

    // Update recent activity
    updateRecentActivity(data.recent_activity);

    // Update performance metrics
    updatePerformanceMetrics(data.performance);
}

function updateProjectStats(project) {
    updateStatCard('totalVideosCount', project.total_videos || 0);
    updateStatCard('totalChannelsCount', project.total_channels || 0);
    updateStatCard('videosTodayCount', project.videos_today || 0);
}

function updateAutomationStats(automation) {
    updateStatCard('activeChannelsCount', automation.active_channels || 0);
    updateStatCard('automationRuns24h', automation.runs_24h || 0);
    updateStatCard('runningTasksCount', automation.running_tasks || 0);
    updateStatCard('automationSuccessRate', `${automation.success_rate || 0}%`);
}

function updateContentStats(content) {
    updateStatCard('availableTracksCount', content.available_tracks || 0);

    // Format duration
    const duration = content.total_duration || 0;
    const minutes = Math.floor(duration / 60);
    const seconds = Math.floor(duration % 60);
    updateStatCard('totalQueueDuration', `${minutes}:${seconds.toString().padStart(2, '0')}`);
}

function updateFinancialStats(financial) {
    updateStatCard('totalRevenue', `$${financial.total_revenue || 0}`);

    // Calculate progress to target
    const revenue = financial.total_revenue || 0;
    const target = financial.monthly_target || 10000;
    const progressPercent = Math.min((revenue / target) * 100, 100);

    const progressBar = document.getElementById('revenueProgressBar');
    if (progressBar) {
        progressBar.style.width = `${progressPercent}%`;
        progressBar.className = `progress-bar ${progressPercent >= 100 ? 'bg-success' : 'bg-primary'}`;
    }

    const progressText = document.getElementById('revenueProgressText');
    if (progressText) {
        progressText.textContent = `${progressPercent.toFixed(1)}% of target`;
    }
}

function updateSystemHealth(health) {
    // Update system health indicators
    Object.keys(health).forEach(service => {
        const element = document.getElementById(`${service}Status`);
        if (element) {
            const status = health[service];
            element.className = `badge ${getHealthStatusClass(status)}`;
            element.textContent = status.charAt(0).toUpperCase() + status.slice(1);
        }
    });
}

function updateRecentActivity(activities) {
    const activityList = document.getElementById('recentActivityList');
    if (!activityList) return;

    activityList.innerHTML = '';

    if (activities.length === 0) {
        activityList.innerHTML = `
            <li class="list-group-item text-center text-muted py-4">
                <i class="fas fa-inbox fa-2x mb-2"></i>
                <br>
                No recent activity
            </li>
        `;
        return;
    }

    activities.forEach(activity => {
        const listItem = document.createElement('li');
        listItem.className = 'list-group-item d-flex justify-content-between align-items-start';

        const statusClass = activity.status === 'completed' ? 'text-success' : 'text-danger';
        const statusIcon = activity.status === 'completed' ? 'check-circle' : 'exclamation-triangle';

        listItem.innerHTML = `
            <div class="ms-2 me-auto">
                <div class="fw-bold">
                    <i class="fas fa-${statusIcon} ${statusClass} me-2"></i>
                    ${activity.message}
                </div>
                <small class="text-muted">${activity.details}</small>
            </div>
            <small class="text-muted">${activity.timestamp}</small>
        `;

        activityList.appendChild(listItem);
    });
}

function updatePerformanceMetrics(performance) {
    // Update performance indicators
    const successRateElement = document.getElementById('overallSuccessRate');
    if (successRateElement) {
        successRateElement.textContent = `${performance.success_rate.toFixed(1)}%`;
    }

    const avgGenTimeElement = document.getElementById('avgGenerationTime');
    if (avgGenTimeElement && performance.avg_generation_time > 0) {
        avgGenTimeElement.textContent = `${performance.avg_generation_time.toFixed(1)}s`;
    }
}

function updateStatCard(elementId, value) {
    const element = document.getElementById(elementId);
    if (element) {
        // Add animation class for smooth updates
        element.classList.add('updating');
        element.textContent = value;

        // Remove animation class after animation completes
        setTimeout(() => {
            element.classList.remove('updating');
        }, 300);
    }
}

function getHealthStatusClass(status) {
    const classes = {
        'connected': 'bg-success',
        'running': 'bg-success',
        'operational': 'bg-success',
        'healthy': 'bg-success',
        'disconnected': 'bg-danger',
        'stopped': 'bg-danger',
        'error': 'bg-danger',
        'warning': 'bg-warning',
        'unknown': 'bg-secondary'
    };
    return classes[status] || 'bg-secondary';
}

function updateLastRefreshTime() {
    const refreshTimeElement = document.getElementById('lastRefreshTime');
    if (refreshTimeElement && lastDashboardUpdate) {
        refreshTimeElement.textContent = lastDashboardUpdate.toLocaleTimeString();
    }
}

function showDashboardError(message) {
    // Show error in a user-friendly way
    console.error('Dashboard error:', message);

    // Could show a toast notification or error banner
    const errorElement = document.getElementById('dashboardError');
    if (errorElement) {
        errorElement.textContent = message;
        errorElement.style.display = 'block';
        setTimeout(() => {
            errorElement.style.display = 'none';
        }, 5000);
    }
}

// Cleanup on page unload
window.addEventListener('beforeunload', function() {
    if (dashboardUpdateInterval) {
        clearInterval(dashboardUpdateInterval);
        dashboardUpdateInterval = null;
    }
});

// Export functions for global access
window.Dashboard = {
    loadDashboardStats,
    updateDashboardUI,
    stopAutoRefresh: () => {
        if (dashboardUpdateInterval) {
            clearInterval(dashboardUpdateInterval);
            dashboardUpdateInterval = null;
        }
    },
    startAutoRefresh: () => {
        if (!dashboardUpdateInterval) {
            dashboardUpdateInterval = setInterval(loadDashboardStats, 15000);
        }
    }
};
