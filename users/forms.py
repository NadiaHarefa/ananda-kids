from django import forms
from django.contrib.auth import get_user_model

User = get_user_model()


class EditProfileForm(forms.ModelForm):
    """Form untuk edit profil user."""
    
    class Meta:
        model = User
        fields = ['full_name', 'phone_number', 'gender', 'date_of_birth']
        widgets = {
            'full_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Masukkan nama lengkap',
            }),
            'phone_number': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': '08xxxxxxxxx',
                'type': 'tel',
            }),
            'gender': forms.Select(attrs={
                'class': 'form-select',
            }),
            'date_of_birth': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date',
            }),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['full_name'].required = True
        self.fields['full_name'].label = 'Nama Lengkap'
        self.fields['phone_number'].label = 'No. HP'
        self.fields['gender'].label = 'Jenis Kelamin'
        self.fields['date_of_birth'].label = 'Tanggal Lahir'
        
        # Set empty label untuk gender
        self.fields['gender'].empty_label = '-- Pilih Jenis Kelamin --'
    
    def clean_phone_number(self):
        phone_number = self.cleaned_data.get('phone_number')
        if phone_number and not phone_number.replace('+', '').replace('-', '').isdigit():
            raise forms.ValidationError('No. HP hanya boleh berisi angka, +, dan -.')
        return phone_number
