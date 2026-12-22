from django.urls import path
from . import views
urlpatterns = [
    path("health/", views.health, name="health"),
    path("catalog/products/", views.public_products, name="public-products"),
    path("catalog/stores/<slug:slug>/", views.public_store, name="public-store"),
    path("account/register/start/", views.registration_start, name="registration-start"),
    path("account/register/verify/", views.registration_verify, name="registration-verify"),
    path("account/login/", views.login_view, name="login"),
    path("account/logout/", views.logout_view, name="logout"),
    path("quotes/", views.create_quote, name="create-quote"),
    path("seller/quotes/", views.seller_quotes, name="seller-quotes"),
    path("seller/quotes/<uuid:request_id>/status/", views.update_quote_status, name="quote-status"),
]
