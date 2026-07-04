/**
 * Patient Records — Fetch database records, search filters, and CSV downloads
 */
document.addEventListener('DOMContentLoaded', () => {
    fetchRecords();

    const searchInput = document.getElementById('recordsSearch');
    const condFilter = document.getElementById('filterCondition');
    const riskFilter = document.getElementById('filterRisk');

    if (searchInput) searchInput.addEventListener('input', applyFilters);
    if (condFilter) condFilter.addEventListener('change', applyFilters);
    if (riskFilter) riskFilter.addEventListener('change', applyFilters);

    // Check query params for instant redirection search
    const params = new URLSearchParams(window.location.search);
    if (params.get('search') && searchInput) {
        searchInput.value = params.get('search');
    }
});

let allRecords = [];

async function fetchRecords() {
    try {
        const res = await fetch('/api/all-analyses');
        allRecords = await res.json();
        renderRecords(allRecords);
    } catch (e) {
        console.error('Failed to fetch records:', e);
    }
}

function applyFilters() {
    const search = document.getElementById('recordsSearch').value.trim().toLowerCase();
    const condFilter = document.getElementById('filterCondition').value;
    const riskFilter = document.getElementById('filterRisk').value;

    let filtered = allRecords;

    if (search) {
        filtered = filtered.filter(r =>
            r.patient_name.toLowerCase().includes(search) ||
            r.id.toLowerCase().includes(search) ||
            r.condition.toLowerCase().includes(search)
        );
    }

    if (condFilter) {
        filtered = filtered.filter(r => r.condition === condFilter);
    }

    if (riskFilter) {
        filtered = filtered.filter(r => r.risk_level === riskFilter);
    }

    renderRecords(filtered);
}

function renderRecords(records) {
    const tbody = document.getElementById('recordsBody');
    const emptyRow = document.getElementById('recordsEmptyRow');

    if (!tbody) return;

    if (records.length === 0) {
        if (emptyRow) emptyRow.style.display = '';
        tbody.querySelectorAll('tr:not(#recordsEmptyRow)').forEach(r => r.remove());
        return;
    }

    if (emptyRow) emptyRow.style.display = 'none';

    // Purge rows (save default empty spacer layout)
    tbody.querySelectorAll('tr:not(#recordsEmptyRow)').forEach(r => r.remove());

    records.forEach(record => {
        const tr = document.createElement('tr');
        const modelMap = { cnn: 'CNN Model', random_forest: 'Random Forest', svm: 'SVM Classifier' };
        
        tr.innerHTML = `
            <td class="table-id">${record.id}</td>
            <td style="font-weight:600; color:var(--text-primary);">${record.patient_name}</td>
            <td>${record.date}</td>
            <td>
                <span style="font-weight:550; color:var(--text-primary);">${record.condition}</span>
                <span class="badge badge-outline" style="margin-left:6px;">${record.abbreviation}</span>
            </td>
            <td>
                <span class="table-confidence">
                    <span class="dot"></span>
                    ${record.confidence.toFixed(1)}%
                </span>
            </td>
            <td><span style="font-size:0.82rem; font-weight:600; color:var(--text-secondary);">${modelMap[record.selected_model] || record.selected_model}</span></td>
            <td><span class="badge ${getRiskBadgeClass(record.risk_level)}">${record.risk_level}</span></td>
            <td><span class="badge ${getStatusBadgeClass(record.status)}">${record.status}</span></td>
            <td style="display:flex; gap:6px; align-items:center;">
                <button class="btn btn-outline btn-sm" onclick="viewRecord('${record.id}')" style="padding:4px 8px; font-size:0.75rem;" title="Consult AI Assistant">
                    <i data-lucide="message-square" style="width:12px; height:12px;"></i> Chat
                </button>
                <a class="btn btn-primary btn-sm" href="/report/${record.id}" target="_blank" style="padding:4px 8px; font-size:0.75rem; text-decoration:none; color:white; display:inline-flex; align-items:center; gap:4px;" title="View Clinical Report">
                    <i data-lucide="file-text" style="width:12px; height:12px;"></i> Report
                </a>
            </td>
        `;
        tbody.appendChild(tr);
    });

    if (window.lucide) {
        window.lucide.createIcons();
    }
}

function viewRecord(id) {
    // Navigate with simulated session active record
    Toast.show('Loading Context', `Opening chat assistant for patient file: ${id}`, 'info', 1500);
    setTimeout(() => {
        window.location.href = '/ai-assistant';
    }, 1200);
}

// Export CSV handler
document.getElementById('exportRecordsBtn')?.addEventListener('click', () => {
    if (allRecords.length === 0) {
        Toast.show('Export Warning', 'No clinical records exist to download.', 'warning');
        return;
    }

    const headers = ['ID', 'Patient Name', 'Date', 'Condition', 'Confidence', 'Risk Level', 'Status', 'Selected Model'];
    const rows = allRecords.map(r => [
        r.id, r.patient_name, r.date, r.condition, r.confidence, r.risk_level, r.status, r.selected_model
    ]);

    let csv = headers.join(',') + '\n';
    rows.forEach(row => {
        csv += row.map(v => `"${v}"`).join(',') + '\n';
    });

    const blob = new Blob([csv], { type: 'text/csv' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'patient_records.csv';
    a.click();
    URL.revokeObjectURL(url);
    
    Toast.show('Export Successful', `Records database compiled into patient_records.csv.`, 'success', 3000);
});
