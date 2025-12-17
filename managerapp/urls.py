from django.urls import path
from . import views

app_name = 'managerapp'

urlpatterns = [
    # Dashboard
    path('', views.dashboard, name='dashboard'),
    
    # Profile
    path('profile/', views.profile_view, name='profile'),
    path('profile/update/', views.profile_update, name='profile_update'),  # ADD THIS LINE
    
    # Project Management (Single Page)
    path('project-management/', views.project_management, name='project_management'),
    path('projects/create/', views.project_create_ajax, name='project_create_ajax'),
    path('projects/<int:project_id>/update/', views.project_update_ajax, name='project_update_ajax'),
    path('projects/<int:project_id>/delete/', views.project_delete_ajax, name='project_delete_ajax'),
    path('projects/<int:project_id>/details/', views.project_details_json, name='project_details_json'),
    path('projects/<int:project_id>/json/', views.project_json, name='project_json'),
    
    # Sprints
    path('sprint-planning/', views.sprint_planning, name='sprint_planning'),
    path('sprint/<int:sprint_id>/', views.sprint_detail, name='sprint_detail'),
    path('sprint/<int:sprint_id>/update/', views.sprint_update, name='sprint_update'),
    path('sprint/<int:sprint_id>/delete/', views.sprint_delete, name='sprint_delete'),
    path('sprint/<int:sprint_id>/tasks/', views.get_sprint_tasks, name='sprint_tasks'),
    
    # Tasks
    path('task-management/', views.task_management, name='task_management'),
    path('tasks/<int:task_id>/update/', views.task_update, name='task_update'),
    path('tasks/<int:task_id>/delete/', views.task_delete, name='task_delete'),
    path('task/<int:task_id>/assign/', views.assign_task_ajax, name='assign_task'),
    
    # Team management URLs
    path('teams/', views.all_teams, name='all_teams'),
    path('teams/<int:team_id>/details/', views.team_details_json, name='team_details_json'),
    path('teams/<int:team_id>/edit/', views.team_edit_json, name='team_edit_json'),
    path('teams/<int:team_id>/update/', views.team_update_ajax, name='team_update_ajax'),
    path('teams/<int:team_id>/delete/', views.team_delete_ajax, name='team_delete_ajax'),
    path('teams/<int:team_id>/available-employees/', views.available_employees_json, name='available_employees_json'),
    path('all-employees/', views.all_employees, name='all_employees'),
    
    # AI Tools
    path('generate-sprint-plan/', views.generate_sprint_plan, name='generate_sprint_plan'),
]