from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.tokens import default_token_generator
from django.core.cache import cache
from django.core.mail import send_mail
from django.core.paginator import Paginator
from django.http import Http404, HttpResponseRedirect
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils.encoding import force_bytes, force_str
from django.utils.http import url_has_allowed_host_and_scheme, urlsafe_base64_encode, urlsafe_base64_decode
from django.views.decorators.csrf import csrf_protect
from django.middleware.csrf import get_token
from django.utils import timezone
from django.conf import settings

from .forms import EmailAuthenticationForm, RegistrationForm
from orders.models import Order, StatusPerjalananBarang
from products.models import Product
from users.models import User
from orders.models import Notification

PRODUCT_CATALOG = [
    {
        'id': 1,
        'name': 'Dress Floral Cantik Anak',
        'category': 'kaos',
        'tipe_produk': 'ready_stock',
        'harga_eceran': 65000,
        'harga_grosir': 55000,
        'price': 65000,
        'old_price': 89000,
        'rating': 4.8,
        'sold': 540,
        'image': '/media/dress.jpeg',
        'sizes': ['2T', '3T', '4T', '5T'],
        'color': 'Merah Mawar',
        'rentang_usia': '2-3 tahun',
        'description': 'Dress Floral Cantik Anak ini hadir dengan desain ceria dan bahan katun premium yang lembut di kulit.',
    },
    {
        'id': 2,
        'name': 'Kaos Polos Premium Kids',
        'category': 'kaos',
        'tipe_produk': 'pre_order',
        'harga_eceran': 48000,
        'harga_grosir': 40000,
        'price': 48000,
        'old_price': 68000,
        'rating': 4.6,
        'sold': 300,
        'image': '',
        'sizes': ['2T', '3T', '4T', '5T'],
        'color': 'Putih',
        'rentang_usia': '2-4 tahun',
        'description': 'Kaos premium nyaman untuk anak aktif, cocok dipadupadankan dengan celana atau rok favorit.',
    },
    {
        'id': 3,
        'name': 'Celana Training Comfy',
        'category': 'celana',
        'tipe_produk': 'ready_stock',
        'harga_eceran': 72000,
        'harga_grosir': 60000,
        'price': 72000,
        'old_price': 95000,
        'rating': 4.7,
        'sold': 410,
        'image': '',
        'sizes': ['4T', '5T', '6', '7', '8'],
        'color': 'Navy',
        'rentang_usia': '4-8 tahun',
        'description': 'Celana training super nyaman dengan bahan stretch lembut, sempurna untuk bermain dan aktivitas sehari-hari.',
    },
    {
        'id': 4,
        'name': 'Jaket Hoodie Anak Unisex',
        'category': 'stelan',
        'tipe_produk': 'pre_order',
        'harga_eceran': 120000,
        'harga_grosir': 100000,
        'price': 120000,
        'old_price': 150000,
        'rating': 4.9,
        'sold': 220,
        'image': '',
        'sizes': ['4T', '5T', '6', '7', '8', '10'],
        'color': 'Abu',
        'rentang_usia': '4-10 tahun',
        'description': 'Jaket hoodie hangat dengan desain unisex, cocok untuk sekolah dan kegiatan luar ruangan.',
    },
    {
        'id': 5,
        'name': 'Set Piyama Karakter',
        'category': 'stelan',
        'tipe_produk': 'ready_stock',
        'harga_eceran': 56000,
        'harga_grosir': 48000,
        'price': 56000,
        'old_price': 74000,
        'rating': 4.5,
        'sold': 180,
        'image': '',
        'sizes': ['0-3M', '3-6M', '6-12M'],
        'color': 'Kuning',
        'rentang_usia': '0-1 tahun',
        'description': 'Set piyama karakter lembut dan adem, membuat tidur si kecil semakin nyaman.',
    },
]

CATEGORIES = [
    {'name': 'Bayi', 'slug': 'bayi', 'age': '0 – 2 tahun', 'emoji': '👶', 'color': 'linear-gradient(135deg,#84fab0,#08aeea)'},
    {'name': 'Balita', 'slug': 'balita', 'age': '2 – 5 tahun', 'emoji': '🧒', 'color': 'linear-gradient(135deg,#fccb90,#d57eeb)'},
    {'name': 'Anak', 'slug': 'anak', 'age': '5 – 12 tahun', 'emoji': '🧑', 'color': 'linear-gradient(135deg,#a1c4fd,#c2e9fb)'},
    {'name': 'Seragam', 'slug': 'seragam', 'age': 'Sekolah & Les', 'emoji': '🏫', 'color': 'linear-gradient(135deg,#fddb92,#d1fdff)'},
]

TESTIMONIALS = [
    {
        'name': 'Rizki Dewi',
        'badge': 'RD',
        'rating': 5,
        'text': 'Pakaiannya bagus banget! Bahan lembut dan jahitan rapi. Anakku langsung mau dipakai terus.',
        'meta': 'Purwokerto · 2 anak',
    },
    {
        'name': 'Siti Aminah',
        'badge': 'SA',
        'rating': 5,
        'text': 'Harganya terjangkau tapi kualitasnya premium. Selalu puas setiap belanja di sini.',
        'meta': 'Purbalingga · 1 anak',
    },
    {
        'name': 'Hendra Wijaya',
        'badge': 'HW',
        'rating': 5,
        'text': 'Pertama kali beli agak ragu, tapi ternyata memuaskan. Pasti balik lagi beli lebih banyak!',
        'meta': 'Banjarnegara · 3 anak',
    },
]


LOCK_TIMEOUT_SECONDS = 15 * 60


def _ensure_session_key(request):
    session_key = request.session.session_key
    if not session_key:
        request.session.save()
        session_key = request.session.session_key
    return session_key


def _stock_lock_entry_key(product_id, session_key):
    return f'stock_lock:{product_id}:{session_key}'


def _stock_lock_index_key(product_id):
    return f'stock_lock_index:{product_id}'


def _stock_lock_session_key(session_key):
    return f'stock_lock_session:{session_key}'


def _stock_lock_order_key(order_id):
    return f'stock_lock_order:{order_id}'


def _get_reserved_sessions(product_id):
    index_key = _stock_lock_index_key(product_id)
    session_ids = cache.get(index_key, []) or []
    active_sessions = []
    reserved = {}
    for session_id in session_ids:
        entry_key = _stock_lock_entry_key(product_id, session_id)
        qty = cache.get(entry_key)
        if qty is not None:
            active_sessions.append(session_id)
            reserved[session_id] = int(qty)
    if active_sessions != session_ids:
        cache.set(index_key, active_sessions, LOCK_TIMEOUT_SECONDS)
    return reserved


def get_reserved_stock(product, exclude_session=None):
    reserved = _get_reserved_sessions(product.id)
    total = sum(value for key, value in reserved.items() if key != exclude_session)
    return max(0, total)


def get_available_stock(product, request=None):
    session_key = None
    if request is not None:
        session_key = _ensure_session_key(request)
    reserved_others = get_reserved_stock(product, exclude_session=session_key)
    return max(0, product.stock - reserved_others)


def _update_product_index(product_id, session_key):
    index_key = _stock_lock_index_key(product_id)
    session_ids = cache.get(index_key, []) or []
    if session_key not in session_ids:
        session_ids.append(session_key)
    cache.set(index_key, session_ids, LOCK_TIMEOUT_SECONDS)


def _update_session_reservations(session_key, product_ids):
    session_key_cache = _stock_lock_session_key(session_key)
    cache.set(session_key_cache, list(set(product_ids)), LOCK_TIMEOUT_SECONDS)


def reserve_cart_stock(request):
    session_key = _ensure_session_key(request)
    cart_items = get_cart_items(request)
    if not cart_items:
        return True

    errors = []
    for item in cart_items:
        product = item['product']
        qty = item['qty']
        available_stock = get_available_stock(product, request)
        if available_stock <= 0:
            errors.append(f"Produk {product.name} sudah tidak tersedia.")
        elif qty > available_stock:
            errors.append(f"Stok {product.name} hanya tersedia {available_stock} pcs.")

    if errors:
        for error in errors:
            messages.error(request, error)
        return False

    reserved_product_ids = []
    for item in cart_items:
        product = item['product']
        qty = item['qty']
        entry_key = _stock_lock_entry_key(product.id, session_key)
        cache.set(entry_key, qty, LOCK_TIMEOUT_SECONDS)
        _update_product_index(product.id, session_key)
        reserved_product_ids.append(product.id)

    _update_session_reservations(session_key, reserved_product_ids)
    return True


def clear_stock_reservations_by_session(session_key):
    if not session_key:
        return
    session_key_cache = _stock_lock_session_key(session_key)
    product_ids = cache.get(session_key_cache, []) or []
    for product_id in product_ids:
        entry_key = _stock_lock_entry_key(product_id, session_key)
        cache.delete(entry_key)
        index_key = _stock_lock_index_key(product_id)
        session_ids = cache.get(index_key, []) or []
        if session_key in session_ids:
            session_ids.remove(session_key)
            if session_ids:
                cache.set(index_key, session_ids, LOCK_TIMEOUT_SECONDS)
            else:
                cache.delete(index_key)
    cache.delete(session_key_cache)


def mark_stock_reservation_for_order(order, request):
    session_key = _ensure_session_key(request)
    order_key = _stock_lock_order_key(order.id)
    cache.set(order_key, session_key, LOCK_TIMEOUT_SECONDS)


def clear_stock_reservations_by_order(order):
    order_key = _stock_lock_order_key(order.id)
    session_key = cache.get(order_key)
    if session_key:
        clear_stock_reservations_by_session(session_key)
    cache.delete(order_key)


def get_cart_count(request):
    return sum(item.get('qty', 0) for item in request.session.get('cart', {}).values())


def get_cart_items(request):
    cart = request.session.get('cart', {})
    items = []
    for product_id, entry in cart.items():
        try:
            product = Product.objects.get(pk=product_id, is_active=True)
        except (Product.DoesNotExist, TypeError, ValueError):
            continue

        size = entry.get('size', '')
        if not size and isinstance(product.sizes, list) and product.sizes:
            size = product.sizes[0]

        items.append({
            'product': product,
            'qty': int(entry.get('qty', 1) or 1),
            'size': size,
        })
    return items


def product_by_id(product_id):
    return next((product for product in PRODUCT_CATALOG if str(product['id']) == str(product_id)), None)


def get_cart_summary(cart_items):
    subtotal = sum(item['product'].harga_eceran * item['qty'] for item in cart_items)
    discount = 0
    total = subtotal - discount
    return {
        'subtotal': subtotal,
        'discount': discount,
        'total': total,
    }


def build_context(request):
    context = {
        'cart_count': get_cart_count(request),
        'categories': CATEGORIES,
    }
    
    # Note: notifications and unread_notifications are now provided globally
    # via the notification_context context processor in settings.py
    # This function is kept for backward compatibility with other context data
    
    return context


def home(request):
    featured_products = Product.objects.filter(is_active=True).order_by('-id')[:4]
    context = build_context(request)
    context.update({
        'featured_products': featured_products,
        'testimonials': TESTIMONIALS,
    })
    return render(request, 'pages/home.html', context)


def products(request, promo=None):
    queryset = Product.objects.filter(is_active=True)
    query = request.GET.get('q', '').strip()
    category = request.GET.get('category', '').strip()
    category_map = {
        'bayi': 'kaos',
        'balita': 'stelan',
        'anak': 'celana',
        'seragam': 'celdam',
    }
    sort = request.GET.get('sort', '')
    price_max = request.GET.get('price_max')
    min_rating = request.GET.get('min_rating')
    sizes = request.GET.getlist('size')
    promo = request.GET.get('promo') or promo
    promo_active = str(promo) == '1'

    if query:
        queryset = queryset.filter(name__icontains=query)
    if category:
        mapped_category = category_map.get(category, category)
        queryset = queryset.filter(category__iexact=mapped_category)
    if promo_active:
        queryset = queryset.filter(is_promo=True)
    if price_max and price_max.isdigit():
        max_price = int(price_max)
        queryset = queryset.filter(harga_eceran__lte=max_price)
    if min_rating and min_rating.isdigit():
        min_rating_value = int(min_rating)
        queryset = queryset.filter(rating__gte=min_rating_value)
    for size in sizes:
        queryset = queryset.filter(sizes__contains=[size])

    if sort == 'price_asc':
        queryset = queryset.order_by('harga_eceran')
    elif sort == 'price_desc':
        queryset = queryset.order_by('-harga_eceran')
    elif sort == 'popular':
        queryset = queryset.order_by('-sold')
    elif sort == 'rating':
        queryset = queryset.order_by('-rating')
    else:
        queryset = queryset.order_by('-updated_at')

    paginator = Paginator(queryset, 12)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    base_params = request.GET.copy()
    base_params.pop('page', None)
    querystring = base_params.urlencode()

    if paginator.num_pages <= 7:
        page_numbers = list(range(1, paginator.num_pages + 1))
    elif page_obj.number <= 4:
        page_numbers = [1, 2, 3, 4, 5, 'ellipsis', paginator.num_pages]
    elif page_obj.number >= paginator.num_pages - 3:
        page_numbers = [1, 'ellipsis', paginator.num_pages - 4, paginator.num_pages - 3, paginator.num_pages - 2, paginator.num_pages - 1, paginator.num_pages]
    else:
        page_numbers = [1, 'ellipsis', page_obj.number - 1, page_obj.number, page_obj.number + 1, 'ellipsis', paginator.num_pages]

    context = build_context(request)
    context.update({
        'products': page_obj.object_list,
        'page_obj': page_obj,
        'query': query,
        'selected_category': category,
        'selected_sizes': sizes,
        'promo_active': promo_active,
        'querystring': querystring,
        'page_numbers': page_numbers,
    })
    return render(request, 'pages/product.html', context)


def promo_products(request):
    return products(request, promo='1')


@csrf_protect
def product_detail(request, pk):
    product = get_object_or_404(Product, pk=pk, is_active=True)

    variants, default_variant = product.get_variant_data()
    available_stock = get_available_stock(product, request)

    gallery_images = []
    if product.image:
        gallery_images.append(product.image.url)
    for img in product.images.all():
        if img.image and img.image.url not in gallery_images:
            gallery_images.append(img.image.url)
    while len(gallery_images) < 3:
        gallery_images.append(gallery_images[0] if gallery_images else '')

    if request.method == 'POST':
        if not request.user.is_authenticated:
            messages.info(request, 'Silakan masuk untuk berbelanja.')
            login_url = reverse('login')
            next_url = reverse('product_detail', kwargs={'pk': pk})
            return redirect(f'{login_url}?next={next_url}')

        # Handle review submission
        if request.POST.get('submit_review'):
            from feedback.forms import ReviewForm
            from feedback.models import Review

            if request.user.is_seller or request.user.is_staff:
                messages.error(request, 'Hanya pembeli yang dapat memberikan rating dan ulasan.')
                return HttpResponseRedirect(reverse('product_detail', kwargs={'pk': pk}))

            form = ReviewForm(request.POST)
            if form.is_valid():
                if Review.objects.filter(user=request.user, product=product).exists():
                    messages.warning(request, 'Anda sudah memberikan ulasan untuk produk ini.')
                else:
                    review = form.save(commit=False)
                    review.user = request.user
                    review.product = product
                    review.is_visible = False
                    review.save()
                    from feedback.models import ReviewReminder
                    ReviewReminder.objects.filter(order__isnull=False, user=request.user, product=product).update(is_sent=True)
                    messages.success(request, 'Terima kasih! Ulasan Anda telah dikirim dan menunggu persetujuan admin.')
            else:
                messages.error(request, 'Rating dan komentar harus diisi dengan benar.')
            return HttpResponseRedirect(reverse('product_detail', kwargs={'pk': pk}))
        
        # Handle add-to-cart / buy-now
        if not request.POST.get('add_to_cart') and not request.POST.get('buy_now'):
            return HttpResponseRedirect(
                reverse('product_detail', kwargs={'pk': pk})
            )

        try:
            qty = max(1, int(request.POST.get('qty', 1)))
        except (TypeError, ValueError):
            qty = 1

        # cek stok
        if available_stock <= 0:
            messages.error(request, "Maaf, produk ini sedang habis.")
            return HttpResponseRedirect(
                reverse('product_detail', kwargs={'pk': pk})
            )

        if qty > available_stock:
            messages.error(
                request,
                f"Stok hanya tersedia {available_stock} pcs."
            )
            return HttpResponseRedirect(
                reverse('product_detail', kwargs={'pk': pk})
            )

        cart = request.session.setdefault('cart', {})

        default_size = (
            product.sizes[0]
            if isinstance(product.sizes, list) and product.sizes
            else ''
        )

        selected_size = request.POST.get('size', default_size)

        item = cart.get(
            str(product.id),
            {
                'qty': 0,
                'size': selected_size,
            }
        )

        current_qty = item.get('qty', 0)
        total_qty = current_qty + qty

        if total_qty > available_stock:
            messages.error(
                request,
                f"Jumlah di keranjang tidak boleh melebihi stok ({available_stock})."
            )
            return HttpResponseRedirect(
                reverse('product_detail', kwargs={'pk': pk})
            )

        item['qty'] = total_qty
        item['size'] = selected_size or default_size

        cart[str(product.id)] = item

        request.session['cart'] = cart
        request.session.modified = True

        messages.success(
            request,
            f"{product.name} berhasil ditambahkan ke keranjang."
        )

        if request.POST.get('buy_now'):
            return redirect('checkout_payment')

        return HttpResponseRedirect(
            reverse('product_detail', kwargs={'pk': pk})
        )
    # ensure CSRF cookie is available when rendering the page with POST form
    get_token(request)

    already_reviewed = False
    if request.user.is_authenticated:
        from feedback.models import Review
        already_reviewed = Review.objects.filter(
            user=request.user,
            product=product
        ).exists()

    can_review = (
        request.user.is_authenticated
        and not already_reviewed
        and not request.user.is_seller
        and not request.user.is_staff
    )

    from feedback.forms import ReviewForm
    from feedback.models import Review

    reviews = Review.objects.filter(product=product, is_visible=True).order_by('-created_at')

    context = build_context(request)
    context.update({
        'product': product,
        'variants': variants,
        'default_variant': default_variant,
        'reviews': reviews,
        'review_form': ReviewForm(),
        'available_stock': available_stock,
        'gallery_images': gallery_images,
        'is_out_of_stock': available_stock <= 0,
        'size_specs': {
            'ukuran': product.ukuran or 'N/A',
            'umur': product.rentang_usia or 'N/A',
            'lingkar_dada': getattr(product, 'lingkar_dada', 'N/A') or 'N/A',
            'panjang_badan': getattr(product, 'panjang_badan', 'N/A') or 'N/A',
        },
        'estimated_delivery': '2-4 hari kerja',
        'can_review': can_review,
        'already_reviewed': already_reviewed,
    })
    return render(request, 'pages/product_detail.html', context)


@login_required(login_url='login')
def update_cart_qty(request):
    """Update cart item quantity via POST request"""
    if request.method != 'POST':
        return redirect('cart')
    
    product_id = request.POST.get('product_id')
    action = request.POST.get('action')  # 'add', 'remove', or 'set'
    qty = request.POST.get('qty', 1)
    
    if not product_id:
        return redirect('cart')
    
    cart = request.session.get('cart', {})
    product_id_str = str(product_id)
    
    if product_id_str not in cart:
        return redirect('cart')
    
    current_qty = cart[product_id_str].get('qty', 1)
    
    if action == 'add':
        cart[product_id_str]['qty'] = current_qty + 1
    elif action == 'remove':
        if current_qty > 1:
            cart[product_id_str]['qty'] = current_qty - 1
        else:
            del cart[product_id_str]
    elif action == 'set':
        try:
            new_qty = int(qty)
            if new_qty > 0:
                cart[product_id_str]['qty'] = new_qty
            else:
                del cart[product_id_str]
        except (ValueError, TypeError):
            pass
    
    request.session['cart'] = cart
    return redirect('cart')


@login_required(login_url='login')
def cart(request):
    remove_id = request.GET.get('remove')
    if remove_id:
        cart = request.session.get('cart', {})
        if remove_id in cart:
            del cart[remove_id]
            request.session['cart'] = cart
            messages.success(request, 'Produk berhasil dihapus dari keranjang.')
        return redirect('cart')

    cart_items = get_cart_items(request)
    context = build_context(request)
    context.update({'cart_items': cart_items})
    context.update(get_cart_summary(cart_items))
    return render(request, 'pages/cart.html', context)


def get_safe_next_url(request, default_name='home'):
    next_url = request.POST.get('next') or request.GET.get('next') or ''
    if next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
        return next_url
    if default_name:
        return reverse(default_name)
    return None


def send_activation_email(request, user):
    uid = urlsafe_base64_encode(force_bytes(user.pk))
    token = default_token_generator.make_token(user)
    context = {
        'user': user,
        'domain': request.get_host(),
        'protocol': 'https' if request.is_secure() else 'http',
        'uid': uid,
        'token': token,
    }
    subject = render_to_string('registration/account_activation_subject.txt', context).strip()
    message = render_to_string('registration/account_activation_email.html', context)
    send_mail(subject, message, settings.DEFAULT_FROM_EMAIL, [user.email], fail_silently=False)


def get_post_login_redirect(user):
    # 1. Cek Seller terlebih dahulu (Meskipun dia is_staff, tetap lempar ke seller dashboard)
    if getattr(user, 'is_seller', False):
        return reverse('seller_dashboard')
        
    # 2. Baru cek Admin/Staff biasa
    if user.is_staff:
        return reverse('admin_dashboard')
        
    # 3. Lempar ke homepage kalau dia pembeli biasa
    return reverse('home')


@csrf_protect
def login_view(request):
    if request.user.is_authenticated:
        return redirect(get_safe_next_url(request, 'home'))

    next_url = request.GET.get('next', '') or request.POST.get('next', '')
    form = EmailAuthenticationForm(data=request.POST or None)
    pending_activation = False
    if request.method == 'POST' and form.is_valid():
        user = form.get_user()
        login(request, user, backend='django.contrib.auth.backends.ModelBackend')
        messages.success(request, 'Berhasil masuk. Selamat berbelanja!')

        next_url = get_safe_next_url(request, default_name=None)
        if next_url:
            return redirect(next_url)

        return redirect(get_post_login_redirect(user))
    elif request.method == 'POST':
        pending_activation = getattr(form, 'inactive_user', False)

    # ensure CSRF cookie is set before rendering the form
    get_token(request)
    context = build_context(request)
    context.update({'form': form, 'next': next_url, 'pending_activation': pending_activation})
    return render(request, 'pages/login.html', context)


@csrf_protect
def register_view(request):
    next_url = request.GET.get('next', '') or request.POST.get('next', '')
    if request.method == 'POST':
        form = RegistrationForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.is_active = False
            user.save()
            send_activation_email(request, user)
            messages.success(request, 'Pendaftaran berhasil. Silakan cek email untuk mengaktifkan akun Anda.')
            return redirect('login')
    else:
        form = RegistrationForm()

    # ensure CSRF cookie is set before rendering the registration form
    get_token(request)
    context = build_context(request)
    context.update({'form': form, 'next': next_url})
    return render(request, 'pages/register.html', context)


def activate_account(request, uidb64, token):
    try:
        uid = force_str(urlsafe_base64_decode(uidb64))
        user = User.objects.get(pk=uid)
    except (TypeError, ValueError, OverflowError, User.DoesNotExist):
        user = None

    if user is not None and default_token_generator.check_token(user, token):
        user.is_active = True
        user.save()
        messages.success(request, 'Akun Anda telah berhasil diaktifkan. Silakan masuk.')
        return redirect('login')

    return render(request, 'registration/activation_invalid.html')


def logout_view(request):
    logout(request)
    messages.success(request, 'Anda berhasil keluar.')
    return redirect('home')


@login_required
def dashboard(request):
    context = build_context(request)
    context.update({
        'orders_active_count': 0,
        'reviews_count': 0,
        'wishlist_count': 0,
        'last_orders': [],
    })
    return render(request, 'pages/dashboard.html', context)


@login_required(login_url='login')
def pesanan_saya(request):
    pesanan = Order.objects.filter(user=request.user).order_by('-created_at').prefetch_related('riwayat_status')

    context = build_context(request)
    context.update({'pesanan': pesanan, 'orders': pesanan})
    return render(request, 'pages/pesanan_saya.html', context)


@login_required(login_url='login')
def konfirmasi_pesanan(request, order_id):
    order = get_object_or_404(Order, id=order_id, user=request.user)
    
    context = build_context(request)
    context.update({
        'order': order,
        'payment_method': order.get_metode_bayar_display() if hasattr(order, 'get_metode_bayar_display') else order.metode_bayar,
        'whatsapp_number': '6285815846696',
        'whatsapp_message': f'Halo Ananda Kids, saya ingin konfirmasi pesanan {order.order_number}',
    })
    return render(request, 'pages/konfirmasi_pesanan.html', context)


@login_required(login_url='login')
def tracking_pesanan(request, order_id):
    order = get_object_or_404(Order, id=order_id, user=request.user)
    riwayat = order.riwayat_status.order_by('timestamp')

    semua_tahap = [
        'pesanan_diterima',
        'dikonfirmasi',
        'sedang_dikemas',
        'dikirim_ke_kurir',
        'dalam_perjalanan',
        'tiba_di_kota',
        'siap_diantar',
        'selesai',
    ]

    status_sudah = [r.status for r in riwayat]
    status_terakhir = riwayat.last()

    # Jika status terakhir adalah status akhir yang tidak ada dalam semua_tahap, tambahkan ke timeline
    status_akhir = ['gagal_kirim', 'dikembalikan', 'dibatalkan']
    if status_terakhir and status_terakhir.status in status_akhir:
        semua_tahap.append(status_terakhir.status)

    timeline = []
    status_labels = dict(StatusPerjalananBarang.STATUS_CHOICES)
    for tahap in semua_tahap:
        riwayat_tahap = riwayat.filter(status=tahap).order_by('-timestamp').first()
        timeline.append({
            'status': tahap,
            'label': status_labels.get(tahap, tahap),
            'sudah_dilalui': tahap in status_sudah,
            'aktif': status_terakhir and status_terakhir.status == tahap,
            'timestamp': riwayat_tahap.timestamp if riwayat_tahap else None,
            'keterangan': riwayat_tahap.keterangan if riwayat_tahap else '',
            'lokasi': riwayat_tahap.lokasi if riwayat_tahap else '',
        })

    context = build_context(request)
    context.update({
        'order': order,
        'timeline': timeline,
        'status_terakhir': status_terakhir,
        'riwayat': riwayat,
    })
    return render(request, 'pages/tracking_pesanan.html', context)


@login_required(login_url='login')
def order_detail(request, order_id):
    """Lihat detail pesanan untuk pembeli."""
    order = get_object_or_404(Order, id=order_id, user=request.user)
    
    # Calculate totals
    all_items = order.items.all().select_related('product')
    total_subtotal = sum(item.price * item.quantity for item in all_items)
    shipping_cost = 15000
    service_fee = 2000
    
    context = build_context(request)
    context.update({
        'order': order,
        'all_items': all_items,
        'total_subtotal': total_subtotal,
        'shipping_cost': shipping_cost,
        'service_fee': service_fee,
    })
    
    return render(request, 'pages/order_detail.html', context)


@login_required(login_url='login')
def read_notification(request, notification_id):
    """
    Mark notification as read and redirect to related page.
    - If notification has an order: redirect to order_detail
    - If notification has a URL: redirect to that URL
    - Otherwise: redirect to home
    """
    notification = get_object_or_404(Notification, id=notification_id, recipient=request.user)
    
    # Mark notification as read
    if not notification.is_read:
        notification.is_read = True
        notification.save(update_fields=['is_read'])
    
    # Determine redirect URL
    if notification.order:
        # Check if user is the order owner, admin, or seller
        is_order_owner = notification.order.user == request.user
        is_admin = request.user.is_staff
        is_seller = request.user.is_seller and notification.order.items.filter(product__owner=request.user).exists()
        
        if is_order_owner:
            return redirect('order_detail', order_id=notification.order.id)
        elif is_admin:
            return redirect('admin_order_detail', order_id=notification.order.id)
        elif is_seller:
            return redirect('seller_order_detail', order_id=notification.order.id)
    
    # Fallback to notification URL if available
    if notification.url:
        return redirect(notification.url)
    
    # Default to home
    return redirect('home')
