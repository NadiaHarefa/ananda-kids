from django.urls import path
from . import views

urlpatterns = [
    path('checkout/', views.checkout_payment, name='checkout_payment'),
    path('process/', views.process_payment, name='process_payment'),
    path('instruction/<uuid:payment_id>/', views.payment_instruction, name='payment_instruction'),
    path('success/<uuid:payment_id>/', views.payment_success, name='payment_success'),
    path('history/', views.payment_history, name='payment_history'),
    path('detail/<uuid:payment_id>/', views.payment_detail, name='payment_detail'),
    path('notification/webhook/', views.payment_notification, name='payment_notification'),
    # Dev only
    path('dev/simulate-success/<uuid:payment_id>/', views.simulate_payment_success, name='simulate_payment_success'),
]