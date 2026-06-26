from django.db import models
from django.contrib.auth import get_user_model
from django.core.validators import MinValueValidator, MaxValueValidator

User = get_user_model()

class ChatMessage(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='chat_messages', null=True, blank=True)
    nama = models.CharField(max_length=100, blank=True, help_text="Nama jika belum login")
    email = models.EmailField(blank=True, help_text="Email jika belum login")
    message = models.TextField(help_text="Pesan dari customer")
    is_admin_reply = models.BooleanField(default=False, help_text="Apakah ini balasan dari admin")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        
    def __str__(self):
        sender = self.user.email if self.user else self.nama
        return f"Chat dari {sender} - {self.created_at.strftime('%d-%m-%Y %H:%M')}"


class Review(models.Model):
    RATING_CHOICES = [(i, f'{i} Bintang') for i in range(1, 6)]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reviews')
    product = models.ForeignKey('products.Product', on_delete=models.CASCADE, related_name='reviews')
    order = models.ForeignKey('orders.Order', on_delete=models.SET_NULL, null=True, blank=True, related_name='reviews')
    rating = models.IntegerField(choices=RATING_CHOICES, validators=[MinValueValidator(1), MaxValueValidator(5)])
    komentar = models.CharField(max_length=500, blank=True)
    is_visible = models.BooleanField(default=False, help_text="Sudah disetujui oleh admin")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        unique_together = ('user', 'product')
        ordering = ['-created_at']
        
    def __str__(self):
        return f"Review {self.product.name} oleh {self.user.email} - {self.rating}⭐"


class ReviewReminder(models.Model):
    order = models.OneToOneField('orders.Order', on_delete=models.CASCADE, related_name='review_reminder')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='review_reminders')
    product = models.ForeignKey('products.Product', on_delete=models.CASCADE, related_name='review_reminders')
    is_sent = models.BooleanField(default=False, help_text='Apakah notifikasi sudah dikirim ke admin')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'Pengingat review untuk {self.user.email} - {self.product.name}'


class ReviewPhoto(models.Model):
    review = models.ForeignKey(Review, on_delete=models.CASCADE, related_name='photos')
    image = models.ImageField(upload_to='reviews/')
    is_approved = models.BooleanField(default=False, help_text="Foto sudah disetujui admin")
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
        
    def __str__(self):
        return f"Foto Review {self.review.id}"


class ReviewVote(models.Model):
    VOTE_CHOICES = [('helpful', 'Membantu'), ('not_helpful', 'Tidak Membantu')]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='review_votes')
    review = models.ForeignKey(Review, on_delete=models.CASCADE, related_name='votes')
    vote_type = models.CharField(max_length=20, choices=VOTE_CHOICES)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ('user', 'review')
        
    def __str__(self):
        return f"{self.user.email} memberikan vote {self.vote_type} untuk review {self.review.id}"


class Survey(models.Model):
    order = models.OneToOneField('orders.Order', on_delete=models.CASCADE, related_name='survey')
    skor_q1 = models.IntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)], 
                                   help_text="Kepuasan dengan produk (1-5)")
    skor_q2 = models.IntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)], 
                                   help_text="Kualitas pengiriman (1-5)")
    skor_q3 = models.IntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)], 
                                   help_text="Kecepatan pengiriman (1-5)")
    skor_q4 = models.IntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)], 
                                   help_text="Customer service (1-5)")
    skor_q5 = models.IntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)], 
                                   help_text="Rekomendasi ke teman (1-5)")
    catatan = models.TextField(blank=True, help_text="Komentar tambahan")
    submitted_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-submitted_at']
        
    def __str__(self):
        avg_score = (self.skor_q1 + self.skor_q2 + self.skor_q3 + self.skor_q4 + self.skor_q5) / 5
        return f"Survey Order {self.order.order_number} - Rata-rata: {avg_score:.1f}⭐"
    
    @property
    def average_score(self):
        return (self.skor_q1 + self.skor_q2 + self.skor_q3 + self.skor_q4 + self.skor_q5) / 5


class Suggestion(models.Model):
    STATUS_CHOICES = [
        ('baru', 'Baru'),
        ('sedang_ditinjau', 'Sedang Ditinjau'),
        ('diterima', 'Diterima'),
        ('ditolak', 'Ditolak'),
        ('selesai', 'Selesai'),
    ]
    
    nama = models.CharField(max_length=100)
    email = models.EmailField()
    kategori = models.CharField(max_length=50, choices=[
        ('produk', 'Produk Baru'),
        ('fitur', 'Fitur Website'),
        ('layanan', 'Layanan'),
        ('lainnya', 'Lainnya'),
    ])
    pesan = models.TextField(max_length=1000)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='baru')
    catatan_admin = models.TextField(blank=True, help_text="Catatan internal dari admin")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        
    def __str__(self):
        return f"Suggestion dari {self.nama} - {self.status} - {self.created_at.strftime('%d-%m-%Y')}"


