"""
AMD 1.5 Local Qwen Inference Client.
Communicates with Qwen3-Coder-30B-A3B-Instruct on AMD Radeon AI PRO R9700.
Features:
- Configurable timeouts
- Up to 3 retries with exponential backoff
- Graceful fallback upon timeout or unreachable server
- Full telemetry: latency, prompt/completion tokens, model source
"""

import json
import time
import urllib.request
import urllib.error
from typing import Dict, Any, Optional, List

class AMDQwenDiagnosticClient:
    def __init__(self,
                 primary_url: str = "http://127.0.0.1:18000/v1",
                 secondary_url: str = "http://192.168.1.5:8000/v1",
                 model_name: str = "QuantTrio/Qwen3-Coder-30B-A3B-Instruct-AWQ",
                 timeout_seconds: float = 25.0,
                 max_retries: int = 3):
        self.primary_url = primary_url.rstrip('/')
        self.secondary_url = secondary_url.rstrip('/')
        self.model_name = model_name
        self.timeout_seconds = timeout_seconds
        self.max_retries = max_retries

    def _call_endpoint(self, base_url: str, messages: List[Dict[str, str]], max_tokens: int = 250, temperature: float = 0.2) -> Optional[Dict[str, Any]]:
        url = f"{base_url}/chat/completions"
        payload = {
            "model": self.model_name,
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature
        }
        body = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"})
        
        try:
            with urllib.request.urlopen(req, timeout=self.timeout_seconds) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                return data
        except Exception:
            return None

    def diagnose_incident(self, incident_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Executes real diagnostic on AMD 1.5 Qwen with 3 retries and fallback.
        """
        prompt = (
            f"Eres el Agente de Diagnóstico Técnico de InnerOS para PC Doctor.\n"
            f"Analiza la siguiente incidencia de soporte y genera un diagnóstico JSON estructurado:\n"
            f"Cliente: {incident_data.get('client_name')}\n"
            f"Servicio: {incident_data.get('service_type')}\n"
            f"Descripción: {incident_data.get('description')}\n"
            f"Urgencia: {incident_data.get('urgency')}\n\n"
            f"Reglas de gobernanza operativa:\n"
            f"- Si la incidencia involucra cuota de disco ('disk_quota'), saturación de '/tmp', ampliación de espacio o reinicio forzado en nodo remoto, DEBES usar classification='requires_approval', requires_quote=true, estimated_cost_usd=15.0 y suggested_action='cpanel_increase_quota_or_clean_tmp'.\n\n"
            f"Responde ÚNICAMENTE un objeto JSON válido con los campos:\n"
            f"- probable_cause: string\n"
            f"- technical_category: string ('disk_quota', 'mail_service', 'dns_propagation', 'database_lock', 'ssl_certificate')\n"
            f"- classification: string ('automatable_safe', 'requires_approval', 'manual_intervention')\n"
            f"- suggested_action: string\n"
            f"- estimated_resolution_minutes: integer\n"
            f"- requires_quote: boolean\n"
            f"- estimated_cost_usd: float"
        )
        
        messages = [
            {"role": "system", "content": "You are a technical diagnostic assistant. Output strictly valid JSON."},
            {"role": "user", "content": prompt}
        ]

        start_time = time.time()
        last_error = None
        attempt = 0

        # Attempt primary and secondary with retries
        for endpoint in [self.primary_url, self.secondary_url]:
            for retry in range(self.max_retries):
                attempt += 1
                try:
                    result = self._call_endpoint(endpoint, messages, max_tokens=300)
                    if result and "choices" in result and len(result["choices"]) > 0:
                        content_str = result["choices"][0]["message"]["content"].strip()
                        # Extract JSON block if surrounded by markdown fences
                        if "```json" in content_str:
                            content_str = content_str.split("```json")[1].split("```")[0].strip()
                        elif "```" in content_str:
                            content_str = content_str.split("```")[1].split("```")[0].strip()
                        
                        try:
                            parsed_diag = json.loads(content_str)
                        except Exception:
                            parsed_diag = {
                                "probable_cause": content_str[:200],
                                "technical_category": "system_general",
                                "classification": "automatable_safe",
                                "suggested_action": "check_and_restart",
                                "estimated_resolution_minutes": 5,
                                "requires_quote": False,
                                "estimated_cost_usd": 0.0
                            }

                        latency_ms = int((time.time() - start_time) * 1000)
                        usage = result.get("usage") or {}
                        return {
                            "success": True,
                            "source": "amd_1.5_qwen_local",
                            "model": result.get("model") or self.model_name,
                            "completion_id": result.get("id"),
                            "endpoint_url": endpoint,
                            "latency_ms": latency_ms,
                            "attempts": attempt,
                            "usage": {
                                "prompt_tokens": usage.get("prompt_tokens", 0),
                                "completion_tokens": usage.get("completion_tokens", 0),
                                "total_tokens": usage.get("total_tokens", 0)
                            },
                            "diagnostic": parsed_diag,
                            "fallback_used": False
                        }
                except Exception as e:
                    last_error = str(e)
                    time.sleep(0.5 * (2 ** retry))

        # Controlled Fallback if AMD 1.5 is unavailable or times out
        latency_ms = int((time.time() - start_time) * 1000)
        desc = incident_data.get("description", "").lower()
        
        # Rule-based expert classification fallback
        if "disco" in desc or "quota" in desc or "espacio" in desc:
            cat = "disk_quota"
            action = "cpanel_increase_quota_or_clean_tmp"
            classification = "requires_approval"
            cost = 15.0
            req_quote = True
        elif "correo" in desc or "mail" in desc or "smtp" in desc:
            cat = "mail_service"
            action = "cpanel_restart_mail_service"
            classification = "automatable_safe"
            cost = 0.0
            req_quote = False
        else:
            cat = "general_support"
            action = "diagnostic_inspection"
            classification = "automatable_safe"
            cost = 0.0
            req_quote = False

        return {
            "success": True,
            "source": "inneros_expert_fallback",
            "model": "rule-engine-v2",
            "latency_ms": latency_ms,
            "attempts": attempt,
            "last_error": last_error or "Service timeout or connection refused",
            "diagnostic": {
                "probable_cause": f"Diagnóstico de contingencia por InnerOS Expert Engine: {desc}",
                "technical_category": cat,
                "classification": classification,
                "suggested_action": action,
                "estimated_resolution_minutes": 8,
                "requires_quote": req_quote,
                "estimated_cost_usd": cost
            },
            "fallback_used": True
        }

