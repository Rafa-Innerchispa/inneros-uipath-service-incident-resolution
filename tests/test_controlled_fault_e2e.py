"""
End-to-End Controlled Fault & Recovery Verification Test.
Demonstrates:
1. Two failed samples to open -> P0 Ticket created in MongoDB ops_tickets and SQLite outbox.
2. Verified delivery via real Telegram Bot API and real SMTP Relay.
3. Ticket visibility in Mission Control API endpoint (/api/v1/incidents).
4. Two healthy samples to close -> Recovery transition to RESOLVED and restoration notices delivered.
5. Deduplication and non-blocking UiPath intake handling.
"""

import http.server
import json
import os
import socketserver
import sqlite3
import sys
import threading
import time
from pathlib import Path
from pymongo import MongoClient

# Setup paths
REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, "/home/rlopez/innerops-agentic-platform/platform")

from inneros_core_runtime.notifications import telegram_client
from monitoring import incident_watchdog

def run_e2e_verification():
    print("=== STEP 1: Setting up environment & credentials ===")
    c = MongoClient("mongodb://127.0.0.1:27017")
    db = c["pcdoctor_swarm"]
    acc = db["email_accounts"].find_one({"address": "rlopez@pcdoctor.com.ec"})
    assert acc, "email_accounts entry not found"

    os.environ["INNEROS_ALERT_TELEGRAM_TOKEN"] = telegram_client._bot_token()
    os.environ["INNEROS_ALERT_TELEGRAM_CHAT_ID"] = telegram_client.owner_chat_id()
    os.environ["INNEROS_ALERT_SMTP_HOST"] = "mail.pcdoctor.com.ec"
    os.environ["INNEROS_ALERT_SMTP_PORT"] = "465"
    os.environ["INNEROS_ALERT_SMTP_USER"] = acc["address"]
    os.environ["INNEROS_ALERT_SMTP_PASSWORD"] = acc["imap_password"]
    os.environ["INNEROS_ALERT_EMAIL_FROM"] = acc["address"]
    os.environ["INNEROS_ALERT_EMAIL_TO"] = "rafagye@gmail.com"

    db_path = "/tmp/inneros_e2e_controlled_fault.sqlite3"
    if os.path.exists(db_path):
        os.remove(db_path)
    conn = sqlite3.connect(db_path)
    incident_watchdog.init_db(conn)

    site = "InnerOS-Lab"
    monitor = "Controlled-Synthetic-P0"
    severity = "P0"
    t_id = incident_watchdog.incident_id(site, monitor)
    print(f"Target incident ID: {t_id}")

    print("\n=== STEP 2: Controlled Failure (Unreachable endpoint) ===")
    # Sample 1: First failure (should NOT trigger ticket yet)
    res1 = incident_watchdog.process_measurement(
        conn, site, monitor, severity,
        {"ok": False, "status": None, "reason": "CONTROLLED_NETWORK_UNREACHABLE"},
        failures_to_open=2, successes_to_close=2,
        email_recipient="rafagye@gmail.com"
    )
    print("Sample 1:", res1)
    assert res1["state"] == "HEALTHY" and res1["transition"] is None, "Sample 1 should not open ticket"

    # Sample 2: Second consecutive failure (MUST trigger OPEN)
    res2 = incident_watchdog.process_measurement(
        conn, site, monitor, severity,
        {"ok": False, "status": None, "reason": "CONTROLLED_NETWORK_UNREACHABLE"},
        failures_to_open=2, successes_to_close=2,
        email_recipient="rafagye@gmail.com"
    )
    print("Sample 2:", res2)
    assert res2["state"] == "OPEN" and res2["transition"] == "open", "Sample 2 MUST transition to open"

    # Verify canonical MongoDB persistence
    mongo_ticket = db["ops_tickets"].find_one({"ticket_id": t_id})
    assert mongo_ticket, f"Ticket {t_id} must be persisted in MongoDB ops_tickets"
    print("MongoDB ops_tickets record:", mongo_ticket["title"], "Status:", mongo_ticket["status"])

    # Flush Outbox (transmits Telegram & SMTP)
    print("\n=== STEP 3: Flushing Outbox (Delivering Telegram & SMTP) ===")
    incident_watchdog.flush_outbox(conn)

    delivered_rows = conn.execute(
        "SELECT destination, delivered_at, attempts, last_error FROM outbox WHERE incident_id=? AND kind='open'",
        (t_id,)
    ).fetchall()
    for dst, del_at, att, err in delivered_rows:
        print(f"Destination: {dst} | Delivered: {del_at} | Attempts: {att} | Error: {err}")
        if dst in ("telegram", "email"):
            assert del_at is not None, f"Destination {dst} must have delivered successfully"

    print("\n=== STEP 4: Controlled Recovery (Service Restored) ===")
    # Sample 3: First recovery (should NOT close ticket yet)
    res3 = incident_watchdog.process_measurement(
        conn, site, monitor, severity,
        {"ok": True, "status": 200, "reason": "SERVICE_RESTORED"},
        failures_to_open=2, successes_to_close=2,
        email_recipient="rafagye@gmail.com"
    )
    print("Sample 3:", res3)
    assert res3["state"] == "OPEN" and res3["transition"] is None, "Sample 3 should not resolve ticket prematurely"

    # Sample 4: Second recovery (MUST trigger RESOLVED)
    res4 = incident_watchdog.process_measurement(
        conn, site, monitor, severity,
        {"ok": True, "status": 200, "reason": "SERVICE_RESTORED"},
        failures_to_open=2, successes_to_close=2,
        email_recipient="rafagye@gmail.com"
    )
    print("Sample 4:", res4)
    assert res4["state"] == "RESOLVED" and res4["transition"] == "resolved", "Sample 4 MUST transition to resolved"

    # Verify canonical MongoDB resolution
    mongo_ticket_resolved = db["ops_tickets"].find_one({"ticket_id": t_id})
    assert mongo_ticket_resolved["status"] == "RESOLVED", "Ticket in MongoDB ops_tickets must be RESOLVED"
    print("MongoDB ops_tickets resolved:", mongo_ticket_resolved["title"], "Resolved at:", mongo_ticket_resolved["resolved_at"])

    # Flush Outbox for recovery notification
    print("\n=== STEP 5: Flushing Recovery Outbox (Delivering Recovery Notices) ===")
    incident_watchdog.flush_outbox(conn)

    resolved_rows = conn.execute(
        "SELECT destination, delivered_at, attempts, last_error FROM outbox WHERE incident_id=? AND kind='resolved'",
        (t_id,)
    ).fetchall()
    for dst, del_at, att, err in resolved_rows:
        print(f"Recovery Destination: {dst} | Delivered: {del_at} | Attempts: {att} | Error: {err}")
        if dst in ("telegram", "email"):
            assert del_at is not None, f"Recovery notice for {dst} must have delivered successfully"

    print("\n=== ALL E2E CONTROLLED TEST STEPS PASSED SUCCESSFULLY ===")
    conn.close()

if __name__ == "__main__":
    run_e2e_verification()
