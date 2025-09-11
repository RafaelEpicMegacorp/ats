// ===== ERROR HANDLER =====
window.onerror = function(message, source, lineno, colno, error) {
    console.error('🚨 JAVASCRIPT ERROR DETECTED:');
    console.error('Message:', message);
    console.error('Source:', source);
    console.error('Line:', lineno, 'Column:', colno);
    console.error('Error object:', error);
    alert('JavaScript Error: ' + message + ' at line ' + lineno);
    return true;
};


// Global variables
let jdFile = null;
let resumeFiles = [];
let analysisResults = [];
let positionMetadata = null; // Store position classification and scoring categories
let appendMode = false;
let currentBatchId = null;
let allBatches = [];

// DOM elements
const jdUpload = document.getElementById('jd-upload');
const resumeUpload = document.getElementById('resume-upload');
const jdUploadArea = document.getElementById('jd-upload-area');
const resumeUploadArea = document.getElementById('resume-upload-area');
const jdFileInfo = document.getElementById('jd-file-info');
const resumeFileInfo = document.getElementById('resume-file-info');
const analyzeBtn = document.getElementById('analyze-btn');
const progressSection = document.getElementById('progress-section');
const resultsSection = document.getElementById('results-section');
const progressFill = document.getElementById('progress-fill');
const progressCurrent = document.getElementById('progress-current');
const progressTotal = document.getElementById('progress-total');
const candidatesGrid = document.getElementById('candidates-grid');
const statsGrid = document.getElementById('stats-grid');
const scoreFilter = document.getElementById('score-filter');
const sortBy = document.getElementById('sort-by');
const exportBtn = document.getElementById('export-btn');
const detailModal = document.getElementById('detail-modal');
const modalClose = document.getElementById('modal-close');
const modalBody = document.getElementById('modal-body');

// Initialize event listeners
document.addEventListener('DOMContentLoaded', function() {
    initializeUploadAreas();
    initializeEventListeners();
});

function initializeUploadAreas() {
    // Job Description Upload
    setupUploadArea(jdUploadArea, jdUpload, handleJDUpload, false);
    
    // Resume Upload
    setupUploadArea(resumeUploadArea, resumeUpload, handleResumeUpload, true);
}

function setupUploadArea(area, input, handler, multiple) {
    // Drag and drop events
    area.addEventListener('dragover', (e) => {
        e.preventDefault();
        area.classList.add('dragover');
    });
    
    area.addEventListener('dragleave', () => {
        area.classList.remove('dragover');
    });
    
    area.addEventListener('drop', (e) => {
        e.preventDefault();
        area.classList.remove('dragover');
        
        const files = Array.from(e.dataTransfer.files);
        if (multiple) {
            handler(files);
        } else {
            handler(files[0]);
        }
    });
    
    // File input change
    input.addEventListener('change', (e) => {
        if (multiple) {
            handler(Array.from(e.target.files));
        } else {
            handler(e.target.files[0]);
        }
    });
}

function handleJDUpload(file) {
    if (!file) return;
    
    if (!isValidFileType(file)) {
        alert('Please upload a PDF or DOCX file for the job description.');
        return;
    }
    
    jdFile = file;
    displayFileInfo(file, jdFileInfo, false);
    checkAnalyzeButton();
}

function handleResumeUpload(files) {
    if (!files || files.length === 0) return;
    
    // Validate files (type and size)
    const validationResult = validateFiles(Array.from(files));
    
    if (validationResult.errors.length > 0) {
        showFileValidationErrors(validationResult.errors);
    }
    
    if (validationResult.validFiles.length === 0) {
        alert('No valid files selected. Please check file types and sizes.');
        return;
    }
    
    // Show validation summary if some files were skipped OR if batch is large
    if (validationResult.validFiles.length !== files.length || validationResult.validFiles.length > 50) {
        showValidationSummary(validationResult);
    }
    
    resumeFiles = validationResult.validFiles;
    displayFileInfo(validationResult.validFiles, resumeFileInfo, true);
    checkAnalyzeButton();
}

function isValidFileType(file) {
    const validTypes = [
        'application/pdf',
        'application/vnd.openxmlformats-officedocument.wordprocessingml.document'
    ];
    return validTypes.includes(file.type);
}

// File validation constants
const MAX_FILE_SIZE = 5 * 1024 * 1024; // 5MB per file
const MAX_TOTAL_SIZE = 128 * 1024 * 1024; // 128MB total
const MAX_FILE_COUNT = 200; // Maximum number of files

function validateFiles(files) {
    const validFiles = [];
    const errors = [];
    let totalSize = 0;
    
    // Check file count
    if (files.length > MAX_FILE_COUNT) {
        errors.push(`Too many files selected. Maximum ${MAX_FILE_COUNT} files allowed. You selected ${files.length} files.`);
        return { validFiles: [], errors };
    }
    
    files.forEach((file, index) => {
        const fileErrors = [];
        
        // Check file type
        if (!isValidFileType(file)) {
            fileErrors.push(`Invalid file type (only PDF and DOCX allowed)`);
        }
        
        // Check individual file size
        if (file.size > MAX_FILE_SIZE) {
            fileErrors.push(`File too large (${formatFileSize(file.size)}). Maximum ${formatFileSize(MAX_FILE_SIZE)} per file.`);
        }
        
        // Check if file is empty
        if (file.size === 0) {
            fileErrors.push(`File is empty`);
        }
        
        if (fileErrors.length === 0) {
            validFiles.push(file);
            totalSize += file.size;
        } else {
            errors.push(`"${file.name}": ${fileErrors.join(', ')}`);
        }
    });
    
    // Check total size
    if (totalSize > MAX_TOTAL_SIZE) {
        errors.push(`Total file size too large (${formatFileSize(totalSize)}). Maximum ${formatFileSize(MAX_TOTAL_SIZE)} total.`);
        return { validFiles: [], errors };
    }
    
    return { validFiles, errors, totalSize };
}

function showFileValidationErrors(errors) {
    const errorMessage = `File Validation Errors:\n\n${errors.join('\n\n')}`;
    alert(errorMessage);
}

function showValidationSummary(result) {
    const { validFiles, errors } = result;
    const skippedCount = errors.length;
    const validCount = validFiles.length;
    
    let message = '';
    
    if (validCount > 0 && skippedCount > 0) {
        message = `✅ ${validCount} files ready for processing\n❌ ${skippedCount} files skipped due to validation errors\n\nCheck the file list below for details.`;
    }
    
    // Add performance warnings for large batches
    if (validCount > 100) {
        message += `\n\n⚠️ LARGE BATCH WARNING:\nProcessing ${validCount} files may take 15-30 minutes and could fail due to resource limits.\n\nRECOMMENDATION: Consider splitting into smaller batches of 50-75 files for optimal performance.`;
    } else if (validCount > 50) {
        message += `\n\n💡 PERFORMANCE TIP:\nProcessing ${validCount} files may take 5-15 minutes.\n\nFor faster processing, consider smaller batches of 25-50 files.`;
    }
    
    if (message) {
        alert(message);
    }
}

function displayFileInfo(files, container, multiple) {
    container.innerHTML = '';
    container.classList.add('show');
    
    if (multiple) {
        files.forEach(file => {
            const fileItem = createFileItem(file);
            container.appendChild(fileItem);
        });
    } else {
        const fileItem = createFileItem(files);
        container.appendChild(fileItem);
    }
}

function createFileItem(file) {
    const div = document.createElement('div');
    div.className = 'file-item';
    
    const icon = file.type.includes('pdf') ? 'fas fa-file-pdf' : 'fas fa-file-word';
    const size = formatFileSize(file.size);
    
    div.innerHTML = `
        <i class="${icon}"></i>
        <span class="file-name">${file.name}</span>
        <span class="file-size">${size}</span>
    `;
    
    return div;
}

function formatFileSize(bytes) {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
}

function checkAnalyzeButton() {
    analyzeBtn.disabled = !(jdFile && resumeFiles.length > 0);
}

function initializeEventListeners() {
    analyzeBtn.addEventListener('click', startAnalysis);
    scoreFilter.addEventListener('change', filterAndSortResults);
    sortBy.addEventListener('change', filterAndSortResults);
    exportBtn.addEventListener('click', exportResults);
    modalClose.addEventListener('click', closeModal);
    
    // Add event listeners for new filters
    const positionFilter = document.getElementById('position-filter');
    const selectionFilter = document.getElementById('selection-filter');
    const batchFilter = document.getElementById('batch-filter');
    const viewFavoritesBtn = document.getElementById('view-favorites-btn');
    
    if (positionFilter) {
        positionFilter.addEventListener('change', filterAndSortResults);
    }
    
    if (selectionFilter) {
        selectionFilter.addEventListener('change', filterAndSortResults);
    }
    
    if (batchFilter) {
        batchFilter.addEventListener('change', filterAndSortResults);
    }
    
    if (viewFavoritesBtn) {
        viewFavoritesBtn.addEventListener('click', viewFavorites);
    }
    
    const addMoreCVsBtn = document.getElementById('add-more-cvs-btn');
    if (addMoreCVsBtn) {
        addMoreCVsBtn.addEventListener('click', enterAppendMode);
    }
    
    // Close modal when clicking outside
    window.addEventListener('click', (e) => {
        if (e.target === detailModal) {
            closeModal();
        }
    });
}

async function startAnalysis() {
    if (!jdFile || resumeFiles.length === 0) {
        alert('Please select both a job description and resume files.');
        return;
    }
    
    // Show progress section
    document.getElementById('upload-section').style.display = 'none';
    progressSection.style.display = 'block';
    resultsSection.style.display = 'none';
    
    // Initialize progress
    progressFill.style.width = '0%';
    document.getElementById('stage-description').textContent = 'Preparing analysis...';
    progressCurrent.textContent = '0';
    progressTotal.textContent = resumeFiles.length.toString();
    
    // Reset duplicate tracking
    duplicatesFound = 0;
    document.getElementById('duplicates-found').textContent = '0';
    document.getElementById('time-saved').textContent = '0s';
    
    try {
        const formData = new FormData();
        formData.append('job_description', jdFile);
        
        resumeFiles.forEach((file, index) => {
            formData.append(`resumes`, file);
        });
        
        const response = await fetch('/analyze', {
            method: 'POST',
            body: formData
        });
        
        if (!response.ok) {
            throw new Error(`Server error: ${response.status}`);
        }
        
        // Handle streaming response
        const reader = response.body.getReader();
        const decoder = new TextDecoder();
        let buffer = '';
        
        while (true) {
            const { done, value } = await reader.read();
            
            if (done) break;
            
            buffer += decoder.decode(value, { stream: true });
            const lines = buffer.split('\n');
            buffer = lines.pop(); // Keep incomplete line in buffer
            
            for (const line of lines) {
                if (line.startsWith('data: ')) {
                    try {
                        const data = JSON.parse(line.slice(6));
                        handleProgressUpdate(data);
                    } catch (e) {
                        console.error('Error parsing SSE data:', e);
                    }
                }
            }
        }
        
    } catch (error) {
        console.error('Analysis failed:', error);
        alert('Analysis failed. Please try again. Error: ' + error.message);
        resetToUpload();
    }
}

function handleProgressUpdate(data) {
    if (data.type === 'progress') {
        updateProgressDisplay(data);
        
    } else if (data.type === 'complete') {
        analysisResults = data.results;
        positionMetadata = data.position_metadata; // Store position info for dynamic UI
        displayCompletionMetrics(data.performance_metrics);
        displayResults(data.results, data.statistics);
        
        // Update page title and header with actual position
        updatePageForPosition(positionMetadata);
        
        // Show results section
        progressSection.style.display = 'none';
        resultsSection.style.display = 'block';
        
    } else if (data.type === 'error') {
        alert('Analysis error: ' + data.message);
        resetToUpload();
        
    // Debug data handling
    } else if (data.type === 'debug_init') {
        handleDebugInit(data);
    } else if (data.type === 'position_detection') {
        handlePositionDetection(data);
    } else if (data.type === 'candidate_analysis') {
        handleCandidateAnalysis(data);
    } else if (data.type === 'debug_summary') {
        handleDebugSummary(data);
    }
}

function updateProgressDisplay(data) {
    // Update overall progress
    const overallProgress = data.overall_progress || ((data.current / data.total) * 100);
    progressFill.style.width = `${overallProgress}%`;
    progressCurrent.textContent = data.current.toString();
    progressTotal.textContent = data.total.toString();
    
    // Update total ETA for all remaining jobs
    if (data.estimated_time_remaining) {
        const etaElement = document.getElementById('time-remaining');
        const etaValue = data.estimated_time_remaining;
        
        // Format the ETA display - remove redundant "ETA:" since we have a label
        if (etaValue === 'Calculating...') {
            etaElement.textContent = 'Calculating...';
        } else {
            etaElement.textContent = `${etaValue} remaining`;
        }
    }
    
    // Update current processing info
    updateCurrentProcessing(data);
    
    // Update performance metrics
    updatePerformanceMetrics(data);
    
    // Update processing queue
    updateProcessingQueue(data);
}

function updateCurrentProcessing(data) {
    const currentFilename = document.getElementById('current-filename');
    const processingTime = document.getElementById('processing-time');
    const stageBar = document.getElementById('stage-bar');
    const stageDescription = document.getElementById('stage-description');
    const candidateInfo = document.getElementById('candidate-info');
    const candidateName = document.getElementById('candidate-name');
    const candidateScore = document.getElementById('candidate-score');
    
    // Handle duplicate detection with special UI treatment
    if (data.stage === 'duplicate_found' && data.duplicate) {
        // Update filename with duplicate indicator
        currentFilename.innerHTML = `<i class="fas fa-copy duplicate-icon"></i> ${data.filename || 'Processing...'}`;
        currentFilename.classList.add('duplicate-file');
        
        // Show instant completion for duplicates
        processingTime.textContent = '⚡ 0.1s';
        
        // Set progress to 100% immediately for duplicates
        stageBar.style.width = '100%';
        
        // Enhanced duplicate description with original candidate reference
        const existingCandidate = data.existing_candidate || 'existing candidate';
        stageDescription.innerHTML = `<i class="fas fa-database"></i> Duplicate found - using cached data from "${existingCandidate}"`;
        stageDescription.classList.add('duplicate-description');
        
        // Update stage indicator color for duplicates
        updateStageColor(data.stage, stageBar);
        
        // Show candidate info immediately for duplicates if available
        if (data.candidate_name && data.score !== undefined) {
            candidateName.textContent = `${data.candidate_name} (Cached)`;
            candidateScore.textContent = `${data.score} ⚡`;
            candidateInfo.style.display = 'flex';
            candidateInfo.classList.add('duplicate-candidate');
        }
        
        // Update global duplicate counter
        updateDuplicateCount();
        
        return; // Skip normal processing for duplicates
    }
    
    // Normal processing for non-duplicates
    // Remove duplicate styling if previously applied
    currentFilename.classList.remove('duplicate-file');
    stageDescription.classList.remove('duplicate-description');
    candidateInfo.classList.remove('duplicate-candidate');
    
    // Update filename
    currentFilename.innerHTML = data.filename || 'Processing...';
    
    // Update processing time
    if (data.processing_time !== undefined) {
        processingTime.textContent = `${data.processing_time}s`;
    }
    
    // Update stage progress
    const stageProgress = data.stage_progress || 0;
    stageBar.style.width = `${stageProgress}%`;
    
    // Update stage description
    stageDescription.innerHTML = data.stage_description || 'Processing...';
    
    // Update stage indicator color based on stage
    updateStageColor(data.stage, stageBar);
    
    // Show candidate info if available
    if (data.candidate_name && data.score !== undefined) {
        candidateName.textContent = data.candidate_name;
        candidateScore.textContent = data.score;
        candidateInfo.style.display = 'flex';
    } else {
        candidateInfo.style.display = 'none';
    }
}

function updateStageColor(stage, element) {
    const colors = {
        'file_processed': 'linear-gradient(90deg, #28a745 0%, #20c997 100%)',
        'ai_analysis': 'linear-gradient(90deg, #007bff 0%, #667eea 100%)',
        'completed': 'linear-gradient(90deg, #28a745 0%, #20c997 100%)',
        'error': 'linear-gradient(90deg, #dc3545 0%, #c82333 100%)',
        'duplicate_found': 'linear-gradient(90deg, #17a2b8 0%, #138496 100%)' // Cyan gradient for duplicates
    };
    
    element.style.background = colors[stage] || 'linear-gradient(90deg, #6c757d 0%, #495057 100%)';
}

// Global duplicate tracking
let duplicatesFound = 0;

function updateDuplicateCount() {
    duplicatesFound++;
    
    // Update the duplicate counter in performance metrics
    const duplicateCounter = document.getElementById('duplicates-found');
    if (duplicateCounter) {
        duplicateCounter.textContent = duplicatesFound.toString();
    }
    
    // Calculate and display time saved
    const timeSaved = duplicatesFound * 25; // Assume ~25s saved per duplicate
    const timeSavedElement = document.getElementById('time-saved');
    if (timeSavedElement) {
        timeSavedElement.textContent = `${timeSaved}s`;
    }
}

function updatePerformanceMetrics(data) {
    if (data.processing_time) {
        const avgTime = data.processing_time;
        document.getElementById('avg-time').textContent = `${avgTime}s`;
        
        // Calculate processing speed
        if (data.current > 0) {
            const speed = (data.current / (data.processing_time * data.current / 60)).toFixed(1);
            document.getElementById('processing-speed').textContent = `${speed}/min`;
        }
    }
    
    if (data.tokens_used) {
        document.getElementById('tokens-used').textContent = data.tokens_used.toString();
    }
    
    if (data.current) {
        document.getElementById('api-calls').textContent = data.current.toString();
    }
}

// Global queue state
let processingQueue = [];

function initializeProcessingQueue(totalFiles) {
    processingQueue = Array.from({length: totalFiles}, (_, i) => ({
        index: i + 1,
        filename: `Resume ${i + 1}`,
        status: 'pending'
    }));
    renderProcessingQueue();
}

function updateProcessingQueue(data) {
    if (processingQueue.length === 0) {
        initializeProcessingQueue(data.total);
    }
    
    // Update current item
    const currentIndex = data.current - 1;
    if (currentIndex >= 0 && currentIndex < processingQueue.length) {
        processingQueue[currentIndex].filename = data.filename || `Resume ${data.current}`;
        
        if (data.stage === 'duplicate_found' && data.duplicate) {
            processingQueue[currentIndex].status = 'duplicate';
            processingQueue[currentIndex].score = data.score;
            processingQueue[currentIndex].existing_candidate = data.existing_candidate;
            processingQueue[currentIndex].duplicate = true;
        } else if (data.stage === 'completed') {
            processingQueue[currentIndex].status = 'completed';
            processingQueue[currentIndex].score = data.score;
        } else if (data.stage === 'error') {
            processingQueue[currentIndex].status = 'error';
        } else {
            processingQueue[currentIndex].status = 'processing';
        }
    }
    
    renderProcessingQueue();
}

function renderProcessingQueue() {
    const container = document.getElementById('queue-container');
    if (!container || processingQueue.length === 0) return;
    
    container.innerHTML = processingQueue.map(item => {
        let statusDisplay = '';
        let statusClass = item.status;
        
        if (item.status === 'duplicate') {
            statusDisplay = `<i class="fas fa-copy duplicate-queue-icon"></i> Cached${item.score ? ` ${item.score}` : ''}`;
            statusClass += ' duplicate-queue-item';
        } else if (item.status === 'completed' && item.score) {
            statusDisplay = `✓ ${item.score}`;
        } else if (item.status === 'processing') {
            statusDisplay = '⏳ Processing';
        } else if (item.status === 'error') {
            statusDisplay = '❌ Error';
        } else {
            statusDisplay = '⏸ Pending';
        }
        
        return `
            <div class="queue-item ${statusClass}">
                <span class="queue-filename">${item.filename}</span>
                <span class="queue-status ${item.status}" title="${item.duplicate ? `Duplicate of: ${item.existing_candidate || 'existing candidate'}` : ''}">
                    ${statusDisplay}
                </span>
            </div>
        `;
    }).join('');
}

function displayCompletionMetrics(metrics) {
    if (!metrics) return;
    
    document.getElementById('processing-speed').textContent = metrics.processing_speed || '-';
    document.getElementById('avg-time').textContent = `${metrics.average_time_per_resume}s` || '-';
    document.getElementById('tokens-used').textContent = metrics.total_tokens_used || '-';
    document.getElementById('api-calls').textContent = metrics.total_processed || '-';
}

function displayResults(results, statistics) {
    displayStatistics(statistics);
    displayCandidates(results);
    populateBatchFilter();
}

function displayStatistics(stats) {
    statsGrid.innerHTML = `
        <div class="stat-item">
            <span class="stat-number">${stats.total_candidates}</span>
            <div class="stat-label">Total Candidates</div>
        </div>
        <div class="stat-item">
            <span class="stat-number">${Math.round(stats.average_score)}</span>
            <div class="stat-label">Average Score</div>
        </div>
        <div class="stat-item">
            <span class="stat-number">${stats.strong_fits}</span>
            <div class="stat-label">Strong Fits (80+)</div>
        </div>
        <div class="stat-item">
            <span class="stat-number">${stats.good_fits}</span>
            <div class="stat-label">Good Fits (70-79)</div>
        </div>
        <div class="stat-item">
            <span class="stat-number">${stats.moderate_fits}</span>
            <div class="stat-label">Moderate Fits (50-69)</div>
        </div>
        <div class="stat-item">
            <span class="stat-number">${stats.highest_score}</span>
            <div class="stat-label">Highest Score</div>
        </div>
    `;
}

function displayCandidates(results) {
    candidatesGrid.innerHTML = '';
    
    results.forEach(candidate => {
        if (candidate.error) {
            candidatesGrid.appendChild(createErrorCard(candidate));
        } else {
            candidatesGrid.appendChild(createCandidateCard(candidate));
        }
    });
}

function createCandidateCard(candidate) {
    const card = document.createElement('div');
    card.className = 'candidate-card';
    card.dataset.candidateId = candidate.id; // Add candidate ID for click handling
    
    const scoreClass = getScoreClass(candidate.overall_score);
    const recClass = getRecommendationClass(candidate.recommendation);
    
    // Get top 3 technologies
    const topTechs = candidate.key_technologies_found?.slice(0, 3) || [];
    
    // Get position classification data
    const positionClass = candidate.position_classification || {};
    const primaryPosition = positionClass.primary_position || 'Not Classified';
    const positionBadgeClass = getPositionBadgeClass(primaryPosition);
    
    // Get candidate details
    const candidateDetails = candidate.candidate_details || {};
    const personalInfo = candidateDetails.personal_info || {};
    const professionalInfo = candidateDetails.professional_info || {};
    
    // Check if candidate is selected
    const isSelected = candidate.selected === 1 || candidate.selected === true;
    const candidateId = candidate.id;
    
    // Check if duplicate
    const isDuplicate = candidate.duplicate === true;
    
    card.innerHTML = `
        <div class="candidate-header">
            <div class="candidate-header-left">
                <div class="candidate-name-row">
                    <div class="candidate-name">${candidate.candidate_name}</div>
                    ${candidate.batch_name ? `<span class="batch-badge"><i class="fas fa-layer-group"></i> ${candidate.batch_name}</span>` : ''}
                    ${isDuplicate ? '<span class="duplicate-badge"><i class="fas fa-copy"></i> Duplicate</span>' : ''}
                </div>
                <div class="candidate-file">${candidate.candidate_file}</div>
                <div class="candidate-details-preview">
                    ${personalInfo.email ? `<span class="detail-item"><i class="fas fa-envelope"></i> ${personalInfo.email}</span>` : ''}
                    ${personalInfo.country ? `<span class="detail-item"><i class="fas fa-map-marker-alt"></i> ${personalInfo.country}</span>` : ''}
                    ${professionalInfo.years_experience ? `<span class="detail-item"><i class="fas fa-clock"></i> ${professionalInfo.years_experience} years</span>` : ''}
                </div>
            </div>
            <div class="candidate-header-right">
                <div class="overall-score ${scoreClass}">${candidate.overall_score}</div>
                ${candidateId ? `
                <button class="favorite-btn ${isSelected ? 'selected' : ''}" 
                        onclick="toggleCandidateSelection(event, ${candidateId}, this)" 
                        title="${isSelected ? 'Remove from favorites' : 'Add to favorites'}">
                    <i class="fas fa-star"></i>
                </button>
                ` : ''}
            </div>
        </div>
        
        <div class="position-classification">
            <span class="position-badge ${positionBadgeClass}">${primaryPosition}</span>
            ${positionClass.experience_level ? `<span class="experience-badge">${positionClass.experience_level}</span>` : ''}
            ${positionClass.confidence_scores ? `<span class="confidence-score">Confidence: ${positionClass.confidence_scores[primaryPosition] || 0}%</span>` : ''}
        </div>
        
        <div class="candidate-summary" onclick="showCandidateDetails(event, candidate)">${candidate.summary}</div>
        
        <div class="skills-preview">
            ${topTechs.map(tech => `<span class="skill-tag">${tech}</span>`).join('')}
        </div>
        
        <div class="detailed-scores">
            ${generateDynamicScores(candidate.detailed_scores)}
        </div>
        
        <div class="recommendation ${recClass}">
            ${candidate.recommendation?.replace('_', ' ')} • Interview: ${candidate.interview_recommendation}
        </div>
    `;
    
    return card;
}

// Generate dynamic score items based on actual analysis results
function generateDynamicScores(detailedScores) {
    if (!detailedScores || typeof detailedScores !== 'object') {
        return '<div class="no-scores">No detailed scores available</div>';
    }
    
    // Get scoring categories from position metadata if available, otherwise use all available scores
    let categoriesToShow = Object.keys(detailedScores);
    
    // If we have position metadata, prioritize the defined scoring categories
    if (positionMetadata && positionMetadata.scoring_categories) {
        const definedCategories = Object.keys(positionMetadata.scoring_categories);
        // Show defined categories first, then any additional scores
        const additionalCategories = categoriesToShow.filter(cat => !definedCategories.includes(cat));
        categoriesToShow = [...definedCategories, ...additionalCategories];
    }
    
    // Limit to top 3-4 most relevant scores for card display
    const topCategories = categoriesToShow.slice(0, 3);
    
    return topCategories.map(categoryKey => {
        const score = detailedScores[categoryKey] || 0;
        const label = formatScoreLabel(categoryKey);
        
        return `
            <div class="score-item">
                <span class="score-label">${label}</span>
                <div class="score-bar">
                    <div class="score-bar-fill" style="width: ${score}%; background: ${getScoreColor(score)}"></div>
                </div>
                <span class="score-value">${score}</span>
            </div>
        `;
    }).join('');
}

// Format score category keys into readable labels
function formatScoreLabel(categoryKey) {
    // Handle common abbreviations and special cases
    const specialCases = {
        'ui_ux_experience': 'UI/UX Experience',
        'ci_cd_integration': 'CI/CD Integration',
        'api_testing_skills': 'API Testing',
        'api_development': 'API Development',
        'frontend_frameworks': 'Frontend Frameworks',
        'backend_frameworks': 'Backend Frameworks'
    };
    
    if (specialCases[categoryKey]) {
        return specialCases[categoryKey];
    }
    
    // Convert snake_case to Title Case
    return categoryKey
        .split('_')
        .map(word => word.charAt(0).toUpperCase() + word.slice(1))
        .join(' ');
}

function createErrorCard(candidate) {
    const card = document.createElement('div');
    card.className = 'candidate-card';
    card.style.borderLeft = '5px solid #dc3545';
    
    card.innerHTML = `
        <div class="candidate-header">
            <div>
                <div class="candidate-name">Analysis Failed</div>
                <div class="candidate-file">${candidate.candidate_file}</div>
            </div>
            <div class="overall-score score-weak">ERR</div>
        </div>
        
        <div class="candidate-summary">Failed to analyze this resume. Please check the file format and try again.</div>
        
        <div class="recommendation rec-weak-fit">
            Processing Error
        </div>
    `;
    
    return card;
}

function getScoreClass(score) {
    if (score >= 80) return 'score-strong';
    if (score >= 70) return 'score-good';
    if (score >= 50) return 'score-moderate';
    return 'score-weak';
}

function getRecommendationClass(recommendation) {
    if (recommendation === 'STRONG_FIT') return 'rec-strong-fit';
    if (recommendation === 'GOOD_FIT') return 'rec-good-fit';
    if (recommendation === 'MODERATE_FIT') return 'rec-moderate-fit';
    return 'rec-weak-fit';
}

function getScoreColor(score) {
    if (score >= 80) return '#28a745';
    if (score >= 70) return '#007bff';
    if (score >= 50) return '#ffc107';
    return '#dc3545';
}

function getPositionBadgeClass(position) {
    switch (position) {
        case 'Backend Developer': return 'position-backend';
        case 'Frontend Developer': return 'position-frontend';
        case 'Full Stack Developer': return 'position-fullstack';
        case 'DevOps Engineer': return 'position-devops';
        case 'Data Engineer': return 'position-data';
        case 'Mobile Developer': return 'position-mobile';
        case 'QA Engineer': return 'position-qa';
        default: return 'position-unknown';
    }
}

async function toggleCandidateSelection(event, candidateId, buttonElement) {
    event.stopPropagation(); // Prevent card click event
    
    const isSelected = buttonElement.classList.contains('selected');
    const newState = !isSelected;
    
    try {
        const response = await fetch(`/api/candidates/${candidateId}/select`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ 
                selected: newState,
                notes: newState ? 'Marked as favorite from UI' : ''
            })
        });
        
        if (response.ok) {
            // Update button visual state
            if (newState) {
                buttonElement.classList.add('selected');
                buttonElement.title = 'Remove from favorites';
                buttonElement.innerHTML = '<i class="fas fa-star"></i>';
            } else {
                buttonElement.classList.remove('selected');
                buttonElement.title = 'Add to favorites';
                buttonElement.innerHTML = '<i class="far fa-star"></i>';
            }
            
            // Show success feedback
            showNotification(newState ? 'Candidate added to favorites' : 'Candidate removed from favorites', 'success');
            
        } else {
            throw new Error('Failed to update candidate selection');
        }
    } catch (error) {
        console.error('Error updating candidate selection:', error);
        showNotification('Failed to update candidate selection', 'error');
    }
}

function showCandidateDetails(event, candidate) {
    if (event) {
        event.stopPropagation();
    }
    
    // Navigate to dedicated candidate administration page
    const candidateId = candidate.id || candidate.candidate_id;
    if (candidateId) {
        window.location.href = `/candidate/${candidateId}`;
        return;
    }
    
    console.error('Candidate ID not found:', candidate);
    showNotification('Unable to open candidate details - ID not found', 'error');
}


function showNotification(message, type = 'info') {
    // Create notification element
    const notification = document.createElement('div');
    notification.className = `notification notification-${type}`;
    notification.innerHTML = `
        <span>${message}</span>
        <button onclick="this.parentElement.remove()">×</button>
    `;
    
    // Add to page
    document.body.appendChild(notification);
    
    // Auto remove after 3 seconds
    setTimeout(() => {
        if (notification.parentElement) {
            notification.remove();
        }
    }, 3000);
}

async function viewFavorites() {
    try {
        const response = await fetch('/api/candidates/selected');
        const data = await response.json();
        
        if (data.success && data.selected_candidates) {
            // Display favorites in a modal or new section
            showFavoritesModal(data.selected_candidates);
        } else {
            showNotification('No favorite candidates found', 'info');
        }
    } catch (error) {
        console.error('Error loading favorites:', error);
        showNotification('Failed to load favorites', 'error');
    }
}

function showFavoritesModal(favorites) {
    const favoritesContent = favorites.length > 0 ? 
        favorites.map(candidate => `
            <div class="favorite-item" id="favorite-${candidate.id}">
                <div class="favorite-header">
                    <div class="favorite-name-section">
                        <strong>${candidate.candidate_name}</strong>
                        <span class="favorite-filename">${candidate.filename}</span>
                    </div>
                    <div class="favorite-score-section">
                        <span class="favorite-score">${candidate.overall_score}</span>
                    </div>
                </div>
                <div class="favorite-details">
                    <span class="favorite-email"><i class="fas fa-envelope"></i> ${candidate.email || 'No email'}</span>
                    <span class="favorite-country"><i class="fas fa-map-marker-alt"></i> ${candidate.country || 'Unknown location'}</span>
                    <span class="favorite-experience"><i class="fas fa-clock"></i> ${candidate.years_experience || 'Unknown'} years</span>
                </div>
                ${candidate.notes ? `<div class="favorite-notes"><i class="fas fa-sticky-note"></i> ${candidate.notes}</div>` : ''}
                <div class="favorite-actions">
                    <button onclick="viewCandidateResume(${candidate.id})" class="view-resume-btn">
                        <i class="fas fa-file-alt"></i> View Resume
                    </button>
                    <button onclick="showCandidateDetails(event, ${JSON.stringify(candidate).replace(/"/g, '&quot;')})" class="view-details-btn">
                        <i class="fas fa-info-circle"></i> Full Details
                    </button>
                </div>
                <div class="resume-content" id="resume-content-${candidate.id}" style="display: none;">
                    <div class="resume-loading">Loading resume...</div>
                </div>
            </div>
        `).join('') :
        '<p>No favorite candidates selected yet.</p>';
    
    modalBody.innerHTML = `
        <div class="favorites-modal">
            <h2><i class="fas fa-star"></i> Favorite Candidates (${favorites.length})</h2>
            <div class="favorites-list">
                ${favoritesContent}
            </div>
            <div class="favorites-actions">
                <button onclick="exportFavorites()" class="export-favorites-btn">
                    <i class="fas fa-download"></i> Export Favorites
                </button>
                <button onclick="closeFavoritesModal()" class="close-favorites-btn">
                    <i class="fas fa-times"></i> Close
                </button>
            </div>
        </div>
    `;
    
    detailModal.style.display = 'block';
}

function exportFavorites() {
    // Filter to only selected candidates for export
    const selectedCandidates = analysisResults.filter(candidate => 
        candidate.selected === 1 || candidate.selected === true
    );
    
    if (selectedCandidates.length === 0) {
        showNotification('No favorite candidates to export', 'warning');
        return;
    }
    
    // Use existing export function but with filtered data
    const originalResults = analysisResults;
    analysisResults = selectedCandidates;
    exportResults();
    analysisResults = originalResults;
    
    showNotification(`Exported ${selectedCandidates.length} favorite candidates`, 'success');
}

function filterAndSortResults() {
    let filteredResults = [...analysisResults];
    
    // Apply position filter
    const positionFilter = document.getElementById('position-filter');
    if (positionFilter && positionFilter.value !== 'all') {
        filteredResults = filteredResults.filter(candidate => {
            if (candidate.error) return false;
            const primaryPosition = candidate.position_classification?.primary_position;
            return primaryPosition === positionFilter.value;
        });
    }
    
    // Apply batch filter
    const batchFilter = document.getElementById('batch-filter');
    if (batchFilter && batchFilter.value !== 'all') {
        filteredResults = filteredResults.filter(candidate => {
            if (candidate.error) return false;
            const batchName = candidate.batch_name;
            return batchName === batchFilter.value;
        });
    }
    
    // Apply score filter
    const filter = scoreFilter.value;
    if (filter !== 'all') {
        filteredResults = filteredResults.filter(candidate => {
            if (candidate.error) return false;
            
            const score = candidate.overall_score;
            switch (filter) {
                case 'strong': return score >= 80;
                case 'good': return score >= 70 && score < 80;
                case 'moderate': return score >= 50 && score < 70;
                case 'weak': return score < 50;
                default: return true;
            }
        });
    }
    
    // Apply selection filter
    const selectionFilter = document.getElementById('selection-filter');
    if (selectionFilter && selectionFilter.value !== 'all') {
        filteredResults = filteredResults.filter(candidate => {
            if (candidate.error) return false;
            const isSelected = candidate.selected === 1 || candidate.selected === true;
            switch (selectionFilter.value) {
                case 'selected': return isSelected;
                case 'unselected': return !isSelected;
                default: return true;
            }
        });
    }
    
    // Apply sort
    const sortField = sortBy.value;
    filteredResults.sort((a, b) => {
        if (a.error || b.error) return 0;
        
        let aValue, bValue;
        
        if (sortField === 'overall_score') {
            aValue = a.overall_score;
            bValue = b.overall_score;
        } else if (a.detailed_scores && b.detailed_scores) {
            aValue = a.detailed_scores[sortField] || 0;
            bValue = b.detailed_scores[sortField] || 0;
        } else {
            return 0;
        }
        
        return bValue - aValue; // Descending order
    });
    
    displayCandidates(filteredResults);
}

function showCandidateDetails(candidate) {
    if (candidate.error) return;
    
    // Navigate to dedicated candidate administration page
    const candidateId = candidate.id || candidate.candidate_id;
    if (candidateId) {
        window.location.href = `/candidate/${candidateId}`;
        return;
    }
    
    console.error('Candidate ID not found:', candidate);
    showNotification('Unable to open candidate details - ID not found', 'error');
}

function closeModal() {
    detailModal.style.display = 'none';
}

function exportResults() {
    if (!analysisResults.length) return;
    
    const csvContent = generateCSV(analysisResults);
    downloadFile(csvContent, 'resume_analysis_results.csv', 'text/csv');
}

function generateCSV(results) {
    if (!results.length) return '';
    
    // Dynamically determine all unique scoring categories from the results
    const allScoringCategories = new Set();
    results.forEach(candidate => {
        if (candidate.detailed_scores && typeof candidate.detailed_scores === 'object') {
            Object.keys(candidate.detailed_scores).forEach(key => allScoringCategories.add(key));
        }
    });
    
    // Convert to sorted array and format labels
    const scoringCategoryKeys = Array.from(allScoringCategories).sort();
    const scoringCategoryHeaders = scoringCategoryKeys.map(key => formatScoreLabel(key));
    
    // Build dynamic headers
    const headers = [
        'Candidate Name',
        'File',
        'Overall Score',
        ...scoringCategoryHeaders,
        'Recommendation',
        'Interview',
        'Summary'
    ];
    
    // Generate rows with dynamic scoring columns
    const rows = results.map(candidate => {
        const scoringValues = scoringCategoryKeys.map(key => 
            candidate.detailed_scores?.[key] || 0
        );
        
        return [
            candidate.candidate_name || 'Unknown',
            candidate.candidate_file || 'Unknown',
            candidate.overall_score || 0,
            ...scoringValues,
            candidate.recommendation || 'Unknown',
            candidate.interview_recommendation || 'Unknown',
            `"${(candidate.summary || '').replace(/"/g, '""')}"`
        ];
    });
    
    return [headers, ...rows].map(row => row.join(',')).join('\n');
}

function downloadFile(content, filename, contentType) {
    const blob = new Blob([content], { type: contentType });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = filename;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    URL.revokeObjectURL(url);
}

function resetToUpload() {
    document.getElementById('upload-section').style.display = 'block';
    progressSection.style.display = 'none';
    resultsSection.style.display = 'none';
    
    // Reset append mode
    appendMode = false;
    updateUploadSectionForMode();
}

// New functions for append mode functionality
function enterAppendMode() {
    appendMode = true;
    
    // Show upload section and hide results temporarily
    document.getElementById('upload-section').style.display = 'block';
    resultsSection.style.display = 'none';
    
    // Update the upload section UI for append mode
    updateUploadSectionForMode();
    
    // Clear any existing files
    resumeFiles = [];
    displayFileInfo(resumeFiles, resumeFileInfo, true);
    checkAnalyzeButton();
    
    // Scroll to upload section
    document.getElementById('upload-section').scrollIntoView({ behavior: 'smooth' });
}

function updateUploadSectionForMode() {
    const analyzeBtn = document.getElementById('analyze-btn');
    const jdUploadGroup = document.querySelector('.upload-group'); // First upload group is JD
    const uploadSectionTitle = document.querySelector('#upload-section h2');
    
    if (appendMode) {
        // Update title
        uploadSectionTitle.innerHTML = '<i class="fas fa-plus"></i> Add More Resumes';
        
        // Hide job description upload in append mode
        jdUploadGroup.style.display = 'none';
        
        // Update button text
        analyzeBtn.innerHTML = '<i class="fas fa-brain"></i> Analyze Additional CVs';
        
        // Enable button if we have resume files (no JD needed)
        analyzeBtn.disabled = !(resumeFiles.length > 0);
    } else {
        // Reset to normal mode
        uploadSectionTitle.innerHTML = '<i class="fas fa-upload"></i> Upload Files';
        
        // Show job description upload
        jdUploadGroup.style.display = 'block';
        
        // Reset button text
        analyzeBtn.innerHTML = '<i class="fas fa-brain"></i> Analyze Resumes';
        
        // Require both JD and resumes
        analyzeBtn.disabled = !(jdFile && resumeFiles.length > 0);
    }
}

function modifyStartAnalysisForAppend() {
    const originalStartAnalysis = startAnalysis;
    
    // Override the startAnalysis function to handle append mode
    window.startAnalysis = async function() {
        if (appendMode) {
            return startAppendAnalysis();
        } else {
            return originalStartAnalysis();
        }
    };
}

async function startAppendAnalysis() {
    if (resumeFiles.length === 0) {
        alert('Please select resume files to add.');
        return;
    }
    
    // Hide upload section and show progress
    document.getElementById('upload-section').style.display = 'none';
    progressSection.style.display = 'block';
    
    try {
        // Prepare form data
        const formData = new FormData();
        resumeFiles.forEach(file => {
            formData.append('resumes', file);
        });
        
        // Start append analysis
        const response = await fetch('/api/analysis/append', {
            method: 'POST',
            body: formData
        });
        
        if (!response.ok) {
            const errorData = await response.json();
            throw new Error(errorData.error || 'Append analysis failed');
        }
        
        // Handle streaming response
        const reader = response.body.getReader();
        const decoder = new TextDecoder();
        
        while (true) {
            const { done, value } = await reader.read();
            if (done) break;
            
            const chunk = decoder.decode(value);
            const lines = chunk.split('\n');
            
            for (const line of lines) {
                if (line.startsWith('data: ')) {
                    try {
                        const data = JSON.parse(line.slice(6));
                        handleAppendProgressUpdate(data);
                    } catch (e) {
                        console.error('Error parsing SSE data:', e);
                    }
                }
            }
        }
    } catch (error) {
        console.error('Append analysis error:', error);
        alert('Append analysis failed. Please try again. Error: ' + error.message);
        resetToUpload();
    }
}

function handleAppendProgressUpdate(data) {
    if (data.type === 'progress') {
        updateProgressDisplay(data);
        
    } else if (data.type === 'append_complete') {
        // Merge new results with existing ones
        const newCandidates = data.new_results || [];
        analysisResults = [...analysisResults, ...newCandidates];
        
        // Update statistics to reflect combined results
        const combinedStats = calculateCombinedStatistics();
        
        // Show results with updated data
        displayResults(analysisResults, combinedStats);
        
        // Update batch filter with new data
        populateBatchFilter();
        
        // Hide progress and show results
        progressSection.style.display = 'none';
        resultsSection.style.display = 'block';
        
        // Reset append mode
        appendMode = false;
        updateUploadSectionForMode();
        
        // Show success notification
        showNotification(`Successfully added ${newCandidates.length} new candidates!`, 'success');
        
    } else if (data.type === 'error') {
        alert('Append analysis error: ' + data.message);
        resetToUpload();
    }
}

function calculateCombinedStatistics() {
    const totalCandidates = analysisResults.length;
    const validScores = analysisResults.filter(c => !c.error && c.overall_score != null);
    
    if (validScores.length === 0) {
        return {
            total_candidates: totalCandidates,
            average_score: 0,
            strong_fits: 0,
            good_fits: 0,
            moderate_fits: 0,
            highest_score: 0
        };
    }
    
    const scores = validScores.map(c => c.overall_score);
    const avgScore = scores.reduce((sum, score) => sum + score, 0) / scores.length;
    
    return {
        total_candidates: totalCandidates,
        average_score: Math.round(avgScore * 10) / 10,
        strong_fits: scores.filter(s => s >= 80).length,
        good_fits: scores.filter(s => s >= 70 && s < 80).length,
        moderate_fits: scores.filter(s => s >= 50 && s < 70).length,
        highest_score: Math.max(...scores)
    };
}

function populateBatchFilter() {
    const batchFilter = document.getElementById('batch-filter');
    if (!batchFilter) return;
    
    // Get unique batch names from current results
    const uniqueBatches = [...new Set(
        analysisResults
            .filter(candidate => candidate.batch_name)
            .map(candidate => candidate.batch_name)
    )].sort();
    
    // Clear existing options except "All Batches"
    batchFilter.innerHTML = '<option value="all">All Batches</option>';
    
    // Add batch options
    uniqueBatches.forEach(batchName => {
        const option = document.createElement('option');
        option.value = batchName;
        option.textContent = batchName;
        batchFilter.appendChild(option);
    });
    
    // Show batch filter only if there are multiple batches
    const filterGroup = batchFilter.closest('.filter-group');
    if (filterGroup) {
        filterGroup.style.display = uniqueBatches.length > 1 ? 'block' : 'none';
    }
}

// Function to view candidate resume content
async function viewCandidateResume(candidateId) {
    const resumeContentDiv = document.getElementById(`resume-content-${candidateId}`);
    const loadingDiv = resumeContentDiv.querySelector('.resume-loading');
    
    // Toggle visibility
    if (resumeContentDiv.style.display === 'none') {
        resumeContentDiv.style.display = 'block';
        loadingDiv.textContent = 'Loading resume...';
        
        try {
            const response = await fetch(`/api/candidates/${candidateId}/resume`);
            const data = await response.json();
            
            if (response.ok) {
                const resumeText = data.original_resume_text;
                if (resumeText) {
                    // Create searchable resume content
                    resumeContentDiv.innerHTML = `
                        <div class="resume-header">
                            <div class="resume-search">
                                <input type="text" id="search-${candidateId}" placeholder="Search within resume..." class="resume-search-input">
                                <button onclick="searchInResume(${candidateId})" class="search-btn">
                                    <i class="fas fa-search"></i>
                                </button>
                                <button onclick="clearResumeSearch(${candidateId})" class="clear-search-btn">
                                    <i class="fas fa-times"></i>
                                </button>
                            </div>
                            <button onclick="hideResumeContent(${candidateId})" class="hide-resume-btn">
                                <i class="fas fa-eye-slash"></i> Hide Resume
                            </button>
                        </div>
                        <div class="resume-text" id="resume-text-${candidateId}">
                            ${formatResumeText(resumeText)}
                        </div>
                    `;
                } else {
                    resumeContentDiv.innerHTML = '<div class="no-resume">No resume content available.</div>';
                }
            } else {
                resumeContentDiv.innerHTML = `<div class="error">Error loading resume: ${data.error}</div>`;
            }
        } catch (error) {
            console.error('Error fetching resume:', error);
            resumeContentDiv.innerHTML = '<div class="error">Failed to load resume content.</div>';
        }
    } else {
        resumeContentDiv.style.display = 'none';
    }
}

// Function to hide resume content
function hideResumeContent(candidateId) {
    const resumeContentDiv = document.getElementById(`resume-content-${candidateId}`);
    resumeContentDiv.style.display = 'none';
}

// Function to format resume text for better readability
function formatResumeText(text) {
    // Basic formatting: preserve line breaks and add some structure
    return text
        .replace(/\n\n+/g, '</p><p>')  // Double line breaks become paragraph breaks
        .replace(/\n/g, '<br>')        // Single line breaks become <br>
        .replace(/^/, '<p>')           // Start with paragraph
        .replace(/$/, '</p>')          // End with paragraph
        .replace(/<p><\/p>/g, '')      // Remove empty paragraphs
        .replace(/([A-Z][A-Z\s]+):/g, '<strong>$1:</strong>')  // Bold section headers
        .replace(/(Email|Phone|LinkedIn|GitHub):\s*([^\<\s]+)/gi, '<strong>$1:</strong> <a href="#" class="contact-link">$2</a>');
}

// Function to search within resume text
function searchInResume(candidateId) {
    const searchInput = document.getElementById(`search-${candidateId}`);
    const resumeTextDiv = document.getElementById(`resume-text-${candidateId}`);
    const searchTerm = searchInput.value.trim().toLowerCase();
    
    if (!searchTerm) {
        showNotification('Please enter a search term', 'warning');
        return;
    }
    
    // Clear previous highlights
    clearResumeSearch(candidateId);
    
    // Get original text content
    const originalText = resumeTextDiv.textContent || resumeTextDiv.innerText;
    
    if (originalText.toLowerCase().includes(searchTerm)) {
        // Highlight search results
        const regex = new RegExp(`(${escapeRegExp(searchTerm)})`, 'gi');
        const highlightedText = formatResumeText(originalText).replace(regex, '<mark>$1</mark>');
        resumeTextDiv.innerHTML = highlightedText;
        
        // Scroll to first match
        const firstMatch = resumeTextDiv.querySelector('mark');
        if (firstMatch) {
            firstMatch.scrollIntoView({ behavior: 'smooth', block: 'center' });
        }
        
        showNotification(`Found "${searchTerm}" in resume`, 'success');
    } else {
        showNotification(`"${searchTerm}" not found in resume`, 'info');
    }
}

// Function to clear resume search highlights
function clearResumeSearch(candidateId) {
    const resumeTextDiv = document.getElementById(`resume-text-${candidateId}`);
    const searchInput = document.getElementById(`search-${candidateId}`);
    
    if (resumeTextDiv) {
        // Remove highlights and restore original formatting
        const textContent = resumeTextDiv.textContent || resumeTextDiv.innerText;
        resumeTextDiv.innerHTML = formatResumeText(textContent);
    }
    
    if (searchInput) {
        searchInput.value = '';
    }
}

// Utility function to escape special regex characters
function escapeRegExp(string) {
    return string.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
}

// Initialize append mode functionality when page loads
document.addEventListener('DOMContentLoaded', function() {
    modifyStartAnalysisForAppend();
});

// Update page title and header based on position type
function updatePageForPosition(positionMetadata) {
    if (!positionMetadata || !positionMetadata.position_type) return;
    
    const positionType = positionMetadata.position_type;
    
    // Update page title
    document.title = `AI Resume Screener - ${positionType}`;
    
    // Update header subtitle
    const headerSubtitle = document.querySelector('.header-content p');
    if (headerSubtitle) {
        headerSubtitle.textContent = `Intelligent candidate analysis for ${positionType} positions`;
    }
}

// ===== ADMIN CONTROLS =====

function toggleAdminSection() {
    const adminSection = document.getElementById('admin-section');
    const showBtn = document.getElementById('show-admin-btn');
    
    if (adminSection.style.display === 'none') {
        adminSection.style.display = 'block';
        showBtn.innerHTML = '<i class="fas fa-cog"></i>';
        showBtn.title = 'Hide Admin Controls';
        loadDatabaseStats();
    } else {
        adminSection.style.display = 'none';
        showBtn.innerHTML = '<i class="fas fa-cog"></i>';
        showBtn.title = 'Show Admin Controls';
    }
}

async function loadDatabaseStats() {
    const statsElement = document.getElementById('db-stats');
    
    try {
        const response = await fetch('/api/admin/database-stats');
        const data = await response.json();
        
        if (data.success) {
            const stats = data.stats;
            statsElement.innerHTML = `
                Projects: ${stats.projects || 0} | 
                Candidates: ${stats.candidates || 0} | 
                Batches: ${stats.batches || 0}
            `;
        } else {
            statsElement.textContent = 'Failed to load stats';
        }
    } catch (error) {
        console.error('Error loading database stats:', error);
        statsElement.textContent = 'Error loading stats';
    }
}

async function clearDatabase() {
    // Show confirmation dialog
    const confirmation = prompt(
        'This will permanently delete ALL analysis data!\n\n' +
        'Type "CLEAR_ALL_DATA" to confirm:'
    );
    
    if (confirmation !== 'CLEAR_ALL_DATA') {
        showNotification('Database clear cancelled', 'info');
        return;
    }
    
    const clearBtn = document.getElementById('clear-database-btn');
    const originalText = clearBtn.innerHTML;
    
    try {
        clearBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Clearing...';
        clearBtn.disabled = true;
        
        const response = await fetch('/api/admin/clear-database', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                confirmation: 'CLEAR_ALL_DATA'
            })
        });
        
        const data = await response.json();
        
        if (data.success) {
            showNotification('Database cleared successfully!', 'success');
            
            // Reset UI state
            analysisResults = [];
            positionMetadata = null;
            
            // Hide results and show upload section
            document.getElementById('results-section').style.display = 'none';
            document.getElementById('upload-section').style.display = 'block';
            document.getElementById('progress-section').style.display = 'none';
            
            // Update page title back to generic
            document.title = 'AI Resume Screener';
            const headerSubtitle = document.querySelector('.header-content p');
            if (headerSubtitle) {
                headerSubtitle.textContent = 'Intelligent candidate analysis for technical positions';
            }
            
            // Reload database stats
            loadDatabaseStats();
            
        } else {
            showNotification(`Failed to clear database: ${data.error}`, 'error');
        }
        
    } catch (error) {
        console.error('Error clearing database:', error);
        showNotification('Error clearing database', 'error');
    } finally {
        clearBtn.innerHTML = originalText;
        clearBtn.disabled = false;
    }
}

// Initialize admin controls on page load
document.addEventListener('DOMContentLoaded', function() {
    // Existing initialization...
    modifyStartAnalysisForAppend();
    
    // Add admin event listeners
    const clearBtn = document.getElementById('clear-database-btn');
    const toggleBtn = document.getElementById('toggle-admin-btn');
    
    if (clearBtn) {
        clearBtn.addEventListener('click', clearDatabase);
    }
    
    if (toggleBtn) {
        toggleBtn.addEventListener('click', toggleAdminSection);
    }
    
    // Add debug event listeners
    const debugTestBtn = document.getElementById('debug-test-btn');
    const debugClearBtn = document.getElementById('debug-clear-btn');
    const debugToggleBtn = document.getElementById('debug-toggle-btn');
    const runDebugTestBtn = document.getElementById('run-debug-test-btn');
    
    if (debugTestBtn) {
        debugTestBtn.addEventListener('click', toggleDebugTestInput);
    }
    
    if (debugClearBtn) {
        debugClearBtn.addEventListener('click', clearDebugDisplay);
    }
    
    if (debugToggleBtn) {
        debugToggleBtn.addEventListener('click', toggleDebugSection);
    }
    
    if (runDebugTestBtn) {
        console.log('🔗 DEBUG: Attaching click listener to run-debug-test-btn');
        runDebugTestBtn.addEventListener('click', function(event) {
            console.log('🖱️ DEBUG: Run debug test button clicked!', event);
            runDebugAnalysis();
        });
    } else {
        console.error('❌ DEBUG: run-debug-test-btn element not found during initialization!');
    }
    
    // Initialize debug tabs
    initializeDebugTabs();
});

// ===== DEBUG SYSTEM FUNCTIONALITY =====

// Debug state management
let debugAnalysisData = null;
let debugActive = false;

function toggleDebugSection() {
    const debugSection = document.getElementById('debug-section');
    const showDebugBtn = document.getElementById('show-debug-btn');
    
    if (debugSection.style.display === 'none' || debugSection.style.display === '') {
        debugSection.style.display = 'block';
        debugActive = true;
        if (showDebugBtn) {
            showDebugBtn.innerHTML = '<i class="fas fa-eye-slash"></i>';
            showDebugBtn.setAttribute('title', 'Hide AI Debug Console');
        }
    } else {
        debugSection.style.display = 'none';
        debugActive = false;
        if (showDebugBtn) {
            showDebugBtn.innerHTML = '<i class="fas fa-bug"></i>';
            showDebugBtn.setAttribute('title', 'Show AI Debug Console');
        }
    }
}

function toggleDebugTestInput() {
    const testInput = document.getElementById('debug-test-input');
    const testBtn = document.getElementById('debug-test-btn');
    
    if (testInput.style.display === 'none' || testInput.style.display === '') {
        testInput.style.display = 'block';
        testBtn.innerHTML = '<i class="fas fa-flask"></i> Hide Test Input';
    } else {
        testInput.style.display = 'none';
        testBtn.innerHTML = '<i class="fas fa-flask"></i> Test Job Analysis';
    }
}

function clearDebugDisplay() {
    // Clear all debug content
    debugAnalysisData = null;
    
    // Reset status
    const debugStatus = document.getElementById('debug-status');
    debugStatus.innerHTML = `
        <div class="status-item">
            <i class="fas fa-info-circle"></i>
            <span>Debug display cleared. Ready for new analysis.</span>
        </div>
    `;
    
    // Hide analysis summary
    const analysisSummary = document.getElementById('analysis-summary');
    analysisSummary.style.display = 'none';
    
    // Reset all tabs to default message
    const tabs = ['position-detection', 'scoring-categories', 'ai-reasoning', 'raw-logs'];
    tabs.forEach(tab => {
        const tabContent = document.getElementById(`${tab}-tab`);
        const container = tabContent.querySelector('div:last-child');
        container.innerHTML = '<div class="debug-message">No analysis data available. Run a debug test first.</div>';
    });
    
    // Hide analysis steps
    const analysisSteps = document.getElementById('analysis-steps');
    analysisSteps.style.display = 'none';
    
    console.log('🧹 Debug display cleared');
}

function initializeDebugTabs() {
    const debugTabs = document.querySelectorAll('.debug-tab');
    const tabContents = document.querySelectorAll('.debug-tab-content');
    
    debugTabs.forEach(tab => {
        tab.addEventListener('click', () => {
            // Remove active class from all tabs and contents
            debugTabs.forEach(t => t.classList.remove('active'));
            tabContents.forEach(content => content.classList.remove('active'));
            
            // Add active class to clicked tab
            tab.classList.add('active');
            
            // Show corresponding content
            const targetTab = tab.getAttribute('data-tab');
            const targetContent = document.getElementById(`${targetTab}-tab`);
            if (targetContent) {
                targetContent.classList.add('active');
            }
        });
    });
}

async function runDebugAnalysis() {
    console.log('🔧 DEBUG: runDebugAnalysis function called');
    
    const textareaElement = document.getElementById('test-job-description');
    if (!textareaElement) {
        console.error('❌ ERROR: test-job-description element not found!');
        alert('Error: Job description input field not found!');
        return;
    }
    
    const jobDescriptionText = textareaElement.value.trim();
    console.log('📝 DEBUG: Job description text:', jobDescriptionText);
    
    if (!jobDescriptionText) {
        alert('Please enter a job description to analyze.');
        return;
    }
    
    const runBtn = document.getElementById('run-debug-test-btn');
    if (!runBtn) {
        console.error('❌ ERROR: run-debug-test-btn element not found!');
        alert('Error: Run button not found!');
        return;
    }
    
    const originalText = runBtn.innerHTML;
    console.log('🔘 DEBUG: Button found, originalText:', originalText);
    
    try {
        // Update UI to show analysis is running
        runBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Analyzing...';
        runBtn.disabled = true;
        console.log('🔄 DEBUG: Button updated to analyzing state');
        
        updateDebugStatus('running', 'Running AI analysis on job description...');
        showAnalysisSteps();
        
        console.log('🚀 Starting debug analysis...');
        console.log('🌐 DEBUG: About to call API with job description:', jobDescriptionText.substring(0, 100) + '...');
        
        // Call the debug API endpoint
        console.log('📡 DEBUG: Making fetch request to /debug/job-analysis');
        const response = await fetch('/debug/job-analysis', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                job_description: jobDescriptionText
            })
        });
        
        console.log('📨 DEBUG: Got response, status:', response.status, 'ok:', response.ok);
        
        if (!response.ok) {
            console.error('❌ DEBUG: Response not ok, attempting to parse error');
            const errorData = await response.json();
            console.error('❌ DEBUG: Error data:', errorData);
            throw new Error(errorData.message || `HTTP ${response.status}: ${response.statusText}`);
        }
        
        console.log('✅ DEBUG: Response OK, parsing JSON...');
        const data = await response.json();
        console.log('📋 DEBUG: Parsed data:', data);
        
        if (data.classification_result && data.debug_analysis) {
            debugAnalysisData = data;
            displayDebugAnalysis(data);
            updateDebugStatus('completed', 'AI analysis completed successfully!');
            console.log('✅ Debug analysis completed:', data);
        } else {
            throw new Error(data.message || 'Analysis failed - missing classification_result or debug_analysis');
        }
        
    } catch (error) {
        console.error('❌ DEBUG: Exception caught in runDebugAnalysis:', error);
        console.error('❌ DEBUG: Error message:', error.message);
        console.error('❌ DEBUG: Error stack:', error.stack);
        updateDebugStatus('error', `Analysis failed: ${error.message}`);
        
        // Show error in AI reasoning tab
        const aiReasoningTab = document.getElementById('ai-reasoning-tab');
        const container = aiReasoningTab.querySelector('.ai-reasoning-display');
        container.innerHTML = `
            <h3><i class="fas fa-exclamation-triangle"></i> Analysis Error</h3>
            <div class="analysis-item">
                <div class="title">Error Details</div>
                <div class="content" style="color: #ff6b6b;">${error.message}</div>
            </div>
        `;
    } finally {
        // Reset button
        runBtn.innerHTML = originalText;
        runBtn.disabled = false;
    }
}

function updateDebugStatus(status, message) {
    const debugStatus = document.getElementById('debug-status');
    const icons = {
        'running': 'fas fa-spinner fa-spin',
        'completed': 'fas fa-check-circle',
        'error': 'fas fa-exclamation-triangle'
    };
    
    const colors = {
        'running': '#3498db',
        'completed': '#10ac84', 
        'error': '#e74c3c'
    };
    
    debugStatus.innerHTML = `
        <div class="status-item" style="border-left-color: ${colors[status]}">
            <i class="${icons[status]}" style="color: ${colors[status]}"></i>
            <span>${message}</span>
        </div>
    `;
}

function showAnalysisSteps() {
    const analysisSteps = document.getElementById('analysis-steps');
    analysisSteps.style.display = 'block';
    
    // Show initial loading steps
    const stepsContainer = document.getElementById('steps-container');
    stepsContainer.innerHTML = `
        <div class="step-item active">
            <div class="step-number">1</div>
            <div class="step-content">
                <div class="step-title">Job Description Analysis</div>
                <div class="step-description">AI is analyzing job requirements and extracting key information...</div>
            </div>
            <div class="step-timing">In progress...</div>
        </div>
        <div class="step-item">
            <div class="step-number">2</div>
            <div class="step-content">
                <div class="step-title">Position Detection</div>
                <div class="step-description">Determining exact position type and experience level...</div>
            </div>
        </div>
        <div class="step-item">
            <div class="step-number">3</div>
            <div class="step-content">
                <div class="step-title">Template Generation</div>
                <div class="step-description">Generating custom scoring categories based on requirements...</div>
            </div>
        </div>
    `;
}

function displayDebugAnalysis(data) {
    console.log('🔥 DEBUG: displayDebugAnalysis called with data:', data);
    
    try {
        const debugData = data.debug_analysis;
        const classificationResult = data.classification_result;
        
        console.log('🔥 DEBUG: Extracted data - debugData:', debugData);
        console.log('🔥 DEBUG: Extracted data - classificationResult:', classificationResult);
        
        if (!debugData) {
            console.error('❌ DEBUG: debugData is missing!');
            alert('DEBUG ERROR: debugData is missing from API response!');
            return;
        }
        
        if (!classificationResult) {
            console.error('❌ DEBUG: classificationResult is missing!');
            alert('DEBUG ERROR: classificationResult is missing from API response!');
            return;
        }
        
        console.log('📊 Displaying debug analysis - data verified');
        
        // Update analysis summary with error handling
        try {
            console.log('🔥 DEBUG: Calling displayAnalysisSummary...');
            displayAnalysisSummary(debugData, classificationResult);
            console.log('✅ DEBUG: displayAnalysisSummary completed');
        } catch (error) {
            console.error('❌ DEBUG: displayAnalysisSummary failed:', error);
            alert('DEBUG ERROR in displayAnalysisSummary: ' + error.message);
        }
        
        // Update position detection tab with error handling
        try {
            console.log('🔥 DEBUG: Calling displayPositionDetection...');
            displayPositionDetection(debugData, classificationResult);
            console.log('✅ DEBUG: displayPositionDetection completed');
        } catch (error) {
            console.error('❌ DEBUG: displayPositionDetection failed:', error);
            alert('DEBUG ERROR in displayPositionDetection: ' + error.message);
        }
        
        // Update scoring categories tab with error handling
        try {
            console.log('🔥 DEBUG: Calling displayScoringCategories...');
            displayScoringCategories(debugData, classificationResult);
            console.log('✅ DEBUG: displayScoringCategories completed');
        } catch (error) {
            console.error('❌ DEBUG: displayScoringCategories failed:', error);
            alert('DEBUG ERROR in displayScoringCategories: ' + error.message);
        }
        
        // Update AI reasoning tab with error handling
        try {
            console.log('🔥 DEBUG: Calling displayAIReasoning...');
            displayAIReasoning(debugData, classificationResult);
            console.log('✅ DEBUG: displayAIReasoning completed');
        } catch (error) {
            console.error('❌ DEBUG: displayAIReasoning failed:', error);
            alert('DEBUG ERROR in displayAIReasoning: ' + error.message);
        }
        
        // Update raw logs tab with error handling
        try {
            console.log('🔥 DEBUG: Calling displayRawLogs...');
            displayRawLogs(debugData);
            console.log('✅ DEBUG: displayRawLogs completed');
        } catch (error) {
            console.error('❌ DEBUG: displayRawLogs failed:', error);
            alert('DEBUG ERROR in displayRawLogs: ' + error.message);
        }
        
        // Update analysis steps with completion with error handling
        try {
            console.log('🔥 DEBUG: Calling updateAnalysisSteps...');
            updateAnalysisSteps(debugData);
            console.log('✅ DEBUG: updateAnalysisSteps completed');
        } catch (error) {
            console.error('❌ DEBUG: updateAnalysisSteps failed:', error);
            alert('DEBUG ERROR in updateAnalysisSteps: ' + error.message);
        }
        
        console.log('🎉 DEBUG: All debug display functions completed successfully!');
        alert('🎉 DEBUG: All debug display functions completed successfully!');
        
    } catch (error) {
        console.error('❌ FATAL DEBUG ERROR in displayDebugAnalysis:', error);
        alert('FATAL DEBUG ERROR in displayDebugAnalysis: ' + error.message);
    }
}

function displayAnalysisSummary(debugData, classificationResult) {
    console.log('🔥 DEBUG: displayAnalysisSummary called');
    
    const analysisSummary = document.getElementById('analysis-summary');
    const summaryGrid = document.getElementById('summary-grid');
    
    console.log('🔥 DEBUG: DOM elements - analysisSummary:', analysisSummary);
    console.log('🔥 DEBUG: DOM elements - summaryGrid:', summaryGrid);
    
    if (!analysisSummary) {
        throw new Error('analysis-summary element not found!');
    }
    
    if (!summaryGrid) {
        throw new Error('summary-grid element not found!');
    }
    
    const dynamicTemplate = classificationResult.dynamic_template || {};
    const scoringCategories = dynamicTemplate.scoring_categories || {};
    
    console.log('🔥 DEBUG: Data - dynamicTemplate:', dynamicTemplate);
    console.log('🔥 DEBUG: Data - scoringCategories:', scoringCategories);
    
    summaryGrid.innerHTML = `
        <div class="summary-item">
            <i class="fas fa-crosshairs icon"></i>
            <div class="label">Position Type</div>
            <div class="value">${classificationResult.position_type || 'Unknown'}</div>
        </div>
        <div class="summary-item">
            <i class="fas fa-percentage icon"></i>
            <div class="label">AI Confidence</div>
            <div class="value">${classificationResult.confidence_score || 'N/A'}%</div>
        </div>
        <div class="summary-item">
            <i class="fas fa-list-alt icon"></i>
            <div class="label">Scoring Categories</div>
            <div class="value">${Object.keys(scoringCategories).length}</div>
        </div>
        <div class="summary-item">
            <i class="fas fa-database icon"></i>
            <div class="label">Template Source</div>
            <div class="value">${classificationResult.template_source === 'database_cache' ? 'Cached' : 'Generated'}</div>
        </div>
        <div class="summary-item">
            <i class="fas fa-industry icon"></i>
            <div class="label">Industry Context</div>
            <div class="value">${classificationResult.industry_context || 'N/A'}</div>
        </div>
        <div class="summary-item">
            <i class="fas fa-layer-group icon"></i>
            <div class="label">Experience Level</div>
            <div class="value">${classificationResult.experience_level || 'N/A'}</div>
        </div>
    `;
    
    analysisSummary.style.display = 'block';
}

function displayPositionDetection(debugData, classificationResult) {
    const positionTab = document.getElementById('position-detection-tab');
    const container = positionTab.querySelector('.position-analysis');
    
    const confidence = classificationResult.confidence_score || 0;
    const technicalSkills = classificationResult.technical_skills || [];
    const keyRequirements = classificationResult.key_requirements || [];
    
    container.innerHTML = `
        <h3><i class="fas fa-crosshairs"></i> Position Detection Analysis</h3>
        
        <div class="analysis-item">
            <div class="title">Detected Position Type</div>
            <div class="content">
                <strong>${classificationResult.position_type || 'Unknown'}</strong>
                <div class="confidence-bar">
                    <div class="confidence-fill" style="width: ${confidence}%"></div>
                </div>
                <div class="confidence-text">${confidence}% confidence</div>
            </div>
        </div>
        
        <div class="analysis-item">
            <div class="title">AI Detection Reasoning</div>
            <div class="content">
                AI analyzed the job description and detected "${classificationResult.position_type || 'Unknown'}" position 
                based on ${technicalSkills.length} technical skills and ${keyRequirements.length} key requirements mentioned. 
                The confidence score reflects how clearly the position type indicators were found in the job description.
            </div>
        </div>
        
        <div class="analysis-item">
            <div class="title">Key Technical Skills Identified</div>
            <div class="content">
                ${technicalSkills.length > 0 ? 
                    technicalSkills.slice(0, 8).map(skill => `<span style="background: rgba(0,210,255,0.2); padding: 0.2rem 0.5rem; border-radius: 4px; margin: 0.2rem; display: inline-block;">${skill}</span>`).join('') :
                    'No specific technical skills extracted'
                }
            </div>
        </div>
        
        <div class="analysis-item">
            <div class="title">Job Requirements Extract</div>
            <div class="content">
                <ul>
                    ${keyRequirements.slice(0, 5).map(req => `<li>${req}</li>`).join('')}
                    ${keyRequirements.length > 5 ? `<li><em>...and ${keyRequirements.length - 5} more requirements</em></li>` : ''}
                </ul>
            </div>
        </div>
    `;
}

function displayScoringCategories(debugData, classificationResult) {
    const scoringTab = document.getElementById('scoring-categories-tab');
    const container = scoringTab.querySelector('.scoring-analysis');
    
    const dynamicTemplate = classificationResult.dynamic_template || {};
    const scoringCategories = dynamicTemplate.scoring_categories || {};
    const templateSource = classificationResult.template_source || 'unknown';
    
    let categoryGrid = '';
    
    if (Object.keys(scoringCategories).length === 0) {
        categoryGrid = '<div class="debug-message">No scoring categories generated.</div>';
    } else {
        const equalWeight = Math.round(100 / Object.keys(scoringCategories).length * 10) / 10;
        
        categoryGrid = `
            <div class="category-grid">
                ${Object.entries(scoringCategories).map(([category, description]) => `
                    <div class="category-item">
                        <div class="category-name">${category.replace(/_/g, ' ')}</div>
                        <div class="category-desc">${description}</div>
                        <div class="weight-display">
                            <span>Weight:</span>
                            <span class="weight-value">${equalWeight}%</span>
                        </div>
                        <div class="category-reasoning">
                            Generated based on job requirements analysis - equal weight distribution applied
                        </div>
                    </div>
                `).join('')}
            </div>
        `;
    }
    
    container.innerHTML = `
        <h3><i class="fas fa-weight-hanging"></i> Scoring Categories Generation</h3>
        
        <div class="analysis-item">
            <div class="title">Template Generation Method</div>
            <div class="content">
                <strong>${templateSource === 'database_cache' ? 'Using Cached Template' : 'AI Generated Template'}</strong>
                <br>
                ${templateSource === 'database_cache' ? 
                    'Found identical job description in database. Using previously generated scoring template for faster processing.' :
                    'Generated custom scoring template by analyzing job requirements with AI. Categories are tailored specifically to this position.'
                }
            </div>
        </div>
        
        <div class="analysis-item">
            <div class="title">Generated Scoring Categories</div>
            <div class="content">
                AI generated <strong>${Object.keys(scoringCategories).length} scoring categories</strong> 
                based on the most important skills and qualifications mentioned in the job description.
                Each category will be used to evaluate candidate resumes with equal weight distribution.
            </div>
        </div>
        
        ${categoryGrid}
    `;
}

function displayAIReasoning(debugData, classificationResult) {
    const reasoningTab = document.getElementById('ai-reasoning-tab');
    const container = reasoningTab.querySelector('.ai-reasoning-display');
    
    const aiReasoning = debugData.ai_reasoning || {};
    const positionDetection = aiReasoning.position_detection || {};
    const scoringReasoning = aiReasoning.scoring_categories_reasoning || {};
    const weightDistribution = aiReasoning.weight_distribution || {};
    
    container.innerHTML = `
        <h3><i class="fas fa-lightbulb"></i> AI Decision Reasoning</h3>
        
        <div class="analysis-item">
            <div class="title">Position Type Decision</div>
            <div class="content">
                <strong>Detected:</strong> ${positionDetection.detected_position || 'Unknown'}<br>
                <strong>Confidence:</strong> ${positionDetection.detection_confidence || 'N/A'}%<br>
                <strong>Reasoning:</strong> ${positionDetection.reasoning || 'No reasoning available'}
            </div>
        </div>
        
        <div class="analysis-item">
            <div class="title">Scoring Categories Logic</div>
            <div class="content">
                <strong>Total Categories:</strong> ${scoringReasoning.total_categories_generated || 0}<br>
                <strong>AI Explanation:</strong> ${scoringReasoning.ai_explanation || 'No explanation available'}
                
                ${scoringReasoning.categories_breakdown && scoringReasoning.categories_breakdown.length > 0 ? `
                    <div style="margin-top: 1rem;">
                        <strong>Category Breakdown:</strong>
                        <ul>
                            ${scoringReasoning.categories_breakdown.slice(0, 3).map(cat => `
                                <li><strong>${cat.category}:</strong> ${cat.reasoning} (${cat.relevance} relevance)</li>
                            `).join('')}
                        </ul>
                    </div>
                ` : ''}
            </div>
        </div>
        
        <div class="analysis-item">
            <div class="title">Weight Distribution Strategy</div>
            <div class="content">
                <strong>Method:</strong> ${weightDistribution.distribution_method || 'Equal distribution'}<br>
                <strong>Total Categories:</strong> ${weightDistribution.total_categories || 0}<br>
                
                ${weightDistribution.weight_breakdown && weightDistribution.weight_breakdown.length > 0 ? `
                    <div style="margin-top: 1rem;">
                        <strong>Weight Reasoning:</strong>
                        <ul>
                            ${weightDistribution.weight_breakdown.slice(0, 3).map(weight => `
                                <li><strong>${weight.category}:</strong> ${weight.weight_percentage}% - ${weight.reasoning}</li>
                            `).join('')}
                        </ul>
                    </div>
                ` : ''}
            </div>
        </div>
        
        <div class="analysis-item">
            <div class="title">Key Requirements Identified</div>
            <div class="content">
                ${aiReasoning.key_requirements_identified && aiReasoning.key_requirements_identified.length > 0 ? `
                    <ul>
                        ${aiReasoning.key_requirements_identified.slice(0, 5).map(req => `<li>${req}</li>`).join('')}
                    </ul>
                ` : 'No specific requirements identified'}
            </div>
        </div>
    `;
}

function displayRawLogs(debugData) {
    const logsTab = document.getElementById('raw-logs-tab');
    const container = logsTab.querySelector('.logs-container');
    
    const debugLogs = debugData.debug_logs || [];
    
    if (debugLogs.length === 0) {
        container.innerHTML = '<div class="debug-message">No debug logs captured during analysis.</div>';
        return;
    }
    
    container.innerHTML = debugLogs.map(log => `
        <div class="log-entry">
            <span class="timestamp">${new Date(log.timestamp * 1000).toLocaleTimeString()}</span>
            <span class="level ${log.level}">${log.level}</span>
            <span class="message">${log.message}</span>
        </div>
    `).join('');
}

function updateAnalysisSteps(debugData) {
    const stepsContainer = document.getElementById('steps-container');
    const analysisSteps = debugData.analysis_steps || [];
    
    // Create steps based on debug data
    let stepsHtml = '';
    
    analysisSteps.forEach((step, index) => {
        const isCompleted = step.status === 'completed';
        const isActive = step.status === 'in_progress';
        
        stepsHtml += `
            <div class="step-item ${isCompleted ? 'completed' : ''} ${isActive ? 'active' : ''}">
                <div class="step-number">${step.step || index + 1}</div>
                <div class="step-content">
                    <div class="step-title">${step.name}</div>
                    <div class="step-description">${step.description}</div>
                </div>
                <div class="step-timing">${isCompleted ? 'Completed' : isActive ? 'In progress' : 'Pending'}</div>
            </div>
        `;
    });
    
    // Add final completion step if analysis is done
    if (analysisSteps.length > 0) {
        stepsHtml += `
            <div class="step-item completed">
                <div class="step-number"><i class="fas fa-check"></i></div>
                <div class="step-content">
                    <div class="step-title">Analysis Complete</div>
                    <div class="step-description">AI analysis completed successfully. Results ready for review.</div>
                </div>
                <div class="step-timing">Completed</div>
            </div>
        `;
    }
    
    stepsContainer.innerHTML = stepsHtml;
}

// ===== DEBUG DATA HANDLERS =====

function handleDebugInit(data) {
    // Show debug section if hidden
    const debugSection = document.getElementById('debug-section');
    if (debugSection && debugSection.style.display === 'none') {
        debugSection.style.display = 'block';
    }
    
    // Clear previous debug data
    clearDebugDisplay();
    
    // Update overview tab with initial info
    updateDebugOverview(data);
}

function handlePositionDetection(data) {
    // Update position detection tab
    const positionAnalysis = document.getElementById('position-analysis');
    if (positionAnalysis) {
        positionAnalysis.innerHTML = `
            <h3><i class="fas fa-crosshairs"></i> Position Detection Analysis</h3>
            <div class="detection-result">
                <div class="detected-position">
                    <strong>Detected Position:</strong> ${data.position_type || 'Unknown'}
                </div>
                <div class="industry-context">
                    <strong>Industry Context:</strong> ${data.industry_context || 'Unknown'}
                </div>
                <div class="experience-level">
                    <strong>Experience Level:</strong> ${data.experience_level || 'Unknown'}
                </div>
                <div class="confidence-score">
                    <strong>Confidence:</strong> ${data.confidence || 0}%
                </div>
                <div class="ai-reasoning">
                    <strong>AI Reasoning:</strong> ${data.reasoning || 'No reasoning provided'}
                </div>
            </div>
            <div class="scoring-categories">
                <h4>Generated Scoring Categories:</h4>
                <ul>
                    ${Object.entries(data.scoring_categories || {}).map(([key, desc]) => 
                        `<li><strong>${key}:</strong> ${desc}</li>`
                    ).join('')}
                </ul>
            </div>
        `;
    }
}

function handleCandidateAnalysis(data) {
    // Update AI reasoning tab with candidate-specific analysis
    const aiReasoning = document.getElementById('ai-reasoning-display');
    if (aiReasoning) {
        const existingAnalyses = aiReasoning.querySelectorAll('.candidate-analysis');
        const candidateHtml = `
            <div class="candidate-analysis" data-filename="${data.filename}">
                <h4><i class="fas fa-user"></i> ${data.candidate_name || data.filename}</h4>
                <div class="analysis-details">
                    <div class="score-info">
                        <strong>Overall Score:</strong> ${data.overall_score || 0}/100
                    </div>
                    <div class="recommendation">
                        <strong>Recommendation:</strong> ${data.recommendation || 'UNKNOWN'}
                    </div>
                    <div class="ai-reasoning">
                        <strong>AI Summary:</strong> ${data.ai_reasoning || 'No reasoning provided'}
                    </div>
                    <div class="detailed-scores">
                        <strong>Detailed Scores:</strong>
                        <ul>
                            ${Object.entries(data.detailed_scores || {}).map(([category, score]) => 
                                `<li>${category}: ${score}/100</li>`
                            ).join('')}
                        </ul>
                    </div>
                    <div class="strengths">
                        <strong>Strengths:</strong>
                        <ul>
                            ${(data.strengths || []).map(strength => `<li>${strength}</li>`).join('')}
                        </ul>
                    </div>
                    <div class="improvements">
                        <strong>Improvement Areas:</strong>
                        <ul>
                            ${(data.improvement_areas || []).map(area => `<li>${area}</li>`).join('')}
                        </ul>
                    </div>
                </div>
            </div>
        `;
        
        if (existingAnalyses.length === 0) {
            aiReasoning.innerHTML = '<h3><i class="fas fa-lightbulb"></i> AI Decision Reasoning</h3>';
        }
        
        aiReasoning.insertAdjacentHTML('beforeend', candidateHtml);
    }
}

function handleDebugSummary(data) {
    // Update raw logs with captured logs
    const logsContainer = document.getElementById('logs-container');
    if (logsContainer && data.captured_logs) {
        logsContainer.innerHTML = data.captured_logs.map(log => `
            <div class="log-entry ${log.level.toLowerCase()}">
                <span class="timestamp">${new Date(log.timestamp * 1000).toLocaleTimeString()}</span>
                <span class="level">${log.level}</span>
                <span class="message">${log.formatted_message}</span>
            </div>
        `).join('');
    }
    
    // Update overview with final summary
    updateDebugOverview({
        total_candidates: data.total_candidates_analyzed,
        analysis_steps: data.analysis_steps_completed,
        ai_decisions: data.ai_decisions_made,
        processing_time: data.processing_time
    });
}

function updateDebugOverview(data) {
    const overview = document.getElementById('debug-overview');
    if (overview) {
        overview.innerHTML = `
            <h3><i class="fas fa-chart-line"></i> Debug Overview</h3>
            <div class="debug-metrics">
                <div class="metric">
                    <span class="metric-label">Position Type:</span>
                    <span class="metric-value">${data.position_type || 'Detecting...'}</span>
                </div>
                <div class="metric">
                    <span class="metric-label">Candidates to Analyze:</span>
                    <span class="metric-value">${data.total_candidates || data.total_candidates_analyzed || 0}</span>
                </div>
                <div class="metric">
                    <span class="metric-label">Analysis Steps:</span>
                    <span class="metric-value">${data.analysis_steps || 0}</span>
                </div>
                <div class="metric">
                    <span class="metric-label">AI Decisions Made:</span>
                    <span class="metric-value">${data.ai_decisions || 0}</span>
                </div>
                <div class="metric">
                    <span class="metric-label">Processing Time:</span>
                    <span class="metric-value">${data.processing_time ? data.processing_time + 's' : 'In progress...'}</span>
                </div>
            </div>
        `;
    }
}

function clearDebugDisplay() {
    // Clear all debug tabs
    const debugTabs = ['debug-overview', 'position-analysis', 'scoring-analysis', 'ai-reasoning-display', 'logs-container'];
    
    debugTabs.forEach(tabId => {
        const tab = document.getElementById(tabId);
        if (tab) {
            if (tabId === 'debug-overview') {
                tab.innerHTML = '<h3><i class="fas fa-chart-line"></i> Debug Overview</h3><div class="debug-message">Initializing debug console...</div>';
            } else if (tabId === 'position-analysis') {
                tab.innerHTML = '<h3><i class="fas fa-crosshairs"></i> Position Detection Analysis</h3><div class="debug-message">Analyzing job description...</div>';
            } else if (tabId === 'scoring-analysis') {
                tab.innerHTML = '<h3><i class="fas fa-weight-hanging"></i> Scoring Categories Generation</h3><div class="debug-message">Generating AI scoring template...</div>';
            } else if (tabId === 'ai-reasoning-display') {
                tab.innerHTML = '<h3><i class="fas fa-lightbulb"></i> AI Decision Reasoning</h3><div class="debug-message">Waiting for candidate analysis...</div>';
            } else if (tabId === 'logs-container') {
                tab.innerHTML = '<div class="debug-message">Capturing AI analysis logs...</div>';
            }
        }
    });
}

// ===== CANDIDATE DETAIL MODAL FUNCTIONALITY =====
let currentCandidateId = null;
let currentCandidateData = null;

// Modal elements for candidate detail
const candidateDetailModal = document.getElementById('detail-modal');
const candidateDetailName = document.getElementById('candidate-detail-name');
const favoriteToggleBtn = document.getElementById('favorite-toggle-btn');
const downloadResumeBtn = document.getElementById('download-resume-btn');
const detailModalClose = document.getElementById('modal-close');
const detailLoading = document.getElementById('detail-loading');

// Initialize candidate detail event listeners
function initializeCandidateDetailListeners() {
    // Close modal handlers
    detailModalClose.addEventListener('click', closeCandidateDetailModal);
    
    candidateDetailModal.addEventListener('click', function(e) {
        if (e.target === candidateDetailModal) {
            closeCandidateDetailModal();
        }
    });
    
    // Escape key to close modal
    document.addEventListener('keydown', function(e) {
        if (e.key === 'Escape' && candidateDetailModal.style.display === 'block') {
            closeCandidateDetailModal();
        }
    });
    
    // Favorite toggle handler
    favoriteToggleBtn.addEventListener('click', toggleCandidateFavorite);
    
    // Resume download handler
    downloadResumeBtn.addEventListener('click', downloadCandidateResume);
}

// Add click handlers to candidate cards
function addCandidateClickHandlers() {
    document.addEventListener('click', function(e) {
        const candidateCard = e.target.closest('.candidate-card');
        if (candidateCard && candidateCard.dataset.candidateId) {
            const candidateId = parseInt(candidateCard.dataset.candidateId);
            openCandidateDetailModal(candidateId);
        }
    });
}

// Open candidate detail modal
function openCandidateDetailModal(candidateId) {
    currentCandidateId = candidateId;
    candidateDetailModal.style.display = 'block';
    document.body.style.overflow = 'hidden'; // Prevent background scrolling
    
    // Show loading state
    detailLoading.style.display = 'block';
    document.getElementById('modal-body').innerHTML = detailLoading.outerHTML;
    
    // Fetch candidate details
    fetchCandidateDetails(candidateId);
}

// Close candidate detail modal
function closeCandidateDetailModal() {
    candidateDetailModal.style.display = 'none';
    document.body.style.overflow = 'auto'; // Restore background scrolling
    currentCandidateId = null;
    currentCandidateData = null;
    
    // Clear modal content
    candidateDetailName.textContent = 'Candidate Details';
    document.getElementById('modal-body').innerHTML = '<div class="loading-spinner" id="detail-loading"><i class="fas fa-spinner fa-spin"></i> Loading candidate details...</div>';
}

// Fetch candidate details from API
async function fetchCandidateDetails(candidateId) {
    try {
        const response = await fetch(`/api/candidates/${candidateId}`);
        
        if (!response.ok) {
            throw new Error(`Failed to fetch candidate details: ${response.status}`);
        }
        
        const data = await response.json();
        
        if (data.success && data.candidate) {
            currentCandidateData = data.candidate;
            renderCandidateDetails(data.candidate);
        } else {
            throw new Error(data.error || 'Failed to load candidate details');
        }
        
    } catch (error) {
        console.error('Error fetching candidate details:', error);
        showCandidateDetailError(error.message);
    }
}

// Render candidate details in modal
function renderCandidateDetails(candidate) {
    // Update modal title
    candidateDetailName.textContent = candidate.candidate_name || 'Unknown Candidate';
    
    // Update favorite button state
    updateFavoriteButtonState(candidate.selected);
    
    // Parse analysis data
    const analysis = candidate.analysis_data || {};
    const skills = candidate.skills_json || [];
    const languages = candidate.languages_json || [];
    const certifications = candidate.certifications_json || [];
    
    // Calculate score color
    const scoreColor = getScoreColor(candidate.overall_score || 0);
    
    // Create detailed content
    const detailContent = `
        <div class="candidate-detail-content">
            <!-- Basic Information Section -->
            <div class="candidate-info-section">
                <div class="candidate-basic-info">
                    <div class="candidate-info-left">
                        <h3 class="candidate-name-title">${candidate.candidate_name || 'Unknown Candidate'}</h3>
                        <div class="candidate-contact">
                            ${candidate.email ? `<div class="contact-item"><i class="fas fa-envelope"></i> ${candidate.email}</div>` : ''}
                            ${candidate.phone ? `<div class="contact-item"><i class="fas fa-phone"></i> ${candidate.phone}</div>` : ''}
                            ${candidate.location ? `<div class="contact-item"><i class="fas fa-map-marker-alt"></i> ${candidate.location}</div>` : ''}
                            ${candidate.years_of_experience ? `<div class="contact-item"><i class="fas fa-calendar"></i> ${candidate.years_of_experience} years experience</div>` : ''}
                        </div>
                        <div class="position-badges">
                            ${candidate.primary_position ? `<span class="position-badge primary">${candidate.primary_position}</span>` : ''}
                            ${candidate.secondary_position ? `<span class="position-badge secondary">${candidate.secondary_position}</span>` : ''}
                        </div>
                    </div>
                    <div class="candidate-score-display">
                        <div class="score-circle" style="background-color: ${scoreColor}">
                            ${candidate.overall_score || 0}
                        </div>
                        <div class="score-label">Overall Score</div>
                    </div>
                </div>
            </div>
            
            <!-- Analysis Sections -->
            <div class="analysis-sections">
                <!-- Skills & Technologies -->
                <div class="analysis-section">
                    <h3><i class="fas fa-code"></i> Skills & Technologies</h3>
                    ${skills.length > 0 ? `
                        <div class="skills-container">
                            ${skills.map(skill => `<span class="skill-tag">${skill}</span>`).join('')}
                        </div>
                    ` : '<p>No specific skills identified</p>'}
                    
                    ${analysis.technologies_found && analysis.technologies_found.length > 0 ? `
                        <h4>Technologies Found:</h4>
                        <div class="technologies-container">
                            ${analysis.technologies_found.map(tech => `<span class="tech-tag">${tech}</span>`).join('')}
                        </div>
                    ` : ''}
                </div>
                
                <!-- Analysis Breakdown -->
                <div class="analysis-section">
                    <h3><i class="fas fa-chart-bar"></i> Score Breakdown</h3>
                    ${analysis.category_scores ? renderScoreBreakdown(analysis.category_scores) : '<p>No score breakdown available</p>'}
                    
                    <!-- Interview Recommendation -->
                    ${analysis.interview_recommendation ? `
                        <div class="interview-recommendation ${getInterviewClass(analysis.interview_recommendation)}">
                            <i class="fas ${getInterviewIcon(analysis.interview_recommendation)}"></i>
                            Interview Recommendation: ${analysis.interview_recommendation}
                        </div>
                    ` : ''}
                </div>
            </div>
            
            <!-- Additional Details -->
            ${analysis.strengths || analysis.weaknesses || analysis.gap_analysis ? `
                <div class="analysis-sections">
                    ${analysis.strengths ? `
                        <div class="analysis-section">
                            <h3><i class="fas fa-thumbs-up"></i> Strengths</h3>
                            <ul>
                                ${Array.isArray(analysis.strengths) ? 
                                    analysis.strengths.map(strength => `<li>${strength}</li>`).join('') :
                                    `<li>${analysis.strengths}</li>`
                                }
                            </ul>
                        </div>
                    ` : ''}
                    
                    ${analysis.weaknesses || analysis.gap_analysis ? `
                        <div class="analysis-section">
                            <h3><i class="fas fa-exclamation-triangle"></i> Areas for Development</h3>
                            <ul>
                                ${analysis.weaknesses ? (Array.isArray(analysis.weaknesses) ? 
                                    analysis.weaknesses.map(weakness => `<li>${weakness}</li>`).join('') :
                                    `<li>${analysis.weaknesses}</li>`
                                ) : ''}
                                ${analysis.gap_analysis ? (Array.isArray(analysis.gap_analysis) ? 
                                    analysis.gap_analysis.map(gap => `<li>${gap}</li>`).join('') :
                                    `<li>${analysis.gap_analysis}</li>`
                                ) : ''}
                            </ul>
                        </div>
                    ` : ''}
                </div>
            ` : ''}
            
            <!-- Languages & Certifications -->
            ${languages.length > 0 || certifications.length > 0 ? `
                <div class="analysis-sections">
                    ${languages.length > 0 ? `
                        <div class="analysis-section">
                            <h3><i class="fas fa-language"></i> Languages</h3>
                            <div class="skills-container">
                                ${languages.map(lang => `<span class="skill-tag">${lang}</span>`).join('')}
                            </div>
                        </div>
                    ` : ''}
                    
                    ${certifications.length > 0 ? `
                        <div class="analysis-section">
                            <h3><i class="fas fa-certificate"></i> Certifications</h3>
                            <div class="skills-container">
                                ${certifications.map(cert => `<span class="skill-tag">${cert}</span>`).join('')}
                            </div>
                        </div>
                    ` : ''}
                </div>
            ` : ''}
        </div>
    `;
    
    // Replace modal body content
    document.getElementById('modal-body').innerHTML = detailContent;
}

// Render score breakdown
function renderScoreBreakdown(categoryScores) {
    if (!categoryScores || typeof categoryScores !== 'object') {
        return '<p>No score breakdown available</p>';
    }
    
    return `
        <div class="score-breakdown">
            ${Object.entries(categoryScores).map(([category, score]) => `
                <div class="score-item">
                    <span class="category-name">${formatCategoryName(category)}</span>
                    <div class="score-bar">
                        <div class="score-fill" style="width: ${score}%; background-color: ${getScoreColor(score)}"></div>
                    </div>
                    <span class="score-value">${score}</span>
                </div>
            `).join('')}
        </div>
    `;
}

// Helper functions for candidate detail rendering
function getScoreColor(score) {
    if (score >= 80) return '#28a745';
    if (score >= 70) return '#17a2b8';
    if (score >= 60) return '#ffc107';
    return '#dc3545';
}

function getInterviewClass(recommendation) {
    const rec = recommendation.toLowerCase();
    if (rec.includes('yes') || rec.includes('hire')) return 'interview-yes';
    if (rec.includes('maybe') || rec.includes('consider')) return 'interview-maybe';
    return 'interview-no';
}

function getInterviewIcon(recommendation) {
    const rec = recommendation.toLowerCase();
    if (rec.includes('yes') || rec.includes('hire')) return 'fa-check-circle';
    if (rec.includes('maybe') || rec.includes('consider')) return 'fa-question-circle';
    return 'fa-times-circle';
}

function formatCategoryName(category) {
    return category.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase());
}

// Show error in candidate detail modal
function showCandidateDetailError(message) {
    const errorContent = `
        <div class="error-message">
            <i class="fas fa-exclamation-triangle"></i>
            <h3>Error Loading Candidate Details</h3>
            <p>${message}</p>
            <button onclick="closeCandidateDetailModal()" class="btn btn-primary">Close</button>
        </div>
    `;
    
    document.getElementById('modal-body').innerHTML = errorContent;
}

// Toggle candidate favorite status
async function toggleCandidateFavorite() {
    if (!currentCandidateId) return;
    
    try {
        const response = await fetch(`/api/candidates/${currentCandidateId}/select`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            }
        });
        
        const data = await response.json();
        
        if (data.success) {
            // Update favorite button state
            updateFavoriteButtonState(data.selected);
            
            // Update current candidate data
            if (currentCandidateData) {
                currentCandidateData.selected = data.selected;
            }
            
            // Show notification
            showNotification(
                data.selected ? 'Added to favorites!' : 'Removed from favorites!',
                data.selected ? 'success' : 'info'
            );
            
            // Update the candidate card in the grid if visible
            updateCandidateCardFavoriteStatus(currentCandidateId, data.selected);
            
        } else {
            throw new Error(data.error || 'Failed to update favorite status');
        }
        
    } catch (error) {
        console.error('Error toggling favorite:', error);
        showNotification('Failed to update favorite status', 'error');
    }
}

// Update favorite button appearance
function updateFavoriteButtonState(isFavorited) {
    if (isFavorited) {
        favoriteToggleBtn.classList.add('favorited');
        favoriteToggleBtn.title = 'Remove from Favorites';
    } else {
        favoriteToggleBtn.classList.remove('favorited');
        favoriteToggleBtn.title = 'Add to Favorites';
    }
}

// Update candidate card favorite status in the grid
function updateCandidateCardFavoriteStatus(candidateId, isFavorited) {
    const candidateCard = document.querySelector(`[data-candidate-id="${candidateId}"]`);
    if (candidateCard) {
        const favoriteIcon = candidateCard.querySelector('.favorite-icon');
        if (favoriteIcon) {
            if (isFavorited) {
                favoriteIcon.classList.add('favorited');
                favoriteIcon.classList.remove('fa-heart-o');
                favoriteIcon.classList.add('fa-heart');
            } else {
                favoriteIcon.classList.remove('favorited');
                favoriteIcon.classList.remove('fa-heart');
                favoriteIcon.classList.add('fa-heart-o');
            }
        }
    }
}

// Download candidate resume
async function downloadCandidateResume() {
    if (!currentCandidateId || !currentCandidateData) return;
    
    try {
        const response = await fetch(`/api/candidates/${currentCandidateId}/resume`);
        
        if (!response.ok) {
            throw new Error(`Failed to download resume: ${response.status}`);
        }
        
        const data = await response.json();
        
        if (data.success && data.resume_text) {
            // Create and download text file with resume content
            const blob = new Blob([data.resume_text], { type: 'text/plain' });
            const url = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = `${data.candidate_name || 'candidate'}_resume.txt`;
            document.body.appendChild(a);
            a.click();
            document.body.removeChild(a);
            window.URL.revokeObjectURL(url);
            
            showNotification('Resume downloaded successfully!', 'success');
            
        } else {
            throw new Error(data.error || 'Resume content not available');
        }
        
    } catch (error) {
        console.error('Error downloading resume:', error);
        showNotification('Failed to download resume', 'error');
    }
}

// Initialize candidate detail functionality when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    initializeCandidateDetailListeners();
    addCandidateClickHandlers();
});