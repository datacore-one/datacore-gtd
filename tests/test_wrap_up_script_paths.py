#!/usr/bin/env python3
"""Tests for cross-module script resolution in wrap_up_mechanics.py."""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

GTD_LIB = Path(__file__).resolve().parent.parent / "lib"
if str(GTD_LIB) not in sys.path:
    sys.path.insert(0, str(GTD_LIB))

import wrap_up_mechanics as wum


class TestWrapUpModuleScriptPaths(unittest.TestCase):
    def test_prefers_module_lib_over_legacy_core_lib(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            mod_script = root / ".datacore" / "modules" / "datacortex" / "lib" / "journal_parser.py"
            mod_script.parent.mkdir(parents=True)
            mod_script.write_text("# module copy\n")

            legacy_script = root / ".datacore" / "lib" / "journal_parser.py"
            legacy_script.parent.mkdir(parents=True)
            legacy_script.write_text("# legacy copy\n")

            fake_gtd_lib = root / ".datacore" / "modules" / "gtd" / "lib"
            fake_gtd_lib.mkdir(parents=True)

            with mock.patch.object(wum, "DATACORE_ROOT", root), mock.patch.object(wum, "LIB", fake_gtd_lib):
                self.assertEqual(wum._module_script("datacortex", "journal_parser.py"), mod_script)

    def test_falls_back_to_legacy_core_lib(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            legacy_script = root / ".datacore" / "lib" / "nightshift_archival.py"
            legacy_script.parent.mkdir(parents=True)
            legacy_script.write_text("# legacy copy\n")

            fake_gtd_lib = root / ".datacore" / "modules" / "gtd" / "lib"
            fake_gtd_lib.mkdir(parents=True)

            with mock.patch.object(wum, "DATACORE_ROOT", root), mock.patch.object(wum, "LIB", fake_gtd_lib):
                self.assertEqual(wum._module_script("nightshift", "nightshift_archival.py"), legacy_script)

    def test_missing_scripts_reported_explicitly(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            fake_gtd_lib = root / ".datacore" / "modules" / "gtd" / "lib"
            fake_gtd_lib.mkdir(parents=True)

            with (
                mock.patch.object(wum, "DATACORE_ROOT", root),
                mock.patch.object(wum, "LIB", fake_gtd_lib),
                mock.patch.object(wum, "scan_processes", return_value={"kill": [], "flag": []}),
                mock.patch.object(wum, "context_sync_check", return_value={"registry_changed": False}),
                mock.patch.object(wum, "artifact_scan", return_value={}),
                mock.patch.object(wum, "repo_status", return_value=[]),
                mock.patch.object(wum, "_run", return_value=(0, '{"status":"not-applicable"}', "")),
            ):
                pre = wum.cmd_preflight(dry_run=True)
                self.assertFalse(pre["nightshift_archival"]["ok"])
                self.assertIn("missing", pre["nightshift_archival"]["note"])

            with (
                mock.patch.object(wum, "DATACORE_ROOT", root),
                mock.patch.object(wum, "LIB", fake_gtd_lib),
                mock.patch.object(wum, "finalize_session_scope", return_value={"scope": "session", "pushes": []}),
                mock.patch.object(wum, "repo_status", return_value=[]),
            ):
                fin = wum.cmd_finalize(dry_run=True, scope="session")
                self.assertFalse(fin["journal_index"]["ok"])
                self.assertIn("missing", fin["journal_index"]["note"])


if __name__ == "__main__":
    unittest.main()
