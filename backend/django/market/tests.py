import json
from django.test import TestCase, Client
from django.urls import reverse
from django.utils import timezone
from .models import User, Store, Category, Product, Offer

class PublicCatalogTests(TestCase):
    def setUp(self):
        c=Category.objects.create(name="پنل",slug="panel",active=True)
        seller=User.objects.create_user(phone="09120000001",password="StrongPass123!",role="seller")
        store=Store.objects.create(owner=seller,name="فروشگاه آزمایشی",slug="test-store",status="approved")
        p=Product.objects.create(name="پنل گچی",slug="gypsum-board",category=c,approved=True)
        Offer.objects.create(product=p,store=store,unit="برگ",price="250000",stock_status="available")

    def test_public_catalog_is_anonymous(self):
        response=Client().get("/api/catalog/products/")
        self.assertEqual(response.status_code,200)
        self.assertEqual(len(response.json()["results"]),1)

    def test_anonymous_quote_is_rejected(self):
        response=Client().post("/api/quotes/",data=json.dumps({"store_id":1,"consent":True,"items":[]}),content_type="application/json")
        self.assertEqual(response.status_code,401)

    def test_public_store_is_visible(self):
        response=Client().get("/api/catalog/stores/test-store/")
        self.assertEqual(response.status_code,200)
        self.assertEqual(response.json()["store"]["name"],"فروشگاه آزمایشی")
