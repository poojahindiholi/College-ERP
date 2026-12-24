from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import *

# Register your models here.


def get_admin_course_from_request(request):
    """Helper to get the course assigned to the current admin from request."""
    if not request.user.is_authenticated:
        return None
    if str(request.user.user_type) != '1':
        return None
    try:
        admin = Admin.objects.get(admin=request.user)
        if admin.is_super_admin:
            return None
        return admin.course
    except Admin.DoesNotExist:
        return None


class CourseFilteredAdminMixin:
    """
    Mixin for ModelAdmin classes that filters queryset and enforces
    object-level permissions based on the admin's assigned course.
    
    Subclasses should define `course_field` to specify how to filter:
    - 'course' for models with direct course FK
    - 'student__course' for models related to student
    - 'subject__course' for models related to subject
    - 'staff__course' for models related to staff
    """
    course_field = None
    
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        admin_course = get_admin_course_from_request(request)
        if admin_course and self.course_field:
            qs = qs.filter(**{self.course_field: admin_course})
        return qs
    
    def has_course_permission(self, request, obj):
        """Check if the admin has permission for this object's course."""
        admin_course = get_admin_course_from_request(request)
        if not admin_course:
            return True  # Super admin or non-admin
        if obj is None:
            return True
        
        target_course = None
        if self.course_field:
            target_course = getattr(obj, self.course_field.split('__')[0], None)
            # Handle nested lookups like student__course
            parts = self.course_field.split('__')
            for part in parts:
                if target_course is None:
                    break
                target_course = getattr(target_course, part, None)
        
        if target_course is None:
            # Try to get course directly from object
            target_course = getattr(obj, 'course', None)
        
        if target_course is None:
            return True  # Can't determine course, allow (fallback)
        
        return target_course == admin_course
    
    def has_view_permission(self, request, obj=None):
        if not super().has_view_permission(request, obj):
            return False
        return self.has_course_permission(request, obj)
    
    def has_change_permission(self, request, obj=None):
        if not super().has_change_permission(request, obj):
            return False
        return self.has_course_permission(request, obj)
    
    def has_delete_permission(self, request, obj=None):
        if not super().has_delete_permission(request, obj):
            return False
        return self.has_course_permission(request, obj)


class UserModel(UserAdmin):
    ordering = ('email',)
    
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        admin_course = get_admin_course_from_request(request)
        if admin_course:
            # Filter CustomUser to only show users from admin's course
            # user_type 1 = Admin, 2 = Staff, 3 = Student
            # We need to filter based on their profile
            from django.db.models import Q
            qs = qs.filter(
                Q(user_type='1', admin__course=admin_course) |
                Q(user_type='2', staff__course=admin_course) |
                Q(user_type='3', student__course=admin_course)
            )
        return qs
    
    def has_change_permission(self, request, obj=None):
        if not super().has_change_permission(request, obj):
            return False
        admin_course = get_admin_course_from_request(request)
        if not admin_course or not obj:
            return True
        # Check course based on user type
        if str(obj.user_type) == '1' and hasattr(obj, 'admin'):
            return obj.admin.course == admin_course or obj.admin.is_super_admin
        elif str(obj.user_type) == '2' and hasattr(obj, 'staff'):
            return obj.staff.course == admin_course
        elif str(obj.user_type) == '3' and hasattr(obj, 'student'):
            return obj.student.course == admin_course
        return True
    
    def has_delete_permission(self, request, obj=None):
        if not super().has_delete_permission(request, obj):
            return False
        admin_course = get_admin_course_from_request(request)
        if not admin_course or not obj:
            return True
        if str(obj.user_type) == '1' and hasattr(obj, 'admin'):
            return obj.admin.course == admin_course or obj.admin.is_super_admin
        elif str(obj.user_type) == '2' and hasattr(obj, 'staff'):
            return obj.staff.course == admin_course
        elif str(obj.user_type) == '3' and hasattr(obj, 'student'):
            return obj.student.course == admin_course
        return True


class AdminAdmin(CourseFilteredAdminMixin, admin.ModelAdmin):
    """Admin configuration for Admin/HOD model."""
    list_display = ('admin', 'admin_code', 'course', 'is_super_admin')
    list_filter = ('course', 'is_super_admin')
    search_fields = ('admin__first_name', 'admin__last_name', 'admin__email', 'admin_code')
    course_field = 'course'
    
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        admin_course = get_admin_course_from_request(request)
        if admin_course:
            qs = qs.filter(course=admin_course)
        return qs
    
    def has_change_permission(self, request, obj=None):
        if not super().has_change_permission(request, obj):
            return False
        # Prevent course admins from editing super admins
        if obj and obj.is_super_admin:
            admin_course = get_admin_course_from_request(request)
            if admin_course:
                return False
        return True
    
    def has_delete_permission(self, request, obj=None):
        if not super().has_delete_permission(request, obj):
            return False
        if obj and obj.is_super_admin:
            admin_course = get_admin_course_from_request(request)
            if admin_course:
                return False
        return True


class StudentAdmin(CourseFilteredAdminMixin, admin.ModelAdmin):
    filter_horizontal = ('subjects',)
    list_display = ('admin', 'course', 'session', 'semester', 'usn')
    list_filter = ('course', 'session', 'semester')
    search_fields = ('admin__first_name', 'admin__last_name', 'admin__email', 'usn')
    course_field = 'course'

    def get_form(self, request, obj=None, **kwargs):
        form = super().get_form(request, obj, **kwargs)
        # Filter subjects by student's course in the admin form
        if obj and obj.course_id:
            form.base_fields['subjects'].queryset = Subject.objects.filter(course=obj.course)
        return form


class StaffAdmin(CourseFilteredAdminMixin, admin.ModelAdmin):
    list_display = ('admin', 'course', 'designation', 'employee_id')
    list_filter = ('course', 'designation')
    search_fields = ('admin__first_name', 'admin__last_name', 'admin__email', 'employee_id')
    course_field = 'course'


class CourseAdmin(admin.ModelAdmin):
    list_display = ('name', 'created_at', 'updated_at')
    search_fields = ('name',)
    
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        admin_course = get_admin_course_from_request(request)
        if admin_course:
            qs = qs.filter(id=admin_course.id)
        return qs
    
    def has_change_permission(self, request, obj=None):
        if not super().has_change_permission(request, obj):
            return False
        admin_course = get_admin_course_from_request(request)
        if not admin_course or not obj:
            return True
        return obj.id == admin_course.id
    
    def has_delete_permission(self, request, obj=None):
        if not super().has_delete_permission(request, obj):
            return False
        admin_course = get_admin_course_from_request(request)
        if not admin_course or not obj:
            return True
        return obj.id == admin_course.id


class SubjectAdmin(CourseFilteredAdminMixin, admin.ModelAdmin):
    list_display = ('name', 'course', 'staff')
    list_filter = ('course',)
    search_fields = ('name', 'course__name', 'staff__admin__first_name')
    course_field = 'course'


class BookAdmin(CourseFilteredAdminMixin, admin.ModelAdmin):
    list_display = ('name', 'author', 'isbn', 'category', 'course', 'subject', 'total_copies', 'available_copies')
    list_filter = ('category', 'course', 'subject')
    search_fields = ('name', 'author', 'isbn')
    course_field = 'course'


class IssuedBookAdmin(CourseFilteredAdminMixin, admin.ModelAdmin):
    list_display = ('book', 'borrower_name', 'status', 'issued_date', 'expiry_date', 'returned_date', 'fine')
    list_filter = ('status', 'issued_date')
    search_fields = ('book__name', 'book__isbn', 'student__admin__first_name', 'staff__admin__first_name')
    date_hierarchy = 'issued_date'
    course_field = 'book__course'


class AttendanceAdmin(CourseFilteredAdminMixin, admin.ModelAdmin):
    list_display = ('subject', 'session', 'date', 'created_at')
    list_filter = ('subject__course', 'session', 'date')
    search_fields = ('subject__name',)
    course_field = 'subject__course'


class AttendanceReportAdmin(CourseFilteredAdminMixin, admin.ModelAdmin):
    list_display = ('student', 'attendance', 'status', 'created_at')
    list_filter = ('attendance__subject__course', 'status')
    search_fields = ('student__admin__first_name', 'student__admin__last_name')
    course_field = 'student__course'


class MarkAdmin(CourseFilteredAdminMixin, admin.ModelAdmin):
    list_display = ('student', 'subject', 'exam_type', 'marks_obtained', 'max_marks', 'semester', 'entered_by')
    list_filter = ('exam_type', 'semester', 'subject__course')
    search_fields = ('student__admin__first_name', 'student__admin__last_name', 'subject__name')
    course_field = 'student__course'


class StudentResultAdmin(CourseFilteredAdminMixin, admin.ModelAdmin):
    list_display = ('student', 'subject', 'test', 'exam', 'grade', 'sgpa')
    list_filter = ('grade', 'subject__course')
    search_fields = ('student__admin__first_name', 'student__admin__last_name', 'subject__name')
    course_field = 'student__course'


class ExamAdmin(CourseFilteredAdminMixin, admin.ModelAdmin):
    list_display = ('name', 'subject', 'session', 'date', 'time')
    list_filter = ('subject__course', 'session', 'date')
    search_fields = ('name', 'subject__name', 'room')
    course_field = 'subject__course'


class HallTicketAdmin(CourseFilteredAdminMixin, admin.ModelAdmin):
    list_display = ('ticket_no', 'student', 'exam')
    list_filter = ('exam__subject__course',)
    search_fields = ('ticket_no', 'student__admin__first_name', 'student__admin__last_name')
    course_field = 'student__course'


class NotificationStudentAdmin(CourseFilteredAdminMixin, admin.ModelAdmin):
    list_display = ('student', 'message', 'created_at')
    list_filter = ('student__course',)
    search_fields = ('student__admin__first_name', 'message')
    course_field = 'student__course'


class NotificationStaffAdmin(CourseFilteredAdminMixin, admin.ModelAdmin):
    list_display = ('staff', 'message', 'created_at')
    list_filter = ('staff__course',)
    search_fields = ('staff__admin__first_name', 'message')
    course_field = 'staff__course'


class LeaveReportStudentAdmin(CourseFilteredAdminMixin, admin.ModelAdmin):
    list_display = ('student', 'date', 'message', 'status', 'created_at')
    list_filter = ('student__course', 'status')
    search_fields = ('student__admin__first_name', 'message')
    course_field = 'student__course'


class LeaveReportStaffAdmin(CourseFilteredAdminMixin, admin.ModelAdmin):
    list_display = ('staff', 'date', 'message', 'status', 'created_at')
    list_filter = ('staff__course', 'status')
    search_fields = ('staff__admin__first_name', 'message')
    course_field = 'staff__course'


class FeedbackStudentAdmin(CourseFilteredAdminMixin, admin.ModelAdmin):
    list_display = ('student', 'feedback', 'reply', 'created_at')
    list_filter = ('student__course',)
    search_fields = ('student__admin__first_name', 'feedback')
    course_field = 'student__course'


class FeedbackStaffAdmin(CourseFilteredAdminMixin, admin.ModelAdmin):
    list_display = ('staff', 'feedback', 'reply', 'created_at')
    list_filter = ('staff__course',)
    search_fields = ('staff__admin__first_name', 'feedback')
    course_field = 'staff__course'


class PredictiveAlertAdmin(CourseFilteredAdminMixin, admin.ModelAdmin):
    list_display = ('student', 'alert_type', 'severity', 'status', 'title', 'created_at')
    list_filter = ('student__course', 'alert_type', 'severity', 'status')
    search_fields = ('student__admin__first_name', 'title', 'message')
    course_field = 'student__course'


class AuditLogAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'user_role', 'action', 'module', 'description_short', 'ip_address', 'timestamp')
    list_filter = ('user_role', 'action', 'module', 'timestamp')
    search_fields = ('description', 'user__first_name', 'user__last_name', 'user__email', 'ip_address')
    readonly_fields = ('id', 'user', 'user_id_display', 'user_role', 'action', 'module', 'description', 'ip_address', 'timestamp')
    ordering = ('-timestamp',)
    date_hierarchy = 'timestamp'

    def description_short(self, obj):
        return obj.description[:80] + '...' if len(obj.description) > 80 else obj.description
    description_short.short_description = 'Description'

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return request.user.is_superuser


# Unregister first to avoid AlreadyRegistered errors
try:
    admin.site.unregister(CustomUser)
except admin.sites.NotRegistered:
    pass
try:
    admin.site.unregister(Admin)
except admin.sites.NotRegistered:
    pass
try:
    admin.site.unregister(Student)
except admin.sites.NotRegistered:
    pass
try:
    admin.site.unregister(Staff)
except admin.sites.NotRegistered:
    pass
try:
    admin.site.unregister(Course)
except admin.sites.NotRegistered:
    pass
try:
    admin.site.unregister(Book)
except admin.sites.NotRegistered:
    pass
try:
    admin.site.unregister(IssuedBook)
except admin.sites.NotRegistered:
    pass
try:
    admin.site.unregister(Library)
except admin.sites.NotRegistered:
    pass
try:
    admin.site.unregister(Subject)
except admin.sites.NotRegistered:
    pass
try:
    admin.site.unregister(Session)
except admin.sites.NotRegistered:
    pass
try:
    admin.site.unregister(Exam)
except admin.sites.NotRegistered:
    pass
try:
    admin.site.unregister(HallTicket)
except admin.sites.NotRegistered:
    pass
try:
    admin.site.unregister(Mark)
except admin.sites.NotRegistered:
    pass
try:
    admin.site.unregister(StudentResult)
except admin.sites.NotRegistered:
    pass
try:
    admin.site.unregister(Attendance)
except admin.sites.NotRegistered:
    pass
try:
    admin.site.unregister(AttendanceReport)
except admin.sites.NotRegistered:
    pass
try:
    admin.site.unregister(NotificationStudent)
except admin.sites.NotRegistered:
    pass
try:
    admin.site.unregister(NotificationStaff)
except admin.sites.NotRegistered:
    pass
try:
    admin.site.unregister(LeaveReportStudent)
except admin.sites.NotRegistered:
    pass
try:
    admin.site.unregister(LeaveReportStaff)
except admin.sites.NotRegistered:
    pass
try:
    admin.site.unregister(FeedbackStudent)
except admin.sites.NotRegistered:
    pass
try:
    admin.site.unregister(FeedbackStaff)
except admin.sites.NotRegistered:
    pass
try:
    admin.site.unregister(PredictiveAlert)
except admin.sites.NotRegistered:
    pass


# Register all models with course-filtered admin
admin.site.register(CustomUser, UserModel)
admin.site.register(Admin, AdminAdmin)
admin.site.register(Staff, StaffAdmin)
admin.site.register(Student, StudentAdmin)
admin.site.register(Course, CourseAdmin)
admin.site.register(Book, BookAdmin)
admin.site.register(IssuedBook, IssuedBookAdmin)
admin.site.register(Library)
admin.site.register(Subject, SubjectAdmin)
admin.site.register(Session)
admin.site.register(Exam, ExamAdmin)
admin.site.register(HallTicket, HallTicketAdmin)
admin.site.register(Mark, MarkAdmin)
admin.site.register(StudentResult, StudentResultAdmin)
admin.site.register(Attendance, AttendanceAdmin)
admin.site.register(AttendanceReport, AttendanceReportAdmin)
admin.site.register(NotificationStudent, NotificationStudentAdmin)
admin.site.register(NotificationStaff, NotificationStaffAdmin)
admin.site.register(LeaveReportStudent, LeaveReportStudentAdmin)
admin.site.register(LeaveReportStaff, LeaveReportStaffAdmin)
admin.site.register(FeedbackStudent, FeedbackStudentAdmin)
admin.site.register(FeedbackStaff, FeedbackStaffAdmin)
admin.site.register(PredictiveAlert, PredictiveAlertAdmin)
admin.site.register(AuditLog, AuditLogAdmin)

