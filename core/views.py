from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .decorators import admin_required, manager_required, employee_required
from .models import Employee

def login_view(request):
    # Si l'utilisateur est déjà connecté
    if request.user.is_authenticated:
        # Vérifier s'il a un employee
        if hasattr(request.user, 'employee'):
            # User has employee profile, redirect based on type
            employee = request.user.employee
            if employee.user_type == 'admin':
                return redirect('adminapp:dashboard')
            elif employee.user_type == 'manager':
                return redirect('managerapp:dashboard')
            elif employee.user_type == 'employee':
                return redirect('employeeapp:dashboard')
            else:
                # Unknown user type, logout and show error
                logout(request)
                messages.error(request, "Invalid user type. Please contact administrator.")
        else:
            # User has no employee profile, logout and show error
            logout(request)
            messages.error(request, "Your account has no employee profile. Please contact administrator.")
            return redirect('core:login')
    
    # Si formulaire envoyé
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        
        if user is not None:
            login(request, user)

            # Log activity
            # ActivityLog.objects.create(
              #   action_type='LOGIN',
              #   user=user,
              #   details=f'User {username} logged in',
             #    ip_address=request.META.get('REMOTE_ADDR')
            # )

            # Vérifier employee
            if hasattr(user, 'employee'):
                employee = user.employee
                if employee.user_type == 'admin':
                    return redirect('adminapp:dashboard')
                elif employee.user_type == 'manager':
                    return redirect('managerapp:dashboard')
                elif employee.user_type == 'employee':
                    return redirect('employeeapp:dashboard')
                else:
                    messages.error(request, "Invalid user type. Please contact administrator.")
                    logout(request)
                    return redirect('core:login')
            else:
                logout(request)
                messages.error(request, "No employee profile found for your account.")
                return redirect('core:login')

        else:
            messages.error(request, 'Invalid username or password.')

    # IMPORTANT : toujours retourner une réponse ici
    return render(request, 'core/login.html')
def logout_view(request):
    logout(request)
    return redirect('core:login')


@login_required
def login_redirect(request):
    """Redirect users based on their employee type - FIXED VERSION"""
    try:
        # Check if user has employee profile
        if not hasattr(request.user, 'employee'):
            messages.error(request, 'Employee profile not found. Please contact administrator.')
            logout(request)
            return redirect('core:login')
        
        employee = request.user.employee
        
        if employee.user_type == 'admin':
            return redirect('adminapp:dashboard')
        elif employee.user_type == 'manager':
            return redirect('managerapp:dashboard')
        elif employee.user_type == 'employee':
            return redirect('employeeapp:dashboard')
        else:
            messages.error(request, 'Invalid user type. Please contact administrator.')
            logout(request)
            return redirect('core:login')

    except Exception as e:
        messages.error(request, f'Unexpected error: {e}')
        logout(request)
        return redirect('core:login')