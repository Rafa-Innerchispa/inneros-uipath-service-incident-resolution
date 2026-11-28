# Independent monitoring / tickets pilot (NOT DEPLOYED)
Runs on **Intel 1.4**, not on AMD. The ticket database is SQLite; each health transition is deduplicated by site/service. Durable delivery outbox fans out to Telegram, SMTP and an authenticated UiPath intake. **No external actions or auto-remediation**.

## Critical limitations
- This is source code, not a deployed daemon or proven Telegram delivery.
- Verify AMD's actual vLLM health endpoint and authentication; /health may not reflect model inference.
- The native InnerOS incident/ticketing service and notification adapter should be preferred; adapt this module into that canonical system rather than running a competing ticket database indefinitely.
- Bellini and home event URLs MUST come from their existing controllers and approved read-only capabilities, not invented URLs.
- Do not add service monitors until each probe can distinguish healthy vs missing data. A monitor running on Intel cannot detect Intel's own complete power failure; add independent watchdog/failover on a separate host.
- Outbox is at-least-once. A network timeout after remote accept can cause a duplicate remote delivery; implement end-to-end idempotency keyed by event_id for production.
- Configured UiPath intake endpoint must be authenticated and accept monitoring site identities (the current repository has a hardcoded CRM example list). Do not point this at the historical webhook until auth and schema are hardened.

## Activation prerequisites (manual review by local operator)
1. Confirm valid health targets from AMD and Intel; test each probe read-only.
2. Use an existing bot/channel and SMTP credentials from the InnerOS secret manager; do not put secrets in Git, chats, or files in the repo.
3. Set `INNEROS_ALERT_TELEGRAM_TOKEN`, `INNEROS_ALERT_TELEGRAM_CHAT_ID`, `INNEROS_ALERT_SMTP_HOST`, `INNEROS_ALERT_SMTP_USER`, `INNEROS_ALERT_SMTP_PASSWORD`, `INNEROS_ALERT_SMTP_PORT`, `INNEROS_ALERT_EMAIL_FROM`, `INNEROS_ALERT_EMAIL_TO` in an authorized service manager.
4. UiPath forwarding only once `INNEROS_UIPATH_INTAKE_URL` and `INNEROS_UIPATH_INTAKE_TOKEN` are configured and validated against a real authenticated source.
5. Run `python -m unittest discover -s tests -p test_incident_watchdog.py` from repo root.
6. Use systemd persistent service on Intel (user identity with least privilege), with restricted environment, restart and log rotation. Check live Telegram + email delivery and authenticated UiPath ingestion. Back up SQLite and ensure retention policy.
7. Verify AMD power-off causes one P0 ticket with delivery receipts; restoring AMD resolves the ticket. Also test Bellini and home signals when integrated.

## No production activation performed
A GitHub commit does not mean the monitor is running or tickets are being delivered.