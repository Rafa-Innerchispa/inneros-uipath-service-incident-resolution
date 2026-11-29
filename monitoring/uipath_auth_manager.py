"""
UiPath Cloud OAuth 2.0 Client Credentials Authentication & Token Lifecycle Manager.

Connects InnerOS on Intel 1.4 directly to UiPath Cloud:
- Non-interactive OAuth 2.0 client_credentials grant.
- Automatic proactive token renewal before expiration (zero downtime).
- Folder-scoped Orchestrator queries for 'Shared/PCDoctorFieldExceptions'.
- CLI synchronization with `uip login`.
- Strict Action Center governance: application credentials cannot auto-approve human tasks.
"""

from __future__ import annotations

import base64
import json
import os
import stat
import subprocess
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


DEFAULT_CONFIG_PATH = Path(os.path.expanduser("~/.uipath/uipath_service.env"))
AUTH_FILE_PATH = Path(os.path.expanduser("~/.uipath/.auth"))
DEFAULT_AUTHORITY = "https://cloud.uipath.com"
DEFAULT_ORG = "innerchispa"
DEFAULT_TENANT = "DefaultTenant"
DEFAULT_FOLDER = "Shared/PCDoctorFieldExceptions"
DEFAULT_CLIENT_ID = "5c99c607-6571-48a4-8d89-a7d88354fb33"


class UiPathAuthError(RuntimeError):
    """Raised when authentication against UiPath Identity fails."""


class UiPathAuthManager:
    """Manages Client Credentials tokens, auto-renewal, and Orchestrator API calls."""

    def __init__(
        self,
        client_id: Optional[str] = None,
        client_secret: Optional[str] = None,
        organization: str = DEFAULT_ORG,
        tenant: str = DEFAULT_TENANT,
        folder_path: str = DEFAULT_FOLDER,
        authority_url: str = DEFAULT_AUTHORITY,
        config_path: Path = DEFAULT_CONFIG_PATH,
    ):
        self.config_path = Path(config_path)
        self._load_from_config_file()

        self.client_id = client_id or os.environ.get("UIPATH_CLIENT_ID") or self._file_client_id or DEFAULT_CLIENT_ID
        self.client_secret = client_secret or os.environ.get("UIPATH_CLIENT_SECRET") or self._file_client_secret or ""
        self.organization = organization or os.environ.get("UIPATH_ORGANIZATION") or DEFAULT_ORG
        self.tenant = tenant or os.environ.get("UIPATH_TENANT") or DEFAULT_TENANT
        self.folder_path = folder_path or os.environ.get("UIPATH_FOLDER_PATH") or DEFAULT_FOLDER
        self.authority_url = authority_url.rstrip("/")

        self._cached_token: Optional[str] = None
        self._cached_exp: float = 0.0
        self._cached_claims: Dict[str, Any] = {}
        self._folder_key_cache: Optional[str] = None

    def _load_from_config_file(self) -> None:
        self._file_client_id = ""
        self._file_client_secret = ""
        if not self.config_path.exists():
            return
        try:
            content = self.config_path.read_text(encoding="utf-8")
            for line in content.splitlines():
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                k = k.strip()
                v = v.strip().strip('"').strip("'")
                if k == "UIPATH_CLIENT_ID":
                    self._file_client_id = v
                elif k == "UIPATH_CLIENT_SECRET":
                    self._file_client_secret = v
        except Exception:
            pass

    @property
    def has_secret(self) -> bool:
        return bool(self.client_secret)

    def decode_token_claims(self, token: str) -> Dict[str, Any]:
        """Parses the payload of a JWT without external libraries."""
        try:
            parts = token.split(".")
            if len(parts) != 3:
                return {}
            payload_b64 = parts[1]
            padded = payload_b64 + "=" * (-len(payload_b64) % 4)
            data = base64.urlsafe_b64decode(padded.encode("ascii"))
            return json.loads(data.decode("utf-8"))
        except Exception:
            return {}

    def is_token_valid(self, grace_period_seconds: int = 300) -> bool:
        """Returns True if cached or stored token is not expired with a grace period."""
        now = time.time()
        if self._cached_token and self._cached_exp > (now + grace_period_seconds):
            return True

        # Check stored .auth file
        if AUTH_FILE_PATH.exists():
            try:
                for line in AUTH_FILE_PATH.read_text(encoding="utf-8").splitlines():
                    if line.startswith("UIPATH_ACCESS_TOKEN="):
                        tok = line.split("=", 1)[1].strip()
                        claims = self.decode_token_claims(tok)
                        exp = float(claims.get("exp", 0))
                        if exp > (now + grace_period_seconds):
                            self._cached_token = tok
                            self._cached_exp = exp
                            self._cached_claims = claims
                            return True
            except Exception:
                pass
        return False

    def request_new_token(self, scopes: Optional[str] = None) -> Dict[str, Any]:
        """Calls UiPath Identity Server via OAuth 2.0 client_credentials grant."""
        if not self.client_secret:
            raise UiPathAuthError(
                "Cannot request token: UIPATH_CLIENT_SECRET is missing. "
                "Provide Client Secret in environment or ~/.uipath/uipath_service.env"
            )

        token_url = f"{self.authority_url}/identity_/connect/token"
        default_scopes = "OR.Execution OR.Monitoring OR.Folders OR.Tasks OR.Robots.Read OR.Users.Read"
        data = {
            "grant_type": "client_credentials",
            "client_id": self.client_id,
            "client_secret": self.client_secret,
            "scope": scopes or default_scopes,
        }
        encoded_data = urllib.parse.urlencode(data).encode("utf-8")
        req = urllib.request.Request(
            token_url,
            data=encoded_data,
            headers={
                "Content-Type": "application/x-www-form-urlencoded",
                "User-Agent": "InnerOS-Intel-Service-Orchestrator/1.0",
            },
            method="POST",
        )

        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                resp_json = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            err_body = exc.read().decode("utf-8", errors="replace")
            raise UiPathAuthError(f"UiPath token request failed (HTTP {exc.code}): {err_body}") from exc
        except Exception as exc:
            raise UiPathAuthError(f"Network error contacting UiPath token endpoint: {exc}") from exc

        access_token = resp_json.get("access_token")
        if not access_token:
            raise UiPathAuthError(f"Invalid token response from UiPath: {resp_json}")

        claims = self.decode_token_claims(access_token)
        exp = float(claims.get("exp", time.time() + float(resp_json.get("expires_in", 3600))))
        self._cached_token = access_token
        self._cached_exp = exp
        self._cached_claims = claims

        self._persist_auth_file(access_token)
        return {
            "access_token": access_token,
            "expires_in": resp_json.get("expires_in", 3600),
            "expiration_epoch": exp,
            "scopes": claims.get("scope", []),
            "client_id": self.client_id,
            "organization": self.organization,
            "tenant": self.tenant,
        }

    def _persist_auth_file(self, token: str) -> None:
        """Saves session info to ~/.uipath/.auth with mode 0600."""
        try:
            AUTH_FILE_PATH.parent.mkdir(parents=True, exist_ok=True)
            lines = [
                f"UIPATH_ACCESS_TOKEN={token}",
                f"UIPATH_URL={self.authority_url}",
                f"UIPATH_ORGANIZATION_NAME={self.organization}",
                f"UIPATH_TENANT_NAME={self.tenant}",
                "UIPATH_AUTH_FLOW=ClientCredentials",
            ]
            fd = os.open(str(AUTH_FILE_PATH), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
            try:
                with open(fd, "w", encoding="utf-8") as f:
                    f.write("\n".join(lines) + "\n")
            except Exception:
                os.close(fd)
        except Exception:
            pass

    def get_valid_token(self) -> str:
        """Returns a valid access token, auto-renewing if needed."""
        if self.is_token_valid(grace_period_seconds=180):
            return self._cached_token or ""
        token_info = self.request_new_token()
        return token_info["access_token"]

    def sync_cli_login(self) -> Tuple[bool, str]:
        """Runs uip login --client-id env... non-interactively to synchronize CLI state."""
        if not self.client_secret:
            return False, "UIPATH_CLIENT_SECRET is missing"

        cmd = [
            "uip", "login",
            "--client-id", "env.UIPATH_CLIENT_ID",
            "--client-secret", "env.UIPATH_CLIENT_SECRET",
            "--tenant", self.tenant,
            "--output", "json",
        ]
        env = os.environ.copy()
        env["UIPATH_CLIENT_ID"] = self.client_id
        env["UIPATH_CLIENT_SECRET"] = self.client_secret

        try:
            res = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=15)
            if res.returncode == 0 and "LoginStatus" in res.stdout:
                return True, res.stdout
            return False, res.stderr or res.stdout
        except Exception as exc:
            return False, str(exc)

    def orchestrator_request(
        self,
        endpoint: str,
        method: str = "GET",
        data: Optional[Dict[str, Any]] = None,
        folder_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Executes an authenticated Orchestrator OData request."""
        token = self.get_valid_token()
        clean_endpoint = endpoint.lstrip("/").replace(" ", "%20")
        url = f"{self.authority_url}/{self.organization}/{self.tenant}/orchestrator_/odata/{clean_endpoint}"
        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "InnerOS-Intel-Service-Orchestrator/1.0",
        }
        if folder_id:
            headers["X-UIPATH-OrganizationUnitId"] = str(folder_id)

        body_bytes = json.dumps(data).encode("utf-8") if data is not None else None
        req = urllib.request.Request(url, data=body_bytes, headers=headers, method=method)

        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                content = resp.read().decode("utf-8")
                return json.loads(content) if content else {}
        except urllib.error.HTTPError as exc:
            err_msg = exc.read().decode("utf-8", errors="replace")
            raise UiPathAuthError(f"Orchestrator request to {endpoint} failed (HTTP {exc.code}): {err_msg}") from exc

    def resolve_folder_key(self, folder_path: Optional[str] = None) -> Optional[str]:
        """Resolves folder ID for folder path (e.g. 'Shared/PCDoctorFieldExceptions')."""
        target = folder_path or self.folder_path
        if self._folder_key_cache:
            return self._folder_key_cache
        try:
            res = self.orchestrator_request("Folders")
            folders = res.get("value", [])
            for f in folders:
                if f.get("FullyQualifiedName") == target or f.get("DisplayName") == target.split("/")[-1]:
                    self._folder_key_cache = str(f.get("Id") or f.get("Key"))
                    return self._folder_key_cache
        except Exception:
            pass
        return None

    def list_processes(self, folder_path: Optional[str] = None) -> List[Dict[str, Any]]:
        """Queries processes/releases available in authorized folder."""
        folder_id = self.resolve_folder_key(folder_path)
        res = self.orchestrator_request("Releases", folder_id=folder_id)
        return res.get("value", [])

    def list_jobs(self, folder_path: Optional[str] = None) -> List[Dict[str, Any]]:
        """Queries recent jobs in authorized folder."""
        folder_id = self.resolve_folder_key(folder_path)
        res = self.orchestrator_request("Jobs?$top=10&$orderby=CreationTime desc", folder_id=folder_id)
        return res.get("value", [])

    def start_job(
        self,
        release_key: str,
        input_arguments: Optional[Dict[str, Any]] = None,
        folder_path: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Starts a Job in Orchestrator for the given release key."""
        folder_id = self.resolve_folder_key(folder_path)
        payload = {
            "startInfo": {
                "ReleaseKey": release_key,
                "Strategy": "ModernJobsCount",
                "JobsCount": 1,
                "Source": "Manual",
                "InputArguments": json.dumps(input_arguments or {}),
            }
        }
        res = self.orchestrator_request(
            "Jobs/UiPath.Server.Configuration.OData.StartJobs",
            method="POST",
            data=payload,
            folder_id=folder_id,
        )
        return res

    def list_action_center_tasks(self, folder_path: Optional[str] = None) -> List[Dict[str, Any]]:
        """Queries Action Center tasks (read-only for human approval visibility)."""
        folder_id = self.resolve_folder_key(folder_path)
        res = self.orchestrator_request("Tasks?$top=20&$orderby=CreationTime desc", folder_id=folder_id)
        return res.get("value", [])
