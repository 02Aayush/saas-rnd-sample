# Setup & run (Windows, PowerShell)

Each step says **what** to run and **why**.

## 0. Prerequisites
- **Python 3.12** — matches the Dockerfile and CI.
- **Git**.
- A **Stripe** account in test mode (free) — <https://dashboard.stripe.com/test/apikeys>.
- A **GitHub OAuth app** — <https://github.com/settings/developers> → New OAuth App.
  Homepage `http://127.0.0.1:8000`, callback `http://127.0.0.1:8000/accounts/github/login/callback/`.
- Optional: a **Neon** Postgres database; without it the app uses SQLite.
- Optional: Gmail app password for SMTP (needed to receive verification emails).

## 1. Go to the project folder
```powershell
cd C:\Projects\SaaS\saas-rnd-sample
```

## 2. Create and activate a virtual environment
```powershell
python -m venv venv
```
```powershell
.\venv\Scripts\Activate.ps1
```
*Why:* isolates this project's pinned packages. If PowerShell blocks scripts:
```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

## 3. Install dependencies
```powershell
python -m pip install --upgrade pip
```
```powershell
pip install -r requirements.txt
```

## 4. Configure environment
```powershell
Copy-Item .env.example .env
```
Fill in `.env`:

| Variable | Value for local dev | Why |
|---|---|---|
| `DJANGO_SECRET_KEY` | any long random string | required, no default |
| `DJANGO_DEBUG` | `1` | required; also adds `localhost` to `ALLOWED_HOSTS` |
| `BASE_URL` | `http://127.0.0.1:8000` | used to build Stripe success/cancel URLs |
| `DATABASE_URL` | empty (SQLite) or Neon URL | Postgres in prod |
| `STRIPE_SECRET_KEY` | `sk_test_...` | test keys are refused when `DJANGO_DEBUG=0` |
| `GITHUB_CLIENT_ID` / `GITHUB_CLIENT_SECRET` | from your OAuth app | required, no default |
| `EMAIL_HOST_USER` / `EMAIL_HOST_PASSWORD` | Gmail + app password | verification mail |

Generate a secret key:
```powershell
python -c "import secrets; print(secrets.token_urlsafe(50))"
```
*Tip:* without SMTP, add `EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'`
locally so verification links print in the terminal (see IMPROVEMENTS, "make email backend configurable").

## 5. Download vendor static files
```powershell
cd src
```
```powershell
python manage.py vendor_pull
```
*Why:* Flowbite CSS/JS are not committed (`staticfiles/vendors` is git-ignored).
Note: the `saas-theme.min.css` URL currently points to a GitHub page, not the raw file — see IMPROVEMENTS.

## 6. Create the database and an admin user
```powershell
python manage.py migrate
```
```powershell
python manage.py createsuperuser
```

## 7. Run
```powershell
python manage.py runserver
```
Open <http://127.0.0.1:8000>.

## 8. Create plans (Stripe test mode)
1. Go to <http://127.0.0.1:8000/admin/> → Groups → create e.g. `basic`, `pro`.
2. Subscriptions → add a plan (name, subtitle, features one per line), pick its groups and permissions,
   add monthly and yearly prices inline, save. Product and prices appear in your Stripe test dashboard.
3. Copy plan permissions onto groups:
```powershell
python manage.py sync_permissions
```
4. Open `/pricing/`, choose a plan, sign up / log in, and pay with test card `4242 4242 4242 4242`,
   any future date, any CVC.
5. You land on `/accounts/billing/` with the plan shown.

## 9. Sync subscriptions manually
```powershell
python manage.py sync_user_subs --day-start 0 --day-end 30
```
```powershell
python manage.py sync_user_subs --clear-dangling
```

## 10. Run tests
```powershell
python manage.py test
```
`commando/tests.py` expects a Neon `DATABASE_URL` and fails on SQLite — expected until it is fixed.

## 11. Run with Docker (optional)
```powershell
docker build -t saas-rnd --build-arg DJANGO_SECRET_KEY=build-only-key .
```
```powershell
docker run --env-file .env -p 8000:8000 saas-rnd
```
With `DJANGO_DEBUG=0` you must use a host listed in `ALLOWED_HOSTS` and a live Stripe key
(or `STRIPE_TEST_OVERRIDE=1`). HTTPS redirect is also on, so for plain-HTTP local Docker add
`SECURE_SSL_REDIRECT=0` to the env file.

## Troubleshooting
| Symptom | Meaning / fix |
|---|---|
| `UndefinedValueError: DJANGO_SECRET_KEY / GITHUB_CLIENT_ID not found` | Missing in `.env`; these have no default. |
| `ValueError: Invalid stripe key for production environment` | `sk_test_` key with `DJANGO_DEBUG=0`; set `DJANGO_DEBUG=1` or `STRIPE_TEST_OVERRIDE=1`. |
| `DisallowedHost` | Host not in `ALLOWED_HOSTS`; locally keep `DJANGO_DEBUG=1`. |
| Never receive verification email | SMTP not configured; use console email backend locally. |
| `/checkout/start/` crashes with `RelatedObjectDoesNotExist: customer` | User created via `createsuperuser` has no `Customer`; create one in admin or sign up via the site. |
| Checkout redirects back to pricing | Price id missing from session, or price has no `stripe_id`. |
| `/about/` gives TemplateDoesNotExist | Known: `home.html` is missing. |
| Page unstyled | Run `vendor_pull`, check `staticfiles/vendors/`. |
