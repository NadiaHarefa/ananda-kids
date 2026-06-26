from django.contrib import admin
from .models import User, AlamatPengiriman

@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ['email', 'full_name', 'is_staff', 'is_active', 'is_seller', 'created_at']
    list_filter = ['is_staff', 'is_active', 'is_seller', 'gender']
    search_fields = ['email', 'full_name', 'phone_number']
    ordering = ['email']
    readonly_fields = ['created_at', 'updated_at']


@admin.register(AlamatPengiriman)
class AlamatPengirimanAdmin(admin.ModelAdmin):
    list_display = ['user', 'label_alamat', 'nama_penerima', 'kota_kabupaten', 'is_default']
    list_filter = ['is_default', 'kota_kabupaten']
    search_fields = ['user__email', 'nama_penerima', 'kota_kabupaten']
