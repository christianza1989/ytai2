/**
 * AI Music Empire - Automation Control Center
 * Real-time monitoring and control of the autonomous content generation system
 */

// Global state
let lastUpdateTime = null;
let updateInterval = null;

// Initialize when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    initializeAutomationControl();
});

function initializeAutomationControl() {
    console.log('Automation Control Center initialized');

    // Start real-time updates
    startRealTimeUpdates();

    // Setup manual refresh button
    document.getElementById('refreshBtn')?.addEventListener('click', refreshData);

    // Setup manual dispatch button
    document.getElementById('runDispatchBtn')?.addEventListener('click', runManualDispatch);
}

function startRealTimeUpdates() {
    // Initial load
    refreshData();

    // Set up periodic updates every 5 seconds
    updateInterval = setInterval(refreshData, 5000);
}

function stopRealTimeUpdates() {
    if (updateInterval) {
        clearInterval(updateInterval);
        updateInterval = null;
    }
}

async function refreshData() {
    try {
        const response = await fetch('/api/automation/status');
        const data = await response.json();

        if (data.success) {
            updateSystemStatus(data);
            updateStatistics(data);
            updateChannelPerformance(data);
            updateActivityFeed(data);
            updateQueueStats(data);

            lastUpdateTime = new Date();
            updateLastRefreshTime();
        } else {
            console.error('Failed to fetch automation status:', data.error);
            showNotification('Failed to refresh data', 'error');
        }
    } catch (error) {
        console.error('Error refreshing automation data:', error);
        showNotification('Connection error', 'error');
    }
}

function updateSystemStatus(data) {
    const statusElement = document.getElementById('systemStatus');
    if (statusElement) {
        statusElement.className = `badge ${getStatusClass(data.system_status)}`;
        statusElement.textContent = data.system_status.charAt(0).toUpperCase() + data.system_status.slice(1);
    }
}

function updateStatistics(data) {
    // Update main statistics cards
    updateStatCard('activeChannelsCount', data.active_channels);
    updateStatCard('totalChannelsCount', data.total_channels);
    updateStatCard('generatedTodayCount', data.total_generated_today);
    updateStatCard('systemUptime', data.uptime);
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

function updateChannelPerformance(data) {
    const tbody = document.getElementById('channelsTableBody');
    if (!tbody) return;

    tbody.innerHTML = '';

    data.channel_performance.forEach(channel => {
        const row = document.createElement('tr');

        row.innerHTML = `
            <td>
                <div class="d-flex align-items-center">
                    <div class="channel-avatar me-2">
                        <i class="fab fa-youtube text-danger"></i>
                    </div>
                    <div>
                        <strong>${channel.channel_name}</strong>
                        <br>
                        <small class="text-muted">${channel.genre}</small>
                    </div>
                </div>
            </td>
            <td>
                ${getStatusBadge(channel.status)}
            </td>
            <td>${channel.last_activity}</td>
            <td>
                <span class="badge bg-info">${channel.generated_today}</span>
            </td>
            <td>
                <div class="btn-group btn-group-sm">
                    <button class="btn btn-outline-primary" onclick="viewChannelDetails('${channel.channel_name}')" title="View Details">
                        <i class="fas fa-eye"></i>
                    </button>
                    <button class="btn btn-outline-warning" onclick="pauseChannel('${channel.channel_name}')" title="Pause">
                        <i class="fas fa-pause"></i>
                    </button>
                    <button class="btn btn-outline-danger" onclick="stopChannel('${channel.channel_name}')" title="Stop">
                        <i class="fas fa-stop"></i>
                    </button>
                </div>
            </td>
        `;

        tbody.appendChild(row);
    });
}

function updateActivityFeed(data) {
    const activityList = document.getElementById('activityList');
    if (!activityList) return;

    activityList.innerHTML = '';

    data.live_activity_feed.forEach(activity => {
        const item = document.createElement('div');
        item.className = 'timeline-item mb-3';

        item.innerHTML = `
            <div class="timeline-marker bg-primary"></div>
            <div class="timeline-content">
                <small class="text-muted">${activity.timestamp}</small>
                <p class="mb-0">${activity.message}</p>
            </div>
        `;

        activityList.appendChild(item);
    });

    // Add empty state if no activities
    if (data.live_activity_feed.length === 0) {
        activityList.innerHTML = `
            <div class="text-center py-3">
                <i class="fas fa-inbox fa-2x text-muted mb-2"></i>
                <p class="text-muted mb-0">No recent activity</p>
            </div>
        `;
    }
}

function updateQueueStats(data) {
    if (data.queue_stats) {
        updateStatCard('availableTracksCount', data.queue_stats.available_tracks || 0);
        updateStatCard('usedTracksCount', data.queue_stats.used_tracks || 0);
        updateStatCard('totalTracksCount', data.queue_stats.total_tracks || 0);
    }
}

function updateLastRefreshTime() {
    const refreshTimeElement = document.getElementById('lastRefreshTime');
    if (refreshTimeElement && lastUpdateTime) {
        refreshTimeElement.textContent = lastUpdateTime.toLocaleTimeString();
    }
}

function getStatusBadge(status) {
    const badges = {
        'Active': '<span class="badge bg-success">Active</span>',
        'Inactive': '<span class="badge bg-secondary">Inactive</span>',
        'Scheduled': '<span class="badge bg-warning">Scheduled</span>',
        'Running': '<span class="badge bg-info">Running</span>',
        'Completed': '<span class="badge bg-success">Completed</span>',
        'Failed': '<span class="badge bg-danger">Failed</span>'
    };
    return badges[status] || `<span class="badge bg-secondary">${status}</span>`;
}

function getStatusClass(status) {
    const classes = {
        'running': 'bg-success',
        'stopped': 'bg-danger',
        'maintenance': 'bg-warning',
        'unknown': 'bg-secondary'
    };
    return classes[status] || 'bg-secondary';
}

// Control functions
async function runManualDispatch() {
    if (!confirm('Run automation dispatcher manually? This will check all channels and start generation for those ready.')) {
        return;
    }

    try {
        showNotification('Manual dispatch started...', 'info');

        // In a real implementation, this would trigger the dispatcher
        // For now, we'll simulate it
        setTimeout(() => {
            showNotification('Manual dispatch completed', 'success');
            refreshData(); // Refresh to show any changes
        }, 2000);

    } catch (error) {
        showNotification('Manual dispatch failed', 'error');
    }
}

function viewChannelDetails(channelName) {
    showNotification(`Viewing details for ${channelName}`, 'info');
    // In a real implementation, this would open a channel details modal
}

function pauseChannel(channelName) {
    if (confirm(`Pause automation for ${channelName}?`)) {
        showNotification(`Paused automation for ${channelName}`, 'warning');
        // In a real implementation, this would call an API to pause the channel
    }
}

function stopChannel(channelName) {
    if (confirm(`Stop automation for ${channelName}? This will disable automated content generation.`)) {
        showNotification(`Stopped automation for ${channelName}`, 'danger');
        // In a real implementation, this would call an API to stop the channel
    }
}

// Notification helper
function showNotification(message, type = 'info') {
    if (window.themeManager) {
        window.themeManager.showNotification(message, type);
    } else {
        // Fallback notification
        console.log(`[${type.toUpperCase()}] ${message}`);
        alert(message);
    }
}

// Cleanup on page unload
window.addEventListener('beforeunload', function() {
    stopRealTimeUpdates();
});

// Export functions for global access
window.AutomationControl = {
    refreshData,
    runManualDispatch,
    stopRealTimeUpdates,
    startRealTimeUpdates: startRealTimeUpdates
};
