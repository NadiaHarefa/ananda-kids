from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import (
    Order,
    StatusPerjalananBarang,
    Notification,
)

from feedback.models import ReviewReminder

@receiver(post_save, sender=Order)
def buat_status_awal(sender, instance, created, **kwargs):
    if created:
        StatusPerjalananBarang.objects.create(
            pesanan=instance,
            status='pesanan_diterima',
            keterangan='Pesanan berhasil dibuat dan menunggu konfirmasi dari Ananda Kids.'
        )


@receiver(post_save, sender=Order)
def create_review_reminder_on_completed(sender, instance, created, **kwargs):
    if instance.status == 'completed' and not getattr(instance, '_review_reminder_created', False):
        for item in instance.items.select_related('product').all():
            if item.product and item.product.owner_id:
                ReviewReminder.objects.get_or_create(
                    order=instance,
                    defaults={
                        'user': instance.user,
                        'product': item.product,
                        'is_sent': False,
                    },
                )
        instance._review_reminder_created = True


@receiver(post_save, sender=StatusPerjalananBarang)
def auto_sync_order_status(sender, instance, created, **kwargs):
    """
    Auto-sync Order.status berdasarkan perubahan StatusPerjalananBarang.
    Mencegah data inconsistency antara order tracking dan order status.
    
    Mapping (aligned dengan admin_panel/views.py):
    - pesanan_diterima → pending
    - dikonfirmasi → confirmed
    - sedang_dikemas → processing
    - dikirim_ke_kurir → shipped
    - dalam_perjalanan, tiba_di_kota, siap_diantar → shipped
    - selesai → completed
    - gagal_kirim, dikembalikan, dibatalkan → cancelled
    """
    if created and instance.pesanan:
        TRACKING_TO_ORDER_STATUS = {
            'pesanan_diterima': 'pending',
            'dikonfirmasi': 'confirmed',
            'sedang_dikemas': 'processing',
            'dikirim_ke_kurir': 'shipped',
            'dalam_perjalanan': 'shipped',
            'tiba_di_kota': 'shipped',
            'siap_diantar': 'shipped',
            'selesai': 'completed',
            'gagal_kirim': 'cancelled',
            'dikembalikan': 'cancelled',
            'dibatalkan': 'cancelled',
        }
        
        # Get new status from tracking
        new_order_status = TRACKING_TO_ORDER_STATUS.get(instance.status)
        
        if new_order_status:
            order = instance.pesanan
            order.status = new_order_status
            order.save(update_fields=['status', 'updated_at'])

        Notification.objects.create(
        recipient=order.user,
        title="Status Pesanan Diperbarui",
        message=f"Pesanan {order.order_number} sekarang berstatus '{instance.get_status_display()}'.",
        order=order,
    )