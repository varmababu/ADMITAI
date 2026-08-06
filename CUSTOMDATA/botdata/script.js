// Dataset Generator JavaScript
let currentDataset = [];
let isGenerating = false;

// Initialize Lucide icons
document.addEventListener('DOMContentLoaded', function() {
    lucide.createIcons();
    initializeEventListeners();
});

function initializeEventListeners() {
    // Tab switching
    document.getElementById('generate-tab').addEventListener('click', () => switchTab('generate'));
    document.getElementById('preview-tab').addEventListener('click', () => switchTab('preview'));
    
    // Generate dataset button
    document.getElementById('generate-btn').addEventListener('click', generateDataset);
}

function switchTab(tab) {
    // Update tab buttons
    document.querySelectorAll('.tab-button').forEach(btn => btn.classList.remove('active'));
    document.getElementById(`${tab}-tab`).classList.add('active');
    
    // Update content
    document.querySelectorAll('.tab-content').forEach(content => content.classList.add('hidden'));
    document.getElementById(`${tab}-content`).classList.remove('hidden');
}

async function generateDataset() {
    if (isGenerating) return;
    
    isGenerating = true;
    const generateBtn = document.getElementById('generate-btn');
    const progressContainer = document.getElementById('progress-container');
    const progressBar = document.getElementById('progress-bar');
    const progressText = document.getElementById('progress-text');
    
    // Update UI for generating state
    generateBtn.innerHTML = '<div class="spinner inline mr-2"></div>Generating Transformer Dataset...';
    generateBtn.disabled = true;
    progressContainer.classList.remove('hidden');
    
    try {
        // Call Python backend to generate dataset
        const response = await fetch('/api/generate-dataset', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                target_size: 4000,
                languages: ['en', 'hi', 'te'],
                model_target: 'xlm-roberta-base'
            })
        });
        
        if (!response.ok) {
            throw new Error('Failed to generate dataset');
        }
        
        const data = await response.json();
        
        // Simulate progress updates
        let progress = 0;
        const progressInterval = setInterval(() => {
            progress += Math.random() * 10;
            if (progress > 100) progress = 100;
            
            progressBar.style.width = `${progress}%`;
            progressText.textContent = `Generating dataset... ${Math.round(progress)}%`;
            
            if (progress >= 100) {
                clearInterval(progressInterval);
                onDatasetGenerated(data.dataset);
            }
        }, 200);
        
    } catch (error) {
        console.error('Error generating dataset:', error);
        showToast('Generation Failed', 'Error creating transformer dataset. Please try again.', 'error');
        resetGenerateButton();
    }
}

function onDatasetGenerated(dataset) {
    currentDataset = dataset;
    
    // Reset generate button
    resetGenerateButton();
    
    // Hide progress
    document.getElementById('progress-container').classList.add('hidden');
    
    // Update preview tab
    updateDatasetPreview();
    
    // Switch to preview tab
    switchTab('preview');
    
    // Show success toast
    showToast(
        'Transformer-Optimized Dataset Generated!',
        `Created ${dataset.length} preprocessed examples ready for xlm-roberta-base training with intent labels and proper text preprocessing.`,
        'success'
    );
}

function resetGenerateButton() {
    const generateBtn = document.getElementById('generate-btn');
    generateBtn.innerHTML = '<i data-lucide="sparkles" class="h-5 w-5 inline mr-2"></i>Generate 4000+ Transformer-Ready Examples';
    generateBtn.disabled = false;
    isGenerating = false;
    lucide.createIcons();
}

function updateDatasetPreview() {
    if (currentDataset.length === 0) {
        document.getElementById('no-dataset').classList.remove('hidden');
        document.getElementById('dataset-preview').classList.add('hidden');
        return;
    }
    
    document.getElementById('no-dataset').classList.add('hidden');
    document.getElementById('dataset-preview').classList.remove('hidden');
    
    // Update metrics
    const totalExamples = currentDataset.length;
    const avgConfidence = (currentDataset.reduce((sum, item) => sum + (item.confidence_score || 0), 0) / totalExamples).toFixed(3);
    const avgTokens = Math.round(currentDataset.reduce((sum, item) => sum + (item.token_count_estimate || 0), 0) / totalExamples);
    const intentClasses = [...new Set(currentDataset.map(item => item.intent))].length;
    
    document.getElementById('total-examples').textContent = totalExamples;
    document.getElementById('avg-confidence').textContent = avgConfidence;
    document.getElementById('avg-tokens').textContent = avgTokens;
    document.getElementById('intent-classes').textContent = intentClasses;
    
    // Update language counts
    const englishCount = currentDataset.filter(item => item.language === 'en').length;
    const hindiCount = currentDataset.filter(item => item.language === 'hi').length;
    const teluguCount = currentDataset.filter(item => item.language === 'te').length;
    
    document.getElementById('english-count').textContent = `${englishCount} preprocessed examples`;
    document.getElementById('hindi-count').textContent = `${hindiCount} preprocessed examples`;
    document.getElementById('telugu-count').textContent = `${teluguCount} preprocessed examples`;
    
    // Update table
    updateDatasetTable();
}

function updateDatasetTable() {
    const tableBody = document.getElementById('dataset-table-body');
    tableBody.innerHTML = '';
    
    // Show first 25 rows
    const displayData = currentDataset.slice(0, 25);
    
    displayData.forEach((item, index) => {
        const row = document.createElement('tr');
        row.className = 'border-b border-gray-100 hover:bg-gray-50';
        
        const languageFlag = item.language === 'en' ? '🇺🇸' : '🇮🇳';
        const languageName = item.language === 'en' ? 'English' : (item.language === 'hi' ? 'Hindi' : 'Telugu');
        
        row.innerHTML = `
            <td class="p-3">
                <span class="badge badge-outline">${item.intent}</span>
            </td>
            <td class="p-3">
                <div class="flex items-center gap-2">
                    <span>${languageFlag}</span>
                    <span class="text-sm">${languageName}</span>
                </div>
            </td>
            <td class="p-3 max-w-xs">
                <div class="truncate" title="${item.user_input}">${item.user_input}</div>
                <div class="text-xs text-gray-500">${item.input_length} chars</div>
            </td>
            <td class="p-3">
                <span class="badge ${item.confidence_score > 0.85 ? 'badge-success' : 'badge-secondary'}">
                    ${(item.confidence_score * 100).toFixed(1)}%
                </span>
            </td>
            <td class="p-3">
                ${item.training_ready ? '<i data-lucide="check-circle" class="h-4 w-4 text-green-600"></i>' : '<span class="text-xs text-gray-400">Processing</span>'}
            </td>
        `;
        
        tableBody.appendChild(row);
    });
    
    // Re-initialize Lucide icons for the new content
    lucide.createIcons();
}

function downloadLanguageDataset(languageCode, languageName) {
    const languageData = currentDataset.filter(item => item.language === languageCode);
    
    if (languageData.length === 0) {
        showToast('No Data Available', `No ${languageName} dataset found. Please generate a dataset first.`, 'error');
        return;
    }
    
    // Create CSV content
    const headers = [
        'Text', 'Intent_Label', 'Intent', 'Category', 'Language', 
        'Token_Count_Estimate', 'Confidence_Score', 'Training_Ready', 
        'Preprocessing_Applied', 'Data_Version'
    ];
    
    const csvContent = [
        headers.join(','),
        ...languageData.map(item => [
            `"${(item.user_input || '').replace(/"/g, '""')}"`,
            item.intent_label || 0,
            `"${item.intent || ''}"`,
            `"${item.category || ''}"`,
            `"${item.language || ''}"`,
            item.token_count_estimate || 0,
            item.confidence_score || 0,
            item.training_ready || true,
            item.preprocessing_applied || true,
            `"${item.data_version || ''}"`
        ].join(','))
    ].join('\n');
    
    downloadCSV(csvContent, `${languageName.toLowerCase()}_transformer_training_${new Date().toISOString().split('T')[0]}.csv`);
    
    showToast(
        'Training Dataset Downloaded',
        `Downloaded ${languageData.length} ${languageName} examples optimized for xlm-roberta-base training.`,
        'success'
    );
}

function downloadCompleteDataset() {
    if (currentDataset.length === 0) {
        showToast('No Data Available', 'Please generate a dataset first before downloading.', 'error');
        return;
    }
    
    // Create complete training dataset CSV
    const headers = [
        'Text', 'Intent_Label', 'Intent', 'Category', 'Language', 'Language_Name',
        'Token_Count_Estimate', 'Confidence_Score', 'Training_Ready', 
        'Preprocessing_Applied', 'Data_Version', 'Training_Order'
    ];
    
    const csvContent = [
        headers.join(','),
        ...currentDataset.map(item => [
            `"${(item.user_input || '').replace(/"/g, '""')}"`,
            item.intent_label || 0,
            `"${item.intent || ''}"`,
            `"${item.category || ''}"`,
            `"${item.language || ''}"`,
            `"${item.language_name || ''}"`,
            item.token_count_estimate || 0,
            item.confidence_score || 0,
            item.training_ready || true,
            item.preprocessing_applied || true,
            `"${item.data_version || ''}"`,
            item.training_order || 0
        ].join(','))
    ].join('\n');
    
    downloadCSV(csvContent, `multilingual_transformer_training_complete_${new Date().toISOString().split('T')[0]}.csv`);
    
    showToast(
        'Complete Training Dataset Downloaded',
        `Downloaded ${currentDataset.length} multilingual examples ready for transformer model training.`,
        'success'
    );
}

function downloadCSV(content, filename) {
    const blob = new Blob([content], { type: 'text/csv;charset=utf-8;' });
    const link = document.createElement('a');
    const url = URL.createObjectURL(blob);
    link.setAttribute('href', url);
    link.setAttribute('download', filename);
    link.style.visibility = 'hidden';
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
}

function showToast(title, description, type = 'success') {
    const toast = document.getElementById('toast');
    const toastIcon = document.getElementById('toast-icon');
    const toastTitle = document.getElementById('toast-title');
    const toastDescription = document.getElementById('toast-description');
    
    // Set content
    toastTitle.textContent = title;
    toastDescription.textContent = description;
    
    // Set icon and styling based on type
    toast.className = `fixed top-4 right-4 bg-white border rounded-lg shadow-lg p-4 transform translate-x-full transition-transform duration-300 z-50 toast-${type}`;
    
    if (type === 'success') {
        toastIcon.innerHTML = '<i data-lucide="check-circle" class="h-5 w-5 text-green-600"></i>';
    } else if (type === 'error') {
        toastIcon.innerHTML = '<i data-lucide="x-circle" class="h-5 w-5 text-red-600"></i>';
    }
    
    // Show toast
    toast.classList.add('toast-show');
    lucide.createIcons();
    
    // Hide toast after 5 seconds
    setTimeout(() => {
        toast.classList.remove('toast-show');
    }, 5000);
}