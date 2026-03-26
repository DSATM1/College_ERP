from django.contrib import admin
from .models import (
    Department, Course, Student, Faculty, Subject, ClassSchedule,
    Attendance, Examination, Result, FeeCategory, FeeStructure, FeePayment,
    LibraryMember, Author, Publisher, Book, BookIssue, Notification, AcademicYear
)


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ['name', 'code', 'created_at']
    search_fields = ['name', 'code']


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ['name', 'code', 'department', 'semester', 'credits']
    list_filter = ['department', 'semester']
    search_fields = ['name', 'code']


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ['roll_number', 'user', 'department', 'course', 'status']
    list_filter = ['status', 'department', 'course']
    search_fields = ['roll_number', 'user__first_name', 'user__last_name', 'user__email']


@admin.register(Faculty)
class FacultyAdmin(admin.ModelAdmin):
    list_display = ['employee_id', 'user', 'department', 'designation']
    list_filter = ['department', 'designation']
    search_fields = ['employee_id', 'user__first_name', 'user__last_name']


@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):
    list_display = ['code', 'name', 'course', 'department', 'credits']
    list_filter = ['department', 'course']
    search_fields = ['code', 'name']


@admin.register(ClassSchedule)
class ClassScheduleAdmin(admin.ModelAdmin):
    list_display = ['course', 'subject', 'faculty', 'day', 'start_time', 'room_number']
    list_filter = ['day', 'course']


@admin.register(Attendance)
class AttendanceAdmin(admin.ModelAdmin):
    list_display = ['student', 'subject', 'date', 'status']
    list_filter = ['status', 'date', 'subject']
    search_fields = ['student__user__first_name', 'student__roll_number']


@admin.register(Examination)
class ExaminationAdmin(admin.ModelAdmin):
    list_display = ['name', 'subject', 'exam_type', 'date', 'total_marks']
    list_filter = ['exam_type', 'date', 'subject']
    search_fields = ['name', 'subject__name']


@admin.register(Result)
class ResultAdmin(admin.ModelAdmin):
    list_display = ['student', 'examination', 'marks_obtained', 'grade']
    list_filter = ['examination', 'grade']
    search_fields = ['student__user__first_name', 'student__roll_number']


@admin.register(FeeCategory)
class FeeCategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'amount', 'is_recurring', 'due_date']


@admin.register(FeeStructure)
class FeeStructureAdmin(admin.ModelAdmin):
    list_display = ['department', 'course', 'semester', 'category', 'amount']
    list_filter = ['department', 'course', 'semester']


@admin.register(FeePayment)
class FeePaymentAdmin(admin.ModelAdmin):
    list_display = ['student', 'fee_structure', 'amount', 'paid_amount', 'status', 'payment_date']
    list_filter = ['status', 'payment_date']
    search_fields = ['student__user__first_name', 'student__roll_number']


@admin.register(LibraryMember)
class LibraryMemberAdmin(admin.ModelAdmin):
    list_display = ['membership_number', 'student', 'join_date', 'expiry_date', 'is_active']
    list_filter = ['is_active']


@admin.register(Author)
class AuthorAdmin(admin.ModelAdmin):
    list_display = ['name', 'country']
    search_fields = ['name']


@admin.register(Publisher)
class PublisherAdmin(admin.ModelAdmin):
    list_display = ['name', 'contact']
    search_fields = ['name']


@admin.register(Book)
class BookAdmin(admin.ModelAdmin):
    list_display = ['title', 'isbn', 'category', 'total_copies', 'available_copies', 'status']
    list_filter = ['status', 'category']
    search_fields = ['title', 'isbn']


@admin.register(BookIssue)
class BookIssueAdmin(admin.ModelAdmin):
    list_display = ['member', 'book', 'issue_date', 'due_date', 'status', 'fine_amount']
    list_filter = ['status', 'issue_date']
    search_fields = ['member__student__user__first_name', 'book__title']


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ['title', 'notification_type', 'department', 'is_active', 'created_at']
    list_filter = ['notification_type', 'is_active']


@admin.register(AcademicYear)
class AcademicYearAdmin(admin.ModelAdmin):
    list_display = ['year', 'start_date', 'end_date', 'is_current']
    list_filter = ['is_current']
