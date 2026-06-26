from django.test import TestCase
from django.urls import reverse

from feedback.models import Review
from orders.models import Order, OrderItem
from products.models import Product
from users.models import User


class ReviewPermissionTests(TestCase):
    def setUp(self):
        self.product = Product.objects.create(
            name='Produk Uji',
            slug='produk-uji',
            category='kaos',
            harga_eceran=50000,
            stock=10,
            is_active=True,
        )
        self.buyer = User.objects.create_user(email='buyer@example.com', password='secret123')
        self.seller = User.objects.create_user(email='seller@example.com', password='secret123', is_seller=True)
        self.admin = User.objects.create_user(email='admin@example.com', password='secret123', is_staff=True)

        self.order = Order.objects.create(
            order_number='TEST-001',
            status='completed',
            total_price=50000,
            user=self.buyer,
        )
        OrderItem.objects.create(order=self.order, product=self.product, quantity=1, price=50000)

    def test_seller_cannot_submit_review(self):
        self.client.force_login(self.seller)

        response = self.client.post(
            reverse('product_detail', kwargs={'pk': self.product.pk}),
            {'submit_review': '1', 'rating': '5', 'komentar': 'Bagus sekali'},
            follow=True,
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(Review.objects.count(), 0)

    def test_admin_cannot_submit_review(self):
        self.client.force_login(self.admin)

        response = self.client.post(
            reverse('product_detail', kwargs={'pk': self.product.pk}),
            {'submit_review': '1', 'rating': '5', 'komentar': 'Bagus sekali'},
            follow=True,
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(Review.objects.count(), 0)
