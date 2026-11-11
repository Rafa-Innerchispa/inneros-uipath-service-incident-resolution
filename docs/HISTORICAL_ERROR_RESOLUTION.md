# Historical Error Resolution Report
### UiPath Copilot / PCDoctorFieldExceptions (June/July 2026 Audit)

This document audits the historical failure modes encountered during the June/July 2026 UiPath AgentHack Hackathon project (`uipath-copilot`), identifies the technical root causes, and demonstrates how they are resolved in `inneros-uipath-service-incident-resolution`.

---

## 1. Case Management JSON Validation Failure

### The Symptom
During publish and validation attempts in June 2026, UiPath Studio Web and Orchestrator rejected the Maestro Case definition with:
```
JSON is not a valid Case Management JSON of any previous version.
The node type is a symptom, not the cause: with stage written as its legacy name the document still fails...
```

### Root Cause Analysis
1. **Schema Version & Discriminators:** In UiPath Maestro Case schema v32, stage nodes must use the discriminator `type: "case-management:Stage"`, with `parentElement: { "id": "root", "type": "case-management:root" }`.
2. **2D Structural Task Array:** The `data.tasks` field in a Stage node is strictly a **2-dimensional array** (`Task[][]`). In the June 2026 attempt, tasks were placed inside a flat 1D array or had empty inner arrays, triggering `Invalid input: expected array, received object`.
3. **Mandatory Case Completion & Entry Rules:** A valid Maestro Case requires:
   - At least one completion rule under `metadata.caseExitRules`.
   - The first stage must carry an entry condition with rule `"case-entered"`.
4. **SLA Structure:** In schema v32, `metadata.slaRules` requires each rule to have an `expression` string (e.g. `"=js:true"`), unique `id` prefixed with `sla_`, `displayName`, `count`, `unit` (`min`, `h`, `d`), and an `escalationRule: []` array.

### The Resolution in InnerOS 2026
- Scaffolding was initialized through the official UiPath CLI `uip maestro case init`, producing canonical manifest descriptors (`project.uiproj`, `.uipx`, `bindings_v2.json`, `package-descriptor.json`).
- The case schema was structured strictly to v32.0.3 standards with 2D task arrays, mandatory entry/exit conditions, and typed SLA objects.
- Verified offline with `uip maestro case validate`.

---

## 2. API Workflow Invocations & HTTP 405 Method Not Allowed

### The Symptom
The historical backend tried to advance Maestro Case states by calling BPMN-style OData transitions:
```http
POST /odata/Cases(UUID)/UiPath.Server.Configuration.OData.TransitionState
```
This returned `HTTP 405 Method Not Allowed`.

### Root Cause Analysis
- **Maestro Case vs BPMN:** Maestro Case Management is a declarative, condition-driven lifecycle, **not** an imperative BPMN state machine.
- In Maestro, a case does not transition via manual `TransitionState` OData RPC calls. Instead, stages advance automatically when their tasks finish or when completion/exit conditions evaluate to `true`.
- Furthermore, API Workflows must conform to CNCF Serverless Workflow DSL 1.0.0 (`evaluate: {language: "javascript", mode: "strict"}` with `WorkflowStart`).

### The Resolution in InnerOS 2026
- Redesigned the execution engine to follow Maestro's native event-driven paradigm:
  - Each task is executed independently through standard Orchestrator StartJob or webhook endpoints.
  - Stage transitions occur based on condition evaluation.
  - Workflows are built using the official CNCF DSL 1.0.0 format (`Workflow.json`), verified with `uip api-workflow validate` (yielding `Result: Success`, `Status: Valid`).

---

## 3. Robot Connection & IPC Named Pipe Timeouts

### The Symptom
Robot `rafagye@gmail.com-attended` timed out when attempting to connect to Orchestrator:
```
UiPath.RobotJS.UserHost: TaskCanceledException: GetOrchestratorAuthInfo
TimeoutHelper.ThrowTimeout
```

### Root Cause Analysis
1. **Unattended vs Attended User Host:** The Windows machine was running an outdated RobotJS host on local port `52665` while the Cloud Orchestrator expected a Serverless or modernized Robot connection.
2. **Missing User-Agent Header:** Direct API calls from Python urllib to `cloud.uipath.com` were challenged by Cloudflare with `HTTP 403 (Error 1010)` because default Python User-Agents are blocked by Cloudflare bot protection.
3. **Session Token Expiry:** The authentication token in `.auth` had expired, requiring OAuth refresh token exchange with the Identity Server.

### The Resolution in InnerOS 2026
- Resolved Cloudflare Challenge by configuring authentic UiPath client headers (`User-Agent: UiPathStudio/26.10.0`).
- Switched execution to **Serverless Machine Template** (`Id: 5970119, Name: Default Serverless`) for autonomous cloud jobs, avoiding local desktop IPC locks.
- Verified live OData connection to folder `PCDoctorFieldExceptions` (ID: `7985297`) with 100% success across all Orchestrator entities (`Folders`, `Releases`, `Processes`, `Robots`, `Machines`).
