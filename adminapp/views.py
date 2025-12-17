from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q
from core.decorators import admin_required
from core.models import (
    Employee, Department, Team, Task, Sprint, 
    PerformanceReview, Absence
)
from django.contrib.auth.models import User
from django.contrib import messages
import json
from django.http import JsonResponse
from django.db import models


@admin_required
def dashboard(request):
    # Get statistics
    total_teams = Team.objects.count()
    total_employees = Employee.objects.count()
    total_managers = Employee.objects.filter(user_type='manager').count()
    total_departments = Department.objects.count()
    
    
    # Get teams with member counts
    teams = Team.objects.annotate(
        member_count=Count('members')
    ).order_by('-created_at')[:8]
    
    context = {
        'total_teams': total_teams,
        'total_employees': total_employees,
        'total_managers': total_managers,
        'total_departments': total_departments,
        'teams': teams,
    }
    
    return render(request, 'adminapp/dashboard.html', context)

@admin_required
def employee_management(request):
    employees = Employee.objects.select_related('user', 'department', 'manager').all()
    departments = Department.objects.all()

    if request.method == 'POST':
        # Handle employee creation
        if 'create_employee' in request.POST:
            first_name = request.POST.get('first_name')
            last_name = request.POST.get('last_name')
            username = request.POST.get('username')
            email = request.POST.get('email')
            password = request.POST.get('password')
            user_type = request.POST.get('user_type')
            department_id = request.POST.get('department')
            job_title = request.POST.get('job_title')
            phone_number = request.POST.get('phone_number')
            address = request.POST.get('address')
            
            # Check if username already exists
            if User.objects.filter(username=username).exists():
                messages.error(request, f'Username "{username}" already exists')
                return redirect('adminapp:employee_management')
            
            # Check if email already exists
            if User.objects.filter(email=email).exists():
                messages.error(request, f'Email "{email}" already exists')
                return redirect('adminapp:employee_management')
            
            # Create user
            user = User.objects.create_user(
                username=username,
                email=email,
                password=password,
                first_name=first_name,
                last_name=last_name
            )
            
            # Create employee
            department = None
            if department_id:
                department = Department.objects.get(id=department_id)
            
            Employee.objects.create(
                user=user,
                user_type=user_type,
                department=department,
                job_title=job_title,
                phone_number=phone_number,
                address=address
            )
            
            messages.success(request, f'Employee {first_name} {last_name} created successfully!')
            return redirect('adminapp:employee_management')
        
        # Handle employee update
        elif 'edit_employee' in request.POST:
            employee_id = request.POST.get('employee_id')
            first_name = request.POST.get('first_name')
            last_name = request.POST.get('last_name')
            email = request.POST.get('email')
            user_type = request.POST.get('user_type')
            department_id = request.POST.get('department')
            job_title = request.POST.get('job_title')
            phone_number = request.POST.get('phone_number')
            address = request.POST.get('address')
            is_active = request.POST.get('is_active') == 'on'
            
            try:
                employee = Employee.objects.get(id=employee_id)
                user = employee.user
                
                # Update user details
                user.first_name = first_name
                user.last_name = last_name
                user.email = email
                user.save()
                
                # Update employee details
                employee.user_type = user_type
                employee.job_title = job_title
                employee.phone_number = phone_number
                employee.address = address
                employee.is_active = is_active
                
                if department_id:
                    employee.department = Department.objects.get(id=department_id)
                else:
                    employee.department = None
                
                employee.save()
                
                messages.success(request, f'Employee {first_name} {last_name} updated successfully!')
            except Employee.DoesNotExist:
                messages.error(request, 'Employee not found')
            
            return redirect('adminapp:employee_management')
        
        # Handle employee deletion
        elif 'delete_employee' in request.POST:
            employee_id = request.POST.get('employee_id')
            
            try:
                employee = Employee.objects.get(id=employee_id)
                employee_name = f"{employee.user.first_name} {employee.user.last_name}"
                employee_user = employee.user
                
                # Check if employee is a manager of any team
                if Team.objects.filter(manager=employee).exists():
                    messages.error(request, f'Cannot delete {employee_name} because they are managing teams.')
                    return redirect('adminapp:employee_management')
                
                # Check if employee has tasks assigned
                if Task.objects.filter(assignee=employee).exists():
                    messages.error(request, f'Cannot delete {employee_name} because they have assigned tasks.')
                    return redirect('adminapp:employee_management')
                
                # Delete the employee and user
                employee.delete()
                employee_user.delete()
                
                messages.success(request, f'Employee {employee_name} deleted successfully!')
            except Employee.DoesNotExist:
                messages.error(request, 'Employee not found')
            
            return redirect('adminapp:employee_management')
    
    context = {
        'employees': employees,
        'departments': departments,
    }
    
    return render(request, 'adminapp/employee_management.html', context)
@admin_required
def edit_employee(request, employee_id):
    """Edit employee view"""
    employee = get_object_or_404(Employee, id=employee_id)
    
    if request.method == 'POST':
        # Handle form submission
        try:
            employee.user.first_name = request.POST.get('first_name')
            employee.user.last_name = request.POST.get('last_name')
            employee.user.email = request.POST.get('email')
            employee.user.save()
            
            employee.user_type = request.POST.get('user_type')
            employee.job_title = request.POST.get('job_title')
            employee.phone_number = request.POST.get('phone_number')
            employee.address = request.POST.get('address')
            employee.is_active = request.POST.get('is_active') == 'on'
            
            department_id = request.POST.get('department')
            if department_id:
                employee.department = Department.objects.get(id=department_id)
            else:
                employee.department = None
            
            employee.save()
            
            messages.success(request, f'Employee {employee.user.get_full_name()} updated successfully!')
        except Exception as e:
            messages.error(request, f'Error updating employee: {str(e)}')
        
        return redirect('adminapp:employee_management')
    
    # GET request - render edit form
    context = {
        'employee': employee,
        'departments': Department.objects.all(),
    }
    return render(request, 'adminapp/edit_employee.html', context)
@admin_required
def delete_employee(request, employee_id):
    """Delete employee view"""
    employee = get_object_or_404(Employee, id=employee_id)
    
    if request.method == 'POST':
        try:
            employee_name = f"{employee.user.first_name} {employee.user.last_name}"
            employee_user = employee.user
            
            # Check if employee is a manager of any team
            if Team.objects.filter(manager=employee).exists():
                messages.error(request, f'Cannot delete {employee_name} because they are managing teams.')
                return redirect('adminapp:employee_management')
            
            # Check if employee has tasks assigned
            if Task.objects.filter(assignee=employee).exists():
                messages.error(request, f'Cannot delete {employee_name} because they have assigned tasks.')
                return redirect('adminapp:employee_management')
            
            # Check if employee is in any teams
            if employee.teams.exists():
                messages.error(request, f'Cannot delete {employee_name} because they are in teams.')
                return redirect('adminapp:employee_management')
            
            # Delete the employee and user
            employee.delete()
            employee_user.delete()
            
            messages.success(request, f'Employee {employee_name} deleted successfully!')
        except Exception as e:
            messages.error(request, f'Error deleting employee: {str(e)}')
        
        return redirect('adminapp:employee_management')
    
    # GET request - show confirmation page
    return render(request, 'adminapp/employee_confirm_delete.html', {'employee': employee})
@admin_required
def team_management(request):
    teams = Team.objects.select_related('manager', 'department').prefetch_related('members').all()
    
    if request.method == 'POST':
        if 'create_team' in request.POST:
            # Handle team creation
            name = request.POST.get('name')
            description = request.POST.get('description')
            capacity = request.POST.get('capacity')
            manager_id = request.POST.get('manager')
            department_id = request.POST.get('department')
            
            manager = None
            if manager_id:
                manager = Employee.objects.get(id=manager_id)
            
            department = None
            if department_id:
                department = Department.objects.get(id=department_id)
            
            # Create the team
            team = Team.objects.create(
                name=name,
                description=description,
                capacity=int(capacity),
                manager=manager,
                department=department
            )
            
            # Add members if provided
            member_ids = request.POST.getlist('member_ids')
            for member_id in member_ids:
                try:
                    member = Employee.objects.get(id=member_id)
                    team.members.add(member)
                except Employee.DoesNotExist:
                    pass
            
            messages.success(request, f'Team {name} created successfully!')
            
        elif 'add_members' in request.POST:
            # Handle adding members to existing team
            team_id = request.POST.get('team_id')
            employee_ids = request.POST.getlist('employee_ids')
            
            team = Team.objects.get(id=team_id)
            added_count = 0
            
            for employee_id in employee_ids:
                employee = Employee.objects.get(id=employee_id)
                if employee not in team.members.all():
                    team.members.add(employee)
                    added_count += 1
            
            messages.success(request, f'{added_count} members added to team {team.name} successfully!')
            
        elif 'remove_member' in request.POST:
            # Handle removing member from team
            team_id = request.POST.get('team_id')
            employee_id = request.POST.get('employee_id')
            
            team = Team.objects.get(id=team_id)
            employee = Employee.objects.get(id=employee_id)
            team.members.remove(employee)
            
            messages.success(request, f'Member {employee.user.get_full_name()} removed from team {team.name}')
        
        elif 'edit_team' in request.POST:
            # Handle team update
            team_id = request.POST.get('team_id')
            name = request.POST.get('name')
            description = request.POST.get('description')
            capacity = request.POST.get('capacity')
            manager_id = request.POST.get('manager')
            department_id = request.POST.get('department')
            
            team = get_object_or_404(Team, id=team_id)
            
            team.name = name
            team.description = description
            team.capacity = int(capacity)
            
            if manager_id:
                team.manager = Employee.objects.get(id=manager_id)
            else:
                team.manager = None
            
            if department_id:
                team.department = Department.objects.get(id=department_id)
            else:
                team.department = None
            
            team.save()
            messages.success(request, f'Team {name} updated successfully!')
        
        elif 'delete_team' in request.POST:
            # Handle team deletion
            team_id = request.POST.get('team_id')
            team = get_object_or_404(Team, id=team_id)
            team_name = team.name
            
            if team.members.exists():
                messages.error(request, f'Cannot delete team {team_name} because it has {team.members.count()} members.')
            else:
                team.delete()
                messages.success(request, f'Team {team_name} deleted successfully!')
        
        return redirect('adminapp:team_management')
    
    context = {
        'teams': teams,
        'employees': Employee.objects.all(),
        'departments': Department.objects.all(),
    }
    
    return render(request, 'adminapp/team_management.html', context)
def get_team_details(request, team_id):
    team = get_object_or_404(Team, id=team_id)
    members = team.members.all()
    
    data = {
        'id': team.id,
        'name': team.name,
        'description': team.description,
        'capacity': team.capacity,
        'manager': team.manager.user.get_full_name() if team.manager else 'No Manager',
        'department': team.department.name if team.department else 'No Department',
        'member_count': members.count(),
        'members': [
            {
                'id': member.id,
                'name': member.user.get_full_name(),
                'job_title': member.job_title,
                'email': member.user.email
            }
            for member in members
        ]
    }
    
    return JsonResponse(data)

@admin_required
def update_team(request):
    if request.method == 'POST':
        team_id = request.POST.get('team_id')
        name = request.POST.get('name')
        description = request.POST.get('description')
        capacity = request.POST.get('capacity')
        manager_id = request.POST.get('manager')
        department_id = request.POST.get('department')
        
        team = get_object_or_404(Team, id=team_id)
        
        team.name = name
        team.description = description
        team.capacity = capacity
        
        if manager_id:
            team.manager = Employee.objects.get(id=manager_id)
        else:
            team.manager = None
        
        if department_id:
            team.department = Department.objects.get(id=department_id)
        else:
            team.department = None
        
        team.save()
        
        return JsonResponse({'success': True})
    
    return JsonResponse({'success': False})

@admin_required
def delete_team(request, team_id):
    """Delete a team - handles both DELETE method and POST from form"""
    if request.method in ['DELETE', 'POST']:
        team = get_object_or_404(Team, id=team_id)
        team_name = team.name
        
        # Check if team has members before deleting
        if team.members.exists():
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                # AJAX request - return JSON
                return JsonResponse({
                    'success': False, 
                    'message': f'Cannot delete team {team_name} because it has {team.members.count()} members. Remove all members first.'
                })
            else:
                # Regular POST request
                messages.error(request, f'Cannot delete team {team_name} because it has members.')
                return redirect('adminapp:team_management')
        
        team.delete()
        
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            # AJAX request - return JSON
            return JsonResponse({
                'success': True, 
                'message': f'Team {team_name} deleted successfully'
            })
        else:
            # Regular POST request
            messages.success(request, f'Team {team_name} deleted successfully!')
            return redirect('adminapp:team_management')
    
    # GET request - show confirmation page
    team = get_object_or_404(Team, id=team_id)
    return render(request, 'adminapp/team_confirm_delete.html', {'team': team})

@admin_required
def performance_reviews(request):
    reviews = PerformanceReview.objects.select_related('employee__user', 'reviewer').all().order_by('-review_date')
    
    if request.method == 'POST':
        employee_id = request.POST.get('employee')
        reviewer_id = request.POST.get('reviewer')
        review_date = request.POST.get('review_date')
        score = request.POST.get('score')
        comments = request.POST.get('comments')
        strengths = request.POST.get('strengths')
        areas_for_improvement = request.POST.get('areas_for_improvement')
        
        employee = Employee.objects.get(id=employee_id)
        reviewer = User.objects.get(id=reviewer_id)
        
        PerformanceReview.objects.create(
            employee=employee,
            reviewer=reviewer,
            review_date=review_date,
            score=score,
            comments=comments,
            strengths=strengths,
            areas_for_improvement=areas_for_improvement
        )
        
        messages.success(request, 'Performance review created successfully!')
        return redirect('adminapp:performance_reviews')
    
    context = {
        'reviews': reviews,
        'employees': Employee.objects.all(),
        'users': User.objects.all(),
    }
    
    return render(request, 'adminapp/performance_reviews.html', context)

@admin_required
def reports(request):
    # Get various reports
    department_stats = Department.objects.annotate(
        employee_count=Count('employee')
    ).values('name', 'employee_count')
    
    team_stats = Team.objects.annotate(
        member_count=Count('members'),
        task_count=Count('sprints__tasks')
    ).values('name', 'member_count', 'task_count', 'capacity')
    
    employee_performance = PerformanceReview.objects.values(
        'employee__user__first_name',
        'employee__user__last_name'
    ).annotate(
        avg_score=models.Avg('score')
    ).order_by('-avg_score')[:10]
    
    context = {
        'department_stats': json.dumps(list(department_stats)),
        'team_stats': json.dumps(list(team_stats)),
        'employee_performance': employee_performance,
    }
    
    return render(request, 'adminapp/reports.html', context)
@admin_required
def get_employee_details(request, employee_id):
    """Get employee details for AJAX requests"""
    employee = get_object_or_404(Employee, id=employee_id)
    
    data = {
        'id': employee.id,
        'first_name': employee.user.first_name,
        'last_name': employee.user.last_name,
        'username': employee.user.username,
        'email': employee.user.email,
        'user_type': employee.user_type,
        'job_title': employee.job_title or '',
        'phone_number': employee.phone_number or '',
        'address': employee.address or '',
        'department': employee.department.id if employee.department else None,
        'is_active': employee.is_active,
        'created_at': employee.user.date_joined.strftime('%Y-%m-%d'),
    }
    
    return JsonResponse(data)
@admin_required
def employee_detail(request, employee_id):
    employee = get_object_or_404(Employee, id=employee_id)
    
    context = {
        'employee': employee,
        'page_title': f'Profile - {employee.user.get_full_name() or employee.user.username}'
    }
    return render(request, 'adminapp/employee_detail.html', context)
@admin_required
def get_available_members(request, team_id):
    """Get employees not in the team"""
    team = get_object_or_404(Team, id=team_id)
    current_members = team.members.all()
    
    # Employees not in the team
    available_employees = Employee.objects.exclude(id__in=current_members.values_list('id', flat=True))
    
    data = {
        'employees': [
            {
                'id': emp.id,
                'name': emp.user.get_full_name(),
                'initials': emp.user.get_full_name()[:2].upper(),
                'job_title': emp.job_title or emp.user_type.title(),
                'department': emp.department.name if emp.department else 'No Department'
            }
            for emp in available_employees
        ]
    }
    
    return JsonResponse(data)
@admin_required
def edit_team(request, team_id):
    """Edit team - handles both POST (form) and GET (AJAX)"""
    team = get_object_or_404(Team, id=team_id)
    
    if request.method == 'POST':
        # Handle form submission
        try:
            team.name = request.POST.get('name')
            team.description = request.POST.get('description')
            
            # Validate capacity
            capacity = int(request.POST.get('capacity', team.capacity))
            if capacity < team.members.count():
                raise ValueError(f'Capacity ({capacity}) cannot be less than current members ({team.members.count()})')
            team.capacity = capacity
            
            # Handle manager
            manager_id = request.POST.get('manager')
            if manager_id:
                team.manager = Employee.objects.get(id=manager_id)
            else:
                team.manager = None
                
            # Handle department
            department_id = request.POST.get('department')
            if department_id:
                team.department = Department.objects.get(id=department_id)
            else:
                team.department = None
                
            team.save()
            
            # Check if it's an AJAX request
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': True,
                    'message': f'Team {team.name} updated successfully!'
                })
            else:
                messages.success(request, f'Team {team.name} updated successfully!')
                return redirect('adminapp:team_management')
                
        except ValueError as e:
            error_msg = str(e)
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({'success': False, 'error': error_msg})
            else:
                messages.error(request, error_msg)
                return redirect('adminapp:team_management')
                
        except Exception as e:
            error_msg = f'Error updating team: {str(e)}'
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({'success': False, 'error': error_msg})
            else:
                messages.error(request, error_msg)
                return redirect('adminapp:team_management')
    
    # GET request - return JSON for AJAX or render form
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        # AJAX request for modal
        data = {
            'id': team.id,
            'name': team.name,
            'description': team.description or '',
            'capacity': team.capacity,
            'manager': team.manager.id if team.manager else None,
            'department': team.department.id if team.department else None,
            'member_count': team.members.count()
        }
        return JsonResponse(data)
    
    # Regular GET request - render edit form
    context = {
        'team': team,
        'employees': Employee.objects.filter(user_type__in=['manager', 'admin']),
        'departments': Department.objects.all(),
    }
    return render(request, 'adminapp/edit_team.html', context)