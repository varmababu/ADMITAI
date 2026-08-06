
// Application state
let currentState = {
    selectedBoard: 'SSC',
    selectedDocumentType: 'class_10_ssc_cbse_icse',
    isGenerating: false,
    progress: 0,
    generatedCount: 0,
    totalToGenerate: 0,
    completedDocuments: new Set()
};

// Document types configuration
const documentTypes = [
    {
        id: 'class_10_ssc_cbse_icse',
        name: 'X Class (SSC/CBSE/ICSE)',
        description: 'Class 10 certificates for all boards',
        targetCount: 2000,
        boards: ['SSC', 'CBSE', 'ICSE'],
        icon: 'graduation-cap'
    },
    {
        id: 'standard_inter_icse',
        name: 'XII Standard (Inter/ICSE/ICSE)',
        description: 'Class 12 certificates',
        targetCount: 2000,
        icon: 'graduation-cap'
    },
    {
        id: 'degree_diploma',
        name: 'OD Degree/Diploma',
        description: 'University degree and diploma certificates',
        targetCount: 2000,
        icon: 'award'
    },
    {
        id: 'pc_marks_memo',
        name: 'P.C. Marks Memo',
        description: 'Provisional certificate marks memorandum',
        targetCount: 2000,
        icon: 'file-text'
    },
    {
        id: 'study_certificate',
        name: 'Study Certificate',
        description: 'Study certificates from IV Class to XII Class',
        targetCount: 2000,
        icon: 'file-text'
    },
    {
        id: 'transfer_certificate',
        name: 'Transfer Certificate (TC)',
        description: 'School transfer certificates',
        targetCount: 2000,
        icon: 'file-text'
    },
    {
        id: 'entrance_rank_card',
        name: 'Entrance Rank Card',
        description: 'EAMCET/GATE/PGCET/ICET/ECET rank cards',
        targetCount: 2000,
        icon: 'credit-card'
    },
    {
        id: 'entrance_hall_ticket',
        name: 'Entrance Hall Ticket',
        description: 'EAMCET/GATE/PGCET/ICET/ECET hall tickets',
        targetCount: 2000,
        icon: 'credit-card'
    },
    {
        id: 'other_certificates',
        name: 'Other Certificates',
        description: 'Caste Certificate/Income Certificate/Aadhar Xerox',
        targetCount: 2000,
        icon: 'file-text'
    }
];

// Board types configuration
const boardTypes = [
    {
        type: 'SSC',
        name: 'Secondary School Certificate',
        description: 'State board certificates',
        color: 'bg-purple-500',
        icon: 'school'
    },
    {
        type: 'CBSE',
        name: 'Central Board of Secondary Education',
        description: 'National level board certificates',
        color: 'bg-blue-500',
        icon: 'graduation-cap'
    },
    {
        type: 'ICSE',
        name: 'Indian Certificate of Secondary Education',
        description: 'Council for Indian School Certificate',
        color: 'bg-green-500',
        icon: 'book-open'
    }
];

// Certificate data generator
const certificateGenerator = {
    firstNames: [
        'Aarav', 'Vivaan', 'Aditya', 'Vihaan', 'Arjun', 'Sai', 'Reyansh', 'Ayaan', 'Krishna', 'Ishaan',
        'Aadhya', 'Ananya', 'Diya', 'Sara', 'Kavya', 'Ira', 'Tara', 'Saanvi', 'Kiara', 'Myra',
        'Raj', 'Amit', 'Sunil', 'Ravi', 'Deepak', 'Manoj', 'Sandeep', 'Vikash', 'Ashish', 'Rohit',
        'Priya', 'Pooja', 'Neha', 'Sunita', 'Meera', 'Kavita', 'Sita', 'Geeta', 'Rita', 'Nita'
    ],
    
    lastNames: [
        'Sharma', 'Verma', 'Gupta', 'Kumar', 'Singh', 'Agarwal', 'Jain', 'Mehta', 'Shah', 'Patel',
        'Reddy', 'Nair', 'Pillai', 'Menon', 'Rao', 'Krishnan', 'Iyer', 'Subramanian', 'Raman', 'Devi'
    ],
    
    schoolNames: {
        CBSE: ['Kendriya Vidyalaya No. 1', 'DAV Public School', 'Delhi Public School', 'Ryan International School'],
        ICSE: ['La Martiniere School', 'Bishop Cotton School', 'St. Xavier\'s School', 'Cathedral School'],
        SSC: ['Government High School', 'Zilla Parishad School', 'Municipal School', 'State Board School']
    },
    
    subjects: {
        CBSE: [
            { name: 'English', maxMarks: 100 },
            { name: 'Hindi', maxMarks: 100 },
            { name: 'Mathematics', maxMarks: 100 },
            { name: 'Science', maxMarks: 100 },
            { name: 'Social Science', maxMarks: 100 }
        ],
        ICSE: [
            { name: 'English Language', maxMarks: 100 },
            { name: 'English Literature', maxMarks: 100 },
            { name: 'Mathematics', maxMarks: 100 },
            { name: 'Physics', maxMarks: 100 },
            { name: 'Chemistry', maxMarks: 100 },
            { name: 'Biology', maxMarks: 100 }
        ],
        SSC: [
            { name: 'First Language', maxMarks: 100 },
            { name: 'Second Language', maxMarks: 100 },
            { name: 'Mathematics', maxMarks: 100 },
            { name: 'General Science', maxMarks: 100 },
            { name: 'Social Studies', maxMarks: 100 }
        ]
    },
    
    getRandomElement(array) {
        return array[Math.floor(Math.random() * array.length)];
    },
    
    generateRandomMarks(maxMarks) {
        const percentage = 60 + Math.random() * 35; // 60-95%
        return Math.round((percentage / 100) * maxMarks);
    },
    
    calculateGrade(percentage) {
        if (percentage >= 91) return 'A1';
        if (percentage >= 81) return 'A2';
        if (percentage >= 71) return 'B1';
        if (percentage >= 61) return 'B2';
        if (percentage >= 51) return 'C1';
        if (percentage >= 41) return 'C2';
        if (percentage >= 33) return 'D';
        return 'E';
    },
    
    generateCertificateData(board, documentType) {
        const firstName = this.getRandomElement(this.firstNames);
        const lastName = this.getRandomElement(this.lastNames);
        const studentName = `${firstName} ${lastName}`;
        
        const schoolName = this.getRandomElement(this.schoolNames[board]);
        const yearOfPassing = (2020 + Math.floor(Math.random() * 4)).toString();
        
        const boardSubjects = this.subjects[board];
        const generatedSubjects = boardSubjects.map(subject => {
            const marksObtained = this.generateRandomMarks(subject.maxMarks);
            const percentage = (marksObtained / subject.maxMarks) * 100;
            
            return {
                name: subject.name,
                marksObtained,
                maxMarks: subject.maxMarks,
                grade: this.calculateGrade(percentage)
            };
        });
        
        const totalMaxMarks = generatedSubjects.reduce((sum, subject) => sum + subject.maxMarks, 0);
        const totalMarks = generatedSubjects.reduce((sum, subject) => sum + subject.marksObtained, 0);
        const percentage = Math.round((totalMarks / totalMaxMarks) * 100);
        
        return {
            studentName,
            rollNumber: this.generateRollNumber(board),
            registrationNumber: this.generateRegistrationNumber(board),
            schoolName,
            yearOfPassing,
            subjects: generatedSubjects,
            totalMarks,
            percentage,
            grade: this.calculateGrade(percentage),
            board,
            certificateNumber: `${board}${Math.floor(Math.random() * 999999).toString().padStart(6, '0')}`,
            issueDate: new Date(2024, Math.floor(Math.random() * 12), Math.floor(Math.random() * 28) + 1).toLocaleDateString('en-IN'),
            documentType
        };
    },
    
    generateRollNumber(board) {
        const year = new Date().getFullYear();
        const random = Math.floor(Math.random() * 999999);
        
        switch (board) {
            case 'CBSE': return `${year}${random.toString().padStart(6, '0')}`;
            case 'ICSE': return `IC${year}${random.toString().padStart(5, '0')}`;
            case 'SSC': return `${random.toString().padStart(10, '0')}`;
            default: return random.toString();
        }
    },
    
    generateRegistrationNumber(board) {
        const random = Math.floor(Math.random() * 9999999);
        
        switch (board) {
            case 'CBSE': return `CBSE${random.toString().padStart(7, '0')}`;
            case 'ICSE': return `ICSE${random.toString().padStart(7, '0')}`;
            case 'SSC': return `PC/21/30475/0253700/${random.toString().padStart(1, '0')}`;
            default: return random.toString();
        }
    }
};

// Canvas drawing functions
function drawCertificateToCanvas(canvas, data) {
    const ctx = canvas.getContext('2d');
    
    // Clear canvas
    ctx.fillStyle = '#ffffff';
    ctx.fillRect(0, 0, canvas.width, canvas.height);

    const colors = {
        CBSE: { primary: '#1e40af', secondary: '#3b82f6', border: '#2563eb' },
        ICSE: { primary: '#059669', secondary: '#10b981', border: '#059669' },
        SSC: { primary: '#0891b2', secondary: '#06b6d4', border: '#0891b2' }
    };

    const boardColors = colors[data.board];

    // Draw borders
    ctx.strokeStyle = boardColors.border;
    ctx.lineWidth = 8;
    ctx.strokeRect(10, 10, canvas.width - 20, canvas.height - 20);
    
    ctx.lineWidth = 2;
    ctx.strokeRect(20, 20, canvas.width - 40, canvas.height - 40);

    // Header
    ctx.fillStyle = boardColors.primary;
    ctx.font = 'bold 22px Arial';
    ctx.textAlign = 'center';
    
    const documentHeaders = {
        'class_10_ssc_cbse_icse': 'Board of Secondary Education',
        'standard_inter_icse': 'Board of Intermediate Education',
        'degree_diploma': 'University Examination Board',
        'pc_marks_memo': 'Provisional Certificate',
        'study_certificate': 'Study Certificate',
        'transfer_certificate': 'Transfer Certificate',
        'entrance_rank_card': 'Entrance Examination Board',
        'entrance_hall_ticket': 'Entrance Hall Ticket',
        'other_certificates': 'Government Certificate'
    };
    
    ctx.fillText(documentHeaders[data.documentType] || 'Educational Certificate', canvas.width / 2, 60);
    
    ctx.font = '14px Arial';
    ctx.fillText('STATE BOARD, INDIA', canvas.width / 2, 80);

    // Certificate title
    ctx.fillStyle = '#d73527';
    ctx.font = 'bold 18px Arial';
    
    const certificateTitles = {
        'class_10_ssc_cbse_icse': 'SECONDARY SCHOOL CERTIFICATE',
        'standard_inter_icse': 'INTERMEDIATE CERTIFICATE',
        'degree_diploma': 'DEGREE/DIPLOMA CERTIFICATE',
        'pc_marks_memo': 'PROVISIONAL CERTIFICATE',
        'study_certificate': 'STUDY CERTIFICATE',
        'transfer_certificate': 'TRANSFER CERTIFICATE',
        'entrance_rank_card': 'RANK CARD',
        'entrance_hall_ticket': 'HALL TICKET',
        'other_certificates': 'OFFICIAL CERTIFICATE'
    };
    
    ctx.fillText(certificateTitles[data.documentType] || 'CERTIFICATE', canvas.width / 2, 110);

    // Student details
    ctx.fillStyle = '#000000';
    ctx.font = '12px Arial';
    ctx.textAlign = 'left';
    let y = 170;

    const details = [
        `CERTIFIED THAT        : ${data.studentName.toUpperCase()}`,
        `ROLL NO.              : ${data.rollNumber}`,
        `SCHOOL                : ${data.schoolName.toUpperCase()}`,
        `YEAR OF PASSING       : ${data.yearOfPassing}`,
        `PERCENTAGE            : ${data.percentage}%`,
        `GRADE                 : ${data.grade}`
    ];

    details.forEach(detail => {
        ctx.fillText(detail, 50, y);
        y += 25;
    });

    // Subjects table
    y += 20;
    ctx.fillStyle = boardColors.secondary;
    ctx.fillRect(50, y, canvas.width - 100, 25);
    
    ctx.fillStyle = '#ffffff';
    ctx.font = 'bold 11px Arial';
    ctx.textAlign = 'center';
    ctx.fillText('SUBJECT', 150, y + 17);
    ctx.fillText('MARKS', 350, y + 17);
    ctx.fillText('GRADE', 450, y + 17);

    // Subjects data
    y += 25;
    ctx.fillStyle = '#000000';
    ctx.font = '10px Arial';
    ctx.textAlign = 'left';
    
    data.subjects.forEach(subject => {
        y += 18;
        ctx.fillText(subject.name.toUpperCase(), 60, y);
        ctx.fillText(`${subject.marksObtained}/${subject.maxMarks}`, 320, y);
        ctx.fillText(subject.grade || 'A1', 440, y);
    });

    // Footer
    ctx.font = '10px Arial';
    ctx.fillText('Head of Institution/PRINCIPAL', 60, canvas.height - 60);
    ctx.fillText('SECRETARY', canvas.width - 150, canvas.height - 60);
    ctx.fillText(`Date of Issue: ${data.issueDate}`, 60, canvas.height - 40);
}

// UI initialization
function initializeUI() {
    // Initialize Lucide icons
    lucide.createIcons();
    
    // Populate document types
    const documentTypesContainer = document.getElementById('document-types');
    documentTypes.forEach(docType => {
        const button = document.createElement('button');
        button.className = `w-full p-4 rounded-lg border-2 cursor-pointer transition-all text-left ${
            currentState.selectedDocumentType === docType.id ? 'selected-card' : 'border-gray-200 hover:border-gray-300'
        }`;
        button.onclick = () => selectDocumentType(docType.id);
        
        button.innerHTML = `
            <div class="flex items-start gap-3">
                <i data-lucide="${docType.icon}" class="w-5 h-5 mt-1"></i>
                <div class="flex-1">
                    <div class="font-medium text-sm">${docType.name}</div>
                    <div class="text-xs text-gray-500 mt-1">${docType.description}</div>
                    <div class="flex items-center gap-2 mt-2">
                        <span class="bg-gray-100 text-gray-800 text-xs px-2 py-1 rounded">
                            ${docType.targetCount} copies
                        </span>
                        ${docType.boards ? docType.boards.map(board => 
                            `<span class="border border-gray-300 text-gray-600 text-xs px-2 py-1 rounded">${board}</span>`
                        ).join('') : ''}
                    </div>
                </div>
            </div>
        `;
        
        documentTypesContainer.appendChild(button);
    });
    
    // Populate board types
    const boardTypesContainer = document.getElementById('board-types');
    boardTypes.forEach(board => {
        const div = document.createElement('div');
        div.className = `p-4 rounded-lg border-2 cursor-pointer transition-all ${
            currentState.selectedBoard === board.type ? 'selected-card' : 'border-gray-200 hover:border-gray-300'
        }`;
        div.onclick = () => selectBoard(board.type);
        
        div.innerHTML = `
            <div class="flex items-center gap-3">
                <div class="p-2 rounded-full ${board.color} text-white">
                    <i data-lucide="${board.icon}" class="w-4 h-4"></i>
                </div>
                <div class="flex-1">
                    <div class="flex items-center gap-2">
                        <h3 class="font-semibold">${board.type}</h3>
                        ${currentState.selectedBoard === board.type ? 
                            '<span class="bg-blue-100 text-blue-800 text-xs px-2 py-1 rounded">Selected</span>' : ''}
                    </div>
                    <p class="text-sm text-gray-600">${board.description}</p>
                </div>
            </div>
        `;
        
        boardTypesContainer.appendChild(div);
    });
    
    // Add event listeners
    document.getElementById('download-single').onclick = downloadSingle;
    document.getElementById('download-custom').onclick = downloadCustom;
    document.getElementById('download-complete').onclick = downloadComplete;
    
    // Initialize canvas
    updatePreview();
    lucide.createIcons();
}

// Selection functions
function selectDocumentType(type) {
    currentState.selectedDocumentType = type;
    document.getElementById('preview-document-type').textContent = type.replace(/_/g, ' ');
    updatePreview();
    initializeUI(); // Refresh UI to show selection
}

function selectBoard(board) {
    currentState.selectedBoard = board;
    document.getElementById('preview-board').textContent = board;
    updatePreview();
    initializeUI(); // Refresh UI to show selection
}

// Preview update
function updatePreview() {
    const canvas = document.getElementById('certificate-canvas');
    const data = certificateGenerator.generateCertificateData(currentState.selectedBoard, currentState.selectedDocumentType);
    drawCertificateToCanvas(canvas, data);
}

// Download functions
function downloadSingle() {
    const canvas = document.getElementById('certificate-canvas');
    const link = document.createElement('a');
    link.download = `${currentState.selectedDocumentType}_${currentState.selectedBoard}_sample.png`;
    link.href = canvas.toDataURL('image/png');
    link.click();
}

async function downloadCustom() {
    const count = parseInt(document.getElementById('custom-count').value);
    if (!count || count < 1) {
        alert('Please enter a valid count');
        return;
    }
    
    await generateAndDownload(count, `custom_${count}`);
}

async function downloadComplete() {
    await generateAndDownload(2000, 'complete_dataset');
}

async function generateAndDownload(count, type) {
    currentState.isGenerating = true;
    currentState.totalToGenerate = count;
    currentState.generatedCount = 0;
    
    // Show progress
    const progressDiv = document.getElementById('generation-progress');
    progressDiv.classList.remove('hidden');
    
    // Create canvas for generation
    const canvas = document.createElement('canvas');
    canvas.width = 800;
    canvas.height = 600;
    
    const updateProgress = () => {
        const progress = (currentState.generatedCount / currentState.totalToGenerate) * 100;
        document.getElementById('current-progress').style.width = `${progress}%`;
        document.getElementById('current-count').textContent = currentState.generatedCount;
        document.getElementById('total-count').textContent = currentState.totalToGenerate;
        document.getElementById('generation-status').textContent = 
            `Generating ${currentState.selectedDocumentType} documents...`;
    };
    
    // Generate and download files
    for (let i = 0; i < count; i++) {
        const data = certificateGenerator.generateCertificateData(currentState.selectedBoard, currentState.selectedDocumentType);
        drawCertificateToCanvas(canvas, data);
        
        const link = document.createElement('a');
        const docTypePrefix = currentState.selectedDocumentType.replace(/_/g, '-');
        link.download = `${docTypePrefix}_${currentState.selectedBoard}_${i + 1}.png`;
        link.href = canvas.toDataURL('image/png');
        link.click();
        
        currentState.generatedCount++;
        updateProgress();
        
        // Small delay to prevent browser freeze
        if (i % 10 === 0) {
            await new Promise(resolve => setTimeout(resolve, 50));
        }
    }
    
    // Mark as completed
    currentState.completedDocuments.add(currentState.selectedDocumentType);
    updateOverallProgress();
    
    // Hide progress after completion
    setTimeout(() => {
        progressDiv.classList.add('hidden');
        currentState.isGenerating = false;
    }, 1000);
    
    alert(`Generation complete! Downloaded ${count} documents.`);
}

function updateOverallProgress() {
    const totalTypes = documentTypes.length;
    const completedCount = currentState.completedDocuments.size;
    const overallProgress = (completedCount / totalTypes) * 100;
    
    document.getElementById('overall-progress').style.width = `${overallProgress}%`;
    document.getElementById('overall-count').textContent = completedCount * 2000;
    document.getElementById('completed-types').textContent = completedCount;
    
    if (completedCount === totalTypes) {
        document.getElementById('overall-completion').classList.remove('hidden');
    }
}

// Initialize when page loads
document.addEventListener('DOMContentLoaded', initializeUI);

// Auto-refresh preview every 5 seconds
setInterval(updatePreview, 5000);