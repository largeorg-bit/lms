from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import Payment, User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    ordering = ("email",)
    list_display = ("email", "first_name", "last_name", "is_staff", "is_active")
    fieldsets = ((None, {"fields": ("email", "password")}),
                 ("Профиль", {"fields": ("first_name", "last_name", "phone", "city", "avatar")}),
                 ("Права", {"fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions")}))
    add_fieldsets = ((None, {"classes": ("wide",), "fields": ("email", "password1", "password2", "is_staff", "is_active")}),)


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "user",
        "course",
        "lesson",
        "amount",
        "payment_method",
        "stripe_session_id",
    )
    readonly_fields = (
        "stripe_product_id",
        "stripe_price_id",
        "stripe_session_id",
        "payment_url",
    )
