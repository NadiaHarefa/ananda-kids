from django.conf import settings
from django.db import models
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin


class CustomUserManager(BaseUserManager):
    """Custom user manager untuk login dengan email."""
    
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError('Email harus diisi')
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user
    
    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        return self.create_user(email, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    """Custom user model dengan email sebagai USERNAME_FIELD."""

    GENDER_CHOICES = [
        ('male', 'Laki-laki'),
        ('female', 'Perempuan'),
        ('other', 'Lainnya'),
    ]
    
    email = models.EmailField(unique=True)
    full_name = models.CharField(max_length=255, blank=True)
    phone_number = models.CharField(max_length=20, blank=True, help_text='Format: 08xxxxxxxxx')
    gender = models.CharField(max_length=10, choices=GENDER_CHOICES, blank=True)
    date_of_birth = models.DateField(null=True, blank=True)
    
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    is_seller = models.BooleanField(default=False)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    objects = CustomUserManager()
    
    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = []
    
    class Meta:
        db_table = 'auth_user'
        verbose_name = 'User'
        verbose_name_plural = 'Users'
    
    def __str__(self):
        return self.email
    
    def get_full_name(self):
        return self.full_name or self.email

class AlamatPengiriman(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='alamat_pengiriman'
    )
    label_alamat = models.CharField(
        max_length=50,
        default='Rumah',
        help_text='Contoh: Rumah, Kantor, Kos'
    )
    nama_penerima = models.CharField(max_length=150)
    no_telepon = models.CharField(max_length=20)
    detail_alamat = models.TextField(
        help_text='Nama jalan, nomor rumah, RT/RW, kelurahan'
    )
    kota_kabupaten = models.CharField(max_length=100)
    provinsi = models.CharField(max_length=100, default='Jawa Tengah')
    kode_pos = models.CharField(max_length=10, blank=True)
    is_default = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'users_alamat_pengiriman'
        verbose_name = 'Alamat Pengiriman'
        verbose_name_plural = 'Alamat Pengiriman'
        ordering = ['-is_default', '-created_at']

    def __str__(self):
        return f"{self.label_alamat} - {self.nama_penerima} ({self.user.email})"

    def save(self, *args, **kwargs):
        if self.is_default:
            AlamatPengiriman.objects.filter(
                user=self.user,
                is_default=True
            ).exclude(pk=self.pk).update(is_default=False)
        super().save(*args, **kwargs)