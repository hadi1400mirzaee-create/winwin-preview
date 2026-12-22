# WinWin Django backend foundation

This isolated Django/PostgreSQL backend is not deployed and does not replace the live GitHub Pages preview.

## Safety state
- Public catalog endpoints are read-only.
- Registration and quote APIs require configured infrastructure, authenticated sessions and CSRF.
- SMS delivery intentionally fails closed: no provider adapter or credentials are included.
- Never expose the development server publicly.

## Local setup
1. Create a Python 3.12 virtual environment and install requirements.txt.
2. Create a PostgreSQL database and set DATABASE_URL.
3. Set DJANGO_SECRET_KEY, OTP_HMAC_KEY (at least 32 random characters), ALLOWED_HOSTS and CSRF_TRUSTED_ORIGINS.
4. Run python manage.py makemigrations market, migrate, createsuperuser, then runserver.

## Product decisions
- Anonymous visitors can browse the public catalog.
- Buyer registration is only needed for quote/purchase-request actions.
- Seller account role is required for store management; seller CRUD endpoints are not yet exposed.
- Login uses mobile + password; OTP is for first verification and future password recovery.
- Quote requests are not orders, reservations, payments, delivery arrangements, or a platform guarantee.
- Do not import localStorage demo accounts or demo requests into production.

## Remaining before production
Implement a real SMS adapter and password reset; complete store/product CRUD with owner-scoped permissions; add admin approval workflow, rate limiting, contact reveal policy, audit events, image storage, price history and freshness jobs; add migrations and automated tests; conduct security/legal review; provision managed PostgreSQL and a Python host; configure backups and monitoring.
