"""Local-first incident monitor for InnerOS / UiPath.

Fail-safe requirements:
* Runs on the independent Intel 1.4 node, NEVER on monitored AMD 1.5.
* Writes incident records to a durable SQLite database before notifications.
* Sends Telegram and SMTP notifications using configured credentials.
* Optional UiPath intake forwarding, NEVER authorize remediation.
* No default/placeholder credentials, no simulated 'healthy' statuses.
* Event sources are explicitly configured. Avoid customer production changes.
"""
from __future__ import annotations
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
import smtplib
import sqlite3
import ssl
import time
import urllib.error
import urllib.parse
import urllib.request
from email.message import EmailMessage
from pathlib import Path


def now_utc():
    return datetime.now(timezone.utc).isoformat()


def required_env(name):
    value = os.environ.get(name, "").strip()
    if not value:
        raise RuntimeError(f"Missing required configuration: {name}")
    return value


def probe(url, timeout=4):
    """Unconfigured URLs are not health checks. Only HTTP 2xx is healthy."""
    if not url or not url.startswith(("http://", "https://")):
        return {"ok": False, "reason": "NO_VALID_TARGET", "status": None}
    req = urllib.request.Request(url, headers={"User-Agent": "InnerOS-UIPATH-Watchdog/1"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as res:
            return {"ok": 200 <= res.status < 300, "status": res.status, "reason": "HTTP"}
    except urllib.error.HTTPError as exc:
        return {"ok": False, "status": exc.code, "reason": "HTTP_ERROR"}
    except Exception as exc:
        return {"ok": False, "status": None, "reason": type(exc).__name__}


def incident_id(site, name):
    # Stable identity for deduplication, no PII.
    return "MON-" + hashlib.sha256(f"{site}/{name}".encode()).hexdigest()[:16].upper()


def init_db(conn):
    conn.execute("""CREATE TABLE IF NOT EXISTS incidents (
      incident_id TEXT PRIMARY KEY, site TEXT NOT NULL, monitor TEXT NOT NULL,
      severity TEXT NOT NULL, state TEXT NOT NULL, opened_at TEXT NOT NULL,
      updated_at TEXT NOT NULL, last_status TEXT NOT NULL, last_reason TEXT NOT NULL,
      failed_count INTEGER NOT NULL DEFAULT 0, healthy_count INTEGER NOT NULL DEFAULT 0
    )""")
    conn.execute("""CREATE TABLE IF NOT EXISTS outbox (
      id INTEGER PRIMARY KEY AUTOINCREMENT, incident_id TEXT NOT NULL,
      kind TEXT NOT NULL, destination TEXT NOT NULL, payload TEXT NOT NULL,
      delivered_at TEXT, attempts INTEGER NOT NULL DEFAULT 0, last_error TEXT,
      UNIQUE(incident_id, kind, destination)
    )""")
    conn.commit()


def queue_event(conn, incident, kind, email_recipient):
    event = {
        "event_id": incident["incident_id"] + ":" + kind,
        "incident_id": incident["incident_id"],
        "site": incident["site"],
        "monitor": incident["monitor"],
        "severity": incident["severity"],
        "state": "OPEN" if kind == "open" else "RESOLVED",
        "timestamp_utc": now_utc(),
        "reason": incident["last_reason"],
        "status": incident["last_status"],
        "source": "inneros-watchdog",
        "needs_human_approval": True,
        "automatic_remediation": False,
    }
    payload = json.dumps(event, separators=(",", ":"))
    for destination in ["telegram", "email", "uipath"]:
        if destination == "email" and not email_recipient:
            continue
        conn.execute("INSERT OR IGNORE INTO outbox(incident_id,kind,destination,payload) VALUES (?,?,?,?)",
                     (incident["incident_id"], kind, destination, payload))
    conn.commit()


def process_measurement(conn, site, monitor, severity, result, failures_to_open=2, successes_to_close=2, email_recipient=""):
    """Pure transition logic with persistent state and deduplicated notifications."""
    key = incident_id(site, monitor)
    row = conn.execute("SELECT state,failed_count,healthy_count FROM incidents WHERE incident_id=?", (key,)).fetchone()
    state, failures, successes = row if row else ("HEALTHY", 0, 0)
    failures = 0 if result["ok"] else failures + 1
    successes = successes + 1 if result["ok"] else 0
    status = str(result.get("status") if result.get("status") is not None else "UNREACHABLE")
    reason = str(result.get("reason", "UNKNOWN"))[:100]
    transition = None
    if state in ("HEALTHY", "RESOLVED") and failures >= failures_to_open:
        state, transition = "OPEN", "open"
    elif state == "OPEN" and successes >= successes_to_close:
        state, transition = "RESOLVED", "resolved"
    conn.execute("""INSERT INTO incidents
        (incident_id,site,monitor,severity,state,opened_at,updated_at,last_status,last_reason,failed_count,healthy_count)
        VALUES(?,?,?,?,?,?,?,?,?,?,?)
        ON CONFLICT(incident_id) DO UPDATE SET state=excluded.state,updated_at=excluded.updated_at,
        last_status=excluded.last_status,last_reason=excluded.last_reason,
        failed_count=excluded.failed_count,healthy_count=excluded.healthy_count""",
        (key,site,monitor,severity,state,now_utc(),now_utc(),status,reason,failures,successes))
    conn.commit()
    if transition:
        info={"incident_id":key,"site":site,"monitor":monitor,"severity":severity,
              "last_status":status,"last_reason":reason}
        queue_event(conn,info,transition,email_recipient)
    return {"incident_id":key,"state":state,"transition":transition,"failed_count":failures,"healthy_count":successes}


def transmit(destination, event, timeout=6):
    """All outputs fail closed; never leak tokens or include secrets in errors."""
    if destination == "telegram":
        token=required_env("INNEROS_ALERT_TELEGRAM_TOKEN")
        chat=required_env("INNEROS_ALERT_TELEGRAM_CHAT_ID")
        text=(f"{'🚨' if event['state']=='OPEN' else '✅'} InnerOS {event['state']}\n"
              f"Ticket: {event['incident_id']}\nSite: {event['site']}\nService: {event['monitor']}\n"
              f"Severity: {event['severity']}\nDetected: {event['timestamp_utc']}\n"
              f"Result: {event['status']} ({event['reason']})\n"
              "No automatic remediation has been performed.")
        url="https://api.telegram.org/bot"+token+"/sendMessage"
        data=urllib.parse.urlencode({"chat_id":chat,"text":text}).encode()
        req=urllib.request.Request(url,data=data,method="POST")
        with urllib.request.urlopen(req,timeout=timeout) as resp:
            answer=json.loads(resp.read().decode())
            if not answer.get("ok"): raise RuntimeError("TELEGRAM_REJECTED")
    elif destination == "email":
        smtp_host=required_env("INNEROS_ALERT_SMTP_HOST")
        smtp_user=required_env("INNEROS_ALERT_SMTP_USER")
        smtp_password=required_env("INNEROS_ALERT_SMTP_PASSWORD")
        recipient=required_env("INNEROS_ALERT_EMAIL_TO")
        sender=required_env("INNEROS_ALERT_EMAIL_FROM")
        port=int(os.environ.get("INNEROS_ALERT_SMTP_PORT","587"))
        msg=EmailMessage()
        msg["Subject"]=f"[InnerOS {event['severity']}] {event['state']} {event['site']}/{event['monitor']}"
        msg["From"],msg["To"]=sender,recipient
        msg.set_content(json.dumps(event,ensure_ascii=False,indent=2))
        with smtplib.SMTP(smtp_host,port,timeout=timeout) as server:
            server.starttls(context=ssl.create_default_context())
            server.login(smtp_user,smtp_password)
            server.send_message(msg)
    elif destination == "uipath":
        url=required_env("INNEROS_UIPATH_INTAKE_URL")
        # Requires production auth on intake. Never use "auth optional dev mode".
        token=required_env("INNEROS_UIPATH_INTAKE_TOKEN")
        if not url.startswith("https://"):
            raise RuntimeError("UIPATH_INTAKE_TLS_REQUIRED")
        data=json.dumps({"incident_id":event["event_id"],"source_event_id":event["event_id"],
            "client_identifier":event["site"],"service_type":"infrastructure_monitor",
            "description":f"{event['site']}: {event['monitor']} {event['state']} ({event['reason']})",
            "urgency":"critical" if event["severity"]=="P0" else "high",
            "event":event}).encode()
        req=urllib.request.Request(url,data=data,headers={
            "Content-Type":"application/json","X-InnerOS-Webhook-Token":token,
            "Idempotency-Key":event["event_id"]},method="POST")
        with urllib.request.urlopen(req,timeout=timeout) as res:
            if not 200 <= res.status < 300: raise RuntimeError("INTAKE_HTTP_FAILURE")
    else:
        raise ValueError("Unknown destination")


def flush_outbox(conn, max_attempts=20):
    rows=conn.execute("""SELECT id,destination,payload,attempts FROM outbox
                          WHERE delivered_at IS NULL AND attempts < ? ORDER BY id LIMIT 50""",(max_attempts,)).fetchall()
    for id_,dst,payload,attempts in rows:
        try:
            transmit(dst,json.loads(payload))
            conn.execute("UPDATE outbox SET delivered_at=?,attempts=attempts+1,last_error=NULL WHERE id=?",
                        (now_utc(),id_))
        except Exception as exc:
            # Deliberately exclude exception strings (may embed endpoints, tokens, PII).
            conn.execute("UPDATE outbox SET attempts=attempts+1,last_error=? WHERE id=?",
                        (type(exc).__name__,id_))
        conn.commit()


def load_config(path):
    obj=json.loads(Path(path).read_text())
    if not isinstance(obj,dict) or not isinstance(obj.get("monitors"),list) or not obj["monitors"]:
        raise ValueError("Nonempty monitors[] required")
    seen=set()
    for item in obj["monitors"]:
        for field in ("site","name","url","severity"):
            if not isinstance(item.get(field),str) or not item[field].strip():
                raise ValueError("Every monitor requires site,name,url,severity")
        key=(item["site"],item["name"])
        if key in seen: raise ValueError("Duplicate site/name")
        seen.add(key)
        if item["severity"] not in ("P0","P1","P2"):
            raise ValueError("Invalid severity")
        if not item["url"].startswith(("http://","https://")):
            raise ValueError("Expected http(s) health URL")
    return obj


def one_cycle(conn,config):
    result=[]
    for m in config["monitors"]:
        status=probe(m["url"],min(float(m.get("timeout_seconds",4)),10))
        result.append(process_measurement(conn,m["site"],m["name"],m["severity"],status,
                int(m.get("failures_to_open",2)),int(m.get("successes_to_close",2)),
                os.environ.get("INNEROS_ALERT_EMAIL_TO","")))
    flush_outbox(conn)
    return result


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--config",required=True)
    parser.add_argument("--db",default=os.environ.get("INNEROS_INCIDENT_DB","/var/lib/inneros-uipath/monitor.sqlite3"))
    parser.add_argument("--once",action="store_true")
    parser.add_argument("--interval",type=int,default=30)
    args=parser.parse_args()
    if args.interval<10:raise SystemExit("Minimum interval 10 seconds")
    if not os.environ.get("INNEROS_ALERT_TELEGRAM_TOKEN"):
        raise SystemExit("Telegram must be configured before activation")
    if not os.environ.get("INNEROS_ALERT_TELEGRAM_CHAT_ID"):
        raise SystemExit("Telegram recipient must be configured before activation")
    config=load_config(args.config)
    db=Path(args.db);db.parent.mkdir(parents=True,exist_ok=True)
    conn=sqlite3.connect(db)
    init_db(conn)
    try:
        while True:
            print(json.dumps({"checked_at":now_utc(),"results":one_cycle(conn,config)}),flush=True)
            if args.once:break
            time.sleep(args.interval)
    finally:conn.close()


if __name__=="__main__":
    main()
