// Main JavaScript functionality for WhatsApp AI Assistant

// Global variables
let currentPatientId = null;
let currentDoctorId = null;

// Initialize the application
document.addEventListener('DOMContentLoaded', function() {
    console.log('WhatsApp AI Assistant loaded');
    
    // Initialize tooltips if Bootstrap is available
    if (typeof bootstrap !== 'undefined') {
        var tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
        var tooltipList = tooltipTriggerList.map(function (tooltipTriggerEl) {
            return new bootstrap.Tooltip(tooltipTriggerEl);
        });
    }
    
    // Auto-refresh functionality for dashboard
    initializeAutoRefresh();
    
    // Initialize chat functionality
    initializeChatFeatures();
    
    // Initialize form validations
    initializeFormValidations();
});

// Auto-refresh functionality for real-time updates
function initializeAutoRefresh() {
    // Only auto-refresh on dashboard pages
    if (window.location.pathname.includes('/doctor/dashboard/')) {
        setInterval(() => {
            const activeTab = document.querySelector('.nav-link.active');
            if (activeTab && activeTab.id === 'escalated-tab') {
                // Only refresh if user is viewing escalated queries
                refreshEscalatedQueries();
            }
        }, 30000); // Refresh every 30 seconds
    }
}

// Refresh escalated queries without full page reload
function refreshEscalatedQueries() {
    const doctorId = window.location.pathname.split('/').pop();
    
    fetch(`/api/doctor/inbox/${doctorId}`)
        .then(response => response.json())
        .then(data => {
            const escalatedQueries = data.filter(query => query.status === 'doctor_review');
            updateEscalatedQueriesUI(escalatedQueries);
        })
        .catch(error => {
            console.log('Error refreshing queries:', error);
        });
}

// Update escalated queries UI
function updateEscalatedQueriesUI(queries) {
    // This would update the escalated queries section
    // Implementation depends on specific UI requirements
    console.log('Updated escalated queries:', queries.length);
}

// Initialize chat-specific features
function initializeChatFeatures() {
    // Auto-scroll chat messages to bottom
    const chatMessages = document.getElementById('chatMessages');
    if (chatMessages) {
        chatMessages.scrollTop = chatMessages.scrollHeight;
    }
    
    // Handle Enter key in message input
    const messageInput = document.getElementById('messageInput');
    const messageForm = document.getElementById('messageForm');
    if (messageInput && messageForm) {
        messageInput.addEventListener('keydown', function(event) {
            if (event.key === 'Enter' && !event.shiftKey) {
                event.preventDefault();
                messageForm.dispatchEvent(new Event('submit'));
            }
        });
    }
    
    // Handle prescription file uploads
    initializeFileUpload();
}

// Initialize file upload functionality
function initializeFileUpload() {
    const fileInput = document.getElementById('prescriptionFile');
    const fileInfo = document.getElementById('fileInfo');
    
    if (fileInput && fileInfo) {
        fileInput.addEventListener('change', function(event) {
            const file = event.target.files[0];
            
            if (file) {
                // Validate file type and size
                if (validateFile(file)) {
                    fileInfo.textContent = `Selected: ${file.name} (${formatFileSize(file.size)})`;
                    fileInfo.className = 'ms-2 text-success';
                } else {
                    fileInfo.textContent = 'Invalid file type or size too large';
                    fileInfo.className = 'ms-2 text-danger';
                    fileInput.value = ''; // Clear the input
                }
            } else {
                fileInfo.textContent = '';
                fileInfo.className = 'ms-2 text-muted';
            }
        });
    }
}

// Validate uploaded files
function validateFile(file) {
    const allowedTypes = ['text/plain', 'application/pdf', 'image/jpeg', 'image/png'];
    const maxSize = 10 * 1024 * 1024; // 10MB
    
    return allowedTypes.includes(file.type) && file.size <= maxSize;
}

// Format file size for display
function formatFileSize(bytes) {
    if (bytes === 0) return '0 Bytes';
    
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
}

// Initialize form validations
function initializeFormValidations() {
    // Bootstrap form validation
    const forms = document.querySelectorAll('.needs-validation');
    
    Array.prototype.slice.call(forms).forEach(function(form) {
        form.addEventListener('submit', function(event) {
            if (!form.checkValidity()) {
                event.preventDefault();
                event.stopPropagation();
            }
            
            form.classList.add('was-validated');
        }, false);
    });
    
    // Custom validations
    const nameInputs = document.querySelectorAll('input[name="name"]');
    nameInputs.forEach(input => {
        input.addEventListener('input', function() {
            validateName(this);
        });
    });
}

// Validate name input
function validateName(input) {
    const value = input.value.trim();
    const isValid = value.length >= 2 && /^[a-zA-Z\s]+$/.test(value);
    
    if (isValid) {
        input.classList.remove('is-invalid');
        input.classList.add('is-valid');
    } else {
        input.classList.remove('is-valid');
        input.classList.add('is-invalid');
    }
    
    return isValid;
}

// Utility functions
function showLoading(element) {
    element.classList.add('loading');
    element.disabled = true;
}

function hideLoading(element) {
    element.classList.remove('loading');
    element.disabled = false;
}

function showNotification(message, type = 'info') {
    // Create toast notification
    const toastHtml = `
        <div class="toast align-items-center text-white bg-${type} border-0" role="alert" aria-live="assertive" aria-atomic="true">
            <div class="d-flex">
                <div class="toast-body">
                    ${message}
                </div>
                <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button>
            </div>
        </div>
    `;
    
    // Add to toast container (create if doesn't exist)
    let toastContainer = document.querySelector('.toast-container');
    if (!toastContainer) {
        toastContainer = document.createElement('div');
        toastContainer.className = 'toast-container position-fixed bottom-0 end-0 p-3';
        document.body.appendChild(toastContainer);
    }
    
    toastContainer.insertAdjacentHTML('beforeend', toastHtml);
    
    // Initialize and show toast (only if Bootstrap is available)
    const toastElement = toastContainer.lastElementChild;
    if (typeof bootstrap !== 'undefined' && bootstrap.Toast) {
        const toast = new bootstrap.Toast(toastElement);
        toast.show();
        
        // Remove element after it's hidden
        toastElement.addEventListener('hidden.bs.toast', function() {
            toastElement.remove();
        });
    } else {
        // Fallback: just remove after 5 seconds
        setTimeout(() => {
            toastElement.remove();
        }, 5000);
    }
}

// API call wrapper with error handling
async function apiCall(url, options = {}) {
    try {
        const response = await fetch(url, {
            headers: {
                'Content-Type': 'application/json',
                ...options.headers
            },
            ...options
        });
        
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        
        return await response.json();
    } catch (error) {
        console.error('API call failed:', error);
        showNotification('Network error occurred. Please try again.', 'danger');
        throw error;
    }
}

// Debounce function for performance optimization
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

// Export functions for use in other scripts
window.WhatsAppAI = {
    apiCall,
    showNotification,
    showLoading,
    hideLoading,
    validateFile,
    formatFileSize,
    debounce
};

console.log('WhatsApp AI Assistant JavaScript loaded successfully');
