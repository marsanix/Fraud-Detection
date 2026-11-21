/**
 * Raksana AI - Main JavaScript Controller
 * Handles analysis requests, UI updates, dashboard metrics, and privacy-first local history.
 */

document.addEventListener('DOMContentLoaded', () => {
    // -------------------------------------------------------------
    // DOM Elements
    // -------------------------------------------------------------
    const navTabs = document.querySelectorAll('.nav-tab');
    const tabContents = document.querySelectorAll('.tab-content');

    const messageInput = document.getElementById('messageInput');
    const charCounter = document.getElementById('charCounter');
    const analyzeBtn = document.getElementById('analyzeBtn');
    const resetBtn = document.getElementById('resetBtn');
    const consentToggle = document.getElementById('consentToggle');
    const presetButtons = document.querySelectorAll('.btn-preset');

    const resultsCard = document.getElementById('resultsCard');
    const resultBanner = document.getElementById('resultBanner');
    const riskLevelIcon = document.getElementById('riskLevelIcon');
    const riskLevelBadge = document.getElementById('riskLevelBadge');
    const riskLevelDesc = document.getElementById('riskLevelDesc');
    const riskScoreNum = document.getElementById('riskScoreNum');
    const meterFill = document.getElementById('meterFill');
    const maskedMessageBox = document.getElementById('maskedMessageBox');
    const narrativeSection = document.getElementById('narrativeSection');
    const narrativeText = document.getElementById('narrativeText');
    const narrativeEngineLabel = document.getElementById('narrativeEngineLabel');
    const indicatorsList = document.getElementById('indicatorsList');
    const recommendationsList = document.getElementById('recommendationsList');
    const printReportBtn = document.getElementById('printReportBtn');
    const printRefNumber = document.getElementById('printRefNumber');
    const printTimestamp = document.getElementById('printTimestamp');

    const toast = document.getElementById('toastNotification');

    // Dashboard elements
    const statTotal = document.getElementById('statTotal');
    const statHigh = document.getElementById('statHigh');
    const statMedium = document.getElementById('statMedium');
    const statLow = document.getElementById('statLow');
    const brandsGrid = document.getElementById('brandsGrid');

    // History elements
    const historyTableBody = document.getElementById('historyTableBody');
    const historyEmpty = document.getElementById('historyEmpty');
    const clearHistoryBtn = document.getElementById('clearHistoryBtn');
    const exportHistoryBtn = document.getElementById('exportHistoryBtn');

    // -------------------------------------------------------------
    // Constants
    // -------------------------------------------------------------
    const STORAGE_KEY = 'raksana_analysis_history';
    const MAX_LENGTH = 5000;

    // -------------------------------------------------------------
    // Tab Navigation
    // -------------------------------------------------------------
    navTabs.forEach(tab => {
        tab.addEventListener('click', () => {
            const targetTab = tab.getAttribute('data-tab');
            
            navTabs.forEach(t => t.classList.remove('active'));
            tabContents.forEach(c => c.style.display = 'none');

            tab.classList.add('active');
            const activeContent = document.getElementById(targetTab);
            if (activeContent) {
                activeContent.style.display = 'block';
            }

            if (targetTab === 'dashboard-tab') {
                updateDashboardStats();
                loadBrandsDirectory();
            } else if (targetTab === 'history-tab') {
                renderHistory();
            }
        });
    });

    // -------------------------------------------------------------
    // Input Handling & Presets
    // -------------------------------------------------------------
    function updateCharCount() {
        const len = messageInput.value.length;
        charCounter.textContent = `${len} / ${MAX_LENGTH}`;
        if (len > MAX_LENGTH) {
            charCounter.style.color = 'var(--risk-high)';
        } else {
            charCounter.style.color = 'var(--text-muted)';
        }
    }

    messageInput.addEventListener('input', updateCharCount);

    presetButtons.forEach(btn => {
        btn.addEventListener('click', () => {
            const text = btn.getAttribute('data-preset');
            messageInput.value = text;
            updateCharCount();
            messageInput.focus();
            showToast('Contoh pesan dimuat ke kolom input');
        });
    });

    resetBtn.addEventListener('click', () => {
        messageInput.value = '';
        updateCharCount();
        resultsCard.style.display = 'none';
        messageInput.focus();
    });

    // -------------------------------------------------------------
    // Perform Analysis Request
    // -------------------------------------------------------------
    analyzeBtn.addEventListener('click', async () => {
        const text = messageInput.value.trim();

        if (!text) {
            showToast('⚠️ Silakan masukkan pesan yang ingin dianalisis');
            messageInput.focus();
            return;
        }

        if (text.length > MAX_LENGTH) {
            showToast(`⚠️ Pesan melebihi batas ${MAX_LENGTH} karakter`);
            return;
        }

        // Set Loading State
        analyzeBtn.disabled = true;
        analyzeBtn.innerHTML = `<span>⏳</span> Menganalisis...`;

        try {
            const response = await fetch('/api/analyze', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({ message: text })
            });

            const data = await response.json();

            if (!response.ok || !data.success) {
                showToast(`❌ Error: ${data.error || 'Terjadi kesalahan saat memproses pesan.'}`);
                return;
            }

            // Display Results
            renderResults(data, text);

            // Save to local storage if user gave consent
            if (consentToggle.checked) {
                saveToHistory(data, text);
            }

        } catch (err) {
            console.error('Fetch error:', err);
            showToast('❌ Gagal terhubung ke server backend');
        } finally {
            analyzeBtn.disabled = false;
            analyzeBtn.innerHTML = `<span>⚡</span> Analisis Risiko Sekarang`;
        }
    });

    // -------------------------------------------------------------
    // Render Results in UI
    // -------------------------------------------------------------
    function renderResults(data, originalText) {
        const level = data.risk_level; // RENDAH, SEDANG, TINGGI
        const score = data.risk_score; // 0 - 20

        // Banner class
        resultBanner.className = 'results-header-banner';
        meterFill.className = 'meter-fill';

        if (level === 'TINGGI') {
            resultBanner.classList.add('banner-high');
            meterFill.classList.add('fill-high');
            riskLevelIcon.textContent = '🚨';
            riskLevelBadge.textContent = 'TINGGI (BERBAHAYA)';
            riskLevelDesc.textContent = 'Pesan ini memiliki pola penipuan/phishing kuat. Jangan ikuti instruksi!';
        } else if (level === 'SEDANG') {
            resultBanner.classList.add('banner-medium');
            meterFill.classList.add('fill-medium');
            riskLevelIcon.textContent = '⚠️';
            riskLevelBadge.textContent = 'SEDANG (WASPADA)';
            riskLevelDesc.textContent = 'Terdeteksi indikasi tekanan psikologis atau tautan tidak resmi. Verifikasi mandiri.';
        } else {
            resultBanner.classList.add('banner-low');
            meterFill.classList.add('fill-low');
            riskLevelIcon.textContent = '🛡️';
            riskLevelBadge.textContent = 'RENDAH (AMAN)';
            riskLevelDesc.textContent = 'Pesan ini tidak menunjukkan ciri penipuan digital umum.';
        }

        // Score display
        riskScoreNum.textContent = score;
        const fillPercent = Math.min((score / 20) * 100, 100);
        meterFill.style.width = `${fillPercent}%`;

        // Masked Message Display
        maskedMessageBox.textContent = data.masked_message || originalText;

        // AI Narrative (present only when the Hermes Agent is configured)
        if (narrativeSection) {
            if (data.narrative) {
                narrativeText.textContent = data.narrative;
                if (narrativeEngineLabel) {
                    narrativeEngineLabel.textContent = data.narrative_model
                        ? `Hermes Agent · ${data.narrative_model}`
                        : 'Hermes Agent';
                }
                narrativeSection.style.display = 'block';
            } else {
                narrativeText.textContent = '';
                narrativeSection.style.display = 'none';
            }
        }

        // Indicators List
        indicatorsList.innerHTML = '';
        if (data.indicators && data.indicators.length > 0) {
            data.indicators.forEach(ind => {
                const item = document.createElement('div');
                item.className = 'indicator-item';
                item.innerHTML = `
                    <div class="indicator-text">
                        <strong>${escapeHtml(ind.name)}</strong>
                        <small>${escapeHtml(ind.description || '')}</small>
                    </div>
                    <span class="indicator-weight">+${ind.weight}</span>
                `;
                indicatorsList.appendChild(item);
            });
        } else {
            indicatorsList.innerHTML = `
                <div class="empty-state-notice">
                    ✓ Tidak ada indikator bahaya yang terpicu.
                </div>
            `;
        }

        // Recommendations List
        recommendationsList.innerHTML = '';
        if (data.recommendations && data.recommendations.length > 0) {
            data.recommendations.forEach(rec => {
                const item = document.createElement('div');
                item.className = 'rec-item';
                item.innerHTML = `
                    <span class="rec-bullet">▸</span>
                    <span>${escapeHtml(rec)}</span>
                `;
                recommendationsList.appendChild(item);
            });
        }

        // Update Print Metadata
        if (printTimestamp) {
            printTimestamp.textContent = new Date().toLocaleString('id-ID', {
                dateStyle: 'full',
                timeStyle: 'medium'
            });
        }
        if (printRefNumber) {
            const dateStr = new Date().toISOString().slice(0, 10).replace(/-/g, '');
            const randSuffix = Math.floor(1000 + Math.random() * 9000);
            printRefNumber.textContent = `RAK-${dateStr}-${randSuffix}`;
        }

        // Show Card with smooth scroll
        resultsCard.style.display = 'block';
        resultsCard.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    }

    // -------------------------------------------------------------
    // Print & PDF Export Handler
    // -------------------------------------------------------------
    function prepareAndPrintReport() {
        if (!resultsCard || resultsCard.style.display === 'none') {
            showToast('⚠️ Silakan lakukan analisis pesan terlebih dahulu sebelum mencetak');
            return;
        }

        // Ensure analyzer tab is active
        const analyzerTabBtn = document.querySelector('[data-tab="analyzer-tab"]');
        if (analyzerTabBtn) {
            analyzerTabBtn.click();
        }

        // Small delay to allow layout recalculation before browser print dialog
        setTimeout(() => {
            window.print();
        }, 200);
    }

    if (printReportBtn) {
        printReportBtn.addEventListener('click', prepareAndPrintReport);
    }

    // -------------------------------------------------------------
    // Consent-based Local History
    // -------------------------------------------------------------
    function getHistory() {
        try {
            const raw = localStorage.getItem(STORAGE_KEY);
            return raw ? JSON.parse(raw) : [];
        } catch {
            return [];
        }
    }

    function saveToHistory(data, originalText) {
        const history = getHistory();
        const entry = {
            id: Date.now(),
            timestamp: new Date().toLocaleString('id-ID'),
            preview: (data.masked_message || originalText).substring(0, 100) + '...',
            full_masked: data.masked_message || originalText,
            risk_score: data.risk_score,
            risk_level: data.risk_level,
            indicators: data.indicators,
            recommendations: data.recommendations,
            narrative: data.narrative || null,
            narrative_engine: data.narrative_engine || null,
            narrative_model: data.narrative_model || null
        };
        history.unshift(entry);
        // Limit to 50 latest entries for browser efficiency
        if (history.length > 50) history.pop();
        localStorage.setItem(STORAGE_KEY, JSON.stringify(history));
    }

    function renderHistory() {
        const history = getHistory();
        historyTableBody.innerHTML = '';

        if (history.length === 0) {
            historyEmpty.style.display = 'block';
            document.querySelector('.history-table-wrapper').style.display = 'none';
            return;
        }

        historyEmpty.style.display = 'none';
        document.querySelector('.history-table-wrapper').style.display = 'block';

        history.forEach(item => {
            const tr = document.createElement('tr');
            tr.innerHTML = `
                <td style="white-space: nowrap; font-family: var(--font-mono); font-size: 0.8rem; color: var(--text-muted);">${item.timestamp}</td>
                <td>${escapeHtml(item.preview)}</td>
                <td><span class="history-badge badge-${item.risk_level}">${item.risk_level}</span></td>
                <td style="font-family: var(--font-mono); font-weight: 700;">${item.risk_score}/20</td>
                <td style="white-space: nowrap;">
                    <button class="btn btn-secondary" style="padding: 0.25rem 0.6rem; font-size: 0.75rem;" onclick="viewHistoryItem(${item.id})">Muat</button>
                    <button class="btn btn-secondary" style="padding: 0.25rem 0.6rem; font-size: 0.75rem;" onclick="printHistoryItem(${item.id})">Cetak</button>
                    <button class="btn btn-secondary" style="padding: 0.25rem 0.6rem; font-size: 0.75rem; color: var(--risk-high);" onclick="deleteHistoryItem(${item.id})">Hapus</button>
                </td>
            `;
            historyTableBody.appendChild(tr);
        });
    }

    window.viewHistoryItem = function(id) {
        const history = getHistory();
        const found = history.find(item => item.id === id);
        if (found) {
            messageInput.value = found.full_masked;
            updateCharCount();
            renderResults(found, found.full_masked);
            // Switch to analyzer tab
            document.querySelector('[data-tab="analyzer-tab"]').click();
            showToast('Riwayat berhasil dimuat ke analyzer');
        }
    };

    window.printHistoryItem = function(id) {
        const history = getHistory();
        const found = history.find(item => item.id === id);
        if (found) {
            messageInput.value = found.full_masked;
            updateCharCount();
            renderResults(found, found.full_masked);
            document.querySelector('[data-tab="analyzer-tab"]').click();
            prepareAndPrintReport();
        }
    };

    window.deleteHistoryItem = function(id) {
        let history = getHistory();
        history = history.filter(item => item.id !== id);
        localStorage.setItem(STORAGE_KEY, JSON.stringify(history));
        renderHistory();
        showToast('Item riwayat dihapus');
    };

    clearHistoryBtn.addEventListener('click', () => {
        if (confirm('Apakah Anda yakin ingin menghapus seluruh riwayat analisis lokal?')) {
            localStorage.removeItem(STORAGE_KEY);
            renderHistory();
            showToast('Seluruh riwayat lokal telah dibersihkan');
        }
    });

    exportHistoryBtn.addEventListener('click', () => {
        const history = getHistory();
        if (history.length === 0) {
            showToast('Riwayat kosong, tidak ada data untuk diekspor');
            return;
        }
        const dataStr = 'data:text/json;charset=utf-8,' + encodeURIComponent(JSON.stringify(history, null, 2));
        const dlAnchor = document.createElement('a');
        dlAnchor.setAttribute('href', dataStr);
        dlAnchor.setAttribute('download', `raksana_history_${Date.now()}.json`);
        dlAnchor.click();
        showToast('Riwayat berhasil diekspor sebagai JSON');
    });

    // -------------------------------------------------------------
    // Dashboard & Metrics
    // -------------------------------------------------------------
    function updateDashboardStats() {
        const history = getHistory();
        const total = history.length;
        const high = history.filter(h => h.risk_level === 'TINGGI').length;
        const medium = history.filter(h => h.risk_level === 'SEDANG').length;
        const low = history.filter(h => h.risk_level === 'RENDAH').length;

        statTotal.textContent = total;
        statHigh.textContent = high;
        statMedium.textContent = medium;
        statLow.textContent = low;
    }

    let brandsLoaded = false;
    async function loadBrandsDirectory() {
        if (brandsLoaded) return;
        try {
            const res = await fetch('/api/brands');
            const data = await res.json();
            if (data.success && data.brands) {
                brandsGrid.innerHTML = '';
                for (const [brand, domains] of Object.entries(data.brands)) {
                    const chip = document.createElement('div');
                    chip.className = 'brand-chip';
                    chip.innerHTML = `
                        <div class="brand-chip-name">${escapeHtml(brand)}</div>
                        <div class="brand-chip-domains">${domains.map(d => escapeHtml(d)).join(', ')}</div>
                    `;
                    brandsGrid.appendChild(chip);
                }
                brandsLoaded = true;
            }
        } catch (err) {
            console.error('Failed to load brands:', err);
        }
    }

    // -------------------------------------------------------------
    // Utilities
    // -------------------------------------------------------------
    function showToast(msg) {
        toast.textContent = msg;
        toast.style.display = 'block';
        setTimeout(() => {
            toast.style.display = 'none';
        }, 3000);
    }

    function escapeHtml(str) {
        if (!str) return '';
        return str
            .replace(/&/g, '&amp;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;')
            .replace(/"/g, '&quot;')
            .replace(/'/g, '&#039;');
    }
});
