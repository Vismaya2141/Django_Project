from django.urls import path
from . import views

urlpatterns = [
    path('', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('admin_dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('employee_dashboard/', views.employee_dashboard, name='employee_dashboard'),
    path('profile/', views.profile_view, name='profile'),
    path('apply_leave/', views.apply_leave, name='apply_leave'),
    path('attendance/', views.mark_attendance, name='mark_attendance'),
    path('payslips/', views.my_payslips, name='my_payslips'),
    
    # HR Routes
    path('manage_employees/', views.manage_employees, name='manage_employees'),
    path('edit_employee/<int:emp_id>/', views.edit_employee, name='edit_employee'),
    path('delete_employee/<int:emp_id>/', views.delete_employee, name='delete_employee'),
    path('review_leaves/', views.review_leaves, name='review_leaves'),
    path('attendance_reports/', views.attendance_reports, name='attendance_reports'),
    path('export_attendance/', views.export_attendance_pdf, name='export_attendance_pdf'),
    path('upload_payslips/', views.upload_payslips, name='upload_payslips'),
    path('post_announcement/', views.post_announcement, name='post_announcement'),
]
