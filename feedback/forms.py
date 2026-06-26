from django import forms
from .models import Review, Survey


class ReviewForm(forms.ModelForm):
    class Meta:
        model = Review
        fields = ['rating', 'komentar']
        widgets = {
            'rating': forms.Select(choices=Review.RATING_CHOICES, attrs={'class': 'form-select form-select-sm'}),
            'komentar': forms.Textarea(attrs={'class': 'form-control', 'rows': 4, 'placeholder': 'Tulis ulasan Anda... (opsional)'}),
        }
        labels = {
            'rating': 'Rating',
            'komentar': 'Komentar',
        }


class SurveyForm(forms.ModelForm):
    class Meta:
        model = Survey
        fields = ['skor_q1', 'skor_q2', 'skor_q3', 'skor_q4', 'skor_q5', 'catatan']
        labels = {
            'skor_q1': 'Bagaimana kualitas produk yang kamu terima?',
            'skor_q2': 'Bagaimana kecepatan pengiriman pesananmu?',
            'skor_q3': 'Bagaimana kemudahan berbelanja di website ini?',
            'skor_q4': 'Bagaimana pelayanan admin Ananda Kids?',
            'skor_q5': 'Seberapa besar kemungkinan kamu belanja lagi?',
            'catatan': 'Komentar tambahan',
        }
        choices = [
            ('5', 'Sangat Puas'),
            ('4', 'Puas'),
            ('3', 'Cukup'),
            ('2', 'Tidak Puas'),
            ('1', 'Sangat Tidak Puas'),
        ]
        widgets = {
            'skor_q1': forms.Select(choices=choices, attrs={'class': 'form-select'}),
            'skor_q2': forms.Select(choices=choices, attrs={'class': 'form-select'}),
            'skor_q3': forms.Select(choices=choices, attrs={'class': 'form-select'}),
            'skor_q4': forms.Select(choices=choices, attrs={'class': 'form-select'}),
            'skor_q5': forms.Select(choices=choices, attrs={'class': 'form-select'}),
            'catatan': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Isi catatan tambahan...'}),
        }
