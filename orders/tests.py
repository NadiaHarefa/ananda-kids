from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import Order, StatusPerjalananBarang

User = get_user_model()


class TrackingViewTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email='buyer@example.com',
            password='pass123',
            is_active=True,
        )
        self.order = Order.objects.create(
            order_number='ORD-TRACK-001',
            user=self.user,
            total_price=45000,
            status='pending',
        )
        StatusPerjalananBarang.objects.create(
            pesanan=self.order,
            status='dikonfirmasi',
            keterangan='Pesanan dikonfirmasi admin.',
        )
        StatusPerjalananBarang.objects.create(
            pesanan=self.order,
            status='dikirim_ke_kurir',
            keterangan='Paket diserahkan ke kurir.',
            lokasi='Gudang Semarang',
        )

    def test_tracking_page_requires_login(self):
        response = self.client.get(reverse('tracking_pesanan', kwargs={'order_id': self.order.id}))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('login'), response.url)

    def test_tracking_page_renders_timeline_and_location(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse('tracking_pesanan', kwargs={'order_id': self.order.id}))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Lacak Pesanan')
        self.assertContains(response, self.order.order_number)
        self.assertContains(response, 'Gudang Semarang')
        self.assertContains(response, 'Diserahkan ke Kurir')
        self.assertEqual(response.context['order'], self.order)
        self.assertIn('timeline', response.context)
        self.assertTrue(any(item['status'] == 'dikirim_ke_kurir' for item in response.context['timeline']))


class AdminUpdateStatusTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            email='admin@example.com',
            password='adminpass',
            is_staff=True,
            is_active=True,
        )
        self.user = User.objects.create_user(
            email='customer@example.com',
            password='custpass',
            is_active=True,
        )
        self.order = Order.objects.create(
            order_number='ORD-ADMIN-001',
            user=self.user,
            total_price=120000,
            status='pending',
        )
        self.client.force_login(self.admin)

    def test_admin_can_update_order_status_and_create_tracking_record(self):
        response = self.client.post(
            reverse('update_order_status', kwargs={'order_id': self.order.id}),
            {
                'status': 'dikirim_ke_kurir',
                'resi_number': 'JNE12345',
                'lokasi': 'Gudang Solo',
                'catatan': 'Pengiriman berjalan lancar.',
            },
            follow=True,
        )

        self.order.refresh_from_db()
        self.assertEqual(self.order.resi_number, 'JNE12345')
        self.assertEqual(self.order.status, 'shipped')
        self.assertTrue(
            StatusPerjalananBarang.objects.filter(
                pesanan=self.order,
                status='dikirim_ke_kurir',
                lokasi='Gudang Solo',
            ).exists()
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Status pesanan diperbarui')
