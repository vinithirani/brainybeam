from django.contrib import admin
from .models import Booking


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = (
        'booking_reference',
        'customer',
        'service',
        'appointment_date',
        'appointment_time',
        'service_price',
        'status',
        'created_at',
    )
    list_filter = ('status', 'appointment_date', 'service')
    list_editable = ('status',)
    search_fields = ('booking_reference', 'customer__username', 'customer__email', 'service__name', 'contact_number')
    readonly_fields = ('booking_reference', 'created_at', 'updated_at')
    date_hierarchy = 'appointment_date'
