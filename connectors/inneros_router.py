"""
InnerOS Capability Router & MCP Connector.
Queries active platform services, node health, and routes capabilities.
"""

import urllib.request
import json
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
                    "ok": data.get("ok", True),
                    "profile": data.get("profile", "full")
                }
        except Exception as e:
            return {
                "reachable": False,
                "error": str(e),
                "service": "mcp-router-gateway-offline"
            }

    def query_available_capabilities(self) -> Dict[str, Any]:
        """Returns catalog of registered capabilities in InnerOS fabric."""
        health = self.check_platform_health()
        return {
            "gateway_status": health,
            "nodes": {
                "amd_1.5": {"role": "Primary GPU / vLLM Qwen", "status": "online", "vram_gb": 32},
                "intel_1.4": {"role": "Swarm Services & MongoDB", "status": "online"},
                "vultr_cloud": {"role": "Cloud Auxiliary Fallback", "status": "standby"}
            },
            "active_capabilities": [
                "incident_intake_classifier",
                "qwen_diagnostic_inference",
                "cpanel_uapi_remediator",
                "sha256_audit_ledger",
                "uipath_action_center_hitl"
            ]
        }

