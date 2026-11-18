# Demo Video Script & Scene Breakdown (English — 2m 30s)
### Project: InnerOS Service Incident Resolution — UiPath Maestro Automate Challenge 2026

**Target Duration:** 2 minutes 15 seconds – 2 minutes 45 seconds  
**Visual Assets Prepared:**
- Recorded Dashboard Walkthrough: [`docs/screenshots/demo_walkthrough.mp4`](screenshots/demo_walkthrough.mp4)
- Initial State Screenshot: [`docs/screenshots/01_maestro_dashboard_initial.png`](screenshots/01_maestro_dashboard_initial.png)
- Executed State Screenshot: [`docs/screenshots/02_maestro_dashboard_executed.png`](screenshots/02_maestro_dashboard_executed.png)
- Maestro Automate Flow File: [`IncidentResolutionFlow/IncidentResolutionFlow.flow`](../IncidentResolutionFlow/IncidentResolutionFlow.flow)

---

## Scene 1 — The Real-World Problem (0:00 – 0:25)
**Visual:** Show `frontend/index.html` header and KPI cards (`01_maestro_dashboard_initial.png`).
**Narration (English):**
> "Managed Service Providers and hosting operations like PC Doctor spend over 60% of tier-1 engineering time resolving repetitive infrastructure incidents—such as mail server slowdowns and `/tmp` disk quota saturation. Sending sensitive server logs to paid cloud LLMs introduces privacy risks and unpredictable token costs, while manual resolution takes an estimated 45 minutes per ticket.
>
> We built **InnerOS Service Incident Resolution** with **UiPath Maestro Automate** to solve this end to end."

---

## Scene 2 — Co-Building the 14-Node Maestro Automate Flow with Antigravity AI (0:25 – 1:00)
**Visual:** Show `IncidentResolutionFlow/IncidentResolutionFlow.flow` and `InnerOSIncidentResolutionSolution.uipx` in the IDE, highlighting the 14 nodes, 13 edges, and `uip maestro flow validate` output (`Status: Valid`).
**Narration (English):**
> "Co-developing with our coding agent in Antigravity using the official `@uipath/cli` and `maestro-tool`, we structured a 14-node, 13-edge **Maestro Automate Flow** (`IncidentResolutionFlow.flow`) inside a unified `.uipx` solution.
>
> During iterative rounds with the coding agent, we discovered and fixed two key issues: first, migrating from an initial single-node scaffold to a full 14-node Flow wiring four in-solution API Workflows, JavaScript validation scripts, two decision gates, and an official `uipath.human-in-the-loop.quick-form` Action Center node; and second, resolving trigger-scoped variable bindings (`$vars.start.output.*`) caught by `uip maestro flow validate`."

---

## Scene 3 — Local AMD GPU Qwen 30B Diagnosis & Action Center Human Approval (1:00 – 1:45)
**Visual:** Play `docs/screenshots/demo_walkthrough.mp4` or click **Execute Flow** on `frontend/index.html`, showing Stage 1 (Intake), Stage 2 (AMD 1.5 Qwen 30B inference), and Stage 3 (Action Center HITL gate).
**Narration (English):**
> "When a high-urgency hosting incident arrives, Stage 1 validates the customer against the PC Doctor CRM. If required data is missing, the decision gate pauses the flow immediately.
>
> For valid tickets, Stage 2 queries our on-premises **AMD Radeon AI PRO R9700 (32 GB VRAM)** running **Qwen3-Coder-30B-A3B-Instruct-AWQ** via vLLM. In our verified test run, local Qwen diagnoses the `/tmp` disk saturation in **1,607 milliseconds** (`387 tokens`, zero cloud API cost) and classifies the remediation as requiring human approval with a $15 quote.
>
> Stage 3 pauses at the **UiPath Action Center Human-in-the-Loop gate**. If the operator rejects the task, the flow terminates safely as `REJECTED_BY_OPERATOR` without touching any server."

---

## Scene 4 — Sandboxed Remediation, SHA-256 Ledger & Resilience Testing (1:45 – 2:30)
**Visual:** Show Stage 4 (`SIMULATED_SANDBOX` cPanel UAPI remediation), Stage 5 (SHA-256 hash `bfbd5fd590787a40...`), and the terminal output of `python3 tests/run_all_tests.py` (`7/7 PASS`).
**Narration (English):**
> "Once approved, Stage 4 issues a technical work order and executes the cPanel UAPI remediation in a clearly labeled **Simulated Sandbox** (`SIMULATED_SANDBOX`), followed by a post-remediation health check.
>
> Finally, Stage 5 seals all 15 lifecycle steps into a tamper-evident **SHA-256 cryptographic hash chain** (`bfbd5fd590787a40...`) and notifies the customer.
>
> We verified all 7 scenarios—including full E2E resolution in **1.64 seconds**, missing-field pauses, operator rejection, remote API 502 error handling, AMD timeout fallback, idempotency, and SHA-256 tamper detection—achieving a 7 out of 7 pass rate alongside 4 verified UiPath Cloud Serverless webhook jobs over Cloudflare Tunnel."
