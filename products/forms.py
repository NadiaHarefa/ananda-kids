from django import forms
from .models import Product


COLOR_CHOICES = [
    ('merah', 'Merah'),
    ('biru', 'Biru'),
    ('pink', 'Pink'),
    ('kuning', 'Kuning'),
    ('hijau', 'Hijau'),
    ('putih', 'Putih'),
    ('hitam', 'Hitam'),
]

SIZE_CHOICES = [
    ('1T', '1T'),
    ('2T', '2T'),
    ('3T', '3T'),
    ('4T', '4T'),
    ('5T', '5T'),
    ('Junior', 'Junior'),
    ('Teen', 'Teen'),
]


class ProductForm(forms.ModelForm):
    color = forms.MultipleChoiceField(
        choices=COLOR_CHOICES,
        required=False,
        widget=forms.CheckboxSelectMultiple(attrs={'class': 'form-check-input'}),
        help_text='Pilih warna produk yang tersedia.'
    )
    sizes = forms.MultipleChoiceField(
        choices=SIZE_CHOICES,
        required=False,
        widget=forms.CheckboxSelectMultiple(attrs={'class': 'form-check-input'}),
        help_text='Pilih ukuran produk yang tersedia.'
    )

    class Meta:
        model = Product
        fields = [
            'name', 'slug', 'category', 'jenis_jual', 'tipe_produk',
            'harga_eceran', 'harga_grosir', 'old_price', 'color', 'variants', 'sizes',
            'rentang_usia', 'lingkar_dada', 'panjang_badan', 'panjang_celana',
            'status_ready', 'is_promo', 'promo_text', 'description', 'image',
            'stock', 'is_active'
        ]
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'slug': forms.TextInput(attrs={'class': 'form-control'}),
            'category': forms.Select(attrs={'class': 'form-select'}),
            'jenis_jual': forms.Select(attrs={'class': 'form-select'}),
            'tipe_produk': forms.Select(attrs={'class': 'form-select'}),
            'harga_eceran': forms.NumberInput(attrs={'class': 'form-control', 'min': '0'}),
            'harga_grosir': forms.NumberInput(attrs={'class': 'form-control', 'min': '0'}),
            'old_price': forms.NumberInput(attrs={'class': 'form-control', 'min': '0'}),
            'variants': forms.Textarea(attrs={'rows': 4, 'class': 'form-control', 'placeholder': '[{"color": "Blue", "name": "Blue", "price": 50000, "stock": 10, "image": "", "gallery": []}]'}),
            'rentang_usia': forms.TextInput(attrs={'class': 'form-control'}),
            'lingkar_dada': forms.TextInput(attrs={'class': 'form-control'}),
            'panjang_badan': forms.TextInput(attrs={'class': 'form-control'}),
            'panjang_celana': forms.TextInput(attrs={'class': 'form-control'}),
            'status_ready': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'is_promo': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'description': forms.Textarea(attrs={'rows': 4, 'class': 'form-control'}),
            'promo_text': forms.Textarea(attrs={'rows': 2, 'class': 'form-control'}),
            'image': forms.ClearableFileInput(attrs={'class': 'form-control'}),
            'stock': forms.NumberInput(attrs={'class': 'form-control', 'min': '0'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk:
            self.fields['sizes'].initial = self.instance.sizes or []
            if self.instance.color:
                self.fields['color'].initial = [item.strip() for item in self.instance.color.split(',') if item.strip()]

    def clean_color(self):
        colors = self.cleaned_data.get('color', [])
        if isinstance(colors, list):
            return ', '.join(colors)
        return colors

    def clean_sizes(self):
        sizes = self.cleaned_data.get('sizes', [])
        if isinstance(sizes, list):
            return sizes
        if not sizes:
            return []
        return [item.strip() for item in sizes.split(',') if item.strip()]
