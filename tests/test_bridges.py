"""Unit-Tests für die Microsoft-Cloud-Bridge und Zugriffssteuerung."""

from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from graph_bridge import get_cloud_status, get_local_device_info  # noqa: E402


class TestBridges(unittest.TestCase):
    def test_local_device_default_no_access(self) -> None:
        dev = get_local_device_info("no_access")
        self.assertTrue(dev["online"])
        self.assertEqual(dev["access_text"], "Kein Zugriff")

    def test_local_device_read_only(self) -> None:
        dev = get_local_device_info("read_only")
        self.assertEqual(dev["access_text"], "Nur Lesen (Freigegeben)")

    def test_cloud_status_demo_fallback_without_token(self) -> None:
        os.environ.pop("MS_GRAPH_TOKEN", None)
        os.environ.pop("M365_DOT_USE_AZ_CLI", None)
        status = get_cloud_status()
        self.assertEqual(status["mode"], "demo")
        self.assertGreaterEqual(len(status["devices"]), 2)


if __name__ == "__main__":
    unittest.main()
