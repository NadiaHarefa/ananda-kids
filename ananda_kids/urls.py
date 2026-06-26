"""
URL configuration for ananda_kids project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.0/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

from . import views
from feedback import views as feedback_views
from feedback.views import chat_view
from admin_panel.views import (
    admin_dashboard, manage_products, manage_orders, update_order_status,
    manage_reviews, approve_review, manage_suggestions, update_suggestion,
    admin_voucher, admin_laporan, admin_laporan_rating, order_detail
)
from products import views as products_views
from users import views as users_views
from users.views import edit_profile

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', views.home, name='home'),
    path('accounts/', include('django.contrib.auth.urls')),
    path('oauth/', include('social_django.urls', namespace='social')),
    path('products/', views.products, name='products'),
    path('promo/', views.promo_products, name='promo'),
    path('products/<int:pk>/', views.product_detail, name='product_detail'),
    path('cart/', views.cart, name='cart'),
    path('cart/update-qty/', views.update_cart_qty, name='update_cart_qty'),
    path('payments/', include('payments.urls')),
    path('chat/', chat_view, name='chat'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('register/', views.register_view, name='register'),
    path('activate/<uidb64>/<token>/', views.activate_account, name='activate'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('ulasan/buat/<int:order_id>/', feedback_views.beri_ulasan, name='beri_ulasan'),
    path('survei/<int:order_id>/', feedback_views.isi_survei, name='isi_survei'),
    path('', include('users.urls')),
    path('orders/<int:order_id>/', views.order_detail, name='order_detail'),
    path('pesanan-saya/', views.pesanan_saya, name='pesanan_saya'),
    path('pesanan/<int:order_id>/konfirmasi/', views.konfirmasi_pesanan, name='konfirmasi_pesanan'),
    path('pesanan/<int:order_id>/tracking/', views.tracking_pesanan, name='tracking_pesanan'),
    path('edit-profile/', edit_profile, name='edit_profile'),
    path('notifications/<int:notification_id>/read/', views.read_notification, name='read_notification'),
    path('orders/notification/<int:notification_id>/', views.read_notification, name='legacy_read_notification'),

    
    # Admin Panel URLs
    path('admin-dashboard/', admin_dashboard, name='admin_dashboard'),
    path('admin-products/', manage_products, name='admin_products'),
    path('admin-orders/', manage_orders, name='admin_orders'),
    path('admin-orders/<int:order_id>/', order_detail, name='admin_order_detail'),
    path('admin-orders/<int:order_id>/update-status/', update_order_status, name='update_order_status'),
    path('admin-reviews/', manage_reviews, name='admin_reviews'),
    path('admin-reviews/<int:review_id>/approve/', approve_review, name='approve_review'),
    path('admin-suggestions/', manage_suggestions, name='admin_suggestions'),
    path('admin-suggestions/<int:suggestion_id>/update/', update_suggestion, name='update_suggestion'),
    path('admin-voucher/', admin_voucher, name='admin_voucher'),
    path('admin-laporan/', admin_laporan, name='admin_laporan'),
    path('admin-laporan/rating/', admin_laporan_rating, name='admin_laporan_rating'),
    # Seller routes
    path('seller/dashboard/', products_views.seller_dashboard, name='seller_dashboard'),
    path('seller/orders/', products_views.seller_orders, name='seller_orders'),
    path('seller/orders/<int:order_id>/', products_views.seller_order_detail, name='seller_order_detail'),
    path('seller/reviews/', products_views.seller_reviews, name='seller_reviews'),
    path('seller/products/', products_views.seller_products, name='seller_products'),
    path('seller/products/add/', products_views.seller_add_product, name='seller_add_product'),
    path('seller/products/<int:pk>/edit/', products_views.seller_edit_product, name='seller_edit_product'),
    path('seller/products/<int:pk>/delete/', products_views.seller_delete_product, name='seller_delete_product'),
]   

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
