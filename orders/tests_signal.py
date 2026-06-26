"""
Test untuk auto-sync signal antara StatusPerjalananBarang dan Order.
Memastikan Order.status selalu konsisten dengan tracking status terbaru.
"""
from django.test import TestCase
from django.contrib.auth import get_user_model
from .models import Order, StatusPerjalananBarang

User = get_user_model()


class OrderStatusAutoSyncSignalTest(TestCase):
    """Test auto-sync Order.status ketika StatusPerjalananBarang di-create"""

    def setUp(self):
        """Setup test data"""
        self.user = User.objects.create_user(
            email='testuser@example.com',
            password='testpass123',
            is_active=True
        )
        
        self.order = Order.objects.create(
            order_number='ORD-001-TEST',
            user=self.user,
            total_price=100000,
            status='pending'
        )
    
    def test_tracking_dikonfirmasi_updates_order_status_to_confirmed(self):
        """Test: Tracking dikonfirmasi → Order.status = confirmed"""
        StatusPerjalananBarang.objects.create(
            pesanan=self.order,
            status='dikonfirmasi',
            keterangan='Test'
        )
        
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, 'confirmed')
    
    def test_tracking_sedang_dikemas_updates_order_status_to_processing(self):
        """Test: Tracking sedang_dikemas → Order.status = processing"""
        StatusPerjalananBarang.objects.create(
            pesanan=self.order,
            status='sedang_dikemas',
            keterangan='Test'
        )
        
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, 'processing')
    
    def test_tracking_dalam_perjalanan_updates_order_status_to_shipped(self):
        """Test: Tracking dalam_perjalanan → Order.status = shipped"""
        StatusPerjalananBarang.objects.create(
            pesanan=self.order,
            status='dalam_perjalanan',
            keterangan='Test'
        )
        
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, 'shipped')
    
    def test_tracking_selesai_updates_order_status_to_completed(self):
        """Test: Tracking selesai → Order.status = completed"""
        StatusPerjalananBarang.objects.create(
            pesanan=self.order,
            status='selesai',
            keterangan='Test'
        )
        
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, 'completed')
    
    def test_tracking_gagal_kirim_updates_order_status_to_cancelled(self):
        """Test: Tracking gagal_kirim → Order.status = cancelled"""
        StatusPerjalananBarang.objects.create(
            pesanan=self.order,
            status='gagal_kirim',
            keterangan='Test'
        )
        
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, 'cancelled')
    
    def test_all_tracking_statuses_have_mapping(self):
        """Test: Semua tracking status memiliki mapping ke order status"""
        tracking_statuses_with_expected = [
            ('pesanan_diterima', 'pending'),
            ('dikonfirmasi', 'confirmed'),
            ('sedang_dikemas', 'processing'),
            ('dikirim_ke_kurir', 'shipped'),
            ('dalam_perjalanan', 'shipped'),
            ('tiba_di_kota', 'shipped'),
            ('siap_diantar', 'shipped'),
            ('selesai', 'completed'),
            ('gagal_kirim', 'cancelled'),
            ('dikembalikan', 'cancelled'),
            ('dibatalkan', 'cancelled'),
        ]
        
        for status, expected_order_status in tracking_statuses_with_expected:
            with self.subTest(status=status):
                order = Order.objects.create(
                    order_number=f'ORD-{status}',
                    user=self.user,
                    total_price=100000,
                    status='pending'
                )
                
                StatusPerjalananBarang.objects.create(
                    pesanan=order,
                    status=status,
                    keterangan='Test'
                )
                
                order.refresh_from_db()
                # Verify status ter-mapping dengan benar
                self.assertEqual(
                    order.status, 
                    expected_order_status,
                    f'Status {status} should map to {expected_order_status}, got {order.status}'
                )
    
    def test_signal_only_triggers_on_create_not_update(self):
        """Test: Signal hanya trigger pada create, bukan update"""
        tracking = StatusPerjalananBarang.objects.create(
            pesanan=self.order,
            status='sedang_dikemas',
            keterangan='Test'
        )
        
        self.order.refresh_from_db()
        initial_status = self.order.status
        self.assertEqual(initial_status, 'processing')
        
        # Update tracking status (should NOT trigger signal)
        tracking.status = 'selesai'
        tracking.save()
        
        self.order.refresh_from_db()
        # Status harus tetap processing karena signal hanya trigger on create
        self.assertEqual(self.order.status, 'processing')
