/**
 * AI Music Empire - Music Generator Frontend
 * Handles music generation UI, progressive loading, and real-time updates
 */

// Global state
let currentVideoId = null;
let pollingInterval = null;
let genresData = {};
let channelsData = [];

// Initialize when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    initializeGenerator();
});

function initializeGenerator() {
    // Load initial data
    loadGenres();
    loadChannels();

    // Setup mode switching
    setupModeSwitching();

    // Setup form validation
    setupFormValidation();

    console.log('Music Generator initialized');
}

// Load genres from API
async function loadGenres() {
    try {
        const response = await fetch('/api/genres');
        const data = await response.json();

        if (data.genres) {
            genresData = data.genres;
            populateGenreSelect();
            populateMoodSelect();
        }
    } catch (error) {
        console.error('Error loading genres:', error);
        showNotification('Failed to load genres', 'error');
    }
}

// Load channels from API
async function loadChannels() {
    try {
        const response = await fetch('/api/active-channels');
        const data = await response.json();

        if (data.success) {
            channelsData = data.channels;
            populateChannelSelects();
        } else {
            console.error('Failed to load channels:', data.error);
        }
    } catch (error) {
        console.error('Error loading channels:', error);
        showNotification('Failed to load channels', 'error');
    }
}

// Populate genre select
function populateGenreSelect() {
    const genreSelect = document.getElementById('genreSelect');
    genreSelect.innerHTML = '<option value="">Select genre...</option>';

    Object.entries(genresData).forEach(([key, genre]) => {
        const option = document.createElement('option');
        option.value = key;
        option.textContent = genre.name;
        genreSelect.appendChild(option);
    });
}

// Populate mood select
function populateMoodSelect() {
    const moodSelect = document.getElementById('moodSelect');
    moodSelect.innerHTML = '<option value="">Select mood...</option>';

    // Assuming genres.json has moods array
    if (window.genresData && window.genresData.moods) {
        window.genresData.moods.forEach(mood => {
            const option = document.createElement('option');
            option.value = mood.toLowerCase();
            option.textContent = mood;
            moodSelect.appendChild(option);
        });
    }
}

// Populate channel selects
function populateChannelSelects() {
    const simpleChannel = document.getElementById('simpleChannel');
    const customChannel = document.getElementById('customChannel');

    [simpleChannel, customChannel].forEach(select => {
        select.innerHTML = '<option value="">Select channel...</option>';
        channelsData.forEach(channel => {
            const option = document.createElement('option');
            option.value = channel.id;
            option.textContent = channel.name;
            select.appendChild(option);
        });
    });
}

// Setup mode switching
function setupModeSwitching() {
    const modeRadios = document.querySelectorAll('input[name="mode"]');
    const modePanels = document.querySelectorAll('.mode-panel');

    modeRadios.forEach(radio => {
        radio.addEventListener('change', function() {
            // Hide all panels
            modePanels.forEach(panel => panel.classList.add('d-none'));

            // Show selected panel
            const selectedPanel = document.getElementById(this.id + 'Panel');
            if (selectedPanel) {
                selectedPanel.classList.remove('d-none');
            }
        });
    });
}

// Setup form validation
function setupFormValidation() {
    // Genre change handler
    document.getElementById('genreSelect').addEventListener('change', function() {
        updateSubgenres(this.value);
    });
}

// Update subgenres based on selected genre
function updateSubgenres(genreKey) {
    const subgenreSelect = document.getElementById('subgenreSelect');
    subgenreSelect.innerHTML = '<option value="">Select subgenre...</option>';

    if (genreKey && genresData[genreKey] && genresData[genreKey].subgenres) {
        genresData[genreKey].subgenres.forEach(subgenre => {
            const option = document.createElement('option');
            option.value = subgenre.toLowerCase().replace(/\s+/g, '-');
            option.textContent = subgenre;
            subgenreSelect.appendChild(option);
        });
    }
}

// Start generation process
async function startGeneration(mode) {
    try {
        // Validate form
        if (!validateGenerationForm(mode)) {
            return;
        }

        // Collect form data
        const formData = collectFormData(mode);

        // Show loading state
        setGenerationLoading(true);

        // Make API request to music generator endpoint
        const response = await fetch('/api/music/generate', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(formData)
        });

        const data = await response.json();

        if (response.ok && data.task_id) {
            currentVideoId = data.task_id;
            showGenerationInterface();
            startPolling(data.task_id);
            showNotification('Music generation started!', 'success');

            // Notify gallery about new generation
            notifyGalleryNewGeneration(data.task_id);
        } else {
            throw new Error(data.error || 'Generation failed');
        }

    } catch (error) {
        console.error('Generation error:', error);
        showNotification('Generation failed: ' + error.message, 'error');
        setGenerationLoading(false);
    }
}

// Validate generation form
function validateGenerationForm(mode) {
    let isValid = true;
    let prompt = '';
    let channelId = '';

    if (mode === 'simple') {
        prompt = document.getElementById('simplePrompt').value.trim();
        channelId = document.getElementById('simpleChannel').value;

        if (!prompt) {
            showNotification('Please enter a music description', 'warning');
            isValid = false;
        }
    } else if (mode === 'custom') {
        prompt = document.getElementById('customPrompt').value.trim();
        channelId = document.getElementById('customChannel').value;

        if (!prompt) {
            showNotification('Please enter a music description', 'warning');
            isValid = false;
        }
    }

    if (!channelId) {
        showNotification('Please select a YouTube channel', 'warning');
        isValid = false;
    }

    return isValid;
}

// Collect form data
function collectFormData(mode) {
    const data = {
        mode: mode,
        channel_id: 1 // Default for now
    };

    if (mode === 'simple') {
        data.prompt = document.getElementById('simplePrompt').value.trim();
        data.channel_id = parseInt(document.getElementById('simpleChannel').value);
    } else if (mode === 'custom') {
        let prompt = document.getElementById('customPrompt').value.trim();
        const genre = document.getElementById('genreSelect').value;
        const subgenre = document.getElementById('subgenreSelect').value;
        const mood = document.getElementById('moodSelect').value;

        // Build enhanced prompt
        if (genre && genresData[genre]) {
            prompt += ` in ${genresData[genre].name} style`;
        }
        if (subgenre) {
            prompt += ` with ${subgenre} elements`;
        }
        if (mood) {
            prompt += `, ${mood} mood`;
        }

        data.prompt = prompt;
        data.channel_id = parseInt(document.getElementById('customChannel').value);
        data.genre = genre;
        data.subgenre = subgenre;
        data.mood = mood;
    }

    return data;
}

// Set generation loading state
function setGenerationLoading(loading) {
    const buttons = document.querySelectorAll('button[onclick*="startGeneration"]');
    buttons.forEach(button => {
        button.disabled = loading;
        if (loading) {
            button.innerHTML = '<i class="fas fa-spinner fa-spin me-2"></i>Generating...';
        } else {
            button.innerHTML = button.innerHTML.replace(
                '<i class="fas fa-spinner fa-spin me-2"></i>Generating...',
                '<i class="fas fa-play me-2"></i>Generate Music'
            );
        }
    });
}

// Show generation interface
function showGenerationInterface() {
    document.getElementById('emptyState').classList.add('d-none');
    document.getElementById('tracksContainer').classList.remove('d-none');
    document.getElementById('generationStatus').classList.remove('d-none');

    // Create track placeholders
    createTrackPlaceholders();
}

// Create track placeholders
function createTrackPlaceholders() {
    const tracksRow = document.getElementById('tracksRow');
    tracksRow.innerHTML = '';

    // Create 2 placeholders
    for (let i = 0; i < 2; i++) {
        const template = document.getElementById('trackPlaceholderTemplate');
        const clone = template.content.cloneNode(true);
        clone.querySelector('.card').setAttribute('data-track-index', i);
        tracksRow.appendChild(clone);
    }
}

// Notify gallery about new generation
function notifyGalleryNewGeneration(taskId) {
    // Send notification to gallery if it's open in another tab/window
    if (window.localStorage) {
        const notification = {
            type: 'new_generation',
            taskId: taskId,
            timestamp: Date.now()
        };
        localStorage.setItem('music_generation_notification', JSON.stringify(notification));

        // Also dispatch custom event for same-tab updates
        window.dispatchEvent(new CustomEvent('musicGenerationStarted', {
            detail: { taskId: taskId }
        }));
    }
}

// Start polling for status updates
function startPolling(taskId) {
    if (pollingInterval) {
        clearInterval(pollingInterval);
    }

    pollingInterval = setInterval(async () => {
        try {
            const response = await fetch(`/api/music/status/${taskId}`);
            const data = await response.json();

            if (response.ok) {
                updateGenerationStatus(data);
                updateTracks(data);

                // Notify gallery of progress updates
                notifyGalleryProgress(taskId, data);

                // Stop polling if complete
                if (data.status === 'completed' ||
                    data.status === 'failed') {
                    stopPolling();

                    // Notify gallery of completion
                    if (data.status === 'completed' && data.result && data.result.tracks) {
                        notifyGalleryCompletion(data.result.tracks);
                    }
                }
            }
        } catch (error) {
            console.error('Polling error:', error);
        }
    }, 3000);
}

// Stop polling
function stopPolling() {
    if (pollingInterval) {
        clearInterval(pollingInterval);
        pollingInterval = null;
    }
}

// Update generation status
function updateGenerationStatus(data) {
    const statusElement = document.getElementById('generationStatus');
    const badge = statusElement.querySelector('.badge');

    if (badge) {
        badge.textContent = formatStatus(data.status);
        badge.className = `badge ${getStatusClass(data.status)}`;
    }
}

// Update tracks with progressive loading
function updateTracks(data) {
    if (data.partial_results_json) {
        try {
            const partialResults = JSON.parse(data.partial_results_json);

            if (partialResults.tracks && Array.isArray(partialResults.tracks)) {
                partialResults.tracks.forEach((track, index) => {
                    if (track.streamAudioUrl) {
                        replacePlaceholderWithPlayer(index, track);
                    }
                });
            }
        } catch (error) {
            console.error('Error parsing partial results:', error);
        }
    }

    // If generation is complete, update with final URLs
    if (data.status === 'video_ready' || data.status === 'uploaded') {
        if (data.audio_url) {
            // Update players with final URLs
            updatePlayersWithFinalUrls(data);
        }
    }
}

// Replace placeholder with actual player
function replacePlaceholderWithPlayer(index, track) {
    const tracksRow = document.getElementById('tracksRow');
    const placeholders = tracksRow.querySelectorAll('.card[data-track-index]');

    if (placeholders[index]) {
        const template = document.getElementById('trackPlayerTemplate');
        const clone = template.content.cloneNode(true);

        // Update player data
        const titleElement = clone.querySelector('[data-track-title]');
        const audioElement = clone.querySelector('[data-audio-src]');

        if (titleElement) {
            titleElement.textContent = track.title || `Track ${index + 1}`;
        }

        if (audioElement) {
            audioElement.src = track.streamAudioUrl;
            audioElement.setAttribute('data-audio-src', track.streamAudioUrl);
        }

        // Replace placeholder
        placeholders[index].parentNode.replaceChild(clone, placeholders[index]);
    }
}

// Update players with final URLs
function updatePlayersWithFinalUrls(data) {
    const players = document.querySelectorAll('audio[data-audio-src]');
    players.forEach((player, index) => {
        if (data.audio_url) {
            player.src = data.audio_url;
        }
    });
}

// Download track
function downloadTrack(button) {
    const audioElement = button.closest('.card').querySelector('audio');
    if (audioElement && audioElement.src) {
        const link = document.createElement('a');
        link.href = audioElement.src;
        link.download = 'ai-generated-music.mp3';
        link.click();
    }
}

// Create video from track
function createVideo(button) {
    const card = button.closest('.card');
    const audioSrc = card.querySelector('audio').src;

    if (audioSrc && currentVideoId) {
        // For now, just show notification
        showNotification('Video creation started!', 'info');

        // In a real implementation, this would trigger video creation
        // fetch(`/videos/${currentVideoId}/create-video`, { method: 'POST' })
    }
}

// Format status for display
function formatStatus(status) {
    const statusMap = {
        'pending': 'Initializing...',
        'generating_assets': 'Generating Assets...',
        'assets_ready': 'Assets Ready',
        'creating_video': 'Creating Video...',
        'video_ready': 'Video Ready',
        'uploading': 'Uploading...',
        'uploaded': 'Uploaded!',
        'asset_generation_failed': 'Generation Failed',
        'video_creation_failed': 'Video Creation Failed',
        'upload_failed': 'Upload Failed'
    };

    return statusMap[status] || status;
}

// Get status CSS class
function getStatusClass(status) {
    const classMap = {
        'pending': 'bg-secondary',
        'generating_assets': 'bg-info',
        'assets_ready': 'bg-info',
        'creating_video': 'bg-warning',
        'video_ready': 'bg-success',
        'uploading': 'bg-primary',
        'uploaded': 'bg-success',
        'asset_generation_failed': 'bg-danger',
        'video_creation_failed': 'bg-danger',
        'upload_failed': 'bg-danger'
    };

    return classMap[status] || 'bg-secondary';
}

// Notification helper
function showNotification(message, type = 'info') {
    if (window.themeManager) {
        window.themeManager.showNotification(message, type);
    } else {
        alert(message);
    }
}

// Notify gallery of progress updates
function notifyGalleryProgress(taskId, data) {
    if (window.localStorage) {
        const notification = {
            type: 'generation_progress',
            taskId: taskId,
            status: data.status,
            progress: data.progress || 0,
            timestamp: Date.now()
        };
        localStorage.setItem('music_generation_progress', JSON.stringify(notification));

        // Also dispatch custom event for same-tab updates
        window.dispatchEvent(new CustomEvent('musicGenerationProgress', {
            detail: { taskId: taskId, status: data.status, progress: data.progress || 0 }
        }));
    }
}

// Notify gallery of completion
function notifyGalleryCompletion(tracks) {
    if (window.localStorage) {
        const notification = {
            type: 'generation_completed',
            tracks: tracks,
            timestamp: Date.now()
        };
        localStorage.setItem('music_generation_completed', JSON.stringify(notification));

        // Also dispatch custom event for same-tab updates
        window.dispatchEvent(new CustomEvent('musicGenerationCompleted', {
            detail: { tracks: tracks }
        }));
    }
}

// Cleanup on page unload
window.addEventListener('beforeunload', function() {
    stopPolling();
});
