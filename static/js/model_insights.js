/**
 * Model Insights — Theme-aware Chart.js scripts and performance dashboards
 */
document.addEventListener('DOMContentLoaded', () => {
    initModelCharts();

    // Hook export metrics button
    const exportBtn = document.getElementById('exportMetricsBtn');
    if (exportBtn) {
        exportBtn.addEventListener('click', () => {
            Toast.show('Export Metrics', 'Clinical validation accuracy scores exported to CSV format.', 'success', 3000);
        });
    }
});

// Confusion matrix tab toggle
function showConfusion(model, btn) {
    document.getElementById('confusionCNN').classList.add('hidden');
    document.getElementById('confusionRF').classList.add('hidden');
    document.getElementById('confusionSVM').classList.add('hidden');

    document.querySelectorAll('.confusion-tab').forEach(tab => {
        tab.classList.remove('btn-primary');
        tab.classList.add('btn-outline');
    });

    const map = { cnn: 'confusionCNN', rf: 'confusionRF', svm: 'confusionSVM' };
    const selectedEl = document.getElementById(map[model]);
    if (selectedEl) selectedEl.classList.remove('hidden');
    
    btn.classList.remove('btn-outline');
    btn.classList.add('btn-primary');
}

function initModelCharts() {
    const isDark = document.body.classList.contains('dark-mode');
    const textColor = isDark ? '#94a3b8' : '#64748b';
    const gridColor = isDark ? 'rgba(51, 65, 85, 0.3)' : 'rgba(226, 232, 240, 0.7)';

    // Destruct previous chart instances
    const featChartEl = Chart.getChart('featureImportanceChart');
    if (featChartEl) featChartEl.destroy();

    const histChartEl = Chart.getChart('trainingHistoryChart');
    if (histChartEl) histChartEl.destroy();

    // 1. Feature Importance (Random Forest)
    const featCtx = document.getElementById('featureImportanceChart');
    if (featCtx) {
        new Chart(featCtx, {
            type: 'bar',
            data: {
                labels: ['Family History', 'Stress Level', 'Age', 'Diet Quality', 'Sleep Hours', 'Smoking Habits', 'Biological Sex'],
                datasets: [{
                    data: [0.28, 0.22, 0.18, 0.12, 0.09, 0.07, 0.04],
                    backgroundColor: [
                        '#4f46e5', '#6366f1', '#818cf8', '#06b6d4',
                        '#10b981', '#34d399', '#a7f3d0'
                    ],
                    borderRadius: 6,
                    borderSkipped: false,
                    barThickness: 20
                }]
            },
            options: {
                indexAxis: 'y',
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { display: false },
                    tooltip: {
                        backgroundColor: isDark ? '#1e293b' : '#0f172a',
                        titleColor: '#ffffff',
                        bodyColor: '#ffffff',
                        cornerRadius: 8,
                        padding: 10,
                        callbacks: {
                            label: ctx => `Relative Weight: ${(ctx.raw * 100).toFixed(1)}%`
                        }
                    }
                },
                scales: {
                    x: {
                        beginAtZero: true,
                        max: 0.35,
                        grid: { color: gridColor },
                        ticks: {
                            color: textColor,
                            callback: v => (v * 100).toFixed(0) + '%'
                        }
                    },
                    y: {
                        grid: { display: false },
                        ticks: { color: textColor, font: { weight: '600' } }
                    }
                }
            }
        });
    }

    // 2. Training Curves (CNN History)
    const histCtx = document.getElementById('trainingHistoryChart');
    if (histCtx) {
        // Generate synthetic training history
        const epochs = Array.from({ length: 50 }, (_, i) => i + 1);
        const trainAcc = epochs.map(e => {
            const base = 1 - 0.5 * Math.exp(-e / 10);
            return Math.min(0.98, base + (Math.random() - 0.5) * 0.02);
        });
        const valAcc = epochs.map(e => {
            const base = 1 - 0.55 * Math.exp(-e / 12);
            return Math.min(0.95, base + (Math.random() - 0.5) * 0.03);
        });
        const trainLoss = epochs.map(e => {
            return Math.max(0.05, 0.8 * Math.exp(-e / 8) + (Math.random() - 0.5) * 0.03);
        });
        const valLoss = epochs.map(e => {
            return Math.max(0.08, 0.85 * Math.exp(-e / 10) + (Math.random() - 0.5) * 0.04);
        });

        // Filter epochs to keep chart rendering clean
        const filterFn = (_, i) => i % 5 === 0 || i === 49;
        const xLabels = epochs.filter(filterFn).map(e => `E${e}`);

        new Chart(histCtx, {
            type: 'line',
            data: {
                labels: xLabels,
                datasets: [
                    {
                        label: 'Train Accuracy',
                        data: trainAcc.filter(filterFn),
                        borderColor: '#4f46e5',
                        backgroundColor: 'rgba(79, 70, 229, 0.05)',
                        fill: false,
                        tension: 0.35,
                        pointRadius: 4,
                        borderWidth: 2.5
                    },
                    {
                        label: 'Val Accuracy',
                        data: valAcc.filter(filterFn),
                        borderColor: '#10b981',
                        fill: false,
                        tension: 0.35,
                        pointRadius: 4,
                        borderWidth: 2,
                        borderDash: [5, 3]
                    },
                    {
                        label: 'Train Loss',
                        data: trainLoss.filter(filterFn),
                        borderColor: '#f59e0b',
                        fill: false,
                        tension: 0.35,
                        pointRadius: 4,
                        borderWidth: 2,
                        yAxisID: 'y1'
                    },
                    {
                        label: 'Val Loss',
                        data: valLoss.filter(filterFn),
                        borderColor: '#ef4444',
                        fill: false,
                        tension: 0.35,
                        pointRadius: 4,
                        borderWidth: 2,
                        borderDash: [5, 3],
                        yAxisID: 'y1'
                    }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                interaction: { mode: 'index', intersect: false },
                plugins: {
                    legend: {
                        position: 'top',
                        labels: {
                            usePointStyle: true,
                            pointStyle: 'line',
                            padding: 14,
                            color: textColor,
                            font: { weight: '600' }
                        }
                    }
                },
                scales: {
                    y: {
                        type: 'linear',
                        position: 'left',
                        title: { display: true, text: 'Model Accuracy', color: textColor, font: { weight: '600' } },
                        min: 0.4,
                        max: 1,
                        grid: { color: gridColor },
                        ticks: {
                            color: textColor,
                            callback: v => (v * 100).toFixed(0) + '%'
                        }
                    },
                    y1: {
                        type: 'linear',
                        position: 'right',
                        title: { display: true, text: 'Loss Index', color: textColor, font: { weight: '600' } },
                        min: 0,
                        max: 1,
                        ticks: { color: textColor },
                        grid: { drawOnChartArea: false }
                    },
                    x: {
                        grid: { display: false },
                        ticks: { color: textColor }
                    }
                }
            }
        });
    }
}

// Global reference for theme-aware callbacks
window.initCharts = typeof window.initCharts === 'function' ? window.initCharts : () => {
    initModelCharts();
};
