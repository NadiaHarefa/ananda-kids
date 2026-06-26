from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.utils.http import url_has_allowed_host_and_scheme
from django.urls import reverse
from django.contrib import messages
from django.db.models import Sum, Count, Q
from django.utils import timezone
from datetime import timedelta

from .models import Product, ProductImage
from .forms import ProductForm
from orders.models import Notification


def seller_required(user):
	return user.is_authenticated and user.is_seller


def get_product_form_field_groups(form):
	return [
		('Informasi Dasar', [
			('name', form['name']),
			('slug', form['slug']),
			('category', form['category']),
			('jenis_jual', form['jenis_jual']),
			('tipe_produk', form['tipe_produk']),
		]),
		('Harga & Stok', [
			('harga_eceran', form['harga_eceran']),
			('harga_grosir', form['harga_grosir']),
			('old_price', form['old_price']),
			('stock', form['stock']),
		]),
		('Detail Ukuran & Warna', [
			('color', form['color']),
			('sizes', form['sizes']),
			('rentang_usia', form['rentang_usia']),
			('lingkar_dada', form['lingkar_dada']),
			('panjang_badan', form['panjang_badan']),
			('panjang_celana', form['panjang_celana']),
		]),
		('Status & Promosi', [
			('status_ready', form['status_ready']),
			('is_promo', form['is_promo']),
			('is_active', form['is_active']),
		]),
		('Deskripsi & Media', [
			('description', form['description']),
			('promo_text', form['promo_text']),
			('variants', form['variants']),
			('image', form['image']),
		]),
	]


@login_required(login_url='login')
def seller_dashboard(request):
	"""Dashboard untuk seller dengan statistik penjualan."""
	if not seller_required(request.user):
		return redirect('home')
	
	# Ambil produk milik seller
	products = Product.objects.filter(owner=request.user)
	total_products = products.count()
	
	# Ambil orders yang berisi produk dari seller ini
	from orders.models import Order
	from payments.models import Payment
	
	seller_orders = Order.objects.filter(items__product__owner=request.user).distinct()
	total_orders = seller_orders.count()
	
	# Hitung earnings
	total_earnings = Payment.objects.filter(
		order__items__product__owner=request.user,
		status='completed'
	).aggregate(total=Sum('amount'))['total'] or 0
	
	# Recent orders (7 hari terakhir)
	seven_days_ago = timezone.now() - timedelta(days=7)
	recent_orders = Order.objects.filter(
		items__product__owner=request.user,
		created_at__gte=seven_days_ago
	).distinct().order_by('-created_at').select_related('user')[:5]
	
	# Reviews untuk produk seller
	from feedback.models import Review
	total_reviews = Review.objects.filter(product__owner=request.user).count()
	avg_rating = Review.objects.filter(product__owner=request.user).aggregate(
		avg=Sum('rating') / Count('id')
	)['avg'] or 0
	
	unread_notifications_count = Notification.objects.filter(recipient=request.user, is_read=False).count()
	notifications = Notification.objects.filter(recipient=request.user).order_by('-created_at')[:5]

	context = {
		'total_products': total_products,
		'total_orders': total_orders,
		'total_earnings': total_earnings,
		'total_reviews': total_reviews,
		'avg_rating': round(avg_rating, 1),
		'recent_orders': recent_orders,
		'unread_notifications_count': unread_notifications_count,
		'notifications': notifications,
	}

	return render(request, 'seller/dashboard.html', context)


@login_required(login_url='login')
def seller_products(request):
	if not seller_required(request.user):
		return redirect('home')

	products = Product.objects.filter(owner=request.user).order_by('-updated_at')
	return render(request, 'seller/products.html', {'products': products})


@login_required(login_url='login')
def seller_reviews(request):
	if not seller_required(request.user):
		return redirect('home')

	from feedback.models import Review

	reviews = Review.objects.filter(product__owner=request.user).select_related('user', 'product').order_by('-created_at')

	context = {
		'reviews': reviews,
	}

	return render(request, 'seller/reviews.html', context)


@login_required(login_url='login')
def seller_add_product(request):
	if not seller_required(request.user):
		return redirect('home')

	if request.method == 'POST':
		form = ProductForm(request.POST, request.FILES)
		if form.is_valid():
			prod = form.save(commit=False)
			prod.owner = request.user
			prod.save()
			for image in request.FILES.getlist('images'):
				ProductImage.objects.create(product=prod, image=image)
			messages.success(request, 'Produk berhasil ditambahkan.')
			return redirect('seller_products')
	else:
		form = ProductForm()

	return render(request, 'seller/product_form.html', {
		'form': form,
		'action': 'Tambah Produk',
		'field_groups': get_product_form_field_groups(form),
	})


@login_required(login_url='login')
def seller_edit_product(request, pk):
	if not (request.user.is_staff or seller_required(request.user)):
		return redirect('home')

	prod = get_object_or_404(Product, pk=pk)
	if prod.owner_id != request.user.pk and not request.user.is_staff:
		return redirect('home')

	if request.method == 'POST':
		form = ProductForm(request.POST, request.FILES, instance=prod)
		if form.is_valid():
			form.save()
			for image in request.FILES.getlist('images'):
				ProductImage.objects.create(product=prod, image=image)
			delete_ids = request.POST.getlist('delete_images')
			if delete_ids:
				prod.images.filter(pk__in=delete_ids).delete()
			messages.success(request, 'Produk berhasil diperbarui.')
			return redirect('seller_products')
	else:
		form = ProductForm(instance=prod)

	return render(request, 'seller/product_form.html', {
		'form': form,
		'action': 'Edit Produk',
		'product_images': prod.images.all(),
		'field_groups': get_product_form_field_groups(form),
	})


@login_required(login_url='login')
def seller_delete_product(request, pk):
	if not seller_required(request.user):
		return redirect('home')

	prod = get_object_or_404(Product, pk=pk)
	if prod.owner_id != request.user.pk and not request.user.is_staff:
		return redirect('home')

	if request.method == 'POST':
		prod.delete()
		messages.success(request, 'Produk berhasil dihapus.')
		return redirect('seller_products')

	return render(request, 'seller/confirm_delete.html', {'product': prod})


@login_required(login_url='login')
def seller_order_detail(request, order_id):
	"""Lihat detail pesanan untuk seller - hanya produk mereka."""
	if not seller_required(request.user):
		return redirect('home')
	
	from orders.models import Order, OrderItem
	
	order = get_object_or_404(Order, id=order_id)
	
	# Cek apakah seller memiliki produk di order ini
	seller_items = order.items.filter(product__owner=request.user)
	if not seller_items.exists():
		return redirect('seller_dashboard')
	
	# Hitung subtotal untuk seller items saja
	seller_subtotal = sum(item.price * item.quantity for item in seller_items)
	
	# Get all items info untuk context
	all_items = order.items.all().select_related('product')
	
	# Calculate totals for display
	total_subtotal = sum(item.price * item.quantity for item in all_items)
	shipping_cost = 15000
	service_fee = 2000
	
	context = {
		'order': order,
		'seller_items': seller_items,
		'all_items': all_items,
		'seller_subtotal': seller_subtotal,
		'total_subtotal': total_subtotal,
		'shipping_cost': shipping_cost,
		'service_fee': service_fee,
	}
	
	return render(request, 'seller/order_detail.html', context)


@login_required(login_url='login')
def seller_orders(request):
	"""Lihat semua pesanan untuk produk seller."""
	if not seller_required(request.user):
		return redirect('home')
	
	from orders.models import Order
	
	# Get all orders yang berisi produk dari seller
	orders = Order.objects.filter(
		items__product__owner=request.user
	).distinct().select_related('user').order_by('-created_at')
	
	# Filter by status jika ada
	status_filter = request.GET.get('status', '')
	if status_filter:
		orders = orders.filter(status=status_filter)
	
	context = {
		'orders': orders,
		'status_choices': Order.STATUS_CHOICES,
		'status_filter': status_filter,
	}
	
	return render(request, 'seller/orders.html', context)
