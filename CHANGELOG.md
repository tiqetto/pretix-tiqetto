# Changelog

## Unreleased

## v0.2.0

### Added

- Staff email notifications for new and updated bank payment evidence, with order details and a link for review.
  Recipients must enable "Bank payment evidence submitted" in their pretix notification settings.

## v0.1.0

Initial release.

### Added

- Venezuelan mobile payments and bank transfers for orders in VES and USD.
- Payment evidence forms with a numeric reference, payment date, and sending and receiving banks.
- Manual payment review and confirmation by staff.
- Configuration for up to three receiving banks, with phone numbers, account numbers, and optional payment instructions.
- Pay-at-entrance receipts for cash, card terminals, bank transfers, mobile payments, PayPal, Binance, and other methods.
- Receipt authorization for verified customers whose email matches an active backend user with permission to modify event orders.
- Partial payments through the standard pretix payment flow.
- OpenID Connect single sign-on for the pretix control panel.
- Presale styling with the Satoshi font and fallback fonts for PDF output.
- Spanish translations.
