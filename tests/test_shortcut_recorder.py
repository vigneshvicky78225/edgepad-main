"""Tests for the live keyboard shortcut recorder state machine and controller integration."""

from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PySide6.QtCore import QCoreApplication

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from gui.backend.controller import EdgepadController
from gui.backend.shortcut_recorder import (
    STATE_CANCELLED,
    STATE_COMPLETED,
    STATE_ERROR,
    STATE_IDLE,
    STATE_RECORDING,
    STATE_SHORTCUT_DETECTED,
    ShortcutRecorder,
    detect_session_type,
)

_app = QCoreApplication.instance() or QCoreApplication([])


class TestShortcutRecorder(unittest.TestCase):
    def test_session_type_detection(self):
        with patch.dict(os.environ, {"XDG_SESSION_TYPE": "wayland"}, clear=True):
            self.assertEqual(detect_session_type(), "wayland")
        with patch.dict(os.environ, {"XDG_SESSION_TYPE": "x11"}, clear=True):
            self.assertEqual(detect_session_type(), "x11")
        with patch.dict(os.environ, {"WAYLAND_DISPLAY": "wayland-0"}, clear=True):
            self.assertEqual(detect_session_type(), "wayland")
        with patch.dict(os.environ, {"DISPLAY": ":0"}, clear=True):
            self.assertEqual(detect_session_type(), "x11")

    def test_evdev_backend_messages_drive_state_machine(self):
        rec = ShortcutRecorder()
        self.assertEqual(rec.state, STATE_IDLE)

        # Ready from evdev-grab
        rec._handle_backend_message(
            {"type": "ready", "backend": "evdev-grab", "suppression": True, "device_count": 1}
        )
        self.assertEqual(rec.state, STATE_RECORDING)
        self.assertTrue(rec.suppression_active)
        self.assertEqual(rec.capture_backend, "evdev-grab")

        # Modifier preview
        rec._handle_backend_message(
            {"type": "preview", "modifiers": ["KEY_LEFTCTRL", "KEY_LEFTALT"], "display": "Ctrl + Alt"}
        )
        self.assertEqual(rec.state, STATE_RECORDING)
        self.assertFalse(rec.current_shortcut["valid"])

        # Detected combination (Ctrl + Alt + T)
        rec._handle_backend_message(
            {
                "type": "detected",
                "modifiers": ["KEY_LEFTCTRL", "KEY_LEFTALT"],
                "key": "KEY_T",
                "keys": ["KEY_LEFTCTRL", "KEY_LEFTALT", "KEY_T"],
                "display": "Ctrl + Alt + T",
            }
        )
        self.assertEqual(rec.state, STATE_SHORTCUT_DETECTED)
        self.assertTrue(rec.current_shortcut["valid"])
        self.assertEqual(rec.current_shortcut["display"], "Ctrl + Alt + T")

        # Confirm
        confirmed = rec.stop_recording()
        self.assertIsNotNone(confirmed)
        self.assertEqual(rec.state, STATE_COMPLETED)
        self.assertFalse(rec.suppression_active)
        self.assertEqual(confirmed["keys"], ["KEY_LEFTCTRL", "KEY_LEFTALT", "KEY_T"])

    def test_permission_denied_triggers_explicit_wayland_or_x11_fallback(self):
        with patch.dict(os.environ, {"XDG_SESSION_TYPE": "wayland"}, clear=True):
            rec = ShortcutRecorder()
            rec._session_type = "wayland"
            rec._handle_backend_message(
                {
                    "type": "error",
                    "code": "permission_denied",
                    "message": "Permission denied opening keyboard event devices.",
                }
            )
            self.assertEqual(rec.state, STATE_RECORDING)
            self.assertEqual(rec.capture_backend, "qt-focused-fallback")
            self.assertFalse(rec.suppression_active)
            self.assertIn("Wayland", rec.warning_message)

        # Focused fallback handles key events, ignores autorepeat, rejects modifier-only
        rec.handle_qt_key_event(0x01000021, 0x04000000, is_auto_repeat=False)  # Ctrl only
        self.assertEqual(rec.state, STATE_RECORDING)
        self.assertIsNone(rec.stop_recording())
        self.assertIn("Press a primary key", rec.error_message)

        # Super + E in fallback
        sc = rec.handle_qt_key_event(0x45, 0x10000000, is_auto_repeat=False)  # Meta + E
        self.assertEqual(rec.state, STATE_SHORTCUT_DETECTED)
        self.assertEqual(sc["display"], "Super + E")

        # Cancel clears transient keys
        rec.cancel_recording()
        self.assertEqual(rec.state, STATE_CANCELLED)
        self.assertFalse(rec.current_shortcut["valid"])

    def test_device_disconnect_error_transitions_to_error(self):
        rec = ShortcutRecorder()
        rec._handle_backend_message(
            {
                "type": "error",
                "code": "device_disconnected",
                "message": "Keyboard disconnected during recording.",
            }
        )
        self.assertEqual(rec.state, STATE_ERROR)
        self.assertIn("disconnected", rec.error_message.lower())

    def test_controller_duplicate_shortcut_detection_and_persistence(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            cfg_path = Path(tmpdir) / "edgepad.toml"
            ctrl = EdgepadController(config_path=cfg_path)
            ctrl.setPressHoldZoneRule(
                "top-left",
                {
                    "name": "File Manager",
                    "enabled": True,
                    "keys": ["KEY_LEFTMETA", "KEY_E"],
                    "action": {"type": "shortcut", "keys": ["KEY_LEFTMETA", "KEY_E"]},
                },
            )
            # Same shortcut on another zone is flagged as duplicate
            dup = ctrl.checkDuplicateShortcut("top-right", ["KEY_LEFTMETA", "KEY_E"])
            self.assertEqual(dup, "top-left")
            # Same zone is not a duplicate of itself
            self.assertEqual(ctrl.checkDuplicateShortcut("top-left", ["KEY_LEFTMETA", "KEY_E"]), "")

            ctrl.saveConfiguration()
            reloaded = EdgepadController(config_path=cfg_path)
            self.assertEqual(
                reloaded.pressHoldZoneRules["top-left"]["keys"],
                ["KEY_LEFTMETA", "KEY_E"],
            )


if __name__ == "__main__":
    unittest.main()
