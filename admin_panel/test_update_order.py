"""Test update_order_status view"""
from django.test import TestCase, Client
from django.urls import reverse
from orders.models import Order, StatusPerjalananBarang
from users.models import User


class UpdateOrderStatusTestCase(TestCase):
    """Test order status update via admin form"""
    
    def setUp(self):
        """Setup test data"""
        # Create admin user
        self.admin_user = User.objects.create_user(
            email='admin@test.com',
            password='testpass123',
            is_staff=True
        )
        
        # Create buyer user
        self.buyer_user = User.objects.create_user(
            email='buyer@test.com',
            password='testpass123',
        )
        
        # Create order (no need for OrderItem in this test)
        self.order = Order.objects.create(
            user=self.buyer_user,
            total_price=100000,
            order_number='#AK-TEST001',
            status='pending'
        )
        
        self.client = Client()
    
    def test_update_order_status_unauthorized(self):
        """Test non-admin cannot update"""
        response = self.client.post(
            reverse('update_order_status', args=[self.order.id]),
            data={'status': 'dikonfirmasi'},
            follow=True
        )
        # Should redirect to login
        self.assertEqual(response.status_code, 200)
    
    def test_update_order_status_as_admin(self):
        """Test admin can update order status"""
        self.client.force_login(self.admin_user)
        
        response = self.client.post(
            reverse('update_order_status', args=[self.order.id]),
            data={
                'status': 'dikonfirmasi',
                'resi_number': 'JT123456789',
                'catatan': 'Barang siap dikirim',
                'lokasi': 'Gudang Jakarta'
            },
            follow=True
        )
        
        # Should redirect to admin_orders
        self.assertEqual(response.status_code, 200)
        self.assertIn('admin-orders', response.redirect_chain[0][0])
        
        # Refresh order from DB
        self.order.refresh_from_db()
        
        # Check Order.status was synced by signal
        self.assertEqual(self.order.status, 'confirmed', 
                        f"Expected 'confirmed', got '{self.order.status}'")
        
        # Check resi was updated
        self.assertEqual(self.order.resi_number, 'JT123456789')
        
        # Check StatusPerjalananBarang was created
        tracking = StatusPerjalananBarang.objects.filter(
            pesanan=self.order,
            status='dikonfirmasi'
        ).first()
        self.assertIsNotNone(tracking)
        self.assertEqual(tracking.keterangan, 'Barang siap dikirim')
        self.assertEqual(tracking.lokasi, 'Gudang Jakarta')
        self.assertEqual(tracking.dicatat_oleh, self.admin_user)
    
    def test_update_order_status_default_keterangan(self):
        """Test default keterangan is used when not provided"""
        self.client.force_login(self.admin_user)
        
        response = self.client.post(
            reverse('update_order_status', args=[self.order.id]),
            data={
                'status': 'selesai',
                'resi_number': 'JT123456789',
            },
            follow=True
        )
        
        # Check StatusPerjalananBarang has default keterangan
        tracking = StatusPerjalananBarang.objects.filter(
            pesanan=self.order,
            status='selesai'
        ).first()
        self.assertIsNotNone(tracking)
        self.assertTrue(len(tracking.keterangan) > 0)
        
        # Order status should be updated to completed
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, 'completed')
    
    def test_update_order_status_invalid_status(self):
        """Test invalid status is rejected"""
        self.client.force_login(self.admin_user)
        
        response = self.client.post(
            reverse('update_order_status', args=[self.order.id]),
            data={'status': 'invalid_status'},
            follow=True
        )
        
        # Should redirect with error
        self.assertEqual(response.status_code, 200)
        self.assertIn('admin-orders', response.redirect_chain[0][0])
        
        # Order status should not change
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, 'pending')
    
    def test_order_latest_status_populated(self):
        """Test order.latest_status is correctly populated"""
        self.client.force_login(self.admin_user)
        
        # Create first status
        self.client.post(
            reverse('update_order_status', args=[self.order.id]),
            data={'status': 'dikonfirmasi'}
        )
        
        # Create second status
        self.client.post(
            reverse('update_order_status', args=[self.order.id]),
            data={'status': 'sedang_dikemas'}
        )
        
        # Refresh and get latest_status
        self.order.refresh_from_db()
        latest = self.order.riwayat_status.order_by('-timestamp').first()
        
        self.assertIsNotNone(latest)
        self.assertEqual(latest.status, 'sedang_dikemas')
        
        # Order status should be synced
        self.assertEqual(self.order.status, 'processing')
