from django.conf import settings
from django.db import models
import uuid


class Payment(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Menunggu Pembayaran'),
        ('processing', 'Sedang Diproses'),
        ('paid', 'Lunas'),
        ('failed', 'Gagal'),
        ('expired', 'Kadaluarsa'),
        ('refunded', 'Dikembalikan'),
    ]

    METHOD_CHOICES = [
        ('bank_transfer', 'Transfer Bank'),
        ('va_bca', 'Virtual Account BCA'),
        ('va_mandiri', 'Virtual Account Mandiri'),
        ('va_bni', 'Virtual Account BNI'),
        ('va_bri', 'Virtual Account BRI'),
        ('gopay', 'GoPay'),
        ('ovo', 'OVO'),
        ('dana', 'DANA'),
        ('shopeepay', 'ShopeePay'),
        ('qris', 'QRIS'),
        ('credit_card', 'Kartu Kredit/Debit'),
        ('cod', 'Bayar di Tempat (COD)'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    order = models.OneToOneField(
        'orders.Order', on_delete=models.CASCADE,
        related_name='payment', null=True, blank=True
    )
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='payments')
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    method = models.CharField(max_length=30, choices=METHOD_CHOICES)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')

    # Gateway info
    gateway_transaction_id = models.CharField(max_length=200, blank=True, null=True)
    gateway_order_id = models.CharField(max_length=200, blank=True, null=True)
    gateway_response = models.JSONField(blank=True, null=True)

    # Virtual Account / Payment info
    payment_code = models.CharField(max_length=100, blank=True, null=True)
    payment_url = models.URLField(blank=True, null=True)
    qr_code_url = models.URLField(blank=True, null=True)

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    paid_at = models.DateTimeField(null=True, blank=True)
    expired_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Pembayaran'
        verbose_name_plural = 'Pembayaran'

    def __str__(self):
        return f"Payment #{str(self.id)[:8]} - {self.get_status_display()}"

    @property
    def is_paid(self):
        return self.status == 'paid'

    @property
    def is_expired(self):
        return self.status == 'expired'

    def get_method_icon(self):
        icons = {
            'va_bca': 'bca',
            'va_mandiri': 'mandiri',
            'va_bni': 'bni',
            'va_bri': 'bri',
            'gopay': 'gopay',
            'ovo': 'ovo',
            'dana': 'dana',
            'shopeepay': 'shopeepay',
            'qris': 'qris',
            'credit_card': 'card',
            'cod': 'cod',
        }
        return icons.get(self.method, 'default')


class PaymentNotification(models.Model):
    payment = models.ForeignKey(Payment, on_delete=models.CASCADE, related_name='notifications')
    raw_data = models.JSONField()
    transaction_status = models.CharField(max_length=50)
    fraud_status = models.CharField(max_length=50, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Notifikasi Pembayaran'
        verbose_name_plural = 'Notifikasi Pembayaran'

    def __str__(self):
        return f"Notif {self.payment} - {self.transaction_status}"