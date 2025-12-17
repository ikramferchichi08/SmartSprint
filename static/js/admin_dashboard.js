// Admin Dashboard Specific JavaScript

class AdminDashboard {
    constructor() {
        this.initializeCharts();
        this.setupEventListeners();
        this.loadDashboardData();
    }
    
    initializeCharts() {
        // Department Distribution Chart
        const deptCtx = document.getElementById('departmentChart');
        if (deptCtx) {
            this.departmentChart = new Chart(deptCtx, {
                type: 'pie',
                data: {
                    labels: ['Engineering', 'Design', 'Marketing', 'Sales', 'HR'],
                    datasets: [{
                        data: [12, 5, 8, 6, 4],
                        backgroundColor: [
                            '#4361ee',
                            '#4895ef',
                            '#3a0ca3',
                            '#4cc9f0',
                            '#7209b7'
                        ]
                    }]
                },
                options: {
                    responsive: true,
                    plugins: {
                        legend: {
                            position: 'bottom'
                        }
                    }
                }
            });
        }
        
        // Employee Growth Chart
        const growthCtx = document.getElementById('employeeGrowthChart');
        if (growthCtx) {
            this.growthChart = new Chart(growthCtx, {
                type: 'line',
                data: {
                    labels: ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun'],
                    datasets: [{
                        label: 'Employee Count',
                        data: [10, 15, 18, 22, 25, 30],
                        borderColor: '#4361ee',
                        backgroundColor: 'rgba(67, 97, 238, 0.1)',
                        fill: true,
                        tension: 0.4
                    }]
                },
                options: {
                    responsive: true,
                    scales: {
                        y: {
                            beginAtZero: true
                        }
                    }
                }
            });
        }
    }
    
    setupEventListeners() {
        // Search functionality
        const searchInput = document.getElementById('searchInput');
        if (searchInput) {
            searchInput.addEventListener('input', this.debounce(this.handleSearch.bind(this), 300));
        }
        
        // Filter functionality
        const filterSelect = document.getElementById('filterSelect');
        if (filterSelect) {
            filterSelect.addEventListener('change', this.handleFilter.bind(this));
        }
        
        // Export buttons
        document.querySelectorAll('.export-btn').forEach(btn => {
            btn.addEventListener('click', this.handleExport.bind(this));
        });
        
        // Quick stats refresh
        const refreshBtn = document.getElementById('refreshStats');
        if (refreshBtn) {
            refreshBtn.addEventListener('click', this.loadDashboardData.bind(this));
        }
    }
    
    loadDashboardData() {
        // Load dashboard data via AJAX
        fetch('/adminapp/dashboard-data/')
            .then(response => response.json())
            .then(data => {
                this.updateStats(data.stats);
                this.updateCharts(data.charts);
                this.updateRecentActivity(data.activity);
            })
            .catch(error => console.error('Error loading dashboard data:', error));
    }
    
    updateStats(stats) {
        // Update stat cards
        document.querySelectorAll('.stat-value').forEach(card => {
            const statType = card.dataset.stat;
            if (stats[statType]) {
                card.textContent = stats[statType];
            }
        });
    }
    
    updateCharts(chartData) {
        // Update charts with new data
        if (this.departmentChart && chartData.departments) {
            this.departmentChart.data.datasets[0].data = chartData.departments;
            this.departmentChart.update();
        }
        
        if (this.growthChart && chartData.growth) {
            this.growthChart.data.datasets[0].data = chartData.growth;
            this.growthChart.update();
        }
    }
    
    updateRecentActivity(activity) {
        const activityList = document.getElementById('activityList');
        if (!activityList) return;
        
        activityList.innerHTML = '';
        activity.forEach(item => {
            const activityItem = document.createElement('div');
            activityItem.className = 'activity-item mb-3';
            activityItem.innerHTML = `
                <div class="d-flex">
                    <div class="activity-icon me-3">
                        <i class="fas fa-${item.icon} text-primary"></i>
                    </div>
                    <div>
                        <p class="mb-1">${item.details}</p>
                        <small class="text-muted">${item.time}</small>
                    </div>
                </div>
            `;
            activityList.appendChild(activityItem);
        });
    }
    
    handleSearch(event) {
        const searchTerm = event.target.value.toLowerCase();
        const rows = document.querySelectorAll('.data-table tbody tr');
        
        rows.forEach(row => {
            const text = row.textContent.toLowerCase();
            row.style.display = text.includes(searchTerm) ? '' : 'none';
        });
    }
    
    handleFilter(event) {
        const filterValue = event.target.value;
        // Implement filter logic
        console.log('Filtering by:', filterValue);
    }
    
    handleExport(event) {
        const exportType = event.target.dataset.export;
        // Implement export logic
        console.log('Exporting as:', exportType);
    }
    
    debounce(func, wait) {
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
}

// Initialize dashboard when document is ready
document.addEventListener('DOMContentLoaded', function() {
    window.adminDashboard = new AdminDashboard();
    
    // Initialize date pickers
    $('.datepicker').datepicker({
        format: 'yyyy-mm-dd',
        autoclose: true,
        todayHighlight: true
    });
    
    // Initialize select2 for better select inputs
    $('.select2').select2({
        theme: 'bootstrap-5'
    });
    
    // Initialize data tables
    $('.datatable').DataTable({
        responsive: true,
        pageLength: 25,
        order: [[0, 'desc']]
    });
});