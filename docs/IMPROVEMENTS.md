# Corrections & improvements

Issues found by reading the code, ordered by priority. Paths are relative to `src/` unless noted.

🔴 bug / security — fix first · 🟠 correctness / robustness · 🟡 cleanup / quality · ✅ fixed

## 🔴 Critical

| # | Issue | Where | Fix |
|---|---|---|---|
| 1 ✅ | ~~**Checkout charges quantity 2**~~ — every customer is billed twice the plan price. | `helpers/billing.py:90` | **Fixed:** `"quantity": 1`. |
| 2 ✅ | ~~**Database backup with user data pushed to GitHub**~~ — `db_backup.json` held 2 users (password hashes, emails), 40 session rows, admin log. | `src/db_backup.json`, `.gitignore` | **Fixed:** git-ignored and purged from all history with `git filter-repo` (force-pushed, tags re-created); an old hard-coded Stripe test key and the default `django-insecure-` key were scrubbed too. **Still to do by hand:** change the 2 users' passwords, clear `django_session` on prod, roll the Stripe test key in the Stripe dashboard, and make sure the production `DJANGO_SECRET_KEY` is not the old default key. Keep backups outside the repo. |
| 3 ✅ | ~~**Checkout success view is unauthenticated and unchecked**~~ — no `@login_required`, `session_id` may be `None` (→ 500), and it never verifies the Stripe customer belongs to `request.user`. | `checkouts/views.py:50` (`checkout_finalize_view`) | Add `@login_required`; return 400 if no `session_id`; check `checkout.customer == request.user.customer.stripe_id` and `checkout.status == "complete"`. **Fixed:** `@login_required`, 400 on missing/invalid `session_id`, requires checkout `status == "complete"` and the checkout customer to match `request.user.customer.stripe_id`; bare `except:` replaced and errors logged. Long term, still move this to a webhook (#16). |
| 4 ✅ | ~~**Dockerfile `ENV` lines are malformed**~~ — `ENV DJANGO_SECRET_KEY = ${...}` uses legacy syntax, so the value becomes `= <key>`; `ARG DJANGO_DEBUG = 0` has the same issue. The secret is also baked into an image layer. | `Dockerfile:47-52` | `ARG DJANGO_SECRET_KEY` / `ENV DJANGO_SECRET_KEY=${DJANGO_SECRET_KEY}` (no spaces), or better: pass a dummy key only for `collectstatic` (`RUN DJANGO_SECRET_KEY=build python manage.py collectstatic`) and inject the real one at runtime from Railway variables. **Fixed:** syntax corrected; the secret is now only a build `ARG` (not persisted with `ENV`), runtime value comes from Railway. |
| 5 ✅ | ~~**No production security settings**~~ | `cfehome/settings.py` | When `not DEBUG`: `CSRF_TRUSTED_ORIGINS = ["https://*.railway.app"]`, `SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")`, `SECURE_SSL_REDIRECT`, `SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE`, `SECURE_HSTS_SECONDS`. Run `python manage.py check --deploy`. **Fixed:** all of these are set when `DEBUG` is off; `CSRF_TRUSTED_ORIGINS`, `SECURE_SSL_REDIRECT`, `SECURE_HSTS_SECONDS` (default 3600) are env-configurable. HSTS subdomains/preload intentionally off (`*.railway.app` is shared) — the only remaining `check --deploy` warnings. |
| 6 ✅ | ~~**Workflow prints the database URL to logs**~~ | `.github/workflows/4-test-django-database-url.yaml` | **Fixed:** step removed; file renamed (was `… copy.yaml`). |
| 7 ✅ | ~~**User list exposes every account** to any logged-in user.~~ | `profiles/views.py` | **Fixed:** list requires the `auth.view_user` permission (403 otherwise); detail shows only your own profile unless you have that permission (404 otherwise). |

## 🟠 Correctness & robustness

| # | Issue | Where | Fix |
|---|---|---|---|
| 8 | `/protected/` never unlocks: stores the old value (`0`) instead of `1`. Also the access code `sv123` is hard-coded. | `cfehome/views.py:63-71` | `request.session["protected_page_allowed"] = 1` and re-read; move code to env, or delete this course demo. |
| 9 | `/about/` and `/hello-world/` render `home.html`, which does not exist → `TemplateDoesNotExist`. | `cfehome/views.py:42` | Create the template, point to an existing one, or remove the routes. |
| 10 | `vendor_pull` downloads the GitHub **HTML page** for `saas-theme.min.css` (`/blob/` URL), so the "theme" file is HTML. | `commando/management/commands/vendor_pull.py:10` | Use `https://raw.githubusercontent.com/codingforentrepreneurs/SaaS-Foundations/main/src/staticfiles/theme/saas-theme.min.css`, or commit the CSS / build Tailwind yourself. |
| 11 | Customer email check is always true: `email != "" or email is None`. | `customers/models.py:28` | `if email:` |
| 12 | Stripe metadata gets `id=None` because `save()` calls Stripe before the row exists. | `subscriptions/models.py:59`, `:134` | Call `super().save()` first, then create the Stripe object and save `stripe_id` with `update_fields`. |
| 13 | Saving models makes network calls (Stripe) inside `save()` — slow, untestable, and half-saved state on errors. | `customers/models.py`, `subscriptions/models.py` | Move to a service layer (`billing/services.py`) or a background task; wrap in `transaction.atomic` with clear error handling. |
| 14 | Bare `except:` swallows real errors (DB errors, typos) — 1 place left (the 4 in the finalize view were fixed in v0.10.0). | `checkouts/views.py:30` | Catch `SubscriptionPrice.DoesNotExist`; for Stripe use `helpers.billing.StripeError`. |
| 15 | `/checkout/start/` crashes for users without a `Customer` (e.g. `createsuperuser`) or without a confirmed email (`stripe_id` is `None`). | `checkouts/views.py` (`request.user.customer.stripe_id`) | `Customer.objects.get_or_create(user=...)`; create the Stripe customer on demand if missing. |
| 16 | No Stripe webhooks — renewals, failed payments, cancellations in Stripe are only seen after a sync. | — | Add `/webhooks/stripe/` with signature verification (`STRIPE_WEBHOOK_SECRET`) for `checkout.session.completed`, `customer.subscription.updated/deleted`, `invoice.payment_failed`. |
| 17 | `sync_user_subs` only refreshes `active/trialing` subs ending in a window; subs that went `past_due`/`canceled` outside the window stay stale. Errors on one user stop the whole run. | `subscriptions/utils.py`, `management/commands/sync_user_subs.py` | Per-user try/except + logging; separate job for non-active statuses; non-zero exit code on failure. |
| 18 | Plan deletion sets prices and user subscriptions to `NULL` (`SET_NULL`). | `subscriptions/models.py` | `on_delete=models.PROTECT`; deactivate plans with `active=False` instead of deleting. |
| 19 | Required settings without defaults break tests/CI: `GITHUB_CLIENT_ID/SECRET`, `DJANGO_DEBUG`. | `cfehome/settings.py:53`, `:233-234` | `config("DJANGO_DEBUG", cast=bool, default=False)`, `config("GITHUB_CLIENT_ID", default="")`. |
| 20 | `ALLOWED_HOSTS` hard-codes one Railway hostname. | `cfehome/settings.py:59` | Read from env: `config("ALLOWED_HOSTS", cast=Csv(), default="")`. |
| 21 | `EMAIL_BACKEND` is always SMTP, so local dev needs real SMTP credentials. | `cfehome/settings.py:21` | `config("EMAIL_BACKEND", default="django.core.mail.backends.console.EmailBackend" if DEBUG else smtp)`. |
| 22 | The only test asserts the DB is Neon — fails locally and tests nothing. | `commando/tests.py:9` | Replace with real tests (see Roadmap Stage 1). |
| 23 | `requests.get` has no timeout (build can hang). | `helpers/downloaders.py:11` | `requests.get(url, timeout=30)`. |
| 24 | Price display assumes USD; `stripe_price` uses `int(price * 100)` (ok for Decimal, but currency hard-coded). | `subscriptions/models.py` (`stripe_currency`) | Add a `currency` field if you plan other currencies. |

## 🟡 Cleanup & quality

| # | Issue | Where | Fix |
|---|---|---|---|
| 25 | `print()` debugging left in code (including at import time). | `helpers/downloaders.py:3`, `cfehome/views.py:18,41,78`, `subscriptions/views.py`, `auth/views.py` | Remove or switch to `logging`; add a `LOGGING` config. |
| 26 | Typos in identifiers: `serilize_subscription_data`, `AllOW_CUSTOM_GROUPS`, `SubscriptionStatus.TRAILING` (value is correct: `trialing`), `requiments` in a commit. | `helpers/billing.py`, `subscriptions/models.py:13,150` | Rename in one dedicated change. |
| 27 | Mutable default args `metadata={}`. | `helpers/billing.py` | `metadata=None` → `metadata or {}`. |
| 28 | Unused/legacy code: local `auth` app, `my_old_home_page_view`, empty `checkouts/models.py`, `customers/views.py`. App named `auth` clashes with `django.contrib.auth`. | `auth/`, `cfehome/views.py` | Delete legacy views; rename or remove the `auth` app. Add `landing`, `checkouts` to `INSTALLED_APPS` for consistency. |
| 29 | Landing page shows fake numbers (`visits × 100,000`). | `landing/views.py` | Fine for a demo; label it or use real metrics. |
| 30 | `PageVisits` writes one row on every landing hit and counts all rows each time. | `landing/views.py`, `cfehome/views.py` | Use analytics or a cached counter; add an index on `path` if kept. |
| 31 | Dependencies: `git-filter-repo` and `typeguard` are not used by the app; `gunicorn` is installed twice in Docker. | `requirements.txt`, `Dockerfile:45` | Move tools to `requirements-dev.txt`; drop the extra `pip install gunicorn`. |
| 32 | Docker image: `slim-bullseye` base (older Debian), installs Pillow/Cairo libs not used, runs as root. | `Dockerfile` | Use `python:3.12-slim-bookworm`, drop unused libs, add a non-root user, add `.dockerignore`. |
| 33 | Six numbered workflow files from tutorial steps, all manual. | `.github/workflows/` | Keep one `ci.yml` (lint + test on PR/push) and one `scheduled-sync.yml`; delete hello-world and duplicates. |
| 34 | No linting/formatting config. | repo root | Add `ruff` (lint + format) and `pre-commit`. |
| 35 ✅ | ~~Empty README, no `.env.example`~~ | repo root | **Fixed in v0.10.0.** Keep docs and `CHANGELOG.md` updated with each feature. |
| 36 | Django 5.0 is out of support. | `requirements.txt` | Upgrade to Django 5.2 LTS; re-run tests and `check --deploy`. |

## Suggested order
1. ~~#1, #3, #4, #6~~ — done.
2. #2 — commit the untrack, rotate passwords/sessions.
3. ~~#5~~ done; #19, #20, #21 — settings that make local dev and prod both work.
4. #8–#12, #14, #15 — correctness bugs.
5. #16 webhooks + #22 tests (Roadmap Stage 1–2).
6. Cleanup items as you touch each file.
