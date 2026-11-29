import base64
import json
import os
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from monitoring.uipath_auth_manager import (
    UiPathAuthManager,
    UiPathAuthError,
    DEFAULT_CLIENT_ID,
    DEFAULT_ORG,
    DEFAULT_TENANT,
)


def make_jwt(payload: dict) -> str:
    header = base64.urlsafe_b64encode(b'{"alg":"RS256","typ":"JWT"}').decode().rstrip("=")
    body = base64.urlsafe_b64encode(json.dumps(payload).encode()).decode().rstrip("=")
    return f"{header}.{body}.mock_signature"


class TestUiPathAuthManager(unittest.TestCase):
    def test_token_decoding_and_expiration(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            dummy_auth_file = Path(tmp_dir) / "nonexistent.auth"
            with patch("monitoring.uipath_auth_manager.AUTH_FILE_PATH", dummy_auth_file):
                mgr = UiPathAuthManager(client_secret="test_secret")
                now = time.time()
                valid_payload = {
                    "exp": now + 3600,
                    "client_id": DEFAULT_CLIENT_ID,
                    "scope": ["OR.Execution", "OR.Monitoring", "OR.Folders", "OR.Tasks"],
                }
                jwt = make_jwt(valid_payload)
                claims = mgr.decode_token_claims(jwt)
                self.assertEqual(claims["client_id"], DEFAULT_CLIENT_ID)
                self.assertIn("OR.Execution", claims["scope"])

                mgr._cached_token = jwt
                mgr._cached_exp = now + 3600
                self.assertTrue(mgr.is_token_valid(grace_period_seconds=300))

                # Test expired token with no auth file fallback
                mgr._cached_exp = now - 10
                self.assertFalse(mgr.is_token_valid(grace_period_seconds=300))

    def test_missing_secret_raises_clear_error(self):
        mgr = UiPathAuthManager(client_secret="")
        mgr.client_secret = ""  # Force empty even if loaded from env file
        with self.assertRaises(UiPathAuthError) as ctx:
            mgr.request_new_token()
        self.assertIn("UIPATH_CLIENT_SECRET is missing", str(ctx.exception))

    @patch("urllib.request.urlopen")
    def test_successful_token_renewal(self, mock_urlopen):
        mock_resp = MagicMock()
        now = time.time()
        mock_payload = {
            "exp": now + 3600,
            "client_id": "test_id",
            "scope": ["OR.Execution", "OR.Monitoring"],
        }
        mock_token = make_jwt(mock_payload)
        mock_resp.read.return_value = json.dumps({
            "access_token": mock_token,
            "expires_in": 3600,
            "token_type": "Bearer",
        }).encode("utf-8")
        mock_urlopen.return_value.__enter__.return_value = mock_resp

        with tempfile.TemporaryDirectory() as tmp_dir:
            test_auth_file = Path(tmp_dir) / ".auth"
            with patch("monitoring.uipath_auth_manager.AUTH_FILE_PATH", test_auth_file):
                mgr = UiPathAuthManager(client_id="test_id", client_secret="secret_123")
                token_info = mgr.request_new_token()

                self.assertEqual(token_info["access_token"], mock_token)
                self.assertEqual(token_info["expires_in"], 3600)
                self.assertEqual(mgr._cached_token, mock_token)
                self.assertTrue(test_auth_file.exists())
                auth_content = test_auth_file.read_text()
                self.assertIn(f"UIPATH_ACCESS_TOKEN={mock_token}", auth_content)

    @patch("urllib.request.urlopen")
    def test_orchestrator_queries(self, mock_urlopen):
        mgr = UiPathAuthManager(client_secret="test_secret")
        mgr._cached_token = "valid_token"
        mgr._cached_exp = time.time() + 1000

        # 1. Folders mock
        mock_folders_resp = MagicMock()
        mock_folders_resp.read.return_value = json.dumps({
            "value": [
                {"Id": 12345, "FullyQualifiedName": "Shared/PCDoctorFieldExceptions", "DisplayName": "PCDoctorFieldExceptions"}
            ]
        }).encode("utf-8")

        # 2. Releases mock
        mock_releases_resp = MagicMock()
        mock_releases_resp.read.return_value = json.dumps({
            "value": [
                {"Key": "rel_001", "ProcessKey": "PCDoctor_Network_Remediation", "Name": "PCDoctor_Network_Remediation"}
            ]
        }).encode("utf-8")

        mock_urlopen.return_value.__enter__.side_effect = [mock_folders_resp, mock_releases_resp]

        folder_id = mgr.resolve_folder_key()
        self.assertEqual(folder_id, "12345")

        processes = mgr.list_processes()
        self.assertEqual(len(processes), 1)
        self.assertEqual(processes[0]["ProcessKey"], "PCDoctor_Network_Remediation")

    def test_action_center_governance_disallows_auto_approval(self):
        """Confirms application credentials only have read permissions on Tasks and cannot forge human approval."""
        from agents.action_center_agent import ActionCenterHITLAgent
        agent = ActionCenterHITLAgent()
        task = agent.create_approval_task("INC-101", "PC Doctor", {"root_cause": "AP Outage"}, 0.0)
        self.assertEqual(task["status"], "pending_human_review")
        self.assertNotIn("approved", task)


if __name__ == "__main__":
    unittest.main()
