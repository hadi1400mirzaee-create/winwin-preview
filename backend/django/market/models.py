import uuid
from django.db import models
from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.core.validators import RegexValidator

phone_validator = RegexValidator(r"^\+?[0-9]{10,15}$", "شماره موبایل معتبر نیست.")

class UserManager(BaseUserManager):
    use_in_migrations = True
    def _create_user(self, phone, password, **extra):
        if not phone: raise ValueError("Phone is required")
        user = self.model(phone=phone, **extra)
        user.set_password(password)
        user.save(using=self._db)
        return user
    def create_user(self, phone, password=None, **extra):
        extra.setdefault("is_staff", False); extra.setdefault("is_superuser", False)
        return self._create_user(phone, password, **extra)
    def create_superuser(self, phone, password=None, **extra):
        extra.setdefault("is_staff", True); extra.setdefault("is_superuser", True)
        extra.setdefault("role", User.Role.ADMIN)
        return self._create_user(phone, password, **extra)

class User(AbstractUser):
    username = None
    class Role(models.TextChoices):
        SELLER = "seller", "فروشنده"
        WORKER = "worker", "استادکار"
        USER = "user", "کاربر"
        ADMIN = "admin", "مدیر"
    phone = models.CharField(max_length=16, unique=True, validators=[phone_validator])
    role = models.CharField(max_length=12, choices=Role.choices, default=Role.USER)
    phone_verified_at = models.DateTimeField(null=True, blank=True)
    objects = UserManager()
    USERNAME_FIELD = "phone"
    REQUIRED_FIELDS = []

class Store(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "در انتظار بررسی"
        APPROVED = "approved", "تأییدشده"
        SUSPENDED = "suspended", "تعلیق‌شده"
    owner = models.ForeignKey(User, on_delete=models.PROTECT, related_name="stores")
    name = models.CharField(max_length=160)
    slug = models.SlugField(max_length=180, unique=True)
    description = models.TextField(blank=True)
    city = models.CharField(max_length=100, blank=True)
    address = models.CharField(max_length=300, blank=True)
    phone = models.CharField(max_length=16, blank=True)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PENDING)
    created_at = models.DateTimeField(auto_now_add=True)

class Category(models.Model):
    name = models.CharField(max_length=120)
    slug = models.SlugField(unique=True)
    parent = models.ForeignKey("self", null=True, blank=True, on_delete=models.PROTECT)
    active = models.BooleanField(default=False)
    price_valid_days = models.PositiveSmallIntegerField(default=7)

class Product(models.Model):
    name = models.CharField(max_length=180)
    slug = models.SlugField(unique=True)
    category = models.ForeignKey(Category, on_delete=models.PROTECT)
    brand = models.CharField(max_length=120, blank=True)
    specs = models.JSONField(default=dict, blank=True)
    approved = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

class Offer(models.Model):
    class Stock(models.TextChoices):
        AVAILABLE = "available", "موجود"
        LIMITED = "limited", "محدود"
        OUT = "out", "ناموجود"
        UNKNOWN = "unknown", "نامشخص"
    class SaleMode(models.TextChoices):
        RETAIL = "retail", "خرده‌فروشی"
        WHOLESALE = "wholesale", "عمده‌فروشی"
        BOTH = "both", "عمده و خرده‌فروشی"
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name="offers")
    store = models.ForeignKey(Store, on_delete=models.PROTECT, related_name="offers")
    unit = models.CharField(max_length=40)
    unit_factor = models.DecimalField(max_digits=14, decimal_places=4, default=1)
    price = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True)
    sale_mode = models.CharField(max_length=12, choices=SaleMode.choices, default=SaleMode.BOTH)
    stock_status = models.CharField(max_length=12, choices=Stock.choices, default=Stock.UNKNOWN)
    stock_quantity = models.DecimalField(max_digits=16, decimal_places=3, null=True, blank=True)
    price_confirmed_at = models.DateTimeField(null=True, blank=True)
    price_expires_at = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)
    class Meta:
        constraints = [models.UniqueConstraint(fields=["product", "store", "unit"], name="unique_store_product_unit")]

class QuoteRequest(models.Model):
    class Status(models.TextChoices):
        NEW = "new", "جدید"
        VIEWED = "viewed", "دیده‌شده"
        CONTACTED = "contacted", "تماس گرفته شد"
        CLOSED = "closed", "بسته شد"
        WITHDRAWN = "withdrawn", "لغوشده"
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    buyer = models.ForeignKey(User, on_delete=models.PROTECT, related_name="quote_requests")
    store = models.ForeignKey(Store, on_delete=models.PROTECT, related_name="quote_requests")
    note = models.TextField(blank=True, max_length=2000)
    consent_text = models.TextField()
    consented_at = models.DateTimeField()
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.NEW)
    created_at = models.DateTimeField(auto_now_add=True)

class QuoteItem(models.Model):
    request = models.ForeignKey(QuoteRequest, on_delete=models.CASCADE, related_name="items")
    product_name_snapshot = models.CharField(max_length=180)
    quantity = models.DecimalField(max_digits=14, decimal_places=3)
    unit_snapshot = models.CharField(max_length=40)


class PendingRegistration(models.Model):
    phone = models.CharField(max_length=16, unique=True, validators=[phone_validator])
    password_hash = models.CharField(max_length=256)
    role = models.CharField(max_length=12, choices=[("seller","فروشنده"),("worker","استادکار"),("user","کاربر")])
    terms_accepted = models.BooleanField(default=False)
    privacy_accepted = models.BooleanField(default=False)
    seller_terms_accepted = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()

class OTPChallenge(models.Model):
    phone = models.CharField(max_length=16, validators=[phone_validator], db_index=True)
    purpose = models.CharField(max_length=12, choices=[("register","ثبت‌نام"),("reset","بازیابی رمز")])
    code_hmac = models.CharField(max_length=64)
    expires_at = models.DateTimeField()
    resend_after = models.DateTimeField()
    attempts = models.PositiveSmallIntegerField(default=0)
    consumed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        indexes = [models.Index(fields=["phone","purpose","created_at"])]

class LegalAcceptance(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="legal_acceptances")
    document_key = models.CharField(max_length=40)
    version = models.CharField(max_length=30)
    accepted_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        constraints = [models.UniqueConstraint(fields=["user","document_key","version"], name="unique_legal_acceptance")]
