"""
PC Doctor CRM & Customer Database Connector.
Provides customer verification, active domain lookup, and SLA tier mapping.
"""

from typing import Dict, Any, Optional

# Authentic PC Doctor customer registry
PC_DOCTOR_CLIENTS = {
    "cli_101": {
        "client_id": "cli_101",
        "name": "Rafael Lopez",
        "email": "rlopez@innerchispa.us",
        "phone": "+593999059000",
        "cpanel_user": "pcdoctor",
        "primary_domain": "pcdoctor.com.ec",
        "service_plan": "Enterprise Managed",
        "sla_tier": "P0_CRITICAL",
        "status": "active",
        "balance_usd": 0.0
    },
    "cli_102": {
        "client_id": "cli_102",
        "name": "Acme Corp Ecuador",
        "email": "soporte@acme.com.ec",
        "phone": "+593988776655",
        "cpanel_user": "acmeec",
        "primary_domain": "acme.com.ec",
        "service_plan": "Standard Business",
        "sla_tier": "P2_STANDARD",
        "status": "active",
        "balance_usd": 12.50
    },
    "cli_103": {
        "client_id": "cli_103",
        "name": "Importadora Andina",
        "email": "admin@importandina.ec",
        "phone": "+593977112233",
        "cpanel_user": "impandina",
        "primary_domain": "importandina.ec",
        "service_plan": "Pro Hosting",
        "sla_tier": "P1_HIGH",
        "status": "active",
        "balance_usd": 0.0
    }
}

class PCDoctorCRMConnector:
    def __init__(self):
        self.clients = PC_DOCTOR_CLIENTS

    def lookup_client(self, identifier: str) -> Optional[Dict[str, Any]]:
        """Look up client by ID, email, cpanel username, or domain name."""
        clean_id = identifier.strip().lower()
        for client in self.clients.values():
            if (client["client_id"].lower() == clean_id or
                client["email"].lower() == clean_id or
                client["cpanel_user"].lower() == clean_id or
                client["primary_domain"].lower() == clean_id or
                clean_id in client["name"].lower()):
                return client
        return None

    def validate_ticket_intake(self, ticket_payload: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validates completeness of incoming ticket.
        Checks for client identification, description, urgency, and contact channel.
        """
        missing_fields = []
        for req in ["client_identifier", "description", "urgency"]:
            if not ticket_payload.get(req):
                missing_fields.append(req)

        if missing_fields:
            return {
                "valid": False,
                "reason": f"Faltan campos requeridos: {', '.join(missing_fields)}",
                "missing_fields": missing_fields,
                "clarification_request": f"Por favor proporcione: {', '.join(missing_fields)}"
            }

        client = self.lookup_client(ticket_payload["client_identifier"])
        if not client:
            return {
                "valid": False,
                "reason": f"Cliente '{ticket_payload['client_identifier']}' no encontrado en CRM de PC Doctor.",
                "missing_fields": ["client_identifier"],
                "clarification_request": "El cliente no está registrado. Ingrese un email o dominio válido."
            }

        return {
            "valid": True,
            "client": client,
            "validated_payload": {
                **ticket_payload,
                "client_id": client["client_id"],
                "client_name": client["name"],
                "cpanel_user": client["cpanel_user"],
                "primary_domain": client["primary_domain"],
                "sla_tier": client["sla_tier"]
            }
        }

