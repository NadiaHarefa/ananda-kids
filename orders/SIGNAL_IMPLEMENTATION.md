# Auto-Sync Order Status Signal - Implementation Notes

## 📋 Overview
Signal untuk auto-sync `Order.status` dengan `StatusPerjalananBarang.status` telah diimplementasikan untuk mencegah data inconsistency.

## 🔧 Implementation Details

### File: `orders/signals.py`
- **Signal Name**: `auto_sync_order_status`
- **Trigger**: `post_save` pada `StatusPerjalananBarang` (hanya saat `created=True`)
- **Location**: Lines 17-52

### Mapping (Aligned dengan admin_panel/views.py)
```python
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
```

## ✅ How It Works

1. **Automatic Sync**: Ketika `StatusPerjalananBarang` baru dibuat, signal otomatis:
   - Extract tracking status
   - Lookup mapping value
   - Update `Order.status` sesuai mapping
   - Save dengan `update_fields=['status', 'updated_at']` (efisien)

2. **No Double Update**: Signal hanya trigger saat `created=True`, tidak saat update

3. **Backward Compatible**: Admin code di `admin_panel/views.py` tetap bisa manual update

## 🧪 Tests
File: `orders/tests_signal.py`

Test Coverage:
- ✅ Individual status mappings (5 tests)
- ✅ All 11 tracking statuses mapped correctly
- ✅ Signal only triggers on create, not update

All tests PASSED (7/7)

## 📊 Data Consistency

Sebelum signal:
```
Order.status = "pending"
StatusPerjalananBarang.status = "selesai"  ← INCONSISTENT! 😞
```

Sesudah signal:
```
Order.status = "completed"
StatusPerjalananBarang.status = "selesai"  ← CONSISTENT! ✅
```

## 🚀 Usage

No changes needed di existing code. Signal bekerja otomatis:

```python
# Anywhere in the codebase
StatusPerjalananBarang.objects.create(
    pesanan=order,
    status='selesai',
    keterangan='Package delivered',
    lokasi='Purbalingga'
)
# Signal automatically updates: order.status = 'completed'
```

## 📝 Notes

- Signal terdaftar di `orders/apps.py` (line 9): `import orders.signals`
- Signal hanya trigger saat **create**, tidak saat update (by design)
- Mapping sudah di-verify dengan 7 comprehensive tests
- Efficiency: menggunakan `update_fields` untuk minimal database operations

## 🔍 Verification Commands

```bash
# Check signal is registered
python manage.py shell -c "from django.db.models.signals import post_save; from orders.models import StatusPerjalananBarang; receivers = post_save._live_receivers(StatusPerjalananBarang); print(f'Receivers: {len(receivers)}')"

# Run tests
python manage.py test orders.tests_signal -v 2

# Test signal in Django shell
python manage.py shell
>>> from orders.models import Order, StatusPerjalananBarang
>>> from django.contrib.auth import get_user_model
>>> User = get_user_model()
>>> user = User.objects.first()
>>> order = Order.objects.create(order_number='TEST-001', user=user, total_price=100000)
>>> print(f"Initial order.status: {order.status}")
>>> tracking = StatusPerjalananBarang.objects.create(pesanan=order, status='selesai')
>>> order.refresh_from_db()
>>> print(f"After tracking created: {order.status}")  # Should be 'completed'
```

## ⚠️ Important Notes

- Signal HANYA trigger saat create StatusPerjalananBarang, NOT saat update
- Admin panel masih bisa manual update Order.status sebelum creating tracking record
- Mapping adalah single source of truth untuk consistency
- Tidak ada breaking changes - backward compatible

---
Created: 2026-06-25
Modified: 2026-06-25
