from django.contrib import admin
from .models import (
    ChatMessage,
    Review,
    ReviewPhoto,
    ReviewReminder,
    ReviewVote,
    Survey,
    Suggestion,
)


@admin.register(ChatMessage)
class ChatMessageAdmin(admin.ModelAdmin):
    list_display = ("id", "sender", "is_admin_reply", "created_at")
    list_filter = ("is_admin_reply", "created_at")
    search_fields = ("nama", "email", "message", "user__email")
    readonly_fields = ("created_at", "updated_at")

    def sender(self, obj):
        return obj.user.email if obj.user else obj.nama or obj.email

    sender.short_description = "Pengirim"


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ("id", "product", "user_email", "rating", "is_visible", "created_at")
    list_filter = ("rating", "is_visible", "created_at")
    search_fields = ("product__name", "user__email", "komentar")
    readonly_fields = ("created_at", "updated_at")

    def user_email(self, obj):
        return obj.user.email

    user_email.short_description = "User"


@admin.register(ReviewReminder)
class ReviewReminderAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "product", "order", "is_sent", "created_at")
    list_filter = ("is_sent", "created_at")
    search_fields = ("user__email", "product__name", "order__order_number")
    readonly_fields = ("created_at", "updated_at")


@admin.register(ReviewPhoto)
class ReviewPhotoAdmin(admin.ModelAdmin):
    list_display = ("id", "review", "is_approved", "created_at")
    list_filter = ("is_approved", "created_at")
    readonly_fields = ("created_at", "image")


@admin.register(ReviewVote)
class ReviewVoteAdmin(admin.ModelAdmin):
    list_display = ("user", "review", "vote_type", "created_at")
    list_filter = ("vote_type", "created_at")
    search_fields = ("user__email", "review__id")
    readonly_fields = ("created_at",)


@admin.register(Survey)
class SurveyAdmin(admin.ModelAdmin):
    list_display = ("order", "average_score_display", "submitted_at")
    list_filter = ("submitted_at",)
    search_fields = ("order__order_number", "order__user__email")
    readonly_fields = ("submitted_at", "updated_at", "average_score")

    def average_score_display(self, obj):
        return f"{obj.average_score:.1f}⭐"

    average_score_display.short_description = "Rata-rata Skor"


@admin.register(Suggestion)
class SuggestionAdmin(admin.ModelAdmin):
    list_display = ("nama", "email", "kategori", "status", "created_at")
    list_filter = ("status", "kategori", "created_at")
    search_fields = ("nama", "email", "pesan")
    readonly_fields = ("created_at", "updated_at")
    fieldsets = (
        ("Informasi Pengirim", {"fields": ("nama", "email")}),
        ("Saran", {"fields": ("kategori", "pesan")}),
        ("Admin", {"fields": ("status", "catatan_admin")}),
        ("Timestamp", {"fields": ("created_at", "updated_at"), "classes": ("collapse",)}),
    )