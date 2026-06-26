from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_protect
from django.middleware.csrf import get_token
from .models import ChatMessage, Review, ReviewPhoto, ReviewReminder, Survey
from .forms import ReviewForm, SurveyForm
from orders.models import Order

@csrf_protect
def chat_view(request):
    """Halaman chat customer service"""
    get_token(request)
    
    if request.method == 'POST':
        message_text = request.POST.get('message', '').strip()
        
        if message_text:
            if request.user.is_authenticated:
                ChatMessage.objects.create(
                    user=request.user,
                    message=message_text,
                    is_admin_reply=False
                )
            else:
                nama = request.POST.get('nama', '').strip()
                email = request.POST.get('email', '').strip()
                if nama and email:
                    ChatMessage.objects.create(
                        nama=nama,
                        email=email,
                        message=message_text,
                        is_admin_reply=False
                    )
        
        return redirect('chat')
    
    # Get chat history
    if request.user.is_authenticated:
        messages = ChatMessage.objects.filter(user=request.user)
    else:
        messages = ChatMessage.objects.all()[:20]  # Show recent messages for guests
    
    context = {
        'messages': messages,
        'csrf_token': get_token(request),
    }
    return render(request, 'pages/chat.html', context)


@login_required(login_url='login')
def beri_ulasan(request, order_id):
    order = get_object_or_404(Order, id=order_id, user=request.user)
    if order.status != 'completed':
        return redirect('dashboard')

    order_items = order.items.select_related('product').all()
    if not order_items.exists():
        return redirect('dashboard')

    default_product = order_items[0].product

    if request.method == 'POST':
        form = ReviewForm(request.POST)
        product_id = request.POST.get('product_id')
        if not product_id:
            messages.error(request, 'Produk tidak valid untuk pesanan ini.')
            return redirect('beri_ulasan', order_id=order_id)

        try:
            product_id = int(product_id)
        except (ValueError, TypeError):
            messages.error(request, 'Produk tidak valid untuk pesanan ini.')
            return redirect('beri_ulasan', order_id=order_id)

        if product_id not in [item.product.id for item in order_items]:
            messages.error(request, 'Produk tidak valid untuk pesanan ini.')
            return redirect('beri_ulasan', order_id=order_id)

        from products.models import Product
        product = get_object_or_404(Product, pk=product_id)

        if Review.objects.filter(user=request.user, product=product, order=order).exists():
            messages.error(request, 'Anda sudah memberikan ulasan untuk produk ini.')
            return redirect('dashboard')

        if form.is_valid():
            review = form.save(commit=False)
            review.user = request.user
            review.product = product
            review.order = order
            review.is_visible = False
            review.save()

            ReviewReminder.objects.filter(order=order, user=request.user, product=product).update(is_sent=True)

            for idx in range(1, 4):
                photo = request.FILES.get(f'photo_{idx}')
                if photo:
                    ReviewPhoto.objects.create(review=review, image=photo)

            messages.success(request, 'Terima kasih, ulasan Anda telah disimpan dan menunggu persetujuan admin.')
            return redirect('dashboard')
    else:
        form = ReviewForm()
        product = default_product

    context = {
        'order': order,
        'form': form,
        'order_items': order_items,
        'product': product,
    }
    return render(request, 'pages/beri_ulasan.html', context)


@login_required(login_url='login')
def isi_survei(request, order_id):
    order = get_object_or_404(Order, id=order_id, user=request.user)
    if hasattr(order, 'survey'):
        return redirect('dashboard')

    if request.method == 'POST':
        form = SurveyForm(request.POST)
        if form.is_valid():
            survey = form.save(commit=False)
            survey.order = order
            survey.save()
            messages.success(request, 'Terima kasih, survei Anda telah disimpan.')
            return redirect('dashboard')
    else:
        form = SurveyForm()

    context = {
        'order': order,
        'form': form,
    }
    return render(request, 'pages/isi_survei.html', context)


@login_required(login_url='login')
@require_http_methods(["POST"])
@csrf_protect
def send_chat_reply(request, chat_id):
    """Admin mengirim balasan chat"""
    if not request.user.is_staff:
        return redirect('home')
    
    chat = ChatMessage.objects.get(id=chat_id)
    reply_text = request.POST.get('reply', '').strip()
    
    if reply_text:
        ChatMessage.objects.create(
            user=request.user,
            message=reply_text,
            is_admin_reply=True
        )
    
    return redirect('dashboard')

