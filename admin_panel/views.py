from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_http_methods
from django.db.models import Sum, Count, Q, Avg
from django.utils import timezone
from datetime import timedelta
from orders.models import Order, OrderItem, StatusPerjalananBarang
from products.models import Product, VoucherPromo
from feedback.models import (
    Review,
    ReviewPhoto,
    ReviewReminder,
    Survey,
    Suggestion,
)
from .models import AdminLogAktivitas
from .utils import catat_aktivitas
from django.views.decorators.csrf import csrf_protect
from django.middleware.csrf import get_token
from orders.models import Keranjang

def check_admin(user):
    """Check if user is staff/admin"""
    return user.is_authenticated and user.is_staff

def admin_required(view_func):
    """Decorator untuk melindungi admin views"""
    def wrapper(request, *args, **kwargs):
        if not check_admin(request.user):
            return redirect('home')
        return view_func(request, *args, **kwargs)
    return wrapper

@login_required(login_url='login')
@admin_required
def admin_dashboard(request):
    """Dashboard ringkasan untuk admin"""
    today = timezone.now().date()
    start_of_today = timezone.make_aware(timezone.datetime.combine(today, timezone.datetime.min.time()))
    end_of_today = timezone.make_aware(timezone.datetime.combine(today, timezone.datetime.max.time()))
    
    # Statistics untuk hari ini
    orders_today = Order.objects.filter(created_at__date=today)
    revenue_today = orders_today.aggregate(Sum('total_price'))['total_price__sum'] or 0
    
    # Best selling products (last 30 days)
    thirty_days_ago = timezone.now() - timedelta(days=30)
    best_products = OrderItem.objects.filter(
        order__created_at__gte=thirty_days_ago
    ).values('product__name').annotate(
        total_qty=Sum('quantity'),
        total_revenue=Sum('price')
    ).order_by('-total_qty')[:5]
    
    # Overall stats
    total_orders = Order.objects.count()
    total_products = Product.objects.count()
    total_users = request.user.__class__.objects.count()
    
    # Recent orders
    recent_orders = Order.objects.all().order_by('-created_at')[:10]
    
    # Pending reviews
    pending_reviews = Review.objects.filter(is_visible=False).count()
    
    # Pending suggestions
    pending_suggestions = Suggestion.objects.filter(status__in=['baru', 'sedang_ditinjau']).count()
    pending_review_reminders = ReviewReminder.objects.filter(is_sent=False).count()
    
    context = {
        'revenue_today': revenue_today,
        'orders_today_count': orders_today.count(),
        'best_products': best_products,
        'total_orders': total_orders,
        'total_products': total_products,
        'total_users': total_users,
        'recent_orders': recent_orders,
        'pending_reviews': pending_reviews,
        'pending_suggestions': pending_suggestions,'pending_review_reminders': pending_review_reminders,
        }
    return render(request, 'admin/dashboard.html', context)


@login_required(login_url='login')
@admin_required
def manage_products(request):
    """Manage products - list view"""
    products = Product.objects.all().order_by('-updated_at')
    
    context = {
        'products': products,
    }
    
    return render(request, 'admin/products.html', context)


@login_required(login_url='login')
@admin_required
def manage_orders(request):
    """Manage orders"""
    status_filter = request.GET.get('status', '')
    
    orders = Order.objects.all().order_by('-created_at').prefetch_related('riwayat_status')
    if status_filter:
        orders = orders.filter(riwayat_status__status=status_filter).distinct()

    context = {
        'orders': orders,
        'status_choices': StatusPerjalananBarang.STATUS_CHOICES,
        'current_status': status_filter,
    }
    
    return render(request, 'admin/orders.html', context)


@login_required(login_url='login')
@admin_required
@require_http_methods(["POST"])
@csrf_protect
def update_order_status(request, order_id):
    """
    Update order status dengan membuat tracking record baru.
    Order.status akan otomatis di-sync via signal saat StatusPerjalananBarang dibuat.
    """
    order = get_object_or_404(Order, id=order_id)
    status = request.POST.get('status', '').strip()
    resi_number = request.POST.get('resi_number', '').strip()
    catatan = request.POST.get('catatan', '').strip()
    lokasi = request.POST.get('lokasi', '').strip()
    
    # Validate status
    valid_statuses = [choice[0] for choice in StatusPerjalananBarang.STATUS_CHOICES]
    if not status or status not in valid_statuses:
        from django.contrib import messages
        messages.error(request, 'Status tidak valid!')
        return redirect('admin_orders')
    
    # Update resi number jika ada
    if resi_number:
        order.resi_number = resi_number
        order.save(update_fields=['resi_number', 'updated_at'])
    
    # Status keterangan defaults
    STATUS_KETERANGAN_DEFAULT = {
        'pesanan_diterima':   'Pesanan berhasil dibuat.',
        'dikonfirmasi':       'Pesanan telah dikonfirmasi oleh admin Ananda Kids.',
        'sedang_dikemas':     'Produk sedang dikemas dengan hati-hati.',
        'dikirim_ke_kurir':   f'Paket diserahkan ke kurir. No resi: {resi_number or "-"}',
        'dalam_perjalanan':   'Paket sedang dalam perjalanan menuju kota tujuan.',
        'tiba_di_kota':       'Paket telah tiba di kota tujuan.',
        'siap_diantar':       'Paket siap diantar ke alamat tujuan.',
        'selesai':            'Paket telah diterima oleh pembeli.',
        'gagal_kirim':        'Pengiriman mengalami kendala.',
        'dikembalikan':       'Paket dikembalikan ke pengirim.',
        'dibatalkan':         'Pesanan dibatalkan.',
    }
    
    # Create tracking record
    # Signal akan otomatis update Order.status saat record ini dibuat
    status_kwargs = {
        'pesanan': order,
        'status': status,
        'dicatat_oleh': request.user,
    }
    
    if catatan:
        status_kwargs['keterangan'] = catatan
    else:
        status_kwargs['keterangan'] = STATUS_KETERANGAN_DEFAULT.get(status, '')
    
    if lokasi:
        status_kwargs['lokasi'] = lokasi
    
    # Create tracking record - signal akan auto-update Order.status
    tracking = StatusPerjalananBarang.objects.create(**status_kwargs)
    
    from django.contrib import messages
    messages.success(request, f'Status pesanan diperbarui menjadi: {tracking.get_status_display()}')
    
    return redirect('admin_order_detail', order_id=order_id)


@login_required(login_url='login')
@admin_required
def order_detail(request, order_id):
    """Display order detail with update form"""
    order = get_object_or_404(Order, id=order_id)
    
    context = {
        'order': order,
        'status_choices': StatusPerjalananBarang.STATUS_CHOICES,
    }
    
    return render(request, 'admin/order_detail.html', context)


@login_required(login_url='login')
@admin_required
def manage_reviews(request):
    """Manage reviews for moderation"""
    review_status = request.GET.get('status', 'pending')
    
    if review_status == 'pending':
        reviews = Review.objects.filter(is_visible=False).order_by('-created_at')
    else:
        reviews = Review.objects.filter(is_visible=True).order_by('-created_at')
    
    reminders = ReviewReminder.objects.filter(is_sent=False).select_related('order', 'user', 'product').order_by('-created_at')

    context = {
        'reviews': reviews,
        'current_status': review_status,
        'review_reminders': reminders,
    }
    
    return render(request, 'admin/reviews.html', context)


@login_required(login_url='login')
@admin_required
@require_http_methods(["POST"])
def approve_review(request, review_id):
    """Approve/reject review"""
    review = get_object_or_404(Review, id=review_id)
    action = request.POST.get('action', 'approve')
    
    if action == 'approve':
        review.is_visible = True
    elif action == 'reject':
        review.delete()
        return redirect('admin_reviews')
    
    review.save()
    return redirect('admin_reviews')


@login_required(login_url='login')
@admin_required
def manage_suggestions(request):
    """Manage customer suggestions"""
    status_filter = request.GET.get('status', '')
    
    suggestions = Suggestion.objects.all().order_by('-created_at')
    if status_filter:
        suggestions = suggestions.filter(status=status_filter)
    
    context = {
        'suggestions': suggestions,
        'status_choices': Suggestion.STATUS_CHOICES,
        'current_status': status_filter,
    }
    
    return render(request, 'admin/suggestions.html', context)


@login_required(login_url='login')
@admin_required
def admin_voucher(request):
    vouchers = VoucherPromo.objects.all().order_by('-created_at')

    if request.method == 'POST':
        kode_voucher = request.POST.get('kode_voucher', '').strip()
        deskripsi = request.POST.get('deskripsi', '').strip()
        tipe_potongan = request.POST.get('tipe_potongan', 'persentase')
        nilai_potongan = request.POST.get('nilai_potongan', '0').strip()
        min_pembelian = request.POST.get('min_pembelian', '0').strip()
        maks_potongan = request.POST.get('maks_potongan', '').strip() or None
        kuota_penggunaan = request.POST.get('kuota_penggunaan', '100').strip()
        tanggal_mulai = request.POST.get('tanggal_mulai', '')
        tanggal_kadaluarsa = request.POST.get('tanggal_kadaluarsa', '')
        is_active = request.POST.get('is_active') == 'on'

        voucher = VoucherPromo.objects.create(
            kode_voucher=kode_voucher,
            deskripsi=deskripsi,
            tipe_potongan=tipe_potongan,
            nilai_potongan=nilai_potongan,
            min_pembelian=min_pembelian,
            maks_potongan=maks_potongan,
            kuota_penggunaan=kuota_penggunaan,
            tanggal_mulai=tanggal_mulai,
            tanggal_kadaluarsa=tanggal_kadaluarsa,
            is_active=is_active,
        )
        catat_aktivitas(
            request,
            kategori='voucher',
            aktivitas=f'Tambah voucher {voucher.kode_voucher}',
            keterangan=f'Voucher {voucher.kode_voucher} ditambahkan oleh admin',
            objek_terkait=f'Voucher {voucher.kode_voucher}'
        )
        return redirect('admin_voucher')

    context = {
        'vouchers': vouchers,
    }
    return render(request, 'admin/voucher.html', context)


@login_required(login_url='login')
@admin_required
def admin_laporan(request):
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')
    orders = Order.objects.all()

    if start_date:
        orders = orders.filter(created_at__date__gte=start_date)
    if end_date:
        orders = orders.filter(created_at__date__lte=end_date)

    monthly_orders = orders.annotate(month=timezone.functions.TruncMonth('created_at')).values('month').annotate(
        total_orders=Count('id'),
        total_revenue=Sum('total_price')
    ).order_by('month')

    best_products = OrderItem.objects.values('product__name').annotate(
        total_qty=Sum('quantity'),
        total_revenue=Sum('price')
    ).order_by('-total_qty')[:5]

    product_ratings = Product.objects.annotate(avg_rating=Avg('reviews__rating')).filter(avg_rating__isnull=False).order_by('-avg_rating')[:5]
    total_reviews = Review.objects.count()

    context = {
        'monthly_orders': list(monthly_orders),
        'best_products': best_products,
        'product_ratings': product_ratings,
        'total_reviews': total_reviews,
        'start_date': start_date,
        'end_date': end_date,
    }
    return render(request, 'admin/laporan.html', context)


@login_required(login_url='login')
@admin_required
@require_http_methods(["POST"])
def update_suggestion(request, suggestion_id):
    """Update suggestion status"""
    suggestion = get_object_or_404(Suggestion, id=suggestion_id)
    status = request.POST.get('status', '')
    catatan = request.POST.get('catatan_admin', '').strip()
    
    if status and status in [choice[0] for choice in Suggestion.STATUS_CHOICES]:
        suggestion.status = status
    
    if catatan:
        suggestion.catatan_admin = catatan
    
    suggestion.save()
    
    return redirect('admin_suggestions')


@login_required(login_url='login')
@admin_required
def admin_laporan_rating(request):
    """Laporan detail rating dan ulasan produk"""
    from django.db.models import F, Value, FloatField
    from django.db.models.functions import Round, Coalesce
    
    # Filter berdasarkan status visible (approved)
    status_filter = request.GET.get('status', 'all')  # all, approved, pending
    sort_by = request.GET.get('sort', '-avg_rating')  # -avg_rating, total_reviews, product_name
    
    # Dapatkan semua produk dengan rating
    products = Product.objects.annotate(
        avg_rating=Coalesce(Round(Avg('reviews__rating'), 1, output_field=FloatField()), 0.0),
        total_reviews=Count('reviews', distinct=True),
        approved_reviews=Count('reviews', distinct=True, filter=Q(reviews__is_visible=True)),
        pending_reviews=Count('reviews', distinct=True, filter=Q(reviews__is_visible=False))
    ).filter(total_reviews__gt=0)
    
    # Filter status
    if status_filter == 'approved':
        products = products.filter(approved_reviews__gt=0)
    elif status_filter == 'pending':
        products = products.filter(pending_reviews__gt=0)
    
    # Sorting
    products = products.order_by(sort_by)
    
    # Get detailed reviews
    detailed_reviews = Review.objects.select_related('user', 'product').order_by('-created_at')
    
    # Filter berdasarkan produk jika ada query
    product_filter = request.GET.get('product_id')
    if product_filter:
        detailed_reviews = detailed_reviews.filter(product_id=product_filter)
        products = products.filter(id=product_filter)
    
    # Overall statistics
    total_reviews = Review.objects.count()
    approved_reviews = Review.objects.filter(is_visible=True).count()
    pending_reviews = Review.objects.filter(is_visible=False).count()
    avg_rating_overall = Review.objects.aggregate(avg=Avg('rating'))['avg'] or 0
    
    # Rating distribution
    rating_distribution = Review.objects.values('rating').annotate(
        count=Count('rating')
    ).order_by('rating')
    rating_dist_dict = {1: 0, 2: 0, 3: 0, 4: 0, 5: 0}
    for item in rating_distribution:
        rating_dist_dict[item['rating']] = item['count']
    
    context = {
        'products': products,
        'detailed_reviews': detailed_reviews[:20],  # Limit untuk performa
        'total_reviews': total_reviews,
        'approved_reviews': approved_reviews,
        'pending_reviews': pending_reviews,
        'avg_rating_overall': round(avg_rating_overall, 1),
        'rating_distribution': rating_dist_dict,
        'status_filter': status_filter,
        'sort_by': sort_by,
        'product_filter': product_filter,
    }
    return render(request, 'admin/laporan_rating.html', context)

