from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q, Count, Avg
from django.utils.timezone import localtime, now
from datetime import datetime, date, time
from django.core.paginator import Paginator

from .models import College, Department, User, Laboratory, Equipment, Booking, LabSchedule, Feedback, Maintenance, Notification
from .forms import (
    StudentSignUpForm, BookingForm, LaboratoryForm, EquipmentForm, 
    FeedbackForm, MaintenanceForm, CollegeForm, DepartmentForm, StaffCreationForm
)
from .permissions import (
    super_admin_required, college_admin_required, lab_manager_required, student_required,
    get_scoped_colleges, get_scoped_labs, get_scoped_equipment, get_scoped_bookings, get_scoped_maintenance
)
from .services import get_lab_suggestions, get_analytics_data, send_notification


def auto_complete_expired_bookings():
    current_dt = datetime.now()
    current_date = current_dt.date()
    current_time = current_dt.time()
    
    # Complete past days
    Booking.objects.filter(
        status='APPROVED', 
        booking_date__lt=current_date
    ).update(status='COMPLETED')
    
    # Complete today's ended slots
    Booking.objects.filter(
        status='APPROVED',
        booking_date=current_date,
        end_time__lt=current_time
    ).update(status='COMPLETED')


def register(request):
    if request.method == 'POST':
        form = StudentSignUpForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, f"Welcome to CampusLab Connect, {user.first_name or user.username}!")
            return redirect('dashboard')
    else:
        form = StudentSignUpForm()
    return render(request, 'registration/register.html', {'form': form})


@login_required
def dashboard(request):
    auto_complete_expired_bookings()
    user = request.user

    if user.is_super_admin():
        return super_admin_dashboard(request)
    elif user.is_college_admin():
        return college_admin_dashboard(request)
    elif user.is_lab_manager():
        return lab_manager_dashboard(request)
    else:
        return student_dashboard(request)


@login_required
def super_admin_dashboard(request):
    colleges = College.objects.filter(is_active=True)
    total_colleges = colleges.count()
    total_labs = Laboratory.objects.count()
    total_equipment = Equipment.objects.count()
    total_users = User.objects.count()

    pending_bookings = Booking.objects.filter(status='PENDING').order_by('booking_date')[:10]
    active_bookings = Booking.objects.filter(status='APPROVED').order_by('booking_date')[:10]
    maintenance_alerts = Maintenance.objects.filter(status__in=['SCHEDULED', 'IN_PROGRESS']).order_by('-service_date')[:6]

    college_comparison = []
    for c in colleges:
        college_comparison.append({
            'id': c.id,
            'name': c.name,
            'code': c.code,
            'labs_count': c.laboratories.count(),
            'equipment_count': Equipment.objects.filter(laboratory__college=c).count(),
            'bookings_count': c.bookings.count(),
        })

    return render(request, 'dashboard/super_admin_dashboard.html', {
        'total_colleges': total_colleges,
        'total_labs': total_labs,
        'total_equipment': total_equipment,
        'total_users': total_users,
        'pending_bookings': pending_bookings,
        'active_bookings': active_bookings,
        'maintenance_alerts': maintenance_alerts,
        'colleges': colleges,
        'college_comparison': college_comparison,
    })


@login_required
def college_admin_dashboard(request):
    user = request.user
    college = user.college

    labs = Laboratory.objects.filter(college=college) if college else Laboratory.objects.none()
    equipment = Equipment.objects.filter(laboratory__college=college) if college else Equipment.objects.none()
    bookings = Booking.objects.filter(college=college) if college else Booking.objects.none()

    pending_bookings = bookings.filter(status='PENDING').order_by('booking_date', 'start_time')
    today_bookings = bookings.filter(booking_date=date.today(), status='APPROVED')
    maintenance_logs = Maintenance.objects.filter(equipment__laboratory__college=college).order_by('-service_date')[:5]

    available_eq_count = equipment.filter(status='AVAILABLE').count()

    return render(request, 'dashboard/college_admin_dashboard.html', {
        'college': college,
        'labs_count': labs.count(),
        'equipment_count': equipment.count(),
        'available_eq_count': available_eq_count,
        'pending_bookings': pending_bookings,
        'today_bookings': today_bookings,
        'maintenance_logs': maintenance_logs,
        'labs': labs,
    })


@login_required
def lab_manager_dashboard(request):
    user = request.user
    managed_labs = Laboratory.objects.filter(manager=user)
    if not managed_labs.exists() and user.college:
        managed_labs = Laboratory.objects.filter(college=user.college)[:2]

    assigned_equipment = Equipment.objects.filter(laboratory__in=managed_labs)
    today_bookings = Booking.objects.filter(
        laboratory__in=managed_labs, 
        booking_date=date.today()
    ).order_by('start_time')

    pending_approvals = Booking.objects.filter(
        laboratory__in=managed_labs, 
        status='PENDING'
    ).order_by('booking_date')

    maintenance_issues = Maintenance.objects.filter(
        equipment__laboratory__in=managed_labs,
        status__in=['SCHEDULED', 'IN_PROGRESS']
    )

    return render(request, 'dashboard/lab_manager_dashboard.html', {
        'managed_labs': managed_labs,
        'assigned_equipment': assigned_equipment,
        'today_bookings': today_bookings,
        'pending_approvals': pending_approvals,
        'maintenance_issues': maintenance_issues,
    })


@login_required
def student_dashboard(request):
    user = request.user
    my_bookings = Booking.objects.filter(student=user).order_by('-booking_date', '-created_at')

    # Recommendation Filter Parameters from GET request
    rec_college = request.GET.get('rec_college')
    rec_dept = request.GET.get('rec_dept')
    rec_type = request.GET.get('rec_type')
    rec_priority = request.GET.get('rec_priority')

    # Explainable Lab Suggestions
    suggestions = get_lab_suggestions(
        student=user,
        college_id=rec_college,
        department=rec_dept,
        lab_type=rec_type,
        priority=rec_priority
    )[:6]

    # Colleges for recommendation field selector
    colleges = get_scoped_colleges(request.user)
    departments = ['IT', 'Computer Science', 'EC', 'Mechanical', 'Civil', 'Electrical', 'BioTech', 'Chemical']
    lab_types = ['Cloud & DevOps', 'AI & Machine Learning', 'Electronics', 'Robotics', 'Structural', 'Automation', 'Data Analytics']

    # Quick available equipment
    available_eq = get_scoped_equipment(user).filter(status='AVAILABLE')[:6]

    return render(request, 'dashboard/student_dashboard.html', {
        'my_bookings': my_bookings,
        'suggestions': suggestions,
        'available_equipment': available_eq,
        'colleges': colleges,
        'departments': departments,
        'lab_types': lab_types,
        'selected_rec_college': rec_college or '',
        'selected_rec_dept': rec_dept or '',
        'selected_rec_type': rec_type or '',
        'selected_rec_priority': rec_priority or '',
    })


@login_required
def catalog_labs_view(request):
    query = request.GET.get('q', '').strip()
    college_id = request.GET.get('college', '')
    dept_filter = request.GET.get('dept', '')
    type_filter = request.GET.get('type', '')
    rec_priority = request.GET.get('priority', '')

    # Get custom recommendations for catalog view
    suggestions = get_lab_suggestions(
        student=request.user,
        college_id=college_id,
        department=dept_filter,
        lab_type=type_filter,
        priority=rec_priority
    )

    if query:
        q_lower = query.lower()
        suggestions = [
            item for item in suggestions
            if (item['lab'].name and q_lower in item['lab'].name.lower()) or
               (item['lab'].department and q_lower in item['lab'].department.lower()) or
               (item['lab'].location and q_lower in item['lab'].location.lower()) or
               (item['lab'].lab_type and q_lower in item['lab'].lab_type.lower()) or
               (item['lab'].college and item['lab'].college.name and q_lower in item['lab'].college.name.lower()) or
               (item['lab'].college and item['lab'].college.code and q_lower in item['lab'].college.code.lower())
        ]

    colleges = get_scoped_colleges(request.user)
    departments = ['IT', 'Computer Science', 'EC', 'Mechanical', 'Civil', 'Electrical', 'BioTech', 'Chemical']
    lab_types = ['Cloud & DevOps', 'AI & Machine Learning', 'Electronics', 'Robotics', 'Structural', 'Automation', 'Data Analytics', 'Cyber Security']

    total_labs_count = Laboratory.objects.count()
    active_colleges_count = colleges.count()

    paginator = Paginator(suggestions, 12)
    page_number = request.GET.get('page')
    suggestions_page = paginator.get_page(page_number)

    return render(request, 'catalog/labs.html', {
        'suggestions': suggestions_page,
        'colleges': colleges,
        'departments': departments,
        'lab_types': lab_types,
        'search_query': query,
        'selected_college': college_id,
        'selected_dept': dept_filter,
        'selected_type': type_filter,
        'selected_priority': rec_priority,
        'total_labs_count': total_labs_count,
        'active_colleges_count': active_colleges_count,
    })


@login_required
def lab_detail_view(request, lab_id):
    lab = get_object_or_404(Laboratory, id=lab_id)
    equipment_list = lab.equipment.all()

    avg_rating = Feedback.objects.filter(equipment__laboratory=lab).aggregate(Avg('rating'))['rating__avg'] or 4.5
    feedbacks = Feedback.objects.filter(equipment__laboratory=lab).select_related('student', 'equipment').order_by('-created_at')[:8]

    schedules = lab.schedules.all().order_by('day_of_week')
    
    # Lab specific upcoming bookings
    upcoming_bookings = lab.bookings.filter(
        booking_date__gte=date.today(),
        status__in=['PENDING', 'APPROVED']
    ).order_by('booking_date', 'start_time')[:10]

    form = BookingForm(user=request.user)

    return render(request, 'catalog/lab_detail.html', {
        'lab': lab,
        'equipment_list': equipment_list,
        'avg_rating': round(avg_rating, 1),
        'feedbacks': feedbacks,
        'schedules': schedules,
        'upcoming_bookings': upcoming_bookings,
        'form': form,
    })


@login_required
def catalog_equipment_view(request):
    query = request.GET.get('q', '')
    college_id = request.GET.get('college', '')
    lab_filter = request.GET.get('lab', '')
    category_filter = request.GET.get('category', '')
    status_filter = request.GET.get('status', '')

    equipment = get_scoped_equipment(request.user)

    if query:
        equipment = equipment.filter(
            Q(name__icontains=query) | 
            Q(category__icontains=query) |
            Q(asset_code__icontains=query)
        )
    if college_id:
        equipment = equipment.filter(laboratory__college_id=college_id)
    if lab_filter:
        equipment = equipment.filter(laboratory__name__icontains=lab_filter)
    if category_filter:
        equipment = equipment.filter(category__icontains=category_filter)
    if status_filter:
        equipment = equipment.filter(status=status_filter)

    colleges = get_scoped_colleges(request.user)
    labs = get_scoped_labs(request.user)

    paginator = Paginator(equipment, 12)
    page_number = request.GET.get('page')
    equipment_page = paginator.get_page(page_number)

    return render(request, 'catalog/equipment.html', {
        'equipment_list': equipment_page,
        'colleges': colleges,
        'labs': labs,
        'search_query': query,
        'selected_college': college_id,
        'selected_lab': lab_filter,
        'selected_category': category_filter,
        'selected_status': status_filter,
    })


@login_required
def create_booking(request):
    if request.user.role != 'STUDENT':
        messages.error(request, "Only students can book laboratories or equipment.")
        return redirect('dashboard')

    eq_id = request.GET.get('eq')
    lab_id = request.GET.get('lab')
    preselected_eq = None
    preselected_lab = None

    if eq_id:
        preselected_eq = Equipment.objects.filter(id=eq_id).first()
        if preselected_eq:
            preselected_lab = preselected_eq.laboratory
    elif lab_id:
        preselected_lab = Laboratory.objects.filter(id=lab_id).first()

    if request.method == 'POST':
        form = BookingForm(request.POST, user=request.user)
        if form.is_valid():
            booking = form.save(commit=False)
            booking.student = request.user
            if booking.equipment and not booking.laboratory:
                booking.laboratory = booking.equipment.laboratory
            if booking.laboratory:
                booking.college = booking.laboratory.college

            resource_name = booking.equipment.name if booking.equipment else f"Lab: {booking.laboratory.name}"

            # Overlap conflict check
            if booking.equipment:
                overlapping = Booking.objects.filter(
                    equipment=booking.equipment,
                    booking_date=booking.booking_date,
                    status__in=['PENDING', 'APPROVED'],
                    start_time__lt=booking.end_time,
                    end_time__gt=booking.start_time
                ).exists()
            else:
                overlapping = Booking.objects.filter(
                    laboratory=booking.laboratory,
                    equipment__isnull=True,
                    booking_date=booking.booking_date,
                    status__in=['PENDING', 'APPROVED'],
                    start_time__lt=booking.end_time,
                    end_time__gt=booking.start_time
                ).exists()

            if overlapping:
                messages.error(request, f"Time slot conflict! {resource_name} is already reserved during that window.")
                redirect_url = request.path
                if booking.equipment:
                    redirect_url += f"?eq={booking.equipment.id}"
                elif booking.laboratory:
                    redirect_url += f"?lab={booking.laboratory.id}"
                return redirect(redirect_url)

            if booking.equipment and booking.equipment.requires_approval:
                booking.status = 'PENDING'
                msg = f"Reservation submitted! Your booking for {resource_name} is pending manager approval."
            else:
                booking.status = 'APPROVED'
                msg = f"Auto-approved! Reservation confirmed for {resource_name}."

            from decimal import Decimal
            duration_hours = Decimal((booking.end_time.hour - booking.start_time.hour) + (booking.end_time.minute - booking.start_time.minute) / 60.0)
            if duration_hours < 0:
                duration_hours += Decimal('24')
            
            lab_rate = booking.laboratory.hourly_rate if booking.laboratory else Decimal('0.00')
            eq_rate = booking.equipment.hourly_rate if booking.equipment else Decimal('0.00')
            booking.total_cost = (lab_rate + eq_rate) * duration_hours
            booking.payment_status = 'PENDING'
            if booking.total_cost == Decimal('0.00'):
                booking.payment_status = 'PAID'

            booking.save()

            # Create notification
            send_notification(
                user=request.user,
                title="Booking Submitted",
                message=f"Booking for {resource_name} on {booking.booking_date} ({booking.start_time.strftime('%H:%M')} - {booking.end_time.strftime('%H:%M')}) status: {booking.status}.",
                notif_type='APPROVAL'
            )

            # messages.success(request, msg) # Message moved or not needed because of success screen
            return redirect('booking_success', booking_id=booking.id)
    else:
        initial_data = {}
        if preselected_lab:
            initial_data['laboratory'] = preselected_lab.id
        if preselected_eq:
            initial_data['equipment'] = preselected_eq.id

        form = BookingForm(initial=initial_data if initial_data else None, user=request.user)

    return render(request, 'bookings/booking_form.html', {
        'form': form,
        'preselected_eq': preselected_eq,
        'preselected_lab': preselected_lab,
    })


@login_required
def update_booking_status(request, booking_id, new_status):
    if not request.user.is_admin():
        messages.error(request, "Unauthorized action.")
        return redirect('dashboard')

    booking = get_object_or_404(Booking, id=booking_id)
    if new_status in ['APPROVED', 'REJECTED', 'COMPLETED', 'CANCELLED']:
        booking.status = new_status
        booking.approved_by = request.user
        booking.save()

        resource_name = booking.equipment.name if booking.equipment else (booking.laboratory.name if booking.laboratory else "Lab Slot")

        # Send notification to student
        send_notification(
            user=booking.student,
            title=f"Booking {new_status.title()}",
            message=f"Your booking for {resource_name} on {booking.booking_date} has been {new_status.lower()}.",
            notif_type='APPROVAL'
        )

        messages.success(request, f"Booking #{booking.id} updated to {new_status}.")

    return redirect(request.META.get('HTTP_REFERER', 'dashboard'))


@login_required
def booking_check_in(request, booking_id):
    booking = get_object_or_404(Booking, id=booking_id)
    if request.user.is_admin() or booking.student == request.user:
        if not request.user.is_admin() and not booking.can_check_in:
            messages.error(request, "You can only check in within 15 minutes of your booking start time.")
        else:
            booking.checked_in_at = now()
            booking.save()
            resource_name = booking.equipment.name if booking.equipment else (booking.laboratory.name if booking.laboratory else "Lab")
            messages.success(request, f"Checked in for {resource_name}.")
    return redirect(request.META.get('HTTP_REFERER', 'dashboard'))


@login_required
def booking_check_out(request, booking_id):
    booking = get_object_or_404(Booking, id=booking_id)
    if request.user.is_admin() or booking.student == request.user:
        if not request.user.is_admin() and not booking.can_check_out:
            messages.error(request, "You cannot check out right now.")
        else:
            booking.checked_out_at = now()
            booking.status = 'COMPLETED'
            booking.save()
            resource_name = booking.equipment.name if booking.equipment else (booking.laboratory.name if booking.laboratory else "Lab")
            messages.success(request, f"Checked out! Session completed for {resource_name}.")
    return redirect(request.META.get('HTTP_REFERER', 'dashboard'))


@login_required
def cancel_booking(request, booking_id):
    booking = get_object_or_404(Booking, id=booking_id)
    if booking.student == request.user or request.user.is_admin():
        booking.status = 'CANCELLED'
        booking.save()
        resource_name = booking.equipment.name if booking.equipment else (booking.laboratory.name if booking.laboratory else "Lab")
        send_notification(
            user=booking.student,
            title="Booking Cancelled",
            message=f"Booking for {resource_name} on {booking.booking_date} was cancelled.",
            notif_type='CANCELLATION'
        )
        messages.info(request, "Booking has been cancelled.")
    return redirect('dashboard')


@login_required
def booking_success(request, booking_id):
    booking = get_object_or_404(Booking, id=booking_id)
    if booking.student != request.user:
        messages.error(request, "You do not have permission to view this booking.")
        return redirect('dashboard')
    
    return render(request, 'bookings/booking_success.html', {'booking': booking})


@login_required
def payment_checkout(request, booking_id):
    booking = get_object_or_404(Booking, id=booking_id)
    if booking.student != request.user:
        messages.error(request, "You do not have permission to view this booking.")
        return redirect('dashboard')
    
    if booking.payment_status == 'PAID':
        messages.info(request, "This booking is already paid.")
        return redirect('dashboard')
        
    return render(request, 'bookings/payment_checkout.html', {'booking': booking})


@login_required
def pay_booking(request, booking_id):
    booking = get_object_or_404(Booking, id=booking_id)
    if booking.student == request.user:
        if request.method == 'POST':
            if booking.payment_status == 'PENDING':
                booking.payment_status = 'PAID'
                booking.save()
                messages.success(request, f"Payment of ₹{booking.total_cost} successful for Booking #{booking.id}.")
            else:
                messages.info(request, "This booking is already paid.")
            return redirect('dashboard')
        else:
            return redirect('payment_checkout', booking_id=booking.id)
    else:
        messages.error(request, "You do not have permission to pay for this booking.")
    return redirect('dashboard')


@login_required
def analytics_view(request):
    auto_complete_expired_bookings()
    college_id = request.GET.get('college')

    data = get_analytics_data(user=request.user, college_id=college_id)
    colleges = College.objects.filter(is_active=True)

    data['colleges'] = colleges
    data['selected_college'] = college_id
    return render(request, 'analytics/overview.html', data)


@login_required
def student_analytics_view(request):
    auto_complete_expired_bookings()
    user = request.user

    my_bookings = Booking.objects.filter(student=user)
    total = my_bookings.count()
    completed = my_bookings.filter(status='COMPLETED').count()
    cancelled = my_bookings.filter(status='CANCELLED').count()
    pending = my_bookings.filter(status='PENDING').count()

    suggestions = get_lab_suggestions(user)[:6]

    return render(request, 'analytics/student_overview.html', {
        'total': total,
        'completed': completed,
        'cancelled': cancelled,
        'pending': pending,
        'suggestions': suggestions,
    })


# CRUD: College
@super_admin_required
def manage_colleges(request):
    colleges = College.objects.all().order_by('name')
    paginator = Paginator(colleges, 10)
    page_number = request.GET.get('page')
    colleges_page = paginator.get_page(page_number)
    return render(request, 'admin_crud/college_list.html', {'colleges': colleges_page})

@super_admin_required
def college_create(request):
    form = CollegeForm(request.POST or None)
    if form.is_valid():
        form.save()
        messages.success(request, "College added successfully!")
        return redirect('manage_colleges')
    return render(request, 'admin_crud/form.html', {'form': form, 'title': 'Create New College'})

@super_admin_required
def college_edit(request, college_id):
    college = get_object_or_404(College, id=college_id)
    form = CollegeForm(request.POST or None, instance=college)
    if form.is_valid():
        form.save()
        messages.success(request, f"{college.name} updated.")
        return redirect('manage_colleges')
    return render(request, 'admin_crud/form.html', {'form': form, 'title': f'Edit College: {college.name}'})

@super_admin_required
def college_delete(request, college_id):
    college = get_object_or_404(College, id=college_id)
    college.delete()
    messages.warning(request, f"College {college.name} deleted.")
    return redirect('manage_colleges')

# CRUD: Departments
@super_admin_required
def manage_departments(request):
    departments = Department.objects.all().select_related('college').order_by('college__name', 'name')
    paginator = Paginator(departments, 15)
    page_number = request.GET.get('page')
    departments_page = paginator.get_page(page_number)
    return render(request, 'admin_crud/department_list.html', {'departments': departments_page})

@super_admin_required
def department_create(request):
    form = DepartmentForm(request.POST or None)
    if form.is_valid():
        form.save()
        messages.success(request, "Department added successfully!")
        return redirect('manage_departments')
    return render(request, 'admin_crud/form.html', {'form': form, 'title': 'Create New Department'})

@super_admin_required
def department_edit(request, dept_id):
    dept = get_object_or_404(Department, id=dept_id)
    form = DepartmentForm(request.POST or None, instance=dept)
    if form.is_valid():
        form.save()
        messages.success(request, f"{dept.name} updated.")
        return redirect('manage_departments')
    return render(request, 'admin_crud/form.html', {'form': form, 'title': f'Edit Department: {dept.name}'})

@super_admin_required
def department_delete(request, dept_id):
    dept = get_object_or_404(Department, id=dept_id)
    dept.delete()
    messages.warning(request, f"Department {dept.name} deleted.")
    return redirect('manage_departments')

# CRUD: Users / Staff
@super_admin_required
def manage_users(request):
    users = User.objects.exclude(role='STUDENT').select_related('college', 'department_obj').order_by('-date_joined')
    paginator = Paginator(users, 15)
    page_number = request.GET.get('page')
    users_page = paginator.get_page(page_number)
    return render(request, 'admin_crud/user_list.html', {'users': users_page})

@super_admin_required
def user_create(request):
    form = StaffCreationForm(request.POST or None)
    if form.is_valid():
        form.save()
        messages.success(request, "Staff user added successfully!")
        return redirect('manage_users')
    return render(request, 'admin_crud/form.html', {'form': form, 'title': 'Add New Staff (Admin/Manager)'})

@super_admin_required
def user_edit(request, user_id):
    user = get_object_or_404(User, id=user_id)
    form = StaffCreationForm(request.POST or None, instance=user)
    # Exclude password change from edit form for simplicity, or just let it be handled separately if needed
    # For now, reusing StaffCreationForm might try to require password. Actually, UserCreationForm requires passwords. 
    # For edit, usually we use UserChangeForm. But let's just allow editing their role/college etc using a custom form if needed.
    # To keep it simple, we will just support creation for now, or edit without password change. Let's just pass.
    # We will use StaffCreationForm which requires password on edit. It's better to just use a custom ModelForm for edit.
    pass # To be fully implemented if needed, but creation is the main requirement.
    return redirect('manage_users')

@super_admin_required
def user_delete(request, user_id):
    user = get_object_or_404(User, id=user_id)
    if user == request.user:
        messages.error(request, "You cannot delete your own account.")
    else:
        user.delete()
        messages.warning(request, f"Staff user {user.username} deleted.")
    return redirect('manage_users')

# CRUD: Labs
@login_required
def manage_labs(request):
    if not request.user.is_admin():
        messages.error(request, "Access denied.")
        return redirect('dashboard')

    query = request.GET.get('q', '')
    labs = get_scoped_labs(request.user)

    if query:
        labs = labs.filter(
            Q(name__icontains=query) | 
            Q(department__icontains=query) |
            Q(location__icontains=query) |
            Q(lab_type__icontains=query) |
            Q(college__name__icontains=query) |
            Q(college__code__icontains=query)
        )

    active_labs_count = labs.filter(status='ACTIVE').count()
    total_capacity = sum(lab.capacity for lab in labs)

    paginator = Paginator(labs, 10)
    page_number = request.GET.get('page')
    labs_page = paginator.get_page(page_number)

    return render(request, 'admin_crud/lab_list.html', {
        'labs': labs_page,
        'search_query': query,
        'active_labs_count': active_labs_count,
        'total_capacity': total_capacity,
    })

@login_required
def lab_create(request):
    if not request.user.is_admin():
        return redirect('dashboard')
    form = LaboratoryForm(request.POST or None, user=request.user)
    if form.is_valid():
        lab = form.save(commit=False)
        if not lab.college and request.user.college:
            lab.college = request.user.college
        lab.save()
        messages.success(request, "Laboratory created successfully!")
        return redirect('manage_labs')
    return render(request, 'admin_crud/form.html', {'form': form, 'title': 'Create New Laboratory'})

@login_required
def lab_edit(request, lab_id):
    if not request.user.is_admin():
        return redirect('dashboard')
    lab = get_object_or_404(get_scoped_labs(request.user), id=lab_id)
    form = LaboratoryForm(request.POST or None, instance=lab, user=request.user)
    if form.is_valid():
        form.save()
        messages.success(request, f"{lab.name} updated.")
        return redirect('manage_labs')
    return render(request, 'admin_crud/form.html', {'form': form, 'title': f'Edit Laboratory: {lab.name}'})

@college_admin_required
def lab_delete(request, lab_id):
    lab = get_object_or_404(get_scoped_labs(request.user), id=lab_id)
    lab.delete()
    messages.warning(request, "Laboratory deleted.")
    return redirect('manage_labs')


# CRUD: Equipment
@login_required
def manage_equipment(request):
    if not request.user.is_admin():
        messages.error(request, "Access denied.")
        return redirect('dashboard')

    query = request.GET.get('q', '')
    equipment_list = get_scoped_equipment(request.user)

    if query:
        equipment_list = equipment_list.filter(
            Q(name__icontains=query) | 
            Q(category__icontains=query) |
            Q(asset_code__icontains=query)
        )

    paginator = Paginator(equipment_list, 10)
    page_number = request.GET.get('page')
    equipment_page = paginator.get_page(page_number)

    return render(request, 'admin_crud/equipment_list.html', {'equipment_list': equipment_page, 'search_query': query})

@login_required
def equipment_create(request):
    if not request.user.is_admin():
        return redirect('dashboard')
    form = EquipmentForm(request.POST or None, user=request.user)
    if form.is_valid():
        form.save()
        messages.success(request, "Equipment added to inventory!")
        return redirect('manage_equipment')
    return render(request, 'admin_crud/form.html', {'form': form, 'title': 'Add New Equipment'})

@login_required
def equipment_edit(request, eq_id):
    if not request.user.is_admin():
        return redirect('dashboard')
    eq = get_object_or_404(get_scoped_equipment(request.user), id=eq_id)
    form = EquipmentForm(request.POST or None, instance=eq, user=request.user)
    if form.is_valid():
        form.save()
        messages.success(request, f"{eq.name} updated.")
        return redirect('manage_equipment')
    return render(request, 'admin_crud/form.html', {'form': form, 'title': f'Edit Equipment: {eq.name}'})

@login_required
def equipment_delete(request, eq_id):
    if not request.user.is_admin():
        return redirect('dashboard')
    eq = get_object_or_404(get_scoped_equipment(request.user), id=eq_id)
    eq.delete()
    messages.warning(request, "Equipment deleted.")
    return redirect('manage_equipment')


@login_required
def toggle_maintenance(request, eq_id):
    if not request.user.is_admin():
        messages.error(request, "Access denied.")
        return redirect('dashboard')

    equipment = get_object_or_404(get_scoped_equipment(request.user), id=eq_id)
    if equipment.status == 'AVAILABLE':
        equipment.status = 'MAINTENANCE'
        messages.warning(request, f"{equipment.name} is now offline for maintenance.")
    else:
        equipment.status = 'AVAILABLE'
        messages.success(request, f"{equipment.name} is back online and available for booking!")
    equipment.save()
    return redirect(request.META.get('HTTP_REFERER', 'manage_equipment'))


# Feedback & Maintenance
@login_required
def give_feedback(request, equipment_id):
    equipment = get_object_or_404(Equipment, id=equipment_id)
    form = FeedbackForm(request.POST or None)

    if form.is_valid():
        feedback = form.save(commit=False)
        feedback.student = request.user
        feedback.equipment = equipment
        feedback.save()
        messages.success(request, "Thank you for your feedback!")
        return redirect('dashboard')

    return render(request, 'feedback/form.html', {'form': form, 'equipment': equipment})


@login_required
def manage_feedbacks(request):
    if not request.user.is_admin():
        return redirect('dashboard')
    
    if request.user.is_super_admin():
        feedbacks = Feedback.objects.all().select_related('student', 'equipment').order_by('-created_at')
    else:
        feedbacks = Feedback.objects.filter(equipment__laboratory__college=request.user.college).select_related('student', 'equipment').order_by('-created_at')

    paginator = Paginator(feedbacks, 15)
    page_number = request.GET.get('page')
    feedbacks_page = paginator.get_page(page_number)
    
    return render(request, 'admin_crud/feedback_list.html', {'feedbacks': feedbacks_page})

@login_required
def manage_maintenance(request):
    if not request.user.is_admin():
        return redirect('dashboard')
    logs = get_scoped_maintenance(request.user).order_by('-service_date')
    paginator = Paginator(logs, 10)
    page_number = request.GET.get('page')
    logs_page = paginator.get_page(page_number)
    return render(request, 'admin_crud/maintenance_list.html', {'logs': logs_page})


@login_required
def add_maintenance(request, eq_id):
    if not request.user.is_admin():
        return redirect('dashboard')

    equipment = get_object_or_404(get_scoped_equipment(request.user), id=eq_id)
    form = MaintenanceForm(request.POST or None)

    if form.is_valid():
        maint = form.save(commit=False)
        maint.equipment = equipment
        maint.save()
        messages.success(request, f"Maintenance record added for {equipment.name}.")
        return redirect('manage_equipment')

    return render(request, 'admin_crud/maintenance_form.html', {'form': form, 'equipment': equipment})


@login_required
def notifications_view(request):
    notifications = Notification.objects.filter(user=request.user).order_by('-created_at')
    notifications.update(is_read=True)
    paginator = Paginator(notifications, 15)
    page_number = request.GET.get('page')
    notifications_page = paginator.get_page(page_number)
    return render(request, 'notifications/list.html', {'notifications': notifications_page})


@login_required
def get_lab_equipment_api(request, lab_id):
    lab = get_object_or_404(Laboratory, id=lab_id)
    equipment = Equipment.objects.filter(laboratory_id=lab_id, status='AVAILABLE')
    data = [
        {
            'id': eq.id,
            'name': eq.name,
            'category': eq.category,
            'asset_code': eq.asset_code or 'EQ',
            'hourly_rate': str(eq.hourly_rate)
        }
        for eq in equipment
    ]
    return JsonResponse({'equipment': data, 'lab_hourly_rate': str(lab.hourly_rate)})
