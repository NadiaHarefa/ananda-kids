from django.db import migrations, models
import django.db.models.deletion
import uuid


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ('auth', '0012_alter_user_first_name_max_length'),
        # Uncomment jika sudah ada app orders:
        # ('orders', '0001_initial'),
    ]

    operations = [
        migrations.CreateModel(
            name='Payment',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('amount', models.DecimalField(decimal_places=2, max_digits=12)),
                ('method', models.CharField(choices=[
                    ('bank_transfer', 'Transfer Bank'),
                    ('va_bca', 'Virtual Account BCA'),
                    ('va_mandiri', 'Virtual Account Mandiri'),
                    ('va_bni', 'Virtual Account BNI'),
                    ('va_bri', 'Virtual Account BRI'),
                    ('gopay', 'GoPay'),
                    ('ovo', 'OVO'),
                    ('dana', 'DANA'),
                    ('shopeepay', 'ShopeePay'),
                    ('qris', 'QRIS'),
                    ('credit_card', 'Kartu Kredit/Debit'),
                    ('cod', 'Bayar di Tempat (COD)'),
                ], max_length=30)),
                ('status', models.CharField(choices=[
                    ('pending', 'Menunggu Pembayaran'),
                    ('processing', 'Sedang Diproses'),
                    ('paid', 'Lunas'),
                    ('failed', 'Gagal'),
                    ('expired', 'Kadaluarsa'),
                    ('refunded', 'Dikembalikan'),
                ], default='pending', max_length=20)),
                ('gateway_transaction_id', models.CharField(blank=True, max_length=200, null=True)),
                ('gateway_order_id', models.CharField(blank=True, max_length=200, null=True)),
                ('gateway_response', models.JSONField(blank=True, null=True)),
                ('payment_code', models.CharField(blank=True, max_length=100, null=True)),
                ('payment_url', models.URLField(blank=True, null=True)),
                ('qr_code_url', models.URLField(blank=True, null=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('paid_at', models.DateTimeField(null=True, blank=True)),
                ('expired_at', models.DateTimeField(null=True, blank=True)),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='payments', to='auth.user')),
            ],
            options={
                'verbose_name': 'Pembayaran',
                'verbose_name_plural': 'Pembayaran',
                'ordering': ['-created_at'],
            },
        ),
        migrations.CreateModel(
            name='PaymentNotification',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('raw_data', models.JSONField()),
                ('transaction_status', models.CharField(max_length=50)),
                ('fraud_status', models.CharField(blank=True, max_length=50, null=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('payment', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='notifications', to='payments.payment')),
            ],
            options={
                'verbose_name': 'Notifikasi Pembayaran',
                'verbose_name_plural': 'Notifikasi Pembayaran',
                'ordering': ['-created_at'],
            },
        ),
    ]