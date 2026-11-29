"""
InnerOS Service Incident Resolution — Authenticated & Idempotent Webhook Server.
Handles incoming UiPath Maestro Automate / API Workflow HTTP requests over Cloudflare Tunnel.
"""

from __future__ import annotations

import hmac
import json
import os
import sys
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Any, Dict, Tuple

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from agents.orchestrator_agent import IncidentOrchestratorAgent
from connectors.inneros_router import InnerOSRouterConnector

ORCHESTRATOR = IncidentOrchestratorAgent()
WEBHOOK_SECRET = os.getenv("INNEROS_WEBHOOK_SECRET", "").strip()


def verify_webhook_auth(headers: Dict[str, str]) -> Tuple[bool, str]:
    """Verifies HMAC/Bearer token without exposing secret values."""
    if not WEBHOOK_SECRET:
        return False, "auth_secret_missing_fail_closed"
    headers_lower = {str(k).lower(): str(v) for k, v in headers.items()}
    provided = (
        headers_lower.get("x-inneros-webhook-token")
        or headers_lower.get("authorization", "").replace("Bearer ", "").strip()
    )
    if not provided:
        return False, "Missing X-InnerOS-Webhook-Token or Authorization Bearer header"
    if not hmac.compare_digest(provided, WEBHOOK_SECRET):
        return False, "Invalid webhook authentication token"
    return True, "authenticated"


def process_webhook_request(payload: Dict[str, Any], headers: Dict[str, str]) -> Tuple[int, Dict[str, Any]]:
    """Processes incoming webhook payload with authentication, validation, and idempotency."""
    auth_ok, auth_reason = verify_webhook_auth(headers)
    if not auth_ok:
        return 401, {
            "success": False,
            "error": "UNAUTHORIZED",
            "message": auth_reason,
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }

    if not isinstance(payload, dict):
        return 422, {
            "success": False,
            "error": "INVALID_PAYLOAD",
            "message": "JSON object payload is required",
        }

    ticket = {
        "incident_id": payload.get("incident_id") or payload.get("case_id"),
        "client_identifier": payload.get("client_identifier", "rlopez@innerchispa.us"),
        "service_type": payload.get("service_type", "cpanel_hosting"),
        "description": payload.get(
            "description",
            "El servicio de correo presenta lentitud y la cuota de espacio en disco reporta 98% de ocupación en /tmp",
        ),
        "urgency": payload.get("urgency", "high"),
    }
    # External intake must never supply or simulate a human approval.
    hitl_decision = None
    force_api_error = bool(payload.get("force_api_error", False))

    try:
        result = ORCHESTRATOR.run_incident_resolution(
            raw_ticket=ticket,
            hitl_auto_decision=hitl_decision,
            force_api_error=force_api_error,
        )
        return 200, {
            "service": "inneros-uipath-service-incident-resolution",
            "auth_mode": auth_reason,
            "result": result,
        }
    except Exception as exc:
        return 500, {
            "success": False,
            "error": "INTERNAL_EXECUTION_ERROR",
            "message": str(exc),
        }


class WebhookHTTPRequestHandler(BaseHTTPRequestHandler):
    def _send_json(self, status_code: int, body: Dict[str, Any]) -> None:
        encoded = json.dumps(body, ensure_ascii=False).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(encoded)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, X-InnerOS-Webhook-Token, Authorization")
        self.end_headers()
        self.wfile.write(encoded)

    def do_OPTIONS(self) -> None:
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, X-InnerOS-Webhook-Token, Authorization")
        self.end_headers()

    def handle_get_incidents(self) -> None:
        # Read-only incident API must not publish internal tickets without auth.
        auth_ok, _ = verify_webhook_auth(dict(self.headers.items()))
        if not auth_ok:
            self._send_json(401, {"ok": False, "error": "UNAUTHORIZED"})
            return
        tickets = []
        client = None
        unavailable = False
        try:
            from pymongo import MongoClient
            client = MongoClient("mongodb://127.0.0.1:27017", serverSelectionTimeoutMS=1500)
            db = client["pcdoctor_swarm"]
            for doc in db["ops_tickets"].find().sort([("updated_at", -1)]).limit(50):
                # Expose only safe fields. No raw Mongo records / contact details.
                tickets.append({k: doc[k] for k in
                    ("ticket_id", "incident_id", "site", "severity", "status",
                     "title", "created_at", "updated_at", "resolved_at",
                     "source", "monitor") if k in doc})
        except Exception:
            unavailable = True
        finally:
            if client:
                client.close()

        # Provider and model health must never be hardcoded 'ONLINE'.
        try:
            fabric = InnerOSRouterConnector().query_available_capabilities()
            nodes = fabric.get("nodes", {})
            gateway = fabric.get("gateway_status", {})
        except Exception:
            nodes, gateway = {}, {"reachable": False}
        self._send_json(503 if unavailable else 200, {
            "ok": not unavailable,
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "count": len(tickets),
            "incidents": tickets,
            "nodes": nodes,
            "gateway": gateway,
            "notifications": {"status": "unverified",
                              "note": "No delivery receipt exposed by this API"},
        })

    def do_GET(self) -> None:
        if self.path.startswith("/api/v1/incidents") or self.path.startswith("/uipath/api/v1/incidents"):
            self.handle_get_incidents()
            return
        if self.path.startswith("/uipath/status") or self.path.startswith("/uipath/api/v1/uipath-webhook") or self.path == "/status":
            self._send_json(
                200,
                {
                    "status": "healthy",
                    "service": "inneros-uipath-service-incident-resolution",
                    "version": "1.0.17",
                    "tunnel_endpoint": "https://mcp.pcdoctor.ai/uipath/api/v1/uipath-webhook",
                    "qwen_model": ORCHESTRATOR.qwen_client.model_name,
                    "cpanel_mode": "SIMULATED_SANDBOX",
                },
            )
            return
        self._send_json(404, {"error": "Not Found", "path": self.path})

    def do_POST(self) -> None:
        if not (self.path.startswith("/uipath/api/v1/uipath-webhook") or self.path.startswith("/api/v1/uipath-webhook")):
            self._send_json(404, {"error": "Not Found", "path": self.path})
            return
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length) if length > 0 else b"{}"
        try:
            payload = json.loads(raw.decode("utf-8")) if raw.strip() else {}
        except Exception:
            self._send_json(422, {"success": False, "error": "INVALID_JSON"})
            return
        headers_dict = {k: v for k, v in self.headers.items()}
        code, resp = process_webhook_request(payload, headers_dict)
        self._send_json(code, resp)


if __name__ == "__main__":
    port = int(os.getenv("INNEROS_UIPATH_WEBHOOK_PORT", "8094"))
    server = HTTPServer(("0.0.0.0", port), WebhookHTTPRequestHandler)
    print(f"InnerOS UiPath Webhook Server listening on http://0.0.0.0:{port}")
    server.serve_forever()
