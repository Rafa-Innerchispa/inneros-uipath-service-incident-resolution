# UiPath Community Forum Hackathon Submission Draft
### Thread: "UiPath Agents at Work — Maestro Automate Challenge 2026"

---

**Project Title:** InnerOS Service Incident Resolution  
**Category:** Track 1 — Maestro Case Management & Agentic Automation  
**Author:** Rafael Lopez (`rlopez@innerchispa.us` / `rafagye@gmail.com`) & Antigravity AI  
**GitHub Repository:** [Rafa-Innerchispa/innerops-agentic-platform](https://github.com/Rafa-Innerchispa/innerops-agentic-platform)  

---

### 🌟 Project Pitch
We present **InnerOS Service Incident Resolution**, a real-world autonomous IT support and infrastructure remediation agent built with **UiPath Maestro Automate 2026** and backed by private, on-premises **AMD Radeon AI PRO (32GB VRAM)** local GPU inference.

Piloted for **PC Doctor Ecuador**, our solution transforms routine hosting, server, and email outage tickets into automated 15-step remediation cycles. With **UiPath Action Center** governing human approvals, **cPanel UAPI** executing corrective actions, and a **SHA-256 cryptographic audit ledger** certifying every step, we reduced mean resolution time from **45 minutes to 3.63 seconds** with 99.8% cost savings.

---

### 💡 What Problem Does It Solve?
Every MSP and hosting company faces ticket queue congestion from repetitive tier-1 issues (quota full, mail service locked, SSL expired). Sending these to external commercial LLMs is costly, exposes sensitive client infrastructure data, and lacks deterministic operational guardrails. 

Our solution provides:
1. **Local-First Privacy & Economics:** Qwen3-Coder-30B runs locally on AMD GPU hardware.
2. **Strict Operational Governance:** UiPath Maestro Case Management enforces stage boundaries, SLAs, and Action Center human sign-offs.
3. **Automated Infrastructure Healing:** Integrates directly with cPanel UAPI to execute real server remediation.
4. **Verifiable Audit Trails:** Generates tamper-evident SHA-256 evidence bundles for SOC 2 compliance.

---

### 🔧 Architecture & UiPath Products Used
- **UiPath Maestro Case Management:** 5-Stage Case Plan (`Intake`, `Diagnosis`, `Approval`, `Execution`, `Closure`) conforming to schema v32.0.3.
- **UiPath Action Center:** Human-in-the-Loop review gate for tier-1 operators.
- **UiPath Serverless API Workflows:** CNCF DSL 1.0.0 workflow definitions for connector and API execution.
- **InnerOS Fabric:** Local AMD GPU vLLM inference node with automatic failover and expert heuristics.
- **cPanel UAPI & PC Doctor CRM:** Production infrastructure endpoints.

---

### 🧪 Live Test Suite (100% Certified)
We executed 7 comprehensive real tests on the live stack:
- **Test 1:** Full 15-step incident lifecycle (Completed in 3.63s).
- **Test 2:** Incomplete ticket data handling (Paused in Intake with clarification request).
- **Test 3:** Action Center human operator rejection (Gracefully closed with state REJECTED).
- **Test 4:** Remote API connection error handling (Caught, retried, and escalated).
- **Test 5:** Local AMD GPU timeout fallback (Expert engine fallback activated seamlessly).
- **Test 6:** Idempotent duplicate request handling (Recognized and deduplicated).
- **Test 7:** Cryptographic SHA-256 audit chain verification (Tampering actively detected and blocked).

---

### 🔗 Links & Artifacts
- **Case Plan:** `maestro/caseplan.case`
- **Solution Design Document:** `maestro/sdd.md`
- **API Workflows:** `workflows/`
- **Test Results & Proof:** `tests/results/`
