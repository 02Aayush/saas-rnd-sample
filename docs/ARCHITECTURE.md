# Architecture — SaaS Foundations (Django + Stripe)

## 1. What this project is

A subscription web app skeleton. Visitors see a landing page and a pricing page, sign up
(email with mandatory verification, or GitHub OAuth), pay for a plan through **Stripe Checkout**,
and get access rights that depend on the plan. Stripe is the source of truth for billing; Django
keeps a local copy of each user's subscription and turns it into **groups and permissions**.

| Concern | Handled by |
|---|---|
| Accounts, login, email verification, GitHub OAuth | `django-allauth` + `allauth-ui` |
| Billing customer | `customers.Customer` → Stripe Customer |
| Plans and prices | `subscriptions.Subscription` → Stripe Product, `SubscriptionPrice` → Stripe Price |
| Payment | Stripe Checkout (hosted page), `checkouts` views |
| Who has which plan | `subscriptions.UserSubscription` |
| Access control | Django `Group` + `Permission`, set by a `post_save` signal |
| Keeping state fresh | `sync_user_subs` command (scheduled GitHub Action) + manual "refresh" button |

## 2. System context

```mermaid
flowchart LR
    U([User browser]) -- HTTPS --> APP[Django app<br/>Gunicorn + WhiteNoise<br/>Railway container]
    APP <-- SQL --> DB[(Postgres<br/>Neon)]
    APP -- API: customers, products,<br/>prices, checkout, subscriptions --> ST[(Stripe)]
    U -- redirected to pay --> ST
    ST -- success_url ?session_id= --> APP
    APP -- OAuth --> GH[(GitHub)]
    APP -- SMTP: verification mail --> SMTP[(Gmail SMTP)]
    GA[[GitHub Actions<br/>scheduled worker]] -- manage.py sync_user_subs --> DB
    GA -- read/cancel subs --> ST
```

## 3. Django apps

```mermaid
flowchart TB
    subgraph project["cfehome (project)"]
        SET[settings.py] --- URL[urls.py] --- DV[views.py<br/>about, protected demos]
    end
    subgraph domain["Domain apps"]
        CU[customers]
        SU[subscriptions]
        CH[checkouts]
    end
    subgraph site["Site apps"]
        LA[landing]
        PR[profiles]
        VI[visits]
    end
    subgraph infra["Support"]
        HE[helpers<br/>billing · date_utils · numbers · downloaders]
        CO[commando<br/>vendor_pull]
        AU[auth<br/>legacy, unused]
    end
    CH --> SU
    CH --> HE
    SU --> HE
    CU --> HE
    SU --> CU
    LA --> VI
    DV --> VI
    CO --> HE
```

| App | In `INSTALLED_APPS` | Models | Notes |
|---|---|---|---|
| `customers` | ✅ | `Customer` | allauth signals create it at sign-up and create the Stripe customer when the email is confirmed |
| `subscriptions` | ✅ | `Subscription`, `SubscriptionPrice`, `UserSubscription` | Admin inline for prices; 2 management commands |
| `checkouts` | ❌ | — | Views only, imported in `urls.py` |
| `landing` | ❌ | — | Landing page; counts visits |
| `profiles` | ✅ | — | List of users, profile detail |
| `visits` | ✅ | `PageVisits` | One row per page view |
| `commando` | ✅ | — | `vendor_pull` command |
| `auth` | ❌ | — | Hand-written login/register views from early lessons; replaced by allauth |

## 4. Data model

```mermaid
erDiagram
    USER ||--|| CUSTOMER : "has (1:1)"
    USER ||--o| USER_SUBSCRIPTION : "has (1:1)"
    SUBSCRIPTION ||--o{ SUBSCRIPTION_PRICE : "priced as"
    SUBSCRIPTION ||--o{ USER_SUBSCRIPTION : "chosen in"
    SUBSCRIPTION }o--o{ GROUP : grants
    SUBSCRIPTION }o--o{ PERMISSION : grants
    GROUP }o--o{ PERMISSION : has
    USER }o--o{ GROUP : "member of"

    CUSTOMER {
        string stripe_id "Stripe cus_..."
        email init_email
        bool init_email_confirmed
    }
    SUBSCRIPTION {
        string name
        text subtitle
        text features "one per line"
        bool active
        bool featured
        int order
        string stripe_id "Stripe prod_..."
    }
    SUBSCRIPTION_PRICE {
        string interval "month | year"
        decimal price
        bool featured
        int order
        string stripe_id "Stripe price_..."
    }
    USER_SUBSCRIPTION {
        string stripe_id "Stripe sub_..."
        string status "active, trialing, canceled..."
        datetime original_period_start
        datetime current_period_start
        datetime current_period_end
        bool cancel_at_period_end
        bool user_cancel
        bool active
    }
    PAGE_VISITS {
        text path
        datetime timestamp
    }
```

**Stripe objects are created inside `save()`:**

| Model | Creates on first save | Condition |
|---|---|---|
| `Customer` | Stripe Customer | `init_email_confirmed` is true and no `stripe_id` yet |
| `Subscription` | Stripe Product | no `stripe_id` yet |
| `SubscriptionPrice` | Stripe Price (recurring, USD, `price × 100` cents) | linked plan has a `stripe_id`; also un-features other prices of the same plan + interval |

## 5. Sign-up → Stripe customer

```mermaid
sequenceDiagram
    autonumber
    actor U as User
    participant AA as allauth
    participant C as customers (signals)
    participant B as helpers.billing
    participant S as Stripe

    U->>AA: Sign up (username, email, password) or GitHub
    AA-->>C: user_signed_up
    C->>C: Customer.create(init_email, confirmed=False)
    AA->>U: verification email (mandatory)
    U->>AA: clicks link
    AA-->>C: email_confirmed
    C->>C: confirmed=True, save()
    C->>B: create_customer(email, metadata{user_id, username})
    B->>S: Customer.create
    S-->>C: cus_... stored in Customer.stripe_id
```

## 6. Checkout flow

```mermaid
sequenceDiagram
    autonumber
    actor U as User
    participant P as /pricing/
    participant CO as checkouts views
    participant B as helpers.billing
    participant S as Stripe
    participant DB as DB

    U->>P: pick plan (monthly / yearly tab)
    P->>CO: /checkout/sub-price/<price_id>/
    CO->>CO: store price_id in session
    CO->>CO: /checkout/start/ (login required)
    CO->>B: start_checkout_session(customer, price, success_url, cancel_url)
    B->>S: checkout.Session.create(mode=subscription)
    S-->>U: redirect to hosted checkout
    U->>S: pays
    S-->>CO: /checkout/success/?session_id=cs_...
    CO->>B: get_checkout_customer_plan(session_id)
    B->>S: retrieve Session + Subscription
    CO->>CO: require status=complete and customer == request.user
    CO->>DB: find Subscription by price id, User by customer id
    alt user already had a subscription
        CO->>B: cancel old Stripe sub (if different)
        CO->>DB: update UserSubscription
    else first subscription
        CO->>DB: create UserSubscription
    end
    DB-->>DB: post_save → user.groups updated
```

## 7. Access control

`UserSubscription` `post_save` → `user_sub_post_save()`:

1. Take the groups of the user's current plan.
2. With `AllOW_CUSTOM_GROUPS = True` (current setting): remove groups that belong to **other** active
   plans, keep any custom groups, add the current plan's groups.
3. `sync_permissions` command copies each plan's permissions onto its groups (`group.permissions.set(...)`).

Views then check `user.has_perm("subscriptions.basic" | "basic_ai" | "pro" | "advanced")`.
Today only `profiles.detail` prints these checks; no view is actually gated by plan yet.

## 8. Keeping subscriptions in sync

There are **no Stripe webhooks**. State is pulled from Stripe:

| Trigger | Code | What it does |
|---|---|---|
| Checkout success | `checkout_finalize_view` | Creates/updates `UserSubscription` |
| "Refresh" button on `/accounts/billing/` | `refresh_active_user_subscriptions(user_ids=[me])` | Re-reads the user's sub from Stripe |
| Cancel button | `cancel_subscription(..., cancel_at_period_end=True)` | Cancels at period end |
| Scheduled worker (Mon/Wed 05:30 UTC) | `sync_user_subs --day-start 0 --day-end 1` | Refreshes active subs ending today–tomorrow |
| Scheduled worker (1st of month 04:00) | `sync_user_subs --clear-dangling` | Cancels active Stripe subs not linked to any `UserSubscription` |

The schedules exist in `.github/workflows/6-scheduled-production-worker.yaml` but are commented out,
so currently they run only on manual dispatch.

## 9. URL map

| URL | View | Auth |
|---|---|---|
| `/` | `landing_page_view` | public |
| `/pricing/`, `/pricing/<month\|year>/` | `subscription_price_view` | public |
| `/checkout/sub-price/<id>/` | stores price in session | public |
| `/checkout/start/` | create Stripe session | login |
| `/checkout/success/` | finalize (checks payment + owner) | login |
| `/accounts/…` | allauth | — |
| `/accounts/billing/`, `/accounts/billing/cancel/` | billing details / cancel | login |
| `/profiles/`, `/profiles/<username>/` | user list / detail | list: `auth.view_user`; detail: owner or `auth.view_user` |
| `/protected/`, `/protected/user-only/`, `/protected/staff-only/` | demo gates | code / login / staff |
| `/about/`, `/hello-world/` | demo page with visit stats | public (template missing) |
| `/admin/` | Django admin | staff |

## 10. Build and deployment

```mermaid
flowchart LR
    G[git push main] --> R[Railway<br/>watches src/**, Dockerfile,<br/>requirements.txt]
    R --> D[Docker build<br/>python:3.12-slim]
    D --> V[vendor_pull<br/>collectstatic → local-cdn/]
    V --> RUN[container start:<br/>paracord_runner.sh]
    RUN --> M[migrate --no-input]
    M --> GU[gunicorn cfehome.wsgi<br/>on $PORT]
    GU --> W[WhiteNoise serves static]
    GU --> N[(Neon Postgres)]
```

## 11. CI workflows

| File | Purpose | Trigger |
|---|---|---|
| `1-hello-world.yaml` | Smoke test | manual |
| `2-test-django-basics.yaml` | `manage.py test` | manual |
| `3-test-django-env-vars.yaml` | Tests with generated secret key | manual |
| `4-test-django-database-url.yaml` | Tests against Neon via secret URL | manual |
| `5-neon-db-branch-django-tests.yaml` | Creates a temporary Neon branch from `production`, migrates, tests, deletes it | manual |
| `6-scheduled-production-worker.yaml` | Stripe sync jobs against production DB | manual (cron commented out) |

## 12. Key numbers

| Item | Value |
|---|---|
| Django / Python | 5.0.14 / 3.12 |
| Apps (own) | 10 (7 installed) |
| Models (own) | 5 |
| Migrations | 22 in `subscriptions`, 2 in `customers`, 2 in `visits` |
| Plans / prices in last DB backup | 3 / 8 |
| Plan permissions | `basic`, `basic_ai`, `pro`, `advanced` |
| Currency | USD only |
