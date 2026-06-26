from django.conf import settings
from django.db import models


class Order(models.Model):
    PAYMENT_METHOD_CHOICES = [
        ('transfer_langsung', 'Transfer Langsung'),
        ('bayar_setelah_terima', 'Bayar Setelah Terima'),
        ('cod', 'COD (Cash on Delivery)'),
        ('disepakati', 'Disepakati'),
    ]

    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('confirmed', 'Confirmed'),
        ('processing', 'Processing'),
        ('shipped', 'Shipped'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ]

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    stock_reduced = models.BooleanField(default=False)

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='orders'
    )

    order_number = models.CharField(max_length=50, unique=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    metode_bayar = models.CharField(
        max_length=30,
        choices=PAYMENT_METHOD_CHOICES,
        default='transfer_langsung'
    )

    order_number = models.CharField(max_length=50, unique=True)

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending'
    )

    metode_bayar = models.CharField(
        max_length=30,
        choices=PAYMENT_METHOD_CHOICES,
        default='transfer_langsung'
    )

    status_kesepakatan = models.CharField(
        max_length=255,
        blank=True,
        help_text='Catatan untuk PO yang pembayarannya fleksibel'
    )

    catatan_pembeli = models.TextField(
        blank=True,
        help_text='Pesan/negosiasi dari pembeli'
    )

    total_price = models.PositiveIntegerField()

    shipping_address = models.TextField(blank=True)

    resi_number = models.CharField(
        max_length=50,
        blank=True
    )
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='orders')

    class Meta:
        verbose_name = 'Order'
        verbose_name_plural = 'Orders'
        ordering = ['-created_at']

    def __str__(self):
        return self.order_number

    @property
    def latest_status(self):
        return self.riwayat_status.order_by('-timestamp').first()


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey('products.Product', on_delete=models.PROTECT)
    quantity = models.PositiveIntegerField()
    size = models.CharField(max_length=50, blank=True)
    price = models.PositiveIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Order Item'
        verbose_name_plural = 'Order Items'

    def __str__(self):
        return f'{self.order.order_number} - {self.product.name}'


class Notification(models.Model):
    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='notifications'
    )
    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name='notifications',
        null=True,
        blank=True
    )
    title = models.CharField(max_length=255)
    message = models.TextField(blank=True)
    url = models.CharField(max_length=255, blank=True)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Notifikasi'
        verbose_name_plural = 'Notifikasi'

    def __str__(self):
        return f"{self.recipient.email} - {self.title}"


class Keranjang(models.Model):
    JENIS_HARGA_CHOICES = [
        ('eceran', 'Harga Eceran'),
        ('grosir', 'Harga Grosir'),
    ]

    pembeli = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='keranjang'
    )

    produk = models.ForeignKey(
        'products.Product',
        on_delete=models.CASCADE,
        related_name='di_keranjang'
    )

    kuantitas = models.IntegerField(default=1)

    ukuran_dipilih = models.CharField(
        max_length=20,
        blank=True
    )

    jenis_harga = models.CharField(
        max_length=10,
        choices=JENIS_HARGA_CHOICES,
        default='eceran'
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'orders_keranjang'
        verbose_name = 'Keranjang'
        verbose_name_plural = 'Keranjang'
        unique_together = ('pembeli', 'produk', 'ukuran_dipilih')

    def __str__(self):
        return f"Keranjang {self.pembeli.email} - {self.produk.name}"

    def get_harga(self):
        if self.jenis_harga == 'grosir':
            return self.produk.harga_grosir
        return self.produk.harga_eceran

    def get_subtotal(self):
        return self.get_harga() * self.kuantitas


class StatusPerjalananBarang(models.Model):
    STATUS_CHOICES = [
        ('pesanan_diterima',  'Pesanan Diterima'),
        ('dikonfirmasi',      'Pesanan Dikonfirmasi Admin'),
        ('sedang_dikemas',    'Sedang Dikemas'),
        ('dikirim_ke_kurir',  'Diserahkan ke Kurir'),
        ('dalam_perjalanan',  'Dalam Perjalanan'),
        ('tiba_di_kota',      'Tiba di Kota Tujuan'),
        ('siap_diantar',      'Siap Diantar'),
        ('selesai',           'Selesai / Diterima Pembeli'),
        ('gagal_kirim',       'Gagal Kirim'),
        ('dikembalikan',      'Dikembalikan ke Pengirim'),
        ('dibatalkan',        'Pesanan Dibatalkan'),
    ]

    pesanan = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name='riwayat_status'
    )
    status = models.CharField(
        max_length=30,
        choices=STATUS_CHOICES
    )
    keterangan = models.TextField(
        blank=True,
        help_text="Contoh: Paket diserahkan ke JNT, no resi JT123"
    )
    lokasi = models.CharField(
        max_length=200,
        blank=True,
        help_text="Contoh: Gudang Purbalingga, Kantor Pos Purwokerto"
    )
    dicatat_oleh = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='log_status_pesanan'
    )
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'orders_status_perjalanan'
        verbose_name = 'Status Perjalanan Barang'
        verbose_name_plural = 'Riwayat Status Pesanan'
        ordering = ['timestamp']

    def __str__(self):
        return f"{self.pesanan.order_number} - {self.get_status_display()}"
