# UiPath Community Forum Hackathon Submission Draft (READY FOR OWNER APPROVAL)
### Official Thread: `https://forum.uipath.com/t/agents-at-work-the-maestro-automate-challenge/5782528`
### Submission URL (DO NOT PUBLISH WITHOUT OWNER AUTHORIZATION): `https://forum.uipath.com/new-topic?category_id=287&tags=maestro-automate-challenge`

> **Note:** Per Discourse Category `287` (`form_template_18`) and UiPath Product Team instructions (`@loredana_ifrim` Posts #11–#12, `@Milo_Shields` Post #27), this draft answers all required template sections and references the packaged solution archive (`dist/inneros-uipath-service-incident-resolution_1.0.16.zip` & `dist/IncidentResolutionFlow.flow.Flow.1.0.16.nupkg`).

---

## Title
**InnerOS Service Incident Resolution — Local-First AI (AMD Qwen 30B) + Action Center HITL + SHA-256 Audit Flow**

---

## 1. The Problem You're Solving
Managed Service Providers (MSPs), web hosting operators, and IT support teams like **PC Doctor Ecuador** spend over 60% of tier-1 engineering capacity triaging repetitive infrastructure incidents: `/tmp` disk quota saturation, mail queue slowdowns, SSL expiration, and service locks.
- **Manual bottleneck:** A typical L2 manual diagnosis and remediation takes an estimated **30–45 minutes** (~$26.25 in engineer labor at a $35/hr baseline).
- **Cloud LLM privacy & cost barrier:** Sending raw server logs, customer identifiers, and hosting configurations to paid external LLM APIs creates data-privacy exposure and recurring token costs.
- **Uncontrolled automation risk:** Executing infrastructure remediation without deterministic completeness checks, human approval gates for billable/high-impact changes, and tamper-evident audit logs is unsafe in production.

**InnerOS Service Incident Resolution** solves this by combining a **14-node UiPath Maestro Automate Flow** (`IncidentResolutionFlow.flow`) with on-premises **AMD Radeon AI PRO R9700 (32 GB VRAM)** local inference (`QuantTrio/Qwen3-Coder-30B-A3B-Instruct-AWQ`), **UiPath Action Center** Human-in-the-Loop governance, **sandboxed cPanel UAPI** remediation, and a **15-step SHA-256 cryptographic audit ledger**.

---

## 2. Demo of Your Workflow Running & Visual Evidence
- **Walkthrough Video (`.mp4`):** Included in repository at `docs/screenshots/demo_walkthrough.mp4` (and script at `docs/VIDEO_DEMO_SCRIPT_EN.md`).
- **Interactive Operator Dashboard:** `frontend/index.html`
  - Initial State: `docs/screenshots/01_maestro_dashboard_initial.png`
  - Executed State (15/15 steps + live Qwen 30B receipt + SHA-256 hash): `docs/screenshots/02_maestro_dashboard_executed.png`

---

## 3. Solution Files & Architecture (`.flow`, `.uipx`, `.nupkg`, `.zip`)
All packaged artifacts are included in [`dist/`](../dist/) for immediate import without permission barriers:
1. **Solution Bundle:** `dist/inneros-uipath-service-incident-resolution_1.0.16.zip` (built from `InnerOSIncidentResolutionSolution.uipx` via `uip solution pack`).
2. **Maestro Automate Flow Package:** `dist/IncidentResolutionFlow.flow.Flow.1.0.16.nupkg` (built from `IncidentResolutionFlow/IncidentResolutionFlow.flow`, schema `v1.9`, **14 nodes, 13 edges, 13 variables**, validated with `uip maestro flow validate` → `Status: Valid`, 0 errors, 0 warnings).
3. **4 In-Solution API Workflow Packages (`.nupkg`):**
   - `InnerOSIncidentResolutionSolution.Api.workflows_01_intake_validation.1.0.16.nupkg`
   - `InnerOSIncidentResolutionSolution.Api.workflows_02_qwen_diagnostic.1.0.16.nupkg`
   - `InnerOSIncidentResolutionSolution.Api.workflows_03_cpanel_action.1.0.16.nupkg`
   - `InnerOSIncidentResolutionSolution.Api.workflows_04_evidence_sha256.1.0.16.nupkg`

### Multiple Actor Types Wired Inline on One Maestro Automate Flow Canvas
1. **Trigger & Deterministic Logic (`core.trigger.manual`, `core.action.script`, `core.logic.decision`):** Ingests incident tickets, validates customer CRM records (`PCDoctorCRMConnector`), and branches on completeness (`isTicketComplete1`). Incomplete tickets pause immediately (`pausedAwaitingCustomerClarification1`).
2. **Local AI Agent Diagnostic (`02_qwen_diagnostic` → `AMDQwenDiagnosticClient`):** Queries InnerOS node health and runs structured JSON root-cause analysis on our local **AMD 1.5 GPU** (`QuantTrio/Qwen3-Coder-30B-A3B-Instruct-AWQ` via vLLM). Includes 3 retries with exponential backoff and automatic fallback to the InnerOS Expert Rule Engine (`rule-engine-v2`) if the GPU node is unreachable.
3. **Human-in-the-Loop Approval (`uipath.human-in-the-loop.quick-form` — `stage3HumanApprovalActionCenter1`):** Pauses execution in **UiPath Action Center** (`Priority: High`, assigned to `rlopez@innerchispa.us`) displaying `incidentId`, `clientIdentifier`, `diagnosticSummary`, `suggestedAction`, and `estimatedCostUsd` (`$15.00 USD`), with `Approve` / `Reject` outcomes wired to `isRemediationApproved1`.
4. **Application Integration & Safe Sandbox Remediation (`03_cpanel_action` → `CPanelUAPIConnector`):** Issues a PC Doctor work order (`WO-*`) and executes cPanel UAPI quota/temp cleanup in a clearly labeled **`SIMULATED_SANDBOX`** mode (`production_impact: false` to protect live customer hosting), followed by a post-remediation health check (`step12PostRemediationHealthVerification1`).
5. **Cryptographic SHA-256 Evidence Ledger (`04_evidence_sha256` → `IncidentAuditLedger`):** Computes a chained SHA-256 hash across all 15 lifecycle steps (`final_chain_hash: bfbd5fd590787a40d1ba1f57160492670ee7e00c77d14c2b5913715a9757bc1d`), dispatches closure notification, and records measured telemetry.

---

## 4. How We Built It with Our Coding Agent (Antigravity AI + UiPath CLI)
We co-developed the solution iteratively with **Antigravity AI** alongside `@uipath/cli@1.205.0` and `@uipath/maestro-tool@1.205.0`:
- **Round 1 — Diagnosing Historical Bottlenecks (`ERR_NGROK_725` & Timeout Fallbacks):** Antigravity inspected our webhook logs and discovered that free-tier ngrok tunnels failed with `HTTP 403 ERR_NGROK_725` during UiPath Cloud Serverless execution, and that running tests from a laptop without the local SSH port-forward (`127.0.0.1:18000` → `192.168.1.5:8000`) caused `AMDQwenDiagnosticClient` to fall back to `rule-engine-v2`. We migrated ingress permanently to an enterprise **Cloudflare Named Tunnel** (`https://mcp.pcdoctor.ai/uipath/api/v1/uipath-webhook`) and verified live Qwen 30B inference on the Linux/AMD fabric (`1,607 ms` latency, `387 tokens`, `chatcmpl-a463704ff8b361b7`).
- **Round 2 — Aligning with Maestro Automate `.flow` Standards:** When inspecting the initial `.flow` scaffold, we found it only contained a manual trigger node. Using `uip solution projects add` and `uip maestro flow` CLI (`variable add`, `node add`, `hitl add`, `edge add`), we linked the 4 in-solution API Workflows (`uipath.core.api-workflow.*`), script nodes, decision gates, and Action Center HITL node into a complete 14-node Flow.
- **Round 3 — Fixing Trigger-Scoped Expressions via `uip maestro flow validate`:** Running `uip maestro flow validate` caught a subtle runtime bug: input variables (`incidentId`, `clientIdentifier`, `description`, `urgency`) are trigger-scoped (`triggerNodeId: "start"`), meaning `$vars.clientIdentifier` would evaluate to `null` under non-manual triggers unless referenced as `$vars.start.output.clientIdentifier`. We updated all script expressions, HITL field bindings, and End-node output mappings until `uip maestro flow validate` passed with **0 errors and 0 warnings**.

---

## 5. Verification & Test Results (Transparent Breakdown)
We separate our verification metrics into **measured runtime values**, **cloud serverless webhook executions**, and **benchmark business estimates**:

### A. Measured Local Backend + Live AMD Qwen 30B Test Suite (`7/7 PASS` — `LOCAL_BACKEND_PASS`)
- **Test 1 (Full 15-Step E2E Success — `INC-FA1811D4`):** Completed in **1.639s** (`1,607 ms` real `QuantTrio/Qwen3-Coder-30B-A3B-Instruct-AWQ` inference on AMD 1.5, completion `chatcmpl-a463704ff8b361b7`, `290` prompt + `97` completion = `387` tokens, SHA-256 chain `bfbd5fd590787a40d1ba1f57160492670ee7e00c77d14c2b5913715a9757bc1d`).
- **Test 2 (Incomplete Intake Request):** Paused at Step 3 in **0.001s** (`PAUSED_AWAITING_CLARIFICATION`, missing `client_identifier`).
- **Test 3 (Action Center HITL Rejection):** Operator rejection recorded; flow halted safely at Step 9 in **1.525s** (`REJECTED_BY_OPERATOR`, zero remediation executed).
- **Test 4 (External API 502 Error Handling):** Simulated cPanel socket error caught and escalated cleanly in **1.689s** (`API_EXECUTION_ERROR`).
- **Test 5 (AMD GPU Timeout Fallback):** Unreachable GPU port (`59999`) gracefully failed over to `inneros_expert_fallback` (`rule-engine-v2`) in **0.004s** (`RESOLVED_SUCCESSFULLY`).
- **Test 6 (Idempotency / Duplicate Detection):** Duplicate ticket recognized via SHA-256 intake signature in **0.000s** (`DUPLICATE_RESOLVED`).
- **Test 7 (SHA-256 Cryptographic Tamper Detection):** Verified 15-step hash chain integrity and detected simulated payload tampering at Step 5 in **0.001s** (`valid: false, error_step: 5`).

### B. UiPath Automation Cloud Serverless Webhook Jobs (`UIPATH_CLOUD_ORCHESTRATOR_SERVERLESS_JOBS`)
- **Organization:** `innerchispa` | **Tenant:** `DefaultTenant` | **Folder:** `PCDoctorFieldExceptions` (`7985297`)
- **Serverless Host:** `0033DF56-AA72-9700-DA8F-0B4A5A6D96BA`
- **4 Cloud Serverless Jobs Verified against `https://mcp.pcdoctor.ai/uipath/api/v1/uipath-webhook`:**
  - Stage 1 (`PCDoctorFieldExceptions.api.API.Workflow.1:1.0.16`, Release `1950443`): Job ID **`756143529`** — `Successful` (`3.01s`)
  - Stage 2 (`PCDoctorFieldExceptions.api.API.Workflow:1.0.16`, Release `1950446`): Job ID **`756143550`** — `Successful` (`2.90s`)
  - Stage 3 (`PCDoctorFieldExceptions.api.API.Workflow.2:1.0.16`, Release `1950448`): Job ID **`756143561`** — `Successful` (`2.85s`)
  - Stage 4 (`PCDoctorFieldExceptions.api.API.Workflow.3:1.0.16`, Release `1950447`): Job ID **`756143572`** — `Successful` (`2.85s`)

---

## 6. What We Loved & What Surprised Us About Maestro Automate
- **What we loved:** The `@uipath/maestro-tool` CLI (`uip maestro flow`) and in-solution discovery (`uip maestro flow registry list --local`) made it seamless for a coding agent to wire sibling API Workflows (`uipath.core.api-workflow.*`), JavaScript transforms, decision gates, and `uipath.human-in-the-loop.quick-form` Action Center tasks directly onto a single `.flow` canvas.
- **What surprised us:** How thorough the static TypeScript expression validator in `uip maestro flow validate` is—catching trigger-scoped variable access (`$vars.start.output.*`), missing End-node output mappings, and unwired HITL handles offline before a single cloud run is triggered!
