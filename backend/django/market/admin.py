from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .forms import WinWinUserCreationForm
from .models import User, Store, Category, Product, Offer, QuoteRequest, QuoteItem, LegalAcceptance

@admin.register(User)
class UserAdmin(BaseUserAdmin):
    add_form=WinWinUserCreationForm
    ordering=("phone",)
    list_display=("phone","role","is_active","is_staff","phone_verified_at")
    fieldsets=((None,{"fields":("phone","password")}),("Permissions",{"fields":("role","is_active","is_staff","is_superuser","groups","user_permissions")}),("Verification",{"fields":("phone_verified_at",)}))
    add_fieldsets=((None,{"classes":("wide",),"fields":("phone","role","password1","password2")}),)
    search_fields=("phone",)
    filter_horizontal=("groups","user_permissions")

admin.site.register([Store,Category,Product,Offer,QuoteRequest,QuoteItem,LegalAcceptance])
