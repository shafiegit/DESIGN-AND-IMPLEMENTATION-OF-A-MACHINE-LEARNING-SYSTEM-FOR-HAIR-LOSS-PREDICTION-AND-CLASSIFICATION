/**
 * Care Recommendations — Load recommendations from prediction, render circular progress, print report
 */
document.addEventListener('DOMContentLoaded', () => {
    loadRecommendations();

    // Hook printing action
    const exportBtn = document.getElementById('exportRecsBtn');
    if (exportBtn) {
        exportBtn.addEventListener('click', () => {
            const lastPrediction = sessionStorage.getItem('lastPrediction');
            if (lastPrediction) {
                const data = JSON.parse(lastPrediction);
                if (data.analysis_id) {
                    window.open('/report/' + data.analysis_id, '_blank');
                } else {
                    window.print();
                }
            } else {
                window.print();
            }
        });
    }
});

function loadRecommendations() {
    const lastPrediction = sessionStorage.getItem('lastPrediction');
    if (!lastPrediction) return;

    try {
        const data = JSON.parse(lastPrediction);
        if (!data.recommendations || data.recommendations.error) return;

        document.getElementById('recsEmpty').classList.add('hidden');
        document.getElementById('recsContent').classList.remove('hidden');

        const recs = data.recommendations;

        // Diagnosis badge & description
        document.getElementById('recsDiagnosisBadge').textContent = recs.condition;
        document.getElementById('recsDescription').textContent = recs.description;

        // Risk Assessment Circular Gauge
        if (recs.risk_score) {
            const score = recs.risk_score.score;
            const level = recs.risk_score.level;
            
            // Populate score text
            document.getElementById('riskGaugeValue').textContent = score + '%';

            // SVG circle dash offset calculation
            const circle = document.getElementById('riskRingFill');
            if (circle) {
                const radius = circle.r.baseVal.value;
                const circumference = 2 * Math.PI * radius; // ~314.16
                const offset = circumference - (score / 100) * circumference;
                circle.style.strokeDasharray = `${circumference}`;
                circle.style.strokeDashoffset = `${offset}`;

                // Dynamic coloring of circular indicator
                const colors = {
                    Low: '#10b981',       /* Emerald */
                    Medium: '#f59e0b',    /* Amber */
                    High: '#f97316',      /* Orange */
                    Critical: '#ef4444'   /* Rose */
                };
                circle.style.stroke = colors[level] || 'var(--color-primary-light)';
            }

            const labelEl = document.getElementById('riskGaugeLabel');
            labelEl.textContent = level + ' Progression Risk';
            
            const colorsHex = {
                Low: 'var(--color-success)',
                Medium: 'var(--color-warning)',
                High: 'var(--risk-high)',
                Critical: 'var(--color-danger)'
            };
            labelEl.style.color = colorsHex[level] || 'var(--color-primary-light)';
        }

        // Modifiable Risk Factors
        if (recs.risk_factors) {
            const modDiv = document.getElementById('riskFactorsModifiable');
            modDiv.innerHTML = '<div style="font-size:0.75rem; font-weight:700; color:var(--text-tertiary); text-transform:uppercase; letter-spacing:0.06em; margin-bottom:10px; border-bottom:1px solid var(--border-light); padding-bottom:4px;">Modifiable Factors</div>';
            recs.risk_factors.modifiable.forEach(f => {
                modDiv.innerHTML += `
                    <div style="font-size:0.85rem; color:var(--text-secondary); padding:4px 0; display:flex; align-items:center; gap:8px;">
                        <i data-lucide="check" style="width:14px; height:14px; color:var(--color-success);"></i> ${f}
                    </div>
                `;
            });
            modDiv.innerHTML += '<div style="font-size:0.75rem; font-weight:700; color:var(--text-tertiary); text-transform:uppercase; letter-spacing:0.06em; margin:16px 0 10px; border-bottom:1px solid var(--border-light); padding-bottom:4px;">Non-Modifiable Factors</div>';
            recs.risk_factors.non_modifiable.forEach(f => {
                modDiv.innerHTML += `
                    <div style="font-size:0.85rem; color:var(--text-tertiary); padding:4px 0; display:flex; align-items:center; gap:8px;">
                        <i data-lucide="lock" style="width:14px; height:14px; opacity:0.5;"></i> ${f}
                    </div>
                `;
            });
        }

        // Personalized Notes
        if (recs.personalized_notes && recs.personalized_notes.length > 0) {
            const notesDiv = document.getElementById('personalizedNotes');
            notesDiv.innerHTML = '';
            
            recs.personalized_notes.forEach(note => {
                const priorityClass = note.priority === 'high' ? 'badge-danger' : 'badge-warning';
                
                // Maps icons to Lucide keywords
                let lucideIcon = 'info';
                if (note.icon === '🧴' || note.icon === '🧪') lucideIcon = 'spray-can';
                if (note.icon === '💊') lucideIcon = 'pill';
                if (note.icon === '🥦' || note.icon === '🍎' || note.icon === '🌿') lucideIcon = 'apple';
                if (note.icon === '😴') lucideIcon = 'moon';
                if (note.icon === '🚬') lucideIcon = 'cigarette-off';
                if (note.icon === '⚡') lucideIcon = 'flame';

                notesDiv.innerHTML += `
                    <div style="background:var(--bg-input); padding:16px; border-radius:var(--radius-md); border-left:4px solid var(--color-primary-light); margin-bottom:4px;">
                        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
                            <span style="font-weight:700; font-size:0.82rem; text-transform:uppercase; color:var(--text-primary); display:flex; align-items:center; gap:6px;">
                                <i data-lucide="${lucideIcon}" style="width:16px; height:16px; color:var(--color-primary-light);"></i> ${note.category}
                            </span>
                            <span class="badge ${priorityClass}">${note.priority.toUpperCase()}</span>
                        </div>
                        <div style="font-size:0.88rem; color:var(--text-secondary); line-height:1.5;">${note.text}</div>
                    </div>
                `;
            });
        }

        // Topical, Oral, and Procedural Treatments
        renderTreatments('topicalTreatments', recs.topical_treatments, 'spray-can');
        renderTreatments('oralTreatments', recs.oral_treatments, 'pill');
        renderTreatments('proceduralTreatments', recs.procedural_treatments, 'scissors');

        // Lifestyle Modifications
        const lifestyleList = document.getElementById('lifestyleModifications');
        lifestyleList.innerHTML = '';
        recs.lifestyle_modifications.forEach(item => {
            lifestyleList.innerHTML += `
                <li style="padding: 10px 14px; background:var(--bg-input); border-radius:var(--radius-md); font-size:0.88rem; color:var(--text-secondary); display:flex; align-items:flex-start; gap:10px; border-left: 4px solid var(--color-success);">
                    <i data-lucide="leaf" style="width:16px; height:16px; color:var(--color-success); flex-shrink:0; margin-top:2px;"></i>
                    <span>${item}</span>
                </li>
            `;
        });

        // Follow-up Schedule
        document.getElementById('followUpSchedule').innerHTML = `
            <i data-lucide="clock" style="color:var(--color-primary-light); width:24px; height:24px; flex-shrink:0;"></i>
            <div>
                <div style="font-weight:700; color:var(--text-primary); font-size:0.95rem;">Recommended Clinical Timeline</div>
                <div style="font-size:0.88rem; color:var(--text-secondary); margin-top:2px;">${recs.follow_up_schedule}</div>
            </div>
        `;

        // Render Lucide icons
        if (window.lucide) {
            window.lucide.createIcons();
        }

    } catch (e) {
        console.error('Failed to load recommendations:', e);
    }
}

function renderTreatments(containerId, treatments, iconType) {
    const container = document.getElementById(containerId);
    if (!container || !treatments) return;

    container.innerHTML = '';
    treatments.forEach(t => {
        const evidenceClass = {
            'Strong': 'badge-success',
            'Moderate': 'badge-info',
            'Emerging': 'badge-review'
        }[t.evidence] || 'badge-outline';

        container.innerHTML += `
            <li style="padding:16px; background:var(--bg-input); border-radius:var(--radius-md); margin-bottom:12px; border:1px solid var(--border-light); list-style:none;">
                <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:10px;">
                    <span style="font-weight:700; font-size:0.95rem; color:var(--text-primary); display:flex; align-items:center; gap:8px;">
                        <i data-lucide="${iconType}" style="width:16px; height:16px; color:var(--color-primary-light);"></i> ${t.name}
                    </span>
                    <span class="badge ${evidenceClass}">${t.evidence} Evidence</span>
                </div>
                <div style="font-size:0.88rem; color:var(--text-secondary); line-height:1.5; margin-bottom:8px;">${t.protocol}</div>
                <div style="display:flex; align-items:center; gap:6px; font-size:0.8rem; color:var(--text-tertiary); font-weight:600;">
                    <i data-lucide="clock" style="width:12px; height:12px;"></i> Timeline: ${t.timeline}
                </div>
                ${t.notes ? `<div style="font-size:0.8rem; color:var(--text-tertiary); font-style:italic; margin-top:8px; padding-top:6px; border-top:1px solid var(--border-light);">Note: ${t.notes}</div>` : ''}
            </li>
        `;
    });
}
