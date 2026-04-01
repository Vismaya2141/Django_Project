from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect

def hr_required(function):
    def wrap(request, *args, **kwargs):
        if request.user.is_authenticated and request.user.role == 'HR':
            return function(request, *args, **kwargs)
        elif request.user.is_authenticated:
            return redirect('employee_dashboard')
        else:
            return redirect('login')
    wrap.__doc__ = function.__doc__
    wrap.__name__ = function.__name__
    return wrap

def employee_required(function):
    def wrap(request, *args, **kwargs):
        if request.user.is_authenticated and request.user.role == 'EMP':
            return function(request, *args, **kwargs)
        elif request.user.is_authenticated:
            return redirect('admin_dashboard')
        else:
            return redirect('login')
    wrap.__doc__ = function.__doc__
    wrap.__name__ = function.__name__
    return wrap
