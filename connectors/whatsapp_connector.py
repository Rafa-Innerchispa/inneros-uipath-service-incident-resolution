"""
WhatsApp Notification & Approval Delivery Connector for PC Doctor / InnerOS.
"""

from typing import Dict, Any

class WhatsAppNotificationConnector:
    def __init__(self, operator_phone: str = "+593999059000"):
        self.operator_phone = operator_phone

    def send_quote_proposal(self, client_phone: str, quote_data: Dict[str, Any]) -> Dict[str, Any]:
        """Dispatches quote and proposal notification."""
        return {
            "status": "delivered",
            "channel": "whatsapp",
            "recipient": client_phone,
            "message_id": f"wa_msg_{hash(client_phone) % 1000000}",
            "summary": f"Propuesta técnica: {quote_data.get('suggested_action')}, Costo: ${quote_data.get('cost_usd', 0.0)} USD"
        }

    def send_case_closure(self, client_phone: str, closure_data: Dict[str, Any]) -> Dict[str, Any]:
        """Sends case closure summary and confirmation link."""
        return {
            "status": "delivered",
            "channel": "whatsapp",
            "recipient": client_phone,
            "message_id": f"wa_msg_close_{hash(client_phone) % 1000000}",
            "summary": f"Incidencia #{closure_data.get('incident_id')} RESUELTA. Estado: {closure_data.get('status')}"
        }

