from django.urls import path
from . import views

app_name = 'adminapp'

urlpatterns = [
    path('dashboard/', views.dashboard, name='dashboard'),
     path('employees/', views.employee_management, name='employee_management'),
    path('employees/<int:employee_id>/', views.employee_detail, name='employee_detail'),
    path('employees/<int:employee_id>/details/', views.get_employee_details, name='employee_details'),
    path('employees/<int:employee_id>/edit/', views.edit_employee, name='edit_employee'),
    path('employees/<int:employee_id>/delete/', views.delete_employee, name='delete_employee'),
   path('teams/', views.team_management, name='team_management'),
    path('teams/<int:team_id>/details/', views.get_team_details, name='team_details'),
    path('teams/<int:team_id>/edit/', views.edit_team, name='edit_team'),
    path('teams/<int:team_id>/delete/', views.delete_team, name='delete_team'),
    path('teams/<int:team_id>/available-members/', views.get_available_members, name='available_members'),
    path('performance-reviews/', views.performance_reviews, name='performance_reviews'),
]