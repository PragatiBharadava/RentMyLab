from django import forms
from django.contrib.auth.forms import UserCreationForm
from .models import User, Booking, Equipment, Laboratory, Feedback, Maintenance, College, Department

class StudentSignUpForm(UserCreationForm):
    college = forms.ModelChoiceField(queryset=College.objects.filter(is_active=True), required=True, widget=forms.Select(attrs={'class': 'form-select'}))
    department = forms.CharField(max_length=50, required=True, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g., Computer Science'}))

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ('username', 'email', 'first_name', 'last_name', 'college', 'department')
        widgets = {
            'username': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'first_name': forms.TextInput(attrs={'class': 'form-control'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control'}),
        }

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = 'STUDENT'
        if commit:
            user.save()
        return user

class StaffCreationForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = User
        fields = ('username', 'email', 'first_name', 'last_name', 'role', 'college', 'department_obj')
        widgets = {
            'username': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'first_name': forms.TextInput(attrs={'class': 'form-control'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control'}),
            'role': forms.Select(attrs={'class': 'form-select'}),
            'college': forms.Select(attrs={'class': 'form-select'}),
            'department_obj': forms.Select(attrs={'class': 'form-select'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['role'].choices = [
            ('COLLEGE_ADMIN', 'College Admin'),
            ('LAB_MANAGER', 'Lab Manager / In-Charge (Faculty)'),
        ]

    def clean(self):
        cleaned_data = super().clean()
        role = cleaned_data.get('role')
        college = cleaned_data.get('college')
        
        if role in ['COLLEGE_ADMIN', 'LAB_MANAGER'] and not college:
            self.add_error('college', 'You must select a College for this staff role.')
        
        return cleaned_data

class DepartmentForm(forms.ModelForm):
    class Meta:
        model = Department
        fields = ['college', 'name', 'head_name', 'contact_email']
        widgets = {
            'college': forms.Select(attrs={'class': 'form-select'}),
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g., Computer Science'}),
            'head_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g., Dr. Smith'}),
            'contact_email': forms.EmailInput(attrs={'class': 'form-control'}),
        }


class BookingForm(forms.ModelForm):
    class Meta:
        model = Booking
        fields = ['laboratory', 'equipment', 'booking_date', 'start_time', 'end_time', 'purpose']
        widgets = {
            'laboratory': forms.Select(attrs={'class': 'form-select', 'id': 'id_laboratory'}),
            'equipment': forms.Select(attrs={'class': 'form-select', 'id': 'id_equipment'}),
            'booking_date': forms.DateInput(attrs={'class': 'form-control datepicker', 'type': 'date'}),
            'start_time': forms.TimeInput(attrs={'class': 'form-control timepicker', 'type': 'time'}),
            'end_time': forms.TimeInput(attrs={'class': 'form-control timepicker', 'type': 'time'}),
            'purpose': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Project work, research, lab session...'}),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['laboratory'].required = False
        self.fields['laboratory'].empty_label = "-- Select Laboratory --"
        self.fields['equipment'].required = False
        self.fields['equipment'].empty_label = "-- Entire Lab (No Specific Equipment) --"

        # Allow any user (including students) to book any active lab across all colleges
        self.fields['laboratory'].queryset = Laboratory.objects.filter(status='ACTIVE')
        self.fields['equipment'].queryset = Equipment.objects.filter(status='AVAILABLE')
        
        import datetime
        today_str = datetime.date.today().strftime('%Y-%m-%d')
        self.fields['booking_date'].widget.attrs['min'] = today_str
        
        # Replace native time picker with strict dropdown options
        time_choices = [('', '-- Select Time --')]
        for h in range(24):
            for m in (0, 15, 30, 45):
                time_val = f"{h:02d}:{m:02d}"
                ampm = "AM" if h < 12 else "PM"
                display_h = h if h <= 12 else h - 12
                if display_h == 0: display_h = 12
                display_str = f"{display_h:02d}:{m:02d} {ampm}"
                time_choices.append((time_val, display_str))

        self.fields['start_time'].widget = forms.Select(choices=time_choices, attrs={'class': 'form-select'})
        self.fields['end_time'].widget = forms.Select(choices=time_choices, attrs={'class': 'form-select'})

    def clean(self):
        cleaned_data = super().clean()
        laboratory = cleaned_data.get('laboratory')
        equipment = cleaned_data.get('equipment')
        booking_date = cleaned_data.get('booking_date')
        start_time = cleaned_data.get('start_time')
        end_time = cleaned_data.get('end_time')

        if not laboratory and not equipment:
            self.add_error('laboratory', "Please select a Laboratory to book.")

        if equipment and not laboratory:
            laboratory = equipment.laboratory
            cleaned_data['laboratory'] = laboratory

        if not booking_date or not start_time or not end_time:
            return cleaned_data

        import datetime
        current_dt = datetime.datetime.now()
        current_date = current_dt.date()
        current_time = current_dt.time()

        if booking_date < current_date:
            self.add_error('booking_date', "You cannot book for a past date.")

        if booking_date == current_date and start_time < current_time:
            self.add_error('start_time', "Start time cannot be in the past.")

        if end_time <= start_time:
            self.add_error('end_time', "End time must be after start time.")
            
        if start_time.minute % 15 != 0 or end_time.minute % 15 != 0:
            self.add_error('start_time', "Booking times must be in 15-minute increments (e.g. 10:00, 10:15).")

        if laboratory and start_time and end_time:
            if start_time < laboratory.opening_time:
                self.add_error('start_time', f"Start time cannot be before lab opening time ({laboratory.opening_time.strftime('%I:%M %p')}).")
            if end_time > laboratory.closing_time:
                self.add_error('end_time', f"End time cannot be after lab closing time ({laboratory.closing_time.strftime('%I:%M %p')}).")

        return cleaned_data


class LaboratoryForm(forms.ModelForm):
    class Meta:
        model = Laboratory
        fields = ['college', 'name', 'department', 'lab_type', 'capacity', 'location', 'opening_time', 'closing_time', 'manager', 'status', 'description', 'image_url', 'hourly_rate']
        widgets = {
            'college': forms.Select(attrs={'class': 'form-select'}),
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g., AI Research Lab'}),
            'department': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g., Computer Science'}),
            'lab_type': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g., High-Performance Computing'}),
            'capacity': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': '30'}),
            'location': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Block 3, Room 204'}),
            'opening_time': forms.TimeInput(attrs={'class': 'form-control', 'type': 'time'}),
            'closing_time': forms.TimeInput(attrs={'class': 'form-control', 'type': 'time'}),
            'manager': forms.Select(attrs={'class': 'form-select'}),
            'status': forms.Select(attrs={'class': 'form-select'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'image_url': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'https://... image URL'}),
            'hourly_rate': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'placeholder': '0.00'}),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        if user:
            from .permissions import get_scoped_colleges
            from .models import User
            self.fields['college'].queryset = get_scoped_colleges(user)
            if not user.is_super_admin() and user.college:
                self.fields['manager'].queryset = User.objects.filter(role='LAB_MANAGER', college=user.college)


class EquipmentForm(forms.ModelForm):
    class Meta:
        model = Equipment
        fields = ['laboratory', 'asset_code', 'serial_no', 'name', 'category', 'purchase_date', 'cost', 'status', 'condition', 'requires_approval', 'specs', 'image_url', 'hourly_rate']
        widgets = {
            'laboratory': forms.Select(attrs={'class': 'form-select'}),
            'asset_code': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g., LJU-CS-EQ-001'}),
            'serial_no': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g., SN-8849201'}),
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g., Tektronix Oscilloscope'}),
            'category': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g., Electronics'}),
            'purchase_date': forms.DateInput(attrs={'class': 'form-control datepicker', 'type': 'date'}),
            'cost': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'status': forms.Select(attrs={'class': 'form-select'}),
            'condition': forms.Select(attrs={'class': 'form-select'}),
            'requires_approval': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'specs': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Technical specifications...'}),
            'image_url': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'https://... image URL'}),
            'hourly_rate': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'placeholder': '0.00'}),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        if user:
            from .permissions import get_scoped_labs
            self.fields['laboratory'].queryset = get_scoped_labs(user)


class FeedbackForm(forms.ModelForm):
    class Meta:
        model = Feedback
        fields = ['rating', 'comment']
        widgets = {
            'rating': forms.Select(attrs={'class': 'form-select'}),
            'comment': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Optional feedback...'}),
        }


class MaintenanceForm(forms.ModelForm):
    class Meta:
        model = Maintenance
        fields = ['service_date', 'issue', 'next_service', 'severity', 'technician', 'cost', 'status']
        widgets = {
            'service_date': forms.DateInput(attrs={'class': 'form-control datepicker', 'type': 'date'}),
            'issue': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Describe issue or service performed...'}),
            'next_service': forms.DateInput(attrs={'class': 'form-control datepicker', 'type': 'date'}),
            'severity': forms.Select(attrs={'class': 'form-select'}),
            'technician': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Technician name or company'}),
            'cost': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'status': forms.Select(attrs={'class': 'form-select'}),
        }


class CollegeForm(forms.ModelForm):
    class Meta:
        model = College
        fields = ['name', 'code', 'city', 'address', 'contact_email', 'logo_url', 'is_active']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'code': forms.TextInput(attrs={'class': 'form-control'}),
            'city': forms.TextInput(attrs={'class': 'form-control'}),
            'address': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'contact_email': forms.EmailInput(attrs={'class': 'form-control'}),
            'logo_url': forms.TextInput(attrs={'class': 'form-control'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }