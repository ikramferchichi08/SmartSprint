from django.http import HttpResponseForbidden
from functools import wraps
from django.shortcuts import redirect

def admin_required(view_func):
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('core:login')
        try:
            employee = request.user.employee
            if employee.user_type != 'admin':
                return HttpResponseForbidden("You don't have permission to access this page.")
        except:
            return HttpResponseForbidden("You don't have permission to access this page.")
        return view_func(request, *args, **kwargs)
    return _wrapped_view

def manager_required(view_func):
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('core:login')
        try:
            employee = request.user.employee
            if employee.user_type not in ['admin', 'manager']:
                return HttpResponseForbidden("You don't have permission to access this page.")
        except:
            return HttpResponseForbidden("You don't have permission to access this page.")
        return view_func(request, *args, **kwargs)
    return _wrapped_view

def employee_required(view_func):
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('login')
        
        if not hasattr(request.user, 'employee'):
            # Redirect to appropriate page if user is not an employee
            return redirect('home')
        
        return view_func(request, *args, **kwargs)
    return _wrapped_view