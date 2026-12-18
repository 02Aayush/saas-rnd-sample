# AGENTS.md

Context and rules for AI coding assistants (and new contributors) working in this repository.
Read this first, then [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the full picture.

## What this project is
A Django 5 subscription SaaS starter: allauth sign-up/login (email + GitHub), Stripe Checkout
for plans, a billing page, and plan-based access control through Django groups/permissions.
Deployed as a Docker container on Railway with a Neon Postgres database.

## Repo map
```
saas-rnd-sample/
├── src/                       # Django root (run manage.py from here)
│   ├── cfehome/               # project package: settings.py, urls.py, demo views
│   ├── customers/             # Customer model + allauth signal handlers -> Stripe customer
│   ├── subscriptions/         # Subscription, SubscriptionPrice, UserSubscription, utils, commands
│   ├── checkouts/             # Stripe Checkout start/finalize views (no models)
│   ├── helpers/billing.py     # the ONLY module that talks to the Stripe SDK
│   ├── landing/ profiles/ visits/ commando/ auth/
│   ├── templates/             # all templates live here (TEMPLATES.DIRS), not in app folders
│   └── staticfiles/           # static source; vendors/ is downloaded by `vendor_pull` (git-ignored)
├── .github/workflows/         # all workflows are workflow_dispatch only right now
├── Dockerfile  railway.toml  requirements.txt
└── docs/                      # ARCHITECTURE, STATUS, SETUP, IMPROVEMENTS, ROADMAP
```

## Commands (run from `src/`, venv active)
| Task | Command |
|---|---|
| Dev server | `python manage.py runserver` |
| Migrations | `python manage.py makemigrations` then `python manage.py migrate` |
| Tests | `python manage.py test` |
| Download vendor CSS/JS | `python manage.py vendor_pull` |
| Copy plan permissions to groups | `python manage.py sync_permissions` |
| Refresh subscriptions from Stripe | `python manage.py sync_user_subs --day-start 0 --day-end 1` |
| Cancel Stripe subs not linked to a user | `python manage.py sync_user_subs --clear-dangling` |
| Static build | `python manage.py collectstatic --noinput` |

## Configuration
- All settings come from env vars via `python-decouple` (`config(...)`); real env vars override `.env`.
- Required with **no default**: `DJANGO_SECRET_KEY`, `DJANGO_DEBUG`, `GITHUB_CLIENT_ID`, `GITHUB_CLIENT_SECRET`.
  Missing any of them crashes startup, tests and CI.
- With `DJANGO_DEBUG=0`, HTTPS redirect, secure cookies and HSTS are on (`settings.py`, "Production security"). Set `SECURE_SSL_REDIRECT=0` only if a host health check cannot use HTTPS.
- `DATABASE_URL` unset → SQLite at `src/db.sqlite3`; set → Postgres via `dj-database-url`.
- `helpers/billing.py` raises at import if a `sk_test_` key is used while `DJANGO_DEBUG=0`,
  unless `STRIPE_TEST_OVERRIDE=1`.
- See `.env.example` for the full list. Never commit `.env` or `src/db_backup.json`.

## Architecture rules
1. **Stripe access goes through `helpers/billing.py` only.** Views, models and commands call
   its functions; do not import `stripe` anywhere else. Catch `helpers.billing.StripeError` for Stripe failures.
2. **Stripe objects are created in `Model.save()`**: `Customer` (after email confirmed),
   `Subscription` → Stripe Product, `SubscriptionPrice` → Stripe Price. Saving these models in
   tests or shells makes real Stripe API calls; mock `helpers.billing` in tests.
3. **Access control = groups.** `UserSubscription` `post_save` (`subscriptions/models.py`)
   sets the user's groups from the plan. Check access with `user.has_perm("subscriptions.<codename>")`
   using codenames in `SUBSCRIPTION_PERMISSIONS` (`basic`, `basic_ai`, `pro`, `advanced`).
4. **Subscription state is synced by polling**, not webhooks: the checkout success view and
   `sync_user_subs` copy status/period dates from Stripe. Keep `serilize_subscription_data()`
   as the single mapping from a Stripe subscription to model fields.
5. **Templates**: add new ones under `src/templates/<app>/`; extend `base.html`; Tailwind/Flowbite classes.
6. The local `auth` app clashes with the `django.contrib.auth` label, so it is **not** in
   `INSTALLED_APPS`; its views are legacy and unused (allauth handles auth). Same for `landing`
   and `checkouts`, which work only because they are imported directly in `cfehome/urls.py`.

## Coding conventions
- Python 3.12, Django 5.0. Function-based views (current style); keep new views consistent.
- Use `get_object_or_404` and specific exceptions (`Model.DoesNotExist`), not bare `except:`.
- Use `logging`, not `print`, in new code.
- Settings read with `config("NAME", default=..., cast=...)`; give non-secret settings a default.
- Model changes need a migration in the same change. Do not edit applied migrations.
- Keep existing typo'd names (`serilize_subscription_data`, `AllOW_CUSTOM_GROUPS`,
  `SubscriptionStatus.TRAILING`) unless doing a dedicated rename — they are referenced elsewhere.

## Testing
- Test coverage is almost zero; `commando/tests.py` asserts the DB is on Neon and fails locally.
- New features should come with `django.test.TestCase` tests and mocked Stripe calls
  (`unittest.mock.patch("helpers.billing.<fn>")`).
- CI test workflows (`2-…` to `5-…`) are manual; workflow 5 creates a throwaway Neon branch.

## Git and commits
- Branch from `main`, one feature/fix per branch, clear imperative commit messages.
- Commits are authored by the repository owner only. Do **not** add AI attribution,
  `Co-Authored-By` trailers, or "generated by" notes to commits, PRs, or docs.
- Before committing, make sure `.env`, `db.sqlite3`, `db_backup.json` and `staticfiles/vendors/` are not staged.

## Versioning
- Semantic version tags `vMAJOR.MINOR.PATCH` (annotated), pre-1.0 while not production-ready.
- Every release: add a section to `CHANGELOG.md`, update `docs/STATUS.md`, then tag with `git tag -a vX.Y.Z -m "..."` and `git push origin vX.Y.Z`.
- New feature → bump MINOR; bug/security fix only → bump PATCH.

## Known issues to keep in mind
See [docs/IMPROVEMENTS.md](docs/IMPROVEMENTS.md). The ones most likely to bite while working:
the `/protected/` page never unlocks, `/about/` and
`/hello-world/` render a template that does not exist, and `vendor_pull` downloads an HTML page
instead of `saas-theme.min.css`.
