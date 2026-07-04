/**
 * Dashboard — Fetch stats, render table, animate metrics
 */
document.addEventListener('DOMContentLoaded', () => {
    fetchDashboardStats();
    fetchRecentAnalyses();
    animateProgressBars();
});

async function fetchDashboardStats() {
    try {
        const res = await fetch('/api/dashboard-stats');
        const data = await res.json();

        const totalEl = document.getElementById('totalAnalyses');
        const commonEl = document.getElementById('mostCommon');
        const confEl = document.getElementById('avgConfidence');

        if (data.total_analyses > 0) {
            totalEl.innerHTML = '';
            const valSpan = document.createElement('span');
            totalEl.appendChild(valSpan);
            animateValue(valSpan, 0, data.total_analyses, 1200);

            if (data.monthly_change) {
                const change = document.createElement('span');
                change.className = 'stat-change positive';
                change.textContent = `+${data.monthly_change}% this month`;
                totalEl.appendChild(change);
            }

            commonEl.textContent = data.most_common;

            confEl.innerHTML = '';
            const confSpan = document.createElement('span');
            confEl.appendChild(confSpan);
            animateValue(confSpan, 0, data.avg_confidence, 1200);

            if (data.confidence_change) {
                const cc = document.createElement('span');
                cc.className = 'stat-change positive';
                cc.textContent = `+${data.confidence_change}% change`;
                confEl.appendChild(cc);
            }
        } else {
            totalEl.innerHTML = '<span style="font-size:1.5rem;">0</span>';
            commonEl.textContent = 'No data yet';
            confEl.innerHTML = '<span style="font-size:1.5rem;">—</span>';
        }
    } catch (e) {
        console.error('Failed to fetch dashboard stats:', e);
    }
}

async function fetchRecentAnalyses() {
    try {
        const res = await fetch('/api/recent-analyses');
        const data = await res.json();
        const tbody = document.getElementById('recentAnalysesBody');

        if (data.length === 0) return;

        tbody.innerHTML = '';
        data.slice(0, 10).forEach(analysis => {
            const tr = document.createElement('tr');
            tr.innerHTML = `
                <td class="table-id">${analysis.id}</td>
                <td style="font-weight:500;">${analysis.patient_name}</td>
                <td>${analysis.date}</td>
                <td>${analysis.condition} <span class="badge badge-outline" style="margin-left:4px;">${analysis.abbreviation || ''}</span></td>
                <td>
                    <span class="table-confidence">
                        <span class="dot"></span>
                        ${analysis.confidence}%
                    </span>
                </td>
                <td><span class="badge ${getRiskBadgeClass(analysis.risk_level)}">${analysis.risk_level}</span></td>
                <td><span class="badge ${getStatusBadgeClass(analysis.status)}">${analysis.status}</span></td>
            `;
            tbody.appendChild(tr);
        });
    } catch (e) {
        console.error('Failed to fetch recent analyses:', e);
    }
}
