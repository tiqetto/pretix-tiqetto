# Tiqetto Pretix Plugin

Tiqetto integration plugin for Pretix.

See the [changelog](CHANGELOG.md) for release notes.

## Setup

1. Install the plugin into the pretix Python environment: `pip install .` from this repository.
2. Apply pretix database migrations (`python manage.py migrate` in a pretix source checkout).
3. Restart pretix web and worker processes.

## Settings

### Control-panel SSO

To enable the plugin's OpenID Connect control-panel login, configure these in `pretix.cfg`:

- `PRETIX_TIQETTO_SSO_CLIENT_ID`, `PRETIX_TIQETTO_SSO_CLIENT_SECRET`
- `PRETIX_TIQETTO_SSO_AUTH_URL`, `PRETIX_TIQETTO_SSO_TOKEN_URL`, `PRETIX_TIQETTO_SSO_USERINFO_URL`
- `PRETIX_TIQETTO_SSO_STAFF_ROLE` (optional; defaults to `pretix_staff`)

This SSO configuration is separate from **Pay at entrance** receipt authorization.

### Event payment settings

- **Mobile Payment / Bank Transfer**: available for VES and USD. Configure at least one bank. Each bank needs a phone number or account number. Up to three banks and optional plain-text payment instructions are supported.
- **Pay at entrance**: no extra provider fields. Enable **Hide payment method** and share pretix's unlock link. The link controls visibility, not receipt authorization.

For bank evidence emails, open your pretix user notification settings and enable email for **Bank payment evidence submitted**.
You can enable it for all events or for a specific event.
Recipients need permission to view orders and must keep notifications enabled.
Each successful submission or update triggers a notification with order details and a link for staff review.
The order remains unpaid until staff confirm the payment.

## Features

- **Venezuelan bank payments**: customers submit the numeric reference, payment date, and sending/receiving banks. Staff review the evidence and confirm payment in pretix; there is no automatic verification.
- **Pay at entrance**: staff record cash, card-terminal, bank-transfer, mobile, PayPal, Binance, or other receipts on the order page. Only a verified customer whose email matches an active backend user with event `event.orders:write` permission can submit. Partial payments use pretix's normal payment flow.
- **Presale styling**: Satoshi is served from Fontshare's CDN for web pages. PDF rendering uses Pretix's fallback fonts; browsers need access to the CDN.

## License

This project is licensed under the [Apache License 2.0](LICENSE).
