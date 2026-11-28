"""
InnerOS Capability Router & MCP Connector.
Queries active platform services, node health, and routes capabilities.
"""

import urllib.request
import json
import os
from typing import Dict, Any, Optional

class InnerOSRouterConnector:
    def __init__(self, gateway_url: str = "http://192.168.1.4:8102"):
        self.gateway_url = gateway_url.rstrip('/')

    def check_platform_health(self) -> Dict[str, Any]:
        """Queries InnerOS Gateway health."""
        try:
            req = urllib.request.Request(f"{self.gateway_url}/health", headers={"User-Agent": "InnerOS-UiPath-Maestro"})
            with urllib.request.urlopen(req, timeout=3) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                return {
                    "reachable": True,
                    "service": data.get("service", "mcp-router-gateway"),
                    "ok": data.get("ok", False),
                    "profile": data.get("profile", "full")
                }
        except Exception as e:
            return {
                "reachable": False,
                "error": str(e),
                "service": "mcp-router-gateway-offline"
            }

    def query_available_capabilities(self) -> Dict[str, Any]:
        """Never invent live node or capability states.

        Only report endpoint verification (read-only) and declared configuration.
        """
        health = self.check_platform_health()
        import socket
        def tcp_check(host: str, port: int) -> Dict[str, Any]:
            try:
                with socket.create_connection((host, port), timeout=3):
                    return {"status": "reachable_tcp_only", "reachable": True,
                            "inference_verified": False}
            except OSError:
                return {"status": "unreachable", "reachable": False,
                        "inference_verified": False}
        amd = tcp_check(os.getenv("INNEROS_AMD_HOST", "192.168.1.5"), int(os.getenv("INNEROS_AMD_VLLM_PORT", "8000")))
        return {
            "gateway_status": health,
            "nodes": {
                "amd_1.5": {"role": "Primary GPU / Qwen", **amd},
                "intel_1.4": {"role": "Swarm Services & MongoDB",
                              "status": "gateway_reachable" if health.get("reachable") else "gateway_unreachable",
                              "gateway_only": True},
            },
            "capabilities_configured_not_verified": [
                "incident_intake_classifier",
                "qwen_diagnostic_inference",
                "cpanel_uapi_remediator",
                "sha256_audit_ledger",
                "uipath_action_center_hitl",
            ],
            "active_capabilities": [],
            "warning": "No execution-level verification; TCP reachability is NOT Qwen inference health",
        }
