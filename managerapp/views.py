from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from core.decorators import manager_required
from core.models import (
    Employee, Team, Sprint, Task,
    Department, PerformanceReview, SprintParticipant, Project
)
from django.contrib import messages
import json
from django.http import JsonResponse
from datetime import datetime, timedelta
from django.views.decorators.http import require_POST
from django.views.decorators.csrf import csrf_exempt
from django.forms.models import model_to_dict
from django.db.models import Q, Count, Sum, Avg

# ==================== DASHBOARD ====================
@manager_required
def dashboard(request):
    try:
        manager = request.user.employee
        
        # Get manager's teams
        managed_teams = Team.objects.filter(manager=manager)
        
        # Get statistics
        total_teams = managed_teams.count()
        team_members = Employee.objects.filter(teams__in=managed_teams).distinct().count()
        
        # Get ALL sprints (not just active) with progress calculation
        all_sprints = Sprint.objects.filter(
            team__in=managed_teams
        ).order_by('-start_date', 'status')
        
        # Get active sprints count separately for stats
        active_sprints_count = Sprint.objects.filter(
            team__in=managed_teams,
            status='ACTIVE'
        ).count()
        
        # Calculate progress for ALL sprints
        sprints_with_progress = []
        for sprint in all_sprints:
            total_tasks = sprint.tasks.count()
            completed_tasks = sprint.tasks.filter(status='DONE').count()
            
            progress = 0
            if total_tasks > 0:
                progress = (completed_tasks / total_tasks) * 100
            
            sprints_with_progress.append({
                'sprint': sprint,
                'progress': progress,
                'total_tasks': total_tasks,
                'completed_tasks': completed_tasks,
                'status_display': sprint.get_status_display(),
            })
        
        # Get overdue tasks
        overdue_tasks = Task.objects.filter(
            sprint__team__in=managed_teams,
            due_date__lt=datetime.now().date(),
            status__in=['TODO', 'IN_PROGRESS']
        ).count()
        
        # Get manager's projects
        projects = Project.objects.filter(manager=manager).order_by('-created_at')[:5]
        
        # Get team performance
        team_performance = []
        for team in managed_teams:
            completed_tasks = Task.objects.filter(
                sprint__team=team,
                status='DONE'
            ).count()
            total_tasks = Task.objects.filter(sprint__team=team).count()
            
            performance = 0
            if total_tasks > 0:
                performance = (completed_tasks / total_tasks) * 100
            
            team_performance.append({
                'name': team.name,
                'performance': round(performance, 1),
                'members': team.members.count(),
                'capacity': team.capacity
            })
        
        context = {
            'managed_teams': managed_teams,
            'total_teams': total_teams,
            'team_members': team_members,
            'all_sprints_count': all_sprints.count(),  # Total sprints count
            'active_sprints_count': active_sprints_count,  # Active sprints count
            'sprints_with_progress': sprints_with_progress,
            'overdue_tasks': overdue_tasks,
            'team_performance': json.dumps(team_performance),
            'projects': projects,
        }
        
        return render(request, 'managerapp/dashboard.html', context)
    
    except Employee.DoesNotExist:
        messages.error(request, 'Employee profile not found.')
        return redirect('core:login')

# ==================== PROJECT MANAGEMENT ====================
@manager_required
def project_management(request):
    """Single page project management"""
    manager = request.user.employee
    managed_teams = Team.objects.filter(manager=manager)
    
    # Get manager's projects
    projects = Project.objects.filter(manager=manager).select_related('team').order_by('-created_at')
    
    # Calculate statistics
    active_projects_count = projects.filter(status='IN_PROGRESS').count()
    teams_count = managed_teams.count()
    
    # Calculate average progress
    total_progress = sum(p.get_project_progress() for p in projects)
    avg_progress = (total_progress / projects.count()) if projects.count() > 0 else 0
    
    context = {
        'projects': projects,
        'managed_teams': managed_teams,
        'active_projects_count': active_projects_count,
        'teams_count': teams_count,
        'avg_progress': avg_progress,
    }
    
    return render(request, 'managerapp/project_management.html', context)

@manager_required
def project_create_ajax(request):
    """AJAX endpoint to create project"""
    if request.method == 'POST':
        try:
            manager = request.user.employee
            
            # Validate required fields
            required_fields = ['name', 'description', 'team', 'start_date']
            for field in required_fields:
                if field not in request.POST or not request.POST[field].strip():
                    return JsonResponse({
                        'success': False,
                        'error': f'{field.replace("_", " ").title()} is required.'
                    })
            
            # Parse dates
            start_date = request.POST.get('start_date')
            end_date = request.POST.get('end_date') or None
            
            # Validate dates
            try:
                start_date_obj = datetime.strptime(start_date, '%Y-%m-%d').date()
                if end_date:
                    end_date_obj = datetime.strptime(end_date, '%Y-%m-%d').date()
                    if end_date_obj < start_date_obj:
                        return JsonResponse({
                            'success': False,
                            'error': 'End date cannot be before start date.'
                        })
            except ValueError:
                return JsonResponse({
                    'success': False,
                    'error': 'Invalid date format. Use YYYY-MM-DD.'
                })
            
            # Create project
            project = Project.objects.create(
                name=request.POST.get('name').strip(),
                description=request.POST.get('description').strip(),
                manager=manager,
                team_id=request.POST.get('team'),
                status=request.POST.get('status', 'IN_PROGRESS'),
                start_date=start_date,
                end_date=end_date,
            )
            
            return JsonResponse({
                'success': True,
                'message': f'Project "{project.name}" created successfully!',
                'project_id': project.id
            })
            
        except Exception as e:
            return JsonResponse({
                'success': False,
                'error': f'Error creating project: {str(e)}'
            })
    
    return JsonResponse({'success': False, 'error': 'Invalid request method'})

@manager_required
def project_update_ajax(request, project_id):
    """AJAX endpoint to update project"""
    if request.method == 'POST':
        try:
            project = get_object_or_404(Project, id=project_id, manager=request.user.employee)
            
            project.name = request.POST.get('name')
            project.description = request.POST.get('description')
            project.team_id = request.POST.get('team')
            project.status = request.POST.get('status')
            project.start_date = request.POST.get('start_date')
            project.end_date = request.POST.get('end_date') or None
            project.save()
            
            return JsonResponse({
                'success': True,
                'message': f'Project "{project.name}" updated successfully!'
            })
            
        except Exception as e:
            return JsonResponse({
                'success': False,
                'error': str(e)
            })
    
    return JsonResponse({'success': False, 'error': 'Invalid request method'})

@manager_required
def project_delete_ajax(request, project_id):
    """AJAX endpoint to delete project"""
    if request.method == 'POST':
        try:
            project = get_object_or_404(Project, id=project_id, manager=request.user.employee)
            project_name = project.name
            project.delete()
            
            return JsonResponse({
                'success': True,
                'message': f'Project "{project_name}" deleted successfully!'
            })
            
        except Exception as e:
            return JsonResponse({
                'success': False,
                'error': str(e)
            })
    
    return JsonResponse({'success': False, 'error': 'Invalid request method'})

@manager_required
def project_details_json(request, project_id):
    """Get project details as JSON for AJAX"""
    project = get_object_or_404(Project, id=project_id, manager=request.user.employee)
    
    # Get sprints for this project
    sprints = project.sprints.all()
    sprints_data = []
    for sprint in sprints:
        sprints_data.append({
            'id': sprint.id,
            'name': sprint.name,
            'status': sprint.status,
            'status_display': sprint.get_status_display(),
            'start_date': sprint.start_date.strftime('%Y-%m-%d'),
            'end_date': sprint.end_date.strftime('%Y-%m-%d'),
            'task_count': sprint.tasks.count(),
        })
    
    # Get team members
    team_members = []
    for member in project.team.members.all():
        team_members.append({
            'id': member.id,
            'name': member.user.get_full_name(),
            'initials': f"{member.user.first_name[0]}{member.user.last_name[0]}".upper(),
            'role': member.job_title,
        })
    
    data = {
        'id': project.id,
        'name': project.name,
        'description': project.description,
        'status': project.status,
        'status_display': project.get_status_display(),
        'team_id': project.team.id,
        'team_name': project.team.name,
        'start_date': project.start_date.strftime('%Y-%m-%d'),
        'end_date': project.end_date.strftime('%Y-%m-%d') if project.end_date else None,
        'budget': float(project.budget) if project.budget else None,
        'progress': project.get_project_progress(),
        'sprints': sprints_data,
        'team_members': team_members,
        'created_at': project.created_at.strftime('%Y-%m-%d %H:%M'),
        'updated_at': project.updated_at.strftime('%Y-%m-%d %H:%M'),
    }
    
    return JsonResponse(data)

@manager_required
def project_json(request, project_id):
    """Get project data as JSON for editing"""
    project = get_object_or_404(Project, id=project_id, manager=request.user.employee)
    
    data = {
        'id': project.id,
        'name': project.name,
        'description': project.description,
        'status': project.status,
        'team_id': project.team.id,
        'start_date': project.start_date.strftime('%Y-%m-%d'),
        'end_date': project.end_date.strftime('%Y-%m-%d') if project.end_date else None,
        'budget': float(project.budget) if project.budget else None,
    }
    
    return JsonResponse(data)

# ==================== SPRINT MANAGEMENT ====================
@manager_required
def sprint_planning(request):
    """Main sprint planning view"""
    manager = request.user.employee
    managed_teams = Team.objects.filter(manager=manager)
    
    # Get active sprints
    active_sprints = Sprint.objects.filter(
        team__in=managed_teams,
        status='ACTIVE'
    ).prefetch_related('tasks__assignee__user').order_by('-start_date')
    
    # Get all sprints
    all_sprints = Sprint.objects.filter(team__in=managed_teams).order_by('-start_date')
    
    # Get manager's projects for the form
    projects = Project.objects.filter(manager=manager)
    
    if request.method == 'POST':
        # Handle sprint creation
        if 'create_sprint' in request.POST:
            name = request.POST.get('sprint_name')
            team_id = request.POST.get('team')
            project_id = request.POST.get('project')
            start_date = request.POST.get('start_date')
            end_date = request.POST.get('end_date')
            description = request.POST.get('description')
            
            team = get_object_or_404(Team, id=team_id)
            
            sprint = Sprint.objects.create(
                name=name,
                team=team,
                start_date=start_date,
                end_date=end_date,
                description=description,
                status='PLANNED'
            )
            
            # Link to project if selected
            if project_id:
                project = get_object_or_404(Project, id=project_id, manager=manager)
                sprint.project = project
                sprint.save()
            
            # Add team members as participants
            team_members = team.members.all()
            for member in team_members:
                SprintParticipant.objects.create(
                    sprint=sprint,
                    employee=member,
                    role=member.job_title
                )
            
            messages.success(request, f'Sprint {name} created successfully!')
            return redirect('managerapp:sprint_planning')
        
        # Handle task creation
        elif 'create_task' in request.POST:
            title = request.POST.get('task_title')
            description = request.POST.get('task_description')
            sprint_id = request.POST.get('sprint')
            assignee_id = request.POST.get('assignee')
            priority = request.POST.get('priority')
            estimated_hours = request.POST.get('estimated_hours')
            due_date = request.POST.get('due_date')
            
            sprint = get_object_or_404(Sprint, id=sprint_id)
            assignee = None
            if assignee_id:
                assignee = Employee.objects.get(id=assignee_id)
            
            task = Task.objects.create(
                title=title,
                description=description,
                sprint=sprint,
                assignee=assignee,
                priority=priority,
                estimated_hours=estimated_hours or 0,
                due_date=due_date if due_date else None
            )
            
            messages.success(request, f'Task {title} created successfully!')
            return redirect('managerapp:sprint_planning')
    
    # Get team members
    team_members = Employee.objects.filter(teams__in=managed_teams).distinct()
    
    context = {
        'managed_teams': managed_teams,
        'sprints': all_sprints,
        'active_sprints': active_sprints,
        'active_sprints_count': active_sprints.count(),
        'team_members': team_members,
        'projects': projects,
    }
    
    return render(request, 'managerapp/sprint_planning.html', context)

@manager_required
def sprint_update(request, sprint_id):
    """Update a sprint"""
    sprint = get_object_or_404(Sprint, id=sprint_id)
    
    # Verify manager has access to this sprint
    if sprint.team.manager != request.user.employee:
        messages.error(request, "You don't have permission to edit this sprint.")
        return redirect('managerapp:sprint_planning')
    
    manager = request.user.employee
    projects = Project.objects.filter(manager=manager)
    
    if request.method == 'POST':
        sprint.name = request.POST.get('name')
        sprint.start_date = request.POST.get('start_date')
        sprint.end_date = request.POST.get('end_date')
        sprint.status = request.POST.get('status')
        sprint.description = request.POST.get('description')
        
        project_id = request.POST.get('project')
        if project_id:
            project = get_object_or_404(Project, id=project_id, manager=manager)
            sprint.project = project
        else:
            sprint.project = None
        
        sprint.save()
        
        messages.success(request, f'Sprint "{sprint.name}" updated successfully!')
        return redirect('managerapp:sprint_detail', sprint_id=sprint.id)
    
    context = {
        'sprint': sprint,
        'projects': projects,
        'managed_teams': Team.objects.filter(manager=manager),
    }
    return render(request, 'managerapp/sprint_form.html', context)

@manager_required
def sprint_delete(request, sprint_id):
    """Delete a sprint"""
    sprint = get_object_or_404(Sprint, id=sprint_id)
    
    # Verify manager has access to this sprint
    if sprint.team.manager != request.user.employee:
        messages.error(request, "You don't have permission to delete this sprint.")
        return redirect('managerapp:sprint_planning')
    
    if request.method == 'POST':
        sprint_name = sprint.name
        sprint.delete()
        messages.success(request, f'Sprint "{sprint_name}" deleted successfully!')
        return redirect('managerapp:sprint_planning')
    
    context = {
        'sprint': sprint,
    }
    return render(request, 'managerapp/sprint_confirm_delete.html', context)

@manager_required
def sprint_detail(request, sprint_id):
    """View detailed sprint information"""
    sprint = get_object_or_404(Sprint, id=sprint_id)
    
    # Verify manager has access to this sprint
    if sprint.team.manager != request.user.employee:
        messages.error(request, "You don't have permission to view this sprint.")
        return redirect('managerapp:dashboard')
    
    # Get all tasks with assignee information
    tasks = sprint.tasks.all().select_related(
        'assignee__user',
        'assignee__department'
    ).order_by('priority', 'due_date')
    
    # Calculate statistics
    total_tasks = tasks.count()
    completed_tasks = tasks.filter(status='DONE').count()
    unassigned_tasks = tasks.filter(assignee__isnull=True).count()
    assigned_tasks = tasks.filter(assignee__isnull=False).count()
    
    # Get available team members for assignment
    available_members = sprint.team.members.all()
    
    # Get workload per employee
    workload_data = []
    for member in sprint.team.members.all():
        member_tasks = sprint.tasks.filter(assignee=member)
        total_hours = member_tasks.aggregate(total=Sum('estimated_hours'))['total'] or 0
        completed_hours = member_tasks.filter(status='DONE').aggregate(total=Sum('estimated_hours'))['total'] or 0
        
        workload_data.append({
            'employee': member,
            'total_tasks': member_tasks.count(),
            'total_hours': total_hours,
            'completed_hours': completed_hours,
            'completion_rate': (completed_hours / total_hours * 100) if total_hours > 0 else 0,
        })
    
    if request.method == 'POST':
        # Handle bulk assignment
        if 'assign_tasks' in request.POST:
            task_ids = request.POST.getlist('task_ids')
            assignee_id = request.POST.get('assignee')
            
            if assignee_id:
                assignee = get_object_or_404(Employee, id=assignee_id)
                tasks_to_update = Task.objects.filter(id__in=task_ids, sprint=sprint)
                
                for task in tasks_to_update:
                    task.assignee = assignee
                    task.save()
                
                messages.success(request, f'Assigned {tasks_to_update.count()} tasks to {assignee.user.get_full_name()}')
            
            return redirect('managerapp:sprint_detail', sprint_id=sprint.id)
        
        # Handle individual task update
        elif 'update_task' in request.POST:
            task_id = request.POST.get('task_id')
            assignee_id = request.POST.get('assignee')
            status = request.POST.get('status')
            
            task = get_object_or_404(Task, id=task_id, sprint=sprint)
            
            if assignee_id:
                assignee = Employee.objects.get(id=assignee_id)
                task.assignee = assignee
            
            if status:
                task.status = status
            
            task.save()
            messages.success(request, f'Task {task.title} updated successfully!')
            return redirect('managerapp:sprint_detail', sprint_id=sprint.id)
    
    context = {
        'sprint': sprint,
        'tasks': tasks,
        'available_members': available_members,
        'workload_data': workload_data,
        'team_members': sprint.team.members.all(),
        'total_tasks': total_tasks,
        'completed_tasks': completed_tasks,
        'unassigned_tasks': unassigned_tasks,
        'assigned_tasks': assigned_tasks,
    }
    
    return render(request, 'managerapp/sprint_detail.html', context)

# ==================== TASK MANAGEMENT ====================
@manager_required
def task_management(request):
    manager = request.user.employee
    managed_teams = Team.objects.filter(manager=manager)
    
    # Get all tasks from managed teams' sprints
    tasks = Task.objects.filter(sprint__team__in=managed_teams).select_related(
        'assignee__user', 'sprint__team', 'sprint__project'
    ).order_by('-priority', 'due_date')
    
    # Calculate statistics
    total_tasks = tasks.count()
    completed_tasks = tasks.filter(status='DONE').count()
    completion_rate = (completed_tasks / total_tasks * 100) if total_tasks > 0 else 0
    overdue_tasks = tasks.filter(
        due_date__lt=datetime.now().date(),
        status__in=['TODO', 'IN_PROGRESS', 'REVIEW']
    ).count()
    
    # Calculate counts for each status
    todo_tasks = tasks.filter(status='TODO').count()
    in_progress_tasks = tasks.filter(status='IN_PROGRESS').count()
    review_tasks = tasks.filter(status='REVIEW').count()
    done_tasks = tasks.filter(status='DONE').count()
    blocked_tasks = tasks.filter(status='BLOCKED').count()
    
    # Calculate average estimated hours
    avg_hours = tasks.aggregate(avg_hours=Avg('estimated_hours'))['avg_hours'] or 0
    
    # Get active tasks count (IN_PROGRESS)
    active_tasks_count = in_progress_tasks
    
    # Get team members with their assigned task counts
    team_members = Employee.objects.filter(teams__in=managed_teams).distinct()
    team_members_with_stats = []
    for member in team_members:
        assigned_count = Task.objects.filter(assignee=member).count()
        team_members_with_stats.append({
            'id': member.id,
            'user': member.user,
            'full_name': member.user.get_full_name(),
            'assigned_tasks': assigned_count
        })
    
    if request.method == 'POST':
        # Handle task creation/update
        task_id = request.POST.get('task_id')
        status = request.POST.get('status')
        assignee_id = request.POST.get('assignee')
        priority = request.POST.get('priority')
        due_date = request.POST.get('due_date')
        
        if task_id:
            # Update existing task
            task = get_object_or_404(Task, id=task_id)
            
            if status:
                task.status = status
            
            if assignee_id:
                assignee = Employee.objects.get(id=assignee_id)
                task.assignee = assignee
            
            if priority:
                task.priority = priority
            
            if due_date:
                task.due_date = due_date
            
            task.save()
            
            messages.success(request, f'Task {task.title} updated successfully!')
        else:
            # Create new task
            title = request.POST.get('task_title')
            description = request.POST.get('task_description')
            sprint_id = request.POST.get('sprint')
            
            if title and sprint_id:
                sprint = get_object_or_404(Sprint, id=sprint_id)
                assignee = Employee.objects.get(id=assignee_id) if assignee_id else None
                
                task = Task.objects.create(
                    title=title,
                    description=description,
                    sprint=sprint,
                    assignee=assignee,
                    priority=priority or 'MEDIUM',
                    estimated_hours=request.POST.get('estimated_hours', 0) or 0,
                    due_date=due_date if due_date else None
                )
                
                messages.success(request, f'Task {task.title} created successfully!')
        
        return redirect('managerapp:task_management')
    
    context = {
        'tasks': tasks,
        'managed_teams': managed_teams,
        'team_members': team_members_with_stats,
        'sprints': Sprint.objects.filter(team__in=managed_teams),
        'total_tasks': total_tasks,
        'completed_tasks': completed_tasks,
        'completion_rate': completion_rate,
        'overdue_tasks': overdue_tasks,
        'todo_tasks': todo_tasks,
        'in_progress_tasks': in_progress_tasks,
        'review_tasks': review_tasks,
        'done_tasks': done_tasks,
        'blocked_tasks': blocked_tasks,
        'active_tasks_count': active_tasks_count,
        'avg_hours': avg_hours,
    }
    
    return render(request, 'managerapp/task_management.html', context)

@manager_required
def task_update(request, task_id):
    """Update a specific task"""
    task = get_object_or_404(Task, id=task_id)
    
    # Verify manager has access to this task
    if task.sprint.team.manager != request.user.employee:
        messages.error(request, "You don't have permission to edit this task.")
        return redirect('managerapp:task_management')
    
    manager = request.user.employee
    managed_teams = Team.objects.filter(manager=manager)
    
    if request.method == 'POST':
        task.title = request.POST.get('title')
        task.description = request.POST.get('description')
        task.status = request.POST.get('status')
        task.priority = request.POST.get('priority')
        
        assignee_id = request.POST.get('assignee')
        if assignee_id:
            assignee = get_object_or_404(Employee, id=assignee_id)
            task.assignee = assignee
        else:
            task.assignee = None
        
        task.estimated_hours = request.POST.get('estimated_hours', 0) or 0
        task.due_date = request.POST.get('due_date')
        
        task.save()
        
        messages.success(request, f'Task "{task.title}" updated successfully!')
        return redirect('managerapp:task_management')
    
    context = {
        'task': task,
        'team_members': Employee.objects.filter(teams__in=managed_teams).distinct(),
        'managed_teams': managed_teams,
    }
    return render(request, 'managerapp/task_form.html', context)

@manager_required
def task_delete(request, task_id):
    """Delete a task"""
    task = get_object_or_404(Task, id=task_id)
    
    # Verify manager has access to this task
    if task.sprint.team.manager != request.user.employee:
        messages.error(request, "You don't have permission to delete this task.")
        return redirect('managerapp:task_management')
    
    if request.method == 'POST':
        task_title = task.title
        task.delete()
        messages.success(request, f'Task "{task_title}" deleted successfully!')
        return redirect('managerapp:task_management')
    
    context = {
        'task': task,
    }
    return render(request, 'managerapp/task_confirm_delete.html', context)

# ==================== PROFILE ====================
@login_required
def profile_view(request):
    """View manager's own profile"""
    try:
        employee = request.user.employee
        
        # Get manager's statistics
        managed_teams_count = Team.objects.filter(manager=employee).count()
        managed_projects_count = Project.objects.filter(manager=employee).count()
        active_sprints_count = Sprint.objects.filter(
            team__manager=employee,
            status='ACTIVE'
        ).count()
        
        context = {
            'employee': employee,
            'managed_teams_count': managed_teams_count,
            'managed_projects_count': managed_projects_count,
            'active_sprints_count': active_sprints_count,
        }
        
        return render(request, 'managerapp/profile.html', context)
    
    except Employee.DoesNotExist:
        messages.error(request, 'Employee profile not found.')
        return redirect('core:login')

@login_required
def profile_update(request):
    """Update manager's own profile (AJAX)"""
    if request.method == 'POST':
        try:
            employee = request.user.employee
            
            # Update basic info
            employee.job_title = request.POST.get('job_title', employee.job_title)
            employee.phone_number = request.POST.get('phone_number', employee.phone_number)
            employee.address = request.POST.get('address', employee.address)
            employee.bio = request.POST.get('bio', employee.bio)
            
            # Update user info
            user = request.user
            user.first_name = request.POST.get('first_name', user.first_name)
            user.last_name = request.POST.get('last_name', user.last_name)
            user.email = request.POST.get('email', user.email)
            user.save()
            
            employee.save()
            
            return JsonResponse({
                'success': True,
                'message': 'Profile updated successfully!',
                'data': {
                    'full_name': user.get_full_name(),
                    'first_name': user.first_name,
                    'last_name': user.last_name,
                    'email': user.email,
                    'job_title': employee.job_title,
                    'phone_number': employee.phone_number,
                    'bio': employee.bio,
                }
            })
        
        except Employee.DoesNotExist:
            return JsonResponse({
                'success': False,
                'error': 'Employee profile not found.'
            })
        except Exception as e:
            return JsonResponse({
                'success': False,
                'error': str(e)
            })
    
    return JsonResponse({'success': False, 'error': 'Invalid request method'})

# ==================== EMPLOYEES ====================
@manager_required
def all_employees(request):
    """View all employees in the organization"""
    manager = request.user.employee
    
    # Get all employees
    employees = Employee.objects.select_related('user', 'department').order_by('user__last_name', 'user__first_name')
    
    # Filter options
    department_id = request.GET.get('department')
    user_type = request.GET.get('user_type')
    search = request.GET.get('search')
    
    if department_id:
        employees = employees.filter(department_id=department_id)
    
    if user_type:
        employees = employees.filter(user_type=user_type)
    
    if search:
        employees = employees.filter(
            Q(user__first_name__icontains=search) |
            Q(user__last_name__icontains=search) |
            Q(job_title__icontains=search)
        )
    
    # Get departments for filter
    departments = Department.objects.all()
    
    context = {
        'employees': employees,
        'departments': departments,
        'managed_teams': Team.objects.filter(manager=manager),
        'search_query': search or '',
        'selected_department': department_id,
        'selected_user_type': user_type,
    }
    
    return render(request, 'managerapp/all_employees.html', context)

@manager_required
def team_members(request):
    """View team members"""
    manager = request.user.employee
    managed_teams = Team.objects.filter(manager=manager)
    
    # Get all members from managed teams
    team_members = Employee.objects.filter(teams__in=managed_teams).distinct()
    
    # Get member statistics
    member_stats = []
    for member in team_members:
        # Get assigned tasks
        assigned_tasks = Task.objects.filter(assignee=member).count()
        completed_tasks = Task.objects.filter(assignee=member, status='DONE').count()
        
        # Get current workload
        active_tasks = Task.objects.filter(
            assignee=member,
            status__in=['TODO', 'IN_PROGRESS', 'REVIEW']
        ).aggregate(total_hours=Sum('estimated_hours'))['total_hours'] or 0
        
        member_stats.append({
            'employee': member,
            'assigned_tasks': assigned_tasks,
            'completed_tasks': completed_tasks,
            'completion_rate': round((completed_tasks / assigned_tasks * 100) if assigned_tasks > 0 else 0, 1),
            'active_hours': active_tasks,
        })
    
    context = {
        'team_members': team_members,
        'member_stats': member_stats,
        'managed_teams': managed_teams,
    }
    
    return render(request, 'managerapp/team_members.html', context)

# ==================== TEAM MANAGEMENT ====================
@manager_required
def all_teams(request):
    """View all teams in the organization"""
    current_manager = request.user.employee
    
    # Get all teams
    teams = Team.objects.select_related(
        'manager__user', 
        'department'
    ).prefetch_related(
        'members__user'
    ).annotate(
        member_count=Count('members')
    ).all()
    
    # Get all employees for dropdowns
    employees = Employee.objects.select_related('user', 'department').all()
    
    # Get all departments
    departments = Department.objects.all()
    
    # DEBUG: Print request method
    print(f"=== DEBUG: Request method: {request.method} ===")
    
    # Handle POST requests
    if request.method == 'POST':
        print(f"=== DEBUG: POST data received ===")
        print(f"POST keys: {list(request.POST.keys())}")
        
        # Create new team
        if 'create_team' in request.POST:
            print("=== DEBUG: Creating team ===")
            
            try:
                name = request.POST.get('name')
                description = request.POST.get('description')
                capacity = request.POST.get('capacity')
                manager_id = request.POST.get('manager')
                department_id = request.POST.get('department')
                member_ids = request.POST.getlist('member_ids')
                
                print(f"Name: {name}")
                print(f"Description: {description}")
                print(f"Capacity: {capacity}")
                print(f"Manager ID: {manager_id}")
                print(f"Department ID: {department_id}")
                print(f"Member IDs: {member_ids}")
                
                # Validation
                if not name:
                    messages.error(request, 'Team name is required.')
                    print("DEBUG: Team name missing")
                    return redirect('managerapp:all_teams')
                
                if not capacity:
                    messages.error(request, 'Team capacity is required.')
                    print("DEBUG: Capacity missing")
                    return redirect('managerapp:all_teams')
                
                if not manager_id:
                    messages.error(request, 'Team manager is required.')
                    print("DEBUG: Manager missing")
                    return redirect('managerapp:all_teams')
                
                # Create team
                team = Team.objects.create(
                    name=name,
                    description=description,
                    capacity=int(capacity),
                    manager_id=manager_id,
                    department_id=department_id if department_id else None,
                )
                
                print(f"DEBUG: Team created with ID: {team.id}")
                
                # Add selected members
                if member_ids:
                    members = Employee.objects.filter(id__in=member_ids)
                    team.members.set(members)
                    print(f"DEBUG: Added {len(members)} members to team")
                
                messages.success(request, f'Team "{name}" created successfully!')
                print(f"DEBUG: Success message sent")
                
                return redirect('managerapp:all_teams')
            
            except Exception as e:
                print(f"DEBUG: Error creating team: {str(e)}")
                messages.error(request, f'Error creating team: {str(e)}')
        else:
            print(f"DEBUG: 'create_team' not in POST")
    
    context = {
        'teams': teams,
        'employees': employees,
        'departments': departments,
        'current_manager': current_manager,
        'managed_teams': Team.objects.filter(manager=current_manager),
    }
    
    return render(request, 'managerapp/all_teams.html', context)

@manager_required
def team_management(request):
    """View and manage teams"""
    manager = request.user.employee
    
    # Get teams managed by the current manager
    teams = Team.objects.filter(manager=manager).select_related(
        'manager__user', 
        'department'
    ).prefetch_related(
        'members__user'
    ).annotate(
        member_count=Count('members')
    ).order_by('-created_at')
    
    # Get all employees for dropdowns
    employees = Employee.objects.select_related('user', 'department').all()
    
    # Get all departments
    departments = Department.objects.all()
    
    # Handle POST requests
    if request.method == 'POST':
        # Create new team
        if 'create_team' in request.POST:
            try:
                name = request.POST.get('name')
                description = request.POST.get('description')
                capacity = request.POST.get('capacity')
                manager_id = request.POST.get('manager')
                department_id = request.POST.get('department')
                member_ids = request.POST.getlist('member_ids')
                
                # Create team
                team = Team.objects.create(
                    name=name,
                    description=description,
                    capacity=int(capacity),
                    manager_id=manager_id if manager_id else manager.id,
                    department_id=department_id if department_id else None,
                )
                
                # Add selected members
                if member_ids:
                    members = Employee.objects.filter(id__in=member_ids)
                    team.members.set(members)
                
                messages.success(request, f'Team "{name}" created successfully!')
                return redirect('managerapp:team_management')
            
            except Exception as e:
                messages.error(request, f'Error creating team: {str(e)}')
        
        # Add members to team
        elif 'add_members' in request.POST:
            try:
                team_id = request.POST.get('team_id')
                member_ids = request.POST.getlist('member_ids')
                
                team = get_object_or_404(Team, id=team_id, manager=manager)
                
                if member_ids:
                    # Check capacity
                    current_members = team.members.count()
                    if current_members + len(member_ids) > team.capacity:
                        messages.error(request, f'Cannot add members: exceeds team capacity of {team.capacity}')
                    else:
                        members = Employee.objects.filter(id__in=member_ids)
                        team.members.add(*members)
                        messages.success(request, f'Added {len(members)} members to team "{team.name}"')
                
                return redirect('managerapp:team_management')
            
            except Exception as e:
                messages.error(request, f'Error adding members: {str(e)}')
        
        # Remove member from team
        elif 'remove_member' in request.POST:
            try:
                team_id = request.POST.get('team_id')
                employee_id = request.POST.get('employee_id')
                
                team = get_object_or_404(Team, id=team_id, manager=manager)
                employee = get_object_or_404(Employee, id=employee_id)
                
                team.members.remove(employee)
                messages.success(request, f'Removed {employee.user.get_full_name()} from team "{team.name}"')
                
                return redirect('managerapp:team_management')
            
            except Exception as e:
                messages.error(request, f'Error removing member: {str(e)}')
    
    context = {
        'teams': teams,
        'employees': employees,
        'departments': departments,
        'managed_teams': teams,
        'current_manager': manager,
    }
    
    return render(request, 'managerapp/all_teams.html', context)

# ==================== AJAX ENDPOINTS FOR TEAMS ====================
@manager_required
def team_details_json(request, team_id):
    """Get team details as JSON for AJAX"""
    try:
        team = get_object_or_404(Team, id=team_id)
        
        # Check permission (admin or team manager)
        if not (request.user.employee.user_type == 'admin' or team.manager == request.user.employee):
            return JsonResponse({'error': 'Permission denied'}, status=403)
        
        # Get team members with their details
        members = []
        for member in team.members.all():
            members.append({
                'id': member.id,
                'name': member.user.get_full_name(),
                'email': member.user.email,
                'job_title': member.job_title or member.get_user_type_display(),
                'user_type': member.get_user_type_display(),
                'avatar_initials': f"{member.user.first_name[0] if member.user.first_name else ''}{member.user.last_name[0] if member.user.last_name else ''}".upper()
            })
        
        data = {
            'id': team.id,
            'name': team.name,
            'description': team.description or '',
            'capacity': team.capacity,
            'member_count': team.members.count(),
            'manager': team.manager.id if team.manager else None,
            'manager_name': team.manager.user.get_full_name() if team.manager else None,
            'department': team.department.id if team.department else None,
            'department_name': team.department.name if team.department else None,
            'members': members,
            'created_at': team.created_at.strftime('%Y-%m-%d %H:%M'),
        }
        
        return JsonResponse(data)
    
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=400)

@manager_required
def team_edit_json(request, team_id):
    """Get team data for editing (AJAX)"""
    try:
        team = get_object_or_404(Team, id=team_id)
        
        # Check permission (admin or team manager)
        if not (request.user.employee.user_type == 'admin' or team.manager == request.user.employee):
            return JsonResponse({'error': 'Permission denied'}, status=403)
        
        data = {
            'id': team.id,
            'name': team.name,
            'description': team.description or '',
            'capacity': team.capacity,
            'manager': team.manager.id if team.manager else '',
            'department': team.department.id if team.department else '',
            'member_count': team.members.count(),
        }
        
        return JsonResponse(data)
    
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=400)

@manager_required
@require_POST
def team_update_ajax(request, team_id):
    """Update team via AJAX"""
    try:
        team = get_object_or_404(Team, id=team_id)
        
        # Check permission (admin or team manager)
        if not (request.user.employee.user_type == 'admin' or team.manager == request.user.employee):
            return JsonResponse({
                'success': False,
                'error': 'Permission denied'
            })
        
        # Get data from request
        name = request.POST.get('name')
        description = request.POST.get('description')
        capacity = int(request.POST.get('capacity'))
        manager_id = request.POST.get('manager')
        department_id = request.POST.get('department')
        
        # Validation
        if not name:
            return JsonResponse({
                'success': False,
                'error': 'Team name is required'
            })
        
        current_members = team.members.count()
        if capacity < current_members:
            return JsonResponse({
                'success': False,
                'error': f'Capacity cannot be less than current members ({current_members})'
            })
        
        # Update team
        team.name = name
        team.description = description
        team.capacity = capacity
        
        if manager_id:
            team.manager_id = manager_id
        
        if department_id:
            team.department_id = department_id
        else:
            team.department = None
        
        team.save()
        
        return JsonResponse({
            'success': True,
            'message': f'Team "{team.name}" updated successfully!'
        })
    
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        })

@manager_required
@require_POST
def team_delete_ajax(request, team_id):
    """Delete team via AJAX"""
    try:
        team = get_object_or_404(Team, id=team_id)
        
        # Check permission (admin or team manager)
        if not (request.user.employee.user_type == 'admin' or team.manager == request.user.employee):
            return JsonResponse({
                'success': False,
                'error': 'Permission denied'
            })
        
        team_name = team.name
        team.delete()
        
        return JsonResponse({
            'success': True,
            'message': f'Team "{team_name}" deleted successfully!'
        })
    
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        })

@manager_required
def available_employees_json(request, team_id):
    """Get employees not in the team (AJAX)"""
    try:
        team = get_object_or_404(Team, id=team_id)
        
        # Check permission (admin or team manager)
        if not (request.user.employee.user_type == 'admin' or team.manager == request.user.employee):
            return JsonResponse({'error': 'Permission denied'}, status=403)
        
        # Get employees not in this team
        current_member_ids = team.members.values_list('id', flat=True)
        available_employees = Employee.objects.exclude(id__in=current_member_ids)
        
        employees_data = []
        for emp in available_employees:
            employees_data.append({
                'id': emp.id,
                'name': emp.user.get_full_name(),
                'email': emp.user.email,
                'job_title': emp.job_title or emp.get_user_type_display(),
                'department': emp.department.name if emp.department else 'No department',
                'avatar_initials': f"{emp.user.first_name[0] if emp.user.first_name else ''}{emp.user.last_name[0] if emp.user.last_name else ''}".upper(),
                'user_type': emp.get_user_type_display(),
            })
        
        return JsonResponse({
            'employees': employees_data,
            'available_count': len(employees_data),
            'current_count': team.members.count(),
            'capacity': team.capacity,
        })
    
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=400)

@manager_required
@require_POST
def team_add_members_ajax(request, team_id):
    """Add members to team via AJAX"""
    try:
        team = get_object_or_404(Team, id=team_id)
        
        # Check permission (admin or team manager)
        if not (request.user.employee.user_type == 'admin' or team.manager == request.user.employee):
            return JsonResponse({
                'success': False,
                'error': 'Permission denied'
            })
        
        data = json.loads(request.body)
        member_ids = data.get('member_ids', [])
        
        if member_ids:
            # Check capacity
            current_members = team.members.count()
            if current_members + len(member_ids) > team.capacity:
                return JsonResponse({
                    'success': False,
                    'error': f'Cannot add members: exceeds team capacity of {team.capacity}'
                })
            
            members = Employee.objects.filter(id__in=member_ids)
            team.members.add(*members)
            
            return JsonResponse({
                'success': True,
                'message': f'Added {len(members)} members to team'
            })
        
        return JsonResponse({
            'success': False,
            'error': 'No members selected'
        })
    
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        })

@manager_required
@require_POST
def team_remove_member_ajax(request, team_id):
    """Remove member from team via AJAX"""
    try:
        team = get_object_or_404(Team, id=team_id)
        
        # Check permission (admin or team manager)
        if not (request.user.employee.user_type == 'admin' or team.manager == request.user.employee):
            return JsonResponse({
                'success': False,
                'error': 'Permission denied'
            })
        
        data = json.loads(request.body)
        employee_id = data.get('employee_id')
        
        if employee_id:
            employee = get_object_or_404(Employee, id=employee_id)
            team.members.remove(employee)
            
            return JsonResponse({
                'success': True,
                'message': f'Removed {employee.user.get_full_name()} from team'
            })
        
        return JsonResponse({
            'success': False,
            'error': 'No employee specified'
        })
    
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        })

# ==================== OTHER AJAX ENDPOINTS ====================
@manager_required
@require_POST
@csrf_exempt
def assign_task_ajax(request, task_id):
    """AJAX endpoint to assign task to employee"""
    try:
        task = get_object_or_404(Task, id=task_id)
        
        # Check if manager has permission
        if task.sprint.team.manager != request.user.employee:
            return JsonResponse({'success': False, 'error': 'Permission denied'})
        
        assignee_id = request.POST.get('assignee_id')
        
        if assignee_id:
            assignee = get_object_or_404(Employee, id=assignee_id)
            task.assignee = assignee
        else:
            task.assignee = None
        
        task.save()
        
        return JsonResponse({
            'success': True,
            'assignee_name': task.assignee.user.get_full_name() if task.assignee else 'Unassigned'
        })
        
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})

@manager_required
@csrf_exempt
def get_sprint_tasks(request, sprint_id):
    """Get tasks for a specific sprint (AJAX)"""
    sprint = get_object_or_404(Sprint, id=sprint_id)
    
    # Check permission
    if sprint.team.manager != request.user.employee:
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    tasks = Task.objects.filter(sprint=sprint).select_related('assignee__user')
    
    data = {
        'sprint': {
            'id': sprint.id,
            'name': sprint.name,
            'start_date': sprint.start_date.strftime('%Y-%m-%d'),
            'end_date': sprint.end_date.strftime('%Y-%m-%d'),
            'status': sprint.status,
        },
        'tasks': [
            {
                'id': task.id,
                'title': task.title,
                'status': task.status,
                'priority': task.priority,
                'assignee': task.assignee.user.get_full_name() if task.assignee else 'Unassigned',
                'due_date': task.due_date.strftime('%Y-%m-%d') if task.due_date else None,
                'estimated_hours': float(task.estimated_hours),
            }
            for task in tasks
        ]
    }
    
    return JsonResponse(data)

@manager_required
def generate_sprint_plan(request):
    """Generate sprint plan using AI (AJAX)"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            
            # Parse request data
            project_title = data.get('projectTitle', 'New Project')
            sprint_duration = int(data.get('sprintDuration', 2))
            project_description = data.get('projectDescription', '')
            selected_teams = data.get('selectedTeams', [])
            priority = data.get('priority', 'MEDIUM')
            
            # Generate sprint plan based on requirements
            start_date = datetime.now().date()
            end_date = start_date + timedelta(weeks=sprint_duration)
            
            # Generate tasks based on project description
            tasks = []
            if 'development' in selected_teams:
                tasks.extend([
                    {'title': 'Setup development environment', 'estimated_hours': 4, 'role': 'developer'},
                    {'title': 'Implement core functionality', 'estimated_hours': 16, 'role': 'developer'},
                    {'title': 'Write unit tests', 'estimated_hours': 8, 'role': 'developer'},
                ])
            
            if 'design' in selected_teams:
                tasks.extend([
                    {'title': 'Create wireframes', 'estimated_hours': 8, 'role': 'designer'},
                    {'title': 'Design user interface', 'estimated_hours': 12, 'role': 'designer'},
                ])
            
            if 'qa' in selected_teams:
                tasks.extend([
                    {'title': 'Create test plan', 'estimated_hours': 6, 'role': 'tester'},
                    {'title': 'Execute integration tests', 'estimated_hours': 10, 'role': 'tester'},
                ])
            
            response_data = {
                'success': True,
                'sprint': {
                    'name': f'Sprint for {project_title}',
                    'duration': f'{sprint_duration} weeks',
                    'start_date': start_date.strftime('%Y-%m-%d'),
                    'end_date': end_date.strftime('%Y-%m-%d'),
                },
                'tasks': tasks,
                'total_tasks': len(tasks),
                'total_hours': sum(task['estimated_hours'] for task in tasks),
                'notes': [
                    'Ensure all team members have access to required tools',
                    'Schedule daily stand-up meetings at 10 AM',
                    'Code review required before merging to main branch',
                ]
            }
            
            return JsonResponse(response_data)
        
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)})
    
    return JsonResponse({'success': False, 'error': 'Invalid request method'})