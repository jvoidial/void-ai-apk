# Payments and entitlements plan

Status: design only. Payments are not enabled in the current build. This page
is not legal, tax, or accounting advice.

The goal is a small access fee for VOIDAI BOT and VOIDASI GPT without coupling
the price or the payment provider to a mobile binary. The server must remain the
source of truth for entitlement.

## Product model

Decide these before writing code:

- One-time access or recurring subscription. A one-time fee needs a defined
  access period and an upgrade path. A subscription needs cancellation,
  dunning, and failed-payment handling.
- Separate products or one bundle. `VOIDAI`, `VOIDAI BOT`, and `VOIDASI GPT`
  can be separate entitlements, or one purchase can unlock all three.
- Existing users. Grandfather them, give a free period, or require a purchase.
  This choice decides whether older app versions keep working.
- Currency. Use separate Stripe Prices for USD and GBP. Do not derive one from
  the other at checkout.

A $1 / £1 price is technically possible. Check the real net after card fees,
VAT/sales tax, refunds, chargebacks, and app-store commission. A fixed per-order
fee can consume a large share of a very small charge.

## Platform rules

This is the part that decides the architecture:

| Surface | Likely billing path | Constraint |
|---|---|---|
| Web, desktop, CLI | Stripe Checkout or Payment Links | Simplest. Stripe hosts the card form. |
| Android app | Google Play Billing for in-app digital access | Google Play payments policy usually requires Play Billing for digital content. |
| iOS app | Apple In-App Purchase for in-app digital access | App Store rules usually require IAP for digital content. External purchase links are limited and region-specific. |
| Shared Worker | Entitlement API | Must validate store receipts or Stripe webhooks, never trust the client. |

Do not add a Stripe card form inside the Android or iOS app until the store
policy position is confirmed. A web checkout that the app merely opens can still
be treated as an in-app purchase. Get this reviewed before shipping.

If the apps are distributed outside the stores, or if a store exception applies,
Stripe Checkout may be usable. That is a policy and legal decision, not only a
code decision.

## Stripe vs Stripe Connect / OAuth

For a simple access fee paid to one operator, use a normal Stripe account with
Checkout and webhooks. You do not need Stripe Connect or OAuth.

Stripe Connect is for marketplaces and platforms that split money between
connected accounts. Use it only if other people will receive payouts through
VOIDAI. GitHub OAuth is already used for sign-in and is unrelated to payments.

## Recommended server design

Add these only after the product model is agreed:

- `POST /billing/checkout` - authenticated; creates a Stripe Checkout Session
  for the selected product and currency; returns the hosted URL.
- `POST /billing/webhook` - verifies `Stripe-Signature`; handles
  `checkout.session.completed`, subscription updates, refunds, and disputes.
  Store the Stripe event id and ignore duplicates.
- `GET /billing/status` - returns the caller's entitlement and expiry.
- `POST /billing/portal` - optional; creates a Stripe Customer Portal session
  for subscriptions.

Suggested Supabase tables:

```sql
create table if not exists public.voidai_entitlements (
  user_id text not null,
  product text not null,
  status text not null,
  provider text not null,
  provider_customer_id text,
  provider_subscription_id text,
  current_period_end timestamptz,
  updated_at timestamptz not null default now(),
  primary key (user_id, product)
);

create table if not exists public.voidai_billing_events (
  event_id text primary key,
  event_type text not null,
  received_at timestamptz not null default now()
);
```

Keep both tables closed to anon and authenticated roles. The Worker writes with
the service-role key. Clients read entitlement only through the Worker.

## Client flow

1. Sign in and call `GET /billing/status`.
2. If entitlement is active, open the app.
3. If not, show a paywall with the server-provided price and terms link.
4. Web/desktop: open the Stripe Checkout URL.
5. Mobile: use the store billing flow if the store requires it.
6. On return, poll `GET /billing/status` until active or cancelled.
7. Cache the last status for a short offline grace period.

Never put a Stripe secret key, webhook secret, or store service key in the app.
The publishable key is public; the secret keys stay in the Worker environment.

## Release and version strategy

Use a server-side entitlement check plus remote configuration. Do not hardcode a
price or a product id in the shared UI.

- `payments_enabled` remote flag. Off means the app behaves as it does today.
- `product_id`, `price_display`, `terms_url`, and `checkout_url` come from the
  server, not the binary.
- Old versions without the paywall continue to work while the flag is off. If
  the flag is turned on, decide whether old versions are grandfathered or
  blocked with an update prompt.
- Mobile store billing needs new builds with Google Play Billing or StoreKit.
  There is no server-only way to add in-app purchase to an already shipped
  binary.
- Keep `com.voidai.app`, `com.voidai.bot`, and the iOS bundle ids distinct.
  Use separate store products for each paid product.
- Add the paywall to the next release only after test-mode checkout, webhook
  replay, refund, chargeback, expiry, and offline paths pass.

## Legal and tax checklist

- Update `docs/TERMS.md` with price, billing period, renewal, cancellation,
  refunds, and access termination.
- Update `docs/PRIVACY.md` with Stripe, Apple, or Google as payment processors.
- Publish the legal entity, business address, and VAT/tax details.
- Charge VAT/sales tax where required. Stripe Tax can calculate it, but the
  operator remains responsible for registration and filing.
- Provide a clear refund policy and a support contact.
- Keep the free/paid feature boundary accurate. Do not advertise a feature that
  is not in the paid build.
- Check Stripe's restricted-business and acceptable-use rules for the actual
  product, and the current app-store payment policies.

## Test plan

- Checkout session creation for USD and GBP.
- Webhook signature rejection for a bad signature.
- Duplicate webhook delivery is idempotent.
- Refund and chargeback revoke access.
- Subscription cancellation and failed payment revoke or grace access.
- One product does not unlock a different product.
- A client cannot grant itself entitlement.
- Offline grace expires.
- Old app version behavior with the flag off and on.
- No Stripe or store secret appears in logs, source, or release assets.

## Decisions needed

1. One-time fee or subscription?
2. Is VOIDAI BOT a separate purchase from VOIDASI GPT?
3. Which surfaces must charge: web, desktop, Android, iOS, or all?
4. Merchant/legal entity, country, and VAT position.
5. Are existing users grandfathered?
6. Refund and cancellation policy.
7. Stripe test account and store developer accounts.

Until those are answered, the safe change is documentation and a disabled
entitlement flag, not a live payment integration.
