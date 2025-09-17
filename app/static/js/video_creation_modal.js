// Video Creation Modal JavaScript
// Handles the multi-step video generation workflow

let currentVideoId = null;
let pollingInterval = null;
let selectedTrackData = null;

// Initialize modal when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    initializeModalHandlers();
});

// Initialize all event handlers for the modal
function initializeModalHandlers() {
    // Generate Video button click handlers
    document.addEventListener('click', function(e) {
        if (e.target.classList.contains('generate-video-btn') || e.target.closest('.generate-video-btn')) {
            const button = e.target.classList.contains('generate-video-btn') ? e.target : e.target.closest('.generate-video-btn');
            const trackId = button.getAttribute('data-track-id');
            if (trackId) {
                handleGenerateVideoClick(trackId);
            }
        }
    });

    // Modal form submissions
    const imageForm = document.getElementById('imageGenerationForm');
    if (imageForm) {
        imageForm.addEventListener('submit', handleImageGeneration);
    }

    const videoForm = document.getElementById('videoCreationForm');
    if (videoForm) {
        videoForm.addEventListener('submit', handleVideoCreation);
    }

    // Navigation buttons
    const nextBtn = document.getElementById('nextBtn');
    if (nextBtn) {
        nextBtn.addEventListener('click', handleNextStep);
    }

    const backBtn = document.getElementById('backBtn');
    if (backBtn) {
        backBtn.addEventListener('click', handleBackStep);
    }

    // Retry buttons
    const retryImageBtn = document.getElementById('retryImageBtn');
    if (retryImageBtn) {
        retryImageBtn.addEventListener('click', retryImageGeneration);
    }

    const retryVideoBtn = document.getElementById('retryVideoBtn');
    if (retryVideoBtn) {
        retryVideoBtn.addEventListener('click', retryVideoCreation);
    }

    // Upload button
    const uploadToYoutubeBtn = document.getElementById('uploadToYoutubeBtn');
    if (uploadToYoutubeBtn) {
        uploadToYoutubeBtn.addEventListener('click', handleUploadToYouTube);
    }

    // View in gallery button
    const viewInGalleryBtn = document.getElementById('viewInGalleryBtn');
    if (viewInGalleryBtn) {
        viewInGalleryBtn.addEventListener('click', handleViewInGallery);
    }
}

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
            currentVideoId = result.video_id;

            // Get track data for display
            await loadTrackData(trackId);

            // Open modal and start polling
            openVideoCreationModal();
            startPolling(currentVideoId);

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
            selectedTrackData = result.track;
            updateTrackDisplay();
        }
    } catch (error) {
        console.error('Error loading track data:', error);
    }
}

// Update track display in modal
function updateTrackDisplay() {
    if (!selectedTrackData) return;

    const titleElement = document.getElementById('selectedTrackTitle');
    const genreElement = document.getElementById('selectedTrackGenre');
    const audioElement = document.getElementById('trackPreview');

    if (titleElement) titleElement.textContent = selectedTrackData.title;
    if (genreElement) genreElement.textContent = `${selectedTrackData.genre} • ${selectedTrackData.mood}`;
    if (audioElement && selectedTrackData.audio_url) {
        audioElement.src = selectedTrackData.audio_url;
    }
}

// Open the video creation modal
function openVideoCreationModal() {
    const modal = new bootstrap.Modal(document.getElementById('videoCreationModal'));
    modal.show();

    // Reset modal to step 1
    showStep(1);
    updateProgress(0, 'Initializing...');
}

// Start polling for status updates
function startPolling(videoId) {
    // Clear any existing polling
    if (pollingInterval) {
        clearInterval(pollingInterval);
    }

    // Start new polling every 3 seconds
    pollingInterval = setInterval(async () => {
        try {
            const response = await fetch(`/api/video-status/${videoId}`);
            const result = await response.json();

            if (result.success) {
                updateModalUI(result.video);
            }
        } catch (error) {
            console.error('Error polling status:', error);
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

// Update modal UI based on video status
function updateModalUI(videoData) {
    const status = videoData.status;

    switch (status) {
        case 'draft':
            showStep(1);
            updateProgress(0, 'Ready to generate image');
            enableImageGeneration();
            break;

        case 'generating_image':
            showStep(1);
            updateProgress(25, 'Generating image...');
            disableImageGeneration();
            showImageLoading();
            break;

        case 'image_ready':
            showStep(1);
            updateProgress(50, 'Image generated successfully!');
            hideImageLoading();
            showGeneratedImage(videoData.image_url);
            enableNextStep();
            break;

        case 'image_failed':
            showStep(1);
            updateProgress(25, 'Image generation failed');
            hideImageLoading();
            showImageError(videoData.partial_results?.image_error);
            break;

        case 'creating_video':
            showStep(2);
            updateProgress(75, 'Creating video file...');
            disableVideoCreation();
            showVideoLoading();
            break;

        case 'video_ready':
            showStep(2);
            updateProgress(100, 'Video created successfully!');
            hideVideoLoading();
            showCompletedVideo(videoData);
            enableFinalStep();
            stopPolling(); // Stop polling when complete
            break;

        case 'video_failed':
            showStep(2);
            updateProgress(75, 'Video creation failed');
            hideVideoLoading();
            showVideoError();
            break;

        default:
            console.log('Unknown status:', status);
    }
}

// Handle image generation form submission
async function handleImageGeneration(e) {
    e.preventDefault();

    const prompt = document.getElementById('imagePrompt').value.trim();
    const style = document.getElementById('imageStyle').value;

    if (!prompt) {
        showNotification('Please enter an image prompt', 'warning');
        return;
    }

    try {
        const response = await fetch(`/api/videos/${currentVideoId}/generate-image`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                prompt: prompt,
                style: style
            })
        });

        const result = await response.json();

        if (result.success) {
            showNotification('Image generation started!', 'success');
        } else {
            showNotification('Failed to start image generation: ' + result.error, 'error');
        }

    } catch (error) {
        console.error('Error starting image generation:', error);
        showNotification('Error starting image generation', 'error');
    }
}

// Handle video creation form submission
async function handleVideoCreation(e) {
    e.preventDefault();

    const duration = document.getElementById('videoDuration').value;
    const style = document.getElementById('videoStyle').value;

    try {
        const response = await fetch(`/api/videos/${currentVideoId}/create-video-file`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                duration: duration,
                style: style
            })
        });

        const result = await response.json();

        if (result.success) {
            showNotification('Video creation started!', 'success');
        } else {
            showNotification('Failed to start video creation: ' + result.error, 'error');
        }

    } catch (error) {
        console.error('Error starting video creation:', error);
        showNotification('Error starting video creation', 'error');
    }
}

// Retry image generation
function retryImageGeneration() {
    const imageForm = document.getElementById('imageGenerationForm');
    if (imageForm) {
        imageForm.dispatchEvent(new Event('submit'));
    }
}

// Retry video creation
function retryVideoCreation() {
    const videoForm = document.getElementById('videoCreationForm');
    if (videoForm) {
        videoForm.dispatchEvent(new Event('submit'));
    }
}

// Handle next step navigation
function handleNextStep() {
    const currentStep = getCurrentStep();

    if (currentStep === 1) {
        showStep(2);
        updateProgress(50, 'Ready to create video');
    } else if (currentStep === 2) {
        showStep(3);
        updateProgress(100, 'Video complete!');
    }
}

// Handle back step navigation
function handleBackStep() {
    const currentStep = getCurrentStep();

    if (currentStep === 2) {
        showStep(1);
        updateProgress(25, 'Image step');
    } else if (currentStep === 3) {
        showStep(2);
        updateProgress(75, 'Video step');
    }
}

// Handle upload to YouTube
function handleUploadToYouTube() {
    showNotification('Upload to YouTube feature coming soon!', 'info');
    // TODO: Implement YouTube upload functionality
}

// Handle view in gallery
function handleViewInGallery() {
    // Close modal
    const modal = bootstrap.Modal.getInstance(document.getElementById('videoCreationModal'));
    if (modal) {
        modal.hide();
    }

    // Navigate to video gallery
    window.location.href = '/video-gallery';
}

// UI Helper Functions
function showStep(stepNumber) {
    // Hide all steps
    document.querySelectorAll('.step-content').forEach(step => {
        step.style.display = 'none';
    });

    // Show target step
    const targetStep = document.getElementById(`step${stepNumber}`);
    if (targetStep) {
        targetStep.style.display = 'block';
    }

    // Update step indicator
    updateStepIndicator(stepNumber);

    // Update navigation buttons
    updateNavigationButtons(stepNumber);
}

function getCurrentStep() {
    const visibleStep = document.querySelector('.step-content[style*="display: block"]');
    if (visibleStep) {
        const stepId = visibleStep.id;
        return parseInt(stepId.replace('step', ''));
    }
    return 1;
}

function updateStepIndicator(stepNumber) {
    const stepText = document.getElementById('progressStep');
    if (stepText) {
        stepText.textContent = `Step ${stepNumber} of 3`;
    }
}

function updateProgress(percent, text) {
    const progressBar = document.getElementById('videoCreationProgress');
    const progressText = document.getElementById('progressText');

    if (progressBar) {
        progressBar.style.width = `${percent}%`;
    }

    if (progressText) {
        progressText.textContent = text;
    }
}

function updateNavigationButtons(stepNumber) {
    const backBtn = document.getElementById('backBtn');
    const nextBtn = document.getElementById('nextBtn');

    if (backBtn) {
        backBtn.style.display = stepNumber > 1 ? 'inline-block' : 'none';
    }

    if (nextBtn) {
        nextBtn.style.display = stepNumber < 3 ? 'inline-block' : 'none';
    }
}

function enableImageGeneration() {
    const generateBtn = document.getElementById('generateImageBtn');
    const retryBtn = document.getElementById('retryImageBtn');

    if (generateBtn) generateBtn.disabled = false;
    if (retryBtn) retryBtn.style.display = 'none';
}

function disableImageGeneration() {
    const generateBtn = document.getElementById('generateImageBtn');
    if (generateBtn) generateBtn.disabled = true;
}

function enableNextStep() {
    const nextBtn = document.getElementById('nextBtn');
    if (nextBtn) nextBtn.disabled = false;
}

function disableVideoCreation() {
    const createBtn = document.getElementById('createVideoBtn');
    if (createBtn) createBtn.disabled = true;
}

function enableFinalStep() {
    const uploadBtn = document.getElementById('uploadToYoutubeBtn');
    const viewBtn = document.getElementById('viewInGalleryBtn');

    if (uploadBtn) uploadBtn.style.display = 'inline-block';
    if (viewBtn) viewBtn.style.display = 'inline-block';
}

function showImageLoading() {
    const placeholder = document.getElementById('imagePlaceholder');
    const preview = document.getElementById('imagePreview');

    if (placeholder) placeholder.innerHTML = '<i class="fas fa-spinner fa-spin fa-3x text-primary"></i><p class="text-muted mt-2">Generating image...</p>';
    if (preview) preview.style.display = 'none';
}

function hideImageLoading() {
    const placeholder = document.getElementById('imagePlaceholder');
    if (placeholder) placeholder.innerHTML = '<i class="fas fa-image fa-3x text-muted"></i><p class="text-muted">Image will appear here</p>';
}

function showGeneratedImage(imageUrl) {
    const preview = document.getElementById('imagePreview');
    const img = document.getElementById('generatedImage');

    if (img && imageUrl) {
        img.src = imageUrl;
        if (preview) preview.style.display = 'block';
    }
}

function showImageError(errorMessage) {
    const placeholder = document.getElementById('imagePlaceholder');
    const retryBtn = document.getElementById('retryImageBtn');

    if (placeholder) {
        placeholder.innerHTML = `
            <i class="fas fa-exclamation-triangle fa-3x text-danger"></i>
            <p class="text-danger mt-2">Image generation failed</p>
            <small class="text-muted">${errorMessage || 'Unknown error'}</small>
        `;
    }

    if (retryBtn) retryBtn.style.display = 'inline-block';
}

function showVideoLoading() {
    const createBtn = document.getElementById('createVideoBtn');
    if (createBtn) {
        createBtn.innerHTML = '<i class="fas fa-spinner fa-spin me-2"></i>Creating Video...';
        createBtn.disabled = true;
    }
}

function hideVideoLoading() {
    const createBtn = document.getElementById('createVideoBtn');
    if (createBtn) {
        createBtn.innerHTML = '<i class="fas fa-play me-2"></i>Create Video';
        createBtn.disabled = false;
    }
}

function showVideoError() {
    const retryBtn = document.getElementById('retryVideoBtn');
    if (retryBtn) retryBtn.style.display = 'inline-block';
}

function showCompletedVideo(videoData) {
    const preview = document.getElementById('finalVideoPreview');
    const title = document.getElementById('finalVideoTitle');
    const duration = document.getElementById('finalVideoDuration');
    const created = document.getElementById('finalVideoCreated');

    if (preview && videoData.video_path) {
        preview.src = videoData.video_path;
    }

    if (title) title.textContent = selectedTrackData?.title || 'Generated Video';
    if (duration) duration.textContent = 'Duration: 1:00'; // TODO: Get actual duration
    if (created) created.textContent = new Date().toLocaleDateString();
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

// Cleanup when modal is closed
document.addEventListener('hidden.bs.modal', function(e) {
    if (e.target.id === 'videoCreationModal') {
        stopPolling();
        currentVideoId = null;
        selectedTrackData = null;
    }
});

// Make functions globally available
window.handleGenerateVideoClick = handleGenerateVideoClick;
window.startPolling = startPolling;
window.updateModalUI = updateModalUI;
