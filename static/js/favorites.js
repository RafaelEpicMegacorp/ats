// Favorites Management JavaScript

let currentPositionFilter = 'all';
let allFavorites = [];
let selectedCandidates = new Set();

// DOM Elements
const favoritesGrid = document.getElementById('favorites-grid');
const loadingState = document.getElementById('loading-state');
const emptyState = document.getElementById('empty-state');
const positionTabs = document.getElementById('position-tabs');
const searchInput = document.getElementById('search-favorites');
const scoreFilter = document.getElementById('score-filter-favorites');
const sortSelect = document.getElementById('sort-favorites');
const selectAllBtn = document.getElementById('select-all-btn');
const bulkActionsBtn = document.getElementById('bulk-actions-btn');

// Initialize page
document.addEventListener('DOMContentLoaded', function() {
    loadFavorites();
    setupEventListeners();
});

function setupEventListeners() {
    // Search functionality
    searchInput.addEventListener('input', debounce(filterAndDisplayFavorites, 300));
    
    // Filter and sort controls
    scoreFilter.addEventListener('change', filterAndDisplayFavorites);
    sortSelect.addEventListener('change', filterAndDisplayFavorites);
    
    // Bulk selection
    selectAllBtn.addEventListener('click', toggleSelectAll);
    bulkActionsBtn.addEventListener('click', showBulkModal);
    
    // Modal close buttons
    document.getElementById('bulk-modal-close').addEventListener('click', closeBulkModal);
    document.getElementById('detail-modal-close').addEventListener('click', closeDetailModal);
    document.getElementById('cv-modal-close').addEventListener('click', closeCVModal);
    
    // Bulk actions
    document.getElementById('bulk-remove').addEventListener('click', bulkRemoveFavorites);
    document.getElementById('bulk-export').addEventListener('click', bulkExportFavorites);
    document.getElementById('bulk-notes').addEventListener('click', bulkAddNotes);
    
    // Export current position
    document.getElementById('export-position-btn').addEventListener('click', exportCurrentPosition);
    
    // CV search
    document.getElementById('cv-search-btn').addEventListener('click', searchInCV);
    document.getElementById('cv-search-clear').addEventListener('click', clearCVSearch);
    
    // Close modals when clicking outside
    window.addEventListener('click', function(event) {
        const modals = document.querySelectorAll('.modal');
        modals.forEach(modal => {
            if (event.target === modal) {
                modal.style.display = 'none';
            }
        });
    });
}

// Load favorites from API
async function loadFavorites() {
    try {
        showLoading(true);
        
        const response = await fetch('/api/favorites');
        const data = await response.json();
        
        if (data.success) {
            allFavorites = data.favorites;
            setupPositionTabs(data.grouped_favorites);
            
            if (allFavorites.length === 0) {
                showEmptyState();
            } else {
                filterAndDisplayFavorites();
            }
        } else {
            throw new Error(data.error || 'Failed to load favorites');
        }
    } catch (error) {
        console.error('Error loading favorites:', error);
        showNotification('Failed to load favorites: ' + error.message, 'error');
        showEmptyState();
    } finally {
        showLoading(false);
    }
}

// Setup position tabs
function setupPositionTabs(groupedFavorites) {
    const tabsContainer = positionTabs.querySelector('.tabs-container');
    
    // Clear existing tabs except "All Positions"
    const allTab = tabsContainer.querySelector('[data-position="all"]');
    tabsContainer.innerHTML = '';
    tabsContainer.appendChild(allTab);
    
    // Update All Positions count
    document.getElementById('count-all').textContent = allFavorites.length;
    
    // Add position-specific tabs
    Object.keys(groupedFavorites).forEach(position => {
        if (position === 'Unknown') return; // Skip unknown positions
        
        const count = groupedFavorites[position].length;
        const tabBtn = document.createElement('button');
        tabBtn.className = 'tab-btn';
        tabBtn.dataset.position = position;
        
        tabBtn.innerHTML = `
            <i class="fas fa-code"></i> ${position} 
            <span class="tab-count">${count}</span>
        `;
        
        tabBtn.addEventListener('click', () => switchPositionTab(position));
        tabsContainer.appendChild(tabBtn);
    });
}

// Switch position tab
function switchPositionTab(position) {
    currentPositionFilter = position;
    
    // Update tab active states
    positionTabs.querySelectorAll('.tab-btn').forEach(btn => {
        btn.classList.toggle('active', btn.dataset.position === position);
    });
    
    // Clear selection
    selectedCandidates.clear();
    updateBulkActionsState();
    
    // Filter and display
    filterAndDisplayFavorites();
}

// Filter and display favorites
function filterAndDisplayFavorites() {
    let filteredFavorites = [...allFavorites];
    
    // Position filter
    if (currentPositionFilter !== 'all') {
        filteredFavorites = filteredFavorites.filter(fav => 
            fav.position_type === currentPositionFilter
        );
    }
    
    // Search filter
    const searchTerm = searchInput.value.toLowerCase().trim();
    if (searchTerm) {
        filteredFavorites = filteredFavorites.filter(fav =>
            fav.candidate_name.toLowerCase().includes(searchTerm) ||
            (fav.notes && fav.notes.toLowerCase().includes(searchTerm)) ||
            (fav.email && fav.email.toLowerCase().includes(searchTerm))
        );
    }
    
    // Score filter
    const scoreFilterValue = scoreFilter.value;
    if (scoreFilterValue !== 'all') {
        filteredFavorites = filteredFavorites.filter(fav => {
            const score = fav.overall_score || 0;
            switch (scoreFilterValue) {
                case 'strong': return score >= 80;
                case 'good': return score >= 70 && score < 80;
                case 'moderate': return score >= 50 && score < 70;
                default: return true;
            }
        });
    }
    
    // Sort
    const sortValue = sortSelect.value;
    filteredFavorites.sort((a, b) => {
        switch (sortValue) {
            case 'score_desc':
                return (b.overall_score || 0) - (a.overall_score || 0);
            case 'score_asc':
                return (a.overall_score || 0) - (b.overall_score || 0);
            case 'name_asc':
                return a.candidate_name.localeCompare(b.candidate_name);
            case 'date_desc':
                return new Date(b.created_at) - new Date(a.created_at);
            default:
                return 0;
        }
    });
    
    displayFavorites(filteredFavorites);
}

// Display favorites grid
function displayFavorites(favorites) {
    if (favorites.length === 0) {
        favoritesGrid.innerHTML = `
            <div class="no-results">
                <i class="fas fa-search"></i>
                <h3>No favorites found</h3>
                <p>Try adjusting your search or filter criteria.</p>
            </div>
        `;
        return;
    }
    
    favoritesGrid.innerHTML = favorites.map(candidate => createFavoriteCard(candidate)).join('');
}

// Create favorite candidate card
function createFavoriteCard(candidate) {
    const isSelected = selectedCandidates.has(candidate.id);
    
    return `
        <div class="favorite-card ${isSelected ? 'selected' : ''}" data-candidate-id="${candidate.id}">
            <div class="favorite-card-header">
                <div class="selection-checkbox">
                    <input type="checkbox" ${isSelected ? 'checked' : ''} 
                           onchange="toggleCandidateSelection(${candidate.id}, this.checked)">
                </div>
                <div class="candidate-info">
                    <h3 class="candidate-name">${candidate.candidate_name}</h3>
                    <div class="candidate-meta">
                        <span class="position-badge">${candidate.position_type || 'Unknown'}</span>
                        <span class="project-name">${candidate.project_name || 'Unknown Project'}</span>
                    </div>
                </div>
                <div class="candidate-score">
                    <span class="score-value">${candidate.overall_score || 0}</span>
                    <span class="score-label">Score</span>
                </div>
            </div>
            
            <div class="favorite-card-body">
                <div class="candidate-details">
                    ${candidate.email ? `<div class="detail-item">
                        <i class="fas fa-envelope"></i> ${candidate.email}
                    </div>` : ''}
                    ${candidate.country ? `<div class="detail-item">
                        <i class="fas fa-globe"></i> ${candidate.country}
                    </div>` : ''}
                    ${candidate.years_experience ? `<div class="detail-item">
                        <i class="fas fa-calendar"></i> ${candidate.years_experience} years experience
                    </div>` : ''}
                    <div class="detail-item">
                        <i class="fas fa-file"></i> ${candidate.filename}
                    </div>
                </div>
                
                ${candidate.notes ? `<div class="candidate-notes">
                    <i class="fas fa-sticky-note"></i>
                    <span>${candidate.notes}</span>
                </div>` : ''}
            </div>
            
            <div class="favorite-card-actions">
                <button class="card-action-btn view-details" onclick="showCandidateDetails(${candidate.id})">
                    <i class="fas fa-eye"></i> View Details
                </button>
                <button class="card-action-btn view-cv" onclick="showCandidateCV(${candidate.id})">
                    <i class="fas fa-file-alt"></i> View Resume
                </button>
                <button class="card-action-btn edit-notes" onclick="editCandidateNotes(${candidate.id})">
                    <i class="fas fa-edit"></i> Edit Notes
                </button>
                <button class="card-action-btn remove-favorite" onclick="removeSingleFavorite(${candidate.id})">
                    <i class="fas fa-star"></i> Remove
                </button>
            </div>
        </div>
    `;
}

// Toggle candidate selection
function toggleCandidateSelection(candidateId, selected) {
    if (selected) {
        selectedCandidates.add(candidateId);
    } else {
        selectedCandidates.delete(candidateId);
    }
    
    // Update card appearance
    const card = document.querySelector(`[data-candidate-id="${candidateId}"]`);
    card.classList.toggle('selected', selected);
    
    updateBulkActionsState();
}

// Toggle select all
function toggleSelectAll() {
    const visibleCards = favoritesGrid.querySelectorAll('.favorite-card');
    const allSelected = selectedCandidates.size === visibleCards.length;
    
    visibleCards.forEach(card => {
        const candidateId = parseInt(card.dataset.candidateId);
        const checkbox = card.querySelector('input[type="checkbox"]');
        
        if (allSelected) {
            selectedCandidates.delete(candidateId);
            checkbox.checked = false;
            card.classList.remove('selected');
        } else {
            selectedCandidates.add(candidateId);
            checkbox.checked = true;
            card.classList.add('selected');
        }
    });
    
    updateBulkActionsState();
}

// Update bulk actions state
function updateBulkActionsState() {
    const selectedCount = selectedCandidates.size;
    bulkActionsBtn.disabled = selectedCount === 0;
    bulkActionsBtn.innerHTML = `
        <i class="fas fa-tasks"></i> Bulk Actions ${selectedCount > 0 ? `(${selectedCount})` : ''}
    `;
    
    // Update select all button text
    const visibleCards = favoritesGrid.querySelectorAll('.favorite-card');
    const allSelected = selectedCount === visibleCards.length && visibleCards.length > 0;
    selectAllBtn.innerHTML = `
        <i class="fas fa-${allSelected ? 'square' : 'check-square'}"></i> 
        ${allSelected ? 'Deselect All' : 'Select All'}
    `;
}

// Show candidate details modal
async function showCandidateDetails(candidateId) {
    try {
        const candidate = allFavorites.find(c => c.id === candidateId);
        if (!candidate) return;
        
        // Get additional details if needed
        const response = await fetch(`/api/candidates/${candidateId}`);
        const data = await response.json();
        
        if (data.success) {
            const detailModal = document.getElementById('candidate-detail-modal');
            const modalTitle = document.getElementById('detail-modal-title');
            const modalBody = document.getElementById('detail-modal-body');
            
            modalTitle.textContent = candidate.candidate_name;
            modalBody.innerHTML = createDetailedCandidateView(candidate, data.candidate);
            
            detailModal.style.display = 'block';
        }
    } catch (error) {
        console.error('Error loading candidate details:', error);
        showNotification('Failed to load candidate details', 'error');
    }
}

// Show candidate CV modal
async function showCandidateCV(candidateId) {
    try {
        const candidate = allFavorites.find(c => c.id === candidateId);
        if (!candidate) return;
        
        const response = await fetch(`/api/candidates/${candidateId}/resume`);
        const data = await response.json();
        
        const cvModal = document.getElementById('cv-viewer-modal');
        const cvTitle = document.getElementById('cv-modal-title');
        const cvContent = document.getElementById('cv-content');
        
        cvTitle.textContent = `${candidate.candidate_name} - Resume`;
        
        if (data.original_resume_text) {
            cvContent.innerHTML = formatResumeText(data.original_resume_text);
        } else {
            cvContent.innerHTML = '<div class="no-cv">Resume content not available</div>';
        }
        
        cvModal.style.display = 'block';
        
    } catch (error) {
        console.error('Error loading CV:', error);
        showNotification('Failed to load resume content', 'error');
    }
}

// Remove single favorite
async function removeSingleFavorite(candidateId) {
    if (!confirm('Are you sure you want to remove this candidate from favorites?')) {
        return;
    }
    
    try {
        const response = await fetch(`/api/favorites/${candidateId}`, {
            method: 'DELETE'
        });
        
        const data = await response.json();
        
        if (data.success) {
            showNotification('Candidate removed from favorites', 'success');
            loadFavorites(); // Reload to update counts and display
        } else {
            throw new Error(data.error || 'Failed to remove favorite');
        }
    } catch (error) {
        console.error('Error removing favorite:', error);
        showNotification('Failed to remove favorite: ' + error.message, 'error');
    }
}

// Bulk remove favorites
async function bulkRemoveFavorites() {
    if (selectedCandidates.size === 0) return;
    
    if (!confirm(`Remove ${selectedCandidates.size} candidates from favorites?`)) {
        return;
    }
    
    const promises = Array.from(selectedCandidates).map(candidateId =>
        fetch(`/api/favorites/${candidateId}`, { method: 'DELETE' })
    );
    
    try {
        await Promise.all(promises);
        showNotification(`${selectedCandidates.size} candidates removed from favorites`, 'success');
        selectedCandidates.clear();
        closeBulkModal();
        loadFavorites();
    } catch (error) {
        console.error('Error in bulk remove:', error);
        showNotification('Failed to remove some favorites', 'error');
    }
}

// Utility functions
function showLoading(show) {
    loadingState.style.display = show ? 'flex' : 'none';
    favoritesGrid.style.display = show ? 'none' : 'grid';
}

function showEmptyState() {
    loadingState.style.display = 'none';
    emptyState.style.display = 'block';
    favoritesGrid.style.display = 'none';
}

function showBulkModal() {
    if (selectedCandidates.size === 0) return;
    
    document.getElementById('selected-count').textContent = selectedCandidates.size;
    document.getElementById('bulk-modal').style.display = 'block';
}

function closeBulkModal() {
    document.getElementById('bulk-modal').style.display = 'none';
}

function closeDetailModal() {
    document.getElementById('candidate-detail-modal').style.display = 'none';
}

function closeCVModal() {
    document.getElementById('cv-viewer-modal').style.display = 'none';
}

// Format resume text for display
function formatResumeText(text) {
    return text
        .replace(/\n\n+/g, '</p><p>')
        .replace(/\n/g, '<br>')
        .replace(/^/, '<p>')
        .replace(/$/, '</p>')
        .replace(/<p><\/p>/g, '')
        .replace(/([A-Z][A-Z\s]+):/g, '<strong>$1:</strong>')
        .replace(/(Email|Phone|LinkedIn|GitHub):\s*([^\<\s]+)/gi, '<strong>$1:</strong> <span class="contact-info">$2</span>');
}

// Show notification
function showNotification(message, type = 'info') {
    const notification = document.createElement('div');
    notification.className = `notification notification-${type}`;
    notification.innerHTML = `
        <span>${message}</span>
        <button onclick="this.parentElement.remove()">×</button>
    `;
    
    document.getElementById('notifications-container').appendChild(notification);
    
    // Auto remove after 5 seconds
    setTimeout(() => {
        if (notification.parentElement) {
            notification.remove();
        }
    }, 5000);
}

// Debounce utility
function debounce(func, wait) {
    let timeout;
    return function executedFunction(...args) {
        const later = () => {
            clearTimeout(timeout);
            func(...args);
        };
        clearTimeout(timeout);
        timeout = setTimeout(later, wait);
    };
}

// Placeholder functions for features to be implemented
function editCandidateNotes(candidateId) {
    showNotification('Edit notes feature coming soon', 'info');
}

function bulkExportFavorites() {
    showNotification('Bulk export feature coming soon', 'info');
}

function bulkAddNotes() {
    showNotification('Bulk notes feature coming soon', 'info');
}

function exportCurrentPosition() {
    showNotification('Export feature coming soon', 'info');
}

function searchInCV() {
    showNotification('CV search feature coming soon', 'info');
}

function clearCVSearch() {
    document.getElementById('cv-search').value = '';
}

function createDetailedCandidateView(favorite, detailed) {
    return `
        <div class="detailed-candidate-view">
            <div class="candidate-summary">
                <h4>Candidate Summary</h4>
                <p>${detailed.summary || 'No summary available'}</p>
            </div>
            
            <div class="candidate-scores">
                <h4>Detailed Scores</h4>
                <div class="scores-grid">
                    ${detailed.detailed_scores ? Object.entries(detailed.detailed_scores).map(([key, value]) => `
                        <div class="score-item">
                            <span class="score-label">${key.replace(/_/g, ' ')}</span>
                            <span class="score-value">${value}</span>
                        </div>
                    `).join('') : 'No detailed scores available'}
                </div>
            </div>
            
            <div class="candidate-analysis">
                <h4>Analysis</h4>
                <div class="analysis-sections">
                    ${detailed.strengths ? `
                        <div class="analysis-section">
                            <h5>Strengths</h5>
                            <ul>${detailed.strengths.map(s => `<li>${s}</li>`).join('')}</ul>
                        </div>
                    ` : ''}
                    
                    ${detailed.weaknesses ? `
                        <div class="analysis-section">
                            <h5>Areas for Improvement</h5>
                            <ul>${detailed.weaknesses.map(w => `<li>${w}</li>`).join('')}</ul>
                        </div>
                    ` : ''}
                </div>
            </div>
        </div>
    `;
}