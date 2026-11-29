# Changelog

## 3.0.1 — 2026-11-29

- The app is listed in the module registry: its AppConfig sets `is_volkanos = True`, so django-munin's
  `GET /api/munin/v2/` reports it under the key `vault`. Before, the registry left it out although it was installed.
  Its label there and in the Django admin is "Payment Vault" (was "Django_Vault").
- Card lookups go through the customer: `payment_card/<code>/` (list, add, delete) resolves the vault by the
  customer FK, the same way `payment_card/` already did, instead of by the customer's e-mail address.
- The provider receives the client address resolved by the shared helper
  `django_utils.api.client_ip.get_client_ip` (host settings `REST_FRAMEWORK["NUM_PROXIES"]`, `CLIENT_IP_HEADER`,
  `CLIENT_IP_TRUSTED_PROXIES`) instead of the first `X-Forwarded-For` value; when that value is not a single valid address, `REMOTE_ADDR`. Requires `entirius-django-utils>=2.4.2`.

## 3.0.0 — 2026-10-12

- Keys verified by django-access when installed: the X-API-KEY routes check access tokens through
  `verify_api_key` (scope `vault.api` on the URL channel — a pinned token passes on its own
  channel only), never the legacy table; the refusal stays
  401 "Invalid api key". Without django-access nothing changes. `vault-generate-api-key` then refuses and
  names `access_token create`; the key admin becomes read-only.
- The legacy key admin states that keys come from `vault-generate-api-key` (a row added by hand is unreadable).
- The key admin shows only the last four characters of a key and no longer searches by key.
