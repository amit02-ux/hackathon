document.addEventListener('DOMContentLoaded', () => {
    const addJobBtn = document.getElementById('add-job-btn');
    const jobTitleInput = document.getElementById('job-title-input');
    const jobDescInput = document.getElementById('job-desc-input');
    const jobMsg = document.getElementById('job-msg');
    const activeJobsList = document.getElementById('active-jobs-list');

    // Handle adding jobs
    addJobBtn.addEventListener('click', async () => {
        const title = jobTitleInput.value.trim();
        const description = jobDescInput.value.trim();
        
        if (!title || !description) {
            jobMsg.textContent = "Please enter both title and description.";
            jobMsg.style.color = "var(--error)";
            return;
        }
        
        addJobBtn.disabled = true;
        jobMsg.textContent = "Adding...";
        jobMsg.style.color = "var(--text-dim)";
        
        try {
            const response = await fetch('/api/jobs', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ title, description })
            });
            
            if (response.ok) {
                jobMsg.textContent = "Job added successfully!";
                jobMsg.style.color = "var(--success)";
                jobTitleInput.value = "";
                jobDescInput.value = "";
                fetchActiveJobs();
            } else {
                throw new Error("Failed to add job.");
            }
        } catch (err) {
            jobMsg.textContent = err.message;
            jobMsg.style.color = "var(--error)";
        } finally {
            addJobBtn.disabled = false;
        }
    });

    async function fetchActiveJobs() {
        try {
            const response = await fetch('/api/jobs');
            if (response.ok) {
                const data = await response.json();
                activeJobsList.innerHTML = '';
                if (data.jobs && data.jobs.length > 0) {
                    data.jobs.forEach(job => {
                        const li = document.createElement('li');
                        li.textContent = job.title;
                        li.title = job.description; // show desc on hover
                        activeJobsList.appendChild(li);
                    });
                } else {
                    activeJobsList.innerHTML = '<li style="border:none;background:transparent;color:gray;">No custom jobs defined yet.</li>';
                }
            }
        } catch (e) {
            console.error(e);
        }
    }

    fetchActiveJobs();
});
