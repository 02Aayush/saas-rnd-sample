# Changelog

All notable changes, grouped by tagged version. Versions follow [Semantic Versioning](https://semver.org/);
the project stays below 1.0.0 until it is production-ready (see [docs/ROADMAP.md](docs/ROADMAP.md)).
Older versions were tagged afterwards on the commit that completed each milestone.

## [v0.10.0] — 2026-12-18 · Security fixes and documentation
### Fixed
- Stripe Checkout charged quantity 2; now 1.
- Checkout success view: requires login; rejects missing/invalid session ids, unpaid checkouts and checkouts belonging to another customer; specific exceptions and logging instead of bare `except:`.
- Dockerfile `ENV`/`ARG` syntax; `DJANGO_SECRET_KEY` is a build arg only and no longer stored in the image.
- CI workflow 4 no longer prints `DATABASE_URL`; file renamed to `4-test-django-database-url.yaml`.
### Security
- Production settings when `DEBUG` is off: HTTPS redirect, secure cookies, HSTS (env-configurable), `CSRF_TRUSTED_ORIGINS`, nosniff, referrer policy.
- `/profiles/` list requires `auth.view_user`; profile detail limited to the owner or that permission.
- `src/db_backup.json` (user/session data) is git-ignored and was purged from the entire git history (history rewritten 2026-12-18; all tags re-created). A hard-coded Stripe test key and the default Django dev key were also scrubbed from old commits.
### Added
- `README.md`, `AGENTS.md`, `.env.example`, `CHANGELOG.md`, `docs/` (architecture, status, setup, improvements, roadmap).

## [v0.9.0] — 2026-05-29 · Landing page
- Flowbite landing page (hero, features, proof) and SaaS theme for missing Tailwind classes.
- GitHub Actions push/schedule triggers paused; requirements updated.

## [v0.8.0] — 2026-05-20 · CI/CD with GitHub Actions
- Workflows: hello world, Django tests, env vars/secrets, Neon database URL, temporary Neon branch per test run.
- Scheduled production worker for Stripe subscription sync; migrate step; `STRIPE_TEST_OVERRIDE`.

## [v0.7.0] — 2026-05-18 · Subscription management
- Billing page with refresh and cancel-at-period-end.
- `sync_user_subs` command (date-range refresh, `--clear-dangling`).
- Custom `UserSubscription` QuerySet/Manager with date filters.

## [v0.6.0] — 2026-04-28 · Stripe Checkout and user subscriptions
- Monthly/yearly pricing toggle and session-based checkout.
- Checkout finalize view creates/updates `UserSubscription` and auto-cancels the previous plan.
- Billing period dates and subscription status stored locally.

## [v0.5.0] — 2026-04-07 · Stripe plans and pricing
- Stripe customer created via allauth email-confirmed signal.
- `Subscription` → Stripe Product, `SubscriptionPrice` → Stripe Price; featured and ordered pricing page.

## [v0.4.0] — 2026-03-22 · Permissions and plans
- Login/staff decorators, user permissions, `PageVisits` rename.
- Groups and permissions linked to subscription plans; user groups synced from their subscription.

## [v0.3.0] — 2026-03-09 · Authentication
- django-allauth with mandatory email verification and GitHub login; navbar.

## [v0.2.0] — 2026-03-01 · Configuration and Postgres
- python-decouple settings, Neon serverless Postgres, Docker env for secret key and debug.

## [v0.1.0] — 2026-01-17 · First deploy
- Django project, Dockerfile and Railway deployment.

[v0.10.0]: https://github.com/02Aayush/saas-rnd-sample/compare/v0.9.0...v0.10.0
[v0.9.0]: https://github.com/02Aayush/saas-rnd-sample/compare/v0.8.0...v0.9.0
[v0.8.0]: https://github.com/02Aayush/saas-rnd-sample/compare/v0.7.0...v0.8.0
[v0.7.0]: https://github.com/02Aayush/saas-rnd-sample/compare/v0.6.0...v0.7.0
[v0.6.0]: https://github.com/02Aayush/saas-rnd-sample/compare/v0.5.0...v0.6.0
[v0.5.0]: https://github.com/02Aayush/saas-rnd-sample/compare/v0.4.0...v0.5.0
[v0.4.0]: https://github.com/02Aayush/saas-rnd-sample/compare/v0.3.0...v0.4.0
[v0.3.0]: https://github.com/02Aayush/saas-rnd-sample/compare/v0.2.0...v0.3.0
[v0.2.0]: https://github.com/02Aayush/saas-rnd-sample/compare/v0.1.0...v0.2.0
[v0.1.0]: https://github.com/02Aayush/saas-rnd-sample/releases/tag/v0.1.0
