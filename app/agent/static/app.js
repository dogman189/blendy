const API_BASE = '';

let currentProject = null;

// DOM refs
const chatMessages = document.getElementById('chat-messages');
const chatInput = document.getElementById('chat-input');
const sendBtn = document.getElementById('send-btn');
const projectSelect = document.getElementById('project-select');
const newProjectName = document.getElementById('new-project-name');
const createProjectBtn = document.getElementById('create-project-btn');
const dropZone = document.getElementById('drop-zone');
const fileInput = document.getElementById('file-input');
const statusDot = document.getElementById('status-dot');
const statusText = document.getElementById('status-text');
const projectInfo = document.getElementById('project-info');
const mediaCount = document.getElementById('media-count');
const uploadProgress = document.getElementById('upload-progress');

// Check health
async function checkHealth() {
    try {
        const res = await fetch(`${API_BASE}/health`);
        const data = await res.json();
        statusDot.className = 'status-dot online';
        statusText.textContent = data.ollama ? 'Ollama connected' : 'Ollama unavailable';
    } catch {
        statusDot.className = 'status-dot offline';
        statusText.textContent = 'Server offline';
    }
}

// Load projects
async function loadProjects() {
    try {
        const res = await fetch(`${API_BASE}/api/projects`);
        const data = await res.json();
        projectSelect.innerHTML = '<option value="">Select project...</option>';
        data.projects.forEach(p => {
            const opt = document.createElement('option');
            opt.value = p.name;
            opt.textContent = p.name + (p.has_blend ? ' ✅' : '');
            projectSelect.appendChild(opt);
        });
    } catch (e) {
        console.error('Failed to load projects', e);
    }
}

// Add message to chat
function addMessage(role, content, toolCalls) {
    const div = document.createElement('div');
    div.className = `message ${role}`;
    let html = `<div class="msg-content"><p>${content}</p></div>`;
    if (toolCalls && toolCalls.length > 0) {
        html += `<div class="msg-tool-calls">⚡ ${toolCalls.length} operation(s) executed</div>`;
    }
    div.innerHTML = html;
    chatMessages.appendChild(div);
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

// Send chat message
async function sendMessage() {
    const message = chatInput.value.trim();
    if (!message) return;

    addMessage('user', message);
    chatInput.value = '';
    sendBtn.disabled = true;

    try {
        const res = await fetch(`${API_BASE}/api/chat`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                message,
                project: currentProject,
            }),
        });
        const data = await res.json();
        addMessage('assistant', data.response, data.tool_calls);

        if (data.current_project) {
            currentProject = data.current_project;
            projectSelect.value = currentProject;
            updateProjectInfo(currentProject);
        }
    } catch (e) {
        addMessage('system', '⚠️ Failed to reach Blendy server. Is it running?');
    } finally {
        sendBtn.disabled = false;
        chatInput.focus();
    }
}

// Create project
async function createProject() {
    const name = newProjectName.value.trim();
    if (!name) return;

    try {
        const res = await fetch(`${API_BASE}/api/projects`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ name }),
        });
        if (res.ok) {
            newProjectName.value = '';
            await loadProjects();
            projectSelect.value = name;
            currentProject = name;
            updateProjectInfo(name);
            addMessage('system', `📁 Created project "${name}". Ready for editing!`);
        } else {
            const err = await res.json();
            addMessage('system', `⚠️ ${err.detail}`);
        }
    } catch (e) {
        addMessage('system', '⚠️ Failed to create project');
    }
}

// Update project info
async function updateProjectInfo(name) {
    try {
        const res = await fetch(`${API_BASE}/api/projects/${name}`);
        const data = await res.json();
        projectInfo.hidden = false;
        document.getElementById('project-status').textContent =
            data.blend_file ? 'Has .blend file' : 'New project';
    } catch {
        projectInfo.hidden = true;
    }
}

// Upload files
async function uploadFiles(files) {
    if (!currentProject) {
        addMessage('system', '⚠️ Select or create a project first');
        return;
    }
    uploadProgress.hidden = false;
    uploadProgress.textContent = `Uploading ${files.length} file(s)...`;

    for (const file of files) {
        const formData = new FormData();
        formData.append('file', file);

        try {
            const res = await fetch(`${API_BASE}/api/upload/${currentProject}`, {
                method: 'POST',
                body: formData,
            });
            if (res.ok) {
                addMessage('system', `📎 Uploaded "${file.name}" (${(file.size / 1024 / 1024).toFixed(1)} MB)`);
            }
        } catch (e) {
            addMessage('system', `⚠️ Failed to upload "${file.name}"`);
        }
    }

    uploadProgress.hidden = true;
}

// Event listeners
sendBtn.addEventListener('click', sendMessage);
chatInput.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        sendMessage();
    }
});

createProjectBtn.addEventListener('click', createProject);
newProjectName.addEventListener('keydown', (e) => {
    if (e.key === 'Enter') createProject();
});

projectSelect.addEventListener('change', () => {
    currentProject = projectSelect.value;
    if (currentProject) updateProjectInfo(currentProject);
});

dropZone.addEventListener('click', () => fileInput.click());
dropZone.addEventListener('dragover', (e) => { e.preventDefault(); dropZone.style.borderColor = '#e94560'; });
dropZone.addEventListener('dragleave', () => { dropZone.style.borderColor = ''; });
dropZone.addEventListener('drop', (e) => {
    e.preventDefault();
    dropZone.style.borderColor = '';
    uploadFiles(e.dataTransfer.files);
});
fileInput.addEventListener('change', () => {
    uploadFiles(fileInput.files);
    fileInput.value = '';
});

// Init
checkHealth();
loadProjects();
setInterval(checkHealth, 30000);
