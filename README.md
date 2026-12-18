# SaaS Foundations (Django + Stripe)

A subscription SaaS starter built with Django 5: user sign-up and login (email + GitHub OAuth),
a pricing page, Stripe Checkout for monthly/yearly plans, a billing page with cancel/refresh,
and plan-based permissions (each plan maps to Django groups and permissions).

**Stack:** Django 5.0 · django-allauth (+ allauth-ui) · Stripe (Python SDK 14) · PostgreSQL on Neon (SQLite fallback) ·
Tailwind / Flowbite · WhiteNoise · Gunicorn · Docker · Railway · GitHub Actions

```mermaid
flowchart LR
    U([Visitor]) --> L[Landing / Pricing]
    L -->|choose plan| A[Sign up / Login<br/>allauth]
    A --> C[Stripe Checkout]
    C -->|success redirect| F[Finalize view<br/>save UserSubscription]
    F --> G[Groups & permissions<br/>for the plan]
    S[[Scheduled worker<br/>sync_user_subs]] -.keeps in sync.-> F
    DB[(Postgres / Neon)] --- F
```

## Quick start
```powershell
python -m venv venv
```
```powershell
.\venv\Scripts\Activate.ps1
```
```powershell
pip install -r requirements.txt
```
```powershell
Copy-Item .env.example .env
```
Fill in `.env` (at minimum `DJANGO_SECRET_KEY`, `DJANGO_DEBUG=1`, `GITHUB_CLIENT_ID`, `GITHUB_CLIENT_SECRET`,
`STRIPE_SECRET_KEY` with a `sk_test_...` key), then:
```powershell
cd src
```
```powershell
python manage.py vendor_pull
```
```powershell
python manage.py migrate
```
```powershell
python manage.py runserver
```
Full walkthrough: [docs/SETUP.md](docs/SETUP.md).

## Project layout
| Path | Purpose |
|---|---|
| `src/cfehome/` | Django project: settings, root URLs, demo views |
| `src/customers/` | `Customer` (1:1 with User) — creates the Stripe customer after email is confirmed |
| `src/subscriptions/` | Plans, prices, user subscriptions, permission sync, management commands |
| `src/checkouts/` | Stripe Checkout start + success (finalize) views |
| `src/helpers/` | Stripe wrapper (`billing.py`), date/number utils, file downloader |
| `src/landing/` | Landing page |
| `src/profiles/` | User list / profile pages |
| `src/visits/` | `PageVisits` page-view counter |
| `src/commando/` | `vendor_pull` command (downloads Flowbite/theme static files) |
| `src/templates/` | All HTML templates (Tailwind + Flowbite) |
| `.github/workflows/` | CI experiments, Neon branch tests, scheduled Stripe sync (currently manual-only) |
| `Dockerfile`, `railway.toml` | Container build and Railway deployment |

## Docs
- [Architecture](docs/ARCHITECTURE.md): apps, data model, checkout and sync flows, with diagrams
- [Status](docs/STATUS.md): what works, what is partial, what is missing
- [Setup](docs/SETUP.md): step-by-step local setup, Stripe, GitHub OAuth, Docker
- [Improvements](docs/IMPROVEMENTS.md): bugs and corrections found in the code, with fixes
- [Roadmap](docs/ROADMAP.md): next stages toward a production SaaS
- [Changelog](CHANGELOG.md): what changed in each tagged version
- [AGENTS.md](AGENTS.md): conventions and context for AI coding assistants working in this repo

> Learning project. Use Stripe **test** keys only until the items marked 🔴 in
> [IMPROVEMENTS.md](docs/IMPROVEMENTS.md) are fixed.
