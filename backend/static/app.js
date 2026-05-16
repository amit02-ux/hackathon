document.addEventListener('DOMContentLoaded', () => {
    const dropZone  = document.getElementById('drop-zone');
    const fileInput = document.getElementById('file-input');
    const fileName  = document.getElementById('file-name');
    const screenBtn = document.getElementById('screen-btn');
    const loader    = document.getElementById('loader');

    // ── JD Management ─────────────────────────────────────────────────────────
    const jdToggleBtn = document.getElementById('jd-toggle-btn');
    const jdFormWrap  = document.getElementById('jd-form-wrap');
    const jdCancelBtn = document.getElementById('jd-cancel-btn');
    const jdSaveBtn   = document.getElementById('jd-save-btn');
    const jdTitleInp  = document.getElementById('jd-title');
    const jdDescInp   = document.getElementById('jd-desc');
    const jdList      = document.getElementById('jd-list');
    const jdCountEl   = document.getElementById('jd-count');

    jdToggleBtn.addEventListener('click', () => {
        jdFormWrap.classList.toggle('hidden');
        jdToggleBtn.textContent = jdFormWrap.classList.contains('hidden') ? '+ Add New JD' : '✕ Close';
    });
    jdCancelBtn.addEventListener('click', () => {
        jdFormWrap.classList.add('hidden');
        jdToggleBtn.textContent = '+ Add New JD';
        jdTitleInp.value = ''; jdDescInp.value = '';
    });

    jdSaveBtn.addEventListener('click', async () => {
        const title = jdTitleInp.value.trim();
        const desc  = jdDescInp.value.trim();
        if (!title || !desc) { alert('Please fill in both the job title and description.'); return; }
        jdSaveBtn.disabled = true; jdSaveBtn.textContent = 'Saving…';
        try {
            const res = await fetch('/api/jobs', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ title, description: desc })
            });
            if (!res.ok) throw new Error((await res.json()).detail);
            jdTitleInp.value = ''; jdDescInp.value = '';
            jdFormWrap.classList.add('hidden');
            jdToggleBtn.textContent = '+ Add New JD';
            showToast(`✅ "${title}" JD added — resumes will now be matched against it`, 'success');
            fetchJobs();
        } catch (e) { alert(`Error: ${e.message}`); }
        finally { jdSaveBtn.disabled = false; jdSaveBtn.textContent = '💾 Save Job Description'; }
    });

    async function fetchJobs() {
        try {
            const res = await fetch('/api/jobs');
            if (!res.ok) return;
            const { jobs } = await res.json();
            renderJDs(jobs);
        } catch(e) { console.error(e); }
    }

    function renderJDs(jobs) {
        jdCountEl.textContent = `${jobs.length} role${jobs.length !== 1 ? 's' : ''}`;
        if (!jobs.length) {
            jdList.innerHTML = '<div class="jd-empty">No job descriptions found.</div>';
            return;
        }
        jdList.innerHTML = jobs.map(j => {
            const isCustom = j.source === 'custom';
            const iconClass = isCustom ? 'jd-icon-custom' : 'jd-icon-pre';
            const icon      = isCustom ? '🟢' : '🔷';
            const srcClass  = isCustom ? 'jd-source-custom' : 'jd-source-pre';
            const srcLabel  = isCustom ? 'Custom' : 'Predefined';
            const deleteBtn = isCustom
                ? `<button class="jd-delete-btn" data-id="${j.id}">🗑 Remove</button>`
                : '';
            const preview = (j.description || '').slice(0, 120) + '…';
            return `
                <div class="jd-item">
                    <div class="jd-item-icon ${iconClass}">${icon}</div>
                    <div class="jd-item-body">
                        <div class="jd-item-title">${j.title}</div>
                        <div class="jd-item-desc">${preview}</div>
                    </div>
                    <span class="jd-item-source ${srcClass}">${srcLabel}</span>
                    ${deleteBtn}
                </div>`;
        }).join('');

        // Bind delete buttons
        jdList.querySelectorAll('.jd-delete-btn').forEach(btn => {
            btn.addEventListener('click', async () => {
                if (!confirm('Remove this job description?')) return;
                const id = btn.dataset.id;
                const res = await fetch(`/api/jobs/${id}`, { method: 'DELETE' });
                if (res.ok) { showToast('JD removed', 'success'); fetchJobs(); }
                else alert('Could not delete — only custom JDs can be removed.');
            });
        });
    }

    fetchJobs();

    let selectedFile = null;

    // ── Drag & Drop ────────────────────────────────────────────────────────────
    dropZone.addEventListener('dragover', e => { e.preventDefault(); dropZone.classList.add('dragover'); });
    dropZone.addEventListener('dragleave', () => dropZone.classList.remove('dragover'));
    dropZone.addEventListener('drop', e => {
        e.preventDefault();
        dropZone.classList.remove('dragover');
        if (e.dataTransfer.files.length > 0) handleFile(e.dataTransfer.files[0]);
    });
    dropZone.addEventListener('click', () => fileInput.click());
    fileInput.addEventListener('change', () => {
        if (fileInput.files.length > 0) handleFile(fileInput.files[0]);
    });

    function handleFile(file) {
        if (file.type !== 'application/pdf') { alert('Please upload a PDF file.'); return; }
        selectedFile = file;
        fileName.textContent = `✅  ${file.name}  (${(file.size / 1024).toFixed(1)} KB)`;
    }

    // ── Screen Button ──────────────────────────────────────────────────────────
    screenBtn.addEventListener('click', async () => {
        if (!selectedFile) { alert('Please upload a resume PDF first.'); return; }

        loader.classList.remove('hidden');
        screenBtn.disabled = true;
        screenBtn.innerHTML = '<span class="btn-icon-wrap">⏳</span> Analyzing…';

        const formData = new FormData();
        formData.append('file', selectedFile);

        try {
            const response = await fetch('/api/screen', { method: 'POST', body: formData });
            if (!response.ok) {
                const err = await response.json();
                throw new Error(err.detail || 'Screening failed');
            }
            const data = await response.json();
            const top = data.results && data.results[0];
            if (top) {
                if (top.score >= 80) {
                    const emailNote = top.email_sent ? ' · ✉ Email sent to candidate!' : '';
                    showToast(`✅ Score: ${top.score}% · ${top.role} — CV Shortlisting${emailNote}`, 'success');
                } else if (top.score >= 60) {
                    showToast(`📁 Score: ${top.score}% · ${top.role} — CV is Saved`, 'success');
                } else {
                    showToast(`❌ Best score: ${top.score}% (below 60%) — CV Rejected`, 'error');
                }
            }
            fetchCandidates();
        } catch (err) {
            alert(`Error: ${err.message}`);
        } finally {
            loader.classList.add('hidden');
            screenBtn.disabled = false;
            screenBtn.innerHTML = '<span class="btn-icon-wrap">⚡</span> Analyze &amp; Match Resume';
        }
    });

    // ── Toast ──────────────────────────────────────────────────────────────────
    function showToast(msg, type = 'success') {
        const old = document.getElementById('toast-msg');
        if (old) old.remove();
        const t = document.createElement('div');
        t.id = 'toast-msg';
        t.className = `toast toast-${type}`;
        t.textContent = msg;
        document.body.appendChild(t);
        setTimeout(() => t.classList.add('toast-show'), 10);
        setTimeout(() => { t.classList.remove('toast-show'); setTimeout(() => t.remove(), 400); }, 4500);
    }

    // ── Fetch & Render Candidates ─────────────────────────────────────────────
    async function fetchCandidates() {
        try {
            const res = await fetch('/api/candidates');
            if (res.ok) renderCandidates((await res.json()).candidates);
        } catch (e) { console.error(e); }
    }

    function scoreClass(s) {
        if (s >= 80) return 'score-g';
        if (s >= 60) return 'score-y';
        return 'score-r';
    }
    function rowClass(s) {
        if (s >= 80) return 'row-green';
        if (s >= 60) return 'row-yellow';
        return '';
    }
    function statusChip(s) {
        if (s >= 80) return `<span class="status-chip status-g">✅ CV Shortlisting</span>`;
        if (s >= 60) return `<span class="status-chip status-y">📁 CV is Saved</span>`;
        return `<span class="status-chip status-r">❌ Reject</span>`;
    }
    function skillTags(skills) {
        if (!skills || skills.length === 0) return '<span class="no-skill">—</span>';
        const visible = skills.slice(0, 4).map(s => `<span class="skill-chip">${s}</span>`).join('');
        const more = skills.length > 4 ? `<span class="skill-chip more-chip">+${skills.length - 4}</span>` : '';
        return `<div class="skills-wrap">${visible}${more}</div>`;
    }

    function renderCandidates(candidates) {
        const tbody  = document.getElementById('candidates-tbody');
        const empty  = document.getElementById('empty-state');
        const badge  = document.getElementById('candidate-count');

        tbody.innerHTML = '';

        badge.textContent = `${candidates ? candidates.length : 0} candidate${candidates && candidates.length !== 1 ? 's' : ''}`;

        if (!candidates || candidates.length === 0) {
            empty.style.display = 'block';
            return;
        }
        empty.style.display = 'none';

        candidates.forEach((c, i) => {
            const s      = c.score || 0;
            const skills = c.skills || [];
            const subject = encodeURIComponent(`Shortlisted: ${c.role} Position`);
            const body    = encodeURIComponent(`Hi ${c.candidate_name},\n\nCongratulations! You have been shortlisted for the ${c.role} position.\n\nOur team will be in touch soon.\n\nBest regards,\nHiring Team`);
            const mailto  = `mailto:${c.email}?subject=${subject}&body=${body}`;

            const tr = document.createElement('tr');
            tr.className = rowClass(s);
            tr.innerHTML = `
                <td><div class="rank-num">${i + 1}</div></td>
                <td>
                    <div class="cand-name">${c.candidate_name || '—'}</div>
                    <div class="cand-file">${c.filename || ''}</div>
                </td>
                <td><span class="email-val">${c.email || '—'}</span></td>
                <td><span class="college-val">${c.college || '—'}</span></td>
                <td><span class="exp-val">${c.experience_years || '—'}</span></td>
                <td>${skillTags(skills)}</td>
                <td><span class="role-tag">${c.role || '—'}</span></td>
                <td style="text-align:center"><span class="score-pill ${scoreClass(s)}">${s}%</span></td>
                <td>${statusChip(s)}</td>
                <td>
                    ${c.email && c.email !== 'Unknown'
                        ? `<a href="${mailto}" class="contact-btn">✉ Contact</a>`
                        : '<span class="no-email-txt">No email</span>'}
                    ${c.email_sent ? '<span class="email-sent-badge">✉ Notified</span>' : ''}
                </td>`;
            tbody.appendChild(tr);
        });
    }

    fetchCandidates();
});
