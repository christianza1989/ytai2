// YouTube Channels Management JavaScript
let channelsData = [];
let currentChannelId = null;
let authPopup = null;

// Initialize page
document.addEventListener('DOMContentLoaded', function() {
    loadChannels();
    setupFormValidation();
    setupMessageListener();
});

// Load channels from API
async function loadChannels() {
    try {
        showLoading(true);
        const response = await fetch('/channels/api/channels');
        const data = await response.json();

        if (data.success) {
            channelsData = data.channels;
            renderChannelsTable();
            updateStatistics();
        } else {
            showNotification('Failed to load channels', 'error');
        }
    } catch (error) {
        console.error('Error loading channels:', error);
        showNotification('Error loading channels', 'error');
    } finally {
        showLoading(false);
    }
}

// Update statistics cards
function updateStatistics() {
    // Calculate statistics
    const totalChannels = channelsData.length;
    const activeChannels = channelsData.filter(c => c.status === 'active').length;
    const totalSubscribers = channelsData.reduce((sum, c) => sum + (c.subscribers || 0), 0);
    const totalRevenue = channelsData.reduce((sum, c) => sum + (c.monthly_revenue || 0), 0);

    // Update cards
    updateStatCard('totalChannels', totalChannels);
    updateStatCard('activeChannels', activeChannels);
    updateStatCard('totalSubscribers', totalSubscribers.toLocaleString());
    updateStatCard('totalRevenue', `$${totalRevenue.toLocaleString()}`);
}

// Update individual stat card
function updateStatCard(cardId, value) {
    const card = document.getElementById(cardId);
    if (card) {
        card.textContent = value;
    }
}

// Render channels table
function renderChannelsTable() {
    const tbody = document.getElementById('channelsTableBody');
    const emptyState = document.getElementById('emptyState');

    if (!tbody) return;

    if (channelsData.length === 0) {
        tbody.innerHTML = '';
        if (emptyState) emptyState.classList.remove('d-none');
        return;
    }

    if (emptyState) emptyState.classList.add('d-none');

    tbody.innerHTML = channelsData.map(channel => `
        <tr>
            <td>
                <strong>${channel.name}</strong>
            </td>
            <td>
                ${channel.youtube_channel_id || '<span class="text-muted">Not set</span>'}
            </td>
            <td>
                ${getStatusBadge(channel.status)}
            </td>
            <td>
                ${channel.api_key ? '<i class="fas fa-check text-success"></i>' : '<i class="fas fa-times text-muted"></i>'}
                ${channel.client_id ? '<i class="fas fa-check text-success ms-2"></i>' : '<i class="fas fa-times text-muted ms-2"></i>'}
            </td>
            <td>
                ${new Date(channel.created_at).toLocaleDateString()}
            </td>
            <td>
                <div class="btn-group btn-group-sm">
                    <button class="btn btn-outline-primary" onclick="editChannel(${channel.id})" title="Edit">
                        <i class="fas fa-edit"></i>
                    </button>
                    ${channel.status === 'pending_auth' ?
                        `<button class="btn btn-outline-success" onclick="authorizeChannel(${channel.id})" title="Authorize">
                            <i class="fab fa-youtube"></i>
                        </button>` :
                        `<button class="btn btn-outline-info" onclick="reauthorizeChannel(${channel.id})" title="Re-authorize">
                            <i class="fas fa-refresh"></i>
                        </button>`
                    }
                    <button class="btn btn-outline-danger" onclick="deleteChannel(${channel.id})" title="Delete">
                        <i class="fas fa-trash"></i>
                    </button>
                </div>
            </td>
        </tr>
    `).join('');
}

// Get status badge HTML
function getStatusBadge(status) {
    const badges = {
        'pending_auth': '<span class="badge bg-warning">Pending Auth</span>',
        'active': '<span class="badge bg-success">Active</span>',
        'inactive': '<span class="badge bg-secondary">Inactive</span>',
        'error': '<span class="badge bg-danger">Error</span>'
    };
    return badges[status] || `<span class="badge bg-secondary">${status}</span>`;
}

// Open modal for adding/editing channel
function openChannelModal(channelId = null) {
    currentChannelId = channelId;
    const modal = new bootstrap.Modal(document.getElementById('channelModal'));
    const form = document.getElementById('channelForm');

    if (channelId) {
        // Edit mode
        const channel = channelsData.find(c => c.id === channelId);
        if (channel) {
            document.getElementById('channelModalTitle').textContent = 'Edit YouTube Channel';
            document.getElementById('channelId').value = channel.id;
            document.getElementById('channelName').value = channel.name;
            document.getElementById('apiKey').value = channel.api_key || '';
            document.getElementById('clientId').value = channel.client_id || '';

            // Handle selected genres
            if (channel.selected_genres) {
                const genres = JSON.parse(channel.selected_genres);
                const select = document.getElementById('selectedGenres');
                if (select) {
                    Array.from(select.options).forEach(option => {
                        option.selected = genres.includes(option.value);
                    });
                }
            }

            // Handle upload schedule
            if (channel.upload_schedule) {
                const schedule = JSON.parse(channel.upload_schedule);
                const scheduleSelect = document.getElementById('uploadSchedule');
                if (scheduleSelect) {
                    scheduleSelect.value = schedule.type || 'manual';
                }
            }
        }
    } else {
        // Add mode
        document.getElementById('channelModalTitle').textContent = 'Add YouTube Channel';
        if (form) form.reset();
        document.getElementById('channelId').value = '';
    }

    modal.show();
}

// Handle form submission
document.addEventListener('DOMContentLoaded', function() {
    const channelForm = document.getElementById('channelForm');
    if (channelForm) {
        channelForm.addEventListener('submit', async function(e) {
            e.preventDefault();
            await saveChannel();
        });
    }
});

// Save channel
async function saveChannel() {
    const formData = new FormData(document.getElementById('channelForm'));
    const data = Object.fromEntries(formData.entries());

    // Handle multiple select
    const selectedGenresSelect = document.getElementById('selectedGenres');
    if (selectedGenresSelect) {
        const selectedGenres = Array.from(selectedGenresSelect.selectedOptions)
            .map(option => option.value);
        data.selected_genres = selectedGenres;
    }

    // Handle upload schedule
    const uploadScheduleSelect = document.getElementById('uploadSchedule');
    if (uploadScheduleSelect) {
        data.upload_schedule = {
            type: uploadScheduleSelect.value
        };
    }

    try {
        const response = await fetch('/channels/api/channels', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(data)
        });

        const result = await response.json();

        if (result.success) {
            showNotification(
                currentChannelId ? 'Channel updated successfully' : 'Channel added successfully',
                'success'
            );
            const modal = bootstrap.Modal.getInstance(document.getElementById('channelModal'));
            if (modal) modal.hide();
            await loadChannels();
        } else {
            showNotification('Error: ' + (result.error || 'Unknown error'), 'error');
        }
    } catch (error) {
        console.error('Error saving channel:', error);
        showNotification('Error saving channel', 'error');
    }
}

// Edit channel
function editChannel(channelId) {
    openChannelModal(channelId);
}

// Authorize channel with enhanced popup handling
async function authorizeChannel(channelId) {
    try {
        // First check if channel is saved
        if (!currentChannelId) {
            showNotification('Please save the channel first before authorizing', 'warning');
            return;
        }

        const response = await fetch(`/channels/api/channels/${channelId}/authorize`);
        const data = await response.json();

        if (data.success) {
            // Open authorization URL in popup
            authPopup = window.open(
                data.authorization_url,
                'youtube_auth',
                'width=600,height=700,scrollbars=yes,resizable=yes'
            );

            if (!authPopup) {
                showNotification('Popup blocked! Please allow popups for this site.', 'error');
                return;
            }

            showNotification('Authorization page opened. Complete the authorization in the popup.', 'info');

            // Check if popup is closed
            const checkClosed = setInterval(() => {
                if (authPopup.closed) {
                    clearInterval(checkClosed);
                    showNotification('Authorization popup closed. Refreshing channel status...', 'info');
                    setTimeout(() => loadChannels(), 2000); // Wait a bit for backend to process
                }
            }, 1000);

        } else {
            showNotification('Error: ' + (data.error || 'Failed to start authorization'), 'error');
        }
    } catch (error) {
        console.error('Error starting authorization:', error);
        showNotification('Error starting authorization', 'error');
    }
}

// Setup message listener for popup communication
function setupMessageListener() {
    window.addEventListener('message', function(event) {
        // Verify origin for security (you might want to restrict this)
        if (event.data.type === 'OAUTH_SUCCESS') {
            if (authPopup) {
                authPopup.close();
            }
            showNotification('Authorization completed successfully!', 'success');
            loadChannels(); // Refresh the channel list
        } else if (event.data.type === 'OAUTH_ERROR') {
            showNotification('Authorization failed: ' + (event.data.error || 'Unknown error'), 'error');
        }
    });
}

// Re-authorize channel
function reauthorizeChannel(channelId) {
    authorizeChannel(channelId);
}

// Delete channel
async function deleteChannel(channelId) {
    if (!confirm('Are you sure you want to delete this channel? This action cannot be undone.')) {
        return;
    }

    try {
        const response = await fetch(`/channels/api/channels/${channelId}`, {
            method: 'DELETE'
        });

        const result = await response.json();

        if (result.success) {
            showNotification('Channel deleted successfully', 'success');
            await loadChannels();
        } else {
            showNotification('Error: ' + (result.error || 'Failed to delete channel'), 'error');
        }
    } catch (error) {
        console.error('Error deleting channel:', error);
        showNotification('Error deleting channel', 'error');
    }
}

// Form validation
function setupFormValidation() {
    const form = document.getElementById('channelForm');
    if (!form) return;

    const inputs = form.querySelectorAll('input[required], select[required]');

    inputs.forEach(input => {
        input.addEventListener('blur', function() {
            validateField(this);
        });
    });
}

function validateField(field) {
    if (field.hasAttribute('required') && !field.value.trim()) {
        field.classList.add('is-invalid');
        return false;
    } else {
        field.classList.remove('is-invalid');
        return true;
    }
}

// Show/hide loading state
function showLoading(show) {
    const loadingElements = document.querySelectorAll('.loading-spinner');
    loadingElements.forEach(el => {
        el.style.display = show ? 'inline-block' : 'none';
    });
}

// Notification helper
function showNotification(message, type = 'info') {
    // Create notification element
    const notification = document.createElement('div');
    notification.className = `alert alert-${type} alert-dismissible fade show position-fixed`;
    notification.style.cssText = 'top: 20px; right: 20px; z-index: 9999; min-width: 300px;';
    notification.innerHTML = `
        <i class="fas fa-${type === 'success' ? 'check-circle' : type === 'error' ? 'exclamation-triangle' : 'info-circle'}"></i>
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
    `;

    document.body.appendChild(notification);

    // Auto remove after 5 seconds
    setTimeout(() => {
        if (notification.parentNode) {
            notification.remove();
        }
    }, 5000);
}

// Make functions globally available
window.loadChannels = loadChannels;
window.openChannelModal = openChannelModal;
window.editChannel = editChannel;
window.authorizeChannel = authorizeChannel;
window.reauthorizeChannel = reauthorizeChannel;
window.deleteChannel = deleteChannel;
