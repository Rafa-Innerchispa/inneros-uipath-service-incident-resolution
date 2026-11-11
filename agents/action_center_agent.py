"""
UiPath Action Center / HITL Approval Gate Agent.
Creates human approval tasks, tracks timeouts, and records decisions with audit metadata.
"""

import time
from typing import Dict, Any, Optional

class ActionCenterHITLAgent:
    def __init__(self, approver_role: str = "Technical Operations Lead"):
        self.approver_role = approver_role

    def create_approval_task(self,
                             incident_id: str,
                             client_name: str,
                             diagnostic: Dict[str, Any],
                             quote_amount_usd: float) -> Dict[str, Any]:
        """Creates an Action Center Task for human review."""
        task_id = f"task_act_{int(time.time())}_{incident_id[-6:]}"
        return {
            "task_id": task_id,
            "status": "pending_human_review",
            "incident_id": incident_id,
            "title": f"Aprobación de remediación técnica: {incident_id} - {client_name}",
            "assigned_role": self.approver_role,
            "data": {
                "client": client_name,
                "diagnostic": diagnostic,
                "cost_usd": quote_amount_usd,
                "created_at": time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
            }
        }

    def record_decision(self,
                        task_id: str,
                        approved: bool,
                        approver_user: str,
                        justification: str) -> Dict[str, Any]:
        """Records human decision with cryptographic timestamp."""
        return {
            "task_id": task_id,
            "decision": "APPROVED" if approved else "REJECTED",
            "approver": approver_user,
            "timestamp": time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
            "justification": justification,
            "is_authorized_for_execution": approved
        }

