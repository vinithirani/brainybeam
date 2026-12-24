from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from content.models import Service
from payments.models import Payment
from .forms import BookingForm
from .models import Booking


@login_required
def book_service(request, service_id):
    service = get_object_or_404(Service, pk=service_id)
    if not service.is_available:
        messages.error(request, f'"{service.name}" is currently unavailable for new bookings.')
        return redirect('service_detail', pk=service.pk)

    profile = getattr(request.user, 'profile', None)
    initial = {}
    if profile:
        if profile.phone:
            initial['contact_number'] = profile.phone
        address_parts = [p for p in [profile.address, profile.city, profile.pincode] if p]
        if address_parts:
            initial['address'] = ', '.join(address_parts)

    if request.method == 'POST':
        form = BookingForm(request.POST, service=service)
        if form.is_valid():
            try:
                with transaction.atomic():
                    booking = form.save(commit=False)
                    booking.customer = request.user
                    booking.service = service
                    # Lock the current service price at booking time
                    booking.service_price = service.price
                    booking.status = 'Pending'
                    booking.save()

                    payment = Payment.objects.create(
                        booking=booking,
                        customer=request.user,
                        amount=booking.service_price,
                        currency='INR',
                        payment_method=form.cleaned_data['payment_method'],
                        status='Pending',
                        notes='Recorded at booking creation; awaiting payment verification.',
                    )
            except IntegrityError:
                messages.error(request, 'That time slot was just reserved. Please pick a different date or time.')
            else:
                if payment.payment_method == 'UPI QR':
                    messages.info(request, f'Booking {booking.booking_reference} created. Scan the UPI QR code or switch to Cash on Service below.')
                    return redirect('payment_checkout', pk=payment.pk)
                messages.success(request, f'Booking {booking.booking_reference} created successfully!')
                return redirect('booking_confirmation', pk=booking.pk)
        else:
            messages.error(request, 'Please correct the errors highlighted below.')
    else:
        form = BookingForm(initial=initial, service=service)

    return render(request, 'orders/book_service.html', {'service': service, 'form': form})


@login_required
def booking_confirmation(request, pk):
    booking = get_object_or_404(
        Booking.objects.select_related('service'),
        pk=pk,
        customer=request.user,
    )
    payment = booking.payments.first()
    return render(request, 'orders/booking_confirmation.html', {'booking': booking, 'payment': payment})


@login_required
def my_bookings(request):
    status_filter = request.GET.get('status', '').strip()
    bookings = Booking.objects.filter(customer=request.user).select_related('service').prefetch_related('payments')
    valid_statuses = [code for code, _ in Booking.STATUS_CHOICES]
    if status_filter in valid_statuses:
        bookings = bookings.filter(status=status_filter)
    context = {
        'bookings': bookings,
        'status_filter': status_filter,
        'status_choices': Booking.STATUS_CHOICES,
    }
    return render(request, 'orders/my_bookings.html', context)


@login_required
def booking_detail(request, pk):
    booking = get_object_or_404(
        Booking.objects.select_related('service'),
        pk=pk,
        customer=request.user,
    )
    payments = booking.payments.all()
    return render(request, 'orders/booking_detail.html', {'booking': booking, 'payments': payments})


@login_required
@require_POST
def cancel_booking(request, pk):
    booking = get_object_or_404(Booking, pk=pk, customer=request.user)
    if not booking.can_cancel:
        messages.error(request, f'Booking {booking.booking_reference} cannot be cancelled in its current status ({booking.status}).')
        return redirect('booking_detail', pk=booking.pk)

    booking.status = 'Cancelled'
    booking.save(update_fields=['status', 'updated_at'])
    booking.payments.filter(status__in=('Pending', 'Processing')).update(
        status='Cancelled',
        notes='Automatically cancelled when customer cancelled booking.',
    )
    messages.info(request, f'Booking {booking.booking_reference} has been cancelled.')
    return redirect('booking_detail', pk=booking.pk)
