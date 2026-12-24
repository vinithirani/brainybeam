from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import CustomerProfile


class CustomerAuthTests(TestCase):
    def test_register_creates_user_with_hashed_password_and_profile(self):
        response = self.client.post(
            reverse('register'),
            {
                'username': 'priya_test',
                'first_name': 'Priya',
                'last_name': 'Shah',
                'email': 'priya@example.com',
                'phone': '9876543210',
                'password1': 'StrongPass!99',
                'password2': 'StrongPass!99',
            },
            follow=True,
        )
        self.assertRedirects(response, reverse('customer_dashboard'))
        user = User.objects.get(username='priya_test')
        self.assertNotEqual(user.password, 'StrongPass!99')
        self.assertTrue(user.check_password('StrongPass!99'))
        profile = CustomerProfile.objects.get(user=user)
        self.assertEqual(profile.phone, '9876543210')

    def test_dashboard_and_profile_require_login(self):
        for url_name in ('customer_dashboard', 'profile', 'profile_edit'):
            response = self.client.get(reverse(url_name))
            self.assertEqual(response.status_code, 302)
            self.assertIn(reverse('login'), response.url)

    def test_login_logout_and_profile_edit(self):
        user = User.objects.create_user(
            username='rohan_test',
            email='rohan@example.com',
            password='SafePassword!42',
            first_name='Rohan',
        )
        CustomerProfile.objects.create(user=user)

        login_resp = self.client.post(
            reverse('login'),
            {'username': 'rohan_test', 'password': 'SafePassword!42'},
        )
        self.assertRedirects(login_resp, reverse('customer_dashboard'))

        edit_resp = self.client.post(
            reverse('profile_edit'),
            {
                'first_name': 'Rohan',
                'last_name': 'Patel',
                'email': 'rohan@example.com',
                'phone': '9998887776',
                'address': '12 MG Road',
                'city': 'Ahmedabad',
                'pincode': '380001',
            },
            follow=True,
        )
        self.assertRedirects(edit_resp, reverse('profile'))
        user.refresh_from_db()
        user.profile.refresh_from_db()
        self.assertEqual(user.last_name, 'Patel')
        self.assertEqual(user.profile.city, 'Ahmedabad')

        logout_resp = self.client.post(reverse('logout'))
        self.assertRedirects(logout_resp, reverse('home'))
        self.assertEqual(self.client.get(reverse('customer_dashboard')).status_code, 302)
