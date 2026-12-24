from datetime import date, timedelta
from decimal import Decimal
from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from contact.models import ContactEnquiry
from content.models import Service
from orders.models import Booking
from payments.models import Payment


class DashboardPermissionAndCrudTests(TestCase):
    def setUp(self):
        self.customer = User.objects.create_user(
            username='cust',
            email='cust@example.com',
            first_name='Aarav',
            password='SafePassword!11',
        )
        self.staff = User.objects.create_user(
            username='adminuser',
            password='SafePassword!22',
            is_staff=True,
        )
        self.service = Service.objects.create(
            name='Painting',
            description='Wall painting',
            price=Decimal('1499.00'),
        )
        self.tomorrow = date.today() + timedelta(days=1)
        self.booking = Booking.objects.create(
            customer=self.customer,
            service=self.service,
            appointment_date=self.tomorrow,
            appointment_time='09:00 AM',
            contact_number='9876543210',
            address='12 Main Street',
            service_price=self.service.price,
            status='Cancelled',
        )
        self.payment = Payment.objects.create(
            booking=self.booking,
            customer=self.customer,
            amount=self.booking.service_price,
            payment_method='Cash on Service',
            status='Pending',
        )
        self.enquiry = ContactEnquiry.objects.create(
            name='Riya',
            email='riya@example.com',
            subject='Painting quote',
            message='Need interior painting estimate for 2BHK.',
        )

    def test_ordinary_customer_cannot_access_dashboard(self):
        self.client.force_login(self.customer)
        for url_name in (
            'admin_dashboard',
            'manage_services',
            'manage_bookings',
            'manage_customers',
            'manage_payments',
            'manage_enquiries',
        ):
            resp = self.client.get(reverse(url_name))
            self.assertEqual(resp.status_code, 302)
            self.assertIn(reverse('login'), resp.url)

    def test_staff_dashboard_stats_and_crud(self):
        self.client.force_login(self.staff)

        dash = self.client.get(reverse('admin_dashboard'))
        self.assertEqual(dash.status_code, 200)
        self.assertEqual(dash.context['cancelled_bookings'], 1)
        self.assertEqual(dash.context['total_enquiries'], 1)
        self.assertEqual(dash.context['total_customers'], 1)

        # Service CRUD
        resp = self.client.post(
            reverse('service_create'),
            {'name': 'Carpentry', 'description': 'Door and furniture repair', 'price': '549.00', 'is_available': 'on'},
            follow=True,
        )
        self.assertRedirects(resp, reverse('manage_services'))
        self.assertTrue(Service.objects.filter(name='Carpentry').exists())
        self.assertContains(self.client.get(reverse('manage_services'), {'q': 'Carpentry'}), 'Carpentry')

        # Customer search, edit, deactivate & reactivate
        self.assertContains(self.client.get(reverse('manage_customers'), {'q': 'Aarav'}), 'cust')
        self.client.post(
            reverse('customer_manage_detail', args=[self.customer.pk]),
            {'first_name': 'Aarav', 'last_name': 'Mehta', 'email': 'cust@example.com'},
        )
        self.customer.refresh_from_db()
        self.assertEqual(self.customer.last_name, 'Mehta')

        self.client.post(reverse('customer_toggle_active', args=[self.customer.pk]))
        self.customer.refresh_from_db()
        self.assertFalse(self.customer.is_active)

        self.client.post(reverse('customer_toggle_active', args=[self.customer.pk]))
        self.customer.refresh_from_db()
        self.assertTrue(self.customer.is_active)

        # Booking search and date filter
        b_resp = self.client.get(
            reverse('manage_bookings'),
            {'q': self.booking.booking_reference, 'date': self.tomorrow.isoformat(), 'status': 'Cancelled'},
        )
        self.assertContains(b_resp, self.booking.booking_reference)

        # Payment search
        p_resp = self.client.get(reverse('manage_payments'), {'q': self.payment.transaction_reference})
        self.assertContains(p_resp, self.payment.transaction_reference)

        # Enquiry status update and delete
        self.client.post(reverse('enquiry_update_status', args=[self.enquiry.pk]), {'status': 'Resolved'})
        self.enquiry.refresh_from_db()
        self.assertEqual(self.enquiry.status, 'Resolved')

        self.client.post(reverse('enquiry_delete', args=[self.enquiry.pk]))
        self.assertFalse(ContactEnquiry.objects.filter(pk=self.enquiry.pk).exists())
