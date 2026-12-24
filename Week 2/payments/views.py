import io
from urllib.parse import quote
import qrcode

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from orders.models import Booking
from .models import Payment


def _sync_amount_from_booking(payment):
    """Keep payment amount and currency locked to the booking's server-side price."""
    expected_amount = payment.booking.service_price
    if payment.status != 'Paid' and (payment.amount != expected_amount or payment.currency != 'INR'):
        payment.amount = expected_amount
        payment.currency = 'INR'
        payment.save(update_fields=['amount', 'currency', 'updated_at'])


def _build_upi_uri(payment):
    """Build a standard NPCI UPI deep-link URI for the exact booking amount."""
    upi_id = (getattr(settings, 'SERVICEHUB_UPI_ID', '') or 'servicehub@upi').strip()
    upi_name = (getattr(settings, 'SERVICEHUB_UPI_NAME', '') or 'ServiceHub').strip()
    amount_str = f'{payment.amount:.2f}'
    note = f'{payment.booking.booking_reference} {payment.transaction_reference}'
    return (
        f'upi://pay?pa={quote(upi_id, safe="@._-")}'
        f'&pn={quote(upi_name)}'
        f'&am={amount_str}'
        f'&cu=INR'
        f'&tn={quote(note)}'
    )


def _is_demo_upi():
    upi_id = (getattr(settings, 'SERVICEHUB_UPI_ID', '') or 'servicehub@upi').strip().lower()
    return upi_id == 'servicehub@upi'


@login_required
def payment_history(request):
    payments = (
        Payment.objects.filter(customer=request.user)
        .select_related('booking', 'booking__service')
    )
    return render(request, 'payments/payment_history.html', {'payments': payments})


@login_required
def payment_detail(request, pk):
    payment = get_object_or_404(
        Payment.objects.select_related('booking', 'booking__service'),
        pk=pk,
        customer=request.user,
    )
    return render(request, 'payments/payment_detail.html', {'payment': payment})


@login_required
def booking_pay(request, booking_id):
    """Open the payment page for a customer's booking using locked server-side pricing."""
    booking = get_object_or_404(Booking, pk=booking_id, customer=request.user)
    if booking.status == 'Cancelled':
        messages.error(request, 'Cannot pay for a cancelled booking.')
        return redirect('booking_detail', pk=booking.pk)

    payment = booking.payments.order_by('-payment_date').first()
    if payment is None:
        payment = Payment.objects.create(
            booking=booking,
            customer=request.user,
            amount=booking.service_price,
            currency='INR',
            payment_method='UPI QR',
            status='Pending',
            notes='Created from booking payment page.',
        )
    return redirect('payment_checkout', pk=payment.pk)


@login_required
def razorpay_checkout(request, pk):
    """Clean ServiceHub payment page supporting ONLY UPI QR Code and Cash on Service."""
    payment = get_object_or_404(
        Payment.objects.select_related('booking', 'booking__service'),
        pk=pk,
        customer=request.user,
    )
    _sync_amount_from_booking(payment)

    if payment.status == 'Paid':
        messages.info(request, 'This payment has already been verified as Paid.')
        return redirect('payment_detail', pk=payment.pk)

    if payment.status == 'Refunded':
        messages.info(request, 'This payment has been refunded.')
        return redirect('payment_detail', pk=payment.pk)

    if payment.booking.status == 'Cancelled':
        messages.error(request, 'Cannot pay for a cancelled booking.')
        return redirect('booking_detail', pk=payment.booking.pk)

    upi_id = (getattr(settings, 'SERVICEHUB_UPI_ID', '') or 'servicehub@upi').strip()
    upi_name = (getattr(settings, 'SERVICEHUB_UPI_NAME', '') or 'ServiceHub').strip()

    context = {
        'payment': payment,
        'booking': payment.booking,
        'upi_id': upi_id,
        'upi_name': upi_name,
        'upi_uri': _build_upi_uri(payment),
        'is_demo_upi': _is_demo_upi(),
    }
    return render(request, 'payments/razorpay_checkout.html', context)


@login_required
def upi_qr_image(request, pk):
    """Generate and serve a real, scannable local PNG QR code for this booking's UPI URI."""
    payment = get_object_or_404(
        Payment.objects.select_related('booking'),
        pk=pk,
        customer=request.user,
    )
    _sync_amount_from_booking(payment)

    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=8,
        border=2,
    )
    qr.add_data(_build_upi_uri(payment))
    qr.make(fit=True)
    img = qr.make_image(fill_color='#0f2744', back_color='white')

    buffer = io.BytesIO()
    img.save(buffer, format='PNG')
    response = HttpResponse(buffer.getvalue(), content_type='image/png')
    response['Cache-Control'] = 'no-store'
    return response


@login_required
@require_POST
def submit_upi_reference(request, pk):
    """Record a customer's UPI payment submission as Processing (never falsely Paid)."""
    payment = get_object_or_404(
        Payment.objects.select_related('booking'),
        pk=pk,
        customer=request.user,
    )
    if payment.status in ('Paid', 'Refunded'):
        messages.info(request, f'This payment is already {payment.status}.')
        return redirect('payment_detail', pk=payment.pk)
    if payment.booking.status == 'Cancelled':
        messages.error(request, 'Cannot submit payment for a cancelled booking.')
        return redirect('booking_detail', pk=payment.booking.pk)

    utr = request.POST.get('upi_reference', '').strip()[:80]
    payment.payment_method = 'UPI QR'
    if payment.can_transition_to('Processing'):
        payment.status = 'Processing'
    if utr:
        payment.notes = f'Customer submitted UPI ref/UTR: {utr} (awaiting staff verification).'
    else:
        payment.notes = 'Customer reported UPI QR payment completed (awaiting staff verification).'
    payment.save(update_fields=['payment_method', 'status', 'notes', 'updated_at'])

    messages.info(
        request,
        'Your UPI payment submission has been recorded as Processing. It will be marked Paid once verified by our team.',
    )
    return redirect('payment_detail', pk=payment.pk)


@login_required
@require_POST
def select_cash_on_service(request, pk):
    payment = get_object_or_404(
        Payment.objects.select_related('booking'),
        pk=pk,
        customer=request.user,
    )
    if payment.status in ('Paid', 'Refunded'):
        messages.info(request, f'This payment is already {payment.status}.')
        return redirect('payment_detail', pk=payment.pk)
    if payment.booking.status == 'Cancelled':
        messages.error(request, 'Cannot update payment for a cancelled booking.')
        return redirect('booking_detail', pk=payment.booking.pk)

    payment.payment_method = 'Cash on Service'
    payment.status = 'Pending'
    payment.notes = 'Customer selected Cash on Service. Pay after job completion.'
    payment.save(update_fields=['payment_method', 'status', 'notes', 'updated_at'])
    messages.success(
        request,
        f'Cash on Service confirmed for booking {payment.booking.booking_reference}. Please pay ₹{payment.amount:.2f} when service is completed.',
    )
    return redirect('booking_confirmation', pk=payment.booking.pk)


@login_required
@require_POST
def check_payment_status(request, pk):
    payment = get_object_or_404(Payment, pk=pk, customer=request.user)
    if payment.status == 'Paid':
        messages.success(request, 'Your payment is verified and marked as Paid.')
        return redirect('payment_detail', pk=payment.pk)
    messages.info(
        request,
        f'Current payment status: {payment.status}. Payments are updated once verified by ServiceHub staff.',
    )
    return redirect('payment_checkout', pk=payment.pk)
