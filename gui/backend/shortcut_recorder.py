"""Native Linux keyboard shortcut recorder state machine for Edgepad GUI.

Coordinates the Rust `edgepad record-shortcut` evdev+EVIOCGRAB backend for
system-suppressed physical keyboard capture, with explicit session detection
and focused-window fallback when evdev permissions are unavailable.
"""

from __future__ import annotations

import atexit
import json
import os
import shutil
from pathlib import Path
from typing import Any

from PySide6.QtCore import QObject, QProcess, Signal

from gui.backend.key_definitions import (
    MODIFIER_ORDER,
    format_shortcut,
    normalize_shortcut_keys,
    parse_qt_key_event,
)

STATE_IDLE = "IDLE"
STATE_INITIALIZING = "INITIALIZING"
STATE_RECORDING = "RECORDING"
STATE_SHORTCUT_DETECTED = "SHORTCUT_DETECTED"
STATE_SAVING = "SAVING"
STATE_COMPLETED = "COMPLETED"
STATE_CANCELLED = "CANCELLED"
STATE_ERROR = "ERROR"


def detect_session_type() -> str:
    """Detects active Linux graphical session type ('wayland', 'x11', or 'unknown')."""
    session = os.environ.get("XDG_SESSION_TYPE", "").strip().lower()
    if session in ("wayland", "x11"):
        return session
    if os.environ.get("WAYLAND_DISPLAY"):
        return "wayland"
    if os.environ.get("DISPLAY"):
        return "x11"
    return "unknown"


def find_edgepad_binary() -> str | None:
    """Finds the Edgepad Rust binary for native evdev shortcut capture."""
    repo_root = Path(__file__).resolve().parent.parent.parent
    candidates = [
        shutil.which("edgepad"),
        str(repo_root / "target" / "release" / "edgepad"),
        str(repo_root / "target" / "debug" / "edgepad"),
        "/usr/bin/edgepad",
        "/usr/local/bin/edgepad",
    ]
    for path in candidates:
        if path and os.path.isfile(path) and os.access(path, os.X_OK):
            return path
    return None


class ShortcutRecorder(QObject):
    """Non-blocking shortcut recorder managing native evdev capture and fallback."""

    stateChanged = Signal()
    shortcutConfirmed = Signal(dict)

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._state: str = STATE_IDLE
        self._session_type: str = detect_session_type()
        self._capture_backend: str = "none"
        self._suppression_active: bool = False
        self._modifiers: list[str] = []
        self._primary_key: str = ""
        self._keys: list[str] = []
        self._display: str = ""
        self._error_message: str = ""
        self._warning_message: str = ""
        self._process: QProcess | None = None
        self._stdout_buffer: str = ""
        self._has_confirmed_or_cancelled: bool = False

        atexit.register(self.cleanup)

    @property
    def state(self) -> str:
        return self._state

    @property
    def session_type(self) -> str:
        return self._session_type

    @property
    def capture_backend(self) -> str:
        return self._capture_backend

    @property
    def suppression_active(self) -> bool:
        return self._suppression_active

    @property
    def is_active(self) -> bool:
        return self._state in (STATE_INITIALIZING, STATE_RECORDING, STATE_SHORTCUT_DETECTED)

    @property
    def current_shortcut(self) -> dict[str, Any]:
        return {
            "modifiers": list(self._modifiers),
            "key": self._primary_key,
            "keys": list(self._keys),
            "display": self._display,
            "valid": bool(self._primary_key and self._keys),
        }

    @property
    def error_message(self) -> str:
        return self._error_message

    @property
    def warning_message(self) -> str:
        return self._warning_message

    def _clear_transient_keys(self) -> None:
        self._modifiers = []
        self._primary_key = ""
        self._keys = []
        self._display = ""

    def start_recording(self, input_root: str | None = None) -> None:
        """Starts a live keyboard shortcut recording session."""
        self.cleanup()
        self._clear_transient_keys()
        self._error_message = ""
        self._warning_message = ""
        self._session_type = detect_session_type()
        self._capture_backend = "none"
        self._suppression_active = False
        self._has_confirmed_or_cancelled = False
        self._state = STATE_INITIALIZING
        self.stateChanged.emit()

        binary = find_edgepad_binary()
        if not binary:
            self._activate_focused_fallback(
                "Native evdev recorder binary not found; using focused window capture (system shortcuts may still trigger)."
            )
            return

        proc = QProcess(self)
        proc.setProcessChannelMode(QProcess.ProcessChannelMode.SeparateChannels)
        proc.readyReadStandardOutput.connect(self._on_stdout_ready)
        proc.finished.connect(self._on_process_finished)
        proc.errorOccurred.connect(self._on_process_error)

        args = ["record-shortcut", "--json", "--timeout", "30"]
        if input_root:
            args.extend(["--input-root", input_root])

        self._stdout_buffer = ""
        self._process = proc
        proc.start(binary, args)

    def _activate_focused_fallback(self, warning: str) -> None:
        self._capture_backend = "qt-focused-fallback"
        self._suppression_active = False
        self._warning_message = warning
        self._state = STATE_RECORDING
        self.stateChanged.emit()

    def stop_recording(self) -> dict[str, Any] | None:
        """Confirms the detected shortcut and releases any active keyboard grab."""
        if not self.is_active:
            return None

        if not self._primary_key or not self._keys:
            self._error_message = (
                "Press a primary key (optionally with modifiers) before stopping."
            )
            self.stateChanged.emit()
            return None

        self._state = STATE_SAVING
        self.stateChanged.emit()

        shortcut = self.current_shortcut
        self._has_confirmed_or_cancelled = True
        self._stop_process("stop")
        self._suppression_active = False
        self._state = STATE_COMPLETED
        self.stateChanged.emit()
        self.shortcutConfirmed.emit(shortcut)
        return shortcut

    def cancel_recording(self) -> None:
        """Cancels recording without saving and releases any active keyboard grab."""
        if not self.is_active and self._state != STATE_ERROR:
            return
        self._has_confirmed_or_cancelled = True
        self._stop_process("cancel")
        self._suppression_active = False
        self._clear_transient_keys()
        self._error_message = ""
        self._warning_message = ""
        self._state = STATE_CANCELLED
        self.stateChanged.emit()

    def reset_to_idle(self) -> None:
        self.cleanup()
        self._clear_transient_keys()
        self._error_message = ""
        self._warning_message = ""
        self._capture_backend = "none"
        self._suppression_active = False
        self._state = STATE_IDLE
        self.stateChanged.emit()

    def handle_qt_key_event(
        self, qt_key: int, qt_modifiers: int, is_auto_repeat: bool = False
    ) -> dict[str, Any]:
        """Processes a Qt key event when running in focused fallback mode."""
        if self._capture_backend != "qt-focused-fallback" or not self.is_active:
            return self.current_shortcut
        if is_auto_repeat:
            return self.current_shortcut

        # Escape without modifiers cancels
        if qt_key == 0x01000000 and qt_modifiers == 0:  # Qt.Key_Escape
            self.cancel_recording()
            return self.current_shortcut

        # Enter/Return without modifiers confirms if shortcut detected
        if qt_key in (0x01000004, 0x01000005) and qt_modifiers == 0:
            if self._primary_key and self._keys:
                self.stop_recording()
            return self.current_shortcut

        keys, display = parse_qt_key_event(qt_key, qt_modifiers)
        if not keys:
            return self.current_shortcut

        normalized = normalize_shortcut_keys(keys)
        mods = [k for k in normalized if k in MODIFIER_ORDER]
        non_mods = [k for k in normalized if k not in MODIFIER_ORDER]

        if not non_mods:
            self._modifiers = mods
            self._primary_key = ""
            self._keys = []
            self._display = format_shortcut(mods) + " + ..."
            self._state = STATE_RECORDING
            self.stateChanged.emit()
            return self.current_shortcut

        self._modifiers = mods
        self._primary_key = non_mods[-1]
        self._keys = normalized
        self._display = display
        self._error_message = ""
        self._state = STATE_SHORTCUT_DETECTED
        self.stateChanged.emit()
        return self.current_shortcut

    def _on_stdout_ready(self) -> None:
        if not self._process:
            return
        chunk = bytes(self._process.readAllStandardOutput()).decode("utf-8", errors="replace")
        self._stdout_buffer += chunk
        while "\n" in self._stdout_buffer:
            line, self._stdout_buffer = self._stdout_buffer.split("\n", 1)
            line = line.strip()
            if not line:
                continue
            try:
                msg = json.loads(line)
            except Exception:
                continue
            self._handle_backend_message(msg)

    def _handle_backend_message(self, msg: dict[str, Any]) -> None:
        kind = msg.get("type", "")
        if kind == "ready":
            self._capture_backend = str(msg.get("backend", "evdev-grab"))
            self._suppression_active = bool(msg.get("suppression", True))
            self._state = STATE_RECORDING
            self.stateChanged.emit()
        elif kind == "preview":
            self._modifiers = list(msg.get("modifiers", []))
            self._primary_key = ""
            self._keys = []
            self._display = f"{msg.get('display', '')} + ..." if self._modifiers else ""
            self._state = STATE_RECORDING
            self.stateChanged.emit()
        elif kind == "detected":
            self._modifiers = list(msg.get("modifiers", []))
            self._primary_key = str(msg.get("key", ""))
            self._keys = list(msg.get("keys", []))
            self._display = str(msg.get("display", ""))
            self._error_message = ""
            self._state = STATE_SHORTCUT_DETECTED
            self.stateChanged.emit()
        elif kind == "confirmed":
            self._modifiers = list(msg.get("modifiers", []))
            self._primary_key = str(msg.get("key", ""))
            self._keys = list(msg.get("keys", []))
            self._display = str(msg.get("display", ""))
            self._has_confirmed_or_cancelled = True
            self._suppression_active = False
            self._state = STATE_COMPLETED
            shortcut = self.current_shortcut
            self.stateChanged.emit()
            self.shortcutConfirmed.emit(shortcut)
        elif kind == "cancelled":
            self._has_confirmed_or_cancelled = True
            self._suppression_active = False
            self._clear_transient_keys()
            self._state = STATE_CANCELLED
            self.stateChanged.emit()
        elif kind == "error":
            code = str(msg.get("code", "error"))
            message = str(msg.get("message", "Keyboard capture failed."))
            self._suppression_active = False
            if code == "permission_denied":
                self._stop_process("cancel")
                if self._session_type == "wayland":
                    self._activate_focused_fallback(
                        f"{message} (Wayland blocks global capture without evdev access; using focused window capture where desktop shortcuts may still trigger.)"
                    )
                else:
                    self._activate_focused_fallback(
                        f"{message} (Using focused window capture where global desktop shortcuts may still trigger.)"
                    )
            else:
                self._has_confirmed_or_cancelled = True
                self._stop_process("cancel")
                self._error_message = message
                self._state = STATE_ERROR
                self.stateChanged.emit()

    def _on_process_error(self, _err: Any) -> None:
        if self._has_confirmed_or_cancelled or self._capture_backend == "qt-focused-fallback":
            return
        self._activate_focused_fallback(
            "Unable to start native evdev capture; using focused window capture."
        )

    def _on_process_finished(self, _exit_code: int, _exit_status: Any) -> None:
        self._suppression_active = False
        self._process = None
        if not self._has_confirmed_or_cancelled and self._capture_backend == "evdev-grab":
            if self.is_active:
                self._state = STATE_CANCELLED
                self.stateChanged.emit()

    def _stop_process(self, cmd: str) -> None:
        proc = self._process
        self._process = None
        if not proc:
            return
        try:
            if proc.state() != QProcess.ProcessState.NotRunning:
                proc.write(f"{cmd}\n".encode("utf-8"))
                proc.closeWriteChannel()
                if not proc.waitForFinished(600):
                    proc.terminate()
                    if not proc.waitForFinished(400):
                        proc.kill()
        except Exception:
            pass

    def cleanup(self) -> None:
        """Immediately releases any active keyboard capture subprocess and grabs."""
        self._stop_process("cancel")
        self._suppression_active = False
