from django.contrib import admin
from .models import AdminLogAktivitas


@admin.register(AdminLogAktivitas)
class AdminLogAktivitasAdmin(admin.ModelAdmin):
    list_display = ['admin', 'kategori', 'aktivitas',
                    'objek_terkait', 'ip_address', 'timestamp']
    list_filter = ['kategori', 'timestamp']
    search_fields = ['admin__email', 'aktivitas', 'objek_terkait']
    readonly_fields = ['timestamp', 'ip_address']

    def has_add_permission(self, request):
        return False
