from django.contrib import admin
from .models import Payment


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = (
        'transaction_reference',
        'booking',
        'customer',
        'amount',
        'currency',
        'payment_method',
        'status',
        'razorpay_payment_id',
        'payment_date',
    )
    list_filter = ('status', 'payment_method', 'currency', 'payment_date')
    search_fields = (
        'transaction_reference',
        'booking__booking_reference',
        'customer__username',
        'customer__email',
        'razorpay_order_id',
        'razorpay_payment_id',
        'razorpay_qr_id',
    )
    readonly_fields = (
        'transaction_reference',
        'amount',
        'currency',
        'razorpay_order_id',
        'razorpay_payment_id',
        'razorpay_signature',
        'razorpay_qr_id',
        'razorpay_qr_image_url',
        'razorpay_refund_id',
        'verified_at',
        'payment_date',
        'updated_at',
    )
    date_hierarchy = 'payment_date'
