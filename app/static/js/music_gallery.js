/**
 * AI Music Empire - Music Gallery Management
 * Dynamic asset management system for music tracks
 */

// Global state
let currentFilters = {
    status: 'all',
    genre: 'all',
    q: '',
    sort_by: 'newest'
};

// Initialize when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    initializeMusicGallery();
});

function initializeMusicGallery() {
    console.log('Music Gallery initialized');

    // Load initial tracks
    loadTracks();

    // Setup event listeners
    setupEventListeners();
}

function setupEventListeners() {
    // Status filter
    const statusFilter = document.getElementById('statusFilter');
    if (statusFilter) {
        statusFilter.addEventListener('change', function() {
            currentFilters.status = this.value;
            loadTracks();
        });
    }

    // Genre filter
    const genreFilter = document.getElementById('genreFilter');
    if (genreFilter) {
        genreFilter.addEventListener('change', function() {
            currentFilters.genre = this.value;
            loadTracks();
        });
    }

    // Search input
    const searchInput = document.getElementById('searchInput');
    if (searchInput) {
        let searchTimeout;
        searchInput.addEventListener('input', function() {
            clearTimeout(searchTimeout);
            searchTimeout = setTimeout(() => {
                currentFilters.q = this.value.trim();
                loadTracks();
            }, 300);
        });
    }

    // Sort select
    const sortSelect = document.getElementById('sortSelect');
    if (sortSelect) {
        sortSelect.addEventListener('change', function() {
            currentFilters.sort_by = this.value;
            loadTracks();
        });
    }

    // Clear filters button
    const clearFiltersBtn = document.getElementById('clearFiltersBtn');
    if (clearFiltersBtn) {
        clearFiltersBtn.addEventListener('click', clearFilters);
    }

    // Real-time update listeners
    setupRealTimeUpdates();
}

function setupRealTimeUpdates() {
    // Listen for localStorage changes (cross-tab communication)
    window.addEventListener('storage', function(e) {
        if (e.key === 'music_generation_completed') {
            console.log('🎵 Gallery: New tracks generated, refreshing...');
            loadTracks();
        }
    });

    // Listen for custom events (same-tab communication)
    window.addEventListener('musicGenerationCompleted', function(e) {
        console.log('🎵 Gallery: New tracks generated (same tab), refreshing...');
        loadTracks();
    });

    // Periodic refresh to catch any missed updates
    setInterval(() => {
        // Only refresh if page is visible and not currently loading
        if (!document.hidden && !document.querySelector('.spinner-border')) {
            loadTracks();
        }
    }, 30000); // Refresh every 30 seconds
}

async function loadTracks() {
    try {
        // Show loading state
        showLoadingState();

        // Build query string
        const params = new URLSearchParams();
        Object.keys(currentFilters).forEach(key => {
            if (currentFilters[key] && currentFilters[key] !== 'all') {
                params.append(key, currentFilters[key]);
            }
        });

        const url = `/api/music/gallery?${params.toString()}`;
        const response = await fetch(url);
        const data = await response.json();

        if (data.success) {
            updateStatistics(data.stats);
            updateFilters(data.filters);
            renderTracks(data.tracks);
        } else {
            console.error('Failed to load tracks:', data.error);
            showErrorState('Failed to load tracks');
        }
    } catch (error) {
        console.error('Error loading tracks:', error);
        showErrorState('Connection error');
    } finally {
        hideLoadingState();
    }
}

function updateStatistics(stats) {
    // Update statistic cards
    updateStatCard('totalTracksCount', stats.total || 0);
    updateStatCard('availableTracksCount', stats.available || 0);
    updateStatCard('usedTracksCount', stats.used || 0);
    updateStatCard('archivedTracksCount', stats.archived || 0);

    // Update average quality
    const avgQualityElement = document.getElementById('avgQualityScore');
    if (avgQualityElement) {
        avgQualityElement.textContent = (stats.avg_quality || 0).toFixed(2);
    }

    // Update total duration
    const totalDurationElement = document.getElementById('totalDuration');
    if (totalDurationElement) {
        const duration = stats.total_duration || 0;
        const minutes = Math.floor(duration / 60);
        const seconds = Math.floor(duration % 60);
        totalDurationElement.textContent = `${minutes}:${seconds.toString().padStart(2, '0')}`;
    }
}

function updateStatCard(elementId, value) {
    const element = document.getElementById(elementId);
    if (element) {
        element.classList.add('updating');
        element.textContent = value;
        setTimeout(() => {
            element.classList.remove('updating');
        }, 300);
    }
}

function updateFilters(filters) {
    // Update genre filter options
    const genreFilter = document.getElementById('genreFilter');
    if (genreFilter && filters.genres) {
        const currentValue = genreFilter.value;
        genreFilter.innerHTML = '<option value="all">All Genres</option>';

        filters.genres.forEach(genre => {
            const option = document.createElement('option');
            option.value = genre;
            option.textContent = genre;
            if (genre === currentValue) {
                option.selected = true;
            }
            genreFilter.appendChild(option);
        });
    }
}

function renderTracks(tracks) {
    const galleryContainer = document.getElementById('galleryContainer');
    if (!galleryContainer) return;

    // Clear existing content
    galleryContainer.innerHTML = '';

    if (tracks.length === 0) {
        showEmptyState();
        return;
    }

    // Get track template
    const template = document.getElementById('trackCardTemplate');
    if (!template) {
        console.error('Track card template not found');
        return;
    }

    // Render each track
    tracks.forEach(track => {
        const trackCard = createTrackCard(track, template);
        galleryContainer.appendChild(trackCard);
    });
}

function createTrackCard(track, template) {
    const card = template.content.cloneNode(true);

    // Update card content
    const titleElement = card.querySelector('.track-title');
    if (titleElement) titleElement.textContent = track.title || 'Untitled';

    const genreElement = card.querySelector('.track-genre');
    if (genreElement) genreElement.textContent = track.genre || 'Unknown';

    const moodElement = card.querySelector('.track-mood');
    if (moodElement) moodElement.textContent = track.mood || 'Unknown';

    // Status badge
    const statusBadge = card.querySelector('.status-badge');
    if (statusBadge) {
        statusBadge.className = `badge ${getStatusBadgeClass(track.status)}`;
        statusBadge.textContent = track.status.charAt(0).toUpperCase() + track.status.slice(1);
    }

    // Quality score
    const qualityBar = card.querySelector('.quality-bar');
    if (qualityBar) {
        const percentage = (track.quality_score || 0) * 100;
        qualityBar.style.width = `${percentage}%`;
    }

    const qualityText = card.querySelector('.quality-text');
    if (qualityText) {
        qualityText.textContent = `${Math.round((track.quality_score || 0) * 100)}%`;
    }

    // Audio player
    const audioPlayer = card.querySelector('.track-audio');
    if (audioPlayer && track.audio_url) {
        audioPlayer.src = track.audio_url;
    }

    // Action buttons
    const playBtn = card.querySelector('.play-btn');
    if (playBtn) {
        playBtn.onclick = () => playTrack(track.id);
    }

    const prioritizeBtn = card.querySelector('.prioritize-btn');
    if (prioritizeBtn) {
        prioritizeBtn.onclick = () => prioritizeTrack(track.id);
    }

    const archiveBtn = card.querySelector('.archive-btn');
    if (archiveBtn) {
        archiveBtn.onclick = () => archiveTrack(track.id);
    }

    const deleteBtn = card.querySelector('.delete-btn');
    if (deleteBtn) {
        deleteBtn.onclick = () => deleteTrack(track.id);
    }

    return card;
}

function getStatusBadgeClass(status) {
    const classes = {
        'available': 'bg-success',
        'used': 'bg-info',
        'archived': 'bg-secondary',
        'rejected': 'bg-danger'
    };
    return classes[status] || 'bg-secondary';
}

function showLoadingState() {
    const galleryContainer = document.getElementById('galleryContainer');
    if (galleryContainer) {
        galleryContainer.innerHTML = `
            <div class="text-center py-5">
                <div class="spinner-border text-primary" role="status">
                    <span class="visually-hidden">Loading...</span>
                </div>
                <p class="mt-2 text-muted">Loading tracks...</p>
            </div>
        `;
    }
}

function hideLoadingState() {
    // Loading state is cleared when renderTracks is called
}

function showEmptyState() {
    const galleryContainer = document.getElementById('galleryContainer');
    if (galleryContainer) {
        galleryContainer.innerHTML = `
            <div class="text-center py-5">
                <i class="fas fa-music fa-4x text-muted mb-3"></i>
                <h5 class="text-muted">No tracks found</h5>
                <p class="text-muted">Try adjusting your filters or generate some new music</p>
                <a href="/music-generator" class="btn btn-primary">Generate Music</a>
            </div>
        `;
    }
}

function showErrorState(message) {
    const galleryContainer = document.getElementById('galleryContainer');
    if (galleryContainer) {
        galleryContainer.innerHTML = `
            <div class="text-center py-5">
                <i class="fas fa-exclamation-triangle fa-4x text-danger mb-3"></i>
                <h5 class="text-danger">Error</h5>
                <p class="text-muted">${message}</p>
                <button class="btn btn-primary" onclick="loadTracks()">Try Again</button>
            </div>
        `;
    }
}

// Action functions
async function playTrack(trackId) {
    // This is handled by the audio element in the card
    console.log('Playing track:', trackId);
}

async function prioritizeTrack(trackId) {
    if (!confirm('Increase the quality score of this track?')) {
        return;
    }

    try {
        const response = await fetch(`/api/music-queue/${trackId}/prioritize`, {
            method: 'POST'
        });

        const data = await response.json();

        if (data.success) {
            showNotification('Track prioritized successfully', 'success');
            loadTracks(); // Refresh to show updated score
        } else {
            showNotification('Failed to prioritize track', 'error');
        }
    } catch (error) {
        showNotification('Error prioritizing track', 'error');
    }
}

async function archiveTrack(trackId) {
    if (!confirm('Archive this track? It will no longer be available for automation.')) {
        return;
    }

    try {
        const response = await fetch(`/api/music-queue/${trackId}/archive`, {
            method: 'POST'
        });

        const data = await response.json();

        if (data.success) {
            showNotification('Track archived successfully', 'success');
            loadTracks(); // Refresh to remove archived track
        } else {
            showNotification('Failed to archive track', 'error');
        }
    } catch (error) {
        showNotification('Error archiving track', 'error');
    }
}

async function deleteTrack(trackId) {
    if (!confirm('Permanently delete this track? This action cannot be undone.')) {
        return;
    }

    try {
        const response = await fetch(`/api/music-queue/${trackId}`, {
            method: 'DELETE'
        });

        const data = await response.json();

        if (data.success) {
            showNotification('Track deleted successfully', 'success');
            loadTracks(); // Refresh to remove deleted track
        } else {
            showNotification('Failed to delete track', 'error');
        }
    } catch (error) {
        showNotification('Error deleting track', 'error');
    }
}

function clearFilters() {
    // Reset all filters
    currentFilters = {
        status: 'all',
        genre: 'all',
        q: '',
        sort_by: 'newest'
    };

    // Update form elements
    const statusFilter = document.getElementById('statusFilter');
    if (statusFilter) statusFilter.value = 'all';

    const genreFilter = document.getElementById('genreFilter');
    if (genreFilter) genreFilter.value = 'all';

    const searchInput = document.getElementById('searchInput');
    if (searchInput) searchInput.value = '';

    const sortSelect = document.getElementById('sortSelect');
    if (sortSelect) sortSelect.value = 'newest';

    // Reload tracks
    loadTracks();
}

// Notification helper
function showNotification(message, type = 'info') {
    if (window.themeManager) {
        window.themeManager.showNotification(message, type);
    } else {
        console.log(`[${type.toUpperCase()}] ${message}`);
        alert(message);
    }
}

// Video Creation Workflow Variables
let currentVideoStep = 1;
let maxVideoStep = 4;
let videoWorkflowData = {};
let youtubeChannels = [];

// Handle "Generate Video" button click
async function handleGenerateVideoClick(trackId) {
    try {
        // Show loading state
        showNotification('Creating video draft...', 'info');

        // Create video draft
        const response = await fetch('/api/videos/create-draft', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                music_queue_track_id: parseInt(trackId)
            })
        });

        const result = await response.json();

        if (result.success) {
            // Get track data for display
            await loadTrackData(trackId);

            // Open modal and start polling
            openVideoCreationModal();
            startPolling(result.video_id);

            showNotification('Video draft created successfully!', 'success');
        } else {
            showNotification('Failed to create video draft: ' + result.error, 'error');
        }

    } catch (error) {
        console.error('Error creating video draft:', error);
        showNotification('Error creating video draft', 'error');
    }
}

// Load track data for display in modal
async function loadTrackData(trackId) {
    try {
        const response = await fetch(`/api/music-queue/${trackId}`);
        const result = await response.json();

        if (result.success) {
            currentTrackForVideo = result.track;
        }
    } catch (error) {
        console.error('Error loading track data:', error);
    }
}

// Open the video creation modal
function openVideoCreationModal() {
    const modal = new bootstrap.Modal(document.getElementById('videoCreationModal'));
    const content = document.getElementById('videoCreationContent');

    content.innerHTML = `
        <div class="track-preview mb-4">
            <h6>${currentTrackForVideo.title}</h6>
            <p class="text-muted">${currentTrackForVideo.genre} • ${currentTrackForVideo.duration} • ${currentTrackForVideo.isInstrumental ? 'Instrumental' : 'Vocal'}</p>
            ${currentTrackForVideo.audio_url ? `
            <audio controls class="w-100 mb-3" preload="metadata">
                <source src="${currentTrackForVideo.audio_url}" type="audio/mpeg">
            </audio>
            ` : ''}
        </div>

        <!-- Step 1: Generate Album Art -->
        <div class="step-section mb-4" id="step1">
            <h6 class="d-flex align-items-center">
                <span class="badge bg-primary me-2">1</span>
                Generate Album Art (16:9)
            </h6>
            <div class="row">
                <div class="col-md-8">
                    <div class="mb-3">
                        <label class="form-label">Album Art Style</label>
                        <select class="form-select" id="albumArtStyle">
                            <option value="modern">Modern Digital Art</option>
                            <option value="abstract">Abstract Geometric</option>
                            <option value="vintage">Vintage Retro</option>
                            <option value="minimalist">Minimalist</option>
                            <option value="cyberpunk">Cyberpunk</option>
                        </select>
                    </div>
                    <div class="mb-3">
                        <label class="form-label">Custom Prompt (Optional)</label>
                        <textarea class="form-control" id="albumArtPrompt" rows="2"
                                  placeholder="Custom description for album art..."></textarea>
                    </div>
                </div>
                <div class="col-md-4">
                    <div id="albumArtPreview" class="border rounded p-3 text-center bg-light">
                        <i class="fas fa-image fa-2x text-muted mb-2"></i>
                        <p class="mb-0 small text-muted">Album art will appear here</p>
                    </div>
                </div>
            </div>
            <button class="btn btn-outline-primary" onclick="generateAlbumArt()">
                <i class="fas fa-magic me-1"></i>Generate Album Art
            </button>
        </div>

        <!-- Step 2: Generate Metadata -->
        <div class="step-section mb-4" id="step2" style="display: none;">
            <h6 class="d-flex align-items-center">
                <span class="badge bg-info me-2">2</span>
                Generate Video Metadata
            </h6>
            <div class="row">
                <div class="col-md-6">
                    <div class="mb-3">
                        <label class="form-label">Target Audience</label>
                        <select class="form-select" id="targetAudience">
                            <option value="general">General Audience</option>
                            <option value="students">Students & Study</option>
                            <option value="relaxation">Relaxation & Sleep</option>
                            <option value="workout">Fitness & Workout</option>
                            <option value="gaming">Gaming & Focus</option>
                        </select>
                    </div>
                    <div class="mb-3">
                        <label class="form-label">Video Length Style</label>
                        <select class="form-select" id="videoLengthStyle">
                            <option value="short">Short & Sweet</option>
                            <option value="medium">Medium Length</option>
                            <option value="extended">Extended Loop</option>
                        </select>
                    </div>
                </div>
                <div class="col-md-6">
                    <div id="metadataPreview" class="border rounded p-3 bg-light">
                        <h6>Generated Metadata:</h6>
                        <p class="mb-1"><strong>Title:</strong> <span id="previewTitle">-</span></p>
                        <p class="mb-1"><strong>Tags:</strong> <span id="previewTags">-</span></p>
                        <p class="mb-0"><strong>Description:</strong> <span id="previewDescription">-</span></p>
                    </div>
                </div>
            </div>
            <button class="btn btn-outline-info" onclick="generateMetadata()">
                <i class="fas fa-robot me-1"></i>Generate Metadata with AI
            </button>
        </div>

        <!-- Step 3: Video Settings -->
        <div class="step-section mb-4" id="step3" style="display: none;">
            <h6 class="d-flex align-items-center">
                <span class="badge bg-success me-2">3</span>
                Video Creation Settings
            </h6>
            <div class="row">
                <div class="col-md-6">
                    <div class="mb-3">
                        <label class="form-label">Video Style</label>
                        <select class="form-select" id="videoStyle">
                            <option value="album-art">Static Album Art</option>
                            <option value="visualizer">Audio Visualizer</option>
                            <option value="slideshow">Image Slideshow</option>
                        </select>
                    </div>
                    <div class="mb-3">
                        <label class="form-label">Quality</label>
                        <select class="form-select" id="videoQuality">
                            <option value="720p">720p HD</option>
                            <option value="1080p">1080p Full HD</option>
                        </select>
                    </div>
                </div>
                <div class="col-md-6">
                    <div class="mb-3">
                        <label class="form-label">Upload Schedule</label>
                        <select class="form-select" id="uploadSchedule">
                            <option value="immediate">Upload Immediately</option>
                            <option value="scheduled">Schedule for Later</option>
                        </select>
                    </div>
                    <div class="mb-3" id="scheduleTimeSection" style="display: none;">
                        <label class="form-label">Schedule Time</label>
                        <input type="datetime-local" class="form-control" id="scheduleTime">
                    </div>
                </div>
            </div>
        </div>

        <!-- Step 4: YouTube Channel Selection -->
        <div class="step-section mb-4" id="step4" style="display: none;">
            <h6 class="d-flex align-items-center">
                <span class="badge bg-warning me-2">4</span>
                Select YouTube Channel
            </h6>
            <div id="youtubeChannelsList">
                <div class="text-center py-3">
                    <div class="spinner-border spinner-border-sm me-2" role="status"></div>
                    Loading YouTube channels...
                </div>
            </div>
        </div>
    `;

    // Initialize workflow
    initializeVideoWorkflow();

    modal.show();
}

// Initialize video creation workflow
function initializeVideoWorkflow() {
    currentVideoStep = 1;
    videoWorkflowData = {};

    // Reset form elements
    document.getElementById('albumArtStyle').value = 'modern';
    document.getElementById('albumArtPrompt').value = '';
    document.getElementById('targetAudience').value = 'general';
    document.getElementById('videoLengthStyle').value = 'medium';
    document.getElementById('videoStyle').value = 'album-art';
    document.getElementById('videoQuality').value = '1080p';
    document.getElementById('uploadSchedule').value = 'immediate';

    // Show only first step
    for (let i = 1; i <= maxVideoStep; i++) {
        document.getElementById(`step${i}`).style.display = i === 1 ? 'block' : 'none';
    }

    // Reset preview areas
    document.getElementById('albumArtPreview').innerHTML = `
        <i class="fas fa-image fa-2x text-muted mb-2"></i>
        <p class="mb-0 small text-muted">Album art will appear here</p>
    `;
    document.getElementById('previewTitle').textContent = '-';
    document.getElementById('previewTags').textContent = '-';
    document.getElementById('previewDescription').textContent = '-';

    updateStepButtons();
}

// Step Navigation Functions
function nextStep() {
    if (currentVideoStep < maxVideoStep) {
        // Validate current step before proceeding
        if (validateCurrentStep()) {
            hideCurrentStep();
            currentVideoStep++;
            showCurrentStep();
            updateStepButtons();
        }
    }
}

function previousStep() {
    if (currentVideoStep > 1) {
        hideCurrentStep();
        currentVideoStep--;
        showCurrentStep();
        updateStepButtons();
    }
}

function showCurrentStep() {
    document.getElementById(`step${currentVideoStep}`).style.display = 'block';

    // Load data for specific steps
    if (currentVideoStep === 4) {
        loadYouTubeChannels();
    }
}

function hideCurrentStep() {
    document.getElementById(`step${currentVideoStep}`).style.display = 'none';
}

function updateStepButtons() {
    const prevBtn = document.getElementById('prevStep');
    const nextBtn = document.getElementById('nextStep');
    const createBtn = document.getElementById('createVideoBtn');
    const uploadBtn = document.getElementById('uploadVideoBtn');

    prevBtn.style.display = currentVideoStep > 1 ? 'inline-block' : 'none';

    if (currentVideoStep === 3) {
        nextBtn.style.display = 'none';
        createBtn.style.display = 'inline-block';
        uploadBtn.style.display = 'none';
    } else if (currentVideoStep === 4) {
        nextBtn.style.display = 'none';
        createBtn.style.display = 'none';
        uploadBtn.style.display = 'inline-block';
    } else {
        nextBtn.style.display = 'inline-block';
        createBtn.style.display = 'none';
        uploadBtn.style.display = 'none';
    }
}

function validateCurrentStep() {
    if (currentVideoStep === 1) {
        return videoWorkflowData.albumArt && videoWorkflowData.albumArt.success;
    } else if (currentVideoStep === 2) {
        return videoWorkflowData.metadata && videoWorkflowData.metadata.title;
    }
    return true;
}

// Step 1: Album Art Generation
function generateAlbumArt() {
    const track = currentTrackForVideo;
    const style = document.getElementById('albumArtStyle').value;
    const customPrompt = document.getElementById('albumArtPrompt').value;

    // Build prompt for album art
    let prompt = `16:9 aspect ratio album cover art for "${track.title}", ${track.genre} genre music, ${style} style`;
    if (customPrompt) {
        prompt += `, ${customPrompt}`;
    }

    // Show loading in preview
    const preview = document.getElementById('albumArtPreview');
    preview.innerHTML = `
        <div class="spinner-border text-primary mb-2" role="status"></div>
        <p class="mb-0 small">Generating album art...</p>
    `;

    // Call image generation API
    fetch('/api/video/generate-image', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        credentials: 'same-origin',
        body: JSON.stringify({
            prompt: prompt,
            aspect_ratio: '16:9',
            style: style
        })
    })
    .then(response => response.json())
    .then(data => {
        if (data.success && data.image_url) {
            // Success with image URL
            videoWorkflowData.albumArt = {
                success: true,
                image_url: data.image_url,
                image_id: data.image_id,
                status: 'completed'
            };

            preview.innerHTML = `
                <img src="${data.image_url}" class="img-fluid rounded" alt="Generated Album Art">
                <p class="mb-0 small text-success mt-2">✅ Album art generated successfully!</p>
                <p class="mb-0 small text-muted">Using ${data.model_used || 'AI'} model</p>
            `;

            // Automatically show next step
            showNextStep();
        } else {
            preview.innerHTML = `
                <i class="fas fa-exclamation-triangle fa-2x text-danger mb-2"></i>
                <p class="mb-0 small text-danger">Generation failed: ${data.error || 'Unknown error'}</p>
                <button class="btn btn-sm btn-outline-primary mt-2" onclick="generateAlbumArt()">
                    Try Again
                </button>
            `;
        }
    })
    .catch(error => {
        console.error('Error:', error);
        preview.innerHTML = `
            <i class="fas fa-exclamation-triangle fa-2x text-danger mb-2"></i>
            <p class="mb-0 small text-danger">Connection error</p>
        `;
        Swal.fire('Error', 'Network error occurred', 'error');
    });
}

// Show next step in video workflow
function showNextStep() {
    // Show step 2 after album art is generated
    const step2 = document.getElementById('step2');
    if (step2) {
        step2.style.display = 'block';

        // Scroll to step 2
        step2.scrollIntoView({
            behavior: 'smooth',
            block: 'start'
        });

        console.log('✅ Showing Step 2: Generate Metadata');
    }
}

// Step 2: Metadata Generation
function generateMetadata() {
    const track = currentTrackForVideo;
    const audience = document.getElementById('targetAudience').value;
    const lengthStyle = document.getElementById('videoLengthStyle').value;

    // Show loading
    document.getElementById('previewTitle').textContent = 'Generating...';
    document.getElementById('previewTags').textContent = 'Generating...';
    document.getElementById('previewDescription').textContent = 'Generating...';

    // Call metadata generation API
    fetch('/api/video/generate-metadata', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        credentials: 'same-origin',
        body: JSON.stringify({
            track_title: track.title,
            genre: track.genre,
            mood: track.mood,
            is_instrumental: track.isInstrumental,
            target_audience: audience,
            length_style: lengthStyle,
            prompt_used: track.promptUsed
        })
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            videoWorkflowData.metadata = data.metadata;
            document.getElementById('previewTitle').textContent = data.metadata.title;
            document.getElementById('previewTags').textContent = data.metadata.tags.join(', ');
            document.getElementById('previewDescription').textContent = data.metadata.description.substring(0, 100) + '...';
        } else {
            Swal.fire('Error', data.error || 'Failed to generate metadata', 'error');
        }
    })
    .catch(error => {
        console.error('Error:', error);
        Swal.fire('Error', 'Network error occurred', 'error');
    });
}

// Step 4: Load YouTube Channels
function loadYouTubeChannels() {
    const channelsList = document.getElementById('youtubeChannelsList');

    fetch('/api/youtube/channels/list', {
        credentials: 'same-origin'
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            youtubeChannels = data.channels;
            renderYouTubeChannels(data.channels);
        } else {
            channelsList.innerHTML = `
                <div class="alert alert-warning">
                    <h6>No YouTube Channels Found</h6>
                    <p>You need to set up at least one YouTube channel to upload videos.</p>
                    <a href="/youtube-channels" class="btn btn-primary btn-sm">
                        <i class="fas fa-plus me-1"></i>Add YouTube Channel
                    </a>
                </div>
            `;
        }
    })
    .catch(error => {
        channelsList.innerHTML = `
            <div class="alert alert-danger">
                <h6>Error Loading Channels</h6>
                <p>Failed to load YouTube channels. Please try again.</p>
            </div>
        `;
    });
}

function renderYouTubeChannels(channels) {
    const channelsList = document.getElementById('youtubeChannelsList');

    if (channels.length === 0) {
        channelsList.innerHTML = `
            <div class="alert alert-info">
                <h6>No Channels Available</h6>
                <p>Create a YouTube channel to upload videos.</p>
                <a href="/youtube-channels" class="btn btn-primary btn-sm">
                    <i class="fas fa-plus me-1"></i>Setup YouTube Channel
                </a>
            </div>
        `;
        return;
    }

    const channelsHtml = channels.map(channel => `
        <div class="form-check border rounded p-3 mb-3">
            <input class="form-check-input" type="radio" name="selectedChannel"
                   id="channel_${channel.id}" value="${channel.id}">
            <label class="form-check-label w-100" for="channel_${channel.id}">
                <div class="d-flex justify-content-between align-items-center">
                    <div>
                        <h6 class="mb-1">${channel.channel_name}</h6>
                        <small class="text-muted">${channel.style || 'General'} • ${channel.subscribers || 0} subscribers</small>
                    </div>
                    <div class="text-end">
                        <small class="text-muted">Schedule: ${channel.upload_schedule || 'Daily'}</small>
                    </div>
                </div>
            </label>
        </div>
    `).join('');

    channelsList.innerHTML = channelsHtml;
}

// Export functions for global access
window.MusicGallery = {
    loadTracks,
    clearFilters,
    prioritizeTrack,
    archiveTrack,
    deleteTrack,
    handleGenerateVideoClick,
    nextStep,
    previousStep,
    generateAlbumArt,
    generateMetadata,
    loadYouTubeChannels
};
