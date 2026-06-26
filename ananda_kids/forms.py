import re

from django import forms
from django.contrib.auth import authenticate
from django.core.exceptions import ValidationError
from users.models import User


def validate_strong_password(value):
    errors = []
    if len(value) < 8:
        errors.append('Password minimal 8 karakter.')
    if not re.search(r'[A-Z]', value):
        errors.append('Password harus mengandung minimal 1 huruf besar.')
    if not re.search(r'[a-z]', value):
        errors.append('Password harus mengandung minimal 1 huruf kecil.')
    if not re.search(r'\d', value):
        errors.append('Password harus mengandung minimal 1 angka.')
    if not re.search(r'[!@#$%^&*(),.?":{}|<>_\-+=\[\]\\;\'`~/]', value):
        errors.append('Password harus mengandung minimal 1 simbol (!@#$%^&* dll).')
    if errors:
        raise ValidationError(errors)


class EmailAuthenticationForm(forms.Form):
    """Form login dengan email dan password."""
    
    email = forms.EmailField(
        label='Email',
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'Masukkan email Anda'
        })
    )
    password = forms.CharField(
        label='Password',
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Masukkan password'
        })
    )
    
    def clean(self):
        email = self.cleaned_data.get('email')
        password = self.cleaned_data.get('password')
        
        if email and password:
            # Cari user berdasarkan email
            try:
                user = User.objects.get(email=email)
            except User.DoesNotExist:
                raise ValidationError('Email atau password salah.')
            
            # Validasi password
            if not user.check_password(password):
                raise ValidationError('Email atau password salah.')
            
            if not user.is_active:
                self.inactive_user = user
                raise ValidationError('Akun Anda belum aktif. Silakan cek email verifikasi atau hubungi admin.')
            
            self.user = user
        
        return self.cleaned_data
    
    def get_user(self):
        return getattr(self, 'user', None)


class RegistrationForm(forms.ModelForm):
    """Form pendaftaran dengan email, nama lengkap, nomor HP, dan password."""
    
    password1 = forms.CharField(
        label='Password',
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Minimal 8 karakter'
        }),
        validators=[validate_strong_password],
    )
    password2 = forms.CharField(
        label='Konfirmasi Password',
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Ulangi password'
        })
    )
    
    class Meta:
        model = User
        fields = ('email', 'full_name', 'phone_number')
        widgets = {
            'email': forms.EmailInput(attrs={
                'class': 'form-control',
                'placeholder': 'email@example.com'
            }),
            'full_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Nama lengkap'
            }),
            'phone_number': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': '08xxxxxxxxx'
            }),
        }
    
    def clean_email(self):
        email = self.cleaned_data.get('email')
        if User.objects.filter(email__iexact=email).exists():
            raise ValidationError('Email sudah terdaftar. Silakan gunakan yang lain.')
        return email
    
    def clean_phone_number(self):
        phone = self.cleaned_data.get('phone_number')
        if phone and not phone.startswith('08'):
            raise ValidationError('Nomor HP harus dimulai dengan 08')
        if phone and len(phone) < 10:
            raise ValidationError('Nomor HP minimal 10 digit')
        return phone
    
    def clean(self):
        cleaned_data = super().clean()
        password1 = cleaned_data.get('password1')
        password2 = cleaned_data.get('password2')
        
        if password1 and password2 and password1 != password2:
            raise ValidationError('Password dan konfirmasi password harus sama.')
        
        return cleaned_data
    
    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data['password1'])
        if commit:
            user.save()
        return user
