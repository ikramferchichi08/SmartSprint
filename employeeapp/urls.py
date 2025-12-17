# employeeapp/urls.py
from django.urls import path
from django.conf import settings
from django.conf.urls.static import static
from . import views

app_name = 'employeeapp'

urlpatterns = [
    path('dashboard/', views.dashboard, name='dashboard'),
    path('tasks/', views.tasks, name='tasks'),
    path('tasks/<int:task_id>/update/', views.update_task_status, name='update_task_status'),
    path('sprints/', views.my_sprints, name='my_sprints'),
    path('profile/', views.profile, name='profile'),
    path('profile/skills/<int:skill_id>/', views.get_skill_json, name='get_skill_json'),
    path('profile/skills/<int:skill_id>/delete/', views.delete_skill_ajax, name='delete_skill_ajax'),
    path('profile/experience/add/', views.add_experience, name='add_experience'),
    path('profile/education/add/', views.add_education, name='add_education'),
    path('performance/', views.performance, name='performance'),
    path('absence/request/', views.request_absence, name='request_absence'),
]

# Ajoutez cette ligne pour servir les fichiers media pendant le développement
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)