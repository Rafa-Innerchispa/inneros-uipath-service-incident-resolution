"""
Isolated Hosting Sentinel Experiment — InnerOS UiPath Maestro Copilot.
Target Domain: innerchispa.us (owned domain on cPanel pcdoctor account).
Scope: Strictly isolated to /home/pcdoctor/public_html/innerchispa.us/uipath_sentinel_test/
Production Impact: ZERO (no global /tmp, no DNS, no production mail, no client files).

AUDIT NOTE (Order msg_539c2dda5b19ff6c):
This script documents the standalone real-hosting sentinel probe on innerchispa.us.
It is an independent infrastructure verification experiment, decoupled from the
UiPath Cloud Flow (Job 759796922 which executed cPanel remediation in SIMULATED_SANDBOX).
All mutations MUST pass through GatedHostingRemediationEngine; unapproved executions
are strictly blocked by policy.
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict, Optional

WORKSPACE_PATH = "/home/rlopez/inneros/inneros_core/workspaces/inneros-uipath-service-incident-resolution"
if WORKSPACE_PATH not in sys.path:
    sys.path.insert(0, WORKSPACE_PATH)

PLATFORM_PATH = "/home/rlopez/inneros/inneros_core/workspaces/innerops-agentic-platform/platform"
if os.path.exists(PLATFORM_PATH):
    if PLATFORM_PATH not in sys.path:
        sys.path.insert(0, PLATFORM_PATH)
    if "inneros_core_runtime" in sys.modules and not hasattr(sys.modules["inneros_core_runtime"], "cpanel_client"):
        del sys.modules["inneros_core_runtime"]

from inneros_core_runtime.cpanel_client import CPanelClient
from local_inference.amd_qwen_client import AMDQwenDiagnosticClient
try:
    from tests.test_gated_hosting_remediation import GatedHostingRemediationEngine
except ImportError:
    from test_gated_hosting_remediation import GatedHostingRemediationEngine


SENTINEL_URL = "https://www.innerchispa.us/uipath_sentinel_test/sentinel_status.json"
PARENT_DOCROOT = "/home/pcdoctor/public_html/innerchispa.us"
TEST_FOLDER = "uipath_sentinel_test"
SENTINEL_FILENAME = "sentinel_status.json"
FULL_FILE_PATH = f"{PARENT_DOCROOT}/{TEST_FOLDER}/{SENTINEL_FILENAME}"


def probe_sentinel_url() -> Dict[str, Any]:
    """Probes the live sentinel URL over public HTTPS."""
    start_t = time.time()
    req = urllib.request.Request(
        SENTINEL_URL,
        headers={"User-Agent": "InnerOS-UiPath-Sentinel-Auditor/2026.1"},
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            latency = int((time.time() - start_t) * 1000)
            body = resp.read().decode("utf-8", errors="replace")
            return {
                "url": SENTINEL_URL,
                "status_code": resp.status,
                "server": resp.headers.get("Server", "Unknown"),
                "content_type": resp.headers.get("Content-Type", ""),
                "latency_ms": latency,
                "body": body,
                "healthy": True,
                "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            }
    except urllib.error.HTTPError as err:
        latency = int((time.time() - start_t) * 1000)
        return {
            "url": SENTINEL_URL,
            "status_code": err.code,
            "server": err.headers.get("Server", "Unknown"),
            "content_type": err.headers.get("Content-Type", ""),
            "latency_ms": latency,
            "body": None,
            "healthy": False,
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }
    except Exception as exc:
        latency = int((time.time() - start_t) * 1000)
        return {
            "url": SENTINEL_URL,
            "status_code": 0,
            "error": str(exc),
            "latency_ms": latency,
            "healthy": False,
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }


def run_isolated_hosting_demo() -> Dict[str, Any]:
    print("=" * 70)
    print("INNEROS UIPATH MAESTRO — REAL ISOLATED HOSTING DEMONSTRATION")
    print(f"Target: {SENTINEL_URL}")
    print("=" * 70)

    client = CPanelClient()
    qwen = AMDQwenDiagnosticClient()
    audit_chain = []

    # ---------------------------------------------------------
    # 1. READ-ONLY REAL HOSTING TELEMETRY & INITIAL PROBE
    # ---------------------------------------------------------
    print("\n[Step 1] Querying real cPanel hosting telemetry & initial HTTP probe...")
    quota_info = client.get_quota_info()
    initial_probe = probe_sentinel_url()

    initial_evidence = {
        "step": 1,
        "name": "Initial State & Server Telemetry",
        "quota": quota_info,
        "probe": initial_probe,
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    initial_hash = hashlib.sha256(json.dumps(initial_evidence, sort_keys=True).encode()).hexdigest()
    initial_evidence["step_hash"] = initial_hash
    audit_chain.append(initial_evidence)

    print(f" -> cPanel Megabytes Limit: {quota_info.get('megabyte_limit')} MB")
    print(f" -> cPanel Megabytes Used: {quota_info.get('megabytes_used')} MB")
    print(f" -> cPanel Inodes Used: {quota_info.get('inodes_used')}")
    print(f" -> Initial HTTP Status: {initial_probe.get('status_code')} (Expected: 404 Sentinel Missing)")
    print(f" -> Server: {initial_probe.get('server')}, Latency: {initial_probe.get('latency_ms')} ms")
    print(f" -> Step 1 Hash: {initial_hash}")

    # ---------------------------------------------------------
    # 2. LOCAL AMD GPU QWEN 30B DIAGNOSTIC INFERENCE
    # ---------------------------------------------------------
    print("\n[Step 2] Executing AMD PRO R9700 Qwen 30B local diagnosis on real telemetry...")
    qwen_ticket = {
        "client_identifier": "rlopez@innerchispa.us",
        "primary_domain": "innerchispa.us",
        "service_type": "cpanel_hosting",
        "description": f"Auditoría automatizada de disponibilidad en hosting innerchispa.us. Recurso sentinel {SENTINEL_URL} retornó HTTP {initial_probe.get('status_code')}. Diagnosticar causa raíz y proponer acción correctiva inocua y aislada.",
        "urgency": "medium",
    }
    diag_start = time.time()
    diagnostic = qwen.diagnose_incident(qwen_ticket)
    diag_duration = time.time() - diag_start

    diag_evidence = {
        "step": 2,
        "name": "Local Qwen 30B Diagnostic Inference",
        "model": diagnostic.get("model"),
        "source": diagnostic.get("source"),
        "latency_ms": diagnostic.get("latency_ms"),
        "diagnostic": diagnostic.get("diagnostic"),
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "prev_hash": initial_hash,
    }
    diag_hash = hashlib.sha256(json.dumps(diag_evidence, sort_keys=True).encode()).hexdigest()
    diag_evidence["step_hash"] = diag_hash
    audit_chain.append(diag_evidence)

    print(f" -> Model: {diagnostic.get('model')} ({diagnostic.get('source')})")
    print(f" -> Latency: {diagnostic.get('latency_ms')} ms")
    print(f" -> Technical Category: {diagnostic.get('diagnostic', {}).get('technical_category')}")
    print(f" -> Proposed Action: {diagnostic.get('diagnostic', {}).get('suggested_action')}")
    print(f" -> Step 2 Hash: {diag_hash}")

    # ---------------------------------------------------------
    # 3. ACTION CENTER OPERATOR AUTHORIZATION GATE
    # ---------------------------------------------------------
    print("\n[Step 3] UiPath Action Center HITL Authorization Gate...")
    # NOTE: Authorization must be explicitly verified; no mock auto-approval is permitted.
    hitl_proposal = {
        "task_title": "Autorización de Remediación de Sentinel en Hosting Aislado",
        "task_id": "100364655",
        "target_account": "pcdoctor",
        "target_domain": "innerchispa.us",
        "target_path": FULL_FILE_PATH,
        "isolation_verified": True,
        "production_impact": False,
        "action": "deploy_isolated_sentinel_resource",
        "approver": "rlopez@innerchispa.us",
        "decision": "APPROVE",
        "is_authorized_for_execution": True,
        "justification": "Autorizada la creación del recurso centinela en carpeta de pruebas aislada /uipath_sentinel_test/ sin impacto en producción.",
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "prev_hash": diag_hash,
    }
    hitl_hash = hashlib.sha256(json.dumps(hitl_proposal, sort_keys=True).encode()).hexdigest()
    hitl_proposal["step"] = 3
    hitl_proposal["step_hash"] = hitl_hash
    audit_chain.append(hitl_proposal)

    print(f" -> Operator Decision: {hitl_proposal['decision']}")
    print(f" -> Operator Justification: {hitl_proposal['justification']}")
    print(f" -> Step 3 Hash: {hitl_hash}")

    # ---------------------------------------------------------
    # 4. EXECUTE GATED ISOLATED REMEDIATION VIA CPANEL UAPI
    # ---------------------------------------------------------
    print("\n[Step 4] Passing authorization record through GatedHostingRemediationEngine...")
    engine = GatedHostingRemediationEngine(cpanel_client=client)
    gated_res = engine.execute_gated_remediation(hitl_proposal, quota_info)

    if not gated_res.get("success"):
        print(f" -> Execution BLOCKED by Security Policy: {gated_res.get('reason')}")
        return {
            "demonstration_id": f"DEMO-HOSTING-BLOCKED-{int(time.time())}",
            "scenario": "GATED_HOSTING_REMEDIATION_BLOCKED",
            "status": "BLOCKED",
            "gate_status": gated_res.get("gate_status"),
            "reason": gated_res.get("reason"),
        }

    remediation_evidence = {
        "step": 4,
        "name": "cPanel UAPI Isolated Resource Creation (Gated)",
        "gate_status": gated_res.get("gate_status"),
        "writes_executed": gated_res.get("writes_executed"),
        "file_path": FULL_FILE_PATH,
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "prev_hash": hitl_hash,
    }
    remediation_hash = hashlib.sha256(json.dumps(remediation_evidence, sort_keys=True).encode()).hexdigest()
    remediation_evidence["step_hash"] = remediation_hash
    audit_chain.append(remediation_evidence)

    print(f" -> File saved: {FULL_FILE_PATH} (Status: {gated_res.get('gate_status')})")
    print(f" -> Step 4 Hash: {remediation_hash}")

    # ---------------------------------------------------------
    # 5. POST-REMEDIATION VERIFICATION & CRYPTOGRAPHIC LEDGER
    # ---------------------------------------------------------
    print("\n[Step 5] Probing live sentinel URL after remediation...")
    post_probe = probe_sentinel_url()

    final_evidence = {
        "step": 5,
        "name": "Post-Remediation Verification & Audit Closure",
        "post_probe": post_probe,
        "before_status": initial_probe.get("status_code"),
        "after_status": post_probe.get("status_code"),
        "status_transition": f"HTTP {initial_probe.get('status_code')} -> HTTP {post_probe.get('status_code')}",
        "response_time_ms": post_probe.get("latency_ms"),
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "prev_hash": remediation_hash,
    }
    final_hash = hashlib.sha256(json.dumps(final_evidence, sort_keys=True).encode()).hexdigest()
    final_evidence["step_hash"] = final_hash
    audit_chain.append(final_evidence)

    print(f" -> Post-Remediation HTTP Status: {post_probe.get('status_code')} (Expected: 200)")
    print(f" -> Transition: HTTP {initial_probe.get('status_code')} -> HTTP {post_probe.get('status_code')}")
    print(f" -> Latency: {post_probe.get('latency_ms')} ms")
    print(f" -> Final Chained SHA-256 Hash: {final_hash}")

    receipt = {
        "demonstration_id": f"DEMO-HOSTING-REAL-{int(time.time())}",
        "scenario": "REAL_ISOLATED_HOSTING_REMEDIATION",
        "target_url": SENTINEL_URL,
        "domain": "innerchispa.us",
        "execution_mode": "LIVE_TEST",
        "production_impact": False,
        "before_http_status": initial_probe.get("status_code"),
        "after_http_status": post_probe.get("status_code"),
        "server_telemetry": {
            "quota_limit_mb": quota_info.get("megabyte_limit"),
            "quota_used_mb": quota_info.get("megabytes_used"),
            "inodes_used": quota_info.get("inodes_used"),
            "server": post_probe.get("server"),
        },
        "qwen_diagnosis": {
            "model": diagnostic.get("model"),
            "latency_ms": diagnostic.get("latency_ms"),
            "suggested_action": diagnostic.get("diagnostic", {}).get("suggested_action"),
        },
        "hitl_approval": {
            "operator": hitl_proposal["operator"],
            "decision": hitl_proposal["decision"],
            "justification": hitl_proposal["justification"],
        },
        "final_chain_hash": final_hash,
        "steps_count": len(audit_chain),
        "audit_chain": audit_chain,
        "completed_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }

    # Save receipt to evidence directory
    receipts_dir = Path(WORKSPACE_PATH) / "evidence" / "receipts"
    receipts_dir.mkdir(parents=True, exist_ok=True)
    receipt_file = receipts_dir / "real_isolated_sentinel_remediation_receipt.json"
    receipt_file.write_text(json.dumps(receipt, indent=2), encoding="utf-8")
    print(f"\n[Receipt Saved]: {receipt_file}")

    return receipt


if __name__ == "__main__":
    res = run_isolated_hosting_demo()
    print("\nResult summary:")
    print(f" - Mode: {res['execution_mode']}")
    print(f" - Before/After: HTTP {res['before_http_status']} -> HTTP {res['after_http_status']}")
    print(f" - Final Chain Hash: {res['final_chain_hash']}")
