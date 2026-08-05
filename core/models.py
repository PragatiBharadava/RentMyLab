from django.db import models
from django.contrib.auth.models import AbstractUser
from django.conf import settings
import datetime

class College(models.Model):
    name = models.CharField(max_length=120)
    code = models.CharField(max_length=20, unique=True) # e.g. LJ, SAL, SILV, GLS, LDC, NIRMA
    city = models.CharField(max_length=100, default='Ahmedabad')
    address = models.TextField(blank=True)
    contact_email = models.EmailField(blank=True)
    logo_url = models.CharField(max_length=255, blank=True, null=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} ({self.code})"


class Department(models.Model):
    college = models.ForeignKey(College, on_delete=models.CASCADE, related_name='departments')
    name = models.CharField(max_length=100)
    head_name = models.CharField(max_length=100, blank=True)
    contact_email = models.EmailField(blank=True)

    def __str__(self):
        return f"{self.name} - {self.college.code}"


class User(AbstractUser):
    ROLE_CHOICES = (
        ('SUPER_ADMIN', 'Platform Super Admin'),
        ('COLLEGE_ADMIN', 'College Admin'),
        ('LAB_MANAGER', 'Lab Manager / In-Charge'),
        ('STUDENT', 'Student'),
    )
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='STUDENT')
    college = models.ForeignKey(College, on_delete=models.SET_NULL, null=True, blank=True, related_name='users')
    department_obj = models.ForeignKey(Department, on_delete=models.SET_NULL, null=True, blank=True, related_name='users')
    department = models.CharField(max_length=100, blank=True, null=True)
    phone = models.CharField(max_length=20, blank=True)
    enrollment_no = models.CharField(max_length=50, blank=True)
    employee_id = models.CharField(max_length=50, blank=True)

    def is_super_admin(self):
        return self.role == 'SUPER_ADMIN' or self.is_superuser

    def is_college_admin(self):
        return self.role == 'COLLEGE_ADMIN'

    def is_lab_manager(self):
        return self.role == 'LAB_MANAGER'

    def is_student(self):
        return self.role == 'STUDENT'

    def is_admin(self):
        # Backward compatibility for existing views/tests
        return self.is_super_admin() or self.is_college_admin() or self.is_lab_manager() or self.role == 'ADMIN'


class Laboratory(models.Model):
    STATUS_CHOICES = (
        ('ACTIVE', 'Active'),
        ('MAINTENANCE', 'Under Maintenance'),
        ('CLOSED', 'Closed'),
    )
    college = models.ForeignKey(College, on_delete=models.CASCADE, related_name='laboratories', null=True, blank=True)
    department_obj = models.ForeignKey(Department, on_delete=models.SET_NULL, null=True, blank=True, related_name='laboratories')
    department = models.CharField(max_length=100)
    manager = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='managed_labs')
    name = models.CharField(max_length=100)
    lab_type = models.CharField(max_length=50, default='General Computing')
    capacity = models.PositiveIntegerField()
    location = models.CharField(max_length=100)
    image_url = models.CharField(max_length=255, blank=True, null=True)
    description = models.TextField(blank=True)
    opening_time = models.TimeField(default=datetime.time(9, 0))
    closing_time = models.TimeField(default=datetime.time(18, 0))
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='ACTIVE')
    hourly_rate = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)

    def __str__(self):
        c_code = self.college.code if self.college else 'General'
        return f"{self.name} ({c_code})"


class Equipment(models.Model):
    STATUS_CHOICES = (
        ('AVAILABLE', 'Available'),
        ('MAINTENANCE', 'Under Maintenance'),
        ('RESERVED', 'Reserved'),
    )
    CONDITION_CHOICES = (
        ('EXCELLENT', 'Excellent'),
        ('GOOD', 'Good'),
        ('FAIR', 'Fair'),
        ('NEEDS_SERVICE', 'Needs Service'),
    )
    laboratory = models.ForeignKey(Laboratory, on_delete=models.CASCADE, related_name='equipment')
    name = models.CharField(max_length=100)
    asset_code = models.CharField(max_length=50, blank=True, null=True)
    serial_no = models.CharField(max_length=50, blank=True, null=True)
    category = models.CharField(max_length=50)
    purchase_date = models.DateField()
    cost = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='AVAILABLE')
    condition = models.CharField(max_length=15, choices=CONDITION_CHOICES, default='GOOD')
    requires_approval = models.BooleanField(default=True, help_text="If checked, bookings require approval.")
    specs = models.TextField(blank=True)
    image_url = models.CharField(max_length=255, blank=True, null=True)
    hourly_rate = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)

    def __str__(self):
        return f"{self.name} - {self.laboratory.name}"


class Booking(models.Model):
    STATUS_CHOICES = (
        ('PENDING', 'Pending'),
        ('APPROVED', 'Approved'),
        ('REJECTED', 'Rejected'),
        ('CANCELLED', 'Cancelled'),
        ('COMPLETED', 'Completed'),
    )
    PAYMENT_STATUS_CHOICES = (
        ('PENDING', 'Pending'),
        ('PAID', 'Paid'),
    )
    student = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='bookings')
    equipment = models.ForeignKey(Equipment, on_delete=models.CASCADE, related_name='bookings', null=True, blank=True)
    laboratory = models.ForeignKey(Laboratory, on_delete=models.CASCADE, related_name='bookings', null=True, blank=True)
    college = models.ForeignKey(College, on_delete=models.CASCADE, related_name='bookings', null=True, blank=True)
    booking_date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()
    purpose = models.CharField(max_length=255, blank=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='PENDING')
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='approved_bookings')
    rejection_reason = models.TextField(blank=True)
    checked_in_at = models.DateTimeField(null=True, blank=True)
    checked_out_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    total_cost = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    payment_status = models.CharField(max_length=15, choices=PAYMENT_STATUS_CHOICES, default='PENDING')

    def save(self, *args, **kwargs):
        if self.equipment and not self.laboratory:
            self.laboratory = self.equipment.laboratory
        if self.laboratory and not self.college:
            self.college = self.laboratory.college
        super().save(*args, **kwargs)

    def __str__(self):
        if self.equipment:
            return f"{self.equipment.name} ({self.laboratory.name}) - {self.student.username} ({self.booking_date})"
        elif self.laboratory:
            return f"{self.laboratory.name} (Lab Booking) - {self.student.username} ({self.booking_date})"
        return f"Booking #{self.id} - {self.student.username} ({self.booking_date})"

    @property
    def can_check_in(self):
        if self.status != 'APPROVED' or self.checked_in_at:
            return False
            
        current_dt = datetime.datetime.now()
        current_date = current_dt.date()
        current_time = current_dt.time()
        
        if self.booking_date != current_date:
            return False
            
        start_datetime = datetime.datetime.combine(self.booking_date, self.start_time)
        allow_from = start_datetime - datetime.timedelta(minutes=15)
        
        if current_dt < allow_from:
            return False
            
        if self.end_time < current_time:
            return False
            
        return True

    @property
    def can_check_out(self):
        return bool(self.checked_in_at and not self.checked_out_at)


class LabSchedule(models.Model):
    DAYS_OF_WEEK = (
        (0, 'Monday'),
        (1, 'Tuesday'),
        (2, 'Wednesday'),
        (3, 'Thursday'),
        (4, 'Friday'),
        (5, 'Saturday'),
        (6, 'Sunday'),
    )
    laboratory = models.ForeignKey(Laboratory, on_delete=models.CASCADE, related_name='schedules')
    day_of_week = models.IntegerField(choices=DAYS_OF_WEEK)
    open_time = models.TimeField(default=datetime.time(9, 0))
    close_time = models.TimeField(default=datetime.time(18, 0))
    slot_size_mins = models.IntegerField(default=60)
    is_open = models.BooleanField(default=True)

    class Meta:
        unique_together = ('laboratory', 'day_of_week')

    def __str__(self):
        return f"{self.laboratory.name} - {self.get_day_of_week_display()}"


class Feedback(models.Model):
    student = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='feedbacks')
    laboratory = models.ForeignKey(Laboratory, on_delete=models.CASCADE, related_name='feedbacks', null=True, blank=True)
    equipment = models.ForeignKey(Equipment, on_delete=models.CASCADE, related_name='feedbacks', null=True, blank=True)
    rating = models.PositiveIntegerField(choices=[(i, i) for i in range(1, 6)])
    comment = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        item_name = self.equipment.name if self.equipment else (self.laboratory.name if self.laboratory else "Resource")
        return f"Feedback for {item_name} by {self.student.username}"


class Maintenance(models.Model):
    SEVERITY_CHOICES = (
        ('LOW', 'Low'),
        ('MEDIUM', 'Medium'),
        ('HIGH', 'High'),
        ('CRITICAL', 'Critical'),
    )
    STATUS_CHOICES = (
        ('SCHEDULED', 'Scheduled'),
        ('IN_PROGRESS', 'In Progress'),
        ('COMPLETED', 'Completed'),
    )
    equipment = models.ForeignKey(Equipment, on_delete=models.CASCADE, related_name='maintenance_logs')
    service_date = models.DateField()
    issue = models.TextField()
    next_service = models.DateField(blank=True, null=True)
    severity = models.CharField(max_length=10, choices=SEVERITY_CHOICES, default='MEDIUM')
    technician = models.CharField(max_length=100, blank=True)
    cost = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='IN_PROGRESS')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Maintenance on {self.equipment.name} ({self.service_date})"


class Notification(models.Model):
    TYPE_CHOICES = (
        ('APPROVAL', 'Approval Alert'),
        ('CANCELLATION', 'Cancellation Alert'),
        ('MAINTENANCE', 'Maintenance Alert'),
        ('SYSTEM', 'System Alert'),
    )
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='notifications')
    title = models.CharField(max_length=150)
    message = models.TextField()
    type = models.CharField(max_length=20, choices=TYPE_CHOICES, default='SYSTEM')
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Notification for {self.user.username}: {self.title}"