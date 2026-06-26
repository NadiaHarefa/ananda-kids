from django.contrib import admin
from django.utils.html import format_html
from .models import Payment, PaymentNotification


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ['short_id', 'user', 'amount_display', 'method', 'status_badge', 'created_at']
    list_filter = ['status', 'method', 'created_at']
    search_fields = ['user__username', 'user__email', 'gateway_order_id', 'gateway_transaction_id']
    readonly_fields = ['id', 'created_at', 'updated_at', 'paid_at', 'gateway_response']
    ordering = ['-created_at']

    fieldsets = (
        ('Informasi Utama', {
            'fields': ('id', 'user', 'order', 'amount', 'method', 'status')
        }),
        ('Gateway', {
            'fields': ('gateway_order_id', 'gateway_transaction_id', 'gateway_response', 'payment_code', 'payment_url', 'qr_code_url'),
            'classes': ('collapse',)
        }),
        ('Waktu', {
            'fields': ('created_at', 'updated_at', 'paid_at', 'expired_at')
        }),
    )

    def short_id(self, obj):
        return str(obj.id)[:8].upper()
    short_id.short_description = 'ID'

    def amount_display(self, obj):
        return f'Rp {obj.amount:,.0f}'
    amount_display.short_description = 'Jumlah'

    def status_badge(self, obj):
        colors = {
            'pending': '#F39C12',
            'processing': '#3498DB',
            'paid': '#27AE60',
            'failed': '#E74C3C',
            'expired': '#95A5A6',
            'refunded': '#9B59B6',
        }
        color = colors.get(obj.status, '#999')
        return format_html(
            '<span style="background:{};color:white;padding:3px 8px;border-radius:12px;font-size:11px">{}</span>',
            color, obj.get_status_display()
        )
    status_badge.short_description = 'Status'


@admin.register(PaymentNotification)
class PaymentNotificationAdmin(admin.ModelAdmin):
    list_display = ['payment', 'transaction_status', 'fraud_status', 'created_at']
    list_filter = ['transaction_status', 'fraud_status']
    readonly_fields = ['payment', 'raw_data', 'transaction_status', 'fraud_status', 'created_at']
    ordering = ['-created_at']