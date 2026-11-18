# InnerOS Service Incident Resolution
### UiPath Agents at Work — Maestro Automate Challenge 2026
**Target Platform:** UiPath Maestro Automate 2026 & UiPath Automation Cloud  
**Local GPU AI Engine:** AMD Radeon AI PRO R9700 (32 GB VRAM) — Qwen3-Coder-30B-A3B-Instruct  
**Commercial Pilot:** PC Doctor Ecuador (IT Infrastructure, Hosting & Customer Support)

---

## 🚀 Overview

**InnerOS Service Incident Resolution** is an enterprise-grade autonomous incident remediation solution orchestrated by **UiPath Maestro Automate** and powered by local GPU inference on **InnerOS AMD 1.5**. 

Rather than relying entirely on expensive, latency-prone cloud LLM APIs, this project adopts a **Local-First Agentic Architecture**:
1. **Primary Intelligence:** High-throughput, low-latency reasoning on an on-premises **AMD Radeon AI PRO R9700 (32GB VRAM)** running **Qwen3-Coder-30B** via vLLM.
2. **Orchestration & Governance:** **UiPath Maestro Case Management**, enforcing Stage transitions, SLAs, Action Center Human-in-the-Loop (HITL) gates, and API workflows.
3. **Automated Remediation:** Direct execution against **PC Doctor CRM** and **cPanel UAPI** hosting infrastructure.
4. **Verifiable Auditability:** End-to-end tamper-evident cryptographic **SHA-256 evidence chain** for every single state mutation.

---

## 🏛️ System Architecture

```mermaid
flowchart TD
    subgraph Channels ["Customer Ingestion"]
        C1["Client Ticket / Portal"] --> Maestro
        C2["WhatsApp Business Webhook"] --> Maestro
        C3["Monitoring Alert"] --> Maestro
    end

    subgraph UiPath ["UiPath Maestro Case Orchestrator"]
        Maestro["Maestro Case Management (PCDOC)"]
        S1["Stage 1: Intake"] --> S2["Stage 2: Diagnosis"]
        S2 --> S3["Stage 3: Approval"]
        S3 --> S4["Stage 4: Execution"]
        S4 --> S5["Stage 5: Closure"]
    end

    subgraph LocalAI ["InnerOS AMD 1.5 Local GPU Ingestion"]
        AMD["AMD Radeon AI PRO R9700 (32 GB VRAM)"]
        Qwen["Qwen3-Coder-30B-A3B-Instruct (vLLM)"]
        AMD --> Qwen
    end

    subgraph Infrastructure ["Real Infrastructure APIs"]
        CRM["PC Doctor Database & CRM"]
        cPanel["cPanel UAPI (pcdoctor.com.ec)"]
        Audit["SHA-256 Cryptographic Audit Ledger"]
    end

    S1 --> CRM
    S2 --> Qwen
    S3 --> ActionCenter["UiPath Action Center (HITL Gate)"]
    S4 --> cPanel
    S5 --> Audit
```

---

## ⏱️ The 15-Step Incident Lifecycle

The workflow models a full production support cycle across 5 Maestro Stages:

| # | Step | Stage | Actor | Description |
|---|---|---|---|---|
| 1 | **Ticket Intake** | Intake | Client/API | Ingests ticket payload (client, issue description, urgency). |
| 2 | **Customer ID** | Intake | PC Doctor CRM | Matches customer identifier against CRM records, plans, and domains. |
| 3 | **Completeness Validation** | Intake | Validation Rule | Verifies all required fields; pauses and requests clarification if incomplete. |
| 4 | **InnerOS Fabric Query** | Diagnosis | InnerOS Router | Checks health of local compute nodes (AMD 1.5 GPU, Intel 1.4 Swarm). |
| 5 | **Local Qwen Diagnostic** | Diagnosis | AMD 1.5 vLLM | Runs deep technical diagnostic with up to 3 retries and fallback. |
| 6 | **Incident Classification** | Diagnosis | Business Rule | Classifies into *automatable_safe*, *requires_approval*, or *manual*. |
| 7 | **Quotation & Proposal** | Diagnosis | Proposal Engine | Calculates technical labor, cost (if applicable), and generates proposal. |
| 8 | **HITL Approval Gate** | Approval | Action Center | Creates human task in UiPath Action Center for operator review. |
| 9 | **Decision Registration** | Approval | Action Center | Cryptographically logs operator approval/rejection with timestamp and reason. |
| 10 | **Work Order Creation** | Execution | PC Doctor CRM | Issues technical work order in ticketing system. |
| 11 | **Corrective Remediation** | Execution | cPanel UAPI | Calls authorized infrastructure API (e.g., quota extension, mail flush). |
| 12 | **Post-Action Verification** | Execution | Health Probe | Probes HTTP, DNS, and Mail responsiveness to confirm complete recovery. |
| 13 | **Cryptographic Evidence** | Closure | Audit Ledger | Computes tamper-evident chained SHA-256 hash across all 15 steps. |
| 14 | **Case Closure & Notice** | Closure | WhatsApp / Web | Delivers resolution summary and verification report to customer. |
| 15 | **Metrics & Historical Log** | Closure | Metrics Logger | Computes manual time saved, dollar ROI, and records historical analytics. |

---

## 📊 Business ROI & Measured Performance Metrics

We clearly separate **measured runtime performance** from **estimated manual support baselines**:

| Metric | Manual Support Baseline (Estimated) | InnerOS + UiPath Maestro (Measured) | Impact |
|---|---|---|---|
| **End-to-End Resolution Time** | ~45 minutes (estimated L2 baseline) | **1.639 seconds** (measured E2E with live Qwen 30B) | **~99.9% Faster** |
| **Local AI Diagnostic Latency** | 15–20 minutes manual log inspection | **1,607 ms** (`387 tokens` on AMD 1.5 Qwen 30B) | **Real-Time Root Cause** |
| **Operator Time per Case** | ~30 minutes manual work | < 1 minute (1-click Action Center review) | **~96.7% Labor Reduction** |
| **Estimated Labor Cost / Case** | ~$26.25 USD (estimated at $35/hr) | **$0.00 LLM API cost** (on-premises AMD GPU) | **~$26.25 Est. Savings / Case** |
| **cPanel Remediation Safety** | Direct manual SSH / UAPI | **`SIMULATED_SANDBOX`** (isolated during testing) | **Zero Production Risk** |
| **Audit Compliance** | Manual ticket notes | **15-Step SHA-256 tamper-evident chain** | **Cryptographic Guarantee** |

---

## 🧩 Maestro Automate Flow (`IncidentResolutionFlow/IncidentResolutionFlow.flow`)

Built and validated with `@uipath/maestro-tool@1.205.0` (`uip maestro flow validate` → `Status: Valid`, 0 errors, 0 warnings):
- **Flow ID:** `842f6b68-e9e6-43e9-a99b-eb1f413ce2ce` (Schema `v1.9`)
- **Structure:** **14 Nodes**, **13 Edges**, **13 Flow Variables** (`in`, `inout`, `out`)
- **Packaged Artifacts (`dist/`):**
  - `dist/inneros-uipath-service-incident-resolution_1.0.16.zip` (Full `.uipx` Solution Bundle)
  - `dist/IncidentResolutionFlow.flow.Flow.1.0.16.nupkg` (Maestro Automate Flow Package)
  - `dist/InnerOSIncidentResolutionSolution.Api.workflows_01..04_*.1.0.16.nupkg` (4 API Workflow Packages)

---

## ☁️ UiPath Cloud Orchestrator Serverless Webhook Jobs

Four CNCF DSL 1.0.0 API Workflow releases (`1.0.16`) were executed on **UiPath Automation Cloud** Serverless workers against our Cloudflare Tunnel endpoint (`https://mcp.pcdoctor.ai/uipath/api/v1/uipath-webhook`):
- **Organization:** `innerchispa` (ID: `c9463d72-9a62-470f-bfcd-a5cff524090f`)
- **Tenant:** `DefaultTenant` (ID: `160ae5bd-745e-4b0f-87a2-83c60888b24c`)
- **Folder:** `PCDoctorFieldExceptions` (ID: `7985297`)
- **Cloud Host:** Serverless Machine `0033DF56-AA72-9700-DA8F-0B4A5A6D96BA`

### Verified Cloud Serverless Job Runs (`UIPATH_CLOUD_ORCHESTRATOR_SERVERLESS_JOBS`)
| Stage | Process / Release | Release ID | Job ID | State | Latency |
|---|---|---|---|---|---|
| **Stage 1: Intake** | `PCDoctorFieldExceptions.api.API.Workflow.1` | `1950443` | `756143529` | **Successful** | 3.01s |
| **Stage 2: Diagnosis** | `PCDoctorFieldExceptions.api.API.Workflow` | `1950446` | `756143550` | **Successful** | 2.90s |
| **Stage 3: Remediation** | `PCDoctorFieldExceptions.api.API.Workflow.2` | `1950448` | `756143561` | **Successful** | 2.85s |
| **Stage 4: Audit & Close** | `PCDoctorFieldExceptions.api.API.Workflow.3` | `1950447` | `756143572` | **Successful** | 2.85s |

*(See [`UIPATH_RECOVERY_STATUS.md`](UIPATH_RECOVERY_STATUS.md) for the complete technical audit distinguishing these 4 Serverless API Workflow jobs, the validated 14-node Maestro Automate `.flow` package, and the local backend test suite).*

---

## 🖥️ Interactive Operator Dashboard

The frontend interface (`frontend/index.html`) provides real-time visibility into Maestro Stage transitions, Action Center approval gates, Cloudflare tunnel health, and cryptographic ledger verification:

### Initial State — Case Provisioned & Ready
![Maestro Operator Dashboard - Initial State](docs/screenshots/01_maestro_dashboard_initial.png)

### Executed State — 15 Steps Completed & SHA-256 Chain Sealed
![Maestro Operator Dashboard - Executed State](docs/screenshots/02_maestro_dashboard_executed.png)

---

## 🧪 Certified Test Results (7/7 Mandatory Tests Passed — `LOCAL_BACKEND_PASS`)

All 7 test cases from the certification suite were executed and validated on `ralphi-ia-ver-10` with live **AMD 1.5 Qwen3-Coder-30B-A3B-Instruct-AWQ** inference:

```
======================================================================
  INNEROS + UIPATH MAESTRO SERVICE INCIDENT RESOLUTION TEST SUITE
======================================================================
  [PASS] Test 1: Full Success E2E — 1.639s (Live AMD 1.5 Qwen 30B: 1607ms, 387 tokens, chatcmpl-a463704ff8b361b7)
  [PASS] Test 2: Incomplete Info Paused — 0.001s (Validation Gate -> PAUSED_AWAITING_CLARIFICATION)
  [PASS] Test 3: HITL Rejection Gate — 1.525s (Action Center Operator Rejection -> REJECTED_BY_OPERATOR)
  [PASS] Test 4: API Error Handling — 1.689s (Resilient Error Handling -> API_EXECUTION_ERROR)
  [PASS] Test 5: AMD Timeout Fallback — 0.004s (InnerOS Expert Heuristic Fallback -> rule-engine-v2)
  [PASS] Test 6: Idempotency Check — 0.0s (Instant Duplicate Detection -> DUPLICATE_RESOLVED)
  [PASS] Test 7: SHA-256 Audit Integrity — 0.001s (Tamper-evident Chain Detection at Step 5)
======================================================================
  OVERALL RESULT: ALL 7 TESTS PASSED (100%)
======================================================================
```

Full raw JSON test artifacts are stored in [`tests/results/`](tests/results/).

---

## 🛠️ Repository Structure

```
inneros-uipath-service-incident-resolution/
├── .uipath/                # UiPath organization, tenant and CLI configuration
├── maestro/                # UiPath Maestro Case Solution (.uipx, project.uiproj, caseplan.case)
│   ├── sdd.md              # Official Solution Design Document (compliant with Maestro format)
│   ├── caseplan.case       # 5-Stage Maestro Case Definition
│   └── bindings_v2.json    # Runtime connector and Orchestrator bindings
├── workflows/              # Serverless API Workflows (CNCF DSL 1.0.0 format)
│   ├── 01_intake_validation/
│   ├── 02_qwen_diagnostic/
│   ├── 03_cpanel_action/
│   └── 04_evidence_sha256/
├── agents/                 # Autonomous and HITL Agents
│   ├── orchestrator_agent.py   # 15-step incident lifecycle orchestrator
│   └── action_center_agent.py  # UiPath Action Center human-in-the-loop gate
├── connectors/             # Production Infrastructure Connectors
│   ├── pcdoctor_crm.py         # PC Doctor CRM & Customer Database
│   ├── cpanel_uapi.py          # cPanel Hosting UAPI Remediation
│   ├── inneros_router.py       # InnerOS Capability Router / MCP Gateway
│   └── whatsapp_connector.py   # WhatsApp Business Messaging
├── local_inference/        # Local AI Provider (AMD Radeon AI PRO R9700)
│   └── amd_qwen_client.py      # vLLM Qwen client with 3 retries and fallback
├── evidence/               # Cryptographic Security
│   └── audit_ledger.py         # SHA-256 tamper-evident chained ledger
├── tests/                  # Test Suite & Execution Results
│   ├── run_all_tests.py        # Comprehensive test runner
│   └── results/                # 7 certified test result JSON files
└── docs/                   # Complete Technical & Commercial Documentation
    ├── ARCHITECTURE.md
    ├── HISTORICAL_ERROR_RESOLUTION.md
    ├── COMMERCIAL_PITCH.md
    └── FORUM_SUBMISSION_DRAFT.md
```

---

## 💻 Quickstart

### Prerequisites
- Python 3.10+
- Node.js 18+ (for `@uipath/cli`)

### Run the Certified Test Suite
```bash
python tests/run_all_tests.py
```

### Validate API Workflows with UiPath CLI
```bash
npx @uipath/cli api-workflow validate workflows/01_intake_validation/Workflow.json
```

---

## 👥 Authors
- **Rafael Lopez** — Solutions Architect & Founder, PC Doctor / InnerChispa (`rlopez@innerchispa.us`, `rafagye@gmail.com`)
- **Antigravity AI** — Autonomous Agentic Engineering Partner

