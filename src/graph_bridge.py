"""Microsoft Cloud Bridge (Microsoft Graph / Entra ID / Intune).

Versucht optional, ein Access-Token über die Umgebungsvariable MS_GRAPH_TOKEN oder
die angemeldete Azure CLI (`az account get-access-token`) zu beziehen.
Ohne aktive Cloud-Sitzung liefert die Bridge realistische Demo-Daten, damit die
Oberfläche sofort lokal getestet und vorgeführt werden kann.
"""

from __future__ import annotations

import json
import os
import platform
import socket
import subprocess
import urllib.error
import urllib.request
from datetime import datetime


def _get_graph_token() -> str | None:
    """Liest optional ein Microsoft-Graph-Bearer-Token aus ENV oder Azure CLI."""
    env_token = os.environ.get("MS_GRAPH_TOKEN", "").strip()
    if env_token:
        return env_token

    if os.environ.get("M365_DOT_USE_AZ_CLI", "0") == "1":
        try:
            proc = subprocess.run(
                [
                    "az",
                    "account",
                    "get-access-token",
                    "--resource",
                    "https://graph.microsoft.com",
                    "--query",
                    "accessToken",
                    "-o",
                    "tsv",
                ],
                capture_output=True,
                text=True,
                timeout=8,
                check=False,
            )
            if proc.returncode == 0 and proc.stdout.strip():
                return proc.stdout.strip()
        except OSError:
            return None
    return None


def _graph_get(endpoint: str, token: str) -> dict:
    url = f"https://graph.microsoft.com/v1.0/{endpoint.lstrip('/')}"
    req = urllib.request.Request(
        url=url,
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/json",
        },
        method="GET",
    )
    with urllib.request.urlopen(req, timeout=10) as resp:
        return json.loads(resp.read().decode("utf-8"))


def get_local_device_info(access_mode: str = "no_access") -> dict:
    """Liefert grundlegende Informationen zum lokalen Windows-Client."""
    return {
        "name": socket.gethostname(),
        "label": "Dieser Computer",
        "os": f"{platform.system()} {platform.release()}",
        "online": True,
        "access_mode": access_mode,
        "access_text": "Nur Lesen (Freigegeben)" if access_mode == "read_only" else "Kein Zugriff",
        "source": "Lokal",
    }


def get_cloud_status() -> dict:
    """Ruft Microsoft-365-/Intune-Geräte über Microsoft Graph ab (mit Demo-Fallback)."""
    token = _get_graph_token()
    now_str = datetime.now().strftime("%H:%M:%S")

    if token:
        try:
            me = _graph_get("me?$select=displayName,userPrincipalName", token)
            devices_resp = _graph_get(
                "deviceManagement/managedDevices?$top=5&$select=deviceName,operatingSystem,complianceState,lastSyncDateTime",
                token,
            )
            cloud_devices = [
                {
                    "name": d.get("deviceName", "Unbekannt"),
                    "os": d.get("operatingSystem", "Windows"),
                    "compliance": d.get("complianceState", "unknown"),
                    "online": True,
                    "source": "Microsoft Intune (Live)",
                }
                for d in devices_resp.get("value", [])
            ]
            return {
                "mode": "live",
                "connected": True,
                "tenant_user": me.get("displayName") or me.get("userPrincipalName", "Microsoft 365"),
                "synced_at": now_str,
                "devices": cloud_devices,
            }
        except (urllib.error.URLError, urllib.error.HTTPError, KeyError, json.JSONDecodeError) as exc:
            return {
                "mode": "demo",
                "connected": False,
                "tenant_user": "Demo-Tenant (Graph-Fallback)",
                "synced_at": now_str,
                "error": str(exc),
                "devices": _demo_cloud_devices(),
            }

    return {
        "mode": "demo",
        "connected": True,
        "tenant_user": "Microsoft 365 (Demo-Bridge)",
        "synced_at": now_str,
        "devices": _demo_cloud_devices(),
    }


def _demo_cloud_devices() -> list[dict]:
    return [
        {
            "name": "NB-HH-001",
            "os": "Windows 11 Enterprise",
            "compliance": "compliant",
            "online": True,
            "source": "Microsoft Intune",
        },
        {
            "name": "NB-HH-003",
            "os": "Windows 11 Pro",
            "compliance": "noncompliant",
            "online": True,
            "source": "Microsoft Intune",
        },
        {
            "name": "SRV-AZ-TOFU01",
            "os": "Azure Container App",
            "compliance": "compliant",
            "online": True,
            "source": "Microsoft Azure",
        },
    ]
