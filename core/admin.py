from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import College, Department, User, Laboratory, Equipment, Booking, LabSchedule, Feedback, Maintenance, Notification

@admin.register(College)
class CollegeAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'city', 'contact_email', 'is_active', 'created_at')
    search_fields = ('name', 'code', 'city')
    list_filter = ('is_active', 'city')

@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ('name', 'college', 'head_name', 'contact_email')
    search_fields = ('name', 'head_name')
    list_filter = ('college',)

@admin.register(User)
class CustomUserAdmin(BaseUserAdmin):
    list_display = ('username', 'email', 'role', 'college', 'department', 'is_staff', 'is_active')
    list_filter = ('role', 'college', 'is_staff', 'is_active')
    search_fields = ('username', 'email', 'first_name', 'last_name', 'enrollment_no', 'employee_id')
    fieldsets = BaseUserAdmin.fieldsets + (
        ('Campus Role & Links', {'fields': ('role', 'college', 'department_obj', 'department', 'phone', 'enrollment_no', 'employee_id')}),
    )
    add_fieldsets = BaseUserAdmin.add_fieldsets + (
        ('Campus Role & Links', {'fields': ('role', 'college', 'department')}),
    )

@admin.register(Laboratory)
class LaboratoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'college', 'department', 'lab_type', 'capacity', 'location', 'manager', 'status')
    list_filter = ('college', 'status', 'lab_type')
    search_fields = ('name', 'department', 'location')

@admin.register(Equipment)
class EquipmentAdmin(admin.ModelAdmin):
    list_display = ('name', 'asset_code', 'laboratory', 'category', 'cost', 'status', 'condition', 'requires_approval')
    list_filter = ('status', 'condition', 'requires_approval', 'category', 'laboratory__college')
    search_fields = ('name', 'asset_code', 'serial_no')

@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ('id', 'student', 'equipment', 'college', 'booking_date', 'start_time', 'end_time', 'status')
    list_filter = ('status', 'college', 'booking_date')
    search_fields = ('student__username', 'equipment__name')

@admin.register(LabSchedule)
class LabScheduleAdmin(admin.ModelAdmin):
    list_display = ('laboratory', 'day_of_week', 'open_time', 'close_time', 'is_open')
    list_filter = ('day_of_week', 'is_open')

@admin.register(Feedback)
class FeedbackAdmin(admin.ModelAdmin):
    list_display = ('student', 'equipment', 'rating', 'created_at')
    list_filter = ('rating',)
    search_fields = ('student__username', 'equipment__name')

@admin.register(Maintenance)
class MaintenanceAdmin(admin.ModelAdmin):
    list_display = ('equipment', 'service_date', 'severity', 'cost', 'status')
    list_filter = ('severity', 'status', 'service_date')
    search_fields = ('equipment__name', 'issue')

@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('user', 'title', 'type', 'is_read', 'created_at')
    list_filter = ('type', 'is_read')
    search_fields = ('user__username', 'title', 'message')
