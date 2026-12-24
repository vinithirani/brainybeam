from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import ContactEnquiry


class ContactEnquiryTests(TestCase):
    def test_contact_page_loads(self):
        response = self.client.get(reverse('contact'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Contact ServiceHub')

    def test_valid_enquiry_is_saved(self):
        response = self.client.post(
            reverse('contact'),
            {
                'name': 'Amit Verma',
                'email': 'amit@example.com',
                'phone': '9876543210',
                'subject': 'Need AC repair quote',
                'message': 'Can you share availability for split AC servicing?',
                'website': '',
            },
            follow=True,
        )
        self.assertRedirects(response, reverse('contact'))
        self.assertEqual(ContactEnquiry.objects.count(), 1)
        enq = ContactEnquiry.objects.first()
        self.assertEqual(enq.status, 'New')
        self.assertIsNone(enq.customer)

    def test_honeypot_blocks_spam_without_saving(self):
        self.client.post(
            reverse('contact'),
            {
                'name': 'Bot',
                'email': 'bot@spam.example',
                'subject': 'Buy now',
                'message': 'Automated spam message content here.',
                'website': 'http://spam.example',
            },
        )
        self.assertEqual(ContactEnquiry.objects.count(), 0)

    def test_authenticated_enquiry_links_customer(self):
        user = User.objects.create_user(username='neha', email='neha@example.com', password='SafePassword!99')
        self.client.force_login(user)
        self.client.post(
            reverse('contact'),
            {
                'name': 'Neha',
                'email': 'neha@example.com',
                'phone': '9000011111',
                'subject': 'Plumbing timing',
                'message': 'Looking for morning slots for plumbing check.',
                'website': '',
            },
        )
        enq = ContactEnquiry.objects.get()
        self.assertEqual(enq.customer, user)
