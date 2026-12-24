"""
Unit tests for the AI Chatbot module.
Run with: python manage.py test main_app.tests_chatbot
"""
import json
from django.test import TestCase, Client
from django.urls import reverse
from .models import CustomUser, Student, Course, Session, Subject, Staff, Attendance, AttendanceReport, Exam, Mark


class ChatbotSecurityTests(TestCase):
    """Test chatbot access control and security."""

    def setUp(self):
        self.client = Client()
        # Create a student user
        self.student_user = CustomUser.objects.create_user(
            email='student@test.com',
            password='testpass123',
            user_type='3',
            first_name='Test',
            last_name='Student'
        )
        self.course = Course.objects.create(name='Computer Science')
        self.session = Session.objects.create(
            start_year='2024-01-01',
            end_year='2025-01-01'
        )
        self.student = self.student_user.student
        self.student.course = self.course
        self.student.session = self.session
        self.student.usn = 'CS001'
        self.student.save()

        # Create a staff user
        self.staff_user = CustomUser.objects.create_user(
            email='staff@test.com',
            password='testpass123',
            user_type='2',
            first_name='Test',
            last_name='Staff'
        )

    def test_unauthenticated_access_denied(self):
        """Unauthenticated users should get 401."""
        response = self.client.post(
            reverse('chatbot_query'),
            data=json.dumps({'query': 'attendance'}),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 401)
        data = response.json()
        self.assertFalse(data['success'])

    def test_staff_access_denied(self):
        """Staff users should get 403."""
        self.client.force_login(self.staff_user)
        response = self.client.post(
            reverse('chatbot_query'),
            data=json.dumps({'query': 'attendance'}),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 403)
        data = response.json()
        self.assertFalse(data['success'])

    def test_student_access_allowed(self):
        """Student users should get 200."""
        self.client.force_login(self.student_user)
        response = self.client.post(
            reverse('chatbot_query'),
            data=json.dumps({'query': 'attendance'}),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data['success'])
        self.assertIn('response', data)

    def test_get_method_not_allowed(self):
        """GET requests should return 405."""
        self.client.force_login(self.student_user)
        response = self.client.get(reverse('chatbot_query'))
        self.assertEqual(response.status_code, 405)

    def test_empty_query_rejected(self):
        """Empty queries should return 400."""
        self.client.force_login(self.student_user)
        response = self.client.post(
            reverse('chatbot_query'),
            data=json.dumps({'query': ''}),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 400)


class ChatbotQueryTests(TestCase):
    """Test chatbot response logic for different query types."""

    def setUp(self):
        self.client = Client()
        self.student_user = CustomUser.objects.create_user(
            email='student2@test.com',
            password='testpass123',
            user_type='3',
            first_name='Alice',
            last_name='Smith'
        )
        self.course = Course.objects.create(name='Engineering')
        self.session = Session.objects.create(
            start_year='2024-01-01',
            end_year='2025-01-01'
        )
        self.student = self.student_user.student
        self.student.course = self.course
        self.student.session = self.session
        self.student.usn = 'EN001'
        self.student.save()
        self.staff_user = CustomUser.objects.create_user(
            email='staff2@test.com',
            password='testpass123',
            user_type='2',
            first_name='Prof',
            last_name='Jones'
        )
        self.staff = self.staff_user.staff
        self.staff.course = self.course
        self.staff.save()
        self.subject = Subject.objects.create(
            name='Mathematics',
            staff=self.staff,
            course=self.course
        )
        self.student.subjects.add(self.subject)

    def _chat(self, query):
        """Helper to send a chat query."""
        self.client.force_login(self.student_user)
        response = self.client.post(
            reverse('chatbot_query'),
            data=json.dumps({'query': query}),
            content_type='application/json'
        )
        return response.json()

    def test_attendance_query_no_data(self):
        """Attendance query with no data should return informative message."""
        data = self._chat('What is my attendance?')
        self.assertTrue(data['success'])
        self.assertIn('No attendance records found', data['response'])

    def test_attendance_query_with_data(self):
        """Attendance query with data should return statistics."""
        # Create attendance records
        attendance = Attendance.objects.create(
            session=self.session,
            subject=self.subject,
            date='2024-10-01'
        )
        AttendanceReport.objects.create(
            student=self.student,
            attendance=attendance,
            status=True
        )
        data = self._chat('Show my attendance')
        self.assertTrue(data['success'])
        self.assertIn('Total Classes', data['response'])
        self.assertIn('Present', data['response'])

    def test_marks_query_no_data(self):
        """Marks query with no data should return informative message."""
        data = self._chat('What are my marks?')
        self.assertTrue(data['success'])
        self.assertIn('No marks', data['response'])

    def test_marks_query_with_data(self):
        """Marks query with data should return marks."""
        Mark.objects.create(
            student=self.student,
            subject=self.subject,
            exam_type='Internal',
            marks_obtained=45,
            max_marks=50,
            semester=1,
            session=self.session
        )
        data = self._chat('marks')
        self.assertTrue(data['success'])
        self.assertIn('Mathematics', data['response'])
        self.assertIn('Internal', data['response'])

    def test_exam_query_no_data(self):
        """Exam query with no data should return informative message."""
        data = self._chat('When is my exam?')
        self.assertTrue(data['success'])
        self.assertIn('No exams', data['response'])

    def test_exam_query_with_data(self):
        """Exam query with data should return exam schedule."""
        from datetime import time, timedelta
        Exam.objects.create(
            name='Mid Term',
            subject=self.subject,
            session=self.session,
            date='2024-11-15',
            time=time(10, 0),
            duration=timedelta(hours=3),
            room='A101'
        )
        data = self._chat('exam schedule')
        self.assertTrue(data['success'])
        self.assertIn('Mid Term', data['response'])
        self.assertIn('A101', data['response'])

    def test_timetable_query(self):
        """Timetable query should return exam schedule."""
        data = self._chat('Show my timetable')
        self.assertTrue(data['success'])
        self.assertIn('Timetable', data['response'])

    def test_cgpa_query_no_data(self):
        """CGPA query with no data should return informative message."""
        data = self._chat('What is my CGPA?')
        self.assertTrue(data['success'])
        self.assertIn('No marks available', data['response'])

    def test_cgpa_query_with_data(self):
        """CGPA query with data should return calculated CGPA."""
        Mark.objects.create(
            student=self.student,
            subject=self.subject,
            exam_type='Internal',
            marks_obtained=45,
            max_marks=50,
            semester=1,
            session=self.session
        )
        Mark.objects.create(
            student=self.student,
            subject=self.subject,
            exam_type='External',
            marks_obtained=75,
            max_marks=100,
            semester=1,
            session=self.session
        )
        data = self._chat('cgpa')
        self.assertTrue(data['success'])
        self.assertIn('CGPA', data['response'])

    def test_help_query(self):
        """Help query should return supported commands."""
        data = self._chat('help')
        self.assertTrue(data['success'])
        self.assertIn('attendance', data['response'])
        self.assertIn('marks', data['response'])
        self.assertIn('CGPA', data['response'])

    def test_fallback_query(self):
        """Unknown query should return fallback message."""
        data = self._chat('random gibberish xyz123')
        self.assertTrue(data['success'])
        self.assertIn('did not understand', data['response'])

    def test_welcome_greeting(self):
        """Greeting queries should return help message."""
        data = self._chat('hello')
        self.assertTrue(data['success'])
        self.assertIn('help you with', data['response'])

