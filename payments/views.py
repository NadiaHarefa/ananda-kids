from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth import get_user_model
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django.utils import timezone
from django.conf import settings
from django.core.cache import cache
from django.core.mail import send_mail
import json
import uuid
import hashlib
import base64
import requests
import threading
import datetime

from .models import Payment, PaymentNotification
from orders.models import Notification, Order, OrderItem
from orders.views import reduce_stock_for_confirmed_order
from ananda_kids.views import (
    get_cart_items,
    get_cart_summary,
    reserve_cart_stock,
    clear_stock_reservations_by_order,
    mark_stock_reservation_for_order,
)
User = get_user_model()


# ─── Simulasi Gateway (ganti dengan Midtrans/Xendit di production) ───────────

def _simulate_gateway_response(method, amount, order_id):
    """Simulate payment gateway response for demo purposes."""
    base = {
        'order_id': order_id,
        'gross_amount': str(amount),
        'transaction_id': f'TRX-{uuid.uuid4().hex[:12].upper()}',
    }

    va_map = {
        'va_bca': ('BCA', f'880800{uuid.uuid4().int % 10**10:010d}'),
        'va_mandiri': ('Mandiri', f'702020{uuid.uuid4().int % 10**10:010d}'),
        'va_bni': ('BNI', f'988{uuid.uuid4().int % 10**12:012d}'),
        'va_bri': ('BRI', f'26215{uuid.uuid4().int % 10**10:010d}'),
    }

    if method in va_map:
        bank, va_number = va_map[method]
        return {**base, 'type': 'va', 'bank': bank, 'va_number': va_number}

    if method == 'qris':
        return {**base, 'type': 'qris', 'qr_string': 'SIMULASI_QRIS_STRING', 'qr_url': 'https://api.qrserver.com/v1/create-qr-code/?size=200x200&data=' + order_id}

    if method in ('gopay', 'ovo', 'dana', 'shopeepay'):
        label = {'gopay': 'GoPay', 'ovo': 'OVO', 'dana': 'DANA', 'shopeepay': 'ShopeePay'}[method]
        return {**base, 'type': 'ewallet', 'ewallet': label, 'deeplink': '#', 'qr_url': 'https://api.qrserver.com/v1/create-qr-code/?size=200x200&data=' + order_id}

    if method == 'credit_card':
        return {**base, 'type': 'card', 'redirect_url': '#'}

    if method == 'cod':
        return {**base, 'type': 'cod'}

    return {**base, 'type': 'transfer', 'bank_account': '1234567890', 'bank_name': 'Bank Ananda', 'account_name': 'PT Ananda Kids Indonesia'}


def _get_default_shipping_address(user):
    alamat_default = user.alamat_pengiriman.filter(is_default=True).first()
    if not alamat_default:
        alamat_default = user.alamat_pengiriman.first()
    if not alamat_default:
        return ''

    parts = [
        alamat_default.nama_penerima,
        alamat_default.detail_alamat,
        alamat_default.kota_kabupaten,
        alamat_default.provinsi,
    ]
    if alamat_default.kode_pos:
        parts.append(alamat_default.kode_pos)
    return ', '.join([part for part in parts if part])


def _get_default_shipping_details(user):
    alamat_default = user.alamat_pengiriman.filter(is_default=True).first()
    if not alamat_default:
        alamat_default = user.alamat_pengiriman.first()
    if not alamat_default:
        return '', None

    address = _get_default_shipping_address(user)
    return address, alamat_default


def _midtrans_enabled():
    return bool(getattr(settings, 'MIDTRANS_SERVER_KEY', '').strip())


def _midtrans_base_url():
    if getattr(settings, 'MIDTRANS_BASE_URL', '').strip():
        return settings.MIDTRANS_BASE_URL.rstrip('/')
    return 'https://api.sandbox.midtrans.com' if settings.DEBUG else 'https://api.midtrans.com'


def _midtrans_headers():
    server_key = getattr(settings, 'MIDTRANS_SERVER_KEY', '')
    token = base64.b64encode(f"{server_key}:".encode()).decode()
    return {
        'Authorization': f'Basic {token}',
        'Content-Type': 'application/json',
    }


def _verify_midtrans_notification(data):
    signature_key = data.get('signature_key')
    if not signature_key:
        return False

    server_key = getattr(settings, 'MIDTRANS_SERVER_KEY', '')
    raw = (data.get('order_id', '') or '') + (data.get('status_code', '') or '') + (data.get('gross_amount', '') or '') + server_key
    return signature_key == hashlib.sha512(raw.encode('utf-8')).hexdigest()


def _map_midtrans_response(raw_response, method):
    response = {
        'order_id': raw_response.get('order_id'),
        'transaction_id': raw_response.get('transaction_id'),
        'type': raw_response.get('payment_type', method),
        'raw': raw_response,
    }

    payment_type = raw_response.get('payment_type', method)
    if payment_type == 'bank_transfer':
        response['type'] = 'va'
        va_numbers = raw_response.get('va_numbers') or []
        if va_numbers:
            response['bank'] = va_numbers[0].get('bank')
            response['va_number'] = va_numbers[0].get('va_number')
        else:
            response['bank'] = raw_response.get('permata_va_number') and 'Permata'
            response['va_number'] = raw_response.get('permata_va_number')
        if not response.get('va_number'):
            response['payment_code'] = raw_response.get('payment_code')

    elif payment_type in ('gopay', 'ovo', 'dana', 'shopeepay'):
        response['type'] = 'ewallet'
        response['ewallet'] = payment_type
        actions = raw_response.get('actions') or []
        for action in actions:
            if action.get('name') in ('deeplink-redirect', 'deeplink'):
                response['deeplink'] = action.get('url')
            if action.get('name') in ('generate-qr-code', 'qr_code') or action.get('type') == 'qr':
                response['qr_url'] = action.get('url')
        if not response.get('deeplink') and actions:
            response['deeplink'] = actions[0].get('url')

    elif payment_type == 'qris':
        response['type'] = 'qris'
        response['qr_url'] = raw_response.get('qr_string') or (raw_response.get('actions') or [{}])[0].get('url')

    elif payment_type == 'credit_card':
        response['type'] = 'card'
        response['redirect_url'] = raw_response.get('redirect_url') or (raw_response.get('actions') or [{}])[0].get('url')

    elif payment_type == 'cod':
        response['type'] = 'cod'

    response['payment_url'] = raw_response.get('payment_url') or response.get('redirect_url')
    response['qr_url'] = response.get('qr_url') or raw_response.get('qr_code_url')
    return response


def _create_midtrans_transaction(order_id, amount, method):
    if method == 'cod':
        return _simulate_gateway_response(method, amount, order_id)

    if not _midtrans_enabled():
        return _simulate_gateway_response(method, amount, order_id)

    payment_type = method
    payload = {
        'transaction_details': {
            'order_id': order_id,
            'gross_amount': int(amount),
        }
    }

    if method.startswith('va_'):
        payment_type = 'bank_transfer'
        payload['payment_type'] = 'bank_transfer'
        payload['bank_transfer'] = {'bank': method.split('_', 1)[1]}
    elif method in ('gopay', 'ovo', 'dana', 'shopeepay', 'qris', 'credit_card'):
        payload['payment_type'] = method
        if method == 'credit_card':
            payload['credit_card'] = {'secure': True}
    elif method == 'bank_transfer':
        payload['payment_type'] = 'bank_transfer'
    else:
        payload['payment_type'] = method

    try:
        url = f"{_midtrans_base_url().rstrip('/')}/v2/charge"
        response = requests.post(url, headers=_midtrans_headers(), json=payload, timeout=15)
        response.raise_for_status()
        return _map_midtrans_response(response.json(), method)
    except Exception:
        return _simulate_gateway_response(method, amount, order_id)


def _schedule_settlement_email(payment, delay_seconds=300):
    if not payment or payment.status != 'paid':
        return

    schedule_key = f'settlement_email_scheduled:{payment.id}'
    if cache.get(schedule_key):
        return

    cache.set(schedule_key, True, timeout=delay_seconds + 60)
    thread = threading.Timer(delay_seconds, _send_settlement_email, args=(str(payment.id),))
    thread.daemon = True
    thread.start()


def _send_settlement_email(payment_id):
    try:
        payment = Payment.objects.select_related('user', 'order').get(id=payment_id)
    except Payment.DoesNotExist:
        return

    if payment.status != 'paid':
        return

    subject = f'Pembayaran Diterima untuk Pesanan {payment.order.order_number if payment.order else payment.gateway_order_id}'
    message = (
        f'Halo {payment.user.get_full_name() or payment.user.email},\n\n'
        f'Pembayaran Anda sebesar Rp {int(payment.amount):,} telah diterima dan pesanan Anda sedang diproses.\n'
        f'Nomor pesanan: {payment.order.order_number if payment.order else payment.gateway_order_id}\n\n'
        'Terima kasih telah berbelanja di Ananda Kids. Jika Anda memiliki pertanyaan, balas email ini atau hubungi layanan pelanggan kami.\n'
    )
    try:
        send_mail(subject, message, settings.DEFAULT_FROM_EMAIL, [payment.user.email], fail_silently=False)
    except Exception:
        pass


def _get_rajaongkir_headers():
    return {
        'key': getattr(settings, 'RAJAONGKIR_API_KEY', ''),
        'Content-Type': 'application/x-www-form-urlencoded',
    }


def _rajaongkir_request(path, method='GET', params=None, data=None):
    api_key = getattr(settings, 'RAJAONGKIR_API_KEY', '').strip()
    if not api_key:
        return None

    url = f'https://api.rajaongkir.com/starter{path}'
    try:
        if method == 'GET':
            response = requests.get(url, headers=_get_rajaongkir_headers(), params=params, timeout=15)
        else:
            response = requests.post(url, headers=_get_rajaongkir_headers(), data=data, timeout=15)
        response.raise_for_status()
        payload = response.json()
        return payload.get('rajaongkir', {}).get('results') or payload.get('rajaongkir')
    except Exception:
        return None


def _calculate_shipping_cost(alamat_default, cart_items):
    if not alamat_default:
        return None

    destination_city = alamat_default.kota_kabupaten
    weight_grams = sum(item['qty'] for item in cart_items) * 1000
    return get_rajaongkir_shipping_cost(destination_city, weight_grams)


def _find_rajaongkir_city_id(city_name):
    if not city_name:
        return None
    result = _rajaongkir_request('/city', params={'q': city_name})
    if not result:
        return None
    if isinstance(result, list) and result:
        return result[0].get('city_id')
    if isinstance(result, dict) and result.get('results'):
        return result['results'][0].get('city_id')
    return None


def get_rajaongkir_shipping_cost(destination_city, weight_grams, courier='jne'):
    origin = getattr(settings, 'RAJAONGKIR_ORIGIN_CITY_ID', '').strip()
    if not origin or not destination_city or not getattr(settings, 'RAJAONGKIR_API_KEY', '').strip():
        return None

    destination_id = _find_rajaongkir_city_id(destination_city)
    if not destination_id:
        return None

    data = {
        'origin': origin,
        'destination': destination_id,
        'weight': int(weight_grams),
        'courier': courier,
    }
    result = _rajaongkir_request('/cost', method='POST', data=data)
    if not result:
        return None

    costs = []
    if isinstance(result, dict):
        raja = result.get('results') or []
        for item in raja:
            for cost in item.get('costs', []):
                for detail in cost.get('cost', []):
                    costs.append({
                        'service': cost.get('service'),
                        'description': cost.get('description'),
                        'value': detail.get('value'),
                        'etd': detail.get('etd'),
                    })
    if not costs:
        return None
    costs.sort(key=lambda x: x['value'] or 0)
    return costs[0]['value']


def get_rajaongkir_tracking_info(courier, awb):
    if not courier or not awb or not getattr(settings, 'RAJAONGKIR_API_KEY', '').strip():
        raise ValueError('RajaOngkir API key atau parameter tracking tidak tersedia.')

    data = {
        'waybill': awb,
        'courier': courier,
    }
    result = _rajaongkir_request('/waybill', method='POST', data=data)
    if not result:
        raise ValueError('Gagal mengambil status pengiriman dari RajaOngkir.')

    summary = result.get('result', {}).get('summary', {})
    details = result.get('result', {}).get('delivery_status', {})
    manifest = result.get('result', {}).get('manifest', [])
    return {
        'summary': summary,
        'delivery_status': details,
        'manifest': manifest,
        'courier': courier,
        'awb': awb,
    }


# ─── Views ────────────────────────────────────────────────────────────────────

@login_required
def checkout_payment(request):
    """Halaman pilih metode pembayaran."""
    cart_items = get_cart_items(request)
    
    if not cart_items:
        messages.warning(request, 'Keranjang Anda kosong.')
        return redirect('products')
    
    summary = get_cart_summary(cart_items)
    cart_total = summary['subtotal']

    shipping_address, alamat_default = _get_default_shipping_details(request.user)
    if not shipping_address:
        messages.warning(request, 'Silakan tambahkan alamat pengiriman terlebih dahulu di Profil > Kelola Alamat.')
        return redirect('kelola_alamat')

    if not reserve_cart_stock(request):
        return redirect('cart')

    shipping_cost = _calculate_shipping_cost(alamat_default, cart_items)
    if shipping_cost is None:
        shipping_cost = 15000
    service_fee = 2000
    total = int(cart_total + shipping_cost + service_fee)

    payment_methods = [
        {
            'group': 'Virtual Account',
            'icon': '🏦',
            'methods': [
                {'id': 'va_bca', 'name': 'BCA Virtual Account', 'logo': 'bca', 'color': '#005DAA'},
                {'id': 'va_mandiri', 'name': 'Mandiri Virtual Account', 'logo': 'mandiri', 'color': '#003D8F'},
                {'id': 'va_bni', 'name': 'BNI Virtual Account', 'logo': 'bni', 'color': '#F26522'},
                {'id': 'va_bri', 'name': 'BRI Virtual Account', 'logo': 'bri', 'color': '#003D8F'},
            ]
        },
        {
            'group': 'Dompet Digital',
            'icon': '💳',
            'methods': [
                {'id': 'gopay', 'name': 'GoPay', 'logo': 'gopay', 'color': '#00AED6'},
                {'id': 'ovo', 'name': 'OVO', 'logo': 'ovo', 'color': '#4C3494'},
                {'id': 'dana', 'name': 'DANA', 'logo': 'dana', 'color': '#118EEA'},
                {'id': 'shopeepay', 'name': 'ShopeePay', 'logo': 'shopeepay', 'color': '#EE4D2D'},
            ]
        },
        {
            'group': 'Lainnya',
            'icon': '⚡',
            'methods': [
                {'id': 'qris', 'name': 'QRIS', 'logo': 'qris', 'color': '#E61E26'},
                {'id': 'credit_card', 'name': 'Kartu Kredit / Debit', 'logo': 'card', 'color': '#1A1A2E'},
                {'id': 'cod', 'name': 'Bayar di Tempat (COD)', 'logo': 'cod', 'color': '#27AE60'},
            ]
        },
    ]

    context = {
        'cart_items': cart_items,
        'cart_total': int(cart_total),
        'shipping_cost': shipping_cost,
        'service_fee': service_fee,
        'total': total,
        'payment_methods': payment_methods,
        'shipping_address': shipping_address,
    }
    return render(request, 'payments/checkout_payment.html', context)


@login_required
@require_POST
def process_payment(request):
    """Proses pembayaran dan buat transaksi."""
    cart_items = get_cart_items(request)
    if not cart_items:
        messages.warning(request, 'Keranjang Anda kosong.')
        return redirect('products')

    summary = get_cart_summary(cart_items)
    cart_total = summary['subtotal']
    service_fee = 2000

    try:
        amount = int(request.POST.get('amount', 0))
    except (TypeError, ValueError):
        amount = 0

    method = request.POST.get('method')
    if not method or amount <= 0:
        messages.error(request, 'Data pembayaran tidak valid.')
        return redirect('checkout_payment')

    valid_methods = [
        'va_bca', 'va_mandiri', 'va_bni', 'va_bri',
        'gopay', 'ovo', 'dana', 'shopeepay',
        'qris', 'credit_card', 'cod', 'bank_transfer'
    ]
    if method not in valid_methods:
        messages.error(request, 'Metode pembayaran tidak valid.')
        return redirect('checkout_payment')

    shipping_address, alamat_default = _get_default_shipping_details(request.user)
    if not shipping_address:
        messages.error(request, 'Alamat pengiriman tidak ditemukan. Silakan tambahkan alamat pengiriman terlebih dahulu.')
        return redirect('kelola_alamat')

    shipping_cost = _calculate_shipping_cost(alamat_default, cart_items)
    if shipping_cost is None:
        shipping_cost = 15000

    total_amount = int(cart_total + shipping_cost + service_fee)
    if amount != total_amount:
        messages.error(request, 'Jumlah pembayaran tidak sesuai dengan total pesanan.')
        return redirect('checkout_payment')

    gateway_order_id = f'AK-{uuid.uuid4().hex[:10].upper()}'
    gateway_resp = _create_midtrans_transaction(gateway_order_id, amount, method)

    order = Order.objects.create(
        order_number=gateway_order_id,
        total_price=total_amount,
        user=request.user,
        metode_bayar='cod' if method == 'cod' else 'transfer_langsung',
        shipping_address=shipping_address,
    )
    mark_stock_reservation_for_order(order, request)
    for item in cart_items:
        OrderItem.objects.create(
            order=order,
            product=item['product'],
            quantity=item['qty'],
            size=item['size'],
            price=item['product'].harga_eceran,
        )

    payment = Payment.objects.create(
        user=request.user,
        amount=total_amount,
        method=method,
        status='pending',
        gateway_order_id=gateway_order_id,
        gateway_transaction_id=gateway_resp.get('transaction_id'),
        gateway_response=gateway_resp,
        payment_code=gateway_resp.get('va_number') or gateway_resp.get('payment_code'),
        payment_url=gateway_resp.get('payment_url'),
        qr_code_url=gateway_resp.get('qr_url'),
        order=order,
        expired_at=timezone.now() + datetime.timedelta(hours=24),
    )

    seller_ids = set(item.product.owner_id for item in order.items.all() if item.product.owner_id)
    if seller_ids:
        sellers = User.objects.filter(pk__in=seller_ids, is_seller=True, is_active=True)
        for seller in sellers:
            Notification.objects.create(
                recipient=seller,
                order=order,
                title=f'Pesanan baru #{order.order_number}',
                message=(
                    f'Ada pesanan baru untuk produk Anda dengan total Rp{order.total_price:,}. '
                    f'Pembeli: {request.user.email}.'
                ),
                url=f'/seller/orders/{order.id}/',
            )

    admins = User.objects.filter(is_staff=True, is_active=True)
    for admin in admins:
        Notification.objects.create(
            recipient=admin,
            order=order,
            title=f'Pesanan baru #{order.order_number}',
            message=(
                f'Ada pesanan baru dari {request.user.email} dengan total Rp{order.total_price:,}. '
                'Silakan cek detail pesanan.'
            ),
            url=f'/admin-orders/{order.id}/',
        )

    if method == 'cod':
        payment.status = 'paid'
        payment.paid_at = timezone.now()
        payment.save()
        order.status = 'confirmed'
        order.save()
        reduce_stock_for_confirmed_order(order)
        clear_stock_reservations_by_order(order)
        _schedule_settlement_email(payment)
        request.session['cart'] = {}
        request.session.modified = True
        return redirect('payment_success', payment_id=payment.id)

    request.session['cart'] = {}
    request.session.modified = True

    return redirect('payment_instruction', payment_id=payment.id)


@login_required
def payment_instruction(request, payment_id):
    """Halaman instruksi pembayaran setelah memilih metode."""
    payment = get_object_or_404(Payment, id=payment_id, user=request.user)

    if payment.status == 'paid':
        return redirect('payment_success', payment_id=payment.id)

    resp = payment.gateway_response or {}

    context = {
        'payment': payment,
        'gateway': resp,
        'payment_type': resp.get('type', 'default'),
    }
    return render(request, 'payments/payment_instruction.html', context)


@login_required
def payment_success(request, payment_id):
    """Halaman sukses pembayaran."""
    payment = get_object_or_404(Payment, id=payment_id, user=request.user)
    return render(request, 'payments/payment_success.html', {'payment': payment})


@login_required
def payment_history(request):
    """Riwayat semua pembayaran user."""
    payments = Payment.objects.filter(user=request.user).order_by('-created_at')
    return render(request, 'payments/payment_history.html', {'payments': payments})


@login_required
def payment_detail(request, payment_id):
    """Detail satu transaksi pembayaran."""
    payment = get_object_or_404(Payment, id=payment_id, user=request.user)
    return render(request, 'payments/payment_detail.html', {'payment': payment})


@csrf_exempt
@require_POST
def payment_notification(request):
    """Webhook endpoint dari payment gateway."""
    try:
        data = json.loads(request.body)

        if _midtrans_enabled() and not _verify_midtrans_notification(data):
            return JsonResponse({"status": "invalid signature"}, status=400)

        order_id = data.get("order_id")
        transaction_status = data.get("transaction_status")
        fraud_status = data.get("fraud_status", "")

        try:
            payment = Payment.objects.get(gateway_order_id=order_id)
        except Payment.DoesNotExist:
            return JsonResponse({"status": "not found"}, status=404)

        # Simpan notifikasi
        PaymentNotification.objects.create(
            payment=payment,
            raw_data=data,
            transaction_status=transaction_status,
            fraud_status=fraud_status,
        )

        payment.gateway_response = data
        payment.gateway_transaction_id = payment.gateway_transaction_id or data.get('transaction_id')
        payment.payment_code = payment.payment_code or data.get('va_number') or data.get('payment_code')
        payment.payment_url = payment.payment_url or data.get('payment_url')
        payment.qr_code_url = payment.qr_code_url or data.get('qr_code_url')

        # Update status pembayaran
        if transaction_status == "capture" and fraud_status == "accept":
            payment.status = "paid"
            payment.paid_at = timezone.now()

        elif transaction_status == "settlement":
            payment.status = "paid"
            payment.paid_at = timezone.now()

        elif transaction_status in ("cancel", "deny", "failure"):
            payment.status = "failed"

        elif transaction_status == "expire":
            payment.status = "expired"

        elif transaction_status == "pending":
            payment.status = "pending"

        payment.save()

        # Sinkronkan status Order
        if payment.order:
            if payment.status == "paid":
                payment.order.status = "confirmed"
            elif payment.status == "failed":
                payment.order.status = "cancelled"
            elif payment.status == "expired":
                payment.order.status = "cancelled"

            payment.order.save()
            if payment.order.status == "confirmed":
                reduce_stock_for_confirmed_order(payment.order)
            clear_stock_reservations_by_order(payment.order)

        if payment.status == 'paid':
            _schedule_settlement_email(payment)

        return JsonResponse({"status": "ok"})

    except Exception as e:
        return JsonResponse(
            {
                "status": "error",
                "message": str(e),
            },
            status=500,
        )


@login_required
def simulate_payment_success(request, payment_id):
    """DEV ONLY: Simulasi pembayaran berhasil."""
    if not settings.DEBUG:
        return JsonResponse({'error': 'Not allowed'}, status=403)

    payment = get_object_or_404(Payment, id=payment_id, user=request.user)
    payment.status = 'paid'
    payment.paid_at = timezone.now()
    payment.save()
    
    if payment.order:
        payment.order.status = 'confirmed'
        payment.order.save()
        reduce_stock_for_confirmed_order(payment.order)
        clear_stock_reservations_by_order(payment.order)
        
    messages.success(request, '✅ Pembayaran berhasil disimulasikan!')
    return redirect('payment_success', payment_id=payment.id)