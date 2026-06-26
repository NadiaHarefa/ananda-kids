from django.test import TestCase
from django.urls import reverse

from users.models import User


class AdminDashboardAccessTests(TestCase):
    def setUp(self):
        self.admin_user = User.objects.create_user(
            email='admin@example.com',
            password='password123',
            is_staff=True,
        )
        self.seller_user = User.objects.create_user(
            email='seller@example.com',
            password='password123',
            is_seller=True,
        )

    def test_seller_is_redirected_from_admin_dashboard(self):
        self.client.force_login(self.seller_user)

        response = self.client.get(reverse('admin_dashboard'))

        self.assertRedirects(response, reverse('seller_dashboard'))

    def test_admin_can_access_admin_dashboard(self):
        self.client.force_login(self.admin_user)

        response = self.client.get(reverse('admin_dashboard'))

        self.assertEqual(response.status_code, 200)
