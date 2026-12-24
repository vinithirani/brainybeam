from datetime import date, timedelta
from decimal import Decimal

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from content.models import Service
from orders.models import Booking
from .models import Payment


class QrAndCashPaymentTests(TestCase):
    def setUp(self):
        self.user1 = User.objects.create_user(username='payuser1', email='u1@example.com', password='SafePassword!11')
        self.user2 = User.objects.create_user(username='payuser2', email='u2@example.com', password='SafePassword!22')
        self.staff = User.objects.create_user(username='staffpay', email='staff@example.com', password='SafePassword!33', is_staff=True)
        self.service = Service.objects.create(name='Painting', description='Interior painting', price=Decimal('1499.00'))
        self.booking = Booking.objects.create(
            customer=self.user1,
            service=self.service,
            appointment_date=date.today() + timedelta(days=2),
            appointment_time='06:00 PM',
            contact_number='9876543210',
            address='10 Lake View',
            service_price=self.service.price,
        )
        self.payment = Payment.objects.create(
            booking=self.booking,
            customer=self.user1,
            amount=self.booking.service_price,
            currency='INR',
            payment_method='UPI QR',
            status='Pending',
        )

    def test_payment_page_shows_only_qr_and_cash_without_razorpay_ui(self):
        self.client.force_login(self.user1)
        resp = self.client.get(reverse('payment_checkout', args=[self.payment.pk]))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Option 1: Pay via UPI QR Code')
        self.assertContains(resp, 'Option 2: Cash on Service')
        self.assertContains(resp, '1499.00')
        self.assertContains(resp, reverse('upi_qr_image', args=[self.payment.pk]))
        self.assertNotContains(resp, 'Pay with Razorpay')
        self.assertNotContains(resp, 'RAZORPAY_KEY_ID')

    def test_upi_qr_image_returns_real_png_and_protects_ownership(self):
        self.client.force_login(self.user1)
        qr_resp = self.client.get(reverse('upi_qr_image', args=[self.payment.pk]))
        self.assertEqual(qr_resp.status_code, 200)
        self.assertEqual(qr_resp['Content-Type'], 'image/png')
        self.assertTrue(qr_resp.content.startswith(b'\x89PNG'))

        self.client.force_login(self.user2)
        self.assertEqual(self.client.get(reverse('upi_qr_image', args=[self.payment.pk])).status_code, 404)
        self.assertEqual(self.client.get(reverse('payment_checkout', args=[self.payment.pk])).status_code, 404)
        self.assertEqual(self.client.post(reverse('submit_upi_reference', args=[self.payment.pk])).status_code, 404)
        self.assertEqual(self.client.post(reverse('select_cash_on_service', args=[self.payment.pk])).status_code, 404)

    def test_submit_upi_reference_sets_processing_not_paid(self):
        self.client.force_login(self.user1)
        resp = self.client.post(
            reverse('submit_upi_reference', args=[self.payment.pk]),
            {'upi_reference': '435612349876'},
            follow=True,
        )
        self.assertRedirects(resp, reverse('payment_detail', args=[self.payment.pk]))
        self.payment.refresh_from_db()
        self.assertEqual(self.payment.status, 'Processing')
        self.assertEqual(self.payment.payment_method, 'UPI QR')
        self.assertIn('435612349876', self.payment.notes)

    def test_cash_on_service_and_admin_verification_note_required(self):
        self.client.force_login(self.user1)
        resp = self.client.post(reverse('select_cash_on_service', args=[self.payment.pk]), follow=True)
        self.assertRedirects(resp, reverse('booking_confirmation', args=[self.booking.pk]))
        self.payment.refresh_from_db()
        self.assertEqual(self.payment.payment_method, 'Cash on Service')
        self.assertEqual(self.payment.status, 'Pending')

        # Staff cannot mark Paid with blank verification note
        self.client.force_login(self.staff)
        self.client.post(reverse('payment_update', args=[self.payment.pk]), {'status': 'Paid', 'notes': ''})
        self.payment.refresh_from_db()
        self.assertEqual(self.payment.status, 'Pending')

        # Staff CAN mark Paid when providing a verification note
        self.client.post(
            reverse('payment_update', args=[self.payment.pk]),
            {'status': 'Paid', 'notes': 'Cash collected by technician'},
        )
        self.payment.refresh_from_db()
        self.assertEqual(self.payment.status, 'Paid')
