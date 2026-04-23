// ============================================
// PULSE MALAWI - Dashboard JavaScript
// Remote Patient Monitoring
// Made with ❤️ in Malawi 🇲🇼
// ============================================

// State
let currentPatient = null;
let vitalRefreshInterval = null;
let alertsRefreshInterval = null;

// ============================================
// PATIENT MANAGEMENT
// ============================================

function showAddPatientModal() {
    const modal = document.getElementById('addPatientModal');
    if (modal) modal.classList.remove('hidden');
}

function hideAddPatientModal() {
    const modal = document.getElementById('addPatientModal');
    if (modal) modal.classList.add('hidden');
    clearPatientForm();
}

function clearPatientForm() {
    document.getElementById('patientFullName').value = '';
    document.getElementById('patientAge').value = '';
    document.getElementById('patientGender').value = '';
    document.getElementById('patientVillage').value = '';
    document.getElementById('patientCondition').value = '';
    document.getElementById('patientDeviceMac').value = '';
}

async function addPatient() {
    const fullName = document.getElementById('patientFullName')?.value;
    const age = document.getElementById('patientAge')?.value;
    const gender = document.getElementById('patientGender')?.value;
    const village = document.getElementById('patientVillage')?.value;
    const condition = document.getElementById('patientCondition')?.value;
    const deviceMac = document.getElementById('patientDeviceMac')?.value;
    
    if (!fullName) {
        alert('Patient name is required');
        return;
    }
    
    const btn = document.querySelector('#addPatientModal .neu-button');
    const originalText = btn.innerHTML;
    btn.innerHTML = '<i class="fas fa-spinner loading-spinner"></i> Adding...';
    btn.disabled = true;
    
    try {
        const response = await fetch('/api/patients', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                full_name: fullName,
                age: parseInt(age) || null,
                gender: gender || null,
                village: village || null,
                condition: condition || null,
                device_mac: deviceMac || null
            })
        });
        
        const result = await response.json();
        
        if (response.ok) {
            window.location.reload();
        } else {
            alert('Error: ' + result.message);
        }
    } catch (err) {
        alert('Connection error');
    } finally {
        btn.innerHTML = originalText;
        btn.disabled = false;
    }
}

async function deletePatient(patientId, patientName) {
    if (!confirm(`Are you sure you want to remove ${patientName}?`)) {
        return;
    }
    
    try {
        const response = await fetch(`/api/patients/${patientId}`, {
            method: 'DELETE'
        });
        
        if (response.ok) {
            window.location.reload();
        } else {
            alert('Error deleting patient');
        }
    } catch (err) {
        alert('Connection error');
    }
}

// ============================================
// VITAL SIGNS
// ============================================

function startVitalRefresh(patientId) {
    stopVitalRefresh();
    vitalRefreshInterval = setInterval(() => refreshVitals(patientId), 30000); // 30 seconds
    refreshVitals(patientId); // Immediate first refresh
}

function stopVitalRefresh() {
    if (vitalRefreshInterval) {
        clearInterval(vitalRefreshInterval);
        vitalRefreshInterval = null;
    }
}

async function refreshVitals(patientId) {
    try {
        const response = await fetch(`/api/patient/${patientId}/latest`);
        const data = await response.json();
        
        if (data) {
            updateVitalDisplay(data);
        }
        
        // Also update chart if on patient view
        if (typeof loadVitalsChart === 'function') {
            loadVitalsChart(patientId);
        }
    } catch (err) {
        console.error('Failed to refresh vitals:', err);
    }
}

function updateVitalDisplay(data) {
    const hrEl = document.getElementById('heartRate');
    const spo2El = document.getElementById('bloodOxygen');
    const tempEl = document.getElementById('temperature');
    
    if (hrEl) hrEl.textContent = data.heart_rate || '--';
    if (spo2El) spo2El.textContent = data.blood_oxygen || '--';
    if (tempEl) tempEl.textContent = data.temperature || '--';
    
    // Update status colors
    updateVitalStatus(data);
}

function updateVitalStatus(data) {
    // Heart rate status
    if (data.heart_rate) {
        const hr = data.heart_rate;
        const hrEl = document.getElementById('heartRate');
        if (hr < 60 || hr > 100) {
            hrEl?.parentElement?.classList.add('status-warning');
        } else {
            hrEl?.parentElement?.classList.remove('status-warning');
        }
    }
    
    // Oxygen status
    if (data.blood_oxygen) {
        const spo2 = data.blood_oxygen;
        const spo2El = document.getElementById('bloodOxygen');
        if (spo2 < 95) {
            spo2El?.parentElement?.classList.add('status-warning');
        } else {
            spo2El?.parentElement?.classList.remove('status-warning');
        }
    }
    
    // Temperature status
    if (data.temperature) {
        const temp = data.temperature;
        const tempEl = document.getElementById('temperature');
        if (temp > 38.0) {
            tempEl?.parentElement?.classList.add('status-critical');
        } else if (temp > 37.5) {
            tempEl?.parentElement?.classList.add('status-warning');
        } else {
            tempEl?.parentElement?.classList.remove('status-warning', 'status-critical');
        }
    }
}

// ============================================
// ALERTS MANAGEMENT
// ============================================

async function resolveAlert(alertId) {
    try {
        const response = await fetch(`/api/alerts/${alertId}/resolve`, {
            method: 'POST'
        });
        
        if (response.ok) {
            // Remove alert from DOM or reload
            const alertElement = document.querySelector(`[data-alert-id="${alertId}"]`);
            if (alertElement) {
                alertElement.remove();
            } else {
                window.location.reload();
            }
        }
    } catch (err) {
        alert('Error resolving alert');
    }
}

async function resolveAllAlerts(patientId = null) {
    if (!confirm('Mark all alerts as resolved?')) {
        return;
    }
    
    try {
        const response = await fetch('/api/alerts/resolve-all', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ patient_id: patientId })
        });
        
        if (response.ok) {
            window.location.reload();
        }
    } catch (err) {
        alert('Error resolving alerts');
    }
}

function filterAlerts(type) {
    const tabs = document.querySelectorAll('.filter-tab');
    tabs.forEach(t => t.classList.remove('active'));
    
    if (event && event.target) {
        event.target.classList.add('active');
    }
    
    const cards = document.querySelectorAll('.alert-card');
    cards.forEach(card => {
        const isResolved = card.dataset.resolved === 'True';
        const alertType = card.dataset.type;
        
        if (type === 'all') {
            card.style.display = 'block';
        } else if (type === 'active') {
            card.style.display = isResolved ? 'none' : 'block';
        } else if (type === 'critical') {
            card.style.display = alertType === 'critical' ? 'block' : 'none';
        }
    });
}

// ============================================
// EXPORT FUNCTIONS
// ============================================

function exportPatientData(patientId) {
    window.location.href = `/api/patient/${patientId}/export`;
}

// ============================================
// DEVICE MANAGEMENT
// ============================================

function showAddDeviceModal() {
    const modal = document.getElementById('addDeviceModal');
    if (modal) modal.classList.remove('hidden');
}

function hideAddDeviceModal() {
    const modal = document.getElementById('addDeviceModal');
    if (modal) modal.classList.add('hidden');
}

async function registerDevice() {
    const deviceName = document.getElementById('deviceName')?.value;
    const deviceType = document.getElementById('deviceType')?.value;
    const macAddress = document.getElementById('deviceMac')?.value;
    
    if (!deviceName || !macAddress) {
        alert('Device name and MAC address are required');
        return;
    }
    
    try {
        const response = await fetch('/api/devices', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                device_name: deviceName,
                device_type: deviceType || 'pulse_oximeter',
                mac_address: macAddress
            })
        });
        
        if (response.ok) {
            window.location.reload();
        } else {
            alert('Error registering device');
        }
    } catch (err) {
        alert('Connection error');
    }
}

// ============================================
// UTILITY FUNCTIONS
// ============================================

function formatTime(timestamp) {
    const date = new Date(timestamp);
    return date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
}

function formatDate(timestamp) {
    const date = new Date(timestamp);
    return date.toLocaleDateString([], { month: 'short', day: 'numeric' });
}

function showToast(message, type = 'info') {
    const toast = document.createElement('div');
    toast.style.cssText = `
        position: fixed;
        bottom: 100px;
        left: 50%;
        transform: translateX(-50%);
        background: ${type === 'success' ? 'var(--success-green)' : 'var(--danger-red)'};
        color: white;
        padding: 12px 24px;
        border-radius: 30px;
        font-size: 14px;
        z-index: 10000;
        box-shadow: 0 4px 12px rgba(0,0,0,0.3);
    `;
    toast.textContent = message;
    document.body.appendChild(toast);
    
    setTimeout(() => toast.remove(), 3000);
}

// ============================================
// CLEANUP
// ============================================

window.addEventListener('beforeunload', () => {
    stopVitalRefresh();
    if (alertsRefreshInterval) {
        clearInterval(alertsRefreshInterval);
    }
});

// ============================================
// MAKE FUNCTIONS GLOBAL
// ============================================

window.showAddPatientModal = showAddPatientModal;
window.hideAddPatientModal = hideAddPatientModal;
window.addPatient = addPatient;
window.deletePatient = deletePatient;
window.resolveAlert = resolveAlert;
window.resolveAllAlerts = resolveAllAlerts;
window.filterAlerts = filterAlerts;
window.exportPatientData = exportPatientData;
window.showAddDeviceModal = showAddDeviceModal;
window.hideAddDeviceModal = hideAddDeviceModal;
window.registerDevice = registerDevice;