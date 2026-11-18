"""
Comprehensive Test Suite for InnerOS Service Incident Resolution (UiPath Maestro Automate 2026).
Executes the 7 mandatory tests from Phase 6 and exports structured evidence to tests/results/.
"""

import sys
import os
import json
import time

# Ensure project root is in sys.path
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from agents.orchestrator_agent import IncidentOrchestratorAgent
from local_inference.amd_qwen_client import AMDQwenDiagnosticClient
from connectors.pcdoctor_crm import PCDoctorCRMConnector
from connectors.cpanel_uapi import CPanelUAPIConnector
from connectors.inneros_router import InnerOSRouterConnector
from evidence.audit_ledger import IncidentAuditLedger

RESULTS_DIR = os.path.join(BASE_DIR, "tests", "results")
os.makedirs(RESULTS_DIR, exist_ok=True)

def run_test_suite():
    print("======================================================================")
    print("  INNEROS + UIPATH MAESTRO SERVICE INCIDENT RESOLUTION TEST SUITE")
    print("======================================================================\n")

    test_summary = []
    orchestrator = IncidentOrchestratorAgent()

    # ------------------------------------------------------------------
    # TEST 1: Flujo completo exitoso (Estándar 15 pasos)
    # ------------------------------------------------------------------
    print(">>> RUNNING TEST 1: Full Successful End-to-End Lifecycle...")
    t1_input = {
        "client_identifier": "rlopez@innerchispa.us",
        "service_type": "cpanel_hosting",
        "description": "El servicio de correo presenta lentitud y la cuota de espacio en disco reporta 98% de ocupación en /tmp",
        "urgency": "high"
    }
    t1_start = time.time()
    t1_result = orchestrator.run_incident_resolution(
        raw_ticket=t1_input,
        hitl_auto_decision={"approved": True, "approver": "rlopez@innerchispa.us", "justification": "Aprobación técnica de ampliación de cuota y purga"}
    )
    t1_duration = round(time.time() - t1_start, 3)
    t1_pass = (t1_result.get("success") is True and
               t1_result.get("stage") == "Closure" and
               t1_result.get("status") == "RESOLVED_SUCCESSFULLY" and
               t1_result.get("evidence_bundle", {}).get("integrity_verified") is True)
    
    with open(os.path.join(RESULTS_DIR, "test_01_full_success.json"), "w", encoding="utf-8") as f:
        json.dump({"input": t1_input, "output": t1_result, "duration_s": t1_duration, "pass": t1_pass, "verification_classification": "LOCAL_BACKEND_PASS"}, f, indent=2, ensure_ascii=False)

    print(f"    Result: {'PASS' if t1_pass else 'FAIL'} [LOCAL_BACKEND_PASS] (Duration: {t1_duration}s, Incident: {t1_result.get('incident_id')}, Model: {t1_result.get('metrics', {}).get('model_source')})")
    print(f"    Evidence Chain Hash: {t1_result.get('evidence_bundle', {}).get('final_chain_hash')[:16]}...")
    test_summary.append({"test": "Test 1: Full Success E2E", "status": "PASS" if t1_pass else "FAIL", "duration_s": t1_duration})

    # ------------------------------------------------------------------
    # TEST 2: Solicitud con datos incompletos (Pausa en Intake)
    # ------------------------------------------------------------------
    print("\n>>> RUNNING TEST 2: Incomplete Intake Request...")
    t2_input = {
        "client_identifier": "", # Missing required field
        "description": "Fallo desconocido en la web",
        "urgency": "medium"
    }
    t2_start = time.time()
    t2_result = orchestrator.run_incident_resolution(raw_ticket=t2_input)
    t2_duration = round(time.time() - t2_start, 3)
    t2_pass = (t2_result.get("success") is False and
               t2_result.get("stage") == "Intake" and
               t2_result.get("status") == "PAUSED_AWAITING_CLARIFICATION" and
               "client_identifier" in t2_result.get("missing_fields", []))

    with open(os.path.join(RESULTS_DIR, "test_02_incomplete_info.json"), "w", encoding="utf-8") as f:
        json.dump({"input": t2_input, "output": t2_result, "duration_s": t2_duration, "pass": t2_pass, "verification_classification": "LOCAL_BACKEND_PASS"}, f, indent=2, ensure_ascii=False)

    print(f"    Result: {'PASS' if t2_pass else 'FAIL'} (Duration: {t2_duration}s, Missing: {t2_result.get('missing_fields')})")
    test_summary.append({"test": "Test 2: Incomplete Info Paused", "status": "PASS" if t2_pass else "FAIL", "duration_s": t2_duration})

    # ------------------------------------------------------------------
    # TEST 3: Rechazo humano en compuerta de aprobación (HITL Rejected)
    # ------------------------------------------------------------------
    print("\n>>> RUNNING TEST 3: Human Operator Rejection in Approval Gate...")
    t3_input = {
        "client_identifier": "soporte@acme.com.ec",
        "service_type": "cpanel_hosting",
        "description": "Solicitud de ampliación masiva de disco sin orden de compra aprobada",
        "urgency": "low"
    }
    t3_start = time.time()
    t3_result = orchestrator.run_incident_resolution(
        raw_ticket=t3_input,
        hitl_auto_decision={"approved": False, "approver": "supervisor@innerchispa.us", "justification": "Presupuesto mensual agotado. Requiere autorización del CFO."}
    )
    t3_duration = round(time.time() - t3_start, 3)
    t3_pass = (t3_result.get("success") is False and
               t3_result.get("stage") == "Approval" and
               t3_result.get("status") == "REJECTED_BY_OPERATOR")

    with open(os.path.join(RESULTS_DIR, "test_03_hitl_rejection.json"), "w", encoding="utf-8") as f:
        json.dump({"input": t3_input, "output": t3_result, "duration_s": t3_duration, "pass": t3_pass, "verification_classification": "LOCAL_BACKEND_PASS"}, f, indent=2, ensure_ascii=False)

    print(f"    Result: {'PASS' if t3_pass else 'FAIL'} (Duration: {t3_duration}s, Status: {t3_result.get('status')})")
    test_summary.append({"test": "Test 3: HITL Rejection Gate", "status": "PASS" if t3_pass else "FAIL", "duration_s": t3_duration})

    # ------------------------------------------------------------------
    # TEST 4: Error de conexión a la API externa (Manejo y reporte)
    # ------------------------------------------------------------------
    print("\n>>> RUNNING TEST 4: External API Connection Error Handling...")
    t4_input = {
        "client_identifier": "admin@importandina.ec",
        "service_type": "cpanel_hosting",
        "description": "Reinicio forzado de servicio en nodo remoto con latencia alta",
        "urgency": "high"
    }
    t4_start = time.time()
    t4_result = orchestrator.run_incident_resolution(
        raw_ticket=t4_input,
        hitl_auto_decision={"approved": True, "approver": "rlopez@innerchispa.us", "justification": "Aprobado"},
        force_api_error=True
    )
    t4_duration = round(time.time() - t4_start, 3)
    t4_pass = (t4_result.get("success") is False and
               t4_result.get("stage") == "Execution" and
               t4_result.get("status") == "API_EXECUTION_ERROR" and
               "Connection refused" in t4_result.get("error", ""))

    with open(os.path.join(RESULTS_DIR, "test_04_api_error_handling.json"), "w", encoding="utf-8") as f:
        json.dump({"input": t4_input, "output": t4_result, "duration_s": t4_duration, "pass": t4_pass, "verification_classification": "LOCAL_BACKEND_PASS"}, f, indent=2, ensure_ascii=False)

    print(f"    Result: {'PASS' if t4_pass else 'FAIL'} (Duration: {t4_duration}s, Error Handled: {t4_result.get('error')})")
    test_summary.append({"test": "Test 4: API Error Handling", "status": "PASS" if t4_pass else "FAIL", "duration_s": t4_duration})

    # ------------------------------------------------------------------
    # TEST 5: Fallo o timeout del servicio local AMD (Fallback controlado)
    # ------------------------------------------------------------------
    print("\n>>> RUNNING TEST 5: Local AMD Timeout Fallback Handling...")
    # Instantiate client with unreachable mock port to force fallback
    fallback_qwen_client = AMDQwenDiagnosticClient(
        primary_url="http://127.0.0.1:59999/v1", # Unreachable port
        secondary_url="http://192.168.1.5:59999/v1",
        timeout_seconds=0.5,
        max_retries=1
    )
    fallback_orchestrator = IncidentOrchestratorAgent(qwen_client=fallback_qwen_client)
    t5_input = {
        "client_identifier": "rlopez@innerchispa.us",
        "service_type": "cpanel_hosting",
        "description": "Problema con espacio en disco y saturación de cuota",
        "urgency": "medium"
    }
    t5_start = time.time()
    t5_result = fallback_orchestrator.run_incident_resolution(
        raw_ticket=t5_input,
        hitl_auto_decision={"approved": True, "approver": "rlopez@innerchispa.us", "justification": "Aprobado tras fallback"}
    )
    t5_duration = round(time.time() - t5_start, 3)
    diag = t5_result.get("diagnostic", {})
    t5_pass = (t5_result.get("success") is True and
               t5_result.get("metrics", {}).get("model_source") == "inneros_expert_fallback" and
               t5_result.get("status") == "RESOLVED_SUCCESSFULLY")

    with open(os.path.join(RESULTS_DIR, "test_05_amd_timeout_fallback.json"), "w", encoding="utf-8") as f:
        json.dump({"input": t5_input, "output": t5_result, "duration_s": t5_duration, "pass": t5_pass, "verification_classification": "LOCAL_BACKEND_PASS"}, f, indent=2, ensure_ascii=False)

    print(f"    Result: {'PASS' if t5_pass else 'FAIL'} (Duration: {t5_duration}s, Model Source: {t5_result.get('metrics', {}).get('model_source')})")
    test_summary.append({"test": "Test 5: AMD Timeout Fallback", "status": "PASS" if t5_pass else "FAIL", "duration_s": t5_duration})

    # ------------------------------------------------------------------
    # TEST 6: Solicitud duplicada o idempotente
    # ------------------------------------------------------------------
    print("\n>>> RUNNING TEST 6: Duplicate / Idempotency Request Handling...")
    t6_input = dict(t1_input) # Exact duplicate of Test 1
    t6_start = time.time()
    t6_result = orchestrator.run_incident_resolution(raw_ticket=t6_input)
    t6_duration = round(time.time() - t6_start, 3)
    t6_pass = (t6_result.get("is_duplicate") is True and
               t6_result.get("status") == "DUPLICATE_RESOLVED" and
               t6_result.get("incident_id") == t1_result.get("incident_id"))

    with open(os.path.join(RESULTS_DIR, "test_06_idempotency.json"), "w", encoding="utf-8") as f:
        json.dump({"input": t6_input, "output": t6_result, "duration_s": t6_duration, "pass": t6_pass, "verification_classification": "LOCAL_BACKEND_PASS"}, f, indent=2, ensure_ascii=False)

    print(f"    Result: {'PASS' if t6_pass else 'FAIL'} (Duration: {t6_duration}s, Duplicate ID: {t6_result.get('incident_id')})")
    test_summary.append({"test": "Test 6: Idempotency Check", "status": "PASS" if t6_pass else "FAIL", "duration_s": t6_duration})

    # ------------------------------------------------------------------
    # TEST 7: Auditoría de evidencia criptográfica SHA-256
    # ------------------------------------------------------------------
    print("\n>>> RUNNING TEST 7: Cryptographic SHA-256 Audit Verification...")
    t7_start = time.time()
    # 7A: Verify valid ledger from Test 1
    ledger_entries = t1_result.get("evidence_bundle", {}).get("steps", [])
    test_ledger = IncidentAuditLedger(t1_result.get("incident_id"))
    test_ledger.entries = ledger_entries
    valid_verification = test_ledger.verify_integrity()

    # 7B: Simulate tampering on step 5 payload
    tampered_ledger = IncidentAuditLedger(t1_result.get("incident_id"))
    import copy
    tampered_entries = copy.deepcopy(ledger_entries)
    if len(tampered_entries) >= 5:
        tampered_entries[4]["payload"]["tampered_key"] = "malicious_modification"
    tampered_ledger.entries = tampered_entries
    tampered_verification = tampered_ledger.verify_integrity()

    t7_duration = round(time.time() - t7_start, 3)
    t7_pass = (valid_verification.get("valid") is True and
               tampered_verification.get("valid") is False and
               tampered_verification.get("error_step") == 5)

    with open(os.path.join(RESULTS_DIR, "test_07_evidence_integrity.json"), "w", encoding="utf-8") as f:
        json.dump({
            "valid_verification": valid_verification,
            "tampered_verification": tampered_verification,
            "duration_s": t7_duration,
            "pass": t7_pass,
            "verification_classification": "LOCAL_BACKEND_PASS"
        }, f, indent=2, ensure_ascii=False)

    print(f"    Result: {'PASS' if t7_pass else 'FAIL'} (Duration: {t7_duration}s, Tamper Detected: {not tampered_verification['valid']})")
    test_summary.append({"test": "Test 7: SHA-256 Audit Integrity", "status": "PASS" if t7_pass else "FAIL", "duration_s": t7_duration})

    # ------------------------------------------------------------------
    # FINAL RECAP
    # ------------------------------------------------------------------
    print("\n======================================================================")
    print("  TEST SUITE RESULTS SUMMARY")
    print("======================================================================")
    all_passed = True
    for t in test_summary:
        print(f"  [{t['status']}] {t['test']} — {t['duration_s']}s")
        if t['status'] != 'PASS':
            all_passed = False
    print("======================================================================")
    print(f"  OVERALL RESULT: {'ALL 7 TESTS PASSED (100%)' if all_passed else 'SOME TESTS FAILED'}")
    print("======================================================================\n")

    return all_passed

if __name__ == "__main__":
    success = run_test_suite()
    sys.exit(0 if success else 1)

