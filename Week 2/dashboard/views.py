from decimal import Decimal
from django.contrib import messages
from django.contrib.auth.decorators import user_passes_test
from django.contrib.auth.models import User
from django.db.models import ProtectedError, Q, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from contact.models import ContactEnquiry
from content.models import Service
from customers.models import CustomerProfile
from orders.models import Booking
from payments.models import Payment
from .forms import (
    BookingStatusForm,
    CustomerEditForm,
    EnquiryStatusForm,
    PaymentStatusForm,
    ServiceForm,
)


def staff_only(view_func):
    return user_passes_test(
        lambda u: u.is_authenticated and u.is_staff,
        login_url='login',
    )(view_func)


@staff_only
def admin_dashboard(request):
    bookings = Booking.objects.all()
    payments = Payment.objects.all()
    enquiries = ContactEnquiry.objects.all()

    paid_total = payments.filter(status='Paid').aggregate(total=Sum('amount'))['total'] or Decimal('0.00')
    pending_total = payments.filter(status='Pending').aggregate(total=Sum('amount'))['total'] or Decimal('0.00')

    context = {
        'total_customers': User.objects.filter(is_staff=False).count(),
        'total_services': Service.objects.count(),
        'active_services': Service.objects.filter(is_available=True).count(),
        'total_bookings': bookings.count(),
        'pending_bookings': bookings.filter(status='Pending').count(),
        'confirmed_bookings': bookings.filter(status='Confirmed').count(),
        'completed_bookings': bookings.filter(status='Completed').count(),
        'cancelled_bookings': bookings.filter(status='Cancelled').count(),
        'paid_total': paid_total,
        'pending_total': pending_total,
        'paid_count': payments.filter(status='Paid').count(),
        'pending_pay_count': payments.filter(status='Pending').count(),
        'failed_pay_count': payments.filter(status='Failed').count(),
        'total_payments': payments.count(),
        'total_enquiries': enquiries.count(),
        'open_enquiries': enquiries.filter(status__in=('New', 'In Review')).count(),
        'recent_bookings': bookings.select_related('customer', 'service')[:8],
        'recent_enquiries': enquiries[:5],
    }
    return render(request, 'dashboard/index.html', context)


# ---- Services Management ----
@staff_only
def manage_services(request):
    query = request.GET.get('q', '').strip()
    services = Service.objects.all().order_by('-created_at')
    if query:
        services = services.filter(Q(name__icontains=query) | Q(description__icontains=query))
    return render(request, 'dashboard/services.html', {'services': services, 'query': query})


@staff_only
def service_create(request):
    if request.method == 'POST':
        form = ServiceForm(request.POST, request.FILES)
        if form.is_valid():
            svc = form.save()
            messages.success(request, f'Service "{svc.name}" created successfully.')
            return redirect('manage_services')
    else:
        form = ServiceForm()
    return render(request, 'dashboard/service_form.html', {'form': form, 'mode': 'Add'})


@staff_only
def service_edit(request, pk):
    service = get_object_or_404(Service, pk=pk)
    if request.method == 'POST':
        form = ServiceForm(request.POST, request.FILES, instance=service)
        if form.is_valid():
            svc = form.save()
            messages.success(request, f'Service "{svc.name}" updated successfully.')
            return redirect('manage_services')
    else:
        form = ServiceForm(instance=service)
    return render(request, 'dashboard/service_form.html', {'form': form, 'mode': 'Edit', 'service': service})


@staff_only
@require_POST
def service_delete(request, pk):
    service = get_object_or_404(Service, pk=pk)
    try:
        name = service.name
        service.delete()
        messages.success(request, f'Service "{name}" deleted.')
    except ProtectedError:
        messages.error(
            request,
            f'Cannot delete "{service.name}" because it has historical bookings. Mark it unavailable instead.',
        )
    return redirect('manage_services')


# ---- Bookings Management ----
@staff_only
def manage_bookings(request):
    status_filter = request.GET.get('status', '').strip()
    date_filter = request.GET.get('date', '').strip()
    query = request.GET.get('q', '').strip()

    bookings = Booking.objects.select_related('customer', 'service').prefetch_related('payments')
    valid_statuses = [code for code, _ in Booking.STATUS_CHOICES]
    if status_filter in valid_statuses:
        bookings = bookings.filter(status=status_filter)
    if date_filter:
        bookings = bookings.filter(appointment_date=date_filter)
    if query:
        bookings = bookings.filter(
            Q(booking_reference__icontains=query)
            | Q(customer__username__icontains=query)
            | Q(customer__email__icontains=query)
            | Q(service__name__icontains=query)
            | Q(contact_number__icontains=query)
        )
    return render(
        request,
        'dashboard/bookings.html',
        {
            'bookings': bookings,
            'status_filter': status_filter,
            'date_filter': date_filter,
            'query': query,
            'status_choices': Booking.STATUS_CHOICES,
        },
    )


@staff_only
def booking_manage_detail(request, pk):
    booking = get_object_or_404(
        Booking.objects.select_related('customer', 'service'),
        pk=pk,
    )
    if request.method == 'POST':
        form = BookingStatusForm(request.POST, instance=booking)
        if form.is_valid():
            form.save()
            messages.success(request, f'Booking {booking.booking_reference} status updated to {booking.status}.')
            return redirect('booking_manage_detail', pk=booking.pk)
    else:
        form = BookingStatusForm(instance=booking)
    return render(
        request,
        'dashboard/booking_detail.html',
        {'booking': booking, 'form': form, 'payments': booking.payments.all()},
    )


# ---- Customers Management ----
@staff_only
def manage_customers(request):
    query = request.GET.get('q', '').strip()
    customers = User.objects.filter(is_staff=False).select_related('profile').order_by('-date_joined')
    if query:
        customers = customers.filter(
            Q(username__icontains=query)
            | Q(first_name__icontains=query)
            | Q(last_name__icontains=query)
            | Q(email__icontains=query)
            | Q(profile__phone__icontains=query)
            | Q(profile__city__icontains=query)
        )
    return render(request, 'dashboard/customers.html', {'customers': customers, 'query': query})


@staff_only
def customer_manage_detail(request, pk):
    customer = get_object_or_404(User, pk=pk, is_staff=False)
    profile, _ = CustomerProfile.objects.get_or_create(user=customer)
    if request.method == 'POST':
        form = CustomerEditForm(request.POST, instance=customer)
        if form.is_valid():
            form.save()
            messages.success(request, f'Customer "{customer.username}" updated successfully.')
            return redirect('customer_manage_detail', pk=customer.pk)
    else:
        form = CustomerEditForm(instance=customer)
    bookings = Booking.objects.filter(customer=customer).select_related('service')
    return render(
        request,
        'dashboard/customer_detail.html',
        {'customer': customer, 'profile': profile, 'form': form, 'bookings': bookings},
    )


@staff_only
@require_POST
def customer_toggle_active(request, pk):
    customer = get_object_or_404(User, pk=pk, is_staff=False)
    if customer.is_superuser or customer == request.user:
        messages.error(request, 'Cannot deactivate this account.')
        return redirect('customer_manage_detail', pk=customer.pk)
    customer.is_active = not customer.is_active
    customer.save(update_fields=['is_active'])
    state_label = 'reactivated' if customer.is_active else 'deactivated'
    messages.info(request, f'Account "{customer.username}" has been {state_label}.')
    return redirect('customer_manage_detail', pk=customer.pk)


# ---- Payments Management ----
@staff_only
def manage_payments(request):
    status_filter = request.GET.get('status', '').strip()
    method_filter = request.GET.get('method', '').strip()
    query = request.GET.get('q', '').strip()
    payments = Payment.objects.select_related('booking', 'booking__service', 'customer')
    valid_statuses = [code for code, _ in Payment.STATUS_CHOICES]
    valid_methods = [code for code, _ in Payment.METHOD_CHOICES]
    if status_filter in valid_statuses:
        payments = payments.filter(status=status_filter)
    if method_filter in valid_methods:
        payments = payments.filter(payment_method=method_filter)
    if query:
        payments = payments.filter(
            Q(transaction_reference__icontains=query)
            | Q(booking__booking_reference__icontains=query)
            | Q(customer__username__icontains=query)
            | Q(customer__email__icontains=query)
            | Q(razorpay_order_id__icontains=query)
            | Q(razorpay_payment_id__icontains=query)
            | Q(razorpay_qr_id__icontains=query)
        )
    return render(
        request,
        'dashboard/payments.html',
        {
            'payments': payments,
            'status_filter': status_filter,
            'method_filter': method_filter,
            'query': query,
            'status_choices': Payment.STATUS_CHOICES,
            'method_choices': Payment.METHOD_CHOICES,
        },
    )


@staff_only
def payment_update(request, pk):
    payment = get_object_or_404(
        Payment.objects.select_related('booking', 'booking__service', 'customer'),
        pk=pk,
    )
    if request.method == 'POST':
        form = PaymentStatusForm(request.POST, instance=payment)
        if form.is_valid():
            form.save()
            messages.success(request, f'Payment {payment.transaction_reference} updated to {payment.status}.')
            return redirect('manage_payments')
    else:
        form = PaymentStatusForm(instance=payment)
    return render(request, 'dashboard/payment_edit.html', {'payment': payment, 'form': form})


@staff_only
@require_POST
def payment_refund(request, pk):
    from payments.views import _get_razorpay_client

    payment = get_object_or_404(Payment, pk=pk)
    if payment.status != 'Paid' or not payment.razorpay_payment_id:
        messages.error(request, 'Refunds can only be initiated for verified Paid Razorpay transactions.')
        return redirect('payment_update', pk=payment.pk)

    client = _get_razorpay_client()
    if client is None:
        messages.error(request, 'Razorpay API keys are not configured. Refund was not processed.')
        return redirect('payment_update', pk=payment.pk)

    try:
        refund = client.refund.create({
            'payment_id': payment.razorpay_payment_id,
            'amount': payment.amount_paise,
            'notes': {'booking_reference': payment.booking.booking_reference},
        })
        payment.razorpay_refund_id = refund.get('id', '')
        payment.status = 'Refunded'
        payment.notes = f'Refund {payment.razorpay_refund_id} initiated via official Razorpay API.'
        payment.save(update_fields=['razorpay_refund_id', 'status', 'notes', 'updated_at'])
        messages.success(request, f'Refund {payment.razorpay_refund_id} processed successfully.')
    except Exception:
        messages.error(request, 'Razorpay could not process the refund. Verify your gateway dashboard.')
    return redirect('payment_update', pk=payment.pk)


# ---- Enquiries Management ----
@staff_only
def manage_enquiries(request):
    enquiries = ContactEnquiry.objects.select_related('customer').all()
    return render(request, 'dashboard/enquiries.html', {'enquiries': enquiries})


@staff_only
@require_POST
def enquiry_update_status(request, pk):
    enquiry = get_object_or_404(ContactEnquiry, pk=pk)
    form = EnquiryStatusForm(request.POST, instance=enquiry)
    if form.is_valid():
        form.save()
        messages.success(request, f'Enquiry from {enquiry.name} updated to {enquiry.status}.')
    return redirect('manage_enquiries')


@staff_only
@require_POST
def enquiry_delete(request, pk):
    enquiry = get_object_or_404(ContactEnquiry, pk=pk)
    sender = enquiry.name
    enquiry.delete()
    messages.success(request, f'Enquiry from {sender} deleted.')
    return redirect('manage_enquiries')
