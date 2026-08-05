from django.test import TestCase, Client
from django.urls import reverse
from datetime import date, time, timedelta
from core.models import College, User, Laboratory, Equipment, Booking, Feedback, Maintenance
from core.permissions import get_scoped_labs, get_scoped_equipment, get_scoped_bookings
from core.services import get_lab_suggestions

class CampusLabConnectTests(TestCase):
    def setUp(self):
        # Create Colleges
        self.college_lj = College.objects.create(name='LJ University', code='LJ', city='Ahmedabad')
        self.college_sal = College.objects.create(name='SAL Institute', code='SAL', city='Ahmedabad')

        # Create Users
        self.super_admin = User.objects.create_user(
            username='super_test', password='password123', role='SUPER_ADMIN', is_superuser=True
        )
        self.lj_admin = User.objects.create_user(
            username='lj_admin_test', password='password123', role='COLLEGE_ADMIN', college=self.college_lj
        )
        self.student_lj = User.objects.create_user(
            username='student_lj_test', password='password123', role='STUDENT', college=self.college_lj, department='CS'
        )

        # Create Laboratories
        self.lab_lj = Laboratory.objects.create(
            college=self.college_lj, name='LJ AI Research Lab', department='CS', capacity=30, location='Block A, Room 101'
        )
        self.lab_sal = Laboratory.objects.create(
            college=self.college_sal, name='SAL Robotics Lab', department='Mechanical', capacity=25, location='Block B, Room 202'
        )

        # Create Equipment
        self.eq_lj = Equipment.objects.create(
            laboratory=self.lab_lj,
            name='GPU Rig Alpha',
            category='Computers',
            purchase_date=date.today(),
            cost=2500.00,
            status='AVAILABLE',
            requires_approval=True
        )
        self.eq_sal = Equipment.objects.create(
            laboratory=self.lab_sal,
            name='3D Printer Pro',
            category='Prototyping',
            purchase_date=date.today(),
            cost=3500.00,
            status='AVAILABLE',
            requires_approval=False
        )

        self.client = Client()

    def test_role_helpers(self):
        self.assertTrue(self.super_admin.is_super_admin())
        self.assertTrue(self.lj_admin.is_college_admin())
        self.assertTrue(self.student_lj.is_student())

    def test_multi_college_scoped_queries(self):
        # LJ Admin should only see LJ labs
        lj_labs = get_scoped_labs(self.lj_admin)
        self.assertIn(self.lab_lj, lj_labs)
        self.assertNotIn(self.lab_sal, lj_labs)

        # Super Admin sees all labs
        all_labs = get_scoped_labs(self.super_admin)
        self.assertIn(self.lab_lj, all_labs)
        self.assertIn(self.lab_sal, all_labs)

    def test_lab_detail_view(self):
        self.client.login(username='student_lj_test', password='password123')
        response = self.client.get(reverse('lab_detail', args=[self.lab_lj.id]))
        self.assertEqual(response.status_code, 200)
        self.assertIn('lab', response.context)
        self.assertEqual(response.context['lab'].name, 'LJ AI Research Lab')

    def test_explainable_lab_suggestions(self):
        suggestions = get_lab_suggestions(self.student_lj)
        self.assertTrue(len(suggestions) > 0)
        # First suggestion should match student's college/department
        top_suggestion = suggestions[0]
        self.assertEqual(top_suggestion['lab'].college, self.college_lj)

    def test_booking_creation_and_auto_approval(self):
        # Create equipment in student's college that does NOT require approval
        eq_auto = Equipment.objects.create(
            laboratory=self.lab_lj,
            name='Auto Approve Workstation',
            category='Computers',
            purchase_date=date.today(),
            cost=1000.00,
            status='AVAILABLE',
            requires_approval=False
        )
        self.client.login(username='student_lj_test', password='password123')
        tomorrow = date.today() + timedelta(days=1)
        response = self.client.post(reverse('create_booking'), {
            'equipment': eq_auto.id,
            'booking_date': tomorrow.strftime('%Y-%m-%d'),
            'start_time': '14:00',
            'end_time': '16:00',
            'purpose': 'Project work'
        })
        self.assertEqual(response.status_code, 302)

        booking = Booking.objects.filter(equipment=eq_auto).first()
        self.assertIsNotNone(booking)
        self.assertEqual(booking.status, 'APPROVED') # Auto approved because requires_approval=False

    def test_check_in_check_out_flow(self):
        booking = Booking.objects.create(
            student=self.student_lj,
            equipment=self.eq_lj,
            laboratory=self.lab_lj,
            college=self.college_lj,
            booking_date=date.today(),
            start_time=time(10, 0),
            end_time=time(12, 0),
            status='APPROVED'
        )

        self.client.login(username='student_lj_test', password='password123')
        # Check-in
        response = self.client.get(reverse('booking_check_in', args=[booking.id]))
        booking.refresh_from_db()
        self.assertIsNotNone(booking.checked_in_at)

        # Check-out
        response = self.client.get(reverse('booking_check_out', args=[booking.id]))
        booking.refresh_from_db()
        self.assertIsNotNone(booking.checked_out_at)
        self.assertEqual(booking.status, 'COMPLETED')

    def test_direct_lab_booking(self):
        self.client.login(username='student_lj_test', password='password123')
        tomorrow = date.today() + timedelta(days=1)
        response = self.client.post(reverse('create_booking'), {
            'laboratory': self.lab_lj.id,
            'booking_date': tomorrow.strftime('%Y-%m-%d'),
            'start_time': '10:00',
            'end_time': '12:00',
            'purpose': 'Direct lab study group'
        })
        self.assertEqual(response.status_code, 302)

        booking = Booking.objects.filter(laboratory=self.lab_lj, equipment__isnull=True).first()
        self.assertIsNotNone(booking)
        self.assertEqual(booking.laboratory, self.lab_lj)
        self.assertIsNone(booking.equipment)
        self.assertEqual(booking.status, 'APPROVED')

    def test_lab_equipment_api(self):
        self.client.login(username='student_lj_test', password='password123')
        response = self.client.get(reverse('get_lab_equipment_api', args=[self.lab_lj.id]))
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn('equipment', data)
        self.assertTrue(len(data['equipment']) > 0)
        self.assertEqual(data['equipment'][0]['id'], self.eq_lj.id)


