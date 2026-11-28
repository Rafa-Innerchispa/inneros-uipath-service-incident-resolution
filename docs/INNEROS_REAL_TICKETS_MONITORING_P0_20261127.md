# P0 — Convert UiPath showcase into real InnerOS ticketing (2026-11-27)

## Verified source code facts
- Existing `api/webhook_server.py` accepts inbound request bodies and creates local workflow orchestration. When `INNEROS_WEBHOOK_SECRET` is absent, it currently permits `auth_optional_dev_mode`: **must be disabled before exposure**.
- Existing `connectors/pcdoctor_crm.py` uses a fixed `PC_DOCTOR_CLIENTS` demonstration dictionary. It must be replaced with an authenticated real client lookup, or use a safe monitor/service identity; do not present it as actual CRM integration.
- `connectors/inneros_router.py` previously hardcoded AMD online and capabilities active. New branch commit 8b0d841 now reports honest reachability (TCP is not inference-health).
- Bellini incident detector in `Rafa-Innerchispa/innerops-agentic-platform/platform/inneros_core_runtime/bellini_network_guardian.py` writes `bellini_incidents` MongoDB, has `_analyze_incidents`; align event IDs, alert delivery and recovery receipts with the canonical InnerOS incident lifecycle.
- Native Telegram integration exists at `platform/inneros_core_runtime/notifications/telegram_client.py`, with vault-backed token and owner chat ID.
- UiPath mission-control-v2 is currently a read-only visual showcase; not a live ticket feed.
- Existing Home Assistant and power events must be inspected on Intel before subscribing; do not invent entity IDs or trigger unsupported physical actions.

## Safe architecture
1. **Intel independent watchdog** (or separate HA/cloud probe for total Intel failure) monitors AMD health and other approved targets. At least two failed samples for P0, retries, single incident deduplication and persisted state. Health means actual fresh evidence; TCP-only ≠ working Qwen.
2. **Canonical ticket/event registry** in InnerOS. Prefer existing incident records; only one event_id/source_id, site, tenant, severity, observed_at, state transitions and evidence. Source adapters: Bellini MongoDB, HA energy sensors/entities, AMD watchdog, optional hosting/camera events. Do not use the prototype SQLite as permanent competing source of truth.
3. **Independent notification outbox** fans out Telegram (existing official bot/owner chat from vault), SMTP (current approved provider) and UiPath ingestion asynchronously with retries, idempotency and receipts. Telegram and email must work even when AMD/Qwen or UiPath Cloud are down.
4. **UiPath consumer** with signed/authenticated event intake, durable queue and correlation id; orchestration for diagnosis, proposal, Action Center HITL, approved limited remediation and evidence. No arbitrary filesystem actions on customer websites or DNS. Read-only monitoring first.
5. **Mission Control read-only ticket list** from an authenticated InnerOS API, not fake hardcoded statuses. Show active incidents, source, ticket id, real observed time, notification receipts, provider health, pending approval, timeline and historical data; be explicit when source is unreachable/stale.

## Activation requirements
- Before touching production: real host inventory, secret manager access, existing Telegram transport, real email transport, HA power events, Bellini source and active monitoring check. Show concrete evidence. Never assume a service is running from repo code.
- Urgent priority: detect AMD 1.5 loss from independent Intel, create one P0 ticket, send Telegram and email (verify delivery IDs), then recovery event. Avoid CPU-host watchdog deadlock. Independent channel required to detect total Intel outage.
- Then Bellini known gateway/NVR/AP alarm -> ticket -> Telegram/email -> resolution; then Home Assistant power outage -> same pipeline. Use synthetic faults only on isolated tests, mark synthetic.
- Harden webhook dev-mode auth (fail closed) before any public event entry.
- Repair UiPath OAuth invalid_client and demonstrate new real Job/Task correlation. If blocked, alerts still work; UiPath stays pending/retrying, no silent drop.
- QA: disconnect AMD or simulate NETWORK UNREACHABLE at Intel firewall in safely isolated probe without powering off valuable workloads. Ensure notification once, recovery once, delivery in both channels, Mongo incident visible and Mission Control reflects status. No real destructive tests.
- ACK with actual deployed host, systemd unit, test logs, incident ID, timestamps, Telegram delivery receipt, SMTP accepted ID, UiPath correlation and screenshots.
- Current ChatGPT session CANNOT reach RalfIA MCP (UNAVAILABLE) and cannot deploy or send Telegram. Code added in monitoring/ is not evidence of activation.
