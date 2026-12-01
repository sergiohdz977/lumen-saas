# LensLink

[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Django](https://img.shields.io/badge/Django-6.1-092E20?logo=django&logoColor=white)](https://www.djangoproject.com/)
[![JavaScript](https://img.shields.io/badge/JavaScript-Vanilla-F7DF1E?logo=javascript&logoColor=111827)](https://developer.mozilla.org/en-US/docs/Web/JavaScript)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Ready-4169E1?logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![Redis](https://img.shields.io/badge/Redis-Ready-DC382D?logo=redis&logoColor=white)](https://redis.io/)
[![Stripe](https://img.shields.io/badge/Stripe-Connect-635BFF?logo=stripe&logoColor=white)](https://stripe.com/connect)

**Live app**: https://web-production-95133915.up.railway.app/

A SaaS for photographers: marketplace, bookings, private galleries,
reviews, real-time notifications and Stripe payments — with a free tier and a
Pro subscription for photographers. Django REST backend plus a vanilla
HTML/CSS/JS web frontend served by the same server.

**Status**: deployed on Railway (web + PostgreSQL + Redis) and maintained with a
full automated test suite. Demo photographers (password `DemoLumen2026`):
`demofoto`, `elena.vargas`, `marco.ortiz`, `aisha.khan`.

The demo runs with simulated payments (`STRIPE_DEMO_MODE=1`), so deposits
and refunds need no card or Stripe account. API docs:
<https://web-production-95133915.up.railway.app/api/docs/>

## Features

- Web frontend (no build step): registration with role picker, catalog with
  city/specialty search, profile page with packages/portfolio/lightbox/
  reviews, booking modal, private dashboard with notifications, requests
  (accept/reject + deposit checkout), shoots (booked → editing → delivered),
  catalog CRUD, studio settings, galleries with uploads and share links,
  favorites and payment history
- JWT auth with two roles: `photographer` and `customer`
- Marketplace: searchable profiles (`?city=`, `?specialty=`), packages and
  portfolios, paginated
- Bookings with real business rules: atomic accept, same-day conflict check,
  one gallery per shoot, terminal rejection
- Private galleries: signed share links, favorites, download counters
- Background work with Celery: photo variants (thumbnail + HD preview) and emails
- Real-time notifications over WebSockets (Django Channels)
- Stripe: deposit checkouts (Connect destination charges, money goes straight
  to the photographer), hosted onboarding and monthly Pro subscriptions
- Free plan limits enforced by the API: 3 galleries / 100 photos (Pro unlimited)

## Tech stack

Django 6.1 · Django REST Framework · SimpleJWT · Channels · Celery ·
PostgreSQL (SQLite in development) · Redis/Memurai · Cloudinary · Stripe ·
drf-spectacular · Pillow · WhiteNoise

## Run locally (optional)

For the complete architecture, quality gates and operational notes, see
[`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

```bash
git clone https://github.com/sergiohdz977/lumen-saas.git
cd lumen-saas
python -m venv venv
venv\Scripts\python -m pip install -r requirements.txt
copy .env.example .env            # Windows (cp .env.example .env on Linux)
python manage.py migrate
python manage.py seed_demo      # demo accounts, packages and photos
python manage.py runserver
```

Demo accounts (password `DemoLumen2026`): `demofoto`, `elena.vargas`,
`marco.ortiz`, `aisha.khan` (photographers) and `sofia.reyes` (customer).
Open <http://127.0.0.1:8000/> for the web app.

Background tasks (thumbnails and emails) need Redis/Memurai running and a
Celery worker in a second terminal (Windows requires the `solo` pool):

```bash
venv\Scripts\celery.exe -A config worker --pool=solo -l info
```

Emails are printed to the worker terminal in development (console backend):
booking accept and gallery delivery send a message with a private share link.

## API documentation

- **Interactive Swagger UI**: <http://127.0.0.1:8000/api/docs/>
- **OpenAPI schema**: `GET /api/schema/` (committed copy in
  [docs/api-schema.yml](docs/api-schema.yml))
- **Auth**: `POST /api/auth/login/` → `access` token → send it as
  `Authorization: Bearer <token>` on every request
- List endpoints return `{count, next, previous, results}` (10 per page)

## Endpoints

### Auth

Roles are chosen at registration: `photographer` or `customer` (default).

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/auth/register/` | Create a user (`username`, `email`, `password`, optional `role`) |
| POST | `/api/auth/login/` | Obtain JWT (`access` / `refresh`) |
| POST | `/api/auth/token/refresh/` | Refresh the access token |

### Marketplace

Public endpoints (no auth required).

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/profiles/` | List published profiles (filters: `?city=`, `?specialty=`) |
| GET | `/api/profiles/{slug}/` | Profile detail (includes `plan`, `is_published`, `user_id`) |
| PATCH | `/api/profiles/{slug}/` | Photographer edits **own** profile (studio, bio, city, specialties, phone, `is_published`; create/delete not allowed) |
| GET | `/api/packages/` | List packages (filter: `?profile={slug}`) |
| GET | `/api/packages/{id}/` | Package detail |
| GET | `/api/portfolio-photos/` | List portfolio photos |
| GET | `/api/portfolio-photos/{id}/` | Photo detail |

Photographer endpoints (JWT + `role=photographer`): full CRUD on `/api/packages/` and
`/api/portfolio-photos/` for their own catalog. Also `/api/clients/` and `/api/shoots/`.

### Bookings

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/bookings/` | Customer creates a booking request (`package`, `date`, `message`) |
| GET | `/api/bookings/` | Customer: own requests / Photographer: incoming requests |
| POST | `/api/bookings/{id}/accept/` | Photographer accepts (pending only): creates the `Client` (reused) and a `Shoot` (`booked`); 400 if a shoot already exists that day |
| POST | `/api/bookings/{id}/reject/` | Photographer rejects (pending only) |

### Galleries

Private: only the photographer of the shoot and that shoot's customer can access.

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/galleries/` | Photographer: own galleries / Customer: own galleries (filter: `?shoot=`) |
| POST | `/api/galleries/` | Photographer creates a gallery for one of their shoots (unique per shoot; Free plan limited to 3) |
| GET | `/api/photos/` | Same access rules as galleries (filter: `?gallery=`) |
| POST | `/api/photos/` | Photographer adds a photo: `multipart/form-data` with `gallery`, `image` (file) and optional `caption`. The response includes `thumbnail` (empty until the Celery worker generates it). Free plan limited to 100 photos |
| POST | `/api/photos/{id}/download/` | Register a download: `{"version": "light"}` (HD preview) or `{"version": "original"}` (default). Separate counters per version |
| POST | `/api/favorites/` | Customer favorites a photo of their own gallery (`{"photo": id}`) |
| GET | `/api/favorites/` | Customer: their favorites / Photographer: client favorites on their own photos (with `customer_username` and thumbnail). Filter: `?photo=` |
| DELETE | `/api/favorites/{id}/` | Customer removes a favorite |
| POST | `/api/galleries/{id}/share-link/` | Photographer generates a signed share link for a customer (valid 7 days) |
| GET | `/api/gallery-view/{token}/` | Public: open gallery + photos with the share link, no login required |

### Reviews

Customers rate photographers they have worked with (1-5 + optional comment).

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/reviews/` | Customer reviews a photographer: one per customer+photographer, only for photographers with a linked Client record |
| GET | `/api/reviews/` | Customer: reviews they wrote / Photographer: reviews received. Filter: `?photographer=` |
| PATCH | `/api/reviews/{id}/` | Customer edits their own review |
| DELETE | `/api/reviews/{id}/` | Customer deletes their own review |

### Notifications

Real-time (WebSocket) + history (REST). Needs Redis/Memurai running for live
pushes; the rows are always saved even without it.

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/notifications/` | The logged-in user's own notifications (paginated; `?unread=1` for unread only) |
| POST | `/api/notifications/{id}/read/` | Mark one as read |
| POST | `/api/notifications/read-all/` | Mark all as read |
| WS | `/ws/notifications/?token={ACCESS}` | Open line; server pushes new notifications as they happen (session login also works) |

Events that create a notification: booking accepted (to the customer),
gallery created (to the customer), new review (to the photographer).

### Payments

Stripe deposits for accepted bookings (20% of the package price, test keys
first — put `STRIPE_SECRET_KEY` and `STRIPE_WEBHOOK_SECRET` in `.env`).
**Stripe Connect destination charges**: the money goes straight from the
customer to the photographer's Stripe account; an optional platform fee
(`STRIPE_PLATFORM_FEE_PERCENTAGE`, default 0) stays with the app.

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/payments/onboard/` | Photographer: create their Stripe Express account + hosted onboarding form (`{"country": "ES"}`); returns `onboarding_url` |
| POST | `/api/payments/checkout/` | Customer starts the deposit for an accepted booking (`{"booking": id}`); returns `checkout_url` (Stripe-hosted page). Blocked until the photographer finishes onboarding |
| POST | `/api/payments/upgrade/` | Photographer: start the Pro subscription (`checkout_url`, mode `subscription`, needs `STRIPE_PRO_PRICE_ID` in `.env`) |
| GET | `/api/payments/` | Customer: payments made / Photographer: deposits received |
| GET | `/api/payments/{id}/` | Payment detail |
| POST | `/api/payments/webhook/` | Stripe calls this (signature verified): `checkout.session.completed` marks the payment `paid` + notifies both sides; `account.updated` flags the photographer as onboarded; `customer.subscription.updated/deleted` syncs the `plan`. Idempotent |

Test card: `4242 4242 4242 4242`, any future date, any CVC.

### Plans

Photographers start on **Free**: up to `FREE_TIER_GALLERIES` (3) galleries and
`FREE_TIER_PHOTOS` (100) photos. **Pro** (monthly Stripe subscription) is
unlimited; the plan lives on the profile (`plan` field, public in the profile
response) and is kept in sync by the subscription webhook.

## Tests

```bash
venv\Scripts\python.exe manage.py test
```

Fully isolated: temporary media folder, eager Celery, in-memory channel layer,
no network (no Redis, Cloudinary or Stripe needed). **416 tests** covering
permissions, business rules, uploads, webhooks and plan limits.

## Database

Development uses SQLite (`db.sqlite3`, no setup). To use **PostgreSQL**
(production, or locally with a real server), put this in `.env`:

```env
POSTGRES_DB=lumen
POSTGRES_USER=postgres
POSTGRES_PASSWORD=your-password
```

and run `python manage.py migrate` again (same commands work for both).
Hosted platforms usually provide a `DATABASE_URL`, which is also understood.

## Production environment

With `DJANGO_DEBUG=0` Django switches to production behavior: real
`DJANGO_SECRET_KEY` required (it refuses to boot with the insecure dev key),
secure cookies, TLS proxy header, `DJANGO_ALLOWED_HOSTS` /
`DJANGO_CSRF_TRUSTED_ORIGINS` from env. Optional: `DJANGO_SSL_REDIRECT=1`,
`DJANGO_HSTS_SECONDS=31536000`.

## Deploy

See [docs/DEPLOY.md](docs/DEPLOY.md) for the step-by-step Railway guide
(app + PostgreSQL + Redis + env vars + Stripe webhook). The `Procfile`
runs Daphne (HTTP + WebSockets), migrations on release, and Celery in a
second service. In the Railway console the virtualenv lives in `/app/.venv`:
run management commands as `.venv/bin/python manage.py ...`.

Demo photographers (password `DemoLumen2026`): `demofoto`, `elena.vargas`,
`marco.ortiz`, `aisha.khan`. `reset_demo --yes` wipes customers, bookings
and reviews while keeping them.


## Project structure

```
config/        settings, urls, ASGI (WebSockets), Celery app
users/         custom User (roles), JWT auth
clients/       customer records per photographer
shoots/        shoot lifecycle (booked → editing → delivered)
profiles/      photographer profile, packages, portfolio, seed_demo
bookings/      booking requests and accept/reject flow
galleries/     private galleries, photos, favorites, share links
reviews/       1-5 ratings between customers and photographers
notifications/ REST history + WebSocket push
payments/      Stripe deposits, Connect onboarding, Pro subscriptions
frontend/      web app: index, profile, dashboard (vanilla HTML/CSS/JS)
docs/          DEPLOY.md, CHANGELOG.md, api-schema.yml
```

See [AGENTS-1.md](AGENTS-1.md) for the roadmap and conventions. The project
architecture and maintenance checklist are in
[`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).
