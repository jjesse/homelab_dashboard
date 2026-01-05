// Main JavaScript for Homelab Tracker

// WebSocket connection for real-time monitoring
let socket = null;
let isMonitoringEnabled = false;

document.addEventListener('DOMContentLoaded', function() {
    // Initialize theme
    initializeTheme();
    
    // Initialize real-time monitoring if on monitoring pages
    if (window.location.pathname.includes('/monitoring') || 
        window.location.pathname === '/' || 
        window.location.pathname.includes('/devices')) {
        initializeRealtimeMonitoring();
    }
    
    // Initialize tooltips
    var tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    var tooltipList = tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });

    // Initialize popovers
    var popoverTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="popover"]'));
    var popoverList = popoverTriggerList.map(function (popoverTriggerEl) {
        return new bootstrap.Popover(popoverTriggerEl);
    });

    // Auto-dismiss alerts after 5 seconds
    var alerts = document.querySelectorAll('.alert-dismissible');
    alerts.forEach(function(alert) {
        setTimeout(function() {
            var bsAlert = new bootstrap.Alert(alert);
            bsAlert.close();
        }, 5000);
    });

    // Theme toggle functionality
    var themeToggle = document.getElementById('theme-toggle');
    if (themeToggle) {
        console.log('Theme toggle button found');
        themeToggle.addEventListener('click', function() {
            console.log('Theme toggle clicked');
            toggleTheme();
        });
    } else {
        console.log('Theme toggle button not found');
    }

    // Color picker preview
    var colorInput = document.getElementById('color');
    if (colorInput) {
        var colorPreview = document.getElementById('color-preview');
        if (colorPreview) {
            colorInput.addEventListener('input', function() {
                colorPreview.style.backgroundColor = this.value;
            });
            // Set initial color
            colorPreview.style.backgroundColor = colorInput.value;
        }
    }

    // Form validation enhancement
    var forms = document.querySelectorAll('.needs-validation');
    forms.forEach(function(form) {
        form.addEventListener('submit', function(event) {
            if (!form.checkValidity()) {
                event.preventDefault();
                event.stopPropagation();
            }
            form.classList.add('was-validated');
        });
    });

    // Search form auto-submit with delay
    var searchInput = document.getElementById('search_term');
    if (searchInput) {
        var searchTimeout;
        searchInput.addEventListener('input', function() {
            clearTimeout(searchTimeout);
            searchTimeout = setTimeout(function() {
                // Auto-submit search form after 500ms of inactivity
                document.getElementById('search-form').submit();
            }, 500);
        });
    }

    // Category filter change
    var categoryFilter = document.getElementById('category_filter');
    if (categoryFilter) {
        categoryFilter.addEventListener('change', function() {
            document.getElementById('search-form').submit();
        });
    }

    // Confirm delete actions
    var deleteButtons = document.querySelectorAll('[data-confirm-delete]');
    deleteButtons.forEach(function(button) {
        button.addEventListener('click', function(event) {
            var message = this.getAttribute('data-confirm-delete') || 'Are you sure you want to delete this item?';
            if (!confirm(message)) {
                event.preventDefault();
            }
        });
    });

    // Copy to clipboard functionality
    function copyToClipboard(text) {
        navigator.clipboard.writeText(text).then(function() {
            // Show toast notification
            showToast('Copied to clipboard!', 'success');
        }).catch(function(err) {
            console.error('Failed to copy: ', err);
            showToast('Failed to copy to clipboard', 'error');
        });
    }

    // IP address copy buttons
    var ipCopyButtons = document.querySelectorAll('.copy-ip');
    ipCopyButtons.forEach(function(button) {
        button.addEventListener('click', function() {
            var ip = this.getAttribute('data-ip');
            copyToClipboard(ip);
        });
    });

    // Toast notification system
    function showToast(message, type = 'info') {
        var toastContainer = document.getElementById('toast-container');
        if (!toastContainer) {
            toastContainer = document.createElement('div');
            toastContainer.id = 'toast-container';
            toastContainer.className = 'position-fixed top-0 end-0 p-3';
            toastContainer.style.zIndex = '1070';
            document.body.appendChild(toastContainer);
        }

        var toastId = 'toast-' + Date.now();
        var toastHtml = `
            <div id="${toastId}" class="toast align-items-center text-white bg-${type === 'error' ? 'danger' : type}" role="alert">
                <div class="d-flex">
                    <div class="toast-body">${message}</div>
                    <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button>
                </div>
            </div>
        `;
        
        toastContainer.insertAdjacentHTML('beforeend', toastHtml);
        var toastElement = document.getElementById(toastId);
        var toast = new bootstrap.Toast(toastElement);
        toast.show();

        // Remove toast element after it's hidden
        toastElement.addEventListener('hidden.bs.toast', function() {
            this.remove();
        });
    }

    // Loading state management
    function setLoadingState(element, loading = true) {
        if (loading) {
            element.classList.add('loading');
            element.disabled = true;
            // Add spinner if it's a button
            if (element.tagName === 'BUTTON') {
                var spinner = document.createElement('span');
                spinner.className = 'spinner-border spinner-border-sm me-2';
                spinner.setAttribute('role', 'status');
                element.insertBefore(spinner, element.firstChild);
            }
        } else {
            element.classList.remove('loading');
            element.disabled = false;
            // Remove spinner
            var spinner = element.querySelector('.spinner-border');
            if (spinner) {
                spinner.remove();
            }
        }
    }

    // Export CSV with loading state
    var exportButton = document.getElementById('export-csv');
    if (exportButton) {
        exportButton.addEventListener('click', function() {
            setLoadingState(this, true);
            
            // Reset loading state after a delay
            setTimeout(() => {
                setLoadingState(this, false);
            }, 2000);
        });
    }
});

// Utility functions
window.hl = {
    // Show confirmation dialog
    confirm: function(message, callback) {
        if (confirm(message)) {
            callback();
        }
    },

    // Format IP address display
    formatIP: function(ip) {
        // Add basic IPv4/IPv6 formatting if needed
        return ip;
    },

    // Validate form fields
    validateForm: function(formId) {
        var form = document.getElementById(formId);
        return form ? form.checkValidity() : false;
    }
};

// Theme management functions
function initializeTheme() {
    const savedTheme = localStorage.getItem('homelab-theme') || 'light';
    document.documentElement.setAttribute('data-theme', savedTheme);
    updateThemeToggleIcon(savedTheme);
}

function toggleTheme() {
    const currentTheme = document.documentElement.getAttribute('data-theme');
    const newTheme = currentTheme === 'dark' ? 'light' : 'dark';
    
    console.log('Switching from', currentTheme, 'to', newTheme);
    
    document.documentElement.setAttribute('data-theme', newTheme);
    localStorage.setItem('homelab-theme', newTheme);
    updateThemeToggleIcon(newTheme);
}

function updateThemeToggleIcon(theme) {
    const themeToggle = document.getElementById('theme-toggle');
    if (themeToggle) {
        const icon = themeToggle.querySelector('i');
        if (icon) {
            icon.className = theme === 'dark' ? 'fas fa-sun' : 'fas fa-moon';
        }
    }
}

// Device status simulation (for demonstration)
function updateDeviceStatus() {
    const statusIndicators = document.querySelectorAll('.device-status-indicator');
    statusIndicators.forEach(indicator => {
        // Simulate random status for demo
        const statuses = ['online', 'offline', 'unknown'];
        const randomStatus = statuses[Math.floor(Math.random() * statuses.length)];
        indicator.className = `device-status-indicator status-${randomStatus}`;
    });
}

// Network grouping functions
function groupDevicesByNetwork() {
    const table = document.querySelector('.table tbody');
    if (!table) return;
    
    const rows = Array.from(table.querySelectorAll('tr'));
    const groupedRows = {};
    
    rows.forEach(row => {
        const networkCell = row.children[4]; // Network column
        const network = networkCell ? networkCell.textContent.trim() : 'Unknown';
        
        if (!groupedRows[network]) {
            groupedRows[network] = [];
        }
        groupedRows[network].push(row);
    });
    
    // Clear table and rebuild with groups
    table.innerHTML = '';
    
    Object.keys(groupedRows).sort().forEach(network => {
        // Add network group header
        const headerRow = document.createElement('tr');
        headerRow.className = 'table-secondary';
        headerRow.innerHTML = `
            <td colspan="7" class="fw-bold">
                <i class="fas fa-network-wired me-2"></i>${network}
                <span class="badge bg-primary ms-2">${groupedRows[network].length}</span>
            </td>
        `;
        table.appendChild(headerRow);
        
        // Add devices in this network
        groupedRows[network].forEach(row => {
            table.appendChild(row);
        });
    });
}

// ==========================================
// Real-time Monitoring Functions
// ==========================================

function initializeRealtimeMonitoring() {
    // Check if SocketIO is available
    if (typeof io === 'undefined') {
        console.log('Socket.IO not available, real-time monitoring disabled');
        return;
    }
    
    // Initialize WebSocket connection
    socket = io();
    isMonitoringEnabled = true;
    
    // Connection event handlers
    socket.on('connect', function() {
        console.log('Connected to monitoring service');
        updateConnectionStatus(true);
        
        // Subscribe to device updates if on device pages
        subscribeToDeviceUpdates();
    });
    
    socket.on('disconnect', function() {
        console.log('Disconnected from monitoring service');
        updateConnectionStatus(false);
    });
    
    // Monitoring event handlers
    socket.on('monitoring_status', function(data) {
        updateMonitoringStatus(data);
    });
    
    socket.on('monitoring_stats_update', function(data) {
        updateMonitoringStats(data);
    });
    
    socket.on('device_status_update', function(data) {
        updateDeviceStatus(data);
    });
    
    socket.on('device_status_changed', function(data) {
        handleDeviceStatusChange(data);
    });
    
    socket.on('device_alert', function(data) {
        showDeviceAlert(data);
    });
    
    socket.on('health_check_update', function(data) {
        updateHealthCheckDisplay(data);
    });
    
    socket.on('device_check_result', function(data) {
        handleDeviceCheckResult(data);
    });
    
    socket.on('error', function(data) {
        console.error('WebSocket error:', data.message);
    });
    
    // Set up manual check buttons
    setupManualCheckButtons();
    
    console.log('Real-time monitoring initialized');
}

function updateConnectionStatus(connected) {
    const statusElements = document.querySelectorAll('.monitoring-connection-status');
    statusElements.forEach(element => {
        if (connected) {
            element.innerHTML = '<i class="fas fa-circle text-success"></i> Connected';
            element.className = 'monitoring-connection-status text-success';
        } else {
            element.innerHTML = '<i class="fas fa-circle text-danger"></i> Disconnected';
            element.className = 'monitoring-connection-status text-danger';
        }
    });
}

function subscribeToDeviceUpdates() {
    // Get all device IDs on the current page
    const deviceElements = document.querySelectorAll('[data-device-id]');
    const deviceIds = Array.from(deviceElements).map(el => parseInt(el.dataset.deviceId));
    
    if (deviceIds.length > 0) {
        socket.emit('subscribe_device_updates', { device_ids: deviceIds });
    }
}

function updateMonitoringStatus(data) {
    // Update service status indicators
    const serviceStatusElements = document.querySelectorAll('.service-status');
    serviceStatusElements.forEach(element => {
        if (data.service_running) {
            element.innerHTML = '<span class="badge bg-success">Running</span>';
        } else {
            element.innerHTML = '<span class="badge bg-danger">Stopped</span>';
        }
    });
    
    // Update device counts
    updateDeviceStatusCounts(data.device_status_counts);
}

function updateMonitoringStats(data) {
    // Update statistics displays
    const totalChecksElements = document.querySelectorAll('.total-checks');
    totalChecksElements.forEach(el => el.textContent = data.total_checks);
    
    const successRateElements = document.querySelectorAll('.success-rate');
    successRateElements.forEach(el => el.textContent = data.success_rate.toFixed(1) + '%');
    
    // Update timestamp
    const timestampElements = document.querySelectorAll('.stats-timestamp');
    timestampElements.forEach(el => {
        const time = new Date(data.timestamp);
        el.textContent = time.toLocaleTimeString();
    });
}

function updateDeviceStatus(data) {
    const deviceElement = document.querySelector(`[data-device-id="${data.device_id}"]`);
    if (!deviceElement) return;
    
    // Update status badge
    const statusBadge = deviceElement.querySelector('.device-status-badge');
    if (statusBadge) {
        statusBadge.className = 'device-status-badge badge bg-' + getStatusBadgeClass(data.status);
        statusBadge.textContent = data.status;
    }
    
    // Update response time
    if (data.response_time) {
        const responseTimeElement = deviceElement.querySelector('.response-time');
        if (responseTimeElement) {
            responseTimeElement.textContent = data.response_time.toFixed(1) + 'ms';
        }
    }
    
    // Update last seen
    const lastSeenElement = deviceElement.querySelector('.last-seen');
    if (lastSeenElement) {
        const time = new Date(data.timestamp);
        lastSeenElement.textContent = time.toLocaleString();
    }
    
    // Add visual feedback
    deviceElement.style.transition = 'background-color 0.3s';
    deviceElement.style.backgroundColor = '#e8f5e8';
    setTimeout(() => {
        deviceElement.style.backgroundColor = '';
    }, 1000);
}

function handleDeviceStatusChange(data) {
    console.log('Device status changed:', data);
    
    // Update the device display
    updateDeviceStatus({
        device_id: data.device_id,
        status: data.new_status,
        timestamp: data.timestamp
    });
    
    // Show notification if status got worse
    if (data.old_status === 'online' && data.new_status === 'offline') {
        showNotification(
            `Device ${data.hostname} went offline`,
            'warning',
            'fas fa-exclamation-triangle'
        );
    } else if (data.old_status === 'offline' && data.new_status === 'online') {
        showNotification(
            `Device ${data.hostname} came back online`,
            'success',
            'fas fa-check-circle'
        );
    }
}

function showDeviceAlert(data) {
    const alertType = data.new_status === 'offline' ? 'danger' : 'success';
    const icon = data.new_status === 'offline' ? 'fas fa-times-circle' : 'fas fa-check-circle';
    
    showNotification(
        `${data.hostname} (${data.ip_address}) is now ${data.new_status}`,
        alertType,
        icon
    );
}

function updateHealthCheckDisplay(data) {
    // Update health check indicators
    const deviceElement = document.querySelector(`[data-device-id="${data.device_id}"]`);
    if (!deviceElement) return;
    
    const healthIndicator = deviceElement.querySelector('.health-indicator');
    if (healthIndicator) {
        healthIndicator.className = 'health-indicator fas fa-heartbeat text-' + 
            (data.status === 'success' ? 'success' : 'danger');
        healthIndicator.title = `Last check: ${data.status} at ${new Date(data.timestamp).toLocaleTimeString()}`;
    }
}

function setupManualCheckButtons() {
    // Set up individual device check buttons
    document.querySelectorAll('.manual-check-btn').forEach(button => {
        button.addEventListener('click', function() {
            const deviceId = parseInt(this.dataset.deviceId);
            if (socket && deviceId) {
                this.disabled = true;
                this.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Checking...';
                
                socket.emit('request_device_check', { device_id: deviceId });
            }
        });
    });
    
    // Set up bulk check button
    const bulkCheckBtn = document.getElementById('bulk-check-btn');
    if (bulkCheckBtn) {
        bulkCheckBtn.addEventListener('click', function() {
            const deviceElements = document.querySelectorAll('[data-device-id]');
            const deviceIds = Array.from(deviceElements).map(el => parseInt(el.dataset.deviceId));
            
            if (socket && deviceIds.length > 0) {
                this.disabled = true;
                this.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Checking All...';
                
                socket.emit('bulk_device_check', { device_ids: deviceIds });
            }
        });
    }
}

function handleDeviceCheckResult(data) {
    // Re-enable the check button
    const checkBtn = document.querySelector(`[data-device-id="${data.device_id}"] .manual-check-btn`);
    if (checkBtn) {
        checkBtn.disabled = false;
        checkBtn.innerHTML = '<i class="fas fa-heartbeat"></i> Check';
    }
    
    // Re-enable bulk check button
    const bulkCheckBtn = document.getElementById('bulk-check-btn');
    if (bulkCheckBtn) {
        bulkCheckBtn.disabled = false;
        bulkCheckBtn.innerHTML = '<i class="fas fa-heartbeat"></i> Check All';
    }
    
    // Show result notification
    const result = data.result;
    if (result.error) {
        showNotification(
            `Check failed for ${data.hostname}: ${result.error}`,
            'danger',
            'fas fa-times'
        );
    } else {
        const statusClass = result.status === 'online' ? 'success' : 'warning';
        const responseText = result.response_time ? ` (${result.response_time.toFixed(1)}ms)` : '';
        
        showNotification(
            `${data.hostname} is ${result.status}${responseText}`,
            statusClass,
            'fas fa-heartbeat'
        );
    }
}

function getStatusBadgeClass(status) {
    switch (status) {
        case 'online': return 'success';
        case 'offline': return 'danger';
        default: return 'warning';
    }
}

function updateDeviceStatusCounts(counts) {
    Object.keys(counts).forEach(status => {
        const countElement = document.querySelector(`#${status}-count`);
        if (countElement) {
            countElement.textContent = counts[status];
        }
    });
}

function showNotification(message, type = 'info', icon = 'fas fa-info-circle') {
    // Create notification element
    const notification = document.createElement('div');
    notification.className = `alert alert-${type} alert-dismissible fade show position-fixed`;
    notification.style.cssText = 'top: 20px; right: 20px; z-index: 9999; max-width: 400px;';
    
    notification.innerHTML = `
        <i class="${icon} me-2"></i>
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
    `;
    
    // Add to page
    document.body.appendChild(notification);
    
    // Auto-remove after 5 seconds
    setTimeout(() => {
        if (notification.parentNode) {
            notification.remove();
        }
    }, 5000);
}

// Periodic stats refresh (fallback if WebSocket is unavailable)
function refreshMonitoringStats() {
    if (!isMonitoringEnabled && window.location.pathname.includes('/monitoring')) {
        fetch('/monitoring/api/stats')
            .then(response => response.json())
            .then(data => updateMonitoringStats(data))
            .catch(error => console.error('Error fetching stats:', error));
    }
}

// Refresh stats every 30 seconds as fallback
setInterval(refreshMonitoringStats, 30000);