import hashlib, hmac, json, secrets
from datetime import timedelta
from decimal import Decimal, InvalidOperation
from django.conf import settings
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.hashers import make_password
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.http import require_GET, require_POST
from django.views.decorators.csrf import csrf_protect
from django.db import transaction
from .models import User, Store, Product, Offer, PendingRegistration, OTPChallenge, LegalAcceptance, QuoteRequest, QuoteItem

def body(request):
    try: return json.loads(request.body or b"{}")
    except (ValueError, UnicodeDecodeError): return None

def fail(message, status=400): return JsonResponse({"ok":False,"error":message}, status=status)

def otp_digest(phone, purpose, code):
    key = settings.OTP_HMAC_KEY
    if len(key) < 32: raise RuntimeError("OTP_HMAC_KEY is not configured")
    return hmac.new(key.encode(), f"{phone}:{purpose}:{code}".encode(), hashlib.sha256).hexdigest()

def send_otp(phone, code, purpose):
    if not settings.SMS_PROVIDER: raise RuntimeError("SMS provider is not configured")
    from .sms import deliver
    return deliver(phone=phone, code=code, purpose=purpose, provider=settings.SMS_PROVIDER)

@require_GET
def health(request):
    return JsonResponse({"service":"winwin-django","status":"ok","sms_configured":bool(settings.SMS_PROVIDER),"registration_enabled":bool(settings.SMS_PROVIDER and len(settings.OTP_HMAC_KEY)>=32)})

@require_GET
def public_products(request):
    qs=Offer.objects.select_related("product","store","product__category").filter(product__approved=True,store__status=Store.Status.APPROVED).order_by("-price_confirmed_at")[:100]
    return JsonResponse({"results":[{"id":o.id,"product":o.product.name,"slug":o.product.slug,"brand":o.product.brand,"category":o.product.category.name,"store":o.store.name,"store_slug":o.store.slug,"city":o.store.city,"price":str(o.price) if o.price is not None else None,"unit":o.unit,"stock":o.stock_status,"price_confirmed_at":o.price_confirmed_at.isoformat() if o.price_confirmed_at else None,"price_expired":bool(o.price_expires_at and o.price_expires_at<timezone.now())} for o in qs]})

@require_GET
def public_store(request,slug):
    store=Store.objects.filter(slug=slug,status=Store.Status.APPROVED).first()
    if not store:return fail("فروشگاه پیدا نشد.",404)
    offers=Offer.objects.filter(store=store,product__approved=True).select_related("product","product__category")
    return JsonResponse({"store":{"name":store.name,"slug":store.slug,"description":store.description,"city":store.city,"phone":store.phone},"offers":[{"product":o.product.name,"category":o.product.category.name,"price":str(o.price) if o.price is not None else None,"unit":o.unit,"stock":o.stock_status} for o in offers]})

@csrf_protect
@require_POST
def registration_start(request):
    data=body(request)
    if data is None:return fail("درخواست نامعتبر است.")
    phone=str(data.get("phone","")).strip();password=str(data.get("password",""));role=data.get("role","user")
    if not phone or len(phone)>16 or role not in ("seller","worker","user"):return fail("اطلاعات ثبت‌نام معتبر نیست.")
    if len(password)<12:return fail("رمز عبور باید حداقل ۱۲ نویسه باشد.")
    if data.get("terms_accepted") is not True or data.get("privacy_accepted") is not True:return fail("پذیرش شرایط استفاده و حریم خصوصی لازم است.")
    if role=="seller" and data.get("seller_terms_accepted") is not True:return fail("پذیرش تعهدنامه فروشنده لازم است.")
    if User.objects.filter(phone=phone).exists():return fail("در صورت امکان ثبت‌نام، کد تأیید ارسال می‌شود.",202)
    if not settings.SMS_PROVIDER or len(settings.OTP_HMAC_KEY)<32:return fail("زیرساخت پیامک هنوز فعال نشده است.",503)
    code=f"{secrets.randbelow(1000000):06d}";now=timezone.now()
    with transaction.atomic():
        PendingRegistration.objects.update_or_create(phone=phone,defaults={"password_hash":make_password(password),"role":role,"terms_accepted":True,"privacy_accepted":True,"seller_terms_accepted":role=="seller","expires_at":now+timedelta(minutes=15)})
        OTPChallenge.objects.filter(phone=phone,purpose="register",consumed_at__isnull=True).delete()
        OTPChallenge.objects.create(phone=phone,purpose="register",code_hmac=otp_digest(phone,"register",code),expires_at=now+timedelta(minutes=3),resend_after=now+timedelta(seconds=60))
    try:send_otp(phone,code,"register")
    except Exception:
        OTPChallenge.objects.filter(phone=phone,purpose="register",consumed_at__isnull=True).delete()
        return fail("ارسال پیامک فعلاً امکان‌پذیر نیست.",503)
    return JsonResponse({"ok":True,"message":"کد تأیید ارسال شد."},status=202)

@csrf_protect
@require_POST
def registration_verify(request):
    data=body(request)
    if data is None:return fail("درخواست نامعتبر است.")
    phone=str(data.get("phone","")).strip();code=str(data.get("code","")).strip()
    challenge=OTPChallenge.objects.filter(phone=phone,purpose="register",consumed_at__isnull=True).order_by("-created_at").first()
    pending=PendingRegistration.objects.filter(phone=phone).first()
    if not challenge or not pending or challenge.expires_at<timezone.now() or pending.expires_at<timezone.now():return fail("کد معتبر نیست یا منقضی شده است.")
    if challenge.attempts>=5:return fail("تعداد تلاش بیش از حد مجاز است.",429)
    challenge.attempts+=1;challenge.save(update_fields=["attempts"])
    if not hmac.compare_digest(challenge.code_hmac,otp_digest(phone,"register",code)):return fail("کد تأیید صحیح نیست.")
    with transaction.atomic():
        user=User.objects.create(phone=phone,password=pending.password_hash,role=pending.role,phone_verified_at=timezone.now())
        challenge.consumed_at=timezone.now();challenge.save(update_fields=["consumed_at"]);pending.delete()
        if pending.terms_accepted: LegalAcceptance.objects.create(user=user,document_key="terms",version="draft-1")
        if pending.privacy_accepted: LegalAcceptance.objects.create(user=user,document_key="privacy",version="draft-1")
        if pending.seller_terms_accepted: LegalAcceptance.objects.create(user=user,document_key="seller",version="draft-1")
    login(request,user,backend="django.contrib.auth.backends.ModelBackend")
    return JsonResponse({"ok":True,"role":user.role})

@csrf_protect
@require_POST
def login_view(request):
    data=body(request)
    if data is None:return fail("درخواست نامعتبر است.")
    user=authenticate(request,phone=str(data.get("phone","")).strip(),password=str(data.get("password","")))
    if not user:return fail("شماره موبایل یا رمز عبور صحیح نیست.",401)
    login(request,user);return JsonResponse({"ok":True,"role":user.role})

@csrf_protect
@require_POST
def logout_view(request):
    logout(request);return JsonResponse({"ok":True})

@csrf_protect
@require_POST
def create_quote(request):
    if not request.user.is_authenticated:return fail("برای ارسال درخواست باید وارد حساب شوی.",401)
    data=body(request)
    if data is None or data.get("consent") is not True:return fail("رضایت صریح برای ارسال اطلاعات لازم است.")
    store=Store.objects.filter(pk=data.get("store_id"),status=Store.Status.APPROVED).first()
    if not store:return fail("فروشگاه در دسترس نیست.",404)
    items=data.get("items")
    if not isinstance(items,list) or not items or len(items)>30:return fail("اقلام درخواست معتبر نیست.")
    consent_text="با ارسال این درخواست، نام و شماره تماس حساب شما و جزئیات اقلام به فروشگاه انتخاب‌شده ارائه می‌شود. درخواست به‌تنهایی سفارش قطعی یا رزرو کالا نیست."
    validated=[]
    for item in items:
        p=Product.objects.filter(pk=item.get("product_id"),approved=True,offers__store=store).first()
        try:qty=Decimal(str(item.get("quantity","")))
        except (InvalidOperation,ValueError):return fail("تعداد یکی از کالاها معتبر نیست.")
        if not p or not qty.is_finite() or qty<=0:return fail("یکی از اقلام درخواست معتبر نیست.")
        validated.append((p,qty,str(item.get("unit",""))[:40]))
    with transaction.atomic():
        q=QuoteRequest.objects.create(buyer=request.user,store=store,note=str(data.get("note",""))[:2000],consent_text=consent_text,consented_at=timezone.now())
        for p,qty,unit in validated:
            QuoteItem.objects.create(request=q,product_name_snapshot=p.name,quantity=qty,unit_snapshot=unit)
    return JsonResponse({"ok":True,"request_id":str(q.id),"message":"درخواست ثبت شد؛ هماهنگی معامله مستقیماً انجام می‌شود."},status=201)

@require_GET
def seller_quotes(request):
    if not request.user.is_authenticated:return fail("ورود لازم است.",401)
    if request.user.role!="seller":return fail("دسترسی مجاز نیست.",403)
    qs=QuoteRequest.objects.filter(store__owner=request.user).select_related("buyer").prefetch_related("items").order_by("-created_at")
    return JsonResponse({"results":[{"id":str(q.id),"buyer_name":q.buyer.get_full_name(),"buyer_phone":q.buyer.phone,"status":q.status,"note":q.note,"items":[{"name":i.product_name_snapshot,"quantity":str(i.quantity),"unit":i.unit_snapshot} for i in q.items.all()]} for q in qs]})

@csrf_protect
@require_POST
def update_quote_status(request,request_id):
    if not request.user.is_authenticated:return fail("ورود لازم است.",401)
    if request.user.role!="seller":return fail("دسترسی مجاز نیست.",403)
    data=body(request);q=QuoteRequest.objects.filter(pk=request_id,store__owner=request.user).first()
    if not q:return fail("درخواست پیدا نشد.",404)
    status=(data or {}).get("status")
    if status not in ("viewed","contacted","closed"):return fail("وضعیت نامعتبر است.")
    q.status=status;q.save(update_fields=["status"]);return JsonResponse({"ok":True,"status":q.status})
