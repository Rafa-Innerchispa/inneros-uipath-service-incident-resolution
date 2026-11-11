# Technical Architecture Specification
### InnerOS Service Incident Resolution + UiPath Maestro Automate

---

## 1. Architectural Pillars

The system is built on four core architectural pillars:
1. **Local-First AI Execution:** Complex reasoning and code diagnostics run on the local AMD Radeon AI PRO R9700 (32GB VRAM) via vLLM, eliminating cloud API costs and data privacy exposure.
2. **Deterministic Governance:** UiPath Maestro Case Management enforces strict operational boundaries, SLA escalations, and Human-in-the-Loop (HITL) approval gates.
3. **Enterprise Infrastructure Interoperability:** Clean REST connectors interface with production systems (cPanel Hosting UAPI, PC Doctor CRM, WhatsApp Business).
4. **Tamper-Evident Cryptography:** Every state mutation, diagnostic outcome, human decision, and API response is cryptographically linked in a chained SHA-256 ledger.

---

## 2. End-to-End Sequence Diagram

```mermaid
sequenceDiagram
    autonumber
    actor Customer
    participant Maestro as UiPath Maestro Case
    participant CRM as PC Doctor CRM
    participant Qwen as InnerOS AMD 1.5 (Qwen Coder 30B)
    participant Operator as Action Center (Human Lead)
    participant cPanel as cPanel UAPI
    participant Ledger as SHA-256 Audit Ledger

    Customer->>Maestro: Submit Incident Ticket
    Maestro->>Ledger: Step 1: Record Ticket Intake
    Maestro->>CRM: Step 2: Identify Customer & SLA Tier
    CRM-->>Maestro: Customer Profile (Active Hosting Account)
    Maestro->>Ledger: Step 3: Record Validation Success

    Maestro->>Qwen: Step 5: Execute Diagnostic Inference (HTTP REST)
    Note over Qwen: 32GB VRAM vLLM Inference<br/>Qwen3-Coder-30B-A3B-Instruct
    Qwen-->>Maestro: Diagnostic JSON (Cause, Fix, Quote USD)
    Maestro->>Ledger: Step 5: Record Diagnostic Outcome

    Maestro->>Operator: Step 8: Create Action Center Review Task
    Operator->>Maestro: Step 9: Submit Decision (APPROVED, timestamp, reason)
    Maestro->>Ledger: Step 9: Record Cryptographic Decision

    Maestro->>cPanel: Step 11: Execute Authorized Remediation (Quota / Service)
    cPanel-->>Maestro: Execution Result (Status 1, Data)
    Maestro->>cPanel: Step 12: Verify Health Probe (HTTP, DNS, Mail)
    cPanel-->>Maestro: Health: Optimal (200 OK)

    Maestro->>Ledger: Step 13: Generate Final Chained Hash
    Maestro->>Customer: Step 14: Send WhatsApp Closure Notification
    Maestro->>Ledger: Step 15: Log ROI Metrics & Labor Savings
```

---

## 3. Component Details

### A. Local Inference Node (AMD 1.5)
- **Hardware:** AMD Radeon AI PRO R9700, 32 GB VRAM, ROCm 6.2+.
- **Model:** `QuantTrio/Qwen3-Coder-30B-A3B-Instruct-AWQ`.
- **Runtime:** vLLM v0.6+ serving at `http://127.0.0.1:8000/v1` (tunneled to port 18000).
- **Latency:** ~1,800 ms per 250-token diagnostic.
- **Failover Strategy:** 3 retries with exponential backoff (0.5s, 1.0s, 2.0s). If unreachable, activates InnerOS Expert Engine fallback to guarantee operational continuity.

### B. UiPath Maestro Case Management
- **Schema:** v32.0.3 conforming to UiPath Maestro Automate standards.
- **Stages:**
  1. `Intake`: Ticket ingestion, CRM lookup, completeness check.
  2. `Diagnosis`: InnerOS fabric query, Qwen inference, proposal generation.
  3. `Approval`: Action Center HITL task creation and operator decision logging.
  4. `Execution`: Work order issuance, cPanel UAPI remediation, health verification.
  5. `Closure`: SHA-256 evidence sealing, client notification, ROI metrics.

### C. Cryptographic Audit Ledger
- Each step $S_i$ generates a record:
  $$\text{PayloadHash}_i = \text{SHA256}(\text{Payload}_i)$$
  $$\text{ChainHash}_i = \text{SHA256}(\text{IncidentID} \parallel i \parallel \text{StepName}_i \parallel \text{Timestamp} \parallel \text{PayloadHash}_i \parallel \text{ChainHash}_{i-1})$$
- Any modification to historical parameters immediately invalidates downstream hashes, guaranteeing non-repudiation.
