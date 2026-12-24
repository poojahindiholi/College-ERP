import json
import requests
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render, reverse
from django.views.decorators.csrf import csrf_exempt
from django.conf import settings

from .EmailBackend import EmailBackend
from .audit_logger import log_activity
from .models import Attendance, Session, Subject, Admin, Staff, Student
from .forms import SignupForm
from .models import CustomUser

# Create your views here.


def login_page(request):
    if request.user.is_authenticated:
        if request.user.user_type == '1':
            return redirect(reverse("admin_home"))
        elif request.user.user_type == '2':
            return redirect(reverse("staff_home"))
        else:
            return redirect(reverse("student_home"))
    return render(request, 'main_app/login.html', {'recaptcha_site_key': settings.RECAPTCHA_SITE_KEY})


def doLogin(request, **kwargs):
    if request.method != 'POST':
        return HttpResponse("<h4>Denied</h4>")
    else:
        # Google reCAPTCHA verification
        captcha_token = request.POST.get('g-recaptcha-response')
        if not captcha_token:
            messages.error(request, 'Please complete the reCAPTCHA verification.')
            return redirect('/')

        captcha_url = "https://www.google.com/recaptcha/api/siteverify"
        data = {
            'secret': settings.RECAPTCHA_SECRET_KEY,
            'response': captcha_token
        }
        # Make request
        try:
            captcha_server = requests.post(url=captcha_url, data=data, timeout=10)
            response = captcha_server.json()
            if not response.get('success'):
                messages.error(request, 'Invalid Captcha. Try Again')
                return redirect('/')
        except requests.RequestException:
            messages.error(request, 'Captcha verification service is unavailable. Please try again later.')
            return redirect('/')
        except Exception:
            messages.error(request, 'Captcha could not be verified. Try Again')
            return redirect('/')
        
        #Authenticate
        user = EmailBackend.authenticate(request, username=request.POST.get('email'), password=request.POST.get('password'))
        if user != None:
            login(request, user)
            
            # Store admin course in session for course-based filtering
            if user.user_type == '1':
                try:
                    admin = Admin.objects.get(admin=user)
                    if admin.course and not admin.is_super_admin:
                        request.session['admin_course_id'] = admin.course.id
                        request.session['admin_course_name'] = admin.course.name
                    else:
                        # Clear any existing course session for super admins
                        request.session.pop('admin_course_id', None)
                        request.session.pop('admin_course_name', None)
                except Admin.DoesNotExist:
                    pass
            
            # Handle "Remember Me" functionality
            remember_me = request.POST.get('remember')
            if remember_me:
                # Set session to expire when browser closes = False
                # Session will last for 30 days
                request.session.set_expiry(30 * 24 * 60 * 60)  # 30 days in seconds
            else:
                # Set session to expire when browser closes
                request.session.set_expiry(0)
            
            log_activity(request, 'LOGIN', 'Authentication', f"User {user.email} logged in successfully.")
            if user.user_type == '1':
                return redirect(reverse("admin_home"))
            elif user.user_type == '2':
                return redirect(reverse("staff_home"))
            else:
                return redirect(reverse("student_home"))
        else:
            messages.error(request, "Invalid details")
            return redirect("/")



def logout_user(request):
    if request.user != None:
        # Clear admin course session data on logout
        request.session.pop('admin_course_id', None)
        request.session.pop('admin_course_name', None)
        log_activity(request, 'LOGOUT', 'Authentication', "User logged out.")
    logout(request)
    return redirect("/")


@csrf_exempt
def get_attendance(request):
    subject_id = request.POST.get('subject')
    session_id = request.POST.get('session')
    try:
        subject = get_object_or_404(Subject, id=subject_id)
        session = get_object_or_404(Session, id=session_id)
        attendance = Attendance.objects.filter(subject=subject, session=session)
        attendance_list = []
        for attd in attendance:
            data = {
                    "id": attd.id,
                    "attendance_date": str(attd.date),
                    "session": attd.session.id
                    }
            attendance_list.append(data)
        return JsonResponse(json.dumps(attendance_list), safe=False)
    except Exception as e:
        return None


def showFirebaseJS(request):
    data = """
    // Give the service worker access to Firebase Messaging.
// Note that you can only use Firebase Messaging here, other Firebase libraries
// are not available in the service worker.
importScripts('https://www.gstatic.com/firebasejs/7.22.1/firebase-app.js');
importScripts('https://www.gstatic.com/firebasejs/7.22.1/firebase-messaging.js');

// Initialize the Firebase app in the service worker by passing in
// your app's Firebase config object.
// https://firebase.google.com/docs/web/setup#config-object
firebase.initializeApp({
    apiKey: "AIzaSyBarDWWHTfTMSrtc5Lj3Cdw5dEvjAkFwtM",
    authDomain: "sms-with-django.firebaseapp.com",
    databaseURL: "https://sms-with-django.firebaseio.com",
    projectId: "sms-with-django",
    storageBucket: "sms-with-django.appspot.com",
    messagingSenderId: "945324593139",
    appId: "1:945324593139:web:03fa99a8854bbd38420c86",
    measurementId: "G-2F2RXTL9GT"
});

// Retrieve an instance of Firebase Messaging so that it can handle background
// messages.
const messaging = firebase.messaging();
messaging.setBackgroundMessageHandler(function (payload) {
    const notification = JSON.parse(payload);
    const notificationOption = {
        body: notification.body,
        icon: notification.icon
    }
    return self.registration.showNotification(payload.notification.title, notificationOption);
});
    """
    return HttpResponse(data, content_type='application/javascript')

def student_login_page(request):
    """Modern Student Login page"""
    from django.contrib import messages
    messages.info(request, 'Student Portal - Use your credentials')
    return render(request, 'main_app/student_login.html', {'recaptcha_site_key': settings.RECAPTCHA_SITE_KEY})


def signup_page(request):
    if request.user.is_authenticated:
        # Redirect to appropriate home based on role
        if request.user.user_type == '1':
            return redirect(reverse("admin_home"))
        elif request.user.user_type == '2':
            return redirect(reverse("staff_home"))
        else:
            return redirect(reverse("student_home"))
    
    if request.method == 'POST':
        form = SignupForm(request.POST)
        if form.is_valid():
            try:
                cleaned_data = form.cleaned_data
                email = cleaned_data['email'].lower()
                
                # Create base CustomUser
                user = CustomUser.objects.create_user(
                    email=email,
                    password=cleaned_data['password'],
                    first_name=cleaned_data['full_name'].split()[0] if cleaned_data['full_name'] else '',
                    last_name=' '.join(cleaned_data['full_name'].split()[1:]) if len(cleaned_data['full_name'].split()) > 1 else '',
                    user_type=cleaned_data['user_type']
                )
                
                # Role-specific profile updates (profiles auto-created by signals)
                user_type = cleaned_data['user_type']
                if user_type == '1':  # Admin
                    user.admin.admin_code = cleaned_data['admin_id']
                    user.admin.save()
                elif user_type == '2':  # Faculty/Staff
                    user.staff.course_id = 1  # Default course, enhance later
                    user.staff.save()
                elif user_type == '3':  # Student
                    user.student.course_id = 1  # Default course
                    user.student.session_id = 1  # Default session
                    user.student.save()
                
                user.phone = cleaned_data['phone_number']
                user.save()
                
                # Auto-login
                user = authenticate(request, username=email, password=cleaned_data['password'])
                if user:
                    login(request, user)
                    messages.success(request, f'{user_type} account created successfully!')
                    
                    # Role redirect
                    if user_type == '1':
                        return redirect(reverse("admin_home"))
                    elif user_type == '2':
                        return redirect(reverse("staff_home"))
                    else:
                        return redirect(reverse("student_home"))
                        
            except Exception as e:
                messages.error(request, f'Error: {str(e)}')
        else:
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f'{field}: {error}')
    else:
        form = SignupForm()
    
    return render(request, 'main_app/signup.html', {'form': form})


def do_signup(request):
    return signup_page(request)

