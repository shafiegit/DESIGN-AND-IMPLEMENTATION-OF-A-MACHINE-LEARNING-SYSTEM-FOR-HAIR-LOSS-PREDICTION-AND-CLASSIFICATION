/**
 * Hairloss AI — Core Application JavaScript
 * Shared utility functions, theme management, sidebar operations, and global modules
 */

// ──────────────────────────────────────────────
// Toast Notification Module
// ──────────────────────────────────────────────
const Toast = {
    show(title, message, type = 'success', duration = 4000) {
        const container = document.getElementById('toastContainer');
        if (!container) return;

        const toast = document.createElement('div');
        toast.className = `toast ${type}`;
        
        let iconName = 'check-circle-2';
        if (type === 'warning') iconName = 'alert-triangle';
        if (type === 'error') iconName = 'alert-circle';
        
        toast.innerHTML = `
            <div class="toast-icon"><i data-lucide="${iconName}" style="width: 18px; height: 18px;"></i></div>
            <div class="toast-content">
                <div class="toast-title">${title}</div>
                <div class="toast-message">${message}</div>
            </div>
            <div class="toast-close"><i data-lucide="x" style="width: 14px; height: 14px;"></i></div>
        `;
        
        container.appendChild(toast);
        
        if (window.lucide) {
            window.lucide.createIcons();
        }

        const closeBtn = toast.querySelector('.toast-close');
        closeBtn.addEventListener('click', () => {
            toast.style.animation = 'slideIn 0.3s ease reverse forwards';
            setTimeout(() => toast.remove(), 300);
        });

        setTimeout(() => {
            if (toast.parentNode) {
                toast.style.animation = 'slideIn 0.3s ease reverse forwards';
                setTimeout(() => toast.remove(), 300);
            }
        }, duration);
    }
};

// ──────────────────────────────────────────────
// Loading Overlay
// ──────────────────────────────────────────────
const LoadingOverlay = {
    el: document.getElementById('loadingOverlay'),
    text: document.getElementById('loadingText'),
    subtext: document.getElementById('loadingSubtext'),
    models: document.getElementById('loadingModels'),

    show(message = 'Running Diagnostic', sub = 'Loading all 3 AI models...') {
        if (!this.el) return;
        this.text.textContent = message;
        this.subtext.textContent = sub;
        this.el.classList.add('active');

        // Reset model loading indicators
        ['loadCNN', 'loadRF', 'loadSVM'].forEach(id => {
            const el = document.getElementById(id);
            if (el) {
                el.classList.remove('loaded');
                el.querySelector('.model-status-icon').innerHTML = '<span class="spinner-small"></span>';
            }
        });

        // Simulate model loading sequence
        setTimeout(() => {
            const cnn = document.getElementById('loadCNN');
            if (cnn) {
                cnn.classList.add('loaded');
                cnn.querySelector('.model-status-icon').innerHTML = '<i data-lucide="check" style="width:14px; height:14px;"></i>';
                if (window.lucide) window.lucide.createIcons();
            }
        }, 800);
        setTimeout(() => {
            const rf = document.getElementById('loadRF');
            if (rf) {
                rf.classList.add('loaded');
                rf.querySelector('.model-status-icon').innerHTML = '<i data-lucide="check" style="width:14px; height:14px;"></i>';
                if (window.lucide) window.lucide.createIcons();
            }
        }, 1200);
        setTimeout(() => {
            const svm = document.getElementById('loadSVM');
            if (svm) {
                svm.classList.add('loaded');
                svm.querySelector('.model-status-icon').innerHTML = '<i data-lucide="check" style="width:14px; height:14px;"></i>';
                if (window.lucide) window.lucide.createIcons();
            }
        }, 1500);
    },

    hide() {
        if (!this.el) return;
        this.el.classList.remove('active');
        setTimeout(() => {
            ['loadCNN', 'loadRF', 'loadSVM'].forEach(id => {
                const el = document.getElementById(id);
                if (el) {
                    el.classList.remove('loaded');
                    el.querySelector('.model-status-icon').innerHTML = '<span class="spinner-small"></span>';
                }
            });
        }, 300);
    }
};

// ──────────────────────────────────────────────
// Theme & Layout Management
// ──────────────────────────────────────────────
function initTheme() {
    const themeBtn = document.getElementById('themeToggleBtn');
    const themeIcon = document.getElementById('themeIcon');
    const savedTheme = localStorage.getItem('theme') || 'light';

    if (savedTheme === 'dark') {
        document.body.classList.add('dark-mode');
        if (themeIcon) themeIcon.setAttribute('data-lucide', 'sun');
    } else {
        document.body.classList.remove('dark-mode');
        if (themeIcon) themeIcon.setAttribute('data-lucide', 'moon');
    }

    if (window.lucide) lucide.createIcons();

    if (themeBtn) {
        themeBtn.addEventListener('click', () => {
            const isDark = document.body.classList.toggle('dark-mode');
            localStorage.setItem('theme', isDark ? 'dark' : 'light');
            
            if (themeIcon) {
                themeIcon.setAttribute('data-lucide', isDark ? 'sun' : 'moon');
                if (window.lucide) lucide.createIcons();
            }
            
            Toast.show(
                'Theme Updated',
                `Switched to ${isDark ? 'Dark' : 'Light'} Mode.`,
                'success',
                2000
            );

            // Re-render charts to adjust text color if present
            if (typeof initCharts === 'function') {
                // Remove old canvas instances to prevent hover artifacts
                const canvasIds = ['conditionDistChart', 'riskLevelChart', 'confidenceHistChart', 'accuracyTrendChart', 'ageRiskChart', 'lifestyleChart'];
                canvasIds.forEach(id => {
                    const canvas = document.getElementById(id);
                    if (canvas) {
                        const parent = canvas.parentNode;
                        const newCanvas = document.createElement('canvas');
                        newCanvas.id = id;
                        parent.innerHTML = '';
                        parent.appendChild(newCanvas);
                    }
                });
                initCharts();
            }
        });
    }
}

function initSidebar() {
    const collapseBtn = document.getElementById('sidebarCollapseBtn');
    const appLayout = document.getElementById('appLayout');
    const isCollapsed = localStorage.getItem('sidebar-collapsed') === 'true';

    if (isCollapsed && appLayout) {
        appLayout.classList.add('collapsed');
    }

    if (collapseBtn && appLayout) {
        collapseBtn.addEventListener('click', () => {
            const collapsed = appLayout.classList.toggle('collapsed');
            localStorage.setItem('sidebar-collapsed', collapsed ? 'true' : 'false');
        });
    }
}

function initDropdowns() {
    const notifBtn = document.getElementById('notificationsBtn');
    const notifPanel = document.getElementById('notificationsPanel');
    const profileBtn = document.getElementById('profileBtn');
    const profilePanel = document.getElementById('profilePanel');
    const clearNotifs = document.getElementById('clearNotifsBtn');
    const notifDot = document.getElementById('notifDot');

    if (notifBtn && notifPanel) {
        notifBtn.addEventListener('click', (e) => {
            e.stopPropagation();
            if (profilePanel) profilePanel.classList.remove('active');
            notifPanel.classList.toggle('active');
        });
    }

    if (profileBtn && profilePanel) {
        profileBtn.addEventListener('click', (e) => {
            e.stopPropagation();
            if (notifPanel) notifPanel.classList.remove('active');
            profilePanel.classList.toggle('active');
        });
    }

    if (clearNotifs) {
        clearNotifs.addEventListener('click', (e) => {
            e.preventDefault();
            const list = document.getElementById('notificationsList');
            if (list) {
                list.innerHTML = `
                    <div style="padding: 24px; text-align: center; color: var(--text-tertiary); font-size: 0.85rem;">
                        <i data-lucide="bell-off" style="width: 28px; height: 28px; opacity: 0.3; margin-bottom: 8px; display: block; margin-left: auto; margin-right: auto;"></i>
                        No active notifications
                    </div>
                `;
                if (window.lucide) lucide.createIcons();
            }
            if (notifDot) notifDot.style.display = 'none';
            Toast.show('Notifications Cleared', 'All system alerts have been cleared.', 'success', 2000);
        });
    }

    document.addEventListener('click', () => {
        if (notifPanel) notifPanel.classList.remove('active');
        if (profilePanel) profilePanel.classList.remove('active');
    });

    [notifPanel, profilePanel].forEach(panel => {
        if (panel) {
            panel.addEventListener('click', (e) => e.stopPropagation());
        }
    });
}

// ──────────────────────────────────────────────
// Utility Formatting Helpers
// ──────────────────────────────────────────────
function getRiskBadgeClass(level) {
    const map = {
        'Low': 'badge-low',
        'Medium': 'badge-moderate',
        'High': 'badge-high',
    };
    return map[level] || 'badge-outline';
}

function getStatusBadgeClass(status) {
    const map = {
        'Complete': 'badge-complete',
        'Review Needed': 'badge-review',
        'Pending': 'badge-warning'
    };
    return map[status] || 'badge-outline';
}

function animateValue(el, start, end, duration = 1000) {
    const startTime = performance.now();
    const isPercent = String(end).includes('.') || end > 1;

    function update(currentTime) {
        const elapsed = currentTime - startTime;
        const progress = Math.min(elapsed / duration, 1);
        const eased = 1 - Math.pow(1 - progress, 3); // easeOutCubic
        const current = start + (end - start) * eased;

        if (isPercent) {
            el.textContent = current.toFixed(1) + '%';
        } else {
            el.textContent = Math.round(current).toLocaleString();
        }

        if (progress < 1) {
            requestAnimationFrame(update);
        }
    }
    requestAnimationFrame(update);
}

function animateProgressBars() {
    document.querySelectorAll('[data-target]').forEach(bar => {
        const target = parseFloat(bar.dataset.target);
        setTimeout(() => {
            bar.style.width = target + '%';
        }, 200);
    });
}

function formatChatText(text) {
    return text
        .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
        .replace(/\n/g, '<br>');
}

// ──────────────────────────────────────────────
// Initialize
// ──────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
    initTheme();
    initSidebar();
    initDropdowns();
    animateProgressBars();

    // Global search placeholder redirection
    const globalSearch = document.getElementById('globalSearch');
    if (globalSearch) {
        globalSearch.addEventListener('keypress', (e) => {
            if (e.key === 'Enter') {
                const query = globalSearch.value.trim();
                if (query) {
                    window.location.href = '/patient-records?search=' + encodeURIComponent(query);
                }
            }
        });
    }

    // Support mock button click toast
    const supportBtn = document.getElementById('supportBtn');
    if (supportBtn) {
        supportBtn.addEventListener('click', (e) => {
            e.preventDefault();
            Toast.show('Clinical Help Desk', 'Support channel is active. Direct ticket raised with clinical IT.', 'info', 3000);
        });
    }

    // Logout mock button toast
    const logoutBtn = document.getElementById('logoutMockBtn');
    if (logoutBtn) {
        logoutBtn.addEventListener('click', (e) => {
            e.preventDefault();
            Toast.show('Session Ending', 'Simulated log out successful. Returning to demo user.', 'warning', 2500);
        });
    }
});
