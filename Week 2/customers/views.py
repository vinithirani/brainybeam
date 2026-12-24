from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .forms import (
    CustomerLoginForm,
    CustomerProfileForm,
    CustomerRegistrationForm,
    UserUpdateForm,
)
from .models import CustomerProfile


def register_view(request):
    if request.user.is_authenticated:
        return redirect('customer_dashboard')

    if request.method == 'POST':
        form = CustomerRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, f'Welcome to ServiceHub, {user.first_name or user.username}! Your account has been created.')
            return redirect('customer_dashboard')
        messages.error(request, 'Please correct the errors highlighted below.')
    else:
        form = CustomerRegistrationForm()

    return render(request, 'customers/register.html', {'form': form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect('customer_dashboard')

    next_url = request.POST.get('next') or request.GET.get('next', '')

    if request.method == 'POST':
        form = CustomerLoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            messages.success(request, f'Welcome back, {user.first_name or user.username}!')
            if next_url and url_has_allowed_host_and_scheme(
                next_url,
                allowed_hosts={request.get_host()},
                require_https=request.is_secure(),
            ):
                return redirect(next_url)
            return redirect('customer_dashboard')
        messages.error(request, 'Invalid username or password. Please try again.')
    else:
        form = CustomerLoginForm(request)

    return render(request, 'customers/login.html', {'form': form, 'next': next_url})


@require_POST
def logout_view(request):
    logout(request)
    messages.info(request, 'You have been logged out safely.')
    return redirect('home')


@login_required
def customer_dashboard(request):
    from orders.models import Booking
    from payments.models import Payment

    profile, _ = CustomerProfile.objects.get_or_create(user=request.user)
    bookings = Booking.objects.filter(customer=request.user).select_related('service')
    context = {
        'profile': profile,
        'recent_bookings': bookings[:5],
        'total_bookings': bookings.count(),
        'active_bookings': bookings.filter(status__in=('Pending', 'Confirmed', 'In Progress')).count(),
        'completed_bookings': bookings.filter(status='Completed').count(),
        'total_payments': Payment.objects.filter(customer=request.user).count(),
    }
    return render(request, 'customers/dashboard.html', context)


@login_required
def profile_view(request):
    profile, _ = CustomerProfile.objects.get_or_create(user=request.user)
    return render(request, 'customers/profile.html', {'profile': profile})


@login_required
def profile_edit(request):
    profile, _ = CustomerProfile.objects.get_or_create(user=request.user)

    if request.method == 'POST':
        user_form = UserUpdateForm(request.POST, instance=request.user)
        profile_form = CustomerProfileForm(request.POST, instance=profile)
        if user_form.is_valid() and profile_form.is_valid():
            user_form.save()
            profile_form.save()
            messages.success(request, 'Your profile has been updated successfully.')
            return redirect('profile')
        messages.error(request, 'Please fix the errors below before saving.')
    else:
        user_form = UserUpdateForm(instance=request.user)
        profile_form = CustomerProfileForm(instance=profile)

    return render(
        request,
        'customers/profile_edit.html',
        {'user_form': user_form, 'profile_form': profile_form},
    )
