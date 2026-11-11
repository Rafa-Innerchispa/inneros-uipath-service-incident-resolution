<!-- planner-handoff:v1 -->
# Solution Design Document: InnerOS Service Incident Resolution
**Template validation:** passed
**Author:** Antigravity AI & Rafael Lopez
**Project:** InnerOS Service Incident Resolution
**Target Platform:** UiPath Maestro Automate 2026 + InnerOS AMD 1.5

## 1. Case Snapshot
- **Case Name:** InnerOS Service Incident Resolution
- **Identifier Prefix:** PCDOC
- **Domain:** IT Infrastructure, Hosting & Customer Support
- **Primary Orchestrator:** UiPath Maestro Case Management
- **Local AI Provider:** AMD Radeon AI PRO R9700 (32GB VRAM), Qwen3-Coder-30B-A3B-Instruct via vLLM
- **Auxiliary Fallback:** InnerOS Expert Engine / Cloud Inference

## 2. Primary Journey (5 Stages, 15 Steps)
1. **Intake Stage**
   - *Task 1.1:* `ReceiveTicket` (api-workflow) — Ingests client payload (ID, description, urgency).
   - *Task 1.2:* `IdentifyCustomer` (api-workflow) — Queries PC Doctor CRM for account and SLA level.
   - *Task 1.3:* `ValidateCompleteness` (business-rule) — Checks for missing fields; pauses on incompleteness.
2. **Diagnosis Stage**
   - *Task 2.1:* `QueryInnerOSFabric` (api-workflow) — Checks platform node health (AMD 1.5, Intel 1.4).
   - *Task 2.2:* `ExecuteQwenDiagnostic` (agent) — Runs local inference on AMD 1.5 with 3 retries.
   - *Task 2.3:* `ClassifyIncident` (business-rule) — Determines automatable, requires approval, or manual.
   - *Task 2.4:* `GenerateProposal` (api-workflow) — Prepares technical action and quote.
3. **Approval Stage**
   - *Task 3.1:* `CreateActionCenterTask` (action) — UiPath Action Center human-in-the-loop task.
   - *Task 3.2:* `RegisterHumanDecision` (api-workflow) — Records operator timestamp and justification.
4. **Execution Stage**
   - *Task 4.1:* `CreateWorkOrder` (api-workflow) — Issues technical order in PC Doctor CRM.
   - *Task 4.2:* `ExecuteCPanelRemediation` (api-workflow) — Calls authorized cPanel UAPI remediation.
   - *Task 4.3:* `VerifyServiceHealth` (api-workflow) — Probes HTTP/DNS/Mail to confirm recovery.
5. **Closure Stage**
   - *Task 5.1:* `GenerateSHA256Evidence` (api-workflow) — Builds chained cryptographic audit record.
   - *Task 5.2:* `NotifyCustomer` (api-workflow) — WhatsApp / Email delivery of resolution summary.
   - *Task 5.3:* `LogMetricsAndHistory` (api-workflow) — Computes ROI, manual time saved, and saves to database.

## 3. SLA and Escalations
- Intake SLA: 5 minutes (At-risk warning at 3 minutes)
- Diagnosis SLA: 2 minutes (At-risk warning at 1.5 minutes)
- Human Approval SLA: 24 hours (Escalation to Lead Operator at 18 hours)
- Execution SLA: 10 minutes (Escalation to On-Call Engineer at 8 minutes)
- Total Case Target: < 30 minutes for automated flow

## 4. Rules and Transitions
- If `ValidateCompleteness.valid == false` -> Transition to `Intake_ClarificationPending`
- If `RegisterHumanDecision.approved == false` -> Transition to `Closure_Rejected`
- If `ExecuteCPanelRemediation.status == error` -> Transition to `Execution_ManualEscalation`
- Default Flow: `Intake -> Diagnosis -> Approval -> Execution -> Closure`

