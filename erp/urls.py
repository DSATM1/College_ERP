from django.urls import path
from . import views

urlpatterns = [
    path('', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('profile/', views.profile, name='profile'),
    
    path('departments/', views.department_list, name='department_list'),
    path('departments/create/', views.department_create, name='department_create'),
    path('departments/<int:pk>/edit/', views.department_edit, name='department_edit'),
    path('departments/<int:pk>/delete/', views.department_delete, name='department_delete'),
    
    path('courses/', views.course_list, name='course_list'),
    path('courses/create/', views.course_create, name='course_create'),
    path('courses/<int:pk>/edit/', views.course_edit, name='course_edit'),
    path('courses/<int:pk>/delete/', views.course_delete, name='course_delete'),
    
    path('students/', views.student_list, name='student_list'),
    path('students/create/', views.student_create, name='student_create'),
    path('students/<int:pk>/', views.student_detail, name='student_detail'),
    path('students/<int:pk>/edit/', views.student_edit, name='student_edit'),
    path('students/<int:pk>/delete/', views.student_delete, name='student_delete'),
    
    path('faculty/', views.faculty_list, name='faculty_list'),
    path('faculty/create/', views.faculty_create, name='faculty_create'),
    path('faculty/<int:pk>/', views.faculty_detail, name='faculty_detail'),
    path('faculty/<int:pk>/edit/', views.faculty_edit, name='faculty_edit'),
    path('faculty/<int:pk>/delete/', views.faculty_delete, name='faculty_delete'),
    
    path('subjects/', views.subject_list, name='subject_list'),
    path('subjects/create/', views.subject_create, name='subject_create'),
    path('subjects/<int:pk>/edit/', views.subject_edit, name='subject_edit'),
    path('subjects/<int:pk>/delete/', views.subject_delete, name='subject_delete'),
    
    path('attendance/', views.attendance_list, name='attendance_list'),
    path('attendance/mark/', views.attendance_mark, name='attendance_mark'),
    path('attendance/report/', views.attendance_report, name='attendance_report'),
    
    path('examinations/', views.examination_list, name='examination_list'),
    path('examinations/create/', views.examination_create, name='examination_create'),
    path('examinations/<int:pk>/', views.examination_detail, name='examination_detail'),
    path('examinations/<int:pk>/edit/', views.examination_edit, name='examination_edit'),
    
    path('results/', views.result_list, name='result_list'),
    path('results/entry/', views.result_entry, name='result_entry'),
    path('results/<int:exam_id>/bulk/', views.result_bulk_entry, name='result_bulk_entry'),
    path('results/student/<int:student_id>/', views.result_student_report, name='result_student_report'),
    
    path('fees/categories/', views.fee_category_list, name='fee_category_list'),
    path('fees/categories/create/', views.fee_category_create, name='fee_category_create'),
    path('fees/structure/', views.fee_structure_list, name='fee_structure_list'),
    path('fees/structure/create/', views.fee_structure_create, name='fee_structure_create'),
    path('fees/payments/', views.fee_payment_list, name='fee_payment_list'),
    path('fees/payments/create/', views.fee_payment_create, name='fee_payment_create'),
    path('fees/generate/', views.fee_generate, name='fee_generate'),
    path('fees/student/<int:student_id>/', views.fee_student_report, name='fee_student_report'),
    
    path('library/members/', views.library_member_list, name='library_member_list'),
    path('library/members/create/', views.library_member_create, name='library_member_create'),
    path('library/books/', views.book_list, name='book_list'),
    path('library/books/create/', views.book_create, name='book_create'),
    path('library/issue/', views.book_issue, name='book_issue'),
    path('library/issue/<int:issue_id>/return/', views.book_return, name='book_return'),
    path('library/issue/list/', views.book_issue_list, name='book_issue_list'),
    
    path('schedules/', views.schedule_list, name='schedule_list'),
    path('schedules/create/', views.schedule_create, name='schedule_create'),
    
    path('notifications/', views.notification_list, name='notification_list'),
    path('notifications/create/', views.notification_create, name='notification_create'),
    
    path('reports/', views.reports_dashboard, name='reports_dashboard'),
    path('reports/attendance/', views.report_attendance_summary, name='report_attendance_summary'),
    path('reports/examinations/', views.report_exam_summary, name='report_exam_summary'),
    path('reports/fees/', views.report_fee_summary, name='report_fee_summary'),
    
    path('export/students/', views.export_students_csv, name='export_students_csv'),
    path('export/attendance/', views.export_attendance_csv, name='export_attendance_csv'),
]
