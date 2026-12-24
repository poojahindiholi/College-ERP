import requests
import re
import sys

BASE = 'http://127.0.0.1:8000'

def test_login_page_has_recaptcha():
    resp = requests.get(f'{BASE}/')
    print('Login page status:', resp.status_code)
    assert resp.status_code == 200, 'Login page did not return 200'
    assert 'g-recaptcha' in resp.text, 'reCAPTCHA widget not found'
    assert 'recaptcha/api.js' in resp.text, 'reCAPTCHA script not found'
    m = re.search(r'data-sitekey="([^"]+)"', resp.text)
    assert m, 'data-sitekey not found'
    print('Site key rendered:', m.group(1))
    print('[PASS] Login page has reCAPTCHA')

def test_student_login_page_has_recaptcha():
    resp = requests.get(f'{BASE}/student-login/')
    print('Student login page status:', resp.status_code)
    assert resp.status_code == 200, 'Student login page did not return 200'
    assert 'g-recaptcha' in resp.text, 'reCAPTCHA widget not found'
    assert 'recaptcha/api.js' in resp.text, 'reCAPTCHA script not found'
    print('[PASS] Student login page has reCAPTCHA')

def test_login_without_captcha_fails():
    # First get the page to obtain CSRF token
    session = requests.Session()
    login_page = session.get(f'{BASE}/')
    csrf_match = re.search(r'name="csrfmiddlewaretoken" value="([^"]+)"', login_page.text)
    if not csrf_match:
        csrf_match = re.search(r"name='csrfmiddlewaretoken' value='([^']+)'", login_page.text)
    csrf_token = csrf_match.group(1) if csrf_match else ''
    print('CSRF token found:', bool(csrf_token))
    
    resp = session.post(f'{BASE}/doLogin/', data={
        'csrfmiddlewaretoken': csrf_token,
        'email': 'admin@collegeerp.com',
        'password': 'admin123',
    }, headers={'Referer': f'{BASE}/'}, allow_redirects=True)
    print('No-captcha login status:', resp.status_code)
    assert 'Please complete the reCAPTCHA' in resp.text or 'Invalid Captcha' in resp.text, f'Expected captcha error message. Got status {resp.status_code}'
    print('[PASS] Login without captcha is rejected')

if __name__ == '__main__':
    try:
        test_login_page_has_recaptcha()
        test_student_login_page_has_recaptcha()
        test_login_without_captcha_fails()
        print('\nAll tests passed!')
    except AssertionError as e:
        print('\n[FAIL]', e)
        sys.exit(1)
    except Exception as e:
        print('\n[ERROR]', e)
        sys.exit(1)

