from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.contrib.auth.models import PermissionsMixin
from django.conf import settings
from django.db import models


class UserManager(BaseUserManager):
    use_in_migrations = True

    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError("У пользователя должен быть email")
        user = self.model(email=self.normalize_email(email), **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_active", True)
        return self.create_user(email, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    email = models.EmailField("email", unique=True)
    first_name = models.CharField("имя", max_length=150, blank=True)
    last_name = models.CharField("фамилия", max_length=150, blank=True)
    phone = models.CharField("телефон", max_length=35, blank=True)
    city = models.CharField("город", max_length=100, blank=True)
    avatar = models.ImageField("аватар", upload_to="users/avatars/", blank=True, null=True)
    is_staff = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    date_joined = models.DateTimeField("дата регистрации", auto_now_add=True)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []
    objects = UserManager()

    class Meta:
        verbose_name = "пользователь"
        verbose_name_plural = "пользователи"

    def __str__(self):
        return self.email


class Payment(models.Model):
    PAYMENT_METHODS = [
        ("cash", "Наличные"),
        ("transfer", "Перевод на счет"),
        ("stripe", "Stripe"),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="payments", verbose_name="пользователь")
    payment_date = models.DateTimeField("дата оплаты", auto_now_add=True)
    course = models.ForeignKey("materials.Course", on_delete=models.SET_NULL, related_name="payments", blank=True, null=True, verbose_name="оплаченный курс")
    lesson = models.ForeignKey("materials.Lesson", on_delete=models.SET_NULL, related_name="payments", blank=True, null=True, verbose_name="оплаченный урок")
    amount = models.DecimalField("сумма оплаты", max_digits=10, decimal_places=2)
    payment_method = models.CharField("способ оплаты", max_length=20, choices=PAYMENT_METHODS)
    stripe_product_id = models.CharField("ID продукта Stripe", max_length=100, blank=True)
    stripe_price_id = models.CharField("ID цены Stripe", max_length=100, blank=True)
    stripe_session_id = models.CharField("ID сессии Stripe", max_length=150, blank=True)
    payment_url = models.URLField("ссылка на оплату", blank=True)

    def __str__(self):
        return f"{self.user} — {self.amount}"
