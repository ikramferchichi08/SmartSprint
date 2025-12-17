// Sprint Planning JavaScript

class SprintPlanning {
    constructor() {
        this.selectedMembers = new Set();
        this.sprintTasks = [];
        this.initialize();
    }
    
    initialize() {
        this.setupEventListeners();
        this.loadTeamMembers();
        this.initializeDragAndDrop();
    }
    
    setupEventListeners() {
        // Team selection
        document.querySelectorAll('.team-checkbox').forEach(checkbox => {
            checkbox.addEventListener('change', () => this.updateTeamMembers());
        });
        
        // Generate sprint button
        document.getElementById('generateSprintBtn').addEventListener('click', () => this.generateSprint());
        
        // Save sprint button
        document.getElementById('saveSprintBtn').addEventListener('click', () => this.saveSprint());
        
        // Export plan button
        document.getElementById('exportPlanBtn').addEventListener('click', () => this.exportPlan());
        
        // File upload
        const fileInput = document.getElementById('fileAttachment');
        if (fileInput) {
            fileInput.addEventListener('change', (e) => this.handleFileUpload(e));
        }
        
        // Priority selection
        document.querySelectorAll('input[name="priority"]').forEach(radio => {
            radio.addEventListener('change', (e) => this.updatePriority(e.target.value));
        });
    }
    
    loadTeamMembers() {
        const selectedTeams = Array.from(document.querySelectorAll('.team-checkbox:checked'))
            .map(cb => cb.value);
        
        if (selectedTeams.length === 0) {
            this.showEmptyTeamState();
            return;
        }
        
        // Show loading state
        const container = document.getElementById('teamMembers');
        container.innerHTML = `
            <div class="text-center py-4">
                <div class="spinner-border text-primary" role="status">
                    <span class="visually-hidden">Loading team members...</span>
                </div>
            </div>
        `;
        
        // Load team members via AJAX
        fetch(`/manager/team-members/?teams=${selectedTeams.join(',')}`)
            .then(response => response.json())
            .then(data => this.renderTeamMembers(data.members))
            .catch(error => {
                console.error('Error loading team members:', error);
                container.innerHTML = `
                    <div class="alert alert-danger">
                        Failed to load team members. Please try again.
                    </div>
                `;
            });
    }
    
    renderTeamMembers(members) {
        const container = document.getElementById('teamMembers');
        container.innerHTML = '';
        
        if (members.length === 0) {
            container.innerHTML = `
                <div class="text-center py-4">
                    <i class="fas fa-users fa-3x text-muted mb-3"></i>
                    <p class="text-muted">No team members available for selected teams</p>
                </div>
            `;
            return;
        }
        
        members.forEach(member => {
            const memberElement = this.createMemberElement(member);
            container.appendChild(memberElement);
        });
        
        this.updateTeamStats(members);
    }
    
    createMemberElement(member) {
        const div = document.createElement('div');
        div.className = 'team-member';
        div.dataset.memberId = member.id;
        div.innerHTML = `
            <div class="team-member-header">
                <div class="member-avatar">${member.initials}</div>
                <div class="member-info">
                    <h4>${member.name}</h4>
                    <p>${member.role}</p>
                </div>
                <div class="member-team">${member.team}</div>
            </div>
            <div class="member-skills">
                ${member.skills.map(skill => `
                    <span class="skill-tag">${skill}</span>
                `).join('')}
            </div>
            <div class="member-details">
                <span><i class="fas fa-clock"></i> ${member.availability}% available</span>
                <span><i class="fas fa-briefcase"></i> ${member.experience} years</span>
            </div>
            <div class="member-select">
                <input type="checkbox" id="member-${member.id}" 
                       ${this.selectedMembers.has(member.id) ? 'checked' : ''}>
                <label for="member-${member.id}">Select for sprint</label>
            </div>
        `;
        
        // Add selection handler
        const checkbox = div.querySelector('input[type="checkbox"]');
        checkbox.addEventListener('change', (e) => {
            if (e.target.checked) {
                this.selectedMembers.add(member.id);
            } else {
                this.selectedMembers.delete(member.id);
            }
            this.updateSelectedCount();
        });
        
        return div;
    }
    
    updateTeamStats(members) {
        const totalMembers = members.length;
        const availableCapacity = members.reduce((sum, member) => sum + member.availability, 0);
        const avgExperience = members.reduce((sum, member) => sum + member.experience, 0) / totalMembers;
        
        document.getElementById('totalMembers').textContent = totalMembers;
        document.getElementById('availableCapacity').textContent = `${availableCapacity}%`;
        document.getElementById('avgExperience').textContent = `${avgExperience.toFixed(1)} years`;
    }
    
    updateSelectedCount() {
        document.getElementById('teamCount').textContent = `${this.selectedMembers.size} selected`;
    }
    
    showEmptyTeamState() {
        const container = document.getElementById('teamMembers');
        container.innerHTML = `
            <div class="text-center py-4">
                <i class="fas fa-users fa-3x text-muted mb-3"></i>
                <p class="text-muted">Select teams to view members</p>
            </div>
        `;
        
        // Reset stats
        document.getElementById('totalMembers').textContent = '0';
        document.getElementById('availableCapacity').textContent = '0%';
        document.getElementById('avgExperience').textContent = '0 years';
        document.getElementById('teamCount').textContent = '0 selected';
    }
    
    generateSprint() {
        const projectTitle = document.getElementById('projectTitle').value;
        const projectDescription = document.getElementById('projectDescription').value;
        const sprintDuration = document.getElementById('sprintDuration').value;
        
        if (!projectTitle || !projectDescription) {
            this.showError('Please fill in project title and description');
            return;
        }
        
        if (this.selectedMembers.size === 0) {
            this.showError('Please select at least one team member');
            return;
        }
        
        // Show loading state
        const generateBtn = document.getElementById('generateSprintBtn');
        const originalText = generateBtn.innerHTML;
        generateBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Generating...';
        generateBtn.disabled = true;
        
        // Collect form data
        const formData = {
            projectTitle,
            projectDescription,
            sprintDuration,
            selectedTeams: Array.from(document.querySelectorAll('.team-checkbox:checked')).map(cb => cb.value),
            selectedMembers: Array.from(this.selectedMembers),
            priority: document.querySelector('input[name="priority"]:checked').value,
            files: this.uploadedFiles || []
        };
        
        // Send request to generate sprint
        fetch('/manager/generate-sprint-plan/', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': this.getCSRFToken()
            },
            body: JSON.stringify(formData)
        })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                this.displayGeneratedPlan(data.plan);
            } else {
                this.showError(data.error || 'Failed to generate sprint plan');
            }
        })
        .catch(error => {
            console.error('Error generating sprint:', error);
            this.showError('An error occurred while generating the sprint plan');
        })
        .finally(() => {
            generateBtn.innerHTML = originalText;
            generateBtn.disabled = false;
        });
    }
    
    displayGeneratedPlan(plan) {
        // Show results section
        document.getElementById('resultsSection').style.display = 'block';
        
        // Update sprint overview
        document.getElementById('sprintTitle').textContent = plan.name;
        document.getElementById('sprintDurationDisplay').textContent = `${plan.duration} weeks`;
        document.getElementById('totalTasks').textContent = plan.totalTasks;
        document.getElementById('totalHours').textContent = plan.totalHours;
        document.getElementById('assignedMembers').textContent = this.selectedMembers.size;
        
        // Display tasks
        this.renderGeneratedTasks(plan.tasks);
        
        // Display notes
        this.renderSprintNotes(plan.notes);
        
        // Update role tabs
        this.updateRoleTabs(plan.tasks);
    }
    
    renderGeneratedTasks(tasks) {
        const container = document.getElementById('generatedTasks');
        container.innerHTML = '';
        
        tasks.forEach(task => {
            const taskElement = this.createTaskElement(task);
            container.appendChild(taskElement);
        });
    }
    
    createTaskElement(task) {
        const div = document.createElement('div');
        div.className = 'task-item';
        div.dataset.taskId = task.id;
        div.dataset.role = task.role;
        div.innerHTML = `
            <div class="task-header">
                <div>
                    <div class="task-title">${task.title}</div>
                    <div class="task-assignee">
                        <div class="assignee-avatar">${task.assignee?.initials || '?'}</div>
                        <span>${task.assignee?.name || 'Unassigned'}</span>
                    </div>
                </div>
                <div class="task-priority">
                    <span class="priority-badge priority-${task.priority.toLowerCase()}">
                        ${task.priority}
                    </span>
                </div>
            </div>
            <div class="task-description">
                ${task.description}
            </div>
            <div class="task-details">
                <div class="task-detail">
                    <i class="fas fa-clock"></i>
                    <span>${task.estimatedHours} hours</span>
                </div>
                <div class="task-detail">
                    <i class="fas fa-user-tag"></i>
                    <span>${task.role}</span>
                </div>
                <div class="task-detail">
                    <i class="fas fa-calendar"></i>
                    <span>Due: ${task.dueDate}</span>
                </div>
            </div>
            <div class="task-footer">
                <div class="task-skills">
                    ${task.skills.map(skill => `
                        <span class="skill-tag">${skill}</span>
                    `).join('')}
                </div>
                <div class="task-actions">
                    <button class="btn btn-sm btn-outline-primary" onclick="sprintPlanning.editTask(${task.id})">
                        <i class="fas fa-edit"></i>
                    </button>
                    <button class="btn btn-sm btn-outline-danger" onclick="sprintPlanning.deleteTask(${task.id})">
                        <i class="fas fa-trash"></i>
                    </button>
                </div>
            </div>
        `;
        
        // Make task draggable
        div.setAttribute('draggable', 'true');
        div.addEventListener('dragstart', (e) => this.handleDragStart(e, task.id));
        
        return div;
    }
    
    renderSprintNotes(notes) {
        const container = document.getElementById('sprintNotes');
        container.innerHTML = '';
        
        notes.forEach(note => {
            const noteElement = document.createElement('div');
            noteElement.className = 'note-item';
            noteElement.innerHTML = `
                <div class="note-title">
                    <i class="fas fa-${note.icon}"></i>
                    <span>${note.title}</span>
                </div>
                <div class="note-text">
                    ${note.text}
                </div>
            `;
            container.appendChild(noteElement);
        });
    }
    
    updateRoleTabs(tasks) {
        const roles = [...new Set(tasks.map(task => task.role))];
        const tabsContainer = document.getElementById('roleTabs');
        tabsContainer.innerHTML = '';
        
        roles.forEach(role => {
            const button = document.createElement('button');
            button.className = 'role-tab';
            button.textContent = role;
            button.addEventListener('click', () => this.filterTasksByRole(role));
            tabsContainer.appendChild(button);
        });
        
        // Activate first tab
        if (roles.length > 0) {
            this.filterTasksByRole(roles[0]);
        }
    }
    
    filterTasksByRole(role) {
        // Update active tab
        document.querySelectorAll('.role-tab').forEach(tab => {
            tab.classList.toggle('active', tab.textContent === role);
        });
        
        // Show/hide tasks
        document.querySelectorAll('.task-item').forEach(task => {
            task.style.display = task.dataset.role === role ? 'block' : 'none';
        });
    }
    
    saveSprint() {
        if (this.sprintTasks.length === 0) {
            this.showError('No tasks to save. Generate a sprint plan first.');
            return;
        }
        
        const sprintData = {
            name: document.getElementById('sprintTitle').textContent,
            duration: document.getElementById('sprintDuration').value,
            tasks: this.sprintTasks,
            members: Array.from(this.selectedMembers)
        };
        
        // Show loading
        const saveBtn = document.getElementById('saveSprintBtn');
        const originalText = saveBtn.innerHTML;
        saveBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Saving...';
        saveBtn.disabled = true;
        
        fetch('/manager/save-sprint/', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': this.getCSRFToken()
            },
            body: JSON.stringify(sprintData)
        })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                this.showSuccess('Sprint saved successfully!');
            } else {
                this.showError(data.error || 'Failed to save sprint');
            }
        })
        .catch(error => {
            console.error('Error saving sprint:', error);
            this.showError('An error occurred while saving the sprint');
        })
        .finally(() => {
            saveBtn.innerHTML = originalText;
            saveBtn.disabled = false;
        });
    }
    
    exportPlan() {
        // Implement export functionality
        const planData = {
            sprint: {
                title: document.getElementById('sprintTitle').textContent,
                duration: document.getElementById('sprintDurationDisplay').textContent
            },
            tasks: this.sprintTasks,
            stats: {
                totalTasks: document.getElementById('totalTasks').textContent,
                totalHours: document.getElementById('totalHours').textContent,
                assignedMembers: document.getElementById('assignedMembers').textContent
            }
        };
        
        // Create and download JSON file
        const dataStr = JSON.stringify(planData, null, 2);
        const dataUri = 'data:application/json;charset=utf-8,'+ encodeURIComponent(dataStr);
        
        const exportFileDefaultName = 'sprint-plan.json';
        
        const linkElement = document.createElement('a');
        linkElement.setAttribute('href', dataUri);
        linkElement.setAttribute('download', exportFileDefaultName);
        linkElement.click();
        
        this.showSuccess('Sprint plan exported successfully!');
    }
    
    handleFileUpload(event) {
        const files = event.target.files;
        const fileList = document.getElementById('fileList');
        
        for (let file of files) {
            if (file.size > 10 * 1024 * 1024) { // 10MB limit
                this.showError(`File ${file.name} exceeds 10MB limit`);
                continue;
            }
            
            const fileItem = this.createFileItem(file);
            fileList.appendChild(fileItem);
            
            // Upload file
            this.uploadFile(file);
        }
    }
    
    createFileItem(file) {
        const div = document.createElement('div');
        div.className = 'file-item';
        div.innerHTML = `
            <div class="file-info">
                <div class="file-icon">
                    <i class="fas fa-file"></i>
                </div>
                <div class="file-details">
                    <h4>${file.name}</h4>
                    <p>${this.formatFileSize(file.size)}</p>
                </div>
            </div>
            <div class="file-actions">
                <button class="btn btn-sm btn-link text-danger" onclick="this.parentElement.parentElement.remove()">
                    <i class="fas fa-times"></i>
                </button>
            </div>
            <div class="file-progress">
                <div class="file-progress-bar" style="width: 0%"></div>
            </div>
        `;
        return div;
    }
    
    uploadFile(file) {
        const formData = new FormData();
        formData.append('file', file);
        
        fetch('/manager/upload-file/', {
            method: 'POST',
            body: formData,
            headers: {
                'X-CSRFToken': this.getCSRFToken()
            }
        })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                this.showSuccess(`File ${file.name} uploaded successfully`);
            }
        })
        .catch(error => {
            console.error('Error uploading file:', error);
            this.showError(`Failed to upload ${file.name}`);
        });
    }
    
    formatFileSize(bytes) {
        if (bytes === 0) return '0 Bytes';
        const k = 1024;
        const sizes = ['Bytes', 'KB', 'MB', 'GB'];
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
    }
    
    initializeDragAndDrop() {
        const dropArea = document.getElementById('dragDropArea');
        if (!dropArea) return;
        
        ['dragenter', 'dragover', 'dragleave', 'drop'].forEach(eventName => {
            dropArea.addEventListener(eventName, this.preventDefaults, false);
        });
        
        ['dragenter', 'dragover'].forEach(eventName => {
            dropArea.addEventListener(eventName, this.highlight.bind(this), false);
        });
        
        ['dragleave', 'drop'].forEach(eventName => {
            dropArea.addEventListener(eventName, this.unhighlight.bind(this), false);
        });
        
        dropArea.addEventListener('drop', this.handleDrop.bind(this), false);
    }
    
    preventDefaults(e) {
        e.preventDefault();
        e.stopPropagation();
    }
    
    highlight() {
        const dropArea = document.getElementById('dragDropArea');
        dropArea.classList.add('drag-over');
    }
    
    unhighlight() {
        const dropArea = document.getElementById('dragDropArea');
        dropArea.classList.remove('drag-over');
    }
    
    handleDrop(e) {
        const dt = e.dataTransfer;
        const files = dt.files;
        
        // Trigger file input change event
        const fileInput = document.getElementById('fileAttachment');
        fileInput.files = files;
        
        // Create event to trigger file upload
        const event = new Event('change', { bubbles: true });
        fileInput.dispatchEvent(event);
    }
    
    handleDragStart(e, taskId) {
        e.dataTransfer.setData('text/plain', taskId);
        e.dataTransfer.effectAllowed = 'move';
    }
    
    editTask(taskId) {
        // Implement task editing
        console.log('Editing task:', taskId);
    }
    
    deleteTask(taskId) {
        if (confirm('Are you sure you want to delete this task?')) {
            const taskElement = document.querySelector(`.task-item[data-task-id="${taskId}"]`);
            if (taskElement) {
                taskElement.remove();
                this.sprintTasks = this.sprintTasks.filter(task => task.id !== taskId);
                this.showSuccess('Task deleted successfully');
            }
        }
    }
    
    updatePriority(priority) {
        // Update UI based on priority
        console.log('Priority updated to:', priority);
    }
    
    updateTeamMembers() {
        this.loadTeamMembers();
    }
    
    showError(message) {
        alert(message); // Replace with better notification system
    }
    
    showSuccess(message) {
        alert(message); // Replace with better notification system
    }
    
    getCSRFToken() {
        return document.querySelector('[name=csrfmiddlewaretoken]').value;
    }
}

// Initialize sprint planning when document is ready
document.addEventListener('DOMContentLoaded', function() {
    window.sprintPlanning = new SprintPlanning();
});