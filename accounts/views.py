"""Accounts views: mobile-number registration with OTP, rate-limited.

OTP verification is simulated (a 6-digit code is generated and shown in the
demo) to keep the demo runnable without an SMS provider. The verify and resend
endpoints are rate-limited per session to prevent brute force.
"""

import random

from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.utils import timezone
from datetime import timedelta

from customers.models import CustomerProfile
from .models import User, Role

# Rate limits for OTP brute-force protection.
OTP_MAX_ATTEMPTS = 5
OTP_WINDOW_MIN = 10
OTP_RESEND_COOLDOWN_SEC = 60


def _otp_state(request):
    """Return (or init) the OTP attempt state stored in the session."""
    state = request.session.get('otp_state', {})
    now = timezone.now().isoformat()
    # Reset the window if older than OTP_WINDOW_MIN.
    if state.get('window_start'):
        ws = timezone.datetime.fromisoformat(state['window_start'])
        if timezone.now() - ws > timedelta(minutes=OTP_WINDOW_MIN):
            state = {'window_start': now, 'attempts': 0}
    else:
        state = {'window_start': now, 'attempts': 0}
    request.session['otp_state'] = state
    return state


def _register_or_login_prompt(request, error=None):
    return render(request, 'accounts/login.html', {'error': error})


def register(request):
    """Step 1: collect mobile + details; create an unverified user and issue OTP."""
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        mobile = request.POST.get('mobile', '').strip()
        password = request.POST.get('password', '')
        name = request.POST.get('name', '').strip()
        email = request.POST.get('email', '').strip()
        if User.objects.filter(username=username).exists():
            return render(request, 'accounts/register.html', {'error': 'Username already taken'})
        user = User.objects.create_user(
            username=username, password=password, mobile=mobile, email=email,
            role=Role.CUSTOMER, otp_verified=False, first_name=name, is_active=False,
        )
        code = f'{random.randint(0, 999999):06d}'
        request.session['pending_user_id'] = user.id
        request.session['otp_code'] = code
        request.session['otp_state'] = {
            'window_start': timezone.now().isoformat(), 'attempts': 0}
        request.session['otp_last_sent'] = timezone.now().isoformat()
        return render(request, 'accounts/verify_otp.html', {
            'mobile': mobile, 'demo_code': code,
        })
    return render(request, 'accounts/register.html')


def verify_otp(request):
    """Step 2: verify the OTP, rate-limited. On success activate and log in."""
    if request.method != 'POST':
        return redirect('register')
    state = _otp_state(request)
    state['attempts'] = state.get('attempts', 0) + 1
    request.session['otp_state'] = state
    if state['attempts'] > OTP_MAX_ATTEMPTS:
        del request.session['pending_user_id']
        del request.session['otp_code']
        return render(request, 'accounts/verify_otp.html', {
            'error': 'Too many attempts. Please register again.'})
    entered = request.POST.get('otp', '').strip()
    code = request.session.get('otp_code', '')
    user_id = request.session.get('pending_user_id')
    if not user_id or entered != code:
        return render(request, 'accounts/verify_otp.html', {
            'error': f'Invalid code. {OTP_MAX_ATTEMPTS - state["attempts"]} attempts left.',
            'demo_code': code})
    user = User.objects.filter(pk=user_id).first()
    if not user:
        return redirect('register')
    user.otp_verified = True
    user.is_active = True
    user.save(update_fields=['otp_verified', 'is_active'])
    CustomerProfile.objects.get_or_create(user=user, defaults={
        'name': user.first_name, 'mobile': user.mobile, 'email': user.email})
    # Clear OTP state.
    for k in ('pending_user_id', 'otp_code', 'otp_state', 'otp_last_sent'):
        request.session.pop(k, None)
    login(request, user)
    return redirect('/')


def resend_otp(request):
    """Resend OTP, cooldown-limited."""
    last = request.session.get('otp_last_sent')
    if last:
        ls = timezone.datetime.fromisoformat(last)
        if timezone.now() - ls < timedelta(seconds=OTP_RESEND_COOLDOWN_SEC):
            return render(request, 'accounts/verify_otp.html', {
                'error': f'Please wait {OTP_RESEND_COOLDOWN_SEC}s before resending.',
                'demo_code': request.session.get('otp_code', '')})
    user_id = request.session.get('pending_user_id')
    if not user_id:
        return redirect('register')
    code = f'{random.randint(0, 999999):06d}'
    request.session['otp_code'] = code
    request.session['otp_last_sent'] = timezone.now().isoformat()
    return render(request, 'accounts/verify_otp.html', {
        'mobile': User.objects.filter(pk=user_id).values_list('mobile', flat=True).first(),
        'demo_code': code, 'resent': True})


def login_view(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        if user:
            login(request, user)
            nxt = request.GET.get('next') or (
                '/partner/' if getattr(user, 'partner_profile', None)
                else '/panel/' if (user.is_superuser or user.role in ('admin', 'product_manager', 'support'))
                else '/creator/' if getattr(user, 'creator_profile', None)
                else '/')
            return redirect(nxt)
        return render(request, 'accounts/login.html', {'error': 'Invalid credentials'})
    return render(request, 'accounts/login.html')


def logout_view(request):
    logout(request)
    return redirect('/')


@login_required
def profile(request):
    return render(request, 'accounts/profile.html', {'user': request.user})


def partner_register(request):
    """Partner self-registration: a petrol pump applies and awaits admin approval.

    Creates a PENDING Partner + a PartnerLocation; an admin flips the status to
    ACTIVE in Django admin, which generates the permanent QR code.
    """
    from partners.models import Partner, PartnerStatus, PartnerLocation, PartnerAgreement
    from qr_tracking.models import QRCode
    from fuelconnect.services import generate_qr_image, log_audit

    if request.method == 'POST':
        data = request.POST
        pump_name = data.get('pump_name', '').strip()
        owner_name = data.get('owner_name', '').strip()
        mobile = data.get('mobile', '').strip()
        email = data.get('email', '').strip()
        city = data.get('city', '').strip()
        state = data.get('state', '').strip()
        pincode = data.get('pincode', '').strip()
        address = data.get('address', '').strip()
        if not (pump_name and owner_name and mobile and city):
            return render(request, 'accounts/partner_register.html', {
                'error': 'Pump name, owner name, mobile and city are required.'})
        # Generate a permanent partner ID from city code + sequence.
        prefix = ''.join(c for c in city.upper() if c.isalpha())[:3] or 'GEN'
        n = Partner.objects.filter(partner_id__startswith=prefix).count() + 1
        partner_id = f'{prefix}{n:03d}'
        partner = Partner.objects.create(
            pump_name=pump_name, owner_name=owner_name, mobile=mobile, email=email,
            address=address, city=city, state=state, pincode=pincode,
            status=PartnerStatus.PENDING, partner_id=partner_id)
        PartnerLocation.objects.get_or_create(partner=partner, label='Main counter')
        PartnerAgreement.objects.create(partner=partner, terms_version='1.0',
                                        accepted_by=owner_name)
        log_audit(None, 'partner_registration', target=partner_id,
                  details={'pump': pump_name, 'city': city})
        return render(request, 'accounts/partner_register.html', {
            'submitted': True, 'partner_id': partner_id})
    return render(request, 'accounts/partner_register.html')
