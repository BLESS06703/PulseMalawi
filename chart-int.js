// ============================================
// PULSE MALAWI - Chart Initialization
// Real-time vital signs visualization
// ============================================

let vitalsChart = null;

function initVitalsChart() {
    const canvas = document.getElementById('vitalsChart');
    if (!canvas) return;
    
    const ctx = canvas.getContext('2d');
    
    // Destroy existing chart
    if (vitalsChart) {
        vitalsChart.destroy();
    }
    
    vitalsChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: [],
            datasets: [
                {
                    label: 'Heart Rate',
                    borderColor: '#ff4757',
                    backgroundColor: 'transparent',
                    data: [],
                    tension: 0.3,
                    pointRadius: 0,
                    borderWidth: 2
                },
                {
                    label: 'SpO2',
                    borderColor: '#00e5ff',
                    backgroundColor: 'transparent',
                    data: [],
                    tension: 0.3,
                    pointRadius: 0,
                    borderWidth: 2
                },
                {
                    label: 'Temperature',
                    borderColor: '#fbbf24',
                    backgroundColor: 'transparent',
                    data: [],
                    tension: 0.3,
                    pointRadius: 0,
                    borderWidth: 2,
                    yAxisID: 'y1'
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            interaction: {
                mode: 'index',
                intersect: false
            },
            scales: {
                y: {
                    min: 0,
                    max: 150,
                    grid: {
                        color: 'rgba(255, 255, 255, 0.05)'
                    },
                    ticks: {
                        color: '#8899a6'
                    },
                    title: {
                        display: true,
                        text: 'BPM / %',
                        color: '#8899a6'
                    }
                },
                y1: {
                    position: 'right',
                    min: 35,
                    max: 40,
                    grid: {
                        display: false
                    },
                    ticks: {
                        color: '#fbbf24'
                    },
                    title: {
                        display: true,
                        text: '°C',
                        color: '#fbbf24'
                    }
                },
                x: {
                    ticks: {
                        color: '#8899a6',
                        maxTicksLimit: 6
                    },
                    grid: {
                        display: false
                    }
                }
            },
            plugins: {
                legend: {
                    labels: {
                        color: '#ffffff',
                        usePointStyle: true,
                        boxWidth: 8
                    }
                },
                tooltip: {
                    mode: 'index',
                    intersect: false
                }
            }
        }
    });
}

async function loadVitalsChart(patientId) {
    try {
        // Get last 24 hours of data
        const response = await fetch(`/api/patient/${patientId}/vitals/range?days=1`);
        const vitals = await response.json();
        
        if (vitals.length === 0) return;
        
        // Sort by timestamp
        vitals.sort((a, b) => new Date(a.timestamp) - new Date(b.timestamp));
        
        // Format labels
        const labels = vitals.map(v => {
            const date = new Date(v.timestamp);
            return date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
        });
        
        // Extract data
        const hrData = vitals.map(v => v.heart_rate);
        const spo2Data = vitals.map(v => v.blood_oxygen);
        const tempData = vitals.map(v => v.temperature);
        
        // Update chart
        if (vitalsChart) {
            vitalsChart.data.labels = labels;
            vitalsChart.data.datasets[0].data = hrData;
            vitalsChart.data.datasets[1].data = spo2Data;
            vitalsChart.data.datasets[2].data = tempData;
            vitalsChart.update('none');
        } else {
            initVitalsChart();
            if (vitalsChart) {
                vitalsChart.data.labels = labels;
                vitalsChart.data.datasets[0].data = hrData;
                vitalsChart.data.datasets[1].data = spo2Data;
                vitalsChart.data.datasets[2].data = tempData;
                vitalsChart.update();
            }
        }
    } catch (err) {
        console.error('Failed to load chart data:', err);
    }
}

function updateRealtimeChart(reading) {
    if (!vitalsChart) return;
    
    const now = new Date();
    const timeLabel = now.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
    
    // Add new data point
    vitalsChart.data.labels.push(timeLabel);
    vitalsChart.data.datasets[0].data.push(reading.heart_rate);
    vitalsChart.data.datasets[1].data.push(reading.blood_oxygen);
    vitalsChart.data.datasets[2].data.push(reading.temperature);
    
    // Keep only last 50 points
    if (vitalsChart.data.labels.length > 50) {
        vitalsChart.data.labels.shift();
        vitalsChart.data.datasets.forEach(ds => ds.data.shift());
    }
    
    vitalsChart.update('none');
}

// Initialize on page load if chart exists
document.addEventListener('DOMContentLoaded', () => {
    if (document.getElementById('vitalsChart')) {
        initVitalsChart();
    }
});

// Make functions global
window.initVitalsChart = initVitalsChart;
window.loadVitalsChart = loadVitalsChart;
window.updateRealtimeChart = updateRealtimeChart;