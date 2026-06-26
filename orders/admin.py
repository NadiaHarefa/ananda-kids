from django.contrib import admin
from .models import Keranjang, Notification, StatusPerjalananBarang


class StatusPerjalananInline(admin.TabularInline):
    model = StatusPerjalananBarang
    extra = 1
    readonly_fields = ['timestamp']


@admin.register(Keranjang)
class KeranjangAdmin(admin.ModelAdmin):
    list_display = ['pembeli', 'produk', 'kuantitas',
                    'ukuran_dipilih', 'jenis_harga', 'created_at']
    list_filter = ['jenis_harga']
    search_fields = ['pembeli__email', 'produk__name']


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ['recipient', 'title', 'order', 'is_read', 'created_at']
    list_filter = ['is_read', 'created_at']
    search_fields = ['recipient__email', 'title', 'message']
    readonly_fields = ['created_at']


@admin.register(StatusPerjalananBarang)
class StatusPerjalananAdmin(admin.ModelAdmin):
    list_display = ['pesanan', 'status', 'lokasi',
                    'dicatat_oleh', 'timestamp']
    list_filter = ['status']
    search_fields = ['pesanan__order_number']
    readonly_fields = ['timestamp']
