from django.contrib import admin
from .models import Product, ProductImage, VoucherPromo


class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 1


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = [
        'name', 'category', 'jenis_jual', 'tipe_produk', 'price',
        'stock', 'is_active', 'created_at'
    ]
    list_filter = ['category', 'jenis_jual', 'tipe_produk', 'is_active']
    search_fields = ['name', 'slug', 'color']
    readonly_fields = ['created_at', 'updated_at']
    inlines = [ProductImageInline]


@admin.register(ProductImage)
class ProductImageAdmin(admin.ModelAdmin):
    list_display = ['product', 'image', 'uploaded_at']
    list_filter = ['uploaded_at', 'product']
    search_fields = ['product__name']


@admin.register(VoucherPromo)
class VoucherPromoAdmin(admin.ModelAdmin):
    list_display = ['kode_voucher', 'tipe_potongan', 'nilai_potongan',
                    'min_pembelian', 'sudah_dipakai', 'kuota_penggunaan',
                    'tanggal_kadaluarsa', 'is_active']
    list_filter = ['tipe_potongan', 'is_active']
    search_fields = ['kode_voucher', 'deskripsi']
    readonly_fields = ['sudah_dipakai', 'created_at']
