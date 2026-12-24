import uuid
from django.contrib.auth.models import User
from django.db import models
from django.db.models import Q

from content.models import Service


class Booking(models.Model):
    STATUS_CHOICES = [
        ('Pending', 'Pending'),
        ('Confirmed', 'Confirmed'),
        ('In Progress', 'In Progress'),
        ('Completed', 'Completed'),
        ('Cancelled', 'Cancelled'),
    ]

    TIME_SLOT_CHOICES = [
        ('09:00 AM', '09:00 AM - 11:00 AM'),
        ('11:00 AM', '11:00 AM - 01:00 PM'),
        ('02:00 PM', '02:00 PM - 04:00 PM'),
        ('04:00 PM', '04:00 PM - 06:00 PM'),
        ('06:00 PM', '06:00 PM - 08:00 PM'),
    ]

    customer = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='bookings',
    )
    service = models.ForeignKey(
        Service,
        on_delete=models.PROTECT,
        related_name='bookings',
    )
    booking_reference = models.CharField(max_length=24, unique=True, editable=False)
    appointment_date = models.DateField()
    appointment_time = models.CharField(max_length=20, choices=TIME_SLOT_CHOICES)
    address = models.TextField()
    contact_number = models.CharField(max_length=20)
    instructions = models.TextField(blank=True)
    service_price = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Pending')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        constraints = [
            models.UniqueConstraint(
                fields=['service', 'appointment_date', 'appointment_time'],
                condition=~Q(status='Cancelled'),
                name='unique_active_service_timeslot',
            )
        ]

    def save(self, *args, **kwargs):
        if not self.booking_reference:
            self.booking_reference = f'SH-{uuid.uuid4().hex[:8].upper()}'
        if self.service_price is None and self.service_id:
            self.service_price = self.service.price
        super().save(*args, **kwargs)

    @property
    def can_cancel(self):
        return self.status in ('Pending', 'Confirmed')

    def __str__(self):
        return f'{self.booking_reference} - {self.service.name} ({self.status})'
