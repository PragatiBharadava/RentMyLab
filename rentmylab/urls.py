from django.contrib import admin
from django.urls import path
from django.contrib.auth import views as auth_views
from core import views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', views.dashboard, name='dashboard'),
    
    # Dashboards by Role
    path('super-admin/dashboard/', views.super_admin_dashboard, name='super_admin_dashboard'),
    path('college-admin/dashboard/', views.college_admin_dashboard, name='college_admin_dashboard'),
    path('lab-manager/dashboard/', views.lab_manager_dashboard, name='lab_manager_dashboard'),
    path('student/dashboard/', views.student_dashboard, name='student_dashboard'),

    # Catalogs & Detail Pages
    path('catalog/labs/', views.catalog_labs_view, name='catalog_labs'),
    path('catalog/labs/<int:lab_id>/', views.lab_detail_view, name='lab_detail'),
    path('catalog/equipment/', views.catalog_equipment_view, name='catalog_equipment'),

    # Auth
    path('register/', views.register, name='register'),
    path('login/', auth_views.LoginView.as_view(template_name='registration/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    
    # Booking Actions
    path('book/', views.create_booking, name='create_booking'),
    path('booking/<int:booking_id>/status/<str:new_status>/', views.update_booking_status, name='update_status'),
    path('booking/<int:booking_id>/check-in/', views.booking_check_in, name='booking_check_in'),
    path('booking/<int:booking_id>/check-out/', views.booking_check_out, name='booking_check_out'),
    path('booking/<int:booking_id>/cancel/', views.cancel_booking, name='cancel_booking'),
    path('booking/<int:booking_id>/success/', views.booking_success, name='booking_success'),
    path('booking/<int:booking_id>/checkout/', views.payment_checkout, name='payment_checkout'),
    path('booking/<int:booking_id>/pay/', views.pay_booking, name='pay_booking'),
    
    # CRUD: Colleges
    path('admin-panel/colleges/', views.manage_colleges, name='manage_colleges'),
    path('admin-panel/colleges/add/', views.college_create, name='college_create'),
    path('admin-panel/colleges/edit/<int:college_id>/', views.college_edit, name='college_edit'),
    path('admin-panel/colleges/delete/<int:college_id>/', views.college_delete, name='college_delete'),

    # CRUD: Departments
    path('admin-panel/departments/', views.manage_departments, name='manage_departments'),
    path('admin-panel/departments/add/', views.department_create, name='department_create'),
    path('admin-panel/departments/edit/<int:dept_id>/', views.department_edit, name='department_edit'),
    path('admin-panel/departments/delete/<int:dept_id>/', views.department_delete, name='department_delete'),

    # CRUD: Users
    path('admin-panel/users/', views.manage_users, name='manage_users'),
    path('admin-panel/users/add/', views.user_create, name='user_create'),
    path('admin-panel/users/edit/<int:user_id>/', views.user_edit, name='user_edit'),
    path('admin-panel/users/delete/<int:user_id>/', views.user_delete, name='user_delete'),

    # CRUD: Labs
    path('admin-panel/labs/', views.manage_labs, name='manage_labs'),
    path('admin-panel/labs/add/', views.lab_create, name='lab_create'),
    path('admin-panel/labs/edit/<int:lab_id>/', views.lab_edit, name='lab_edit'),
    path('admin-panel/labs/delete/<int:lab_id>/', views.lab_delete, name='lab_delete'),
    
    # CRUD: Equipment
    path('admin-panel/equipment/', views.manage_equipment, name='manage_equipment'),
    path('admin-panel/equipment/add/', views.equipment_create, name='equipment_create'),
    path('admin-panel/equipment/edit/<int:eq_id>/', views.equipment_edit, name='equipment_edit'),
    path('admin-panel/equipment/delete/<int:eq_id>/', views.equipment_delete, name='equipment_delete'),
    
    # Analytics & Maintenance
    path('analytics/', views.analytics_view, name='analytics'),
    path('student-analytics/', views.student_analytics_view, name='student_analytics'),
    path('equipment/<int:eq_id>/toggle-maintenance/', views.toggle_maintenance, name='toggle_maintenance'),
    
    # Feedback, Maintenance Logs, Notifications, API
    path('feedback/add/<int:equipment_id>/', views.give_feedback, name='give_feedback'),
    path('admin-panel/maintenance/', views.manage_maintenance, name='manage_maintenance'),
    path('admin-panel/feedbacks/', views.manage_feedbacks, name='manage_feedbacks'),
    path('admin-panel/maintenance/add/<int:eq_id>/', views.add_maintenance, name='add_maintenance'),
    path('notifications/', views.notifications_view, name='notifications'),
    path('api/lab-equipment/<int:lab_id>/', views.get_lab_equipment_api, name='get_lab_equipment_api'),
]