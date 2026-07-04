/**
 * Visual Analytics — Dynamic theme-aware Chart.js scripts for cohort analysis
 */
document.addEventListener('DOMContentLoaded', () => {
    initCharts();

    // Export button
    const exportBtn = document.getElementById('exportDataBtn');
    if (exportBtn) {
        exportBtn.addEventListener('click', () => {
            Toast.show('Export Successful', 'Cohort metrics database compiled and exported to CSV.', 'success', 3000);
        });
    }

    // Refresh button
    const refreshBtn = document.getElementById('refreshModelsBtn');
    if (refreshBtn) {
        refreshBtn.addEventListener('click', () => {
            Toast.show('Re-calibration Complete', 'Analytical pipeline metrics re-computed against latest cohort files.', 'success', 2500);
            // Reinitialize charts
            initCharts();
        });
    }
});

function initCharts() {
    // Determine current theme settings
    const isDark = document.body.classList.contains('dark-mode');
    const textColor = isDark ? '#94a3b8' : '#64748b';
    const gridColor = isDark ? 'rgba(51, 65, 85, 0.3)' : 'rgba(226, 232, 240, 0.7)';
    const titleColor = isDark ? '#f8fafc' : '#0f172a';

    // Default font configuration
    Chart.defaults.font.family = "'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif";
    Chart.defaults.font.size = 11;
    Chart.defaults.color = textColor;

    // Destroy existing charts to prevent canvas re-drawing overlap
    const chartIds = ['conditionDistChart', 'riskLevelChart', 'confidenceHistChart', 'accuracyTrendChart', 'ageRiskChart', 'lifestyleChart'];
    chartIds.forEach(id => {
        const chartEl = Chart.getChart(id);
        if (chartEl) chartEl.destroy();
    });

    // 1. Condition Distribution (Donut Chart)
    const conditionCtx = document.getElementById('conditionDistChart');
    if (conditionCtx) {
        new Chart(conditionCtx, {
            type: 'doughnut',
            data: {
                labels: ['Androgenetic (AGA)', 'Normal (NORM)', 'Areata (AA)'],
                datasets: [{
                    data: [60, 25, 15],
                    backgroundColor: ['#4f46e5', '#0ea5e9', '#10b981'],
                    borderWidth: isDark ? 2 : 1,
                    borderColor: isDark ? '#1e293b' : '#ffffff',
                    hoverOffset: 6
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                cutout: '72%',
                plugins: {
                    legend: {
                        position: 'bottom',
                        labels: {
                            usePointStyle: true,
                            pointStyle: 'circle',
                            padding: 14,
                            color: textColor,
                            font: { size: 10, weight: '600' }
                        }
                    },
                    tooltip: {
                        backgroundColor: isDark ? '#1e293b' : '#0f172a',
                        titleColor: '#ffffff',
                        bodyColor: '#ffffff',
                        cornerRadius: 8,
                        padding: 10,
                        callbacks: {
                            label: (ctx) => ` ${ctx.label}: ${ctx.raw}%`
                        }
                    }
                }
            },
            plugins: [{
                id: 'centerText',
                afterDraw(chart) {
                    const { ctx, width, height } = chart;
                    ctx.save();
                    ctx.font = 'bold 24px Inter';
                    ctx.fillStyle = titleColor;
                    ctx.textAlign = 'center';
                    ctx.textBaseline = 'middle';
                    ctx.fillText('60%', width / 2, height / 2 - 8);
                    ctx.font = '600 10px Inter';
                    ctx.fillStyle = textColor;
                    ctx.fillText('AGA Major', width / 2, height / 2 + 14);
                    ctx.restore();
                }
            }]
        });
    }

    // 2. Risk Level Stratification (Bar Chart)
    const riskCtx = document.getElementById('riskLevelChart');
    if (riskCtx) {
        new Chart(riskCtx, {
            type: 'bar',
            data: {
                labels: ['Low', 'Moderate', 'High', 'Critical'],
                datasets: [{
                    data: [35, 45, 55, 15],
                    backgroundColor: ['#10b981', '#f59e0b', '#f97316', '#ef4444'],
                    borderRadius: 6,
                    borderSkipped: false,
                    barThickness: 28
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: { legend: { display: false } },
                scales: {
                    y: {
                        beginAtZero: true,
                        max: 100,
                        grid: { color: gridColor },
                        ticks: { color: textColor }
                    },
                    x: {
                        grid: { display: false },
                        ticks: { color: textColor, font: { weight: '600' } }
                    }
                }
            }
        });
    }

    // 3. AI Confidence Scores (Histogram)
    const confCtx = document.getElementById('confidenceHistChart');
    if (confCtx) {
        new Chart(confCtx, {
            type: 'bar',
            data: {
                labels: ['<70%', '70-80%', '80-90%', '90-95%', '95%+'],
                datasets: [{
                    data: [3, 8, 22, 42, 25],
                    backgroundColor: ['#ef4444', '#f97316', '#f59e0b', '#6366f1', '#4f46e5'],
                    borderRadius: 4,
                    borderSkipped: false,
                    barThickness: 24
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: { legend: { display: false } },
                scales: {
                    y: {
                        beginAtZero: true,
                        grid: { color: gridColor },
                        ticks: { color: textColor }
                    },
                    x: {
                        grid: { display: false },
                        ticks: { color: textColor }
                    }
                }
            }
        });
    }

    // 4. Accuracy Trend (Line Chart)
    const trendCtx = document.getElementById('accuracyTrendChart');
    if (trendCtx) {
        new Chart(trendCtx, {
            type: 'line',
            data: {
                labels: ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep'],
                datasets: [
                    {
                        label: 'Predicted Calibration',
                        data: [88, 89, 90, 91, 92, 93, 93, 94, 95],
                        borderColor: '#4f46e5',
                        backgroundColor: 'rgba(79, 70, 229, 0.08)',
                        fill: true,
                        tension: 0.4,
                        pointRadius: 4,
                        pointBackgroundColor: '#4f46e5',
                        borderWidth: 2.5
                    },
                    {
                        label: 'Actual Diagnosis',
                        data: [87, 88, 89, 90, 91, 92, 93, 93, 94],
                        borderColor: '#06b6d4',
                        borderDash: [5, 4],
                        tension: 0.4,
                        pointRadius: 4,
                        pointBackgroundColor: '#06b6d4',
                        borderWidth: 2
                    }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: 'top',
                        align: 'end',
                        labels: {
                            usePointStyle: true,
                            pointStyle: 'circle',
                            padding: 12,
                            color: textColor,
                            font: { weight: '600' }
                        }
                    }
                },
                scales: {
                    y: {
                        min: 84,
                        max: 100,
                        grid: { color: gridColor },
                        ticks: { color: textColor, callback: v => v + '%' }
                    },
                    x: {
                        grid: { display: false },
                        ticks: { color: textColor }
                    }
                }
            }
        });
    }

    // 5. Age vs Progression Risk (Scatter Chart)
    const scatterCtx = document.getElementById('ageRiskChart');
    if (scatterCtx) {
        const scatterData = [];
        const riskColors = [];
        for (let i = 0; i < 40; i++) {
            const age = 20 + Math.random() * 45;
            const risk = Math.min(4, Math.max(1, 1 + (age - 20) / 15 + (Math.random() - 0.3) * 1.5));
            scatterData.push({ x: age, y: risk });
            riskColors.push(risk >= 3.2 ? '#ef4444' : risk >= 2.5 ? '#f97316' : risk >= 1.8 ? '#f59e0b' : '#10b981');
        }

        new Chart(scatterCtx, {
            type: 'scatter',
            data: {
                datasets: [{
                    data: scatterData,
                    backgroundColor: riskColors,
                    pointRadius: 6,
                    pointHoverRadius: 8
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: { legend: { display: false } },
                scales: {
                    y: {
                        title: { display: true, text: 'Progression Risk Score', color: textColor, font: { weight: '600' } },
                        ticks: {
                            color: textColor,
                            callback: v => ['', 'Low', 'Mod', 'High', 'Crit'][Math.round(v)] || ''
                        },
                        min: 0,
                        max: 4.5,
                        grid: { color: gridColor }
                    },
                    x: {
                        title: { display: true, text: 'Patient Age Index', color: textColor, font: { weight: '600' } },
                        ticks: { color: textColor },
                        min: 15,
                        max: 70,
                        grid: { color: gridColor }
                    }
                }
            }
        });
    }

    // 6. Lifestyle Factors (Horizontal Bar)
    const lifeCtx = document.getElementById('lifestyleChart');
    if (lifeCtx) {
        new Chart(lifeCtx, {
            type: 'bar',
            data: {
                labels: ['Stress Factor', 'Sleep Disruption', 'Protein Deficit', 'Tobacco Use'],
                datasets: [{
                    data: [0.78, 0.52, 0.65, 0.41],
                    backgroundColor: ['#ef4444', '#4f46e5', '#0ea5e9', '#ef4444'],
                    borderRadius: 4,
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
                        callbacks: {
                            label: ctx => `Correlation Index: ${ctx.raw.toFixed(2)}`
                        }
                    }
                },
                scales: {
                    x: {
                        min: 0,
                        max: 1,
                        grid: { color: gridColor },
                        ticks: { color: textColor, callback: v => v.toFixed(1) }
                    },
                    y: {
                        grid: { display: false },
                        ticks: { color: textColor, font: { weight: '600' } }
                    }
                }
            }
        });
    }
}
