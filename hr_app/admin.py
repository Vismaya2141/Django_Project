from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import Employee, Leave, Attendance, Payslip, Announcement

class CustomUserAdmin(UserAdmin):
    model = Employee
    list_display = ['username', 'email', 'first_name', 'last_name', 'role', 'department']
    fieldsets = UserAdmin.fieldsets + (
        ('Employee Details', {'fields': ('role', 'department', 'phone_number', 'date_of_joining', 'profile_picture')}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        ('Employee Details', {'fields': ('role', 'department', 'phone_number', 'date_of_joining', 'profile_picture')}),
    )

admin.site.register(Employee, CustomUserAdmin)
admin.site.register(Leave)
admin.site.register(Attendance)
admin.site.register(Payslip)
admin.site.register(Announcement)
