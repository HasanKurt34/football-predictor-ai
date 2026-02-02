/**
 * FootballAI - Main JavaScript Application
 * Handles API interactions, predictions, and UI updates
 */

// ============================================
// Configuration & State
// ============================================
const API_BASE = '/api';

const state = {
    apiKey: localStorage.getItem('rapidapi_key') || '',
    currentLeague: 'PL', // Premier League
    modelLoaded: false,
    fixtures: [],
    standings: []
};

// ============================================
// DOM Elements
// ============================================
const elements = {
    // Modals
    apiKeyModal: document.getElementById('api-key-modal'),
    predictionModal: document.getElementById('prediction-modal'),
    loadingOverlay: document.getElementById('loading-overlay'),

    // Inputs
    apiKeyInput: document.getElementById('api-key-input'),
    leagueSelector: document.getElementById('league-selector'),

    // Containers
    fixturesContainer: document.getElementById('fixtures-container'),
    standingsBody: document.getElementById('standings-body'),
    modelAlert: document.getElementById('model-alert'),

    // Stats
    statAccuracy: document.getElementById('stat-accuracy'),
    statMatches: document.getElementById('stat-matches'),

    // Training
    trainingProgress: document.getElementById('training-progress'),
    trainingResults: document.getElementById('training-results'),
    progressFill: document.getElementById('progress-fill'),
    progressPercent: document.getElementById('progress-percent'),
    progressStatus: document.getElementById('progress-status'),

    // Result elements
    resultAccuracy: document.getElementById('result-accuracy'),
    resultCV: document.getElementById('result-cv'),
    importanceChart: document.getElementById('importance-chart')
};

// ============================================
// Utility Functions
// ============================================
function showLoading() {
    elements.loadingOverlay?.classList.remove('hidden');
}

function hideLoading() {
    elements.loadingOverlay?.classList.add('hidden');
}

function formatDate(dateStr) {
    const date = new Date(dateStr);
    return date.toLocaleDateString('tr-TR', {
        day: 'numeric',
        month: 'short',
        hour: '2-digit',
        minute: '2-digit'
    });
}

function getPredictionColor(prediction) {
    switch (prediction) {
        case 'H': return '#00ff88';
        case 'D': return '#ffd700';
        case 'A': return '#00a8ff';
        default: return '#ffffff';
    }
}

function getPredictionText(prediction) {
    switch (prediction) {
        case 'H': return 'Ev Sahibi';
        case 'D': return 'Berabere';
        case 'A': return 'Deplasman';
        default: return '-';
    }
}

// ============================================
// API Functions
// ============================================
async function apiRequest(endpoint, options = {}) {
    try {
        const response = await fetch(`${API_BASE}${endpoint}`, {
            headers: {
                'Content-Type': 'application/json',
                ...options.headers
            },
            ...options
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.error || 'API Error');
        }

        return data;
    } catch (error) {
        console.error('API Error:', error);
        throw error;
    }
}

async function checkModelStatus() {
    try {
        const data = await apiRequest('/model/status');
        state.modelLoaded = data.model_loaded;

        if (!state.modelLoaded) {
            elements.modelAlert?.classList.remove('hidden');
        } else {
            elements.modelAlert?.classList.add('hidden');
        }

        return data;
    } catch (error) {
        console.error('Failed to check model status:', error);
        return { model_loaded: false };
    }
}

async function setApiKey(key) {
    try {
        await apiRequest('/api-key', {
            method: 'POST',
            body: JSON.stringify({ api_key: key })
        });

        state.apiKey = key;
        localStorage.setItem('rapidapi_key', key);
        return true;
    } catch (error) {
        console.error('Failed to set API key:', error);
        return false;
    }
}

// ============================================
// Fixtures Functions
// ============================================
async function loadFixtures() {
    elements.fixturesContainer.innerHTML = `
        <div class="skeleton-card"></div>
        <div class="skeleton-card"></div>
        <div class="skeleton-card"></div>
    `;

    try {
        const data = await apiRequest(`/fixtures/upcoming?league_id=${state.currentLeague}&count=12`);
        state.fixtures = data.fixtures || [];
        renderFixtures();
    } catch (error) {
        elements.fixturesContainer.innerHTML = `
            <div class="alert alert-warning">
                <span class="alert-icon">⚠️</span>
                <div class="alert-content">
                    <strong>Maçlar yüklenemedi</strong>
                    <p>${error.message}</p>
                </div>
            </div>
        `;
    }
}

function renderFixtures() {
    if (state.fixtures.length === 0) {
        elements.fixturesContainer.innerHTML = `
            <div class="alert alert-warning">
                <span class="alert-icon">📭</span>
                <div class="alert-content">
                    <strong>Yaklaşan maç bulunamadı</strong>
                    <p>Bu lig için henüz planlanmış maç yok.</p>
                </div>
            </div>
        `;
        return;
    }

    elements.fixturesContainer.innerHTML = state.fixtures.map(fixture => `
        <div class="fixture-card" data-fixture-id="${fixture.id}" onclick="showPrediction(${fixture.id})">
            <div class="fixture-header">
                <span class="fixture-date">📅 ${formatDate(fixture.date)}</span>
                <span class="fixture-status upcoming">Yaklaşan</span>
            </div>
            <div class="fixture-teams">
                <div class="fixture-team">
                    <img src="${fixture.home_team.logo || 'https://via.placeholder.com/48'}" 
                         alt="${fixture.home_team.name}"
                         onerror="this.src='https://via.placeholder.com/48'">
                    <span class="fixture-team-name">${fixture.home_team.name}</span>
                </div>
                <span class="fixture-vs">VS</span>
                <div class="fixture-team">
                    <img src="${fixture.away_team.logo || 'https://via.placeholder.com/48'}" 
                         alt="${fixture.away_team.name}"
                         onerror="this.src='https://via.placeholder.com/48'">
                    <span class="fixture-team-name">${fixture.away_team.name}</span>
                </div>
            </div>
            <div class="fixture-prediction">
                <span class="prediction-label">🔮 Tahmin için tıklayın</span>
            </div>
        </div>
    `).join('');
}

// ============================================
// Standings Functions
// ============================================
async function loadStandings() {
    elements.standingsBody.innerHTML = `
        <tr><td colspan="11" style="text-align: center; padding: 2rem;">Yükleniyor...</td></tr>
    `;

    try {
        const data = await apiRequest(`/standings?league_id=${state.currentLeague}`);
        state.standings = data.standings || [];
        renderStandings();
    } catch (error) {
        elements.standingsBody.innerHTML = `
            <tr><td colspan="11" style="text-align: center; padding: 2rem;">
                Puan durumu yüklenemedi: ${error.message}
            </td></tr>
        `;
    }
}

function renderStandings() {
    if (state.standings.length === 0) {
        elements.standingsBody.innerHTML = `
            <tr><td colspan="11" style="text-align: center; padding: 2rem;">
                Puan durumu bulunamadı
            </td></tr>
        `;
        return;
    }

    elements.standingsBody.innerHTML = state.standings.map(team => `
        <tr>
            <td><span class="standings-rank ${team.rank <= 4 ? 'top-4' : ''}">${team.rank}</span></td>
            <td>
                <div class="standings-team">
                    <img src="${team.team.logo || 'https://via.placeholder.com/24'}" 
                         alt="${team.team.name}"
                         onerror="this.src='https://via.placeholder.com/24'">
                    <span>${team.team.name}</span>
                </div>
            </td>
            <td>${team.played || 0}</td>
            <td>${team.won || 0}</td>
            <td>${team.draw || 0}</td>
            <td>${team.lost || 0}</td>
            <td>${team.goals_for || 0}</td>
            <td>${team.goals_against || 0}</td>
            <td>${team.goal_diff || 0}</td>
            <td><span class="standings-points">${team.points || 0}</span></td>
            <td>
                <div class="form-indicators">
                    ${(team.form || '').split('').slice(0, 5).map(f =>
        `<span class="form-dot ${f}">${f}</span>`
    ).join('')}
                </div>
            </td>
        </tr>
    `).join('');
}

// ============================================
// Prediction Functions
// ============================================
async function showPrediction(fixtureId) {
    const fixture = state.fixtures.find(f => f.id === fixtureId);
    if (!fixture) return;

    // Show modal
    elements.predictionModal.classList.remove('hidden');

    // Set fixture info
    document.getElementById('modal-match-title').textContent =
        `${fixture.home_team.name} vs ${fixture.away_team.name}`;
    document.getElementById('modal-home-logo').src = fixture.home_team.logo || '';
    document.getElementById('modal-home-name').textContent = fixture.home_team.name;
    document.getElementById('modal-away-logo').src = fixture.away_team.logo || '';
    document.getElementById('modal-away-name').textContent = fixture.away_team.name;

    // Reset prediction display
    document.getElementById('modal-prediction').textContent = 'Hesaplanıyor...';
    document.getElementById('modal-confidence').textContent = '-%';
    document.getElementById('modal-confidence-fill').style.width = '0%';
    document.getElementById('prob-home').style.width = '0%';
    document.getElementById('prob-draw').style.width = '0%';
    document.getElementById('prob-away').style.width = '0%';
    document.getElementById('prob-home-value').textContent = '-%';
    document.getElementById('prob-draw-value').textContent = '-%';
    document.getElementById('prob-away-value').textContent = '-%';
    document.getElementById('modal-recommendation').textContent = 'Analiz ediliyor...';

    // Get prediction
    try {
        const prediction = await apiRequest(`/predict/fixture/${fixtureId}`);

        if (prediction.prediction) {
            const pred = prediction.prediction;

            // Update prediction badge
            document.getElementById('modal-prediction').textContent =
                getPredictionText(pred.prediction);
            document.getElementById('modal-prediction').style.background =
                `linear-gradient(135deg, ${getPredictionColor(pred.prediction)} 0%, ${getPredictionColor(pred.prediction)}88 100%)`;

            // Update confidence
            document.getElementById('modal-confidence').textContent = `${pred.confidence}%`;
            document.getElementById('modal-confidence-fill').style.width = `${pred.confidence}%`;

            // Update probabilities
            const probs = pred.probabilities;
            document.getElementById('prob-home').style.width = `${probs.home_win}%`;
            document.getElementById('prob-draw').style.width = `${probs.draw}%`;
            document.getElementById('prob-away').style.width = `${probs.away_win}%`;
            document.getElementById('prob-home-value').textContent = `${probs.home_win}%`;
            document.getElementById('prob-draw-value').textContent = `${probs.draw}%`;
            document.getElementById('prob-away-value').textContent = `${probs.away_win}%`;

            // Update recommendation
            document.getElementById('modal-recommendation').textContent =
                prediction.recommendation || 'Tahmin hazır';
        }
    } catch (error) {
        document.getElementById('modal-prediction').textContent = 'Hata!';
        document.getElementById('modal-recommendation').textContent =
            `Model yüklenmemiş olabilir. Önce eğitim yapın. (${error.message})`;
    }
}

function closePredictionModal() {
    elements.predictionModal.classList.add('hidden');
}

// ============================================
// Training Functions
// ============================================
async function startTraining() {
    // Get selected leagues
    const leagueCheckboxes = document.querySelectorAll('.training-controls .checkbox-group:first-of-type input:checked');
    const leagues = Array.from(leagueCheckboxes).map(cb => cb.value);

    // Get selected seasons
    const seasonCheckboxes = document.querySelectorAll('.training-controls .checkbox-group:last-of-type input:checked');
    const seasons = Array.from(seasonCheckboxes).map(cb => parseInt(cb.value));

    if (leagues.length === 0) {
        alert('Lütfen en az bir lig seçin!');
        return;
    }

    if (seasons.length === 0) {
        alert('Lütfen en az bir sezon seçin!');
        return;
    }

    // Show progress
    elements.trainingProgress.classList.remove('hidden');
    elements.trainingResults.classList.add('hidden');
    document.getElementById('start-training').disabled = true;

    // Simulate progress
    let progress = 0;
    const progressInterval = setInterval(() => {
        progress += Math.random() * 10;
        if (progress > 90) progress = 90;
        elements.progressFill.style.width = `${progress}%`;
        elements.progressPercent.textContent = `${Math.round(progress)}%`;

        if (progress < 30) {
            elements.progressStatus.textContent = 'Veriler toplanıyor...';
        } else if (progress < 60) {
            elements.progressStatus.textContent = 'Özellikler çıkarılıyor...';
        } else {
            elements.progressStatus.textContent = 'Model eğitiliyor...';
        }
    }, 500);

    try {
        const result = await apiRequest('/train', {
            method: 'POST',
            body: JSON.stringify({ leagues, seasons })
        });

        clearInterval(progressInterval);

        // Complete progress
        elements.progressFill.style.width = '100%';
        elements.progressPercent.textContent = '100%';
        elements.progressStatus.textContent = 'Tamamlandı!';

        // Show results
        setTimeout(() => {
            elements.trainingProgress.classList.add('hidden');
            elements.trainingResults.classList.remove('hidden');

            // Update result values
            elements.resultAccuracy.textContent =
                `${(result.results.accuracy * 100).toFixed(1)}%`;
            elements.resultCV.textContent =
                `${(result.results.cv_score * 100).toFixed(1)}%`;

            // Update hero stats
            elements.statAccuracy.textContent =
                `${(result.results.accuracy * 100).toFixed(0)}%`;

            // Render feature importance
            renderFeatureImportance(result.results.feature_importance);

            // Hide model alert
            elements.modelAlert.classList.add('hidden');
            state.modelLoaded = true;
        }, 500);

    } catch (error) {
        clearInterval(progressInterval);
        elements.trainingProgress.classList.add('hidden');
        alert(`Eğitim başarısız: ${error.message}`);
    }

    document.getElementById('start-training').disabled = false;
}

function renderFeatureImportance(importance) {
    const maxValue = Math.max(...Object.values(importance));

    elements.importanceChart.innerHTML = Object.entries(importance)
        .slice(0, 5)
        .map(([feature, value]) => `
            <div class="importance-item">
                <span class="importance-label">${formatFeatureName(feature)}</span>
                <div class="importance-bar">
                    <div class="importance-bar-fill" style="width: ${(value / maxValue) * 100}%"></div>
                </div>
                <span class="importance-value">${(value * 100).toFixed(1)}%</span>
            </div>
        `).join('');
}

function formatFeatureName(name) {
    const names = {
        'home_form_points': 'Ev Form Puanı',
        'away_form_points': 'Dep. Form Puanı',
        'home_goals_scored_avg': 'Ev Gol Ort.',
        'away_goals_scored_avg': 'Dep. Gol Ort.',
        'home_win_rate': 'Ev Kazanma',
        'away_win_rate': 'Dep. Kazanma',
        'position_diff': 'Sıra Farkı',
        'h2h_home_wins': 'H2H Ev Galibiyeti',
        'home_home_form': 'Ev Sahibi Formu',
        'away_away_form': 'Deplasman Formu'
    };
    return names[name] || name;
}

// ============================================
// Event Listeners
// ============================================
document.addEventListener('DOMContentLoaded', async () => {
    // Check if API key is needed
    if (!state.apiKey) {
        // For demo, skip API key modal
        elements.apiKeyModal.style.display = 'none';
    } else {
        elements.apiKeyModal.style.display = 'none';
    }

    // Hide loading
    hideLoading();

    // Check model status
    await checkModelStatus();

    // Load initial data
    loadFixtures();
    loadStandings();
});

// API Key Modal
document.getElementById('save-api-key')?.addEventListener('click', async () => {
    const key = elements.apiKeyInput.value.trim();
    if (!key) {
        alert('Lütfen API anahtarını girin!');
        return;
    }

    showLoading();
    const success = await setApiKey(key);
    hideLoading();

    if (success) {
        elements.apiKeyModal.style.display = 'none';
        loadFixtures();
        loadStandings();
    } else {
        alert('Geçersiz API anahtarı!');
    }
});

document.getElementById('skip-api-key')?.addEventListener('click', () => {
    elements.apiKeyModal.style.display = 'none';
});

// League Selector
elements.leagueSelector?.addEventListener('change', (e) => {
    state.currentLeague = e.target.value;
    loadFixtures();
    loadStandings();
});

// Refresh Button
document.getElementById('refresh-fixtures')?.addEventListener('click', () => {
    loadFixtures();
});

// Training Button
document.getElementById('start-training')?.addEventListener('click', startTraining);

document.getElementById('train-now-btn')?.addEventListener('click', () => {
    document.getElementById('train').scrollIntoView({ behavior: 'smooth' });
});

// Prediction Modal Close
document.getElementById('close-prediction-modal')?.addEventListener('click', closePredictionModal);

elements.predictionModal?.addEventListener('click', (e) => {
    if (e.target === elements.predictionModal) {
        closePredictionModal();
    }
});

// Settings Button
document.getElementById('settings-btn')?.addEventListener('click', () => {
    elements.apiKeyModal.style.display = 'flex';
});

// Smooth scroll for nav links
document.querySelectorAll('.nav-link').forEach(link => {
    link.addEventListener('click', (e) => {
        e.preventDefault();
        const target = link.getAttribute('href');
        if (target.startsWith('#')) {
            document.querySelector(target)?.scrollIntoView({ behavior: 'smooth' });

            // Update active state
            document.querySelectorAll('.nav-link').forEach(l => l.classList.remove('active'));
            link.classList.add('active');
        }
    });
});

// Keyboard shortcuts
document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') {
        closePredictionModal();
        elements.apiKeyModal.style.display = 'none';
    }
});

// Make showPrediction available globally
window.showPrediction = showPrediction;
