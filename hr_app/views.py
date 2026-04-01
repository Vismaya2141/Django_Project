from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from .decorators import hr_required, employee_required
from django.contrib import messages

def login_view(request):
    # Actually drop the authentication session directly.
    # This prevents the browser "Continue where you left off"
    # and "cached views" from automatically bypassing the login page
    logout(request)
    if getattr(request, 'user', None) and getattr(request.user, 'is_authenticated', False):
         pass # Explicitly ignore, as we're logging them out.

    if request.method == 'POST':
        u = request.POST.get('username')
        p = request.POST.get('password')
        user = authenticate(request, username=u, password=p)
        if user is not None:
            login(request, user)
            if user.role == 'HR':
                return redirect('admin_dashboard')
            else:
                return redirect('employee_dashboard')
        else:
            messages.error(request, 'Invalid username or password')
    return render(request, 'login.html')

def logout_view(request):
    logout(request)
    return redirect('login')

@login_required
@hr_required
def admin_dashboard(request):
    from .models import Employee, Leave, Attendance, Announcement
    from django.utils import timezone
    today = timezone.now().date()
    
    context = {
        'total_employees': Employee.objects.count(),
        'on_leave_today': Leave.objects.filter(start_date__lte=today, end_date__gte=today, status='Approved').count(),
        'present_today': Attendance.objects.filter(date=today, status='Present').count(),
        'pending_leaves': Leave.objects.filter(status='Pending').count(),
        'recent_leaves': Leave.objects.all().order_by('-applied_on')[:5],
        'recent_announcements': Announcement.objects.all().order_by('-date_posted')[:3]
    }
    return render(request, 'admin_dashboard.html', context)

@login_required
@employee_required
def employee_dashboard(request):
    from .models import Attendance, Leave, Payslip, Announcement
    from django.utils import timezone
    today = timezone.now().date()
    current_month = today.month
    
    attendance_count = Attendance.objects.filter(employee=request.user, date__month=current_month, status='Present').count()
    latest_payslip = Payslip.objects.filter(employee=request.user).order_by('-year', '-month').first()
    announcements = Announcement.objects.all().order_by('-date_posted')[:3]
    recent_activity = Attendance.objects.filter(employee=request.user).order_by('-date')[:3]
    
    # Calculate Leave Balance (Assuming 20 total leaves per year as default)
    from django.db.models import Sum, F
    from datetime import timedelta
    
    current_year = today.year
    approved_leaves = Leave.objects.filter(
        employee=request.user, 
        status='Approved',
        start_date__year=current_year
    )
    
    total_leave_days_taken = sum((leave.end_date - leave.start_date).days + 1 for leave in approved_leaves)
    leave_balance = max(0, 20 - total_leave_days_taken)
    
    context = {
        'attendance_count': attendance_count,
        'leave_balance': leave_balance,
        'latest_payslip': latest_payslip,
        'announcements': announcements,
        'recent_activity': recent_activity
    }
    return render(request, 'employee_dashboard.html', context)

@login_required
def profile_view(request):
    from .forms import EmployeeProfileForm
    if request.method == 'POST':
        form = EmployeeProfileForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Profile updated successfully!')
            return redirect('profile')
    else:
        form = EmployeeProfileForm(instance=request.user)
    return render(request, 'profile.html', {'form': form})

@login_required
@employee_required
def apply_leave(request):
    from .forms import LeaveApplicationForm
    from .models import Leave
    if request.method == 'POST':
        form = LeaveApplicationForm(request.POST)
        if form.is_valid():
            leave = form.save(commit=False)
            leave.employee = request.user
            leave.save()
            messages.success(request, 'Leave application submitted successfully!')
            return redirect('apply_leave')
    else:
        form = LeaveApplicationForm()
    
    leaves = Leave.objects.filter(employee=request.user).order_by('-applied_on')
    return render(request, 'apply_leave.html', {'form': form, 'leaves': leaves})

@login_required
@employee_required
def mark_attendance(request):
    from .models import Attendance
    from django.utils import timezone
    today = timezone.now().date()
    attendance, created = Attendance.objects.get_or_create(employee=request.user, date=today)
    
    if request.method == 'POST':
        action = request.POST.get('action')
        now_time = timezone.now().time()
        if action == 'check_in' and not attendance.check_in:
            attendance.check_in = now_time
            attendance.save()
            messages.success(request, 'Checked in successfully!')
        elif action == 'check_out' and attendance.check_in and not attendance.check_out:
            attendance.check_out = now_time
            attendance.save()
            messages.success(request, 'Checked out successfully!')
        return redirect('mark_attendance')
        
    history = Attendance.objects.filter(employee=request.user).order_by('-date')
    return render(request, 'mark_attendance.html', {'attendance': attendance, 'history': history})

@login_required
@employee_required
def my_payslips(request):
    from .models import Payslip
    payslips = Payslip.objects.filter(employee=request.user).order_by('-year', '-month')
    return render(request, 'my_payslips.html', {'payslips': payslips})

@login_required
@hr_required
def manage_employees(request):
    from .models import Employee
    from .forms import EmployeeCreateForm
    
    if request.method == 'POST':
        form = EmployeeCreateForm(request.POST)
        if form.is_valid():
            employee = form.save(commit=False)
            
            # Use form's password
            raw_password = form.cleaned_data['password']
            employee.set_password(raw_password)
            employee.save()
            
            # Send welcome email
            from django.core.mail import send_mail
            from django.conf import settings
            
            subject = "Welcome to the ESS Portal - Your Login Credentials"
            message = f"""
Hello {employee.first_name},

Your account for the Employee Self-Service (ESS) Portal has been created.

Please use the following credentials to log in:
Username: {employee.username}
Password: {raw_password}

We recommend changing your password after your first login if the system allows it.

Best regards,
HR Team
            """
            
            try:
                send_mail(
                    subject,
                    message,
                    settings.EMAIL_HOST_USER,
                    [employee.email],
                    fail_silently=False,
                )
                messages.success(request, f'Employee {employee.username} created and welcome email sent!')
            except Exception as e:
                messages.warning(request, f'Employee {employee.username} created, but failed to send email: {e}')
                
            return redirect('manage_employees')
    else:
        form = EmployeeCreateForm()
        
    employees = Employee.objects.all().order_by('username')
    return render(request, 'manage_employees.html', {'employees': employees, 'form': form})

@login_required
@hr_required
def edit_employee(request, emp_id):
    from .models import Employee
    from .forms import EmployeeCreateForm
    employee = Employee.objects.get(id=emp_id)
    if request.method == 'POST':
        form = EmployeeCreateForm(request.POST, instance=employee)
        if form.is_valid():
            form.save()
            messages.success(request, f'Employee {employee.username} updated successfully!')
            return redirect('manage_employees')
    else:
        form = EmployeeCreateForm(instance=employee)
    return render(request, 'edit_employee.html', {'form': form, 'emp': employee})

@login_required
@hr_required
def delete_employee(request, emp_id):
    from .models import Employee
    if request.method == 'POST':
        employee = Employee.objects.get(id=emp_id)
        if employee != request.user:
            employee.delete()
            messages.success(request, f'Employee {employee.username} deleted successfully!')
        else:
            messages.error(request, 'You cannot delete yourself!')
    return redirect('manage_employees')

@login_required
@hr_required
def review_leaves(request):
    from .models import Leave
    
    if request.method == 'POST':
        leave_id = request.POST.get('leave_id')
        action = request.POST.get('action')
        leave = Leave.objects.get(id=leave_id)
        if action == 'approve':
            leave.status = 'Approved'
            messages.success(request, f'Leave for {leave.employee.username} approved.')
        elif action == 'reject':
            leave.status = 'Rejected'
            messages.warning(request, f'Leave for {leave.employee.username} rejected.')
        leave.save()
        return redirect('review_leaves')
        
    pending_leaves = Leave.objects.filter(status='Pending').order_by('applied_on')
    history_leaves = Leave.objects.exclude(status='Pending').order_by('-applied_on')[:20]
    return render(request, 'review_leaves.html', {'pending_leaves': pending_leaves, 'history_leaves': history_leaves})

@login_required
@hr_required
def attendance_reports(request):
    from .models import Attendance
    from django.utils import timezone
    today = timezone.now().date()
    
    today_attendance = Attendance.objects.filter(date=today).order_by('employee__username')
    return render(request, 'attendance_reports.html', {'today_attendance': today_attendance, 'today': today})

@login_required
@hr_required
def export_attendance_pdf(request):
    import io
    from django.http import HttpResponse
    from .models import Attendance
    from django.utils import timezone
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import letter
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
    from reportlab.lib.styles import getSampleStyleSheet
    
    today = timezone.now().date()
    today_attendance = Attendance.objects.filter(date=today).order_by('employee__username')
    
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="attendance_report_{today}.pdf"'
    
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter)
    elements = []
    
    styles = getSampleStyleSheet()
    elements.append(Paragraph(f"Attendance Report - {today.strftime('%d %b, %Y')}", styles['Title']))
    elements.append(Spacer(1, 20))
    
    data = [['Employee', 'Department', 'Check In', 'Check Out', 'Status']]
    
    for record in today_attendance:
        emp_name = record.employee.get_full_name() if record.employee.get_full_name() else record.employee.username
        dept = record.employee.department if record.employee.department else "-"
        check_in = record.check_in.strftime("%I:%M %p") if record.check_in else "-"
        check_out = record.check_out.strftime("%I:%M %p") if record.check_out else "-"
        
        data.append([emp_name, dept, check_in, check_out, record.status])
        
    t = Table(data)
    t.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.grey),
        ('TEXTCOLOR', (0,0), (-1,0), colors.whitesmoke),
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
        ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
        ('BOTTOMPADDING', (0,0), (-1,0), 12),
        ('BACKGROUND', (0,1), (-1,-1), colors.beige),
        ('GRID', (0,0), (-1,-1), 1, colors.black)
    ]))
    
    elements.append(t)
    doc.build(elements)
    
    pdf = buffer.getvalue()
    buffer.close()
    response.write(pdf)
    
    return response

@login_required
@hr_required
def upload_payslips(request):
    from .forms import PayslipUploadForm
    from .models import Payslip
    
    if request.method == 'POST':
        form = PayslipUploadForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            messages.success(request, 'Payslip uploaded successfully!')
            return redirect('upload_payslips')
    else:
        form = PayslipUploadForm()
        
    recent_payslips = Payslip.objects.all().order_by('-uploaded_on')[:10]
    return render(request, 'upload_payslips.html', {'form': form, 'recent_payslips': recent_payslips})

@login_required
@hr_required
def post_announcement(request):
    from .forms import AnnouncementForm
    from .models import Announcement
    
    if request.method == 'POST':
        form = AnnouncementForm(request.POST)
        if form.is_valid():
            announcement = form.save(commit=False)
            announcement.posted_by = request.user
            announcement.save()
            messages.success(request, 'Announcement posted successfully!')
            return redirect('admin_dashboard')
    else:
        form = AnnouncementForm()
        
    return render(request, 'post_announcement.html', {'form': form})