document.addEventListener('DOMContentLoaded', () => {
  // Function to update the date and time in IST dynamically
  const updateDateTime = () => {
    try {
      const dateTimeElement = document.getElementById('current-date-time');
      if (!dateTimeElement) {
        console.error('Date-time element not found. Ensure the ID "current-date-time" exists in the HTML.');
        return;
      }

      // Initialize to current time: 12:47 AM IST, August 16, 2025, and update dynamically
      let now = new Date('2025-08-16T00:47:00+05:30');
      now.setSeconds(now.getSeconds() + (Date.now() - new Date('2025-08-16T00:47:00+05:30').getTime()) / 1000);

      const options = {
        weekday: 'long',
        year: 'numeric',
        month: 'long',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit',
        second: '2-digit',
        hour12: true,
        timeZone: 'Asia/Kolkata'
      };
      const formattedDateTime = now.toLocaleString('en-US', options);
      dateTimeElement.textContent = formattedDateTime;

      console.log('Date-time updated:', formattedDateTime);
    } catch (error) {
      console.error('Error updating date-time:', error);
    }
  };

  // Initial call and set interval for dynamic updates
  updateDateTime();
  const intervalId = setInterval(updateDateTime, 1000);
  console.log('Date-time interval started with ID:', intervalId);

  // State to store form data
  let personalInfo = {
    fullName: '',
    email: '',
    phone: '',
    course: '',
    hallTicket: ''
  };
  let uploadedDocs = [];
  let resendCooldown = 30;
  let resendTimer = null;
  let currentPhone = '';

  const expectedDocumentTypes = [
    'SSC_10th_Grade_Certificate',
    'Intermediate_12th_Grade_Certificate',
    'Rank_Card_Marksheet',
    'Transfer_Certificate',
    'Caste_Certificate',
    'Income_Certificate',
    'EAMCET_Hall_Ticket',
    'Aadhar_Card'
  ];

  // Header Navigation
  document.querySelectorAll('.nav-link').forEach(link => {
    link.addEventListener('click', (e) => {
      if (link.textContent.trim() === 'Admin Panel') {
        return;
      }
      if (link.textContent.trim() === 'MyBuddy') {
        window.location.href = 'http://127.0.0.1:5000';
        console.log('Navigating to MyBuddy: http://127.0.0.1:5000');
        return;
      }
      e.preventDefault();
      console.log(`Clicked: ${link.dataset.nav}`);
    });
  });

  // Section Navigation
  const sections = document.querySelectorAll('.section');
  const nextButtons = document.querySelectorAll('.button.next');
  const prevButtons = document.querySelectorAll('.button.previous');

  const showSection = (sectionId) => {
    sections.forEach(section => {
      section.classList.remove('active');
      if (section.id === sectionId) {
        section.classList.add('active');
      }
    });
  };

  // Authentication Section
  const authSection = document.getElementById('section-auth');
  const phoneInput = document.getElementById('auth-phone');
  const hallTicketInput = document.getElementById('auth-hall-ticket');
  const sendOTPButton = authSection.querySelector('.spark-button');
  const loadingSpinner = authSection.querySelector('.loading-spinner');
  const otpGroup = authSection.querySelector('.otp-group');
  const otpInput = document.getElementById('auth-otp');
  const verifyOTPButton = authSection.querySelector('.button.verify-otp');
  const resendOTPButton = authSection.querySelector('.button.resend-otp');
  const resendTimerCount = document.getElementById('resend-timer-count');

  const startResendTimer = () => {
    resendOTPButton.disabled = true;
    resendTimerCount.textContent = resendCooldown;
    resendTimer = setInterval(() => {
      resendCooldown--;
      resendTimerCount.textContent = resendCooldown;
      if (resendCooldown <= 0) {
        clearInterval(resendTimer);
        resendOTPButton.disabled = false;
        resendTimerCount.textContent = '0';
        resendCooldown = 30;
      }
    }, 1000);
  };

  const sendOTP = async () => {
    const phone = phoneInput.value.trim();
    const hallTicket = hallTicketInput.value.trim();

    const phoneRegex = /^\+\d{10,15}$/;
    const hallTicketRegex = /^[A-Z0-9]{8,12}$/;

    if (!phoneRegex.test(phone)) {
      alert('Please enter a valid phone number in international format (e.g., +91xxxxxxxxxx).');
      phoneInput.style.borderColor = '#ef4444';
      return false;
    }

    if (!hallTicketRegex.test(hallTicket)) {
      alert('Please enter a valid EAMCET hall ticket number (8-12 alphanumeric characters).');
      hallTicketInput.style.borderColor = '#ef4444';
      return false;
    }

    phoneInput.style.borderColor = '#d1d5db';
    hallTicketInput.style.borderColor = '#d1d5db';

    currentPhone = phone;
    personalInfo.phone = phone;
    personalInfo.hallTicket = hallTicket;

    sendOTPButton.disabled = true;
    loadingSpinner.style.display = 'inline';

    try {
      const response = await fetch('/send-otp', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({ phone, hallTicket })
      });
      const data = await response.json();

      sendOTPButton.disabled = false;
      loadingSpinner.style.display = 'none';

      if (data.success) {
        alert(data.message);
        otpGroup.style.display = 'block';
        authSection.querySelector('.auth-buttons').style.display = 'flex';
        sendOTPButton.disabled = true;
        startResendTimer();
        return true;
      } else {
        alert(data.message);
        sendOTPButton.disabled = false;
        return false;
      }
    } catch (error) {
      sendOTPButton.disabled = false;
      loadingSpinner.style.display = 'none';
      alert('Error sending OTP. Please check the console for details and try again.');
      console.error('Send OTP error:', error);
      return false;
    }
  };

  sendOTPButton.addEventListener('click', async () => {
    await sendOTP();
  });

  resendOTPButton.addEventListener('click', async () => {
    if (await sendOTP()) {
      otpInput.value = '';
      otpInput.style.borderColor = '#d1d5db';
      alert('Resend OTP successful. A new OTP has been sent successfully!');
    }
  });

  verifyOTPButton.addEventListener('click', async () => {
    const enteredOTP = otpInput.value.trim();
    if (enteredOTP.length !== 6 || !/^\d{6}$/.test(enteredOTP)) {
      alert('Please enter a valid 6-digit OTP code.');
      otpInput.style.borderColor = '#ef4444';
      return;
    }

    try {
      const response = await fetch('/verify-otp', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({ phone: currentPhone, otp: enteredOTP })
      });
      const data = await response.json();

      console.log('Verify OTP response:', data); // Debug log

      if (response.ok && data.success) {
        alert(data.message);
        clearInterval(resendTimer);
        otpGroup.style.display = 'none'; // Hide OTP group after success
        showSection('section1'); // Proceed to next section
      } else {
        alert(data.message || 'OTP verification failed. Please try again.');
        otpInput.style.borderColor = '#ef4444';
      }
    } catch (error) {
      alert('Error verifying OTP. Please check the console for details and try again.');
      console.error('Verify OTP error:', error);
      otpInput.style.borderColor = '#ef4444';
    }
  });

  phoneInput.addEventListener('input', () => {
    phoneInput.style.borderColor = phoneInput.value ? '#d1d5db' : '#ef4444';
  });

  hallTicketInput.addEventListener('input', () => {
    hallTicketInput.style.borderColor = hallTicketInput.value ? '#d1d5db' : '#ef4444';
  });

  otpInput.addEventListener('input', () => {
    otpInput.style.borderColor = otpInput.value ? '#d1d5db' : '#ef4444';
  });

  // Personal Information Section
  const personalInfoSection = document.getElementById('section1');
  const fullNameInput = document.getElementById('full-name');
  const emailInput = document.getElementById('email');
  const courseSelect = document.getElementById('course');
  const nextButtonSection1 = personalInfoSection.querySelector('.button.next');

  nextButtonSection1.addEventListener('click', (e) => {
    let allValid = true;
    if (!fullNameInput.value) {
      allValid = false;
      fullNameInput.style.borderColor = '#ef4444';
    } else {
      fullNameInput.style.borderColor = '#d1d5db';
    }
    if (!emailInput.value) {
      allValid = false;
      emailInput.style.borderColor = '#ef4444';
    } else {
      emailInput.style.borderColor = '#d1d5db';
    }
    if (!courseSelect.value) {
      allValid = false;
      courseSelect.style.borderColor = '#ef4444';
    } else {
      courseSelect.style.borderColor = '#d1d5db';
    }

    if (allValid) {
      personalInfo.fullName = fullNameInput.value;
      personalInfo.email = emailInput.value;
      personalInfo.course = courseSelect.options[courseSelect.selectedIndex].text;
      showSection(nextButtonSection1.dataset.next);
    } else {
      alert('Please fill in all required fields.');
    }
  });

  [fullNameInput, emailInput, courseSelect].forEach(input => {
    input.addEventListener('input', () => {
      input.style.borderColor = input.value ? '#d1d5db' : '#ef4444';
    });
  });

  // Document Upload Logic (Section 2)
  const documentCards = document.getElementById('document-cards');
  const progressFill = document.getElementById('progress-fill');
  const progressText = document.getElementById('progress-text');
  let documentStatus = {};

  expectedDocumentTypes.forEach(docType => {
    const card = document.createElement('div');
    card.className = 'bg-gray-700 p-4 rounded-lg shadow-md mb-4 document-upload';
    card.setAttribute('data-document-type', docType);
    card.innerHTML = `
      <h3 class="text-md font-semibold mb-2">${docType.replace(/_/g, ' ')}</h3>
      <div class="upload-area">
        <p class="text-gray-400 mb-2">Drag and drop or click to upload</p>
        <input type="file" class="hidden file-input" accept=".pdf,.jpg,.jpeg,.png" data-doctype="${docType}">
        <div class="upload-placeholder flex flex-col items-center justify-center h-24 border-2 border-dashed border-gray-600 rounded-lg cursor-pointer">
          <span class="text-gray-500">Upload ${docType.replace(/_/g, ' ')}</span>
        </div>
        <div class="upload-preview hidden mt-2">
          <div class="preview-container"></div>
          <p>File: <span class="file-name text-gray-300"></span></p>
          <p>Size: <span class="file-size text-gray-300"></span></p>
          <p>Type: <span class="file-type text-gray-300"></span></p>
          <div class="status-indicator status-pending">Pending Upload</div>
          <div class="document-actions">
            <button class="confirm bg-green-500 text-white p-2 rounded-lg hidden">Confirm</button>
            <button class="replace-button hidden">Replace Document</button>
          </div>
        </div>
      </div>
    `;
    documentCards.appendChild(card);
    documentStatus[docType] = { 
      validated: false, 
      confirmed: false, 
      file: null,
      isReplacing: false
    };
  });

  const updateProgress = () => {
    const totalDocs = expectedDocumentTypes.length;
    const confirmedDocs = uploadedDocs.length;
    const progress = (confirmedDocs / totalDocs) * 100;
    progressFill.style.width = `${progress}%`;
    progressText.textContent = `Progress: ${Math.round(progress)}%`;
    document.querySelector('#section2 .button.next').disabled = confirmedDocs < totalDocs;
    console.log(`Progress updated: ${Math.round(progress)}% (${confirmedDocs}/${totalDocs} documents)`);
  };

  const validateDocument = async (docType, file) => {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('doc_type', docType);

    try {
      const response = await fetch('/upload', {
        method: 'POST',
        body: formData
      });
      const result = await response.json();

      if (result.success) {
        return { success: true, message: result.message };
      } else {
        return { success: false, message: result.message };
      }
    } catch (error) {
      return { 
        success: false, 
        message: `Error validating document: ${error.message}` 
      };
    }
  };

  const resetDocumentCard = (card, docType) => {
    const uploadPlaceholder = card.querySelector('.upload-placeholder');
    const uploadPreview = card.querySelector('.upload-preview');
    const fileInput = card.querySelector('.file-input');
    
    uploadPlaceholder.style.display = 'flex';
    uploadPreview.style.display = 'none';
    fileInput.value = '';
    
    // Reset document status
    documentStatus[docType] = { 
      validated: false, 
      confirmed: false, 
      file: null,
      isReplacing: false
    };
    
    // Remove from uploadedDocs if it was confirmed
    uploadedDocs = uploadedDocs.filter(doc => doc.type !== docType);
    updateProgress();
  };

  document.querySelectorAll('.document-upload').forEach(card => {
    const fileInput = card.querySelector('.file-input');
    const uploadPlaceholder = card.querySelector('.upload-placeholder');
    const uploadPreview = card.querySelector('.upload-preview');
    const previewContainer = card.querySelector('.preview-container');
    const fileName = card.querySelector('.file-name');
    const fileSize = card.querySelector('.file-size');
    const fileType = card.querySelector('.file-type');
    const statusElement = card.querySelector('.status-indicator');
    const confirmButton = card.querySelector('.confirm');
    const replaceButton = card.querySelector('.replace-button');
    const docType = card.getAttribute('data-document-type');

    uploadPlaceholder.addEventListener('click', () => fileInput.click());

    fileInput.addEventListener('change', async (e) => {
      const file = e.target.files[0];
      if (file) {
        fileName.textContent = file.name;
        fileSize.textContent = (file.size / 1024).toFixed(2) + ' KB';
        fileType.textContent = file.type;
        uploadPlaceholder.style.display = 'none';
        uploadPreview.style.display = 'block';
        previewContainer.innerHTML = file.type.startsWith('image/') 
          ? `<img src="${URL.createObjectURL(file)}" alt="Preview" style="max-width: 100%; max-height: 200px; border-radius: 8px;">`
          : '<p>Preview not available for this format.</p>';

        statusElement.textContent = 'Validating...';
        statusElement.className = 'status-indicator status-validating';
        
        // Hide both buttons initially while validating
        confirmButton.style.display = 'none';
        replaceButton.style.display = 'none';
        
        const validation = await validateDocument(docType, file);
        documentStatus[docType].validated = validation.success;
        documentStatus[docType].file = file;

        if (validation.success) {
          statusElement.textContent = 'Validation Successful!';
          statusElement.className = 'status-indicator status-success';
          confirmButton.style.display = 'inline-block';
          // Don't show replace button when validation is successful
          replaceButton.style.display = 'none';
        } else {
          statusElement.textContent = 'Validation Failed';
          statusElement.className = 'status-indicator status-error';
          confirmButton.style.display = 'none';
          // Show replace button only when validation fails
          replaceButton.style.display = 'inline-block';
          
          // Show validation error in pop-up alert instead of in upload section
          alert(validation.message);
        }
      }
    });

    confirmButton.addEventListener('click', () => {
      const file = fileInput.files[0];
      if (file && documentStatus[docType].validated) {
        // If replacing, remove the old document first
        if (documentStatus[docType].isReplacing) {
          uploadedDocs = uploadedDocs.filter(doc => doc.type !== docType);
        }
        
        uploadedDocs.push({ type: docType, file });
        documentStatus[docType].confirmed = true;
        documentStatus[docType].isReplacing = false;
        confirmButton.style.display = 'none';
        // Hide replace button after document is confirmed
        replaceButton.style.display = 'none';
        statusElement.textContent = 'Document Confirmed';
        statusElement.className = 'status-indicator status-success';
        updateProgress();
        console.log(`Confirmed document: ${docType}, File: ${file.name}`);
      }
    });

    replaceButton.addEventListener('click', () => {
      if (confirm(`Are you sure you want to replace the ${docType.replace(/_/g, ' ')} document?`)) {
        documentStatus[docType].isReplacing = true;
        resetDocumentCard(card, docType);
        console.log(`Replacing document: ${docType}`);
      }
    });
  });

  // Navigation Buttons
  nextButtons.forEach(button => {
    button.addEventListener('click', (e) => {
      e.preventDefault();
      showSection(button.dataset.next);
      console.log(`Navigated to section: ${button.dataset.next}`);
    });
  });

  prevButtons.forEach(button => {
    button.addEventListener('click', (e) => {
      e.preventDefault();
      showSection(button.dataset.prev);
      console.log(`Navigated to section: ${button.dataset.prev}`);
    });
  });

  // Review & Submit Section
  const applicationForm = document.getElementById('application-form');
  const summaryName = document.getElementById('summary-name');
  const summaryCourse = document.getElementById('summary-course');
  const documentsSummary = document.getElementById('documents-summary');

  const showReviewSection = () => {
    summaryName.textContent = personalInfo.fullName || 'N/A';
    summaryCourse.textContent = personalInfo.course || 'N/A';

    documentsSummary.innerHTML = '';
    uploadedDocs.forEach(doc => {
      const summaryItem = document.createElement('div');
      summaryItem.className = 'summary-item';
      summaryItem.innerHTML = `
        <span style="font-weight: 600; color: #1f2937;">${doc.type.replace(/_/g, ' ')}:</span>
        <span style="color: #4b5563;">${doc.file.name}</span>
      `;
      documentsSummary.appendChild(summaryItem);
    });

    console.log('Review section updated:', {
      fullName: personalInfo.fullName,
      course: personalInfo.course,
      uploadedDocs: uploadedDocs.map(doc => ({ type: doc.type, fileName: doc.file.name }))
    });
  };

  document.querySelector('#section2 .button.next').addEventListener('click', () => {
    showReviewSection();
  });

  applicationForm.addEventListener('submit', async (e) => {
    e.preventDefault();

    if (!document.getElementById('confirmation-checkbox').checked) {
      alert('Please confirm that all information is accurate and documents are authentic.');
      console.log('Submission blocked: Terms not checked');
      return;
    }

    const uploadedDocTypes = uploadedDocs.map(doc => doc.type);
    const missingDocs = expectedDocumentTypes.filter(docType => !uploadedDocTypes.includes(docType));
    if (missingDocs.length > 0) {
      alert(`Cannot submit. Missing documents: ${missingDocs.join(', ')}`);
      console.log('Submission blocked: Missing documents:', missingDocs);
      return;
    }

    const formData = new FormData();
    formData.append('fullName', personalInfo.fullName);
    formData.append('email', personalInfo.email);
    formData.append('phone', personalInfo.phone);
    formData.append('course', personalInfo.course);
    formData.append('hallTicket', personalInfo.hallTicket);

    console.log('FormData contents before submission:');
    for (let [key, value] of formData.entries()) {
      console.log(`${key}: ${value.name || value}`);
    }

    uploadedDocs.forEach(doc => {
      const docKey = doc.type;
      formData.append(docKey, doc.file);
    });

    try {
      const response = await fetch('/submit-application', {
        method: 'POST',
        body: formData
      });
      const data = await response.json();

      console.log('Submission response:', data);

      if (data.success) {
        alert(`Application submitted successfully! Status: ${data.message}. Your student ID is: ${data.student_id}`);
        window.location.reload();
      } else {
        alert(data.message);
      }
    } catch (error) {
      alert('Error submitting application. Please try again.');
      console.error('Submit error:', error);
    }
  });
});