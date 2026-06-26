from django.urls import path
from . import views

urlpatterns = [
    path('profil/alamat/', views.kelola_alamat, name='kelola_alamat'),
    path('profil/alamat/<int:id>/hapus/', views.hapus_alamat, name='hapus_alamat'),
    path('profil/alamat/<int:id>/default/', views.set_default_alamat, name='set_default_alamat'),
]
