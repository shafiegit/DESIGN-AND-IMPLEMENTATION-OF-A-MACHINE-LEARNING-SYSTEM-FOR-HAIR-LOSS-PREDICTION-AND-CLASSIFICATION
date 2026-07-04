/**
 * Hair Analysis — Client actions, drag & drop, form validation, ML prediction, results display
 */
document.addEventListener('DOMContentLoaded', () => {
    const uploadZone = document.getElementById('uploadZone');
    const imageInput = document.getElementById('imageInput');
    const browseBtn = document.getElementById('browseBtn');
    const captureBtn = document.getElementById('captureBtn');
    const previewDiv = document.getElementById('uploadPreview');
    const previewImg = document.getElementById('previewImage');
    const removeBtn = document.getElementById('removePreview');
    const runBtn = document.getElementById('runDiagnosticBtn');
    const clearBtn = document.getElementById('clearFormBtn');
    const stressSlider = document.getElementById('stress_level');
    const stressValue = document.getElementById('stressValue');
    const resultsEmpty = document.getElementById('resultsEmpty');
    const resultsContent = document.getElementById('resultsContent');

    let selectedFile = null;

    // Stress slider value display
    if (stressSlider && stressValue) {
        stressSlider.addEventListener('input', () => {
            stressValue.textContent = stressSlider.value;
        });
    }

    // Browse button click handler
    if (browseBtn) {
        browseBtn.addEventListener('click', (e) => {
            e.stopPropagation();
            imageInput.click();
        });
    }

    // Capture button click handler (mocked)
    if (captureBtn) {
        captureBtn.addEventListener('click', (e) => {
            e.stopPropagation();
            Toast.show('Camera Capture', 'Scalp micro-camera system is not connected. Use Browse Files instead.', 'warning', 3500);
        });
    }

    // Upload zone click handler
    if (uploadZone) {
        uploadZone.addEventListener('click', () => imageInput.click());

        // Drag & drop handlers
        uploadZone.addEventListener('dragover', (e) => {
            e.preventDefault();
            uploadZone.classList.add('dragover');
        });

        uploadZone.addEventListener('dragleave', () => {
            uploadZone.classList.remove('dragover');
        });

        uploadZone.addEventListener('drop', (e) => {
            e.preventDefault();
            uploadZone.classList.remove('dragover');
            if (e.dataTransfer.files.length > 0) {
                handleFileSelect(e.dataTransfer.files[0]);
            }
        });
    }

    // File input change handler
    if (imageInput) {
        imageInput.addEventListener('change', (e) => {
            if (e.target.files.length > 0) {
                handleFileSelect(e.target.files[0]);
            }
        });
    }

    // File selection parser
    function handleFileSelect(file) {
        if (!file.type.startsWith('image/')) {
            Toast.show('Invalid File Type', 'Please upload a scalp macro image (PNG, JPG, BMP).', 'error');
            return;
        }
        selectedFile = file;
        const reader = new FileReader();
        reader.onload = (e) => {
            previewImg.src = e.target.result;
            uploadZone.classList.add('hidden');
            previewDiv.classList.remove('hidden');
            runBtn.disabled = false;
            Toast.show('Image Uploaded', 'Scalp scan processed. Ready to run diagnosis.', 'success', 2500);
        };
        reader.readAsDataURL(file);
    }

    // Remove preview handler
    if (removeBtn) {
        removeBtn.addEventListener('click', (e) => {
            e.stopPropagation();
            selectedFile = null;
            imageInput.value = '';
            previewDiv.classList.add('hidden');
            uploadZone.classList.remove('hidden');
            runBtn.disabled = true;
            Toast.show('Image Removed', 'Active scalp scan cleared.', 'info', 2000);
        });
    }

    // Clear form handler
    if (clearBtn) {
        clearBtn.addEventListener('click', () => {
            selectedFile = null;
            imageInput.value = '';
            previewDiv.classList.add('hidden');
            uploadZone.classList.remove('hidden');
            runBtn.disabled = true;
            document.getElementById('metadataForm').reset();
            if (stressValue) stressValue.textContent = '5';
            resultsEmpty.classList.remove('hidden');
            resultsContent.classList.add('hidden');
            Toast.show('Form Reset', 'Clinical form inputs and scan predictions cleared.', 'info', 2000);
        });
    }

    // Print clinical report trigger
    const printReportBtn = document.getElementById('printReportBtn');
    if (printReportBtn) {
        printReportBtn.addEventListener('click', () => {
            const lastPred = sessionStorage.getItem('lastPrediction');
            if (lastPred) {
                const data = JSON.parse(lastPred);
                if (data.analysis_id) {
                    window.open('/report/' + data.analysis_id, '_blank');
                } else {
                    Toast.show('Print Report Error', 'No active analysis session found.', 'warning');
                }
            } else {
                Toast.show('Print Report Error', 'Run diagnostics before generating a report.', 'warning');
            }
        });
    }

    // Run Diagnostic handler
    if (runBtn) {
        runBtn.addEventListener('click', async () => {
            if (!selectedFile) return;

            // Validate fields
            const ageVal = document.getElementById('age').value.trim();
            const genderVal = document.getElementById('gender').value;
            const missing = [];

            if (!selectedFile) missing.push('Clinical Imaging');
            if (!ageVal) missing.push('Age');
            if (!genderVal) missing.push('Biological Sex');

            if (missing.length > 0) {
                Toast.show('Required Parameter Missing', `Specify: ${missing.join(', ')}`, 'warning');
                return;
            }

            // Show loading overlay
            LoadingOverlay.show('Analyzing Scalp Scan', 'Initializing model checkpoints and running predictions...');
            runBtn.disabled = true;

            // Form data creation
            const formData = new FormData();
            formData.append('image', selectedFile);
            formData.append('age', ageVal);
            formData.append('gender', genderVal);
            formData.append('family_history', document.getElementById('family_history').value || 'none');
            formData.append('stress_level', document.getElementById('stress_level').value || '5');
            formData.append('sleep', document.getElementById('sleep').value || '7');
            formData.append('smoking', document.getElementById('smoking').value || 'non-smoker');
            formData.append('diet', document.getElementById('diet').value || 'balanced');
            formData.append('patient_name', document.getElementById('patient_name').value || 'Unknown Patient');

            try {
                const res = await fetch('/api/predict', { method: 'POST', body: formData });
                const data = await res.json();

                if (data.error) {
                    Toast.show('Diagnostic Pipeline Error', data.error, 'error');
                    LoadingOverlay.hide();
                    runBtn.disabled = false;
                    return;
                }

                // Render prediction results
                displayResults(data);
                resultsEmpty.classList.add('hidden');
                resultsContent.classList.remove('hidden');
                Toast.show('Diagnostic Complete', 'Analysis report generated successfully.', 'success', 3000);

            } catch (e) {
                Toast.show('Network Diagnostics Failed', 'Check server connection status: ' + e.message, 'error');
                console.error(e);
            } finally {
                LoadingOverlay.hide();
                runBtn.disabled = false;
            }
        });
    }

    function displayResults(data) {
        const primary = data.primary;

        // Primary prediction
        const selectedModelNameEl = document.getElementById('selectedModelName');
        const predConditionEl = document.getElementById('predCondition');
        const predAbbrevEl = document.getElementById('predAbbrev');
        const predConfValueEl = document.getElementById('predConfValue');

        if (selectedModelNameEl) selectedModelNameEl.textContent = 'CNN Classifier';
        if (predConditionEl) predConditionEl.textContent = primary.prediction;
        if (predAbbrevEl) predAbbrevEl.textContent = `Clinical Abbrev: ${primary.abbreviation}`;
        if (predConfValueEl) predConfValueEl.textContent = primary.confidence.toFixed(1) + '%';

        // Populate new clinical metrics
        const reliabilityValueEl = document.getElementById('resultsReliabilityValue');
        const reliabilityLevelEl = document.getElementById('resultsReliabilityLevel');
        const agreementValueEl = document.getElementById('resultsAgreementValue');
        const agreementLevelEl = document.getElementById('resultsAgreementLevel');
        
        const imageQualityBadgeEl = document.getElementById('resultsImageQualityBadge');
        const imageQualityBarEl = document.getElementById('resultsImageQualityBar');
        const imageQualityTextEl = document.getElementById('resultsImageQualityText');

        if (reliabilityValueEl) reliabilityValueEl.textContent = (data.reliability_score || 0).toFixed(0) + '%';
        if (reliabilityLevelEl) {
            reliabilityLevelEl.textContent = data.reliability_level || '—';
            reliabilityLevelEl.className = 'badge ' + getReliabilityBadgeClass(data.reliability_level);
        }
        
        // Agreement Card modified to Secondary Analysis SVM
        if (agreementValueEl) agreementValueEl.textContent = 'SVM Classifier';
        if (agreementLevelEl) {
            agreementLevelEl.textContent = 'Operational';
            agreementLevelEl.className = 'badge badge-success';
        }

        if (imageQualityTextEl) imageQualityTextEl.textContent = (data.image_quality_score || 0).toFixed(0) + '%';
        if (imageQualityBarEl) imageQualityBarEl.style.width = (data.image_quality_score || 0) + '%';
        if (imageQualityBadgeEl) {
            imageQualityBadgeEl.textContent = data.image_quality_status || '—';
            imageQualityBadgeEl.className = 'badge ' + getImageQualityBadgeClass(data.image_quality_status);
        }

        // Populate Integrated Clinical Report Card fields
        const reportClassificationEl = document.getElementById('reportClassification');
        const reportConfidenceEl = document.getElementById('reportConfidence');
        const reportRiskLevelEl = document.getElementById('reportRiskLevel');
        const reportImageQualityEl = document.getElementById('reportImageQuality');
        const reportReliabilityEl = document.getElementById('reportReliability');
        const reportRecommendationEl = document.getElementById('reportRecommendation');

        if (reportClassificationEl) reportClassificationEl.textContent = primary.prediction;
        if (reportConfidenceEl) reportConfidenceEl.textContent = primary.confidence.toFixed(1) + '%';
        if (reportRiskLevelEl) reportRiskLevelEl.textContent = data.rf_risk_level || '—';
        if (reportImageQualityEl) reportImageQualityEl.textContent = data.image_quality_status || '—';
        if (reportReliabilityEl) reportReliabilityEl.textContent = (data.reliability_score || 0).toFixed(0) + '%';
        
        if (reportRecommendationEl) {
            const recText = (data.recommendations && data.recommendations.clinical_recommendation)
                ? data.recommendations.clinical_recommendation
                : 'No significant signs of hair loss detected. Continue maintaining healthy hair practices.';
            reportRecommendationEl.textContent = recText;
        }

        // Handle warning alerts (simplified for Case 2)
        const warningAlert = document.getElementById('clinicalWarningAlert');
        const warningAlertTitle = document.getElementById('warningAlertTitle');
        const warningAlertText = document.getElementById('warningAlertText');

        if (warningAlert && warningAlertTitle && warningAlertText) {
            let showWarning = false;
            let titleText = '';
            let contentText = '';

            if (data.reliability_score < 60) {
                showWarning = true;
                titleText = 'Sub-optimal Diagnostic Reliability';
                contentText = `Overall clinical reliability is low (${data.reliability_score.toFixed(0)}%). Consider capturing a higher quality scan.`;
            } else if (data.image_quality_status === 'Fair') {
                showWarning = true;
                titleText = 'Borderline Image Quality';
                contentText = 'The uploaded scan has borderline image quality. It was processed, but capturing a clearer image with uniform lighting is recommended.';
            }

            if (showWarning) {
                warningAlertTitle.textContent = titleText;
                warningAlertText.textContent = contentText;
                warningAlert.classList.remove('hidden');
            } else {
                warningAlert.classList.add('hidden');
            }
        }

        // Risk level badge (from Random Forest risk predictor)
        const riskBadge = document.getElementById('predRiskBadge');
        if (riskBadge) {
            const riskLevel = data.rf_risk_level || 'Low';
            riskBadge.textContent = riskLevel;
            riskBadge.className = 'badge ' + getRiskBadgeClass(riskLevel);
        }

        setTimeout(() => {
            const bar = document.getElementById('predConfBar');
            if (bar) bar.style.width = primary.confidence + '%';
        }, 100);

        // Individual models
        const grid = document.getElementById('modelCardsGrid');
        grid.innerHTML = '';
        const modelOrder = ['cnn', 'svm', 'random_forest'];
        const modelLabels = { cnn: 'CNN Model', random_forest: 'Random Forest', svm: 'SVM Classifier' };

        modelOrder.forEach(key => {
            const m = data.all_models[key];
            if (!m || m.error) return;

            const card = document.createElement('div');
            card.className = 'prediction-model-card';
            card.style.position = 'relative';
            
            let predText = m.prediction;
            let confVal = m.confidence;
            let confText = m.confidence.toFixed(1) + '%';
            let roleText = '';
            
            if (key === 'cnn') {
                roleText = 'Domain: Image Data<br>Role: Scalp Image Classification';
            } else if (key === 'svm') {
                roleText = 'Domain: Structured Data<br>Role: Secondary Metadata Classification';
            } else if (key === 'random_forest') {
                roleText = 'Domain: Structured Data<br>Role: Progression Risk Prediction';
                predText = `Risk Level: ${data.rf_risk_level || 'Low'}`;
                confVal = data.rf_confidence || m.confidence;
                confText = confVal.toFixed(1) + '%';
            }

            card.innerHTML = `
                <div class="model-name" style="font-weight:700;">${modelLabels[key]}</div>
                <div style="font-size:0.68rem; color:var(--text-tertiary); margin-bottom:6px; line-height:1.3; min-height:28px;">${roleText}</div>
                <div style="display:flex; justify-content:space-between; align-items:baseline; margin-top:4px;">
                    <div class="model-pred" style="font-weight:600; font-size:0.82rem; color:var(--text-primary);" title="${predText}">${predText}</div>
                    <div class="model-conf" style="font-weight:700; font-size:0.95rem; color:var(--color-primary-light);">${confText}</div>
                </div>
                <div class="mini-bar" style="margin-top:6px;">
                    <div class="mini-bar-fill" style="width:0%"></div>
                </div>
                <div style="display:flex; justify-content:space-between; align-items:center; margin-top:6px; font-size:0.65rem; color:var(--text-tertiary);">
                    <span>Status: <span style="color:var(--color-success); font-weight:600;">Active</span></span>
                </div>
            `;
            grid.appendChild(card);

            setTimeout(() => {
                const fill = card.querySelector('.mini-bar-fill');
                if (fill) fill.style.width = confVal + '%';
            }, 300);
        });

        // Condition breakdown
        const breakdown = document.getElementById('conditionBreakdown');
        breakdown.innerHTML = '';
        if (primary.all_probabilities) {
            Object.entries(primary.all_probabilities).forEach(([cond, prob]) => {
                const row = document.createElement('div');
                row.style.cssText = 'display:flex; align-items:center; gap:10px; margin-bottom:10px;';
                row.innerHTML = `
                    <span style="font-size:0.82rem; color:var(--text-secondary); width:150px; flex-shrink:0; overflow:hidden; text-overflow:ellipsis; white-space:nowrap;" title="${cond}">${cond}</span>
                    <div style="flex:1; height:8px; background:var(--bg-input); border-radius:999px; overflow:hidden;">
                        <div style="height:100%; width:${prob}%; background:var(--gradient-primary); border-radius:999px; transition:width 1s ease;"></div>
                    </div>
                    <span style="font-size:0.82rem; font-weight:700; width:54px; text-align:right;">${prob.toFixed(1)}%</span>
                `;
                breakdown.appendChild(row);
            });
        }

        // GradCAM visualizer
        const gradcamSection = document.getElementById('gradcamSection');
        const gradcamImages = document.getElementById('gradcamImages');
        gradcamImages.innerHTML = '';

        if (data.gradcam && !data.gradcam.error) {
            gradcamSection.classList.remove('hidden');

            if (data.gradcam.heatmap_base64) {
                const heatDiv = document.createElement('div');
                heatDiv.innerHTML = `
                    <img src="data:image/png;base64,${data.gradcam.heatmap_base64}" alt="GradCAM Heatmap">
                    <div class="gradcam-label">Spatial Activation Map</div>
                `;
                gradcamImages.appendChild(heatDiv);
            }

            if (data.gradcam.overlay_base64) {
                const overlayDiv = document.createElement('div');
                overlayDiv.innerHTML = `
                    <img src="data:image/png;base64,${data.gradcam.overlay_base64}" alt="GradCAM Overlay">
                    <div class="gradcam-label">Heatmap Scalp Overlay</div>
                `;
                gradcamImages.appendChild(overlayDiv);
            }
        } else {
            gradcamSection.classList.add('hidden');
        }

        // Trigger Lucide icons for dynamically injected layout elements
        if (window.lucide) {
            window.lucide.createIcons();
        }

        // Save data context
        sessionStorage.setItem('lastPrediction', JSON.stringify(data));
    }

    function getReliabilityBadgeClass(level) {
        const map = {
            'High Reliability': 'badge-success',
            'Moderate Reliability': 'badge-warning',
            'Low Reliability': 'badge-danger'
        };
        return map[level] || 'badge-outline';
    }

    function getAgreementBadgeClass(level) {
        const map = {
            'High Agreement': 'badge-success',
            'Moderate Agreement': 'badge-warning',
            'Low Agreement': 'badge-danger'
        };
        return map[level] || 'badge-outline';
    }

    function getImageQualityBadgeClass(level) {
        const map = {
            'Excellent': 'badge-success',
            'Good': 'badge-success',
            'Fair': 'badge-warning',
            'Poor': 'badge-danger'
        };
        return map[level] || 'badge-outline';
    }
});
