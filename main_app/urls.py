from django.urls import path
from . import views, hod_views, staff_views, student_views, exam_views, marks_views, attendance_api_views, chatbot_views, alert_views, audit_views
from .EditResultView import EditResultView
from .exam_views import exam_list, create_exam, generate_hall_ticket, student_timetable, student_grade_card, staff_marks_entry

urlpatterns = [
    path('login/', views.login_page, name='login_page'),
    path('doLogin/', views.doLogin, name='doLogin'),
    path('logout/', views.logout_user, name='logout_user'),
    path('signup/', views.signup_page, name='signup_page'),
    path('do-signup/', views.do_signup, name='do_signup'),
    path('student-login/', views.student_login_page, name='student_login_page'),

    # Admin/HOD
    path('', views.login_page, name='home_page'),
    path('dashboard/', hod_views.admin_home, name='admin_home'),
    path('add-staff/', hod_views.add_staff, name='add_staff'),
    path('add-student/', hod_views.add_student, name='add_student'),
    path('add-course/', hod_views.add_course, name='add_course'),
    path('add-subject/', hod_views.add_subject, name='add_subject'),
    path('manage-staff/', hod_views.manage_staff, name='manage_staff'),
    path('manage-student/', hod_views.manage_student, name='manage_student'),
    path('manage-course/', hod_views.manage_course, name='manage_course'),
    path('manage-subject/', hod_views.manage_subject, name='manage_subject'),
    path('edit-staff/<int:staff_id>/', hod_views.edit_staff, name='edit_staff'),
    path('edit-student/<int:student_id>/', hod_views.edit_student, name='edit_student'),
    path('edit-course/<int:course_id>/', hod_views.edit_course, name='edit_course'),
    path('edit-subject/<int:subject_id>/', hod_views.edit_subject, name='edit_subject'),
    path('add-session/', hod_views.add_session, name='add_session'),
    path('manage-session/', hod_views.manage_session, name='manage_session'),
    path('edit-session/<int:session_id>/', hod_views.edit_session, name='edit_session'),
    path('delete-staff/<int:staff_id>/', hod_views.delete_staff, name='delete_staff'),
    path('delete-student/<int:student_id>/', hod_views.delete_student, name='delete_student'),
    path('delete-course/<int:course_id>/', hod_views.delete_course, name='delete_course'),
    path('delete-subject/<int:subject_id>/', hod_views.delete_subject, name='delete_subject'),
    path('delete-session/<int:session_id>/', hod_views.delete_session, name='delete_session'),
    path('manage-books/', hod_views.manage_books, name='manage_books'),
    path('edit-book/<int:book_id>/', hod_views.edit_book, name='edit_book'),
    path('delete-book/<int:book_id>/', hod_views.delete_book, name='delete_book'),
    path('student-attendance/<int:student_id>/', hod_views.view_student_attendance, name='view_student_attendance'),
    path('admin-view-attendance/', hod_views.admin_view_attendance, name='admin_view_attendance'),
    path('get-admin-attendance/', hod_views.get_admin_attendance, name='get_admin_attendance'),
    path('admin-notify-staff/', hod_views.admin_notify_staff, name='admin_notify_staff'),
    path('admin-notify-student/', hod_views.admin_notify_student, name='admin_notify_student'),
    path('send-student-notification/', hod_views.send_student_notification, name='send_student_notification'),
    path('send-staff-notification/', hod_views.send_staff_notification, name='send_staff_notification'),
    path('admin-view-profile/', hod_views.admin_view_profile, name='admin_view_profile'),
    path('staff-feedback-message/', hod_views.staff_feedback_message, name='staff_feedback_message'),
    path('student-feedback-message/', hod_views.student_feedback_message, name='student_feedback_message'),
    path('view-staff-leave/', hod_views.view_staff_leave, name='view_staff_leave'),
    path('view-student-leave/', hod_views.view_student_leave, name='view_student_leave'),
    path('check-email/', hod_views.check_email_availability, name='check_email_availability'),
    path('get-subjects-by-course/', hod_views.get_subjects_by_course, name='get_subjects_by_course'),
    path('get-attendance/', views.get_attendance, name='get_attendance'),

    # Staff
    path('staff-home/', staff_views.staff_home, name='staff_home'),
    path('staff-take-attendance/', staff_views.staff_take_attendance, name='staff_take_attendance'),
    path('get-students/', staff_views.get_students, name='get_students'),
    path('save-attendance/', staff_views.save_attendance, name='save_attendance'),
    path('staff-update-attendance/', staff_views.staff_update_attendance, name='staff_update_attendance'),
    path('get-student-attendance/', staff_views.get_student_attendance, name='get_student_attendance'),
    path('update-attendance/', staff_views.update_attendance, name='update_attendance'),
    path('staff-apply-leave/', staff_views.staff_apply_leave, name='staff_apply_leave'),
    path('staff-feedback/', staff_views.staff_feedback, name='staff_feedback'),
    path('staff-view-profile/', staff_views.staff_view_profile, name='staff_view_profile'),
    path('staff-fcm-token/', staff_views.staff_fcmtoken, name='staff_fcmtoken'),
    path('staff-view-notification/', staff_views.staff_view_notification, name='staff_view_notification'),
    path('staff-add-result/', staff_views.staff_add_result, name='staff_add_result'),
    path('fetch-student-result/', staff_views.fetch_student_result, name='fetch_student_result'),
    path('add-book/', staff_views.add_book, name='add_book'),
    path('issue-book/', staff_views.issue_book, name='issue_book'),
    path('view-issued-book/', staff_views.view_issued_book, name='view_issued_book'),
    path('return-book/<int:issued_id>/', staff_views.return_book, name='return_book'),
    path('staff-my-books/', staff_views.staff_my_issued_books, name='staff_my_issued_books'),

    # Student
    path('student-home/', student_views.student_home, name='student_home'),
    path('student-view-attendance/', student_views.student_view_attendance, name='student_view_attendance'),
    path('student-apply-leave/', student_views.student_apply_leave, name='student_apply_leave'),
    path('student-feedback/', student_views.student_feedback, name='student_feedback'),
    path('student-view-profile/', student_views.student_view_profile, name='student_view_profile'),
    path('student-fcm-token/', student_views.student_fcmtoken, name='student_fcmtoken'),
    path('student-view-notification/', student_views.student_view_notification, name='student_view_notification'),
    path('student-view-result/', student_views.student_view_result, name='student_view_result'),
    path('view-books/', student_views.view_books, name='view_books'),
    path('request-issue-book/', student_views.request_issue_book, name='request_issue_book'),
    path('my-issued-books/', student_views.my_issued_books, name='my_issued_books'),

    # Exam Module
    path('exam/', exam_list, name='exam_list'),
    path('exam/create/', create_exam, name='create_exam'),
    path('exam/<int:exam_id>/hall-ticket/', generate_hall_ticket, name='generate_hall_ticket'),
    path('student-exam-timetable/', student_timetable, name='student_timetable'),
    path('student-grade-card/', student_grade_card, name='student_grade_card'),
    path('staff-marks-entry/', staff_marks_entry, name='staff_marks_entry'),

    # Edit Result
    path('edit-result/', EditResultView.as_view(), name='edit_result'),

    # Marks Management Module
    path('marks/add/', marks_views.add_mark, name='add_mark'),
    path('marks/view/', marks_views.view_marks, name='view_marks'),
    path('marks/edit/<int:mark_id>/', marks_views.edit_mark, name='edit_mark'),
    path('marks/delete/<int:mark_id>/', marks_views.delete_mark, name='delete_mark'),
    path('marks/admin/', marks_views.admin_marks, name='admin_marks'),
    path('marks/admin-view-results/', marks_views.admin_view_results, name='admin_view_results'),
    path('marks/student/', marks_views.student_marks_view, name='student_marks_view'),
    path('marks/performance/', marks_views.performance_analysis, name='performance_analysis'),
    path('marks/chart-data/', marks_views.student_performance_chart, name='student_performance_chart'),
    path('marks/export-excel/', marks_views.export_marks_excel, name='export_marks_excel'),
    path('marks/report-card/', marks_views.generate_report_card_pdf, name='generate_report_card_pdf'),
    path('marks/get-student/', marks_views.get_student_by_usn, name='get_student_by_usn'),
    path('marks/get-students-by-subject/', marks_views.get_students_by_subject_session, name='get_students_by_subject_session'),

    # Attendance APIs
    path('api/attendance/overview/<int:student_id>/', attendance_api_views.api_attendance_overview, name='api_attendance_overview'),
    path('api/attendance/subject-wise/<int:student_id>/', attendance_api_views.api_attendance_subject_wise, name='api_attendance_subject_wise'),

    # Chatbot API
    path('api/chatbot/', chatbot_views.chatbot_query, name='chatbot_query'),

    # Predictive Alerts System
    path('alerts/dashboard/', alert_views.admin_alerts_dashboard, name='admin_alerts_dashboard'),
    path('alerts/run-analysis/', alert_views.run_alert_analysis, name='run_alert_analysis'),
    path('alerts/acknowledge/<int:alert_id>/', alert_views.acknowledge_alert, name='acknowledge_alert'),
    path('alerts/resolve/<int:alert_id>/', alert_views.resolve_alert, name='resolve_alert'),
    path('alerts/dismiss/<int:alert_id>/', alert_views.dismiss_alert, name='dismiss_alert'),
    path('alerts/detail/<int:alert_id>/', alert_views.alert_detail, name='alert_detail'),
    path('alerts/student/<int:student_id>/', alert_views.alerts_by_student, name='alerts_by_student'),
    path('alerts/api/stats/', alert_views.api_alert_stats, name='api_alert_stats'),
    path('my-alerts/', alert_views.student_alerts, name='student_alerts'),

    # Audit Logs
    path('audit-logs/', audit_views.audit_logs_dashboard, name='audit_logs_dashboard'),
    path('audit-logs/export-csv/', audit_views.export_audit_logs_csv, name='export_audit_logs_csv'),
]
