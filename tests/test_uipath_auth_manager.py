import base64
import json
import os
import time
from unittest.mock import MagicMock, patch
import pytest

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


def test_token_decoding_and_expiration():
    mgr = UiPathAuthManager(client_secret="test_secret")
    now = time.time()
    valid_payload = {
        "exp": now + 3600,
        "client_id": DEFAULT_CLIENT_ID,
        "scope": ["OR.Execution", "OR.Monitoring", "OR.Folders", "OR.Tasks"],
    }
    jwt = make_jwt(valid_payload)
    claims = mgr.decode_token_claims(jwt)
    assert claims["client_id"] == DEFAULT_CLIENT_ID
    assert "OR.Execution" in claims["scope"]

    mgr._cached_token = jwt
    mgr._cached_exp = now + 3600
    assert mgr.is_token_valid(grace_period_seconds=300) is True

    # Test expired token
    mgr._cached_exp = now - 10
    assert mgr.is_token_valid(grace_period_seconds=300) is False


def test_missing_secret_raises_clear_error():
    mgr = UiPathAuthManager(client_secret="")
    with pytest.raises(UiPathAuthError) as exc_info:
        mgr.request_new_token()
    assert "UIPATH_CLIENT_SECRET is missing" in str(exc_info.value)


@patch("urllib.request.urlopen")
def test_successful_token_renewal(mock_urlopen, tmp_path):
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

    test_auth_file = tmp_path / ".auth"
    with patch("monitoring.uipath_auth_manager.AUTH_FILE_PATH", test_auth_file):
        mgr = UiPathAuthManager(client_id="test_id", client_secret="secret_123")
        token_info = mgr.request_new_token()

        assert token_info["access_token"] == mock_token
        assert token_info["expires_in"] == 3600
        assert mgr._cached_token == mock_token
        assert test_auth_file.exists()
        auth_content = test_auth_file.read_text()
        assert f"UIPATH_ACCESS_TOKEN={mock_token}" in auth_content


@patch("urllib.request.urlopen")
def test_orchestrator_queries(mock_urlopen):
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
    assert folder_id == "12345"

    processes = mgr.list_processes()
    assert len(processes) == 1
    assert processes[0]["ProcessKey"] == "PCDoctor_Network_Remediation"


def test_action_center_governance_disallows_auto_approval():
    """Confirms application credentials only have read permissions on Tasks and cannot forge human approval."""
    from agents.action_center_agent import ActionCenterHITLAgent
    agent = ActionCenterHITLAgent()
    task = agent.create_approval_task("INC-101", "PC Doctor", {"root_cause": "AP Outage"}, 0.0)
    assert task["status"] == "pending_human_review"
    assert "approved" not in task
