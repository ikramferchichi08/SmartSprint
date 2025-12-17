from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from core.decorators import employee_required
from core.models import (
    Employee, Task, Sprint, PerformanceReview,
    Experience, Education, EmployeeSkill, Skill, Absence,
    Team, TeamMember
)
from django.db.models import Q, Count, Sum, Avg
from django.contrib import messages
from datetime import datetime, timedelta
import json
from django.http import JsonResponse
from django.utils import timezone

# employeeapp/views.py - Complete corrected dashboard function

@employee_required
def dashboard(request):
    try:
        employee = request.user.employee
        
        # Debug logging
        import logging
        logger = logging.getLogger(__name__)
        logger.info(f"Dashboard accessed by: {employee.user.username}")
        logger.info(f"Employee ID: {employee.id}")
        
        # CORRECTION: Assurez-vous d'utiliser 'assignee' et non 'assigned_to'
        assigned_tasks = Task.objects.filter(assignee=employee)
        
        # Log des tâches
        logger.info(f"Found {assigned_tasks.count()} tasks for employee {employee.id}")
        
        total_tasks = assigned_tasks.count()
        completed_tasks = assigned_tasks.filter(status='DONE').count()
        in_progress_tasks = assigned_tasks.filter(status='IN_PROGRESS').count()
        
        # CORRECTION: Include BLOCKED status in overdue calculation
        overdue_tasks = assigned_tasks.filter(
            due_date__lt=timezone.now().date(),
            status__in=['TODO', 'IN_PROGRESS', 'REVIEW', 'BLOCKED']
        ).count()
        
        completion_rate = (completed_tasks / total_tasks * 100) if total_tasks > 0 else 0
        
        # Team and manager information - MULTIPLE METHODS TO FIND TEAM
        team = None
        team_members = []
        team_active_tasks = 0
        team_completion_rate = 0
        team_sprints_count = 0
        team_events = []
        
        # METHOD 1: Check direct team field (if Employee has team ForeignKey)
        if hasattr(employee, 'team') and employee.team:
            team = employee.team
            logger.info(f"Team via direct field: {team.name}")
        else:
            # METHOD 2: Check TeamMember model (many-to-many through)
            team_memberships = TeamMember.objects.filter(employee=employee)
            if team_memberships.exists():
                team = team_memberships.first().team
                logger.info(f"Team via TeamMember: {team.name}")
            else:
                # METHOD 3: Check teams many-to-many field
                if hasattr(employee, 'teams') and employee.teams.exists():
                    team = employee.teams.first()
                    logger.info(f"Team via teams field: {team.name}")
        
        manager = employee.manager
        
        logger.info(f"Employee team: {team}")
        logger.info(f"Employee manager: {manager}")
        
        # Get team members (exclude yourself)
        if team:
            # Try different methods to get team members
            all_team_members = []
            
            # METHOD 1: If team has employees field
            if hasattr(team, 'employees') and hasattr(team.employees, 'all'):
                all_team_members = list(team.employees.all())
                logger.info(f"Team members via employees field: {len(all_team_members)}")
            else:
                # METHOD 2: Via TeamMember model
                team_memberships = TeamMember.objects.filter(team=team).select_related('employee')
                all_team_members = [tm.employee for tm in team_memberships]
                logger.info(f"Team members via TeamMember: {len(all_team_members)}")
            
            # Exclude current employee
            team_members = [m for m in all_team_members if m.id != employee.id]
            
            logger.info(f"Team has {len(team_members)} other members")
            
            # Calculate team task statistics
            if all_team_members:
                team_member_ids = [m.id for m in all_team_members]
                team_tasks = Task.objects.filter(assignee__id__in=team_member_ids)
                team_active_tasks = team_tasks.filter(
                    status__in=['TODO', 'IN_PROGRESS', 'REVIEW', 'BLOCKED']
                ).count()
                
                team_total_tasks = team_tasks.count()
                team_completed_tasks = team_tasks.filter(status='DONE').count()
                team_completion_rate = (team_completed_tasks / team_total_tasks * 100) if team_total_tasks > 0 else 0
                
                # Count active sprints for the team
                team_sprints_count = Sprint.objects.filter(
                    team=team,
                    status='ACTIVE'
                ).count()
        
        # Get recent activity
        recent_activity = []
        
        # Get performance reviews
        performance_reviews = PerformanceReview.objects.filter(
            employee=employee
        ).order_by('-review_date')[:3]
        
        # Get assigned tasks for display - CORRECTION: Include BLOCKED tasks
        assigned_tasks_display = list(assigned_tasks.filter(
            status__in=['TODO', 'IN_PROGRESS', 'REVIEW', 'BLOCKED']
        ).order_by('due_date')[:10])
        
        logger.info(f"Displaying {len(assigned_tasks_display)} tasks in dashboard")
        
        context = {
            'employee': employee,
            'total_tasks': total_tasks,
            'completed_tasks': completed_tasks,
            'in_progress_tasks': in_progress_tasks,
            'overdue_tasks': overdue_tasks,
            'completion_rate': round(completion_rate, 1),
            'assigned_tasks': assigned_tasks_display,
            'recent_activity': recent_activity,
            'performance_reviews': performance_reviews,
            
            # Team and manager context
            'team': team,
            'manager': manager,
            'team_members': team_members,
            'team_active_tasks': team_active_tasks,
            'team_completion_rate': round(team_completion_rate, 1),
            'team_sprints_count': team_sprints_count,
            'team_events': team_events,
        }
        
        # Debug: afficher le contexte
        print("\n=== CONTEXT SENT TO TEMPLATE ===")
        print(f"Total tasks: {total_tasks}")
        print(f"Tasks to display: {len(assigned_tasks_display)}")
        print(f"Team: {team}")
        print(f"Manager: {manager}")
        print(f"Team members: {len(team_members)}")
        
        return render(request, 'employeeapp/dashboard.html', context)
        
    except Exception as e:
        import traceback
        print(f"\n=== ERROR IN DASHBOARD VIEW ===")
        print(f"Error: {str(e)}")
        print(f"Traceback: {traceback.format_exc()}")
        raise

@employee_required
def tasks(request):
    employee = request.user.employee
    
    # Get tasks with filtering
    status_filter = request.GET.get('status', '')
    priority_filter = request.GET.get('priority', '')
    search_query = request.GET.get('search', '')
    
    # CORRECTION: Utilisez assignee au lieu de assigned_to
    tasks_qs = Task.objects.filter(assignee=employee).select_related('sprint__team')
    
    if status_filter:
        tasks_qs = tasks_qs.filter(status=status_filter)
    
    if priority_filter:
        tasks_qs = tasks_qs.filter(priority=priority_filter)
    
    if search_query:
        tasks_qs = tasks_qs.filter(
            Q(title__icontains=search_query) |
            Q(description__icontains=search_query)
        )
    
    # Sort tasks
    sort_by = request.GET.get('sort_by', 'due_date')
    if sort_by == 'priority':
        tasks_qs = tasks_qs.order_by('-priority', 'due_date')
    elif sort_by == 'created':
        tasks_qs = tasks_qs.order_by('-created_at')
    else:
        tasks_qs = tasks_qs.order_by('due_date')
    
    # Calculate statistics
    total_tasks = Task.objects.filter(assignee=employee).count()
    
    # Tasks by status
    tasks_by_status = {}
    for status_code, status_name in Task.STATUS_CHOICES:
        tasks_by_status[status_code] = Task.objects.filter(
            assignee=employee,
            status=status_code
        ).count()
    
    # Calculate percentages
    status_percentages = {}
    if total_tasks > 0:
        for status_code in tasks_by_status:
            status_percentages[status_code] = (tasks_by_status[status_code] / total_tasks) * 100
    
    # Time tracking statistics
    total_estimated_hours = Task.objects.filter(assignee=employee).aggregate(
        total=Sum('estimated_hours')
    )['total'] or 0
    
    total_actual_hours = Task.objects.filter(assignee=employee).aggregate(
        total=Sum('actual_hours')
    )['total'] or 0
    
    remaining_hours = float(total_estimated_hours) - float(total_actual_hours)
    
    completion_percentage = 0
    if total_estimated_hours > 0:
        completion_percentage = (float(total_actual_hours) / float(total_estimated_hours)) * 100
    
    # Add is_overdue property to each task
    today = datetime.now().date()
    tasks_list = list(tasks_qs)
    for task in tasks_list:
        task.is_overdue = False
        if task.due_date and task.due_date < today and task.status not in ['DONE', 'BLOCKED']:
            task.is_overdue = True
    
    context = {
        'tasks': tasks_list,
        'status_filter': status_filter,
        'priority_filter': priority_filter,
        'search_query': search_query,
        'sort_by': sort_by,
        'tasks_by_status': tasks_by_status,
        'status_choices': Task.STATUS_CHOICES,
        'status_percentages': status_percentages,
        'total_tasks': total_tasks,
        'total_estimated_hours': total_estimated_hours,
        'total_actual_hours': total_actual_hours,
        'remaining_hours': remaining_hours,
        'completion_percentage': round(completion_percentage, 1),
    }
    
    return render(request, 'employeeapp/tasks.html', context)


@employee_required
def update_task_status(request, task_id):
    if request.method == 'POST':
        task = get_object_or_404(Task, id=task_id, assignee=request.user.employee)
        status = request.POST.get('status')
        actual_hours = request.POST.get('actual_hours')
        comments = request.POST.get('comments', '')
        
        if status in dict(Task.STATUS_CHOICES):
            task.status = status
        
        if actual_hours:
            try:
                task.actual_hours = float(actual_hours)
            except ValueError:
                pass
        
        task.save()
        
        messages.success(request, f'Task "{task.title}" updated successfully!')
    
    return redirect('employeeapp:tasks')


@employee_required
def profile(request):
    employee = request.user.employee
    
    if request.method == 'POST':
        # Check what action is being performed
        if 'add_skill' in request.POST:
            try:
                skill_name = request.POST.get('skill_name', '').strip()
                proficiency = request.POST.get('proficiency', 'BEGINNER')
                years_experience = float(request.POST.get('years_experience', 0))
                
                skill, created = Skill.objects.get_or_create(
                    name__iexact=skill_name,
                    defaults={'name': skill_name}
                )
                
                employee_skill, created = EmployeeSkill.objects.get_or_create(
                    employee=employee,
                    skill=skill,
                    defaults={
                        'proficiency': proficiency,
                        'years_of_experience': years_experience
                    }
                )
                
                if not created:
                    employee_skill.proficiency = proficiency
                    employee_skill.years_of_experience = years_experience
                    employee_skill.save()
                
                messages.success(request, f'Skill "{skill.name}" added successfully!')
            
            except Exception as e:
                messages.error(request, f'Error adding skill: {str(e)}')
        
        elif 'edit_skill' in request.POST:
            try:
                skill_id = request.POST.get('skill_id')
                proficiency = request.POST.get('proficiency')
                years_experience = float(request.POST.get('years_experience', 0))
                
                employee_skill = get_object_or_404(EmployeeSkill, id=skill_id, employee=employee)
                employee_skill.proficiency = proficiency
                employee_skill.years_of_experience = years_experience
                employee_skill.save()
                
                messages.success(request, 'Skill updated successfully!')
            
            except Exception as e:
                messages.error(request, f'Error updating skill: {str(e)}')
        
        elif 'delete_skill' in request.POST:
            try:
                skill_id = request.POST.get('skill_id')
                employee_skill = get_object_or_404(EmployeeSkill, id=skill_id, employee=employee)
                skill_name = employee_skill.skill.name
                employee_skill.delete()
                
                messages.success(request, f'Skill "{skill_name}" deleted successfully!')
            
            except Exception as e:
                messages.error(request, f'Error deleting skill: {str(e)}')
        
        elif 'update_profile' in request.POST:
            try:
                employee.job_title = request.POST.get('job_title', employee.job_title)
                employee.address = request.POST.get('address', employee.address)
                employee.phone_number = request.POST.get('phone_number', employee.phone_number)
                employee.bio = request.POST.get('bio', employee.bio)
                employee.profile_completed = True
                employee.save()
                
                user = request.user
                user.first_name = request.POST.get('first_name', user.first_name)
                user.last_name = request.POST.get('last_name', user.last_name)
                user.email = request.POST.get('email', user.email)
                user.save()
                
                messages.success(request, 'Profile updated successfully!')
            
            except Exception as e:
                messages.error(request, f'Error updating profile: {str(e)}')
        
        return redirect('employeeapp:profile')
    
    skills = EmployeeSkill.objects.filter(employee=employee).select_related('skill')
    experiences = Experience.objects.filter(employee=employee)
    educations = Education.objects.filter(employee=employee)
    
    for skill in skills:
        max_experience = 20
        skill.experience_percentage = min(100, (skill.years_of_experience / max_experience) * 100)
    
    context = {
        'employee': employee,
        'skills': skills,
        'experiences': experiences,
        'educations': educations,
        'skill_proficiency_choices': EmployeeSkill.PROFICIENCY_CHOICES,
    }
    
    return render(request, 'employeeapp/profile.html', context)


# AJAX endpoints for skills
@employee_required
def get_skill_json(request, skill_id):
    try:
        employee_skill = get_object_or_404(EmployeeSkill, id=skill_id, employee=request.user.employee)
        
        data = {
            'id': employee_skill.id,
            'skill_name': employee_skill.skill.name,
            'proficiency': employee_skill.proficiency,
            'years_of_experience': float(employee_skill.years_of_experience),
        }
        
        return JsonResponse(data)
    
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=400)


@employee_required
@login_required
def delete_skill_ajax(request, skill_id):
    if request.method == 'POST':
        try:
            employee_skill = get_object_or_404(EmployeeSkill, id=skill_id, employee=request.user.employee)
            skill_name = employee_skill.skill.name
            employee_skill.delete()
            
            return JsonResponse({
                'success': True,
                'message': f'Skill "{skill_name}" deleted successfully!'
            })
        
        except Exception as e:
            return JsonResponse({
                'success': False,
                'error': str(e)
            })
    
    return JsonResponse({'success': False, 'error': 'Invalid request method'})


@employee_required
def add_experience(request):
    if request.method == 'POST':
        employee = request.user.employee
        
        experience = Experience.objects.create(
            employee=employee,
            title=request.POST.get('title'),
            company=request.POST.get('company'),
            start_date=request.POST.get('start_date'),
            end_date=request.POST.get('end_date') or None,
            currently_working=request.POST.get('currently_working') == 'on',
            description=request.POST.get('description', '')
        )
        
        messages.success(request, 'Experience added successfully!')
    
    return redirect('employeeapp:profile')


@employee_required
def add_education(request):
    if request.method == 'POST':
        employee = request.user.employee
        
        education = Education.objects.create(
            employee=employee,
            institution=request.POST.get('institution'),
            degree=request.POST.get('degree'),
            field_of_study=request.POST.get('field_of_study'),
            start_date=request.POST.get('start_date'),
            end_date=request.POST.get('end_date') or None,
            currently_studying=request.POST.get('currently_studying') == 'on',
        )
        
        messages.success(request, 'Education added successfully!')
    
    return redirect('employeeapp:profile')


@employee_required
def performance(request):
    employee = request.user.employee
    
    reviews = PerformanceReview.objects.filter(employee=employee).order_by('-review_date')
    
    avg_score = reviews.aggregate(avg=Avg('score'))['avg'] or 0
    
    assigned_tasks = Task.objects.filter(assignee=employee)
    completed_tasks = assigned_tasks.filter(status='DONE').count()
    total_tasks = assigned_tasks.count()
    
    completion_rate = 0
    if total_tasks > 0:
        completion_rate = round((completed_tasks / total_tasks) * 100, 1)
    
    skills = EmployeeSkill.objects.filter(employee=employee).select_related('skill')
    
    context = {
        'reviews': reviews,
        'avg_score': round(avg_score * 100, 1),
        'completion_rate': completion_rate,
        'skills': skills,
        'total_tasks': total_tasks,
        'completed_tasks': completed_tasks,
    }
    
    return render(request, 'employeeapp/performance.html', context)


@employee_required
def request_absence(request):
    if request.method == 'POST':
        employee = request.user.employee
        
        absence = Absence.objects.create(
            employee=employee,
            absence_type=request.POST.get('absence_type'),
            start_date=request.POST.get('start_date'),
            end_date=request.POST.get('end_date'),
            reason=request.POST.get('reason'),
            details=request.POST.get('details', ''),
            auto_reassign_tasks=request.POST.get('auto_reassign_tasks') == 'on',
            notify_team=request.POST.get('notify_team') == 'on',
        )
        
        messages.success(request, 'Absence request submitted successfully!')
        return redirect('employeeapp:dashboard')
    
    return render(request, 'employeeapp/request_absence.html')


@employee_required
def calendar(request):
    employee = request.user.employee
    today = datetime.now().date()
    
    tasks_with_dates = Task.objects.filter(
        assignee=employee,
        due_date__isnull=False
    ).select_related('sprint')
    
    absences = Absence.objects.filter(
        employee=employee,
        status='APPROVED'
    )
    
    today_events_count = tasks_with_dates.filter(due_date=today).count()
    
    start_of_week = today - timedelta(days=today.weekday())
    end_of_week = start_of_week + timedelta(days=6)
    week_events_count = tasks_with_dates.filter(
        due_date__range=[start_of_week, end_of_week]
    ).count()
    
    upcoming_deadlines = tasks_with_dates.filter(
        due_date__gt=today,
        due_date__lte=today + timedelta(days=7),
        status__in=['TODO', 'IN_PROGRESS']
    )
    upcoming_deadlines_count = upcoming_deadlines.count()
    
    todays_tasks = tasks_with_dates.filter(due_date=today)
    todays_events = []
    for task in todays_tasks:
        todays_events.append({
            'type': 'task',
            'title': task.title,
            'start_time': '09:00',
            'description': task.description or f'Task: {task.title}',
            'status': task.status,
        })
    
    upcoming_tasks = tasks_with_dates.filter(
        due_date__gt=today,
        due_date__lte=today + timedelta(days=5)
    ).order_by('due_date')[:5]
    
    upcoming_events = []
    for task in upcoming_tasks:
        upcoming_events.append({
            'type': 'task',
            'title': task.title,
            'date': task.due_date,
            'start_time': '09:00',
            'end_time': '17:00',
            'status': task.status,
        })
    
    upcoming_absences = absences.filter(
        start_date__lte=today + timedelta(days=5),
        end_date__gte=today
    )[:3]
    
    for absence in upcoming_absences:
        upcoming_events.append({
            'type': 'vacation',
            'title': f'{absence.get_absence_type_display()} Leave',
            'date': absence.start_date,
            'start_time': '00:00',
            'end_time': '23:59',
        })
    
    calendar_events = []
    
    for task in tasks_with_dates:
        calendar_events.append({
            'id': f'task_{task.id}',
            'title': task.title,
            'start': task.due_date.isoformat(),
            'color': get_task_color(task.status),
            'type': 'task',
            'status': task.status,
            'priority': task.priority,
            'description': task.description or '',
        })
    
    for absence in absences:
        calendar_events.append({
            'id': f'absence_{absence.id}',
            'title': f"{absence.get_absence_type_display()} Leave",
            'start': absence.start_date.isoformat(),
            'end': (absence.end_date + timedelta(days=1)).isoformat() if absence.end_date else None,
            'color': '#ffcc00',
            'type': 'absence',
            'description': absence.reason or '',
        })
    
    if request.method == 'POST':
        if 'add_event' in request.POST:
            title = request.POST.get('title')
            start_datetime = request.POST.get('start_datetime')
            end_datetime = request.POST.get('end_datetime')
            event_type = request.POST.get('event_type')
            description = request.POST.get('description', '')
            location = request.POST.get('location', '')
            
            if event_type == 'task':
                Task.objects.create(
                    title=title,
                    description=description,
                    assignee=employee,
                    due_date=start_datetime.split('T')[0] if start_datetime else today,
                    status='TODO',
                    priority='MEDIUM',
                    estimated_hours=1,
                )
                messages.success(request, 'Personal task added to calendar!')
            elif event_type in ['meeting', 'personal']:
                messages.success(request, 'Event added to calendar!')
        
        return redirect('employeeapp:calendar')
    
    context = {
        'calendar_events': calendar_events,
        'today_events_count': today_events_count,
        'week_events_count': week_events_count,
        'upcoming_deadlines_count': upcoming_deadlines_count,
        'meetings_count': 0,
        'upcoming_events': upcoming_events,
        'todays_events': todays_events,
    }
    
    return render(request, 'employeeapp/calendar.html', context)


def get_task_color(status):
    if status == 'DONE':
        return '#4caf50'
    elif status == 'IN_PROGRESS':
        return '#2196f3'
    elif status == 'TODO':
        return '#ff9800'
    elif status == 'BLOCKED':
        return '#f44336'
    elif status == 'REVIEW':
        return '#9c27b0'
    else:
        return '#757575'


@employee_required
def my_sprints(request):
    employee = request.user.employee
    
    sprint_ids = Task.objects.filter(assignee=employee).values_list('sprint_id', flat=True).distinct()
    sprints_via_tasks = Sprint.objects.filter(id__in=sprint_ids).select_related('team')
    
    team_ids = employee.teams.values_list('id', flat=True)
    sprints_via_teams = Sprint.objects.filter(team_id__in=team_ids).select_related('team')
    
    all_sprint_ids = set(sprints_via_tasks.values_list('id', flat=True)) | \
                     set(sprints_via_teams.values_list('id', flat=True))
    
    sprints = Sprint.objects.filter(id__in=all_sprint_ids).select_related('team').order_by('-start_date')
    
    sprints_with_stats = []
    for sprint in sprints:
        sprint_tasks = Task.objects.filter(sprint=sprint, assignee=employee)
        total_tasks = sprint_tasks.count()
        completed_tasks = sprint_tasks.filter(status='DONE').count()
        
        completion_rate = 0
        if total_tasks > 0:
            completion_rate = round((completed_tasks / total_tasks) * 100, 1)
        
        sprints_with_stats.append({
            'sprint': sprint,
            'total_tasks': total_tasks,
            'completed_tasks': completed_tasks,
            'completion_rate': completion_rate,
            'my_tasks': sprint_tasks[:5]
        })
    
    context = {
        'sprints_with_stats': sprints_with_stats,
        'total_sprints': len(sprints_with_stats),
    }
    
    return render(request, 'employeeapp/my_sprints.html', context)