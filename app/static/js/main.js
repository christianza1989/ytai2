/**
 * AI Music Empire - Main JavaScript
 * Handles theme switching, UI interactions, and common functionality
 */

// Theme Management
class ThemeManager {
    constructor() {
        this.themes = ['dark', 'light', 'ai'];
        this.currentTheme = this.getSavedTheme() || 'dark';
        this.init();
    }

    init() {
        this.applyTheme(this.currentTheme);
        this.setupThemeSwitcher();
        this.setupMobileMenu();
        this.setupTooltips();
        this.setupAlerts();
    }

    getSavedTheme() {
        return localStorage.getItem('ai-music-empire-theme');
    }

    saveTheme(theme) {
        localStorage.setItem('ai-music-empire-theme', theme);
    }

    applyTheme(theme) {
        document.documentElement.setAttribute('data-bs-theme', theme);
        this.currentTheme = theme;
        this.saveTheme(theme);
        this.updateThemeSwitcher(theme);

        // Special handling for AI theme
        if (theme === 'ai') {
            document.body.style.background = 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)';
        } else {
            document.body.style.background = '';
        }
    }

    updateThemeSwitcher(activeTheme) {
        // Update theme switcher buttons
        const buttons = document.querySelectorAll('.theme-switcher .btn');
        buttons.forEach(btn => {
            btn.classList.remove('active');
            const theme = btn.onclick.toString().match(/'([^']+)'/)[1];
            if (theme === activeTheme) {
                btn.classList.add('active');
            }
        });
    }

    setupThemeSwitcher() {
        // Theme switcher buttons are already in HTML with onclick handlers
        window.setTheme = (theme) => {
            if (this.themes.includes(theme)) {
                this.applyTheme(theme);
                this.showNotification(`Theme changed to ${theme}`, 'success');
            }
        };
    }

    setupMobileMenu() {
        window.toggleSidebar = () => {
            const sidebar = document.getElementById('sidebar');
            sidebar.classList.toggle('show');
        };

        // Close sidebar when clicking outside on mobile
        document.addEventListener('click', (e) => {
            const sidebar = document.getElementById('sidebar');
            const toggleBtn = document.querySelector('.navbar-toggler');

            if (window.innerWidth <= 767.98 &&
                !sidebar.contains(e.target) &&
                !toggleBtn.contains(e.target)) {
                sidebar.classList.remove('show');
            }
        });
    }

    setupTooltips() {
        // Initialize Bootstrap tooltips
        const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
        tooltipTriggerList.map(function (tooltipTriggerEl) {
            return new bootstrap.Tooltip(tooltipTriggerEl);
        });
    }

    setupAlerts() {
        // Auto-dismiss alerts after 5 seconds
        const alerts = document.querySelectorAll('.alert');
        alerts.forEach(alert => {
            if (!alert.querySelector('.btn-close')) {
                setTimeout(() => {
                    alert.style.opacity = '0';
                    setTimeout(() => alert.remove(), 300);
                }, 5000);
            }
        });
    }

    showNotification(message, type = 'info') {
        const alertClass = `alert-${type}`;
        const alertHtml = `
            <div class="alert ${alertClass} alert-dismissible fade show position-fixed"
                 style="top: 20px; right: 20px; z-index: 9999; min-width: 300px;">
                ${message}
                <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
            </div>
        `;

        document.body.insertAdjacentHTML('beforeend', alertHtml);

        // Auto remove after 3 seconds
        setTimeout(() => {
            const alert = document.querySelector('.alert:last-child');
            if (alert) {
                alert.style.opacity = '0';
                setTimeout(() => alert.remove(), 300);
            }
        }, 3000);
    }
}

// UI Utilities
class UIUtils {
    static showLoading(element) {
        element.classList.add('loading');
    }

    static hideLoading(element) {
        element.classList.remove('loading');
    }

    static fadeIn(element) {
        element.style.opacity = '0';
        element.style.display = 'block';
        element.classList.add('fade-in');

        setTimeout(() => {
            element.style.opacity = '1';
        }, 10);
    }

    static fadeOut(element) {
        element.style.opacity = '0';
        setTimeout(() => {
            element.style.display = 'none';
            element.classList.remove('fade-in');
        }, 300);
    }

    static confirm(message) {
        return window.confirm(message);
    }

    static copyToClipboard(text) {
        navigator.clipboard.writeText(text).then(() => {
            if (window.themeManager && window.themeManager.showNotification) {
                window.themeManager.showNotification('Copied to clipboard!', 'success');
            }
        }).catch(() => {
            if (window.themeManager && window.themeManager.showNotification) {
                window.themeManager.showNotification('Failed to copy to clipboard', 'error');
            }
        });
    }

    static formatDate(dateString) {
        const date = new Date(dateString);
        return date.toLocaleDateString() + ' ' + date.toLocaleTimeString();
    }

    static formatFileSize(bytes) {
        if (bytes === 0) return '0 Bytes';
        const k = 1024;
        const sizes = ['Bytes', 'KB', 'MB', 'GB'];
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
    }
}

// Form Utilities
class FormUtils {
    static serialize(form) {
        const data = new FormData(form);
        const result = {};
        for (let [key, value] of data.entries()) {
            result[key] = value;
        }
        return result;
    }

    static validate(form) {
        const inputs = form.querySelectorAll('input, textarea, select');
        let isValid = true;

        inputs.forEach(input => {
            if (input.hasAttribute('required') && !input.value.trim()) {
                this.showError(input, 'This field is required');
                isValid = false;
            } else {
                this.clearError(input);
            }
        });

        return isValid;
    }

    static showError(input, message) {
        input.classList.add('is-invalid');
        let errorElement = input.parentNode.querySelector('.invalid-feedback');
        if (!errorElement) {
            errorElement = document.createElement('div');
            errorElement.className = 'invalid-feedback';
            input.parentNode.appendChild(errorElement);
        }
        errorElement.textContent = message;
    }

    static clearError(input) {
        input.classList.remove('is-invalid');
        const errorElement = input.parentNode.querySelector('.invalid-feedback');
        if (errorElement) {
            errorElement.remove();
        }
    }

    static reset(form) {
        form.reset();
        const inputs = form.querySelectorAll('.is-invalid');
        inputs.forEach(input => this.clearError(input));
    }
}

// API Utilities
class APIUtils {
    static async request(url, options = {}) {
        const defaultOptions = {
            headers: {
                'Content-Type': 'application/json',
            },
        };

        const mergedOptions = { ...defaultOptions, ...options };

        if (mergedOptions.body && typeof mergedOptions.body === 'object') {
            mergedOptions.body = JSON.stringify(mergedOptions.body);
        }

        try {
            const response = await fetch(url, mergedOptions);
            const data = await response.json();

            if (!response.ok) {
                throw new Error(data.error || `HTTP ${response.status}`);
            }

            return data;
        } catch (error) {
            console.error('API request failed:', error);
            throw error;
        }
    }

    static async get(url) {
        return this.request(url, { method: 'GET' });
    }

    static async post(url, data) {
        return this.request(url, { method: 'POST', body: data });
    }

    static async put(url, data) {
        return this.request(url, { method: 'PUT', body: data });
    }

    static async delete(url) {
        return this.request(url, { method: 'DELETE' });
    }
}

// Status Monitoring
class StatusMonitor {
    constructor() {
        this.monitors = new Map();
    }

    startMonitoring(elementId, url, interval = 5000) {
        if (this.monitors.has(elementId)) {
            this.stopMonitoring(elementId);
        }

        const monitor = setInterval(async () => {
            try {
                const data = await APIUtils.get(url);
                this.updateElement(elementId, data);
            } catch (error) {
                console.error(`Failed to update ${elementId}:`, error);
            }
        }, interval);

        this.monitors.set(elementId, monitor);
    }

    stopMonitoring(elementId) {
        const monitor = this.monitors.get(elementId);
        if (monitor) {
            clearInterval(monitor);
            this.monitors.delete(elementId);
        }
    }

    updateElement(elementId, data) {
        const element = document.getElementById(elementId);
        if (element) {
            // Update based on data type
            if (typeof data === 'string') {
                element.textContent = data;
            } else if (typeof data === 'object') {
                // Handle status updates
                if (data.status) {
                    element.textContent = data.status;
                    element.className = `status-${data.status.toLowerCase()}`;
                }
            }
        }
    }

    stopAll() {
        for (const [elementId, monitor] of this.monitors) {
            clearInterval(monitor);
        }
        this.monitors.clear();
    }
}

// Initialize when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    // Initialize theme manager
    window.themeManager = new ThemeManager();

    // Initialize status monitor
    window.statusMonitor = new StatusMonitor();

    // Make utilities globally available
    window.UIUtils = UIUtils;
    window.FormUtils = FormUtils;
    window.APIUtils = APIUtils;

    // Add loading class to body initially
    document.body.classList.add('fade-in');

    // Handle page visibility changes
    document.addEventListener('visibilitychange', function() {
        if (document.hidden) {
            // Pause expensive operations
            window.statusMonitor.stopAll();
        } else {
            // Resume operations
            // Note: Individual pages should restart their monitors
        }
    });

    console.log('AI Music Empire UI initialized');
});

// Global error handler
window.addEventListener('error', function(e) {
    console.error('Global error:', e.error);
    if (window.themeManager && window.themeManager.showNotification) {
        window.themeManager.showNotification('An error occurred. Please try again.', 'danger');
    } else {
        console.warn('ThemeManager not available for error notification');
    }
});

// Handle unhandled promise rejections
window.addEventListener('unhandledrejection', function(e) {
    console.error('Unhandled promise rejection:', e.reason);
    if (window.themeManager && window.themeManager.showNotification) {
        window.themeManager.showNotification('An unexpected error occurred.', 'danger');
    } else {
        console.warn('ThemeManager not available for promise rejection notification');
    }
});
