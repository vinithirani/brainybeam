from datetime import date, timedelta
from decimal import Decimal
from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from content.models import Service
from payments.models import Payment
from .models import Booking


class BookingTests(TestCase):
    def setUp(self):
        self.user1 = User.objects.create_user(username='alice', password='SafePassword!11')
        self.user2 = User.objects.create_user(username='bob', password='SafePassword!22')
        self.service = Service.objects.create(
            name='AC Repair',
            description='AC service',
            price=Decimal('699.00'),
            is_available=True,
        )
        self.paused = Service.objects.create(
            name='Old Service',
            description='Paused',
            price=Decimal('299.00'),
            is_available=False,
        )
        self.tomorrow = date.today() + timedelta(days=1)

    def test_booking_requires_login(self):
        resp = self.client.get(reverse('book_service', args=[self.service.pk]))
        self.assertEqual(resp.status_code, 302)
        self.assertIn(reverse('login'), resp.url)

    def test_create_booking_locks_price_and_creates_pending_payment(self):
        self.client.force_login(self.user1)
        resp = self.client.post(
            reverse('book_service', args=[self.service.pk]),
            {
                'appointment_date': self.tomorrow.isoformat(),
                'appointment_time': '09:00 AM',
                'contact_number': '9876543210',
                'payment_method': 'Cash on Service',
                'address': '42 Park Avenue, Ahmedabad',
                'instructions': 'Call before arriving',
            },
            follow=True,
        )
        self.assertEqual(resp.status_code, 200)
        booking = Booking.objects.get()
        self.assertEqual(booking.service_price, Decimal('699.00'))
        self.assertEqual(booking.status, 'Pending')

        # Changing service price later must not alter historical booking
        self.service.price = Decimal('999.00')
        self.service.save()
        booking.refresh_from_db()
        self.assertEqual(booking.service_price, Decimal('699.00'))

        # Payment stays Pending (never falsely marked Paid)
        payment = Payment.objects.get(booking=booking)
        self.assertEqual(payment.status, 'Pending')
        self.assertEqual(payment.amount, Decimal('699.00'))

    def test_past_date_and_double_booking_rejected(self):
        self.client.force_login(self.user1)
        yesterday = date.today() - timedelta(days=1)
        resp_past = self.client.post(
            reverse('book_service', args=[self.service.pk]),
            {
                'appointment_date': yesterday.isoformat(),
                'appointment_time': '09:00 AM',
                'contact_number': '9876543210',
                'payment_method': 'Cash on Service',
                'address': '42 Park Avenue',
            },
        )
        self.assertEqual(resp_past.status_code, 200)
        self.assertEqual(Booking.objects.count(), 0)

        Booking.objects.create(
            customer=self.user1,
            service=self.service,
            appointment_date=self.tomorrow,
            appointment_time='11:00 AM',
            contact_number='9876543210',
            address='42 Park Avenue',
            service_price=self.service.price,
        )
        resp_dup = self.client.post(
            reverse('book_service', args=[self.service.pk]),
            {
                'appointment_date': self.tomorrow.isoformat(),
                'appointment_time': '11:00 AM',
                'contact_number': '9876543210',
                'payment_method': 'Cash on Service',
                'address': 'Another place',
            },
        )
        self.assertEqual(resp_dup.status_code, 200)
        self.assertEqual(Booking.objects.count(), 1)

    def test_ownership_protection_and_cancellation(self):
        booking = Booking.objects.create(
            customer=self.user1,
            service=self.service,
            appointment_date=self.tomorrow,
            appointment_time='02:00 PM',
            contact_number='9876543210',
            address='42 Park Avenue',
            service_price=self.service.price,
        )
        self.client.force_login(self.user2)
        self.assertEqual(self.client.get(reverse('booking_detail', args=[booking.pk])).status_code, 404)
        self.assertEqual(self.client.post(reverse('cancel_booking', args=[booking.pk])).status_code, 404)

        self.client.force_login(self.user1)
        self.client.post(reverse('cancel_booking', args=[booking.pk]), follow=True)
        booking.refresh_from_db()
        self.assertEqual(booking.status, 'Cancelled')
