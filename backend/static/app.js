document.addEventListener('DOMContentLoaded', () => {
    const dropZone = document.getElementById('drop-zone');
    const fileInput = document.getElementById('file-input');
    const fileName = document.getElementById('file-name');
    const screenBtn = document.getElementById('screen-btn');
    const loader = document.getElementById('loader');
    const resultContainer = document.getElementById('result-container');
    const rolesList = document.getElementById('roles-list');
    
    let selectedFile = null;

    // Handle drag and drop
    dropZone.addEventListener('dragover', (e) => {
        e.preventDefault();
        dropZone.classList.add('dragover');
    });

    dropZone.addEventListener('dragleave', () => {
        dropZone.classList.remove('dragover');
    });

    dropZone.addEventListener('drop', (e) => {
        e.preventDefault();
        dropZone.classList.remove('dragover');
        if (e.dataTransfer.files.length > 0) {
            handleFile(e.dataTransfer.files[0]);
        }
    });

    dropZone.addEventListener('click', () => {
        fileInput.click();
    });

    fileInput.addEventListener('change', () => {
        if (fileInput.files.length > 0) {
            handleFile(fileInput.files[0]);
        }
    });

    function handleFile(file) {
        if (file.type !== 'application/pdf') {
            alert('Please upload a PDF file.');
            return;
        }
        selectedFile = file;
        fileName.textContent = `Selected: ${file.name}`;
    }

    // Handle screening
    screenBtn.addEventListener('click', async () => {
        if (!selectedFile) {
            alert('Please upload a resume PDF.');
            return;
        }

        // Show loader
        loader.classList.remove('hidden');
        resultContainer.classList.add('hidden');

        const formData = new FormData();
        formData.append('file', selectedFile);

        try {
            const response = await fetch('/api/screen', {
                method: 'POST',
                body: formData
            });

            if (!response.ok) {
                const errorData = await response.json();
                throw new Error(errorData.detail || 'Failed to screen resume');
            }

            const data = await response.json();
            displayResults(data.results);
        } catch (error) {
            alert(`Error: ${error.message}`);
        } finally {
            loader.classList.add('hidden');
        }
    });

    function displayResults(results) {
        // Clear previous results
        rolesList.innerHTML = '';

        results.forEach((result, index) => {
            const isTopMatch = index === 0;
            const scoreClass = result.score >= 80 ? '' : (result.score >= 50 ? 'medium' : 'low');
            
            const card = document.createElement('div');
            card.className = `role-card ${isTopMatch ? 'top-match' : ''}`;
            
            let topMatchHtml = isTopMatch ? `<div class="top-match-badge">⭐ Top Match</div>` : '';
            
            let matchingHtml = result.matching_skills.map(skill => `<li>${skill}</li>`).join('');
            let missingHtml = result.missing_skills.map(skill => `<li>${skill}</li>`).join('');
            
            let redFlagsHtml = '';
            if (result.red_flags && result.red_flags.length > 0) {
                redFlagsHtml = `
                <div class="red-flags-section">
                    <h4>⚠️ Potential Concerns (Red Flags)</h4>
                    <ul>${result.red_flags.map(flag => `<li>${flag}</li>`).join('')}</ul>
                </div>`;
            }

            let structuredDataHtml = '';
            if (result.structured_data) {
                const certs = result.structured_data.certifications || [];
                structuredDataHtml = `
                <div class="structured-data-section">
                    <h4>📊 Extracted Profile</h4>
                    <p><strong>Experience:</strong> ${result.structured_data.experience_years || 'Unknown'} years</p>
                    <p><strong>Education:</strong> ${result.structured_data.education || 'Unknown'}</p>
                    <p><strong>Certifications:</strong> ${certs.length > 0 ? certs.join(', ') : 'None extracted'}</p>
                </div>`;
            }

            card.innerHTML = `
                ${topMatchHtml}
                <div class="role-header">
                    <h3>${result.role}</h3>
                    <div class="role-score ${scoreClass}">${result.score}%</div>
                </div>
                <div class="justification">
                    <p>${result.justification}</p>
                </div>
                
                ${redFlagsHtml}
                ${structuredDataHtml}

                <div class="skills-grid">
                    <div class="skills-list matching-skills">
                        <h4>✅ Matching Skills</h4>
                        <ul>${matchingHtml || '<li>None</li>'}</ul>
                    </div>
                    <div class="skills-list missing-skills">
                        <h4>❌ Missing Skills</h4>
                        <ul>${missingHtml || '<li>None</li>'}</ul>
                    </div>
                </div>

                <div class="feedback-section">
                    <h4>Human Feedback Loop</h4>
                    <p class="feedback-desc">Help the AI agent learn. Provide feedback on this evaluation.</p>
                    <div class="feedback-form">
                        <input type="text" id="feedback-input-${index}" placeholder="e.g. Score is too high, require AWS experience...">
                        <button class="feedback-btn" onclick="submitFeedback('${result.role}', ${index})">Submit</button>
                    </div>
                    <p id="feedback-msg-${index}" class="feedback-msg"></p>
                </div>
            `;
            
            rolesList.appendChild(card);
        });

        // Show results
        resultContainer.classList.remove('hidden');
        resultContainer.scrollIntoView({ behavior: 'smooth' });
    }
});

// Expose global function for feedback button onclick
window.submitFeedback = async function(role, index) {
    const input = document.getElementById(`feedback-input-${index}`);
    const msg = document.getElementById(`feedback-msg-${index}`);
    const comments = input.value.trim();

    if (!comments) {
        msg.textContent = "Please enter some feedback first.";
        msg.style.color = "var(--error)";
        return;
    }

    try {
        const response = await fetch('/api/feedback', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ role: role, comments: comments })
        });

        if (response.ok) {
            msg.textContent = "Feedback saved! The AI will learn from this.";
            msg.style.color = "var(--success)";
            input.value = "";
        } else {
            msg.textContent = "Failed to save feedback.";
            msg.style.color = "var(--error)";
        }
    } catch (error) {
        msg.textContent = "Error saving feedback.";
        msg.style.color = "var(--error)";
    }
};
