from functools import wraps
from django.shortcuts import redirect
from django.contrib import messages
from .models import College, Laboratory, Equipment, Booking, Maintenance, Department

def role_required(*roles):
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped_view(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect('login')
            if request.user.is_superuser or request.user.is_super_admin():
                return view_func(request, *args, **kwargs)
            if request.user.role in roles or (request.user.role == 'ADMIN' and 'COLLEGE_ADMIN' in roles):
                return view_func(request, *args, **kwargs)
            messages.error(request, "Access denied: You do not have permission for this section.")
            return redirect('dashboard')
        return _wrapped_view
    return decorator

def super_admin_required(view_func):
    return role_required('SUPER_ADMIN')(view_func)

def college_admin_required(view_func):
    return role_required('SUPER_ADMIN', 'COLLEGE_ADMIN')(view_func)

def lab_manager_required(view_func):
    return role_required('SUPER_ADMIN', 'COLLEGE_ADMIN', 'LAB_MANAGER')(view_func)

def student_required(view_func):
    return role_required('STUDENT')(view_func)


# Queryset Isolation Helpers
def get_scoped_colleges(user):
    if user.is_super_admin() or user.is_student():
        return College.objects.filter(is_active=True)
    elif user.college:
        return College.objects.filter(id=user.college.id)
    return College.objects.none()

def get_scoped_labs(user):
    if user.is_super_admin() or user.is_student():
        return Laboratory.objects.all()
    elif user.is_college_admin() and user.college:
        return Laboratory.objects.filter(college=user.college)
    elif user.is_lab_manager():
        return Laboratory.objects.filter(manager=user)
    elif user.college:
        return Laboratory.objects.filter(college=user.college)
    return Laboratory.objects.none()

def get_scoped_equipment(user):
    labs = get_scoped_labs(user)
    return Equipment.objects.filter(laboratory__in=labs)

def get_scoped_bookings(user):
    if user.is_super_admin():
        return Booking.objects.all()
    elif user.is_college_admin() and user.college:
        return Booking.objects.filter(college=user.college)
    elif user.is_lab_manager():
        return Booking.objects.filter(laboratory__manager=user)
    elif user.is_student():
        return Booking.objects.filter(student=user)
    return Booking.objects.none()

def get_scoped_maintenance(user):
    if user.is_super_admin():
        return Maintenance.objects.all()
    elif user.is_college_admin() and user.college:
        return Maintenance.objects.filter(equipment__laboratory__college=user.college)
    elif user.is_lab_manager():
        return Maintenance.objects.filter(equipment__laboratory__manager=user)
    return Maintenance.objects.none()
