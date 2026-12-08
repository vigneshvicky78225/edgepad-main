"""Unit tests for Search Keys, key database completeness, and Rust/Python consistency."""

import os
import re
import sys
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QCoreApplication

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "gui"))

from backend.controller import EdgepadController  # noqa: E402
from backend.key_definitions import KNOWN_KEYS, get_key_code, search_keys  # noqa: E402


class TestKeySearch(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QCoreApplication.instance() or QCoreApplication([])

    def _names(self, results):
        return {entry["name"] for entry in results}

    def test_search_alphabetic_and_numeric_keys(self):
        self.assertIn("KEY_A", self._names(search_keys("A")))
        self.assertIn("KEY_Z", self._names(search_keys("z")))
        self.assertIn("KEY_0", self._names(search_keys("0")))
        self.assertIn("KEY_9", self._names(search_keys("9")))

    def test_search_function_keys_f1_to_f24(self):
        for num in (1, 12, 13, 24):
            results = search_keys(f"F{num}")
            self.assertIn(f"KEY_F{num}", self._names(results))

    def test_search_modifiers_and_aliases(self):
        ctrl_names = self._names(search_keys("Ctrl"))
        self.assertIn("KEY_LEFTCTRL", ctrl_names)
        self.assertIn("KEY_RIGHTCTRL", ctrl_names)

        shift_names = self._names(search_keys("Shift"))
        self.assertIn("KEY_LEFTSHIFT", shift_names)
        self.assertIn("KEY_RIGHTSHIFT", shift_names)

        super_names = self._names(search_keys("Super"))
        self.assertIn("KEY_LEFTMETA", super_names)
        self.assertIn("KEY_RIGHTMETA", super_names)
        self.assertIn("KEY_LEFTMETA", self._names(search_keys("Windows")))

    def test_search_navigation_and_aliases(self):
        self.assertIn("KEY_ESC", self._names(search_keys("Esc")))
        self.assertIn("KEY_ENTER", self._names(search_keys("Return")))
        self.assertIn("KEY_UP", self._names(search_keys("Up")))
        self.assertIn("KEY_DOWN", self._names(search_keys("Down")))

        arrow_names = self._names(search_keys("Arrow"))
        self.assertTrue({"KEY_UP", "KEY_DOWN", "KEY_LEFT", "KEY_RIGHT"}.issubset(arrow_names))

        page_names = self._names(search_keys("Page"))
        self.assertIn("KEY_PAGEUP", page_names)
        self.assertIn("KEY_PAGEDOWN", page_names)

        self.assertIn("KEY_HOME", self._names(search_keys("Home")))
        self.assertIn("KEY_END", self._names(search_keys("End")))

    def test_search_keypad_and_symbols(self):
        num_names = self._names(search_keys("Num"))
        self.assertIn("KEY_KP0", num_names)
        self.assertIn("KEY_KPENTER", num_names)
        self.assertIn("KEY_NUMLOCK", num_names)

        self.assertIn("KEY_KPENTER", self._names(search_keys("KP_Enter")))
        self.assertIn("KEY_MINUS", self._names(search_keys("hyphen")))

    def test_search_media_and_display(self):
        vol_names = self._names(search_keys("Volume"))
        self.assertIn("KEY_VOLUMEUP", vol_names)
        self.assertIn("KEY_VOLUMEDOWN", vol_names)
        self.assertIn("KEY_MUTE", self._names(search_keys("Mute")))
        bright_names = self._names(search_keys("Brightness"))
        self.assertIn("KEY_BRIGHTNESSUP", bright_names)
        self.assertIn("KEY_BRIGHTNESSDOWN", bright_names)

    def test_case_insensitive_partial_and_whitespace_trimming(self):
        self.assertEqual(search_keys("  esc  "), search_keys("ESC"))
        self.assertIn("KEY_BRIGHTNESSUP", self._names(search_keys("  bright ")))

    def test_empty_query_returns_all_and_nonexistent_returns_empty(self):
        self.assertEqual(len(search_keys("")), len(KNOWN_KEYS))
        self.assertEqual(len(search_keys("   ")), len(KNOWN_KEYS))
        self.assertEqual(search_keys("nonexistent_xyz_key_999"), [])

    def test_browse_and_search_consistency_and_assignment(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            old_cfg = os.environ.get("XDG_CONFIG_HOME")
            os.environ["XDG_CONFIG_HOME"] = tmpdir
            try:
                controller = EdgepadController()
                self.assertEqual(controller.knownKeys, KNOWN_KEYS)
                self.assertEqual(controller.filterKeys(""), KNOWN_KEYS)

                matches = controller.filterKeys("KP_Enter")
                self.assertTrue(any(k["name"] == "KEY_KPENTER" for k in matches))

                controller.setPressHoldZoneRule(
                    "top",
                    {"action_type": "key", "keys": ["KEY_KPENTER"]},
                )
                top_rules = [r for r in controller.pressHoldRules if r.get("edge") == "top"]
                self.assertEqual(len(top_rules), 1)
                self.assertEqual(top_rules[0]["action_type"], "key")
                self.assertEqual(top_rules[0]["keys"], ["KEY_KPENTER"])
            finally:
                if old_cfg is None:
                    os.environ.pop("XDG_CONFIG_HOME", None)
                else:
                    os.environ["XDG_CONFIG_HOME"] = old_cfg

    def test_python_and_rust_known_keys_stay_in_sync(self):
        rust_src = (REPO_ROOT / "src" / "keyboard.rs").read_text(encoding="utf-8")
        rust_keys = {
            name: int(code, 0)
            for name, code in re.findall(r'\("(KEY_[A-Z0-9_]+)",\s*(0x[0-9a-fA-F]+|\d+),', rust_src)
        }
        for entry in KNOWN_KEYS:
            self.assertIn(entry["name"], rust_keys, f"{entry['name']} missing from src/keyboard.rs")
            self.assertEqual(
                rust_keys[entry["name"]],
                entry["code"],
                f"Code mismatch for {entry['name']}: Python={entry['code']}, Rust={rust_keys[entry['name']]}",
            )
            self.assertEqual(get_key_code(entry["name"]), entry["code"])


if __name__ == "__main__":
    unittest.main()
