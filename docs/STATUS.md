# Project status

Snapshot of what works today, based on the code on `main` at **v0.10.0** (see [CHANGELOG](../CHANGELOG.md)).

```mermaid
flowchart LR
    subgraph A["Accounts ✅"]
        A1[Email sign-up + verification] --> A2[GitHub OAuth] --> A3[Stripe customer on confirm]
    end
    subgraph B["Billing ⚠️"]
        B1[Plans/prices in admin → Stripe] --> B2[Pricing page] --> B3["Checkout ✅"] --> B4[Billing page, cancel, refresh]
    end
    subgraph C["Access ⚠️"]
        C1[Plan → groups/permissions] --> C2["Gated features ❌"]
    end
    subgraph D["Ops ⚠️"]
        D1[Docker + Railway] --> D2["CI / scheduler paused"] --> D3["Webhooks ❌"]
    end
    style A fill:#d5f5e3,stroke:#27ae60
    style B fill:#fef9e7,stroke:#f1c40f
    style C fill:#fef9e7,stroke:#f1c40f
    style D fill:#fef9e7,stroke:#f1c40f
```

## Feature checklist

| Area | Feature | Status | Where |
|---|---|---|---|
| Accounts | Sign-up / login by username or email | ✅ | allauth, `settings.py` |
| Accounts | Mandatory email verification | ✅ | `ACCOUNT_EMAIL_VERIFICATION = "mandatory"` |
| Accounts | GitHub OAuth | ✅ | `SOCIALACCOUNT_PROVIDERS` |
| Accounts | Styled auth pages | ✅ | `allauth_ui`, `templates/allauth/` |
| Customers | Stripe customer created after email confirmation | ✅ | `customers/models.py` |
| Plans | Plans and prices managed in Django admin, mirrored to Stripe | ✅ | `subscriptions/models.py`, `admin.py` |
| Plans | Monthly / yearly pricing page with features list | ✅ | `subscriptions/views.py`, `pricing.html` |
| Checkout | Stripe Checkout session | ✅ | `helpers/billing.py` (quantity bug fixed) |
| Checkout | Success handling, replaces old plan | ✅ | login required, checks payment status and customer ownership |
| Billing | Billing page, refresh from Stripe, cancel at period end | ✅ | `/accounts/billing/` |
| Billing | Upgrade / downgrade with proration | ❌ | new plan = new checkout + cancel old |
| Billing | Stripe Customer Portal / invoices | ❌ | — |
| Billing | Webhooks (payment failed, renewal, cancellation) | ❌ | polling only |
| Access | Plan → groups → permissions | ✅ | `user_sub_post_save`, `sync_permissions` |
| Access | Any feature actually gated by plan | ❌ | permission checks only printed in `profiles` |
| Site | Landing page (Flowbite) | ✅ | `landing/` |
| Site | Visit counter | ⚠️ | shown numbers are multiplied (`× 100,000`) — demo values |
| Site | `/about/`, `/hello-world/` | ❌ | template `home.html` does not exist → 500 |
| Site | `/protected/` code gate | ❌ | never unlocks (bug) |
| Static | `vendor_pull` | ⚠️ | Flowbite OK, theme CSS URL returns HTML |
| Deploy | Dockerfile + Railway | ✅ | `ENV` syntax fixed; secret not stored in image |
| CI | Django tests | ⚠️ | manual only; only test is Neon-specific |
| CI | Scheduled Stripe sync | ⚠️ | exists, cron commented out |
| Tests | Unit / integration tests | ❌ | none for billing, checkout, permissions |
| Docs | README, AGENTS, architecture, setup, changelog | ✅ | `docs/`, `CHANGELOG.md` |

**Overall:** the core SaaS loop (sign up → pay → plan stored → groups assigned) works end-to-end
in Stripe test mode. It is not production-ready: remaining billing issues, no webhooks, no
plan-gated product features, no tests, and some security gaps.

## Gaps

### Functional
- No real product behind the paywall — permissions exist but nothing checks them.
- No webhooks, so failed renewals, card updates and cancellations made in Stripe only show up
  after the next sync or manual refresh.
- No customer portal, invoices, plan change with proration, trials or coupons.
- Demo pages from the course (`/about/`, `/hello-world/`, `/protected/*`) are broken or unused.

### Billing correctness
- Stripe Product/Price metadata stores `id=None` (object not saved yet).
- Deleting a plan sets prices/user subs to `NULL` instead of protecting them.

### Security
- `src/db_backup.json` (users, password hashes, emails, sessions) was pushed to GitHub; now purged from all history, but passwords/sessions/keys it exposed still need rotating.

### Engineering
- Bare `except:` and `print()` used throughout; no logging config.
- `requests.get` without timeout in `downloaders.py`.
- Required env vars without defaults (`GITHUB_CLIENT_*`, `DJANGO_DEBUG`) break tests/CI.
- Hard-coded Railway hostname in `ALLOWED_HOSTS`.
- Unused deps in `requirements.txt` (`git-filter-repo`, `typeguard`, `PyJWT`/`oauthlib` are pulled by allauth anyway).
- Three apps (`auth`, `landing`, `checkouts`) not in `INSTALLED_APPS`.

Full list with file references and fixes: [IMPROVEMENTS.md](IMPROVEMENTS.md).
