"""
Evidence Audit Ledger for InnerOS Service Incident Resolution.
Maintains tamper-evident cryptographic SHA-256 chain of records for every incident lifecycle step.
"""

import hashlib
import json
import time
from typing import Dict, Any, List, Optional

class IncidentAuditLedger:
    def __init__(self, incident_id: str):
        self.incident_id = incident_id
        self.entries: List[Dict[str, Any]] = []
        self.last_hash: str = "0" * 64

    @staticmethod
    def calculate_sha256(data: Any) -> str:
        serialized = json.dumps(data, sort_keys=True, separators=(',', ':'), default=str).encode('utf-8')
        return hashlib.sha256(serialized).hexdigest()

    def record_step(self, step_number: int, step_name: str, payload: Dict[str, Any], actor: str = "InnerOS") -> Dict[str, Any]:
        timestamp = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
        step_payload_hash = self.calculate_sha256(payload)
        
        chain_input = {
            "incident_id": self.incident_id,
            "step_number": step_number,
            "step_name": step_name,
            "timestamp": timestamp,
            "actor": actor,
            "payload_hash": step_payload_hash,
            "previous_hash": self.last_hash
        }
        
        step_chain_hash = self.calculate_sha256(chain_input)
        
        entry = {
            "step_number": step_number,
            "step_name": step_name,
            "timestamp": timestamp,
            "actor": actor,
            "payload_hash": step_payload_hash,
            "previous_hash": self.last_hash,
            "chain_hash": step_chain_hash,
            "payload": payload
        }
        
        self.last_hash = step_chain_hash
        self.entries.append(entry)
        return entry

    def verify_integrity(self) -> Dict[str, Any]:
        """Cryptographically verifies the SHA-256 chain of all recorded steps."""
        current_prev_hash = "0" * 64
        for i, entry in enumerate(self.entries):
            # Verify previous hash link
            if entry["previous_hash"] != current_prev_hash:
                return {
                    "valid": False,
                    "error_step": entry["step_number"],
                    "reason": f"Hash chain broken at step {entry['step_number']}: expected prev {current_prev_hash}, found {entry['previous_hash']}"
                }
            
            # Verify payload hash
            computed_payload_hash = self.calculate_sha256(entry["payload"])
            if computed_payload_hash != entry["payload_hash"]:
                return {
                    "valid": False,
                    "error_step": entry["step_number"],
                    "reason": f"Payload tampered at step {entry['step_number']}"
                }
            
            # Verify chain hash
            chain_input = {
                "incident_id": self.incident_id,
                "step_number": entry["step_number"],
                "step_name": entry["step_name"],
                "timestamp": entry["timestamp"],
                "actor": entry["actor"],
                "payload_hash": entry["payload_hash"],
                "previous_hash": entry["previous_hash"]
            }
            computed_chain_hash = self.calculate_sha256(chain_input)
            if computed_chain_hash != entry["chain_hash"]:
                return {
                    "valid": False,
                    "error_step": entry["step_number"],
                    "reason": f"Chain hash mismatch at step {entry['step_number']}"
                }
            
            current_prev_hash = entry["chain_hash"]
            
        return {
            "valid": True,
            "verified_steps": len(self.entries),
            "final_chain_hash": self.last_hash,
            "incident_id": self.incident_id
        }

    def export_evidence_bundle(self) -> Dict[str, Any]:
        integrity = self.verify_integrity()
        return {
            "incident_id": self.incident_id,
            "total_steps": len(self.entries),
            "integrity_verified": integrity["valid"],
            "final_chain_hash": self.last_hash,
            "steps": self.entries
        }

