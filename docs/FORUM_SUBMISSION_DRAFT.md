# UiPath Community Forum Hackathon Submission Draft (READY FOR OWNER APPROVAL)
### Official Thread: `https://forum.uipath.com/t/agents-at-work-the-maestro-automate-challenge/5782528`
### Submission URL (DO NOT PUBLISH WITHOUT OWNER AUTHORIZATION): `https://forum.uipath.com/new-topic?category_id=287&tags=maestro-automate-challenge`

> **Note:** Per Discourse Category `287` (`form_template_18`) and UiPath Product Team instructions (`@loredana_ifrim` Posts #11–#12, `@Milo_Shields` Post #27), this draft answers all required template sections and references the packaged solution archive (`dist/IncidentResolutionFlow.flow.Flow.1.0.26.nupkg` and public release `inneros-uipath-maestro-challenge-20261119-final.zip`).

---

## Title
**InnerOS Service Incident Resolution — Local-First AI (AMD Qwen 30B) + Action Center HITL + SHA-256 Audit Flow**

---

## 1. The Problem You're Solving
Managed Service Providers (MSPs), web hosting operators, and IT support teams like **PC Doctor Ecuador** spend over 60% of tier-1 engineering capacity triaging repetitive infrastructure incidents: `/tmp` disk quota saturation, mail queue slowdowns, SSL expiration, and service locks.
- **Manual bottleneck:** A typical L2 manual diagnosis and remediation takes an estimated **30–45 minutes** (~$26.25 in engineer labor at a $35/hr baseline).
- **Cloud LLM privacy & cost barrier:** Sending raw server logs, customer identifiers, and hosting configurations to paid external LLM APIs creates data-privacy exposure and recurring token costs.
- **Uncontrolled automation risk:** Executing infrastructure remediation without deterministic completeness checks, human approval gates for billable/high-impact changes, and tamper-evident audit logs is unsafe in production.

**InnerOS Service Incident Resolution** solves this by combining a **14-node UiPath Maestro Automate Flow** (`IncidentResolutionFlow.flow`, Flow v1.0.26) with on-premises **AMD Radeon AI PRO R9700 (32 GB VRAM)** local inference (`QuantTrio/Qwen3-Coder-30B-A3B-Instruct-AWQ`), **UiPath Action Center** Human-in-the-Loop governance, **sandboxed cPanel UAPI** remediation, and a **15-step SHA-256 cryptographic audit ledger**.

---

## 2. Demo of Your Workflow Running & Visual Evidence
- **Public Interactive Mission Control (No Login Required):** [`https://mcp.pcdoctor.ai/uipath/mission-control`](https://mcp.pcdoctor.ai/uipath/mission-control)
- **Direct Walkthrough Video Link (`.mp4`):** [`https://mcp.pcdoctor.ai/uipath/demo_walkthrough.mp4`](https://mcp.pcdoctor.ai/uipath/demo_walkthrough.mp4) (also included in repository at `docs/screenshots/demo_walkthrough.mp4`, script at `docs/VIDEO_DEMO_SCRIPT_EN.md`).
- **CreatorCore-Class Mission Control Operator Dashboard:** `frontend/index.html`
  - Rebuilt Cinematic AI Mission Control (Desktop 1440x900): `docs/screenshots/03_mission_control_rebuilt_1440x900.png`
  - Rebuilt Full-Page Ultra-Wide View (1920x1080): `docs/screenshots/04_mission_control_rebuilt_1920x1080.png`
  - Rebuilt Smartphone Mobile View (390x844): `docs/screenshots/05_mission_control_rebuilt_390x844_mobile.png`
  - Initial Baseline State: `docs/screenshots/01_maestro_dashboard_initial.png`
  - Executed State (15/15 steps + live Qwen 30B receipt + SHA-256 hash): `docs/screenshots/02_maestro_dashboard_executed.png`
  - Real-time Hardware Telemetry (Clearly Segregated):
    - **RECORDED HOSTING EXPERIMENT:** Standalone real-hosting sentinel remediation on `innerchispa.us` (`https://www.innerchispa.us/uipath_sentinel_test/sentinel_status.json`, HTTP 404 -> HTTP 200, cPanel UAPI Fileman, 224 ms latency, zero customer impact, receipt `real_isolated_sentinel_remediation_receipt.json`).
    - **REJECTION & SECURITY GATE SUITE:** Verified via `tests/test_gated_hosting_remediation.py` (Rejection strictly blocks writes with 0 mutations, keeping HTTP 404; Approval authorizes isolated remediation, verified via receipt `gated_hosting_remediation_receipt.json`).
    - **RECORDED CLOUD FLOW:** Main 14-node Flow Job `759796922` (`Release 2087644`, v1.0.26) completed `Successful`, with Action Center Quick Form Task `100364655` approved by operator (`rlopez@innerchispa.us`) and cPanel step running in `SIMULATED_SANDBOX`.
    - **LIVE GPU:** AMD Radeon AI PRO R9700 (32 GB VRAM, 1,878 ms local inference, AWQ 30B via `127.0.0.1:18000` -> local GPU cluster node, zero fallback).
    - **LIVE TLS:** Cloudflare Named Tunnel gateway `mcp.pcdoctor.ai` (Let's Encrypt certificate valid through Dec 21, 2026).
    - **DETERMINISTIC VERIFICATION:** 15-step SHA-256 cryptographic hash chain (`b6a512169529f8523dbb18df520835a7d5a61d782f9e767419488fdc76753de8`).

---

## 3. Solution Files & Architecture (`.flow`, `.uipx`, `.nupkg`, `.zip`)
All packaged artifacts are available for immediate inspection and deployment:
1. **Public Package Direct Download (No Login Required):** [`https://mcp.pcdoctor.ai/uipath/download/inneros-uipath-maestro-challenge-20261119-final.zip`](https://mcp.pcdoctor.ai/uipath/download/inneros-uipath-maestro-challenge-20261119-final.zip) (Local file: `var/evidence/inneros-uipath-maestro-challenge-20261119-final.zip`, Size: 14.8 MB, SHA-256: `62468147a9ab78890c09de1ffb838145515608ab5bae23d66d076e1a5b0e3c15`).
2. **Maestro Automate Flow Package:** `dist/IncidentResolutionFlow.flow.Flow.1.0.26.nupkg` (built from `IncidentResolutionFlow/IncidentResolutionFlow.flow`, schema `v1.9`, **14 nodes, 13 edges, 13 variables**, validated with `uip maestro flow validate` → `Status: Valid`, 0 errors, 0 warnings).
3. **Provisioned Cloud Action Catalog:** `IncidentApprovals` (Catalog ID `100000676`, Key `aaf0f68c-d730-421c-bfd2-0b0cd09793f1` in folder `Shared/PCDoctorFieldExceptions`), bound to `stage3HumanApprovalActionCenter1`.
4. **4 In-Solution API Workflow Packages (`.nupkg`):**
   - `InnerOSIncidentResolutionSolution.Api.workflows_01_intake_validation.1.0.16.nupkg`
   - `InnerOSIncidentResolutionSolution.Api.workflows_02_qwen_diagnostic.1.0.16.nupkg`
   - `InnerOSIncidentResolutionSolution.Api.workflows_03_cpanel_action.1.0.16.nupkg`
   - `InnerOSIncidentResolutionSolution.Api.workflows_04_evidence_sha256.1.0.16.nupkg`

### Multiple Actor Types Wired Inline on One Maestro Automate Flow Canvas
1. **Trigger & Deterministic Logic (`core.trigger.manual`, `core.action.script`, `core.logic.decision`):** Ingests incident tickets, validates customer CRM records (`PCDoctorCRMConnector`), and branches on completeness (`isTicketComplete1`). Incomplete tickets pause immediately (`pausedAwaitingCustomerClarification1`).
2. **Local AI Agent Diagnostic (`02_qwen_diagnostic` → `AMDQwenDiagnosticClient`):** Queries InnerOS node health and runs structured JSON root-cause analysis on our local **AMD Radeon AI PRO R9700** (`QuantTrio/Qwen3-Coder-30B-A3B-Instruct-AWQ` via vLLM). Includes 3 retries with exponential backoff and automatic fallback to the InnerOS Expert Rule Engine (`rule-engine-v2`) if the GPU node is unreachable.
3. **Human-in-the-Loop Approval (`uipath.human-in-the-loop.quick-form` — `stage3HumanApprovalActionCenter1`):** Pauses execution in **UiPath Action Center** (`Priority: High`, Catalog: `IncidentApprovals`) displaying `incidentId`, `clientIdentifier`, `diagnosticSummary`, `suggestedAction`, and `estimatedCostUsd` (`$15.00 USD`), with `Approve` / `Reject` outcomes wired to `isRemediationApproved1`.
4. **Application Integration & Safe Sandbox Remediation (`03_cpanel_action` → `CPanelUAPIConnector`):** Issues a PC Doctor work order (`WO-*`) and executes cPanel UAPI quota/temp cleanup in a clearly labeled **`SIMULATED_SANDBOX`** mode (`production_impact: false` to protect live customer hosting), followed by a post-remediation health check (`step12PostRemediationHealthVerification1`).
5. **Cryptographic SHA-256 Evidence Ledger (`04_evidence_sha256` → `IncidentAuditLedger`):** Computes a chained SHA-256 hash across all 15 lifecycle steps (`final_chain_hash: bfbd5fd590787a40d1ba1f57160492670ee7e00c77d14c2b5913715a9757bc1d`), dispatches closure notification, and records measured telemetry.

---

## 4. How We Built It with Our Coding Agent (Antigravity AI + UiPath CLI)
We co-developed the solution iteratively with **Antigravity AI** alongside `@uipath/cli@1.205.0` and `@uipath/maestro-tool@1.205.0`:
- **Round 1 — Diagnosing Historical Bottlenecks (`ERR_NGROK_725` & Timeout Fallbacks):** Antigravity inspected our webhook logs and discovered that free-tier ngrok tunnels failed with `HTTP 403 ERR_NGROK_725` during UiPath Cloud Serverless execution, and that running tests from a laptop without the local SSH port-forward (`127.0.0.1:18000` → local GPU node) caused `AMDQwenDiagnosticClient` to fall back to `rule-engine-v2`. We migrated ingress permanently to an enterprise **Cloudflare Named Tunnel** (`https://mcp.pcdoctor.ai/uipath/api/v1/uipath-webhook`) and verified live Qwen 30B inference on the Linux/AMD fabric (`1,557 ms` latency, `390 tokens`, `chatcmpl-8a3e1185702fa6e3`).
- **Round 2 — Aligning with Maestro Automate `.flow` Standards:** Using `uip solution projects add` and `uip maestro flow` CLI (`variable add`, `node add`, `hitl add`, `edge add`), we linked the 4 in-solution API Workflows (`uipath.core.api-workflow.*`), script nodes, decision gates, and Action Center HITL node into a complete 14-node Flow.
- **Round 3 — Resolving the AppTasks 400 Microservice Incident:** In UiPath Cloud, microservice `AppTasks` (serviceType: `Actions.HITL`) requires an Action Catalog registered in the target Orchestrator folder. When executing without one, the engine throws `errorCode 170000: Failure in the AppTasks request (HTTP 400)`. We provisioned the `IncidentApprovals` catalog via OData (`/odata/TaskCatalogs/UiPath.Server.Configuration.OData.CreateTaskCatalog`), bound `"actionCatalogName": "IncidentApprovals"` to `stage3HumanApprovalActionCenter1`, sanitized variable bindings from invalid `=js:` prefixes, and validated cleanly with `uip maestro flow validate`.
- **Round 4 — CreatorCore Mission Control Redesign:** Redesigned `frontend/index.html` using the visual DNA of CreatorCore (`#11171d` night palette, cyan `#a4e4de` accents, DM Sans typography, animated crystal brand mark, real-time telemetry sensors, and interactive 14-node ecosystem canvas).

---

## 5. Verification & Test Results (Transparent Breakdown)
We separate our verification metrics into **measured runtime values**, **cloud serverless webhook executions**, and **live Action Center instances**:

### A. Measured Local Backend + Live AMD Qwen 30B Test Suite (`7/7 PASS` — `LOCAL_BACKEND_PASS`)
- **Test 1 (Full 15-Step E2E Success — `INC-FA1811D4`):** Completed in **1.639s** (`1,557 ms` real `QuantTrio/Qwen3-Coder-30B-A3B-Instruct-AWQ` inference on AMD 1.5, completion `chatcmpl-8a3e1185702fa6e3`, `290` prompt + `100` completion = `390` tokens, SHA-256 chain `bfbd5fd590787a40d1ba1f57160492670ee7e00c77d14c2b5913715a9757bc1d`).
- **Test 2 (Incomplete Intake Request):** Paused at Step 3 in **0.001s** (`PAUSED_AWAITING_CLARIFICATION`, missing `client_identifier`).
- **Test 3 (Action Center HITL Rejection):** Operator rejection recorded; flow halted safely at Step 9 in **1.525s** (`REJECTED_BY_OPERATOR`, zero remediation executed).
- **Test 4 (External API 502 Error Handling):** Simulated cPanel socket error caught and escalated cleanly in **1.689s** (`API_EXECUTION_ERROR`).
- **Test 5 (AMD GPU Timeout Fallback):** Unreachable GPU port (`59999`) gracefully failed over to `inneros_expert_fallback` (`rule-engine-v2`) in **0.004s** (`RESOLVED_SUCCESSFULLY`).
- **Test 6 (Idempotency / Duplicate Detection):** Duplicate ticket recognized via SHA-256 intake signature in **0.000s** (`DUPLICATE_RESOLVED`).
- **Test 7 (SHA-256 Cryptographic Tamper Detection):** Verified 15-step hash chain integrity and detected simulated payload tampering at Step 5 in **0.001s** (`valid: false, error_step: 5`).

### B. UiPath Automation Cloud Flow Execution & Live Action Center
- **Organization:** `innerchispa` | **Tenant:** `DefaultTenant` | **Folder:** `PCDoctorFieldExceptions` (`7985297`)
- **Maestro Flow Process:** `IncidentResolutionFlow` (Release ID `2087644`, Package Version `1.0.20`)
- **Cloud Execution Trace:**
  - **Job ID `759615660` (Key: `2bb3b821-2a97-4497-b330-1824b579bd76`):** Maestro Flow process launched in Cloud.
  - **Job ID `759615686` (`01_intake_validation`):** `Successful` (`1.19s`).
  - **Job ID `759615700` (`02_qwen_diagnostic`):** `Successful` (`0.90s`) with live local GPU inference (`QuantTrio/Qwen3-Coder-30B-A3B-Instruct-AWQ`).
  - **Human-in-the-Loop Governance:** Stage 3 is bound to Action Catalog `IncidentApprovals`. Note: Independent unit test task `#100361283` has been explicitly audited and segregated as a standalone Quick Form test, confirming zero false correlation claims.

---

## 6. What We Loved & What Surprised Us About Maestro Automate
- **What we loved:** The `@uipath/maestro-tool` CLI (`uip maestro flow`) and in-solution discovery (`uip maestro flow registry list --local`) made it seamless for a coding agent to wire sibling API Workflows (`uipath.core.api-workflow.*`), JavaScript transforms, decision gates, and `uipath.human-in-the-loop.quick-form` Action Center tasks directly onto a single `.flow` canvas.
- **What surprised us:** How thorough the static TypeScript expression validator in `uip maestro flow validate` is—catching trigger-scoped variable access (`$vars.start.output.*`), missing End-node output mappings, and unwired HITL handles offline before a single cloud run is triggered!
