# Roadmap — from course project to production SaaS

Each stage builds on the previous one. Do one feature per branch / PR and tick items off in
[STATUS.md](STATUS.md) as they land.

```mermaid
flowchart LR
    S1[Stage 1<br/>Fix & stabilise] --> S2[Stage 2<br/>Reliable billing]
    S2 --> S3[Stage 3<br/>Real product<br/>behind the paywall]
    S3 --> S4[Stage 4<br/>Production<br/>engineering]
    S4 --> S5[Stage 5<br/>Growth &<br/>scale]
```

## Stage 1 — Fix & stabilise
*Skill: debugging, testing, safe config.*
- ~~Checkout quantity, success-view auth, Dockerfile `ENV`, workflow secret echo~~ (done).
- ~~Production security settings (#5), user list exposure (#7)~~ (done) — all 🔴 items are closed except purging `db_backup.json` from git history (#2, optional).
- Commit the `db_backup.json` untrack; rotate affected passwords and sessions.
- Env-driven settings with safe defaults (`ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`, email backend, debug).
- Fix or delete the broken demo pages (`/about/`, `/hello-world/`, `/protected/*`) and the legacy `auth` app.
- Fix `vendor_pull` theme URL (or switch to a Tailwind build step).
- Tests with mocked Stripe:
  - `Customer` created on sign-up; Stripe customer created on email confirm.
  - Pricing page shows only featured prices per interval.
  - Checkout start redirects to Stripe URL; finalize creates/updates `UserSubscription`, cancels old sub.
  - `user_sub_post_save` group logic (both `AllOW_CUSTOM_GROUPS` branches).
  - `sync_user_subs` and `clear_dangling_subscriptions`.
- One `ci.yml`: ruff + `manage.py check --deploy` + tests on every push/PR (SQLite or Postgres service container).

## Stage 2 — Reliable billing
*Skill: payments done right.*
- **Stripe webhooks** endpoint with signature verification; handle `checkout.session.completed`,
  `customer.subscription.created/updated/deleted`, `invoice.paid`, `invoice.payment_failed`. Make handlers idempotent (store processed event ids).
- Move Stripe calls out of `Model.save()` into a `billing` service layer.
- **Stripe Customer Portal** for card updates, invoices and cancellations.
- Plan changes with proration (`stripe.Subscription.modify` with new price) instead of cancel + new checkout.
- Free trials, coupons / promotion codes, tax (Stripe Tax) if selling internationally.
- Dunning: email + banner when `past_due`; restrict access when `unpaid`/`canceled`.
- Re-enable the scheduled sync as a safety net, not the main mechanism.

## Stage 3 — A real product behind the paywall
*Skill: authorisation design.*
- Decide what each plan unlocks (`basic`, `basic_ai`, `pro`, `advanced`) and build at least one feature per tier.
- Reusable gate: `@permission_required("subscriptions.pro")` / mixin, plus a template tag to show upgrade prompts.
- Usage limits / metering (e.g. N AI calls per month) with Stripe usage-based billing if needed.
- User dashboard: current plan, usage, renewal date, upgrade/downgrade buttons.
- Teams / organisations (seat-based plans) — this is where `quantity` > 1 becomes intentional.

## Stage 4 — Production engineering
*Skill: operations.*
```
src/
  config/            # settings split: base.py, dev.py, prod.py
  billing/           # stripe client, services, webhooks
  accounts/          # customers + profiles
  subscriptions/     # plans, entitlements
  core/              # landing, shared templates, utils
tests/
```
- Upgrade to Django 5.2 LTS; pin with `pip-tools` or `uv` lock file.
- Structured logging + error tracking (Sentry); health check endpoint for Railway.
- Background jobs (Celery/RQ or Django-Q) for emails, Stripe sync and webhooks retries.
- Static/media on object storage (S3/R2) + CDN; WhiteNoise stays for static if simple.
- Docker: non-root user, `.dockerignore`, multi-stage build, migrations as a release step.
- Neon branch per PR (workflow 5 pattern) for preview environments.
- Backups via Neon point-in-time restore — never JSON dumps in the repo.
- Security: rate limiting on auth, 2FA (allauth MFA), `check --deploy` clean, dependency scanning (Dependabot).

## Stage 5 — Growth & scale
*Skill: running a SaaS business.*
- Analytics (Plausible/PostHog) instead of `PageVisits`; conversion funnel landing → pricing → checkout.
- Transactional email provider (Postmark/Resend/SES) with templates.
- Admin dashboard: MRR, churn, active subs (from Stripe data).
- REST/GraphQL API (DRF) with API keys per plan.
- Multi-currency pricing, localisation.
- Marketing pages, docs, blog; SEO meta tags.

## Portfolio tips
- README with screenshots/GIF of the sign-up → checkout → billing flow.
- Short ADRs (e.g. "webhooks vs polling", "groups vs custom entitlement table").
- Show test coverage and CI badge.
