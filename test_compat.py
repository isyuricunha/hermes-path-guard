"""Offline regression checks for the installed Hermes plugin contract."""
import importlib.util
from pathlib import Path
import unittest
from unittest.mock import patch
import tempfile
import os

spec = importlib.util.spec_from_file_location("compat_plugin", Path(__file__).with_name("__init__.py"))
plugin = importlib.util.module_from_spec(spec)
spec.loader.exec_module(plugin)

class CompatibilityTests(unittest.TestCase):
    def test_home_rules_and_approval(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(plugin, "HOME", Path(tmp)):
            home = Path(tmp)
            self.assertEqual(plugin._pre_tool_call("write_file", {"path": str(home / "loose.txt")})["action"], "block")
            self.assertEqual(plugin._pre_tool_call("patch", {"path": str(home / ".hermes" / "config.yaml")})["action"], "approve")
            self.assertEqual(plugin._pre_tool_call("write_file", {"path": str(home / "repo" / ".env")})["action"], "approve")
            self.assertIsNone(plugin._pre_tool_call("write_file", {"path": str(home / "repo" / "app.py")}))
            self.assertIsNone(plugin._pre_tool_call("read_file", {"path": str(home / ".ssh" / "config")}))
    def test_native_task_relative_path_resolution(self):
        from tools import file_tools
        with tempfile.TemporaryDirectory() as tmp, patch.object(plugin, "HOME", Path(tmp)), patch.object(file_tools, "_resolve_base_dir", return_value=tmp):
            self.assertEqual(plugin._pre_tool_call("write_file", {"path": "loose.txt"}, task_id="test")["action"], "block")

class ProfileTests(unittest.TestCase):
    def hooks(self, **values):
        from types import SimpleNamespace
        result = {}
        plugin.register(SimpleNamespace(get_config=values.get, register_hook=result.__setitem__))
        return result

    def test_custom_message_changes_feedback_only(self):
        hook = self.hooks(loose_message="Move {name} to the workspace.")["pre_tool_call"]
        with tempfile.TemporaryDirectory() as tmp, patch.object(plugin, "HOME", Path(tmp)):
            path = str(Path(tmp) / "new-file-test.txt")
            self.assertEqual(hook("write_file", {"path": path}),
                             {"action": "block", "message": "Move new-file-test.txt to the workspace."})
            self.assertEqual(hook("write_file", {"path": str(Path(tmp) / ".env")})["action"], "approve")
