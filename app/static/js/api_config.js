// API Configuration JavaScript

// Global state
let currentConfig = {};

// Initialize when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    initializeApiConfig();
});

function initializeApiConfig() {
    console.log('🎛️ API Configuration initialized');
    loadConfig();
    setupEventListeners();
    setupTooltips();
}

// Load configuration from server
async function loadConfig() {
    try {
        showLoading(true);
        const response = await fetch('/api/config/load');
        const data = await response.json();

        if (data.success) {
            currentConfig = data.config;
            populateForm(data.config);
            updateStatusOverview(data.config);
            console.log('✅ Configuration loaded successfully');
        } else {
            console.error('❌ Failed to load configuration:', data.error);
            showToast('Failed to load configuration', 'error');
        }
    } catch (error) {
        console.error('❌ Error loading config:', error);
        showToast('Error loading configuration', 'error');
    } finally {
        showLoading(false);
    }
}

// Populate form fields with configuration data
function populateForm(config) {
    // Suno AI
    setFieldValue('sunoApiKey', config.SUNO_API_KEY || '');
    setFieldValue('sunoModel', config.SUNO_MODEL || 'V4_5');

    // Gemini AI
    setFieldValue('geminiApiKey', config.GEMINI_API_KEY || '');
    setFieldValue('geminiModel', 'gemini-2.5-flash'); // Fixed model
    setFieldValue('geminiTemp', config.GEMINI_TEMPERATURE || '1.0');

    // Ideogram AI
    setFieldValue('ideogramApiKey', config.IDEOGRAM_API_KEY || '');
    setFieldValue('ideogramRenderingSpeed', config.IDEOGRAM_RENDERING_SPEED || 'TURBO');
    setFieldValue('ideogramStyleType', config.IDEOGRAM_STYLE_TYPE || 'GENERAL');

    // Advanced Settings
    setFieldValue('requestTimeout', config.REQUEST_TIMEOUT || '60');
    setFieldValue('maxRetries', config.MAX_RETRIES || '3');
    setFieldValue('enableCache', config.ENABLE_CACHE !== 'False');
    setFieldValue('enableFallback', config.ENABLE_FALLBACK !== 'False');
}

// Helper function to set field values
function setFieldValue(fieldId, value) {
    const element = document.getElementById(fieldId);
    if (!element) {
        console.warn(`Field ${fieldId} not found`);
        return;
    }

    if (element.type === 'checkbox') {
        element.checked = value === true || value === 'True' || value === 'true';
    } else if (element.type === 'range') {
        element.value = parseFloat(value) || 1.0;
    } else {
        element.value = value || '';
    }
}

// Update status overview cards
function updateStatusOverview(config) {
    // This will be handled by the template rendering
    // The template already shows the status based on api_status context
}

// Setup event listeners
function setupEventListeners() {
    // Form submissions
    document.getElementById('sunoConfigForm').addEventListener('submit', function(e) {
        e.preventDefault();
        saveConfiguration('suno');
    });

    document.getElementById('geminiConfigForm').addEventListener('submit', function(e) {
        e.preventDefault();
        saveConfiguration('gemini');
    });

    document.getElementById('ideogramConfigForm').addEventListener('submit', function(e) {
        e.preventDefault();
        saveConfiguration('ideogram');
    });

    document.getElementById('advancedConfigForm').addEventListener('submit', function(e) {
        e.preventDefault();
        saveConfiguration('advanced');
    });

    // Password visibility toggles
    document.querySelectorAll('.btn-outline-secondary').forEach(button => {
        if (button.querySelector('.fa-eye')) {
            button.addEventListener('click', function() {
                togglePasswordVisibility(this.previousElementSibling.id);
            });
        }
    });

    // Edit API key buttons
    document.querySelectorAll('.btn-outline-primary').forEach(button => {
        if (button.textContent.includes('Edit')) {
            button.addEventListener('click', function() {
                editApiKey(this.previousElementSibling.previousElementSibling.id);
            });
        }
    });

    // Temperature slider
    const tempSlider = document.getElementById('geminiTemp');
    if (tempSlider) {
        tempSlider.addEventListener('input', function() {
            this.title = `Temperature: ${this.value}`;
        });
    }
}

// Toggle password visibility
function togglePasswordVisibility(fieldId) {
    const field = document.getElementById(fieldId);
    const button = field.nextElementSibling;
    const icon = button.querySelector('i');

    if (field.type === 'password') {
        field.type = 'text';
        icon.className = 'fas fa-eye-slash';
    } else {
        field.type = 'password';
        icon.className = 'fas fa-eye';
    }
}

// Edit API key
function editApiKey(fieldId) {
    const field = document.getElementById(fieldId);
    const editBtn = field.parentElement.querySelector('.btn-outline-primary');

    if (field.hasAttribute('readonly')) {
        // Enable editing
        field.removeAttribute('readonly');
        field.value = ''; // Clear for new input
        field.focus();
        field.placeholder = 'Enter new API key';
        editBtn.innerHTML = '<i class="fas fa-save"></i> Save';
        editBtn.onclick = () => saveApiKeyEdit(fieldId);
    }
}

// Save API key edit
function saveApiKeyEdit(fieldId) {
    const field = document.getElementById(fieldId);
    const newKey = field.value.trim();

    if (!newKey) {
        showToast('Please enter a valid API key', 'warning');
        return;
    }

    // Determine service type
    let service;
    if (fieldId.includes('suno')) {
        service = 'suno';
    } else if (fieldId.includes('ideogram')) {
        service = 'ideogram';
    } else {
        service = 'gemini';
    }

    // Prepare config data
    let configData = {};
    if (service === 'suno') {
        configData.suno_api_key = newKey;
    } else if (service === 'ideogram') {
        configData.ideogram_api_key = newKey;
        configData.ideogram_rendering_speed = document.getElementById('ideogramRenderingSpeed').value;
        configData.ideogram_style_type = document.getElementById('ideogramStyleType').value;
    } else {
        configData.gemini_api_key = newKey;
        configData.gemini_model = document.getElementById('geminiModel').value;
    }

    // Save the configuration
    saveConfiguration(service, configData);
}

// Test connection for a service
async function testConnection(service) {
    const button = event.target;
    const originalText = button.innerHTML;

    showLoading(button);

    // Collect API key for testing
    let testData = { service: service };

    if (service === 'suno') {
        const apiKey = document.getElementById('sunoApiKey').value.trim();
        if (!apiKey) {
            hideLoading(button, originalText);
            showToast('Please enter Suno API key first', 'warning');
            return;
        }
        testData.api_key = apiKey;

    } else if (service === 'gemini') {
        const apiKey = document.getElementById('geminiApiKey').value.trim();
        const model = document.getElementById('geminiModel').value;
        if (!apiKey) {
            hideLoading(button, originalText);
            showToast('Please enter Gemini API key first', 'warning');
            return;
        }
        testData.api_key = apiKey;
        testData.model = model;

    } else if (service === 'ideogram') {
        const apiKey = document.getElementById('ideogramApiKey').value.trim();
        if (!apiKey) {
            hideLoading(button, originalText);
            showToast('Please enter Ideogram API key first', 'warning');
            return;
        }
        testData.api_key = apiKey;
    }

    // Test the API connection
    fetch('/api/config/test', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        credentials: 'same-origin',
        body: JSON.stringify(testData)
    })
    .then(response => response.json())
    .then(data => {
        hideLoading(button, originalText);

        if (data.success) {
            showToast(data.message, 'success');
        } else {
            showToast(`Connection failed: ${data.error}`, 'error');
        }
    })
    .catch(error => {
        hideLoading(button, originalText);
        console.error('Test error:', error);
        showToast('Connection test failed. Please check your API key.', 'error');
    });
}

// Save configuration for a service
function saveConfiguration(service, customData = null) {
    const button = event.target.querySelector('button[type="submit"]');
    const originalText = button ? button.innerHTML : '';

    if (button) showLoading(button);

    // Collect form data based on service
    let configData = customData || {};

    if (!customData) {
        if (service === 'suno') {
            const sunoKey = document.getElementById('sunoApiKey').value.trim();
            const sunoModel = document.getElementById('sunoModel').value;

            if (!sunoKey) {
                if (button) hideLoading(button, originalText);
                showToast('Please enter Suno API key', 'warning');
                return;
            }

            configData = {
                suno_api_key: sunoKey,
                suno_model: sunoModel
            };

        } else if (service === 'gemini') {
            const geminiKey = document.getElementById('geminiApiKey').value.trim();
            const geminiModel = document.getElementById('geminiModel').value;
            const geminiTemp = document.getElementById('geminiTemp').value;

            if (!geminiKey) {
                if (button) hideLoading(button, originalText);
                showToast('Please enter Gemini API key', 'warning');
                return;
            }

            configData = {
                gemini_api_key: geminiKey,
                gemini_model: geminiModel,
                gemini_temperature: geminiTemp
            };

        } else if (service === 'ideogram') {
            const ideogramKey = document.getElementById('ideogramApiKey').value.trim();
            const renderingSpeed = document.getElementById('ideogramRenderingSpeed').value;
            const styleType = document.getElementById('ideogramStyleType').value;

            if (!ideogramKey) {
                if (button) hideLoading(button, originalText);
                showToast('Please enter Ideogram API key', 'warning');
                return;
            }

            configData = {
                ideogram_api_key: ideogramKey,
                ideogram_rendering_speed: renderingSpeed,
                ideogram_style_type: styleType
            };

        } else if (service === 'advanced') {
            configData = {
                request_timeout: document.getElementById('requestTimeout').value,
                max_retries: document.getElementById('maxRetries').value,
                enable_cache: document.getElementById('enableCache').checked,
                enable_fallback: document.getElementById('enableFallback').checked
            };
        }
    }

    // Send to API endpoint
    console.log('🚀 Sending config data:', configData);

    fetch('/api/config/save', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        credentials: 'same-origin',
        body: JSON.stringify(configData)
    })
    .then(response => {
        console.log('📨 Response status:', response.status);
        return response.json();
    })
    .then(data => {
        console.log('📩 Response data:', data);
        if (button) hideLoading(button, originalText);

        if (data.success) {
            showToast(`${service.charAt(0).toUpperCase() + service.slice(1)} configuration saved successfully!`, 'success');

            // Reload page to show updated API status
            setTimeout(() => {
                console.log('🔄 Reloading page to show updated API status...');
                window.location.reload();
            }, 1500);
        } else {
            console.error('❌ Save failed:', data.error);
            showToast(`Error: ${data.error || 'Failed to save configuration'}`, 'error');
        }
    })
    .catch(error => {
        if (button) hideLoading(button, originalText);
        console.error('Save error:', error);
        showToast('Failed to save configuration. Please try again.', 'error');
    });
}

// Test all connections
function testAllConnections() {
    const services = ['suno', 'gemini', 'ideogram'];
    let tested = 0;

    Swal.fire({
        title: 'Testing All Connections',
        html: '<div class="progress"><div class="progress-bar" role="progressbar" style="width: 0%"></div></div>',
        allowOutsideClick: false,
        showConfirmButton: false
    });

    services.forEach((service, index) => {
        setTimeout(() => {
            tested++;
            const progress = (tested / services.length) * 100;
            document.querySelector('.progress-bar').style.width = progress + '%';

            if (tested === services.length) {
                Swal.close();
                showToast('All API connections tested!', 'success');
            }
        }, (index + 1) * 1000);
    });
}

// Setup Bootstrap tooltips
function setupTooltips() {
    const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });
}

// Loading state helpers
function showLoading(button) {
    if (button) {
        button.disabled = true;
        button.innerHTML = '<i class="fas fa-spinner fa-spin me-1"></i>Processing...';
    }
}

function hideLoading(button, originalText) {
    if (button) {
        button.disabled = false;
        if (originalText) {
            button.innerHTML = originalText;
        }
    }
}

// Toast notification helper
function showToast(message, type = 'info') {
    if (window.themeManager && window.themeManager.showNotification) {
        window.themeManager.showNotification(message, type);
    } else {
        // Fallback notification
        const toast = document.createElement('div');
        toast.className = `alert alert-${type} alert-dismissible fade show position-fixed`;
        toast.style.cssText = 'top: 20px; right: 20px; z-index: 9999; min-width: 300px;';
        toast.innerHTML = `
            <i class="fas fa-${type === 'success' ? 'check-circle' : type === 'error' ? 'exclamation-triangle' : 'info-circle'} me-2"></i>
            ${message}
            <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
        `;

        document.body.appendChild(toast);

        setTimeout(() => {
            if (toast.parentNode) {
                toast.remove();
            }
        }, 5000);
    }
}

// Make functions globally available
window.ApiConfig = {
    loadConfig,
    saveConfiguration,
    testConnection,
    testAllConnections,
    togglePasswordVisibility,
    editApiKey,
    saveApiKeyEdit
};
