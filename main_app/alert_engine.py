"""
Predictive Alerts Engine for College ERP
Analyzes student data and generates alerts for:
- Low attendance risk
- Possibility of failing subjects
- Overall performance decline
"""

from django.db.models import Count, Q, Avg, Sum
from django.utils import timezone
from datetime import timedelta
from decimal import Decimal

from .models import (
    Student, Subject, Attendance, AttendanceReport, 
    Mark, StudentResult, PredictiveAlert, CustomUser
)


class PredictiveAlertEngine:
    """
    Engine to analyze student performance data and generate predictive alerts.
    """
    
    # Thresholds
    ATTENDANCE_CRITICAL = 60.0   # Below 60% attendance is critical
    ATTENDANCE_WARNING = 75.0    # Below 75% is warning
    MARKS_FAILING = 40.0         # Below 40% marks is failing risk
    MARKS_WARNING = 50.0         # Below 50% is warning
    PERFORMANCE_DECLINE = 15.0   # 15% drop in overall performance
    
    def __init__(self):
        self.alerts_created = 0
        self.alerts_updated = 0
    
    def analyze_all_students(self, course=None):
        """
        Run complete analysis on all students and generate/update alerts.
        Returns summary dict with counts.
        """
        students = Student.objects.all()
        if course:
            students = students.filter(course=course)
        
        for student in students:
            self._analyze_student_attendance(student)
            self._analyze_student_marks(student)
            self._analyze_overall_performance(student)
        
        return {
            'alerts_created': self.alerts_created,
            'alerts_updated': self.alerts_updated,
            'total_students_analyzed': students.count()
        }
    
    def analyze_student(self, student_id):
        """
        Analyze a single student and generate/update alerts.
        """
        try:
            student = Student.objects.get(id=student_id)
            self._analyze_student_attendance(student)
            self._analyze_student_marks(student)
            self._analyze_overall_performance(student)
            return True
        except Student.DoesNotExist:
            return False
    
    def _get_severity(self, value, critical_threshold, warning_threshold):
        """
        Determine severity based on value and thresholds.
        """
        if value < critical_threshold:
            return 'critical'
        elif value < warning_threshold:
            return 'high'
        elif value < warning_threshold + 10:
            return 'medium'
        else:
            return 'low'
    
    def _create_or_update_alert(self, student, alert_type, title, message, 
                                  metric_value, threshold, severity, 
                                  subject=None, recommendation=''):
        """
        Create a new alert or update existing one.
        """
        defaults = {
            'title': title,
            'message': message,
            'severity': severity,
            'status': 'active',
            'metric_value': metric_value,
            'threshold': threshold,
            'recommendation': recommendation,
        }
        
        alert, created = PredictiveAlert.objects.update_or_create(
            student=student,
            alert_type=alert_type,
            subject=subject,
            defaults=defaults
        )
        
        if created:
            self.alerts_created += 1
        else:
            self.alerts_updated += 1
        
        return alert
    
    def _analyze_student_attendance(self, student):
        """
        Analyze student attendance and generate alerts if needed.
        """
        # Get total attendance records for this student
        total_attendance = AttendanceReport.objects.filter(student=student).count()
        
        if total_attendance == 0:
            # No attendance data yet, skip
            return
        
        present_count = AttendanceReport.objects.filter(student=student, status=True).count()
        attendance_pct = (present_count / total_attendance) * 100
        
        # Determine if alert is needed
        if attendance_pct >= self.ATTENDANCE_WARNING:
            # Attendance is fine, dismiss any existing alert
            PredictiveAlert.objects.filter(
                student=student,
                alert_type='attendance',
                subject__isnull=True
            ).update(status='resolved')
            return
        
        # Determine severity
        severity = self._get_severity(
            attendance_pct, 
            self.ATTENDANCE_CRITICAL, 
            self.ATTENDANCE_WARNING
        )
        
        # Build message and recommendation
        if attendance_pct < self.ATTENDANCE_CRITICAL:
            title = f"CRITICAL: Very Low Attendance ({attendance_pct:.1f}%)"
            message = (f"{student.admin.first_name} {student.admin.last_name} has critically low "
                      f"attendance of {attendance_pct:.1f}%. Immediate intervention required. "
                      f"Student has been present for {present_count} out of {total_attendance} classes.")
            recommendation = ("1. Schedule immediate meeting with student and parents\n"
                            "2. Identify reasons for absence\n"
                            "3. Implement attendance improvement plan\n"
                            "4. Consider academic counseling")
        else:
            title = f"WARNING: Low Attendance ({attendance_pct:.1f}%)"
            message = (f"{student.admin.first_name} {student.admin.last_name} has low attendance "
                      f"of {attendance_pct:.1f}%. This may affect academic performance. "
                      f"Student has been present for {present_count} out of {total_attendance} classes.")
            recommendation = ("1. Monitor attendance closely\n"
                            "2. Send warning notice to student\n"
                            "3. Counsel student about importance of attendance")
        
        self._create_or_update_alert(
            student=student,
            alert_type='attendance',
            title=title,
            message=message,
            metric_value=round(attendance_pct, 2),
            threshold=self.ATTENDANCE_WARNING,
            severity=severity,
            recommendation=recommendation
        )
    
    def _analyze_student_marks(self, student):
        """
        Analyze student marks per subject and generate alerts for failing subjects.
        """
        subjects = student.subjects.all()
        
        for subject in subjects:
            # Get all marks for this student and subject
            marks = Mark.objects.filter(student=student, subject=subject)
            
            if not marks.exists():
                continue
            
            # Calculate weighted average
            total_obtained = Decimal('0')
            total_max = Decimal('0')
            
            for mark in marks:
                total_obtained += mark.marks_obtained
                total_max += mark.max_marks
            
            if total_max > 0:
                overall_pct = float((total_obtained / total_max) * 100)
            else:
                overall_pct = 0
            
            # Check if marks are concerning
            if overall_pct >= self.MARKS_WARNING:
                # Marks are fine, resolve any existing alert
                PredictiveAlert.objects.filter(
                    student=student,
                    alert_type='marks',
                    subject=subject
                ).update(status='resolved')
                continue
            
            # Determine severity
            severity = self._get_severity(
                overall_pct,
                self.MARKS_FAILING,
                self.MARKS_WARNING
            )
            
            # Build message
            if overall_pct < self.MARKS_FAILING:
                title = f"FAILING RISK: {subject.name} ({overall_pct:.1f}%)"
                message = (f"{student.admin.first_name} {student.admin.last_name} is at risk of "
                          f"failing {subject.name} with {overall_pct:.1f}% marks. "
                          f"Immediate academic intervention required.")
                recommendation = ("1. Arrange remedial classes\n"
                                "2. Assign mentor/tutor\n"
                                "3. Conduct extra assessment to identify weak areas\n"
                                "4. Meet with student to understand difficulties")
            else:
                title = f"LOW PERFORMANCE: {subject.name} ({overall_pct:.1f}%)"
                message = (f"{student.admin.first_name} {student.admin.last_name} has below average "
                          f"performance in {subject.name} with {overall_pct:.1f}% marks.")
                recommendation = ("1. Monitor performance closely\n"
                                "2. Encourage student to seek help\n"
                                "3. Provide additional study materials")
            
            self._create_or_update_alert(
                student=student,
                alert_type='marks',
                title=title,
                message=message,
                metric_value=round(overall_pct, 2),
                threshold=self.MARKS_FAILING,
                severity=severity,
                subject=subject,
                recommendation=recommendation
            )
    
    def _analyze_overall_performance(self, student):
        """
        Analyze overall performance trend and detect decline.
        """
        # Get StudentResult records
        results = StudentResult.objects.filter(student=student)
        
        if results.count() < 2:
            # Not enough data for trend analysis
            return
        
        # Calculate overall percentage for each result
        result_data = []
        for result in results:
            total = result.test + result.exam
            result_data.append({
                'total': total,
                'created_at': result.created_at
            })
        
        # Sort by date
        result_data.sort(key=lambda x: x['created_at'])
        
        # Compare recent vs older performance
        mid_point = len(result_data) // 2
        older_avg = sum(r['total'] for r in result_data[:mid_point]) / max(mid_point, 1)
        recent_avg = sum(r['total'] for r in result_data[mid_point:]) / max(len(result_data) - mid_point, 1)
        
        if older_avg == 0:
            return
        
        decline_pct = ((older_avg - recent_avg) / older_avg) * 100
        
        if decline_pct <= 0:
            # No decline, resolve any existing alert
            PredictiveAlert.objects.filter(
                student=student,
                alert_type='performance',
                subject__isnull=True
            ).update(status='resolved')
            return
        
        # Performance is declining
        if decline_pct >= self.PERFORMANCE_DECLINE:
            severity = 'high'
            title = f"PERFORMANCE DECLINE: {decline_pct:.1f}% drop"
            message = (f"{student.admin.first_name} {student.admin.last_name} shows a significant "
                      f"performance decline of {decline_pct:.1f}%. Earlier average: {older_avg:.1f}, "
                      f"Recent average: {recent_avg:.1f}.")
            recommendation = ("1. Schedule counseling session\n"
                            "2. Review study habits\n"
                            "3. Check for personal/health issues\n"
                            "4. Consider academic support services")
        else:
            severity = 'medium'
            title = f"Performance Decline: {decline_pct:.1f}% drop"
            message = (f"{student.admin.first_name} {student.admin.last_name} shows some performance "
                      f"decline of {decline_pct:.1f}%. Monitor closely.")
            recommendation = ("1. Monitor upcoming assessments\n"
                            "2. Encourage student to seek help if needed")
        
        self._create_or_update_alert(
            student=student,
            alert_type='performance',
            title=title,
            message=message,
            metric_value=round(decline_pct, 2),
            threshold=self.PERFORMANCE_DECLINE,
            severity=severity,
            recommendation=recommendation
        )
    
    def get_student_alert_summary(self, student_id):
        """
        Get a summary of alerts for a specific student.
        """
        try:
            student = Student.objects.get(id=student_id)
            alerts = PredictiveAlert.objects.filter(student=student, status='active')
            
            return {
                'student_name': f"{student.admin.first_name} {student.admin.last_name}",
                'total_active_alerts': alerts.count(),
                'critical_alerts': alerts.filter(severity='critical').count(),
                'high_alerts': alerts.filter(severity='high').count(),
                'medium_alerts': alerts.filter(severity='medium').count(),
                'low_alerts': alerts.filter(severity='low').count(),
                'attendance_alerts': alerts.filter(alert_type='attendance').count(),
                'marks_alerts': alerts.filter(alert_type='marks').count(),
                'performance_alerts': alerts.filter(alert_type='performance').count(),
            }
        except Student.DoesNotExist:
            return None
    
    def dismiss_resolved_alerts(self, days_old=30):
        """
        Dismiss alerts that have been resolved for more than specified days.
        """
        cutoff_date = timezone.now() - timedelta(days=days_old)
        count, _ = PredictiveAlert.objects.filter(
            status='resolved',
            updated_at__lt=cutoff_date
        ).update(status='dismissed')
        return count
    
    def get_alert_stats(self, course=None):
        """
        Get overall alert statistics.
        """
        alerts = PredictiveAlert.objects.all()
        if course:
            alerts = alerts.filter(student__course=course)
        
        return {
            'total_alerts': alerts.count(),
            'active_alerts': alerts.filter(status='active').count(),
            'critical_alerts': alerts.filter(status='active', severity='critical').count(),
            'high_alerts': alerts.filter(status='active', severity='high').count(),
            'medium_alerts': alerts.filter(status='active', severity='medium').count(),
            'low_alerts': alerts.filter(status='active', severity='low').count(),
            'attendance_alerts': alerts.filter(alert_type='attendance').count(),
            'marks_alerts': alerts.filter(alert_type='marks').count(),
            'performance_alerts': alerts.filter(alert_type='performance').count(),
            'students_with_alerts': alerts.values('student').distinct().count(),
        }
