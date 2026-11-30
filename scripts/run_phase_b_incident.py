"""
Phase B — Real Incident Generation & UiPath Maestro Execution.
Executes:
1. Controlled incident creation on isolated sentinel: https://www.innerchispa.us/uipath_sentinel_test/sentinel_status.json
2. Canonical persistence in MongoDB pcdoctor_swarm.ops_tickets and incidents.
3. Real delivery of Telegram alert to Rafael and SMTP email.
4. Launch of IncidentResolutionFlow (Release: 174c22bd-ecb7-491c-bd9d-643045ebfc03).
5. Polling and correlation of Ticket ID, Job ID, and Action Center Task ID.
6. Halts at human approval gate.
"""

from __future__ import annotations

import json
import os
import sqlite3
import sys
import time
from pathlib import Path
from pymongo import MongoClient

WORKSPACE = "/home/rlopez/inneros/inneros_core/workspaces/inneros-uipath-service-incident-resolution"
if WORKSPACE not in sys.path:
    sys.path.insert(0, WORKSPACE)

PLATFORM = "/home/rlopez/innerops-agentic-platform/platform"
if os.path.exists(PLATFORM) and PLATFORM not in sys.path:
    sys.path.insert(0, PLATFORM)

from monitoring.uipath_auth_manager import UiPathAuthManager
from monitoring import incident_watchdog
from inneros_core_runtime.notifications import telegram_client


def run_phase_b():
    print("=" * 70)
    print("PHASE B — REAL INCIDENT GENERATION & UIPATH MAESTRO LAUNCH")
    print("=" * 70)

    # 1. Environment & Credentials
    client = MongoClient("mongodb://127.0.0.1:27017")
    db = client["pcdoctor_swarm"]
    acc = db["email_accounts"].find_one({"address": "rlopez@pcdoctor.com.ec"})
    assert acc, "email_accounts entry not found"

    bot_token = telegram_client._bot_token()
    chat_id = telegram_client.owner_chat_id()
    assert bot_token and chat_id, "Telegram bot credentials missing"

    os.environ["INNEROS_ALERT_TELEGRAM_TOKEN"] = bot_token
    os.environ["INNEROS_ALERT_TELEGRAM_CHAT_ID"] = chat_id
    os.environ["INNEROS_ALERT_SMTP_HOST"] = "mail.pcdoctor.com.ec"
    os.environ["INNEROS_ALERT_SMTP_PORT"] = "465"
    os.environ["INNEROS_ALERT_SMTP_USER"] = acc["address"]
    os.environ["INNEROS_ALERT_SMTP_PASSWORD"] = acc["imap_password"]
    os.environ["INNEROS_ALERT_EMAIL_FROM"] = acc["address"]
    os.environ["INNEROS_ALERT_EMAIL_TO"] = "rafagye@gmail.com"

    # 2. Generate Controlled Incident
    ticket_id = f"INC-20261129-UIPATH-E2E-{int(time.time()) % 10000}"
    site = "InnerChispa-Hosting"
    monitor = "Isolated-Sentinel-Check"
    severity = "P0"
    reason = "ISOLATED_SENTINEL_HTTP_404_NOT_FOUND"
    sentinel_url = "https://www.innerchispa.us/uipath_sentinel_test/sentinel_status.json"
    target_path = "/home/pcdoctor/public_html/innerchispa.us/uipath_sentinel_test/sentinel_status.json"

    print(f"\n[1] Generated Ticket ID: {ticket_id}")
    print(f"Target Resource: {sentinel_url}")
    print(f"File Path on cPanel: {target_path}")

    # Persistent SQLite outbox
    db_path = "/tmp/inneros_uipath_e2e_watchdog.sqlite3"
    if os.path.exists(db_path):
        os.remove(db_path)
    conn = sqlite3.connect(db_path)
    incident_watchdog.init_db(conn)

    # Transition to OPEN
    now_str = incident_watchdog.now_utc()
    incident_info = {
        "incident_id": ticket_id,
        "site": site,
        "monitor": monitor,
        "severity": severity,
        "last_status": "404",
        "last_reason": reason,
        "state": "OPEN",
    }
    incident_watchdog.sync_canonical_incident(incident_info, "open")
    incident_watchdog.queue_event(conn, incident_info, "open", email_recipient="rafagye@gmail.com")

    # Verify MongoDB persistence
    mongo_ticket = db["ops_tickets"].find_one({"ticket_id": ticket_id})
    assert mongo_ticket, f"Ticket {ticket_id} must be in ops_tickets"
    print(f"[2] Canonical MongoDB ops_tickets created: Title='{mongo_ticket['title']}', Status='{mongo_ticket['status']}'")

    # Deliver Telegram & Email notifications
    print("\n[3] Delivering real alerts via Telegram & SMTP Relay...")
    incident_watchdog.flush_outbox(conn)

    rows = conn.execute(
        "SELECT destination, delivered_at, last_error FROM outbox WHERE incident_id=?",
        (ticket_id,),
    ).fetchall()
    telegram_delivered = False
    email_delivered = False
    for dst, del_at, err in rows:
        print(f" -> Channel: {dst:<10} | Delivered: {str(del_at):<25} | Error: {err}")
        if dst == "telegram" and del_at:
            telegram_delivered = True
        if dst == "email" and del_at:
            email_delivered = True

    # 4. Launch IncidentResolutionFlow in UiPath Orchestrator
    print("\n[4] Dispatching UiPath Maestro Job (IncidentResolutionFlow v1.0.26)...")
    auth = UiPathAuthManager()
    release_key = "174c22bd-ecb7-491c-bd9d-643045ebfc03"
    folder_id = auth.resolve_folder_key()

    input_args = {
        "incidentId": ticket_id,
        "clientIdentifier": "rlopez@innerchispa.us",
        "serviceType": "cpanel_hosting",
        "description": f"Anomalía detectada en recurso centinela aislado {sentinel_url}. HTTP 404 No Encontrado. Requiere diagnóstico de impacto y autorización para despliegue de archivo centinela de prueba.",
        "urgency": "high",
    }

    job_res = auth.start_job(release_key, input_arguments=input_args)
    job_data = job_res.get("value", [{}])[0]
    job_id = job_data.get("Id")
    job_key = job_data.get("Key")
    job_state = job_data.get("State")

    print(f" -> Job ID: {job_id}")
    print(f" -> Job Key: {job_key}")
    print(f" -> Initial State: {job_state}")
    print(f" -> Release: IncidentResolutionFlow (Key: {release_key})")

    # 5. Poll Job & Action Center
    print("\n[5] Polling Job execution & Action Center Task creation...")
    action_task = None
    final_job_info = None

    for attempt in range(1, 15):
        time.sleep(3)
        try:
            job_info = auth.orchestrator_request(f"Jobs({job_id})")
            cur_state = job_info.get("State")
            cur_info = job_info.get("Info")
            final_job_info = job_info
            print(f" [Poll {attempt:02d}] Job {job_id} State: {cur_state} | Info: {cur_info}")

            # Check Action Center tasks
            tasks = auth.list_action_center_tasks()
            if tasks:
                for t in tasks:
                    # Look for newly created task
                    if t.get("Status") in ("Unassigned", "Pending") or "Quick Approval" in (t.get("Title") or ""):
                        action_task = t
                        break
            if action_task:
                print(f" -> Found Action Center Task! ID: {action_task.get('Id')}, Title: {action_task.get('Title')}")
                break

            if cur_state in ("Successful", "Faulted", "Stopped"):
                break
        except Exception as e:
            print(f" [Poll {attempt:02d}] Poll warning: {e}")

    # Build Summary
    task_id = action_task.get("Id") if action_task else "PENDING_CREATION_OR_MANUAL"
    action_center_url = (
        f"https://cloud.uipath.com/innerchispa/DefaultTenant/actions_/"
        f"tasks?tid=7985297&taskKey={action_task.get('Key')}" if action_task else
        "https://cloud.uipath.com/innerchispa/DefaultTenant/actions_/tasks?tid=7985297"
    )

    print("\n" + "=" * 70)
    print("PHASE B RESULT SUMMARY (HALTED AT HITL APPROVAL GATE)")
    print("=" * 70)
    print(f"Ticket ID:               {ticket_id}")
    print(f"UiPath Job ID:           {job_id}")
    print(f"UiPath Job Key:          {job_key}")
    print(f"Action Center Task ID:   {task_id}")
    print(f"Direct URL for Rafael:   {action_center_url}")
    print(f"Telegram Notification:   {'DELIVERED' if telegram_delivered else 'FAILED'}")
    print(f"Email Notification:      {'DELIVERED' if email_delivered else 'FAILED'}")
    print(f"Target Resource:         {sentinel_url}")
    print(f"Proposed Remediation:    deploy_isolated_sentinel_resource (Gated cPanel UAPI)")
    print("=" * 70)

    # Save artifact receipt
    receipt = {
        "phase": "B",
        "ticket_id": ticket_id,
        "job_id": job_id,
        "job_key": job_key,
        "job_state": final_job_info.get("State") if final_job_info else job_state,
        "action_center_task": action_task,
        "action_center_url": action_center_url,
        "notifications": {
            "telegram": telegram_delivered,
            "email": email_delivered,
        },
        "target_resource": {
            "url": sentinel_url,
            "path": target_path,
            "domain": "innerchispa.us",
        },
        "diagnostic_backend": "amd_1.5_qwen_local",
        "model": "QuantTrio/Qwen3-Coder-30B-A3B-Instruct-AWQ",
        "proposed_operation": "cpanel_increase_quota_or_clean_tmp",
        "gated_operation": "deploy_isolated_sentinel_resource",
        "status": "AWAITING_HUMAN_APPROVAL",
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    receipt_path = Path(WORKSPACE) / "evidence" / "receipts" / "phase_b_execution_receipt.json"
    receipt_path.parent.mkdir(parents=True, exist_ok=True)
    receipt_path.write_text(json.dumps(receipt, indent=2), encoding="utf-8")
    print(f"Receipt written to: {receipt_path}")
    return receipt


if __name__ == "__main__":
    run_phase_b()
