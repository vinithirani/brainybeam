from decimal import Decimal
import io
import tempfile
from PIL import Image
from django.contrib import admin
from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import Service


class ContentViewsTests(TestCase):
    def setUp(self):
        self.cleaning = Service.objects.create(
            name='Home Cleaning',
            description='Deep home cleaning service.',
            price=Decimal('599.00'),
            is_available=True,
        )
        self.electrician = Service.objects.create(
            name='Electrician',
            description='Certified electrical repairs and wiring.',
            price=Decimal('349.00'),
            is_available=True,
        )
        self.paused = Service.objects.create(
            name='Seasonal Pest Control',
            description='Temporarily paused service.',
            price=Decimal('799.00'),
            is_available=False,
        )

    def test_home_page_displays_available_services(self):
        response = self.client.get(reverse('home'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'ServiceHub')
        self.assertContains(response, 'Home Cleaning')
        self.assertContains(response, 'Electrician')
        self.assertNotContains(response, 'Seasonal Pest Control')
        self.assertContains(response, 'Sample Content')

    def test_about_page_loads_with_service_count(self):
        response = self.client.get(reverse('about'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['total_services'], 2)

    def test_service_list_and_search_filter(self):
        response = self.client.get(reverse('service_list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Home Cleaning')
        self.assertNotContains(response, 'Seasonal Pest Control')

        filtered = self.client.get(reverse('service_list'), {'q': 'wiring'})
        self.assertEqual(filtered.status_code, 200)
        self.assertContains(filtered, 'Electrician')
        self.assertNotContains(filtered, 'Home Cleaning')

    def test_service_detail_handles_available_and_unavailable(self):
        resp_avail = self.client.get(reverse('service_detail', args=[self.cleaning.pk]))
        self.assertEqual(resp_avail.status_code, 200)
        self.assertContains(resp_avail, 'Available for Booking')
        self.assertContains(resp_avail, '599.00')

        resp_paused = self.client.get(reverse('service_detail', args=[self.paused.pk]))
        self.assertEqual(resp_paused.status_code, 200)
        self.assertContains(resp_paused, 'Currently Unavailable')

    def test_pricing_page_lists_available_services(self):
        response = self.client.get(reverse('pricing'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Electrician')
        self.assertContains(response, '349.00')
        self.assertNotContains(response, 'Seasonal Pest Control')


class ServiceModelAndAdminTests(TestCase):
    def setUp(self):
        self.staff = User.objects.create_superuser(
            username='test_admin',
            email='admin@example.com',
            password='NotARealPassword!99',
        )

    def test_service_saved_and_retrieved_with_exact_price_and_availability(self):
        created = Service.objects.create(
            name='Water Purifier Repair',
            description='RO filter replacement and maintenance.',
            price=Decimal('450.50'),
            is_available=False,
        )
        fetched = Service.objects.get(pk=created.pk)
        self.assertEqual(str(fetched), 'Water Purifier Repair')
        self.assertEqual(fetched.price, Decimal('450.50'))
        self.assertFalse(fetched.is_available)
        self.assertIsNotNone(fetched.created_at)

    def test_service_registered_in_admin_with_required_options(self):
        self.assertIn(Service, admin.site._registry)
        model_admin = admin.site._registry[Service]
        self.assertEqual(model_admin.list_display, ('name', 'price', 'is_available', 'created_at'))
        self.assertIn('is_available', model_admin.list_filter)
        self.assertIn('name', model_admin.search_fields)
        self.assertIn('description', model_admin.search_fields)
        self.assertIn('created_at', model_admin.readonly_fields)

    def test_admin_branding_and_login_page(self):
        self.assertEqual(admin.site.site_header, 'ServiceHub Administration')
        self.assertEqual(admin.site.site_title, 'ServiceHub Admin')
        self.assertEqual(admin.site.index_title, 'Welcome to ServiceHub Management')

        login_resp = self.client.get('/admin/login/')
        self.assertEqual(login_resp.status_code, 200)
        self.assertContains(login_resp, 'ServiceHub Administration')

    def test_admin_service_crud_search_filter_and_image_upload(self):
        # Generate a genuine 1x1 PNG in memory with Pillow
        buf = io.BytesIO()
        Image.new('RGB', (1, 1), color=(29, 95, 214)).save(buf, format='PNG')
        uploaded_img = SimpleUploadedFile('test_service.png', buf.getvalue(), content_type='image/png')

        self.client.force_login(self.staff)
        with tempfile.TemporaryDirectory() as tmp_media:
            with override_settings(MEDIA_ROOT=tmp_media):
                idx_resp = self.client.get('/admin/')
                self.assertEqual(idx_resp.status_code, 200)
                self.assertContains(idx_resp, 'Welcome to ServiceHub Management')
                self.assertContains(idx_resp, '/admin/content/service/')

                # Add with image
                add_resp = self.client.post(
                    '/admin/content/service/add/',
                    {
                        'name': 'Sofa Cleaning',
                        'description': 'Deep shampoo cleaning for fabric sofas.',
                        'price': '799.00',
                        'image': uploaded_img,
                        'is_available': 'on',
                        '_save': 'Save',
                    },
                    follow=True,
                )
                self.assertEqual(add_resp.status_code, 200)
                svc = Service.objects.get(name='Sofa Cleaning')
                self.assertTrue(bool(svc.image))

                # Edit
                edit_resp = self.client.post(
                    f'/admin/content/service/{svc.pk}/change/',
                    {
                        'name': 'Sofa Cleaning',
                        'description': 'Steam and shampoo cleaning for sofas.',
                        'price': '849.00',
                        'is_available': 'on',
                        '_save': 'Save',
                    },
                    follow=True,
                )
                self.assertEqual(edit_resp.status_code, 200)
                svc.refresh_from_db()
                self.assertEqual(svc.price, Decimal('849.00'))

                # Search by description + filter by availability
                search_hit = self.client.get('/admin/content/service/?q=Steam')
                self.assertContains(search_hit, 'Sofa Cleaning')
                filter_false = self.client.get('/admin/content/service/?is_available__exact=0')
                self.assertNotContains(filter_false, 'Sofa Cleaning')

                # Delete
                del_resp = self.client.post(
                    f'/admin/content/service/{svc.pk}/delete/',
                    {'post': 'yes'},
                    follow=True,
                )
                self.assertEqual(del_resp.status_code, 200)
                self.assertFalse(Service.objects.filter(pk=svc.pk).exists())
