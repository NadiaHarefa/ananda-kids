from django.conf import settings
from django.db import models
from django.db.models import SET_NULL


class Product(models.Model):
    JENIS_JUAL_CHOICES = [
        ('pcs', 'Pcs'),
        ('kodian', 'Kodian'),
    ]

    TIPE_PRODUK_CHOICES = [
        ('ready_stock', 'Ready Stock'),
        ('pre_order', 'Pre Order'),
    ]

    CATEGORY_CHOICES = [
        ('kaos', 'Kaos'),
        ('stelan', 'Stelan'),
        ('celana', 'Celana'),
        ('celdam', 'Celdam'),
    ]

    name = models.CharField(max_length=255)
    slug = models.SlugField(max_length=255, unique=True)
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES)
    jenis_jual = models.CharField(max_length=10, choices=JENIS_JUAL_CHOICES, default='pcs')
    tipe_produk = models.CharField(max_length=20, choices=TIPE_PRODUK_CHOICES, default='ready_stock')
    harga_eceran = models.PositiveIntegerField()
    harga_grosir = models.PositiveIntegerField(blank=True, null=True)
    ukuran = models.CharField(max_length=50, blank=True)
    rentang_usia = models.CharField(max_length=50, blank=True)
    lingkar_dada = models.CharField(max_length=50, blank=True)
    panjang_badan = models.CharField(max_length=50, blank=True)
    panjang_celana = models.CharField(max_length=50, blank=True)
    status_ready = models.BooleanField(default=False)
    is_promo = models.BooleanField(default=False)
    description = models.TextField(blank=True)
    image = models.ImageField(upload_to='products/', blank=True, null=True)
    color = models.CharField(max_length=50, blank=True)
    variants = models.JSONField(default=list, blank=True)
    sizes = models.JSONField(default=list, blank=True)
    old_price = models.PositiveIntegerField(blank=True, null=True)
    rating = models.FloatField(default=0.0)
    sold = models.PositiveIntegerField(default=0)
    promo_text = models.CharField(max_length=255, blank=True)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=SET_NULL, null=True, blank=True, related_name='products')
    stock = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Product'
        verbose_name_plural = 'Products'

    def __str__(self):
        return self.name

    @property
    def price(self):
        return self.harga_eceran

    def get_variant_data(self):
        variants = []
        raw_variants = self.variants or []
        if isinstance(raw_variants, list):
            for variant in raw_variants:
                if not isinstance(variant, dict):
                    continue
                color_name = variant.get('color') or variant.get('name') or ''
                if not color_name:
                    continue
                variants.append({
                    'color': color_name,
                    'name': variant.get('name') or color_name,
                    'price': variant.get('price', self.harga_eceran),
                    'old_price': variant.get('old_price', self.old_price),
                    'stock': variant.get('stock', self.stock),
                    'image': variant.get('image') or (self.image.url if self.image else ''),
                    'gallery': variant.get('gallery') or ([variant.get('image')] if variant.get('image') else []),
                    'is_default': bool(variant.get('is_default', False)),
                })

        if not variants:
            variants.append({
                'color': self.color or 'Default',
                'name': self.color or 'Default',
                'price': self.harga_eceran,
                'old_price': self.old_price,
                'stock': self.stock,
                'image': self.image.url if self.image else '',
                'gallery': [self.image.url] if self.image else [],
                'is_default': True,
            })

        default_variant = next((variant for variant in variants if variant.get('is_default')), None)
        if default_variant is None:
            default_variant = variants[0]
            default_variant['is_default'] = True
        for variant in variants:
            if variant is not default_variant:
                variant['is_default'] = False
        return variants, default_variant


class ProductImage(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='images')
    image = models.ImageField(upload_to='products/')
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Product Image'
        verbose_name_plural = 'Product Images'

    def __str__(self):
        return f'{self.product.name} Image'


class VoucherPromo(models.Model):
    TIPE_CHOICES = [
        ('persentase', 'Persentase (%)'),
        ('nominal', 'Nominal (Rp)'),
    ]

    kode_voucher = models.CharField(
        max_length=50,
        unique=True,
        help_text='Contoh: ANANDA10, DISKON50RB'
    )
    deskripsi = models.CharField(max_length=200, blank=True)
    tipe_potongan = models.CharField(
        max_length=20,
        choices=TIPE_CHOICES,
        default='persentase'
    )
    nilai_potongan = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        help_text='Isi angka: 10 untuk 10%, atau 50000 untuk Rp50.000'
    )
    min_pembelian = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0,
        help_text='Minimum total belanja untuk bisa pakai voucher ini'
    )
    maks_potongan = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
        help_text='Maksimal potongan (khusus tipe persentase)'
    )
    kuota_penggunaan = models.IntegerField(
        default=100,
        help_text='Berapa kali voucher ini bisa dipakai total'
    )
    sudah_dipakai = models.IntegerField(default=0)
    tanggal_mulai = models.DateField()
    tanggal_kadaluarsa = models.DateField()
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'products_voucher_promo'
        verbose_name = 'Voucher Promo'
        verbose_name_plural = 'Voucher Promo'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.kode_voucher} - {self.get_tipe_potongan_display()} {self.nilai_potongan}"

    def is_valid(self):
        from django.utils import timezone
        today = timezone.now().date()
        return (
            self.is_active and
            self.tanggal_mulai <= today <= self.tanggal_kadaluarsa and
            self.sudah_dipakai < self.kuota_penggunaan
        )

    def hitung_potongan(self, total_belanja):
        if not self.is_valid():
            return 0
        if total_belanja < self.min_pembelian:
            return 0
        if self.tipe_potongan == 'persentase':
            potongan = total_belanja * (self.nilai_potongan / 100)
            if self.maks_potongan:
                potongan = min(potongan, self.maks_potongan)
            return potongan
        else:
            return min(self.nilai_potongan, total_belanja)
