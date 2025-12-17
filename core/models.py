from math import sumprod
from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone

class Department(models.Model):
    name = models.CharField(max_length=100, unique=True)
    
    def __str__(self):
        return self.name
    
    class Meta:
        ordering = ['name']

class Employee(models.Model):
    USER_TYPES = [
        ('admin', 'Admin'),
        ('manager', 'Manager'),
        ('employee', 'Employee'),
        ('tester', 'Tester'),
    ]
    
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    user_type = models.CharField(max_length=20, choices=USER_TYPES, default='employee')
    department = models.ForeignKey(Department, on_delete=models.SET_NULL, null=True, blank=True)
    job_title = models.CharField(max_length=100)
    address = models.TextField(blank=True, null=True)
    phone_number = models.CharField(max_length=20, blank=True, null=True)
    bio = models.TextField(blank=True, null=True)
    profile_completed = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    manager = models.ForeignKey('self', on_delete=models.SET_NULL, null=True, blank=True, related_name='subordinates')
    hire_date = models.DateField(default=timezone.now)
    team = models.ForeignKey('Team', on_delete=models.SET_NULL, null=True, blank=True, related_name='employees')
    manager = models.ForeignKey('self', on_delete=models.SET_NULL, null=True, blank=True, related_name='subordinates')
    def __str__(self):
        return f"{self.user.get_full_name()} - {self.get_user_type_display()}"
    
    class Meta:
        ordering = ['user__last_name', 'user__first_name']
    def get_assigned_tasks(self):
        """Get all tasks assigned to this employee"""
        return self.tasks.all().select_related('sprint', 'sprint__team')
    
    def get_active_sprints(self):
        """Get all sprints where this employee has tasks"""
        sprint_ids = self.tasks.values_list('sprint_id', flat=True).distinct()
        return Sprint.objects.filter(id__in=sprint_ids)
    
    def get_current_sprint_tasks(self):
        """Get tasks for current active sprint"""
        today = timezone.now().date()
        current_sprint = Sprint.objects.filter(
            start_date__lte=today,
            end_date__gte=today,
            status='ACTIVE'
        ).first()
        
        if current_sprint:
            return self.tasks.filter(sprint=current_sprint)
        return Task.objects.none()
    
    def get_team_sprints(self):
        """Get all sprints from teams this employee belongs to"""
        team_ids = self.teams.values_list('id', flat=True)
        return Sprint.objects.filter(team_id__in=team_ids)
class Team(models.Model):
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    capacity = models.IntegerField(default=5)
    manager = models.ForeignKey(Employee, on_delete=models.SET_NULL, null=True, blank=True, related_name='managed_teams')
    department = models.ForeignKey(Department, on_delete=models.SET_NULL, null=True, blank=True)
    members = models.ManyToManyField(Employee, related_name='teams', blank=True, through='TeamMember')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return self.name
    
    class Meta:
        ordering = ['name']

class TeamMember(models.Model):
    team = models.ForeignKey(Team, on_delete=models.CASCADE)
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE)
    joined_date = models.DateField(default=timezone.now)
    role = models.CharField(max_length=100, blank=True)
    
    class Meta:
        unique_together = ['team', 'employee']
        ordering = ['joined_date']
# Ajoutez cette classe avant la classe Sprint
class Project(models.Model):
    STATUS_CHOICES = [
        ('PLANNING', 'Planning'),
        ('IN_PROGRESS', 'In Progress'),
        ('ON_HOLD', 'On Hold'),
        ('COMPLETED', 'Completed'),
        ('CANCELLED', 'Cancelled'),
    ]
    
    name = models.CharField(max_length=200)
    description = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PLANNING')
    start_date = models.DateField()
    end_date = models.DateField(null=True, blank=True)
    manager = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name='managed_projects')
    team = models.ForeignKey(Team, on_delete=models.CASCADE, related_name='projects')
    budget = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.name} - {self.team.name}"
    
    class Meta:
        ordering = ['-created_at']
    
    def get_total_sprints(self):
        return self.sprints.count()
    
    def get_completed_sprints(self):
        return self.sprints.filter(status='COMPLETED').count()
    
    def get_project_progress(self):
        total_tasks = Task.objects.filter(sprint__project=self).count()
        completed_tasks = Task.objects.filter(sprint__project=self, status='DONE').count()
        if total_tasks > 0:
            return (completed_tasks / total_tasks) * 100
        return 0
class Sprint(models.Model):
    STATUS_CHOICES = [
        ('PLANNED', 'Planned'),
        ('ACTIVE', 'Active'),
        ('COMPLETED', 'Completed'),
    ]
    
    name = models.CharField(max_length=200)
    start_date = models.DateField()
    end_date = models.DateField()
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name='sprints', null=True, blank=True)  # Ajoutez ceci
    team = models.ForeignKey(Team, on_delete=models.CASCADE, related_name='sprints')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PLANNED')
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    participants = models.ManyToManyField(
        Employee, 
        related_name='participating_sprints',
        through='SprintParticipant',
        blank=True
    )
    
    def __str__(self):
        return f"{self.name} - {self.team.name}"
    
    class Meta:
        ordering = ['-start_date']
    
    # ... méthodes existantes ...
    
    # Optionnel: Ajoutez cette méthode si vous en avez besoin
    def get_task_distribution(self):
        """Simple task distribution by assignee"""
        from django.db.models import Count
        from django.db.models.functions import Concat
        from django.db.models import Value
        
        return self.tasks.values(
            'assignee__user__first_name',
            'assignee__user__last_name',
            'assignee_id'
        ).annotate(
            total_tasks=Count('id')
        ).order_by('-total_tasks')
    def get_assigned_tasks_count(self):
        """Get count of tasks with assignee"""
        return self.tasks.filter(assignee__isnull=False).count()
    
    def get_unassigned_tasks_count(self):
        """Get count of tasks without assignee"""
        return self.tasks.filter(assignee__isnull=True).count()
    
    def get_assignment_percentage(self):
        """Get percentage of assigned tasks"""
        total_tasks = self.tasks.count()
        if total_tasks == 0:
            return 0
        return (self.get_assigned_tasks_count() / total_tasks) * 100
class SprintParticipant(models.Model):
    """Through model for Sprint-Employee relationship"""
    sprint = models.ForeignKey(Sprint, on_delete=models.CASCADE)
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE)
    role = models.CharField(max_length=50, default='Developer')
    joined_date = models.DateField(default=timezone.now)
    
    class Meta:
        unique_together = ['sprint', 'employee']
class Task(models.Model):
    PRIORITY_CHOICES = [
        ('LOW', 'Low'),
        ('MEDIUM', 'Medium'),
        ('HIGH', 'High'),
        ('URGENT', 'Urgent'),
    ]
    
    STATUS_CHOICES = [
        ('TODO', 'To Do'),
        ('IN_PROGRESS', 'In Progress'),
        ('REVIEW', 'Review'),
        ('DONE', 'Done'),
        ('BLOCKED', 'Blocked'),
    ]
    
    title = models.CharField(max_length=255)
    description = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='TODO')
    priority = models.CharField(max_length=20, choices=PRIORITY_CHOICES, default='MEDIUM')
    assignee = models.ForeignKey(Employee, on_delete=models.SET_NULL, null=True, blank=True, related_name='tasks')
    sprint = models.ForeignKey(Sprint, on_delete=models.CASCADE, related_name='tasks')
    estimated_hours = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    actual_hours = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    due_date = models.DateField(null=True, blank=True)
    
    def __str__(self):
        return self.title
    
    class Meta:
        ordering = ['-priority', 'due_date']

class Skill(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    
    def __str__(self):
        return self.name

class EmployeeSkill(models.Model):
    PROFICIENCY_CHOICES = [
        ('BEGINNER', 'Beginner'),
        ('INTERMEDIATE', 'Intermediate'),
        ('ADVANCED', 'Advanced'),
        ('EXPERT', 'Expert'),
    ]
    
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name='skills')
    skill = models.ForeignKey(Skill, on_delete=models.CASCADE)
    proficiency = models.CharField(max_length=20, choices=PROFICIENCY_CHOICES, default='BEGINNER')
    years_of_experience = models.DecimalField(max_digits=3, decimal_places=1, default=0)
    
    class Meta:
        unique_together = ['employee', 'skill']

class PerformanceReview(models.Model):
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name='performance_reviews')
    reviewer = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    review_date = models.DateField()
    score = models.DecimalField(max_digits=3, decimal_places=2)
    comments = models.TextField()
    strengths = models.TextField(blank=True)
    areas_for_improvement = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.employee} - {self.review_date}"
    
    class Meta:
        ordering = ['-review_date']

class Experience(models.Model):
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name='experiences')
    title = models.CharField(max_length=200)
    company = models.CharField(max_length=200)
    start_date = models.DateField()
    end_date = models.DateField(null=True, blank=True)
    description = models.TextField()
    currently_working = models.BooleanField(default=False)
    
    def __str__(self):
        return f"{self.title} at {self.company}"
    
    class Meta:
        ordering = ['-start_date']

class Education(models.Model):
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name='educations')
    institution = models.CharField(max_length=200)
    degree = models.CharField(max_length=200)
    field_of_study = models.CharField(max_length=200)
    start_date = models.DateField()
    end_date = models.DateField(null=True, blank=True)
    currently_studying = models.BooleanField(default=False)
    
    def __str__(self):
        return f"{self.degree} - {self.institution}"
    
    class Meta:
        ordering = ['-start_date']



class Absence(models.Model):
    ABSENCE_TYPES = [
        ('VACATION', 'Vacation'),
        ('SICK', 'Sick Leave'),
        ('PERSONAL', 'Personal Leave'),
        ('MATERNITY', 'Maternity Leave'),
        ('PATERNITY', 'Paternity Leave'),
        ('OTHER', 'Other'),
    ]
    
    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('APPROVED', 'Approved'),
        ('REJECTED', 'Rejected'),
    ]
    
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name='absences')
    absence_type = models.CharField(max_length=20, choices=ABSENCE_TYPES)
    start_date = models.DateField()
    end_date = models.DateField()
    reason = models.CharField(max_length=200)
    details = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    auto_reassign_tasks = models.BooleanField(default=True)
    notify_team = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.employee} - {self.get_absence_type_display()} ({self.start_date} to {self.end_date})"

class TaskReassignment(models.Model):
    task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name='reassignments')
    original_assignee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name='reassigned_tasks_from')
    new_assignee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name='reassigned_tasks_to')
    absence = models.ForeignKey(Absence, on_delete=models.SET_NULL, null=True, blank=True)
    reason = models.CharField(max_length=200)
    reassigned_at = models.DateTimeField(auto_now_add=True)
    auto_reassigned = models.BooleanField(default=False)
    
    def __str__(self):
        return f"{self.task} reassigned from {self.original_assignee} to {self.new_assignee}"
# Dans core/models.py
class CalendarEvent(models.Model):
    EVENT_TYPES = [
        ('meeting', 'Meeting'),
        ('task', 'Task'),
        ('deadline', 'Deadline'),
        ('vacation', 'Vacation'),
        ('personal', 'Personal'),
        ('reminder', 'Reminder'),
    ]
    
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name='calendar_events')
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True, null=True)
    event_type = models.CharField(max_length=20, choices=EVENT_TYPES, default='personal')
    start_datetime = models.DateTimeField()
    end_datetime = models.DateTimeField(blank=True, null=True)
    location = models.CharField(max_length=200, blank=True, null=True)
    is_all_day = models.BooleanField(default=False)
    color = models.CharField(max_length=7, default='#4361ee')  # Hex color
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['start_datetime']
    
    def __str__(self):
        return f"{self.title} - {self.employee.user.username}"
    # Ajoutez cette classe dans core/models.py, après la classe Education


