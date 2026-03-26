from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.http import HttpResponse, JsonResponse, FileResponse
from django.views.decorators.http import require_http_methods
from django.core.paginator import Paginator
from django.db.models import Q, Count, Sum, Avg
from django.utils import timezone
from django.urls import reverse
from datetime import datetime, timedelta
import csv
import io
from .models import (
    Department, Course, Student, Faculty, Subject, ClassSchedule,
    Attendance, Examination, Result, FeeCategory, FeeStructure, FeePayment,
    LibraryMember, Book, Author, Publisher, BookIssue, Notification, AcademicYear
)


def is_admin(user):
    return user.is_superuser


def is_faculty(user):
    return hasattr(user, 'faculty')


def is_student(user):
    return hasattr(user, 'student')


def role_required(*roles):
    def decorator(view_func):
        def wrapper(request, *args, **kwargs):
            if request.user.is_superuser:
                return view_func(request, *args, **kwargs)
            user_role = None
            if hasattr(request.user, 'faculty'):
                user_role = 'faculty'
            elif hasattr(request.user, 'student'):
                user_role = 'student'
            if user_role in roles:
                return view_func(request, *args, **kwargs)
            messages.error(request, 'Access denied.')
            return redirect('dashboard')
        return wrapper
    return decorator


def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        if user:
            login(request, user)
            messages.success(request, f'Welcome back, {user.get_full_name() or user.username}!')
            return redirect('dashboard')
        messages.error(request, 'Invalid credentials.')
    return render(request, 'erp/login.html')


def logout_view(request):
    logout(request)
    messages.success(request, 'Logged out successfully.')
    return redirect('login')


@login_required
def dashboard(request):
    context = {}
    if request.user.is_superuser:
        context['total_students'] = Student.objects.count()
        context['total_faculty'] = Faculty.objects.count()
        context['total_departments'] = Department.objects.count()
        context['total_books'] = Book.objects.count()
        context['pending_fees'] = FeePayment.objects.filter(status='pending').count()
        context['recent_notifications'] = Notification.objects.filter(is_active=True)[:5]
    elif hasattr(request.user, 'student'):
        student = request.user.student
        context['attendance_percentage'] = get_attendance_percentage(student)
        context['total_results'] = Result.objects.filter(student=student).count()
        context['pending_fees'] = FeePayment.objects.filter(student=student, status='pending').count()
        context['issued_books'] = BookIssue.objects.filter(member=student.library_membership, status='issued').count()
        context['upcoming_exams'] = Examination.objects.filter(
            date__gte=timezone.now().date(),
            subject__course=student.course
        ).order_by('date')[:5]
    elif hasattr(request.user, 'faculty'):
        faculty = request.user.faculty
        context['assigned_subjects'] = Subject.objects.filter(faculty=faculty).count()
        context['today_schedule'] = ClassSchedule.objects.filter(
            faculty=faculty,
            day=timezone.now().weekday() + 1
        ).order_by('start_time')
        context['pending_attendance'] = Attendance.objects.filter(marked_by=faculty).count()
    return render(request, 'erp/dashboard.html', context)


def get_attendance_percentage(student):
    total = Attendance.objects.filter(student=student).count()
    if total == 0:
        return 0
    present = Attendance.objects.filter(student=student, status='present').count()
    return round((present / total) * 100, 1)


@login_required
def department_list(request):
    if not request.user.is_superuser:
        return redirect('dashboard')
    departments = Department.objects.all().order_by('name')
    return render(request, 'erp/departments/list.html', {'departments': departments})


@login_required
def department_create(request):
    if not request.user.is_superuser:
        return redirect('dashboard')
    if request.method == 'POST':
        name = request.POST.get('name')
        code = request.POST.get('code')
        description = request.POST.get('description')
        Department.objects.create(name=name, code=code, description=description)
        messages.success(request, 'Department created successfully.')
        return redirect('department_list')
    return render(request, 'erp/departments/form.html')


@login_required
def department_edit(request, pk):
    if not request.user.is_superuser:
        return redirect('dashboard')
    department = get_object_or_404(Department, pk=pk)
    if request.method == 'POST':
        department.name = request.POST.get('name')
        department.code = request.POST.get('code')
        department.description = request.POST.get('description')
        department.save()
        messages.success(request, 'Department updated successfully.')
        return redirect('department_list')
    return render(request, 'erp/departments/form.html', {'department': department})


@login_required
def department_delete(request, pk):
    if not request.user.is_superuser:
        return redirect('dashboard')
    department = get_object_or_404(Department, pk=pk)
    department.delete()
    messages.success(request, 'Department deleted successfully.')
    return redirect('department_list')


@login_required
def course_list(request):
    if not request.user.is_superuser:
        return redirect('dashboard')
    courses = Course.objects.select_related('department').all().order_by('department__name', 'name')
    return render(request, 'erp/courses/list.html', {'courses': courses})


@login_required
def course_create(request):
    if not request.user.is_superuser:
        return redirect('dashboard')
    if request.method == 'POST':
        Course.objects.create(
            name=request.POST.get('name'),
            code=request.POST.get('code'),
            department_id=request.POST.get('department'),
            credits=request.POST.get('credits'),
            semester=request.POST.get('semester'),
            description=request.POST.get('description')
        )
        messages.success(request, 'Course created successfully.')
        return redirect('course_list')
    departments = Department.objects.all()
    return render(request, 'erp/courses/form.html', {'departments': departments})


@login_required
def course_edit(request, pk):
    if not request.user.is_superuser:
        return redirect('dashboard')
    course = get_object_or_404(Course, pk=pk)
    if request.method == 'POST':
        course.name = request.POST.get('name')
        course.code = request.POST.get('code')
        course.department_id = request.POST.get('department')
        course.credits = request.POST.get('credits')
        course.semester = request.POST.get('semester')
        course.description = request.POST.get('description')
        course.save()
        messages.success(request, 'Course updated successfully.')
        return redirect('course_list')
    departments = Department.objects.all()
    return render(request, 'erp/courses/form.html', {'course': course, 'departments': departments})


@login_required
def course_delete(request, pk):
    if not request.user.is_superuser:
        return redirect('dashboard')
    course = get_object_or_404(Course, pk=pk)
    course.delete()
    messages.success(request, 'Course deleted successfully.')
    return redirect('course_list')


@login_required
def student_list(request):
    if not (request.user.is_superuser or hasattr(request.user, 'faculty')):
        return redirect('dashboard')
    students = Student.objects.select_related('user', 'department', 'course').all()
    if hasattr(request.user, 'faculty'):
        faculty = request.user.faculty
        subjects = Subject.objects.filter(faculty=faculty).values_list('course', flat=True)
        students = students.filter(course_id__in=subjects)
    search = request.GET.get('search')
    if search:
        students = students.filter(
            Q(roll_number__icontains=search) |
            Q(user__first_name__icontains=search) |
            Q(user__last_name__icontains=search) |
            Q(user__email__icontains=search)
        )
    department_id = request.GET.get('department')
    if department_id:
        students = students.filter(department_id=department_id)
    paginator = Paginator(students, 20)
    page = request.GET.get('page')
    students = paginator.get_page(page)
    departments = Department.objects.all()
    return render(request, 'erp/students/list.html', {
        'students': students,
        'departments': departments
    })


@login_required
def student_create(request):
    if not request.user.is_superuser:
        return redirect('dashboard')
    if request.method == 'POST':
        email = request.POST.get('email')
        if User.objects.filter(username=email).exists():
            messages.error(request, 'A user with this email already exists.')
            return redirect('student_create')
        user = User.objects.create_user(
            username=email,
            email=email,
            password=request.POST.get('password') or 'password123',
            first_name=request.POST.get('first_name'),
            last_name=request.POST.get('last_name')
        )
        Student.objects.create(
            user=user,
            roll_number=request.POST.get('roll_number'),
            admission_number=request.POST.get('admission_number'),
            department_id=request.POST.get('department'),
            course_id=request.POST.get('course'),
            gender=request.POST.get('gender'),
            phone=request.POST.get('phone') or '',
            address=request.POST.get('address') or '',
            date_of_birth=request.POST.get('date_of_birth'),
            date_of_admission=request.POST.get('date_of_admission'),
            blood_group=request.POST.get('blood_group') or '',
            guardian_name=request.POST.get('guardian_name'),
            guardian_phone=request.POST.get('guardian_phone'),
            guardian_relation=request.POST.get('guardian_relation') or ''
        )
        messages.success(request, 'Student created successfully.')
        return redirect('student_list')
    departments = Department.objects.all()
    courses = Course.objects.all()
    return render(request, 'erp/students/form.html', {
        'departments': departments,
        'courses': courses
    })


@login_required
def student_detail(request, pk):
    student = get_object_or_404(Student, pk=pk)
    if not (request.user.is_superuser or 
            (hasattr(request.user, 'faculty') and request.user.faculty in student.course.subjects.values_list('faculty', flat=True)) or
            request.user.student == student):
        return redirect('dashboard')
    attendances = Attendance.objects.filter(student=student).order_by('-date')[:10]
    results = Result.objects.filter(student=student).select_related('examination', 'examination__subject')
    fees = FeePayment.objects.filter(student=student).order_by('-created_at')[:10]
    books = BookIssue.objects.filter(member__student=student).order_by('-issue_date')[:5]
    return render(request, 'erp/students/detail.html', {
        'student': student,
        'attendances': attendances,
        'results': results,
        'fees': fees,
        'books': books
    })


@login_required
def student_edit(request, pk):
    if not request.user.is_superuser:
        return redirect('dashboard')
    student = get_object_or_404(Student, pk=pk)
    if request.method == 'POST':
        student.user.first_name = request.POST.get('first_name')
        student.user.last_name = request.POST.get('last_name')
        student.user.email = request.POST.get('email')
        student.user.save()
        student.roll_number = request.POST.get('roll_number')
        student.phone = request.POST.get('phone')
        student.address = request.POST.get('address')
        student.guardian_name = request.POST.get('guardian_name')
        student.guardian_phone = request.POST.get('guardian_phone')
        student.guardian_relation = request.POST.get('guardian_relation')
        student.save()
        messages.success(request, 'Student updated successfully.')
        return redirect('student_list')
    departments = Department.objects.all()
    courses = Course.objects.filter(department=student.department)
    return render(request, 'erp/students/form.html', {
        'student': student,
        'departments': departments,
        'courses': courses
    })


@login_required
def student_delete(request, pk):
    if not request.user.is_superuser:
        return redirect('dashboard')
    student = get_object_or_404(Student, pk=pk)
    student.user.delete()
    messages.success(request, 'Student deleted successfully.')
    return redirect('student_list')


@login_required
def faculty_list(request):
    if not request.user.is_superuser:
        return redirect('dashboard')
    faculty = Faculty.objects.select_related('user', 'department').all().order_by('employee_id')
    search = request.GET.get('search')
    if search:
        faculty = faculty.filter(
            Q(employee_id__icontains=search) |
            Q(user__first_name__icontains=search) |
            Q(user__last_name__icontains=search) |
            Q(user__email__icontains=search)
        )
    paginator = Paginator(faculty, 20)
    page = request.GET.get('page')
    faculty = paginator.get_page(page)
    return render(request, 'erp/faculty/list.html', {'faculty': faculty})


@login_required
def faculty_create(request):
    if not request.user.is_superuser:
        return redirect('dashboard')
    if request.method == 'POST':
        email = request.POST.get('email')
        if User.objects.filter(username=email).exists():
            messages.error(request, 'A user with this email already exists.')
            return redirect('faculty_create')
        user = User.objects.create_user(
            username=email,
            email=email,
            password=request.POST.get('password') or 'password123',
            first_name=request.POST.get('first_name'),
            last_name=request.POST.get('last_name')
        )
        Faculty.objects.create(
            user=user,
            employee_id=request.POST.get('employee_id'),
            department_id=request.POST.get('department'),
            gender=request.POST.get('gender'),
            phone=request.POST.get('phone') or '',
            address=request.POST.get('address') or '',
            date_of_joining=request.POST.get('date_of_joining') or None,
            designation=request.POST.get('designation') or '',
            qualification=request.POST.get('qualification') or ''
        )
        messages.success(request, 'Faculty created successfully.')
        return redirect('faculty_list')
    departments = Department.objects.all()
    return render(request, 'erp/faculty/form.html', {'departments': departments})


@login_required
def faculty_detail(request, pk):
    if not request.user.is_superuser:
        return redirect('dashboard')
    faculty = get_object_or_404(Faculty, pk=pk)
    subjects = Subject.objects.filter(faculty=faculty)
    schedules = ClassSchedule.objects.filter(faculty=faculty)
    return render(request, 'erp/faculty/detail.html', {
        'faculty': faculty,
        'subjects': subjects,
        'schedules': schedules
    })


@login_required
def faculty_edit(request, pk):
    if not request.user.is_superuser:
        return redirect('dashboard')
    faculty = get_object_or_404(Faculty, pk=pk)
    if request.method == 'POST':
        faculty.user.first_name = request.POST.get('first_name')
        faculty.user.last_name = request.POST.get('last_name')
        faculty.user.email = request.POST.get('email')
        faculty.user.save()
        faculty.department_id = request.POST.get('department')
        faculty.designation = request.POST.get('designation')
        faculty.qualification = request.POST.get('qualification')
        faculty.phone = request.POST.get('phone')
        faculty.address = request.POST.get('address')
        faculty.save()
        messages.success(request, 'Faculty updated successfully.')
        return redirect('faculty_list')
    departments = Department.objects.all()
    return render(request, 'erp/faculty/form.html', {
        'faculty': faculty,
        'departments': departments
    })


@login_required
def faculty_delete(request, pk):
    if not request.user.is_superuser:
        return redirect('dashboard')
    faculty = get_object_or_404(Faculty, pk=pk)
    faculty.user.delete()
    messages.success(request, 'Faculty deleted successfully.')
    return redirect('faculty_list')


@login_required
def subject_list(request):
    if not request.user.is_superuser:
        return redirect('dashboard')
    subjects = Subject.objects.select_related('course', 'department', 'faculty').all().order_by('code')
    return render(request, 'erp/subjects/list.html', {'subjects': subjects})


@login_required
def subject_create(request):
    if not request.user.is_superuser:
        return redirect('dashboard')
    if request.method == 'POST':
        Subject.objects.create(
            name=request.POST.get('name'),
            code=request.POST.get('code'),
            course_id=request.POST.get('course'),
            department_id=request.POST.get('department'),
            credits=request.POST.get('credits'),
            faculty_id=request.POST.get('faculty')
        )
        messages.success(request, 'Subject created successfully.')
        return redirect('subject_list')
    departments = Department.objects.all()
    courses = Course.objects.all()
    faculty = Faculty.objects.all()
    return render(request, 'erp/subjects/form.html', {
        'departments': departments,
        'courses': courses,
        'faculty': faculty
    })


@login_required
def subject_edit(request, pk):
    if not request.user.is_superuser:
        return redirect('dashboard')
    subject = get_object_or_404(Subject, pk=pk)
    if request.method == 'POST':
        subject.name = request.POST.get('name')
        subject.code = request.POST.get('code')
        subject.course_id = request.POST.get('course')
        subject.department_id = request.POST.get('department')
        subject.credits = request.POST.get('credits')
        subject.faculty_id = request.POST.get('faculty')
        subject.save()
        messages.success(request, 'Subject updated successfully.')
        return redirect('subject_list')
    departments = Department.objects.all()
    courses = Course.objects.all()
    faculty = Faculty.objects.all()
    return render(request, 'erp/subjects/form.html', {
        'subject': subject,
        'departments': departments,
        'courses': courses,
        'faculty': faculty
    })


@login_required
def subject_delete(request, pk):
    if not request.user.is_superuser:
        return redirect('dashboard')
    subject = get_object_or_404(Subject, pk=pk)
    subject.delete()
    messages.success(request, 'Subject deleted successfully.')
    return redirect('subject_list')


@login_required
def attendance_list(request):
    if not (request.user.is_superuser or hasattr(request.user, 'faculty') or hasattr(request.user, 'student')):
        return redirect('dashboard')
    attendances = Attendance.objects.select_related('student', 'student__user', 'subject')
    if hasattr(request.user, 'student'):
        attendances = attendances.filter(student=request.user.student)
    elif hasattr(request.user, 'faculty'):
        subjects = Subject.objects.filter(faculty=request.user.faculty).values_list('id', flat=True)
        attendances = attendances.filter(subject_id__in=subjects)
    date_from = request.GET.get('date_from')
    date_to = request.GET.get('date_to')
    if date_from:
        attendances = attendances.filter(date__gte=date_from)
    if date_to:
        attendances = attendances.filter(date__lte=date_to)
    student_id = request.GET.get('student')
    if student_id:
        attendances = attendances.filter(student_id=student_id)
    subject_id = request.GET.get('subject')
    if subject_id:
        attendances = attendances.filter(subject_id=subject_id)
    paginator = Paginator(attendances, 30)
    page = request.GET.get('page')
    attendances = paginator.get_page(page)
    subjects = Subject.objects.all()
    students = Student.objects.all()
    return render(request, 'erp/attendance/list.html', {
        'attendances': attendances,
        'subjects': subjects,
        'students': students
    })


@login_required
def attendance_mark(request):
    if not (request.user.is_superuser or hasattr(request.user, 'faculty')):
        return redirect('dashboard')
    faculty = request.user.faculty if hasattr(request.user, 'faculty') else None
    subjects = Subject.objects.filter(faculty=faculty) if faculty else Subject.objects.all()
    if request.method == 'POST':
        subject_id = request.POST.get('subject')
        date = request.POST.get('date')
        student_ids = request.POST.getlist('student_ids')
        statuses = request.POST.getlist('statuses')
        for i, student_id in enumerate(student_ids):
            Attendance.objects.update_or_create(
                student_id=student_id,
                subject_id=subject_id,
                date=date,
                defaults={
                    'status': statuses[i],
                    'marked_by': faculty
                }
            )
        messages.success(request, 'Attendance marked successfully.')
        return redirect('attendance_list')
    subject_id = request.GET.get('subject')
    subject = Subject.objects.get(id=subject_id) if subject_id else None
    students = Student.objects.filter(course=subject.course) if subject else []
    return render(request, 'erp/attendance/mark.html', {
        'subjects': subjects,
        'subject': subject,
        'students': students
    })


@login_required
def attendance_report(request):
    if not request.user.is_superuser:
        return redirect('dashboard')
    students = Student.objects.select_related('user').all()
    student_id = request.GET.get('student')
    if student_id:
        student = Student.objects.get(id=student_id)
        attendances = Attendance.objects.filter(student=student)
        total = attendances.count()
        present = attendances.filter(status='present').count()
        absent = attendances.filter(status='absent').count()
        late = attendances.filter(status='late').count()
        percentage = round((present / total) * 100, 1) if total > 0 else 0
        return render(request, 'erp/attendance/report.html', {
            'student': student,
            'total': total,
            'present': present,
            'absent': absent,
            'late': late,
            'percentage': percentage
        })
    return render(request, 'erp/attendance/report.html', {'students': students})


@login_required
def examination_list(request):
    if not (request.user.is_superuser or hasattr(request.user, 'faculty') or hasattr(request.user, 'student')):
        return redirect('dashboard')
    examinations = Examination.objects.select_related('subject').all().order_by('-date')
    if hasattr(request.user, 'student'):
        examinations = examinations.filter(subject__course=request.user.student.course)
    elif hasattr(request.user, 'faculty'):
        subjects = Subject.objects.filter(faculty=request.user.faculty).values_list('id', flat=True)
        examinations = examinations.filter(subject_id__in=subjects)
    paginator = Paginator(examinations, 20)
    page = request.GET.get('page')
    examinations = paginator.get_page(page)
    return render(request, 'erp/examinations/list.html', {'examinations': examinations})


@login_required
def examination_create(request):
    if not request.user.is_superuser:
        return redirect('dashboard')
    if request.method == 'POST':
        Examination.objects.create(
            name=request.POST.get('name'),
            subject_id=request.POST.get('subject'),
            exam_type=request.POST.get('exam_type'),
            date=request.POST.get('date'),
            total_marks=request.POST.get('total_marks'),
            passing_marks=request.POST.get('passing_marks'),
            duration_minutes=request.POST.get('duration_minutes'),
            semester=request.POST.get('semester'),
            description=request.POST.get('description')
        )
        messages.success(request, 'Examination created successfully.')
        return redirect('examination_list')
    subjects = Subject.objects.all()
    return render(request, 'erp/examinations/form.html', {'subjects': subjects})


@login_required
def examination_detail(request, pk):
    examination = get_object_or_404(Examination, pk=pk)
    results = Result.objects.filter(examination=examination).select_related('student', 'student__user')
    return render(request, 'erp/examinations/detail.html', {
        'examination': examination,
        'results': results
    })


@login_required
def examination_edit(request, pk):
    if not request.user.is_superuser:
        return redirect('dashboard')
    examination = get_object_or_404(Examination, pk=pk)
    if request.method == 'POST':
        examination.name = request.POST.get('name')
        examination.subject_id = request.POST.get('subject')
        examination.exam_type = request.POST.get('exam_type')
        examination.date = request.POST.get('date')
        examination.total_marks = request.POST.get('total_marks')
        examination.passing_marks = request.POST.get('passing_marks')
        examination.duration_minutes = request.POST.get('duration_minutes')
        examination.semester = request.POST.get('semester')
        examination.description = request.POST.get('description')
        examination.save()
        messages.success(request, 'Examination updated successfully.')
        return redirect('examination_list')
    subjects = Subject.objects.all()
    return render(request, 'erp/examinations/form.html', {
        'examination': examination,
        'subjects': subjects
    })


@login_required
def result_list(request):
    if not (request.user.is_superuser or hasattr(request.user, 'faculty') or hasattr(request.user, 'student')):
        return redirect('dashboard')
    results = Result.objects.select_related('student', 'student__user', 'examination', 'examination__subject').all()
    if hasattr(request.user, 'student'):
        results = results.filter(student=request.user.student)
    elif hasattr(request.user, 'faculty'):
        subjects = Subject.objects.filter(faculty=request.user.faculty).values_list('id', flat=True)
        examinations = Examination.objects.filter(subject_id__in=subjects).values_list('id', flat=True)
        results = results.filter(examination_id__in=examinations)
    paginator = Paginator(results, 30)
    page = request.GET.get('page')
    results = paginator.get_page(page)
    return render(request, 'erp/results/list.html', {'results': results})


@login_required
def result_entry(request):
    if not (request.user.is_superuser or hasattr(request.user, 'faculty')):
        return redirect('dashboard')
    if request.method == 'POST':
        examination_id = request.POST.get('examination')
        student_id = request.POST.get('student')
        marks = request.POST.get('marks')
        result, created = Result.objects.update_or_create(
            student_id=student_id,
            examination_id=examination_id,
            defaults={'marks_obtained': marks}
        )
        messages.success(request, 'Result saved successfully.')
        return redirect('result_list')
    examinations = Examination.objects.all()
    students = Student.objects.all()
    return render(request, 'erp/results/entry.html', {
        'examinations': examinations,
        'students': students
    })


@login_required
def result_bulk_entry(request, exam_id):
    if not (request.user.is_superuser or hasattr(request.user, 'faculty')):
        return redirect('dashboard')
    examination = get_object_or_404(Examination, pk=exam_id)
    students = Student.objects.filter(course=examination.subject.course, semester=examination.semester)
    if request.method == 'POST':
        for student in students:
            marks_key = f'marks_{student.id}'
            if marks_key in request.POST:
                Result.objects.update_or_create(
                    student=student,
                    examination=examination,
                    defaults={'marks_obtained': request.POST[marks_key]}
                )
        messages.success(request, 'Results saved successfully.')
        return redirect('examination_detail', pk=exam_id)
    return render(request, 'erp/results/bulk_entry.html', {
        'examination': examination,
        'students': students
    })


@login_required
def result_student_report(request, student_id):
    if not (request.user.is_superuser or 
            (hasattr(request.user, 'student') and request.user.student.id == student_id)):
        return redirect('dashboard')
    student = get_object_or_404(Student, pk=student_id)
    results = Result.objects.filter(student=student).select_related('examination', 'examination__subject')
    total_marks = sum([r.marks_obtained for r in results])
    avg_marks = total_marks / len(results) if results else 0
    return render(request, 'erp/results/student_report.html', {
        'student': student,
        'results': results,
        'total_marks': total_marks,
        'avg_marks': round(avg_marks, 2)
    })


@login_required
def fee_category_list(request):
    if not request.user.is_superuser:
        return redirect('dashboard')
    categories = FeeCategory.objects.all()
    return render(request, 'erp/fees/category_list.html', {'categories': categories})


@login_required
def fee_category_create(request):
    if not request.user.is_superuser:
        return redirect('dashboard')
    if request.method == 'POST':
        FeeCategory.objects.create(
            name=request.POST.get('name'),
            description=request.POST.get('description'),
            amount=request.POST.get('amount'),
            is_recurring=request.POST.get('is_recurring') == 'on',
            due_date=request.POST.get('due_date') or None
        )
        messages.success(request, 'Fee category created successfully.')
        return redirect('fee_category_list')
    return render(request, 'erp/fees/category_form.html')


@login_required
def fee_structure_list(request):
    if not request.user.is_superuser:
        return redirect('dashboard')
    structures = FeeStructure.objects.select_related('department', 'course', 'category').all()
    return render(request, 'erp/fees/structure_list.html', {'structures': structures})


@login_required
def fee_structure_create(request):
    if not request.user.is_superuser:
        return redirect('dashboard')
    if request.method == 'POST':
        FeeStructure.objects.create(
            department_id=request.POST.get('department'),
            course_id=request.POST.get('course'),
            semester=request.POST.get('semester'),
            category_id=request.POST.get('category'),
            amount=request.POST.get('amount'),
            is_compulsory=request.POST.get('is_compulsory') == 'on'
        )
        messages.success(request, 'Fee structure created successfully.')
        return redirect('fee_structure_list')
    departments = Department.objects.all()
    courses = Course.objects.all()
    categories = FeeCategory.objects.all()
    return render(request, 'erp/fees/structure_form.html', {
        'departments': departments,
        'courses': courses,
        'categories': categories
    })


@login_required
def fee_payment_list(request):
    if not (request.user.is_superuser or hasattr(request.user, 'student')):
        return redirect('dashboard')
    payments = FeePayment.objects.select_related('student', 'student__user', 'fee_structure', 'fee_structure__category')
    if hasattr(request.user, 'student'):
        payments = payments.filter(student=request.user.student)
    student_id = request.GET.get('student')
    if student_id:
        payments = payments.filter(student_id=student_id)
    status = request.GET.get('status')
    if status:
        payments = payments.filter(status=status)
    paginator = Paginator(payments, 30)
    page = request.GET.get('page')
    payments = paginator.get_page(page)
    students = Student.objects.all()
    return render(request, 'erp/fees/payment_list.html', {
        'payments': payments,
        'students': students
    })


@login_required
def fee_payment_create(request):
    if not request.user.is_superuser:
        return redirect('dashboard')
    if request.method == 'POST':
        student_id = request.POST.get('student')
        amount = request.POST.get('amount')
        method = request.POST.get('payment_method')
        payment = FeePayment.objects.create(
            student_id=student_id,
            fee_structure_id=request.POST.get('fee_structure'),
            amount=amount,
            paid_amount=amount,
            status='paid',
            payment_date=timezone.now().date(),
            payment_method=method,
            transaction_id=request.POST.get('transaction_id')
        )
        messages.success(request, 'Payment recorded successfully.')
        return redirect('fee_payment_list')
    students = Student.objects.all()
    fee_structures = FeeStructure.objects.all()
    return render(request, 'erp/fees/payment_form.html', {
        'students': students,
        'fee_structures': fee_structures
    })


@login_required
def fee_generate(request):
    if not request.user.is_superuser:
        return redirect('dashboard')
    if request.method == 'POST':
        course_id = request.POST.get('course')
        semester = request.POST.get('semester')
        structures = FeeStructure.objects.filter(course_id=course_id, semester=semester)
        students = Student.objects.filter(course_id=course_id, status='active')
        for student in students:
            for structure in structures:
                FeePayment.objects.get_or_create(
                    student=student,
                    fee_structure=structure,
                    defaults={
                        'amount': structure.amount,
                        'status': 'pending'
                    }
                )
        messages.success(request, f'Fees generated for {students.count()} students.')
        return redirect('fee_payment_list')
    courses = Course.objects.all()
    return render(request, 'erp/fees/generate.html', {'courses': courses})


@login_required
def fee_student_report(request, student_id):
    if not (request.user.is_superuser or 
            (hasattr(request.user, 'student') and request.user.student.id == student_id)):
        return redirect('dashboard')
    student = get_object_or_404(Student, pk=student_id)
    payments = FeePayment.objects.filter(student=student)
    total_payable = payments.aggregate(Sum('amount'))['amount__sum'] or 0
    total_paid = payments.filter(status='paid').aggregate(Sum('paid_amount'))['paid_amount__sum'] or 0
    total_pending = total_payable - total_paid
    return render(request, 'erp/fees/student_report.html', {
        'student': student,
        'payments': payments,
        'total_payable': total_payable,
        'total_paid': total_paid,
        'total_pending': total_pending
    })


@login_required
def library_member_list(request):
    if not request.user.is_superuser:
        return redirect('dashboard')
    members = LibraryMember.objects.select_related('student', 'student__user').all()
    return render(request, 'erp/library/member_list.html', {'members': members})


@login_required
def library_member_create(request):
    if not request.user.is_superuser:
        return redirect('dashboard')
    if request.method == 'POST':
        student_id = request.POST.get('student')
        student = Student.objects.get(id=student_id)
        LibraryMember.objects.create(
            student=student,
            membership_number=request.POST.get('membership_number'),
            join_date=request.POST.get('join_date'),
            expiry_date=request.POST.get('expiry_date'),
            max_books=request.POST.get('max_books', 5)
        )
        messages.success(request, 'Library member created successfully.')
        return redirect('library_member_list')
    students = Student.objects.filter(library_membership__isnull=True)
    return render(request, 'erp/library/member_form.html', {'students': students})


@login_required
def book_list(request):
    books = Book.objects.all()
    search = request.GET.get('search')
    if search:
        books = books.filter(
            Q(title__icontains=search) |
            Q(isbn__icontains=search) |
            Q(authors__name__icontains=search)
        )
    category = request.GET.get('category')
    if category:
        books = books.filter(category=category)
    categories = Book.objects.values_list('category', flat=True).distinct()
    paginator = Paginator(books, 20)
    page = request.GET.get('page')
    books = paginator.get_page(page)
    return render(request, 'erp/library/book_list.html', {
        'books': books,
        'categories': categories
    })


@login_required
def book_create(request):
    if not request.user.is_superuser:
        return redirect('dashboard')
    if request.method == 'POST':
        book = Book.objects.create(
            title=request.POST.get('title'),
            isbn=request.POST.get('isbn'),
            publisher_id=request.POST.get('publisher'),
            category=request.POST.get('category'),
            edition=request.POST.get('edition'),
            publication_year=request.POST.get('publication_year'),
            total_copies=request.POST.get('total_copies', 1),
            available_copies=request.POST.get('available_copies', 1),
            shelf_location=request.POST.get('shelf_location'),
            price=request.POST.get('price', 0)
        )
        authors = request.POST.getlist('authors')
        book.authors.set(authors)
        messages.success(request, 'Book created successfully.')
        return redirect('book_list')
    authors = Author.objects.all()
    publishers = Publisher.objects.all()
    return render(request, 'erp/library/book_form.html', {
        'authors': authors,
        'publishers': publishers
    })


@login_required
def book_issue(request):
    if not request.user.is_superuser:
        return redirect('dashboard')
    if request.method == 'POST':
        member_id = request.POST.get('member')
        book_id = request.POST.get('book')
        issue_date = request.POST.get('issue_date')
        due_date = request.POST.get('due_date')
        BookIssue.objects.create(
            member_id=member_id,
            book_id=book_id,
            issue_date=issue_date,
            due_date=due_date
        )
        book = Book.objects.get(id=book_id)
        book.available_copies -= 1
        if book.available_copies == 0:
            book.status = 'issued'
        book.save()
        messages.success(request, 'Book issued successfully.')
        return redirect('book_issue_list')
    members = LibraryMember.objects.filter(is_active=True)
    books = Book.objects.filter(status='available', available_copies__gt=0)
    return render(request, 'erp/library/book_issue.html', {
        'members': members,
        'books': books
    })


@login_required
def book_return(request, issue_id):
    if not request.user.is_superuser:
        return redirect('dashboard')
    issue = get_object_or_404(BookIssue, pk=issue_id)
    if issue.status == 'issued':
        issue.status = 'returned'
        issue.return_date = timezone.now().date()
        if issue.return_date > issue.due_date:
            days_late = (issue.return_date - issue.due_date).days
            issue.fine_amount = days_late * 10
        issue.save()
        issue.book.available_copies += 1
        issue.book.status = 'available'
        issue.book.save()
        messages.success(request, 'Book returned successfully.')
    return redirect('book_issue_list')


@login_required
def book_issue_list(request):
    issues = BookIssue.objects.select_related('member', 'member__student__user', 'book').all()
    status = request.GET.get('status')
    if status:
        issues = issues.filter(status=status)
    paginator = Paginator(issues, 30)
    page = request.GET.get('page')
    issues = paginator.get_page(page)
    return render(request, 'erp/library/book_issue_list.html', {'issues': issues})


@login_required
def notification_list(request):
    if not request.user.is_superuser:
        return redirect('dashboard')
    notifications = Notification.objects.all().order_by('-created_at')
    paginator = Paginator(notifications, 20)
    page = request.GET.get('page')
    notifications = paginator.get_page(page)
    return render(request, 'erp/notifications/list.html', {'notifications': notifications})


@login_required
def notification_create(request):
    if not request.user.is_superuser:
        return redirect('dashboard')
    if request.method == 'POST':
        Notification.objects.create(
            title=request.POST.get('title'),
            message=request.POST.get('message'),
            notification_type=request.POST.get('notification_type'),
            department_id=request.POST.get('department') or None,
            target_users=request.POST.get('target_users'),
            created_by=request.user
        )
        messages.success(request, 'Notification sent successfully.')
        return redirect('notification_list')
    departments = Department.objects.all()
    return render(request, 'erp/notifications/form.html', {'departments': departments})


@login_required
def schedule_list(request):
    if not request.user.is_superuser:
        return redirect('dashboard')
    schedules = ClassSchedule.objects.select_related('course', 'subject', 'faculty').all()
    course_id = request.GET.get('course')
    if course_id:
        schedules = schedules.filter(course_id=course_id)
    semester = request.GET.get('semester')
    if semester:
        schedules = schedules.filter(semester=semester)
    courses = Course.objects.all()
    return render(request, 'erp/schedules/list.html', {
        'schedules': schedules,
        'courses': courses
    })


@login_required
def schedule_create(request):
    if not request.user.is_superuser:
        return redirect('dashboard')
    if request.method == 'POST':
        ClassSchedule.objects.create(
            course_id=request.POST.get('course'),
            subject_id=request.POST.get('subject'),
            faculty_id=request.POST.get('faculty'),
            day=request.POST.get('day'),
            start_time=request.POST.get('start_time'),
            end_time=request.POST.get('end_time'),
            room_number=request.POST.get('room_number'),
            semester=request.POST.get('semester')
        )
        messages.success(request, 'Schedule created successfully.')
        return redirect('schedule_list')
    courses = Course.objects.all()
    subjects = Subject.objects.all()
    faculty = Faculty.objects.all()
    return render(request, 'erp/schedules/form.html', {
        'courses': courses,
        'subjects': subjects,
        'faculty': faculty
    })


@login_required
def reports_dashboard(request):
    if not request.user.is_superuser:
        return redirect('dashboard')
    return render(request, 'erp/reports/dashboard.html')


@login_required
def report_attendance_summary(request):
    if not request.user.is_superuser:
        return redirect('dashboard')
    department_id = request.GET.get('department')
    course_id = request.GET.get('course')
    semester = request.GET.get('semester')
    students = Student.objects.select_related('user', 'department', 'course')
    if department_id:
        students = students.filter(department_id=department_id)
    if course_id:
        students = students.filter(course_id=course_id)
    if semester:
        students = students.filter(course__semester=semester)
    student_data = []
    for student in students:
        total = Attendance.objects.filter(student=student).count()
        present = Attendance.objects.filter(student=student, status='present').count()
        percentage = round((present / total) * 100, 1) if total > 0 else 0
        student_data.append({
            'student': student,
            'total': total,
            'present': present,
            'percentage': percentage
        })
    departments = Department.objects.all()
    courses = Course.objects.all()
    return render(request, 'erp/reports/attendance_summary.html', {
        'student_data': student_data,
        'departments': departments,
        'courses': courses
    })


@login_required
def report_exam_summary(request):
    if not request.user.is_superuser:
        return redirect('dashboard')
    examinations = Examination.objects.select_related('subject').all()
    exam_data = []
    for exam in examinations:
        results = Result.objects.filter(examination=exam)
        total_students = results.count()
        avg_marks = results.aggregate(Avg('marks_obtained'))['marks_obtained__avg'] or 0
        passed = results.filter(marks_obtained__gte=exam.passing_marks).count()
        pass_percentage = round((passed / total_students) * 100, 1) if total_students > 0 else 0
        exam_data.append({
            'exam': exam,
            'total_students': total_students,
            'avg_marks': round(avg_marks, 2),
            'passed': passed,
            'pass_percentage': pass_percentage
        })
    return render(request, 'erp/reports/exam_summary.html', {'exam_data': exam_data})


@login_required
def report_fee_summary(request):
    if not request.user.is_superuser:
        return redirect('dashboard')
    departments = Department.objects.all()
    department_id = request.GET.get('department')
    course_id = request.GET.get('course')
    fee_data = []
    payments = FeePayment.objects.all()
    if department_id:
        payments = payments.filter(student__department_id=department_id)
    if course_id:
        payments = payments.filter(student__course_id=course_id)
    total_amount = payments.aggregate(Sum('amount'))['amount__sum'] or 0
    total_paid = payments.filter(status='paid').aggregate(Sum('paid_amount'))['paid_amount__sum'] or 0
    total_pending = total_amount - total_paid
    return render(request, 'erp/reports/fee_summary.html', {
        'total_amount': total_amount,
        'total_paid': total_paid,
        'total_pending': total_pending,
        'departments': departments
    })


@login_required
def export_students_csv(request):
    if not request.user.is_superuser:
        return redirect('dashboard')
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="students.csv"'
    writer = csv.writer(response)
    writer.writerow(['Roll No', 'Name', 'Email', 'Department', 'Course', 'Phone', 'Status'])
    for student in Student.objects.select_related('user', 'department', 'course').all():
        writer.writerow([
            student.roll_number,
            student.user.get_full_name(),
            student.user.email,
            student.department.name,
            student.course.name,
            student.phone,
            student.status
        ])
    return response


@login_required
def export_attendance_csv(request):
    if not request.user.is_superuser:
        return redirect('dashboard')
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="attendance.csv"'
    writer = csv.writer(response)
    writer.writerow(['Date', 'Student', 'Subject', 'Status'])
    attendances = Attendance.objects.select_related('student', 'student__user', 'subject').all()[:500]
    for attendance in attendances:
        writer.writerow([
            attendance.date,
            attendance.student.user.get_full_name(),
            attendance.subject.name,
            attendance.status
        ])
    return response


@login_required
def profile(request):
    user = request.user
    if hasattr(user, 'student'):
        return redirect('student_detail', pk=user.student.id)
    elif hasattr(user, 'faculty'):
        return redirect('faculty_detail', pk=user.faculty.id)
    return redirect('dashboard')
