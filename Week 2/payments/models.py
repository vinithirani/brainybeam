import uuid
from decimal import Decimal
from django.contrib.auth.models import User
from django.db import models

from orders.models import Booking


class Payment(models.Model):
    METHOD_CHOICES = [
        ('Razorpay', 'Razorpay Online (UPI / Cards / Net Banking / Wallets)'),
        ('UPI QR', 'UPI QR Code (GPay / PhonePe / Paytm / BHIM)'),
        ('Card', 'Debit / Credit Card (via Razorpay)'),
        ('Net Banking', 'Net Banking (via Razorpay)'),
        ('Wallet', 'Supported Wallets (via Razorpay)'),
        ('Cash on Service', 'Cash on Service'),
    ]

    ONLINE_METHODS = ('Razorpay', 'UPI QR', 'Card', 'Net Banking', 'Wallet')

    STATUS_CHOICES = [
        ('Pending', 'Pending'),
        ('Processing', 'Processing'),
        ('Paid', 'Paid'),
        ('Failed', 'Failed'),
        ('Cancelled', 'Cancelled'),
        ('Refunded', 'Refunded'),
    ]

    ALLOWED_TRANSITIONS = {
        'Pending': {'Pending', 'Processing', 'Paid', 'Failed', 'Cancelled'},
        'Processing': {'Processing', 'Paid', 'Failed', 'Cancelled'},
        'Failed': {'Failed', 'Pending', 'Processing', 'Paid', 'Cancelled'},
        'Cancelled': {'Cancelled', 'Pending', 'Processing'},
        'Paid': {'Paid', 'Refunded'},
        'Refunded': {'Refunded'},
    }

    booking = models.ForeignKey(
        Booking,
        on_delete=models.PROTECT,
        related_name='payments',
    )
    customer = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='payments',
    )
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=10, default='INR')
    payment_method = models.CharField(max_length=30, choices=METHOD_CHOICES, default='Razorpay')
    transaction_reference = models.CharField(max_length=64, unique=True, editable=False)
    razorpay_order_id = models.CharField(max_length=100, blank=True, db_index=True)
    razorpay_payment_id = models.CharField(max_length=100, blank=True)
    razorpay_signature = models.CharField(max_length=255, blank=True)
    razorpay_qr_id = models.CharField(max_length=100, blank=True, db_index=True)
    razorpay_qr_image_url = models.URLField(max_length=500, blank=True)
    razorpay_refund_id = models.CharField(max_length=100, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Pending')
    notes = models.CharField(max_length=255, blank=True)
    verified_at = models.DateTimeField(null=True, blank=True)
    payment_date = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-payment_date']

    def save(self, *args, **kwargs):
        if not self.transaction_reference:
            self.transaction_reference = f'PAY-{uuid.uuid4().hex[:10].upper()}'
        if not self.currency:
            self.currency = 'INR'
        super().save(*args, **kwargs)

    @property
    def amount_paise(self):
        return int((Decimal(self.amount) * Decimal('100')).quantize(Decimal('1')))

    @property
    def is_online(self):
        return self.payment_method in self.ONLINE_METHODS

    def can_transition_to(self, new_status):
        return new_status in self.ALLOWED_TRANSITIONS.get(self.status, set())

    def __str__(self):
        return f'{self.transaction_reference} - {self.booking.booking_reference} ({self.status})'
