from django.db import models
from django.conf import settings


class AdminLogAktivitas(models.Model):
    KATEGORI_CHOICES = [
        ('produk',   'Manajemen Produk'),
        ('pesanan',  'Manajemen Pesanan'),
        ('ulasan',   'Moderasi Ulasan'),
        ('saran',    'Kelola Kritik & Saran'),
        ('voucher',  'Manajemen Voucher'),
        ('user',     'Manajemen User'),
        ('lainnya',  'Lainnya'),
    ]

    admin = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='log_aktivitas'
    )
    kategori = models.CharField(
        max_length=20,
        choices=KATEGORI_CHOICES,
        default='lainnya'
    )
    aktivitas = models.CharField(
        max_length=255,
        help_text="Contoh: Tambah Produk, Update Status Pesanan"
    )
    keterangan = models.TextField(
        blank=True,
        help_text="Detail aktivitas yang dilakukan"
    )
    objek_terkait = models.CharField(
        max_length=255,
        blank=True,
        help_text="Contoh: Produk ID 5, Pesanan #ORD-001"
    )
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'admin_panel_log_aktivitas'
        verbose_name = 'Log Aktivitas Admin'
        verbose_name_plural = 'Log Aktivitas Admin'
        ordering = ['-timestamp']

    def __str__(self):
        admin_email = self.admin.email if self.admin else 'Unknown'
        return f"[{self.timestamp.strftime('%d/%m/%Y %H:%M')}] {admin_email} - {self.aktivitas}"
