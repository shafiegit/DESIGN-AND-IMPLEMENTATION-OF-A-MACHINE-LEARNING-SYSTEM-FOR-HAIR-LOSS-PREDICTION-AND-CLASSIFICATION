/**
 * AI Assistant — Chat interface client actions and dynamic context binding
 */

document.addEventListener('DOMContentLoaded', () => {
    const chatInput = document.getElementById('chatInput');
    const chatSendBtn = document.getElementById('chatSendBtn');
    const chatMessages = document.getElementById('chatMessages');
    const clearChatBtn = document.getElementById('clearChatBtn');

    let chatHistory = [];

    // Load active patient context
    loadContext();

    // Load history from localStorage
    loadHistory();

    // Send click trigger
    if (chatSendBtn) {
        chatSendBtn.addEventListener('click', () => sendMessage());
    }

    // Send Enter key trigger
    if (chatInput) {
        chatInput.addEventListener('keypress', (e) => {
            if (e.key === 'Enter') sendMessage();
        });
    }

    // Clear chat click trigger
    if (clearChatBtn) {
        clearChatBtn.addEventListener('click', () => {
            localStorage.removeItem('hairloss_chat_history');
            chatHistory = [];
            chatMessages.innerHTML = `
                <div class="chat-message ai">
                    <div class="chat-avatar">AI</div>
                    <div class="chat-bubble">
                        Hello! I'm your friendly Hair Loss AI Assistant. I am specialized in answering questions about hair loss conditions, causes, scalp care, treatments, and prevention.<br><br>
                        <strong>Please complete a Hair Analysis first</strong>, and I will automatically use your results (like diagnosis, confidence, and risk level) to explain your case in simple terms. Otherwise, feel free to ask me general hair health questions!
                    </div>
                </div>
            `;
            if (window.lucide) {
                window.lucide.createIcons();
            }
        });
    }

    async function sendMessage() {
        const text = chatInput.value.trim();
        if (!text) return;

        // Render user bubble
        addMessage(text, 'user');
        chatInput.value = '';

        // Add loading indicator
        const typingEl = addTypingIndicator();

        try {
            const res = await fetch('/api/chat', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ message: text })
            });
            const data = await res.json();

            // Clear typing indicator
            typingEl.remove();

            // Render assistant bubble
            addMessage(data.response, 'ai');

            // Sync context state
            if (data.context) {
                updateContextFromChat(data.context);
            }
        } catch (e) {
            typingEl.remove();
            addMessage('System Exception: Failed to connect to AI assistant. Please check your connection and retry.', 'ai');
            console.error(e);
        }
    }

    function addMessage(text, sender, saveToHistory = true) {
        const msg = document.createElement('div');
        msg.className = `chat-message ${sender}`;
        
        const avatarHTML = sender === 'ai' 
            ? 'AI' 
            : `<i data-lucide="user" style="width: 16px; height: 16px;"></i>`;

        msg.innerHTML = `
            <div class="chat-avatar">${avatarHTML}</div>
            <div class="chat-bubble">${formatChatText(text)}</div>
        `;
        chatMessages.appendChild(msg);
        chatMessages.scrollTop = chatMessages.scrollHeight;

        if (saveToHistory) {
            saveMessageToHistory(text, sender);
        }

        if (window.lucide) {
            window.lucide.createIcons();
        }
        return msg;
    }

    function addTypingIndicator() {
        const msg = document.createElement('div');
        msg.className = 'chat-message ai';
        msg.innerHTML = `
            <div class="chat-avatar">AI</div>
            <div class="chat-bubble" style="display:flex; gap:4px; padding:16px 20px; background:var(--bg-card); border:1px solid var(--border-color); border-radius:var(--radius-md); border-top-left-radius:0;">
                <span class="typing-dot" style="width:6px; height:6px; border-radius:50%; background:var(--text-tertiary); animation:typingBounce 1.4s infinite ease-in-out;"></span>
                <span class="typing-dot" style="width:6px; height:6px; border-radius:50%; background:var(--text-tertiary); animation:typingBounce 1.4s infinite ease-in-out 0.2s;"></span>
                <span class="typing-dot" style="width:6px; height:6px; border-radius:50%; background:var(--text-tertiary); animation:typingBounce 1.4s infinite ease-in-out 0.4s;"></span>
            </div>
        `;
        chatMessages.appendChild(msg);
        chatMessages.scrollTop = chatMessages.scrollHeight;

        if (!document.getElementById('typingStyle')) {
            const style = document.createElement('style');
            style.id = 'typingStyle';
            style.textContent = `
                @keyframes typingBounce {
                    0%, 60%, 100% { transform: translateY(0); opacity: 0.4; }
                    30% { transform: translateY(-6px); opacity: 1; }
                }
            `;
            document.head.appendChild(style);
        }

        return msg;
    }

    function loadHistory() {
        const saved = localStorage.getItem('hairloss_chat_history');
        if (saved) {
            try {
                chatHistory = JSON.parse(saved);
                if (chatHistory.length > 0) {
                    chatMessages.innerHTML = '';
                    chatHistory.forEach(msg => {
                        addMessage(msg.text, msg.sender, false);
                    });
                }
            } catch (e) {
                console.error('Failed to load chat history:', e);
                chatHistory = [];
            }
        }
    }

    function saveMessageToHistory(text, sender) {
        chatHistory.push({ text, sender });
        localStorage.setItem('hairloss_chat_history', JSON.stringify(chatHistory));
    }

    function formatChatText(text) {
        if (!text) return '';
        // Shadows the global formatChatText to provide more robust formatting
        return text
            .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
            .replace(/\*(.*?)\*/g, '<em>$1</em>')
            .replace(/^- (.*?)$/gm, '• $1')
            .replace(/---\r?\n/g, '<hr style="margin: 12px 0; border: none; border-top: 1px dashed var(--border-color); opacity: 0.5;">')
            .replace(/\n/g, '<br>');
    }

    function loadContext() {
        const lastPrediction = sessionStorage.getItem('lastPrediction');
        if (!lastPrediction) return;

        try {
            const data = JSON.parse(lastPrediction);
            updateContext(data);
        } catch (e) {
            console.error('Failed to load context:', e);
        }
    }

    function updateContext(data) {
        if (!data || !data.primary) return;

        const primary = data.primary;

        // Session ID badge
        document.getElementById('contextSessionBadge').textContent = `ID: ${data.analysis_id || '#'}`;

        // Patient profile block
        document.getElementById('contextPatientInfo').innerHTML = `
            <div style="display:flex; align-items:center; gap:12px; margin-bottom:4px; width:100%; text-align:left;">
                <div style="width:36px; height:36px; border-radius:50%; background:var(--color-primary-bg); color:var(--color-primary-light); display:flex; align-items:center; justify-content:center;"><i data-lucide="user" style="width:16px; height:16px;"></i></div>
                <div>
                    <div style="font-weight:700; color:var(--text-primary); font-size:0.88rem;">${data.patient_name || 'Unknown Patient'}</div>
                    <div style="font-size:0.75rem; color:var(--text-tertiary);">Evaluation Scan Active</div>
                </div>
            </div>
        `;

        // Prediction details
        document.getElementById('contextPrediction').innerHTML = `
            <div class="badge badge-outline" style="font-size:0.85rem; padding:4px 10px; margin-bottom:8px;">${primary.abbreviation || '—'}</div>
            <div style="font-weight:700; font-size:0.95rem; color:var(--text-primary); line-height:1.4;">${primary.prediction || '—'}</div>
        `;

        // Confidence card gauge
        const confCard = document.getElementById('contextConfidenceCard');
        if (confCard) {
            confCard.style.display = 'block';
            document.getElementById('contextConfValue').textContent = primary.confidence.toFixed(1) + '%';
            setTimeout(() => {
                const fill = document.getElementById('contextConfBar');
                if (fill) fill.style.width = primary.confidence + '%';
            }, 300);
        }

        // Context metrics
        const metricsCard = document.getElementById('contextMetricsCard');
        if (metricsCard) {
            metricsCard.style.display = 'block';

            const riskLevel = data.recommendations?.risk_score?.level || 'Medium';
            const riskColor = riskLevel === 'High' ? 'var(--color-danger)' : riskLevel === 'Medium' ? 'var(--color-warning)' : 'var(--color-success)';
            document.getElementById('contextRisk').innerHTML = `<span style="color:${riskColor}; font-weight:700;">${riskLevel}</span>`;

            const modelMap = { cnn: 'CNN Model', random_forest: 'Random Forest', svm: 'SVM Classifier' };
            document.getElementById('contextModel').textContent = modelMap[data.selected_model] || data.selected_model;
        }

        if (window.lucide) {
            window.lucide.createIcons();
        }
    }

    function updateContextFromChat(context) {
        if (!context) return;

        document.getElementById('contextSessionBadge').textContent = `ID: ${context.id || '#'}`;

        if (context.prediction) {
            const abbrevMap = {
                'Androgenetic Alopecia': 'AGA',
                'Alopecia Areata': 'AA',
                'Normal/Healthy Hair': 'NORM'
            };
            document.getElementById('contextPrediction').innerHTML = `
                <div class="badge badge-outline" style="font-size:0.85rem; padding:4px 10px; margin-bottom:8px;">${abbrevMap[context.prediction] || '—'}</div>
                <div style="font-weight:700; font-size:0.95rem; color:var(--text-primary); line-height:1.4;">${context.prediction}</div>
            `;
        }

        if (context.confidence) {
            const confCard = document.getElementById('contextConfidenceCard');
            if (confCard) confCard.style.display = 'block';
            document.getElementById('contextConfValue').textContent = context.confidence.toFixed(1) + '%';
            setTimeout(() => {
                const fill = document.getElementById('contextConfBar');
                if (fill) fill.style.width = context.confidence + '%';
            }, 300);
        }

        if (context.risk_level) {
            const metricsCard = document.getElementById('contextMetricsCard');
            if (metricsCard) metricsCard.style.display = 'block';
            
            const riskColor = context.risk_level === 'High' ? 'var(--color-danger)' : context.risk_level === 'Medium' ? 'var(--color-warning)' : 'var(--color-success)';
            document.getElementById('contextRisk').innerHTML = `<span style="color:${riskColor}; font-weight:700;">${context.risk_level}</span>`;
        }

        if (window.lucide) {
            window.lucide.createIcons();
        }
    }
});

// Suggestion chip action
function sendSuggestion(chip) {
    const chatInput = document.getElementById('chatInput');
    if (chatInput) {
        chatInput.value = chip.textContent;
        const btn = document.getElementById('chatSendBtn');
        if (btn) btn.click();
    }
}
