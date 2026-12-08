//! Live Linux evdev keyboard shortcut recorder with exclusive EVIOCGRAB suppression.
//!
//! Captures physical keyboard events only during an active recording session,
//! suppresses system-level shortcut execution via `EVIOCGRAB`, and guarantees
//! grab release on completion, cancellation, error, or drop.

use std::collections::{BTreeSet, HashSet};
use std::fs;
use std::io::{self, BufRead, Write};
use std::os::fd::AsRawFd;
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::Arc;
use std::thread;
use std::time::{Duration, Instant};

use evdev::{Device, EventType, KeyCode};

use crate::device::event_device_paths;
use crate::keyboard::key_code_to_name;

pub const KEY_ESC_CODE: u16 = 1;
pub const KEY_ENTER_CODE: u16 = 28;
pub const KEY_KPENTER_CODE: u16 = 96;

pub const MODIFIER_CODES: &[u16] = &[
    29,  // KEY_LEFTCTRL
    97,  // KEY_RIGHTCTRL
    56,  // KEY_LEFTALT
    100, // KEY_RIGHTALT
    42,  // KEY_LEFTSHIFT
    54,  // KEY_RIGHTSHIFT
    125, // KEY_LEFTMETA
    126, // KEY_RIGHTMETA
];

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum RecorderState {
    Idle,
    Recording,
    ShortcutDetected,
    Completed,
    Cancelled,
    Error,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct CapturedShortcut {
    pub modifiers: Vec<String>,
    pub key: String,
    pub keys: Vec<String>,
    pub display: String,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum RecorderUpdate {
    None,
    ModifiersPreview {
        modifiers: Vec<String>,
        display: String,
    },
    ShortcutDetected(CapturedShortcut),
    Confirmed(CapturedShortcut),
    Cancelled,
}

pub fn is_modifier_code(code: u16) -> bool {
    MODIFIER_CODES.contains(&code)
}

fn modifier_sort_rank(code: u16) -> u8 {
    match code {
        29 | 97 => 0,   // Ctrl
        56 | 100 => 1,  // Alt
        42 | 54 => 2,   // Shift
        125 | 126 => 3, // Super
        _ => 4,
    }
}

pub fn friendly_key_label(code: u16) -> String {
    match code {
        29 => "Ctrl".to_string(),
        97 => "Right Ctrl".to_string(),
        56 => "Alt".to_string(),
        100 => "Right Alt".to_string(),
        42 => "Shift".to_string(),
        54 => "Right Shift".to_string(),
        125 => "Super".to_string(),
        126 => "Right Super".to_string(),
        1 => "Esc".to_string(),
        28 | 96 => "Enter".to_string(),
        15 => "Tab".to_string(),
        57 => "Space".to_string(),
        14 => "Backspace".to_string(),
        111 => "Delete".to_string(),
        110 => "Insert".to_string(),
        102 => "Home".to_string(),
        107 => "End".to_string(),
        104 => "Page Up".to_string(),
        109 => "Page Down".to_string(),
        103 => "Up".to_string(),
        108 => "Down".to_string(),
        105 => "Left".to_string(),
        106 => "Right".to_string(),
        210 => "Print Screen".to_string(),
        _ => {
            let name = key_code_to_name(code);
            let trimmed = name.strip_prefix("KEY_").unwrap_or(&name);
            if trimmed.len() == 1 {
                trimmed.to_uppercase()
            } else {
                trimmed.replace('_', " ")
            }
        }
    }
}

pub fn canonical_key_name(code: u16) -> Option<String> {
    let name = key_code_to_name(code);
    if name.is_empty() {
        None
    } else {
        Some(name)
    }
}

pub fn format_combo_display(modifiers: &[u16], key: Option<u16>) -> String {
    let mut parts: Vec<String> = modifiers.iter().map(|&c| friendly_key_label(c)).collect();
    if let Some(k) = key {
        parts.push(friendly_key_label(k));
    }
    parts.join(" + ")
}

/// Pure state machine for keyboard shortcut combination detection.
#[derive(Debug, Clone)]
pub struct ShortcutRecorderEngine {
    state: RecorderState,
    held_keys: BTreeSet<u16>,
    detected_modifiers: Vec<u16>,
    detected_key: Option<u16>,
}

impl Default for ShortcutRecorderEngine {
    fn default() -> Self {
        Self::new()
    }
}

impl ShortcutRecorderEngine {
    pub fn new() -> Self {
        Self {
            state: RecorderState::Recording,
            held_keys: BTreeSet::new(),
            detected_modifiers: Vec::new(),
            detected_key: None,
        }
    }

    pub fn state(&self) -> RecorderState {
        self.state
    }

    pub fn current_shortcut(&self) -> Option<CapturedShortcut> {
        let key_code = self.detected_key?;
        let key_name = canonical_key_name(key_code)?;
        let mut mod_names = Vec::new();
        for &m in &self.detected_modifiers {
            if let Some(name) = canonical_key_name(m) {
                mod_names.push(name);
            }
        }
        let mut keys = mod_names.clone();
        keys.push(key_name.clone());
        let display = format_combo_display(&self.detected_modifiers, Some(key_code));
        Some(CapturedShortcut {
            modifiers: mod_names,
            key: key_name,
            keys,
            display,
        })
    }

    pub fn confirm(&mut self) -> Option<CapturedShortcut> {
        let shortcut = self.current_shortcut()?;
        self.state = RecorderState::Completed;
        Some(shortcut)
    }

    pub fn cancel(&mut self) {
        self.state = RecorderState::Cancelled;
        self.held_keys.clear();
        self.detected_modifiers.clear();
        self.detected_key = None;
    }

    /// Process a single Linux EV_KEY event (`value`: 1 = down, 0 = up, 2 = repeat).
    pub fn handle_key_event(&mut self, code: u16, value: i32) -> RecorderUpdate {
        if matches!(
            self.state,
            RecorderState::Completed | RecorderState::Cancelled | RecorderState::Error
        ) {
            return RecorderUpdate::None;
        }

        // Ignore autorepeat events (value == 2) to prevent duplicate entries.
        if value == 2 {
            return RecorderUpdate::None;
        }

        if value == 0 {
            self.held_keys.remove(&code);
            return RecorderUpdate::None;
        }

        if value != 1 {
            return RecorderUpdate::None;
        }

        let has_modifiers_held = self.held_keys.iter().any(|&k| is_modifier_code(k));

        // Escape without modifiers cancels recording immediately.
        if code == KEY_ESC_CODE && !has_modifiers_held {
            self.cancel();
            return RecorderUpdate::Cancelled;
        }

        // Enter without modifiers confirms if a shortcut was already detected.
        if (code == KEY_ENTER_CODE || code == KEY_KPENTER_CODE) && !has_modifiers_held {
            if let Some(shortcut) = self.confirm() {
                return RecorderUpdate::Confirmed(shortcut);
            }
            return RecorderUpdate::None;
        }

        // Ignore duplicate key-down if already held.
        if !self.held_keys.insert(code) {
            return RecorderUpdate::None;
        }

        let mut held_mods: Vec<u16> = self
            .held_keys
            .iter()
            .copied()
            .filter(|&k| is_modifier_code(k))
            .collect();
        held_mods.sort_by_key(|&c| (modifier_sort_rank(c), c));

        if is_modifier_code(code) {
            if self.detected_key.is_none() {
                let mod_names: Vec<String> = held_mods
                    .iter()
                    .filter_map(|&m| canonical_key_name(m))
                    .collect();
                let display = format_combo_display(&held_mods, None);
                return RecorderUpdate::ModifiersPreview {
                    modifiers: mod_names,
                    display,
                };
            }
            return RecorderUpdate::None;
        }

        // Non-modifier primary key pressed: record only if key code is known/supported.
        if canonical_key_name(code).is_none() {
            return RecorderUpdate::None;
        }

        self.detected_modifiers = held_mods;
        self.detected_key = Some(code);
        self.state = RecorderState::ShortcutDetected;

        if let Some(shortcut) = self.current_shortcut() {
            RecorderUpdate::ShortcutDetected(shortcut)
        } else {
            RecorderUpdate::None
        }
    }
}

pub fn is_keyboard_device(device: &Device) -> bool {
    let name = device.name().unwrap_or("");
    if name.starts_with("edgepad ") {
        return false;
    }
    let Some(keys) = device.supported_keys() else {
        return false;
    };
    // Require standard alphanumeric/control keys so mice, touchpads, and power
    // buttons are never grabbed.
    keys.contains(KeyCode::KEY_A)
        && keys.contains(KeyCode::KEY_Z)
        && keys.contains(KeyCode::KEY_ENTER)
        && keys.contains(KeyCode::KEY_ESC)
}

#[derive(Debug)]
struct GrabbedKeyboard {
    path: PathBuf,
    device: Device,
}

impl Drop for GrabbedKeyboard {
    fn drop(&mut self) {
        let _ = self.device.ungrab();
    }
}

#[derive(Debug, Default)]
struct GrabbedKeyboardSet {
    keyboards: Vec<GrabbedKeyboard>,
    permission_denied_count: usize,
}

impl GrabbedKeyboardSet {
    fn scan_and_grab(&mut self, input_root: &Path) -> io::Result<()> {
        let paths = event_device_paths(input_root)?;
        let existing: HashSet<PathBuf> = self.keyboards.iter().map(|kb| kb.path.clone()).collect();

        for path in paths {
            if existing.contains(&path) {
                continue;
            }
            let mut device = match Device::open(&path) {
                Ok(dev) => dev,
                Err(err) if err.kind() == io::ErrorKind::PermissionDenied => {
                    self.permission_denied_count += 1;
                    continue;
                }
                Err(_) => continue,
            };
            if !is_keyboard_device(&device) {
                continue;
            }
            if set_nonblocking(device.as_raw_fd()).is_err() {
                continue;
            }
            if device.grab().is_err() {
                continue;
            }
            self.keyboards.push(GrabbedKeyboard { path, device });
        }
        Ok(())
    }

    fn release_all(&mut self) {
        self.keyboards.clear();
    }
}

fn set_nonblocking(fd: i32) -> io::Result<()> {
    let flags = unsafe { libc::fcntl(fd, libc::F_GETFL) };
    if flags < 0 {
        return Err(io::Error::last_os_error());
    }
    let rc = unsafe { libc::fcntl(fd, libc::F_SETFL, flags | libc::O_NONBLOCK) };
    if rc < 0 {
        return Err(io::Error::last_os_error());
    }
    Ok(())
}

fn emit_json_line(line: &str) {
    let mut stdout = io::stdout().lock();
    let _ = writeln!(stdout, "{line}");
    let _ = stdout.flush();
}

fn json_escape(raw: &str) -> String {
    let mut out = String::with_capacity(raw.len() + 2);
    out.push('"');
    for ch in raw.chars() {
        match ch {
            '"' => out.push_str("\\\""),
            '\\' => out.push_str("\\\\"),
            '\n' => out.push_str("\\n"),
            '\r' => out.push_str("\\r"),
            '\t' => out.push_str("\\t"),
            c => out.push(c),
        }
    }
    out.push('"');
    out
}

fn shortcut_to_json(kind: &str, shortcut: &CapturedShortcut) -> String {
    let mods = shortcut
        .modifiers
        .iter()
        .map(|m| json_escape(m))
        .collect::<Vec<_>>()
        .join(",");
    let keys = shortcut
        .keys
        .iter()
        .map(|k| json_escape(k))
        .collect::<Vec<_>>()
        .join(",");
    format!(
        r#"{{"type":{},"modifiers":[{}],"key":{},"keys":[{}],"display":{}}}"#,
        json_escape(kind),
        mods,
        json_escape(&shortcut.key),
        keys,
        json_escape(&shortcut.display)
    )
}

/// Run the live evdev keyboard shortcut recorder until confirmed, cancelled, or stopped.
///
/// Communicates via single-line JSON on stdout and accepts `stop` / `cancel` on stdin.
pub fn run_cli_recorder(input_root: &Path, timeout_secs: u64) -> Result<(), String> {
    let mut keyboards = GrabbedKeyboardSet::default();
    if let Err(err) = keyboards.scan_and_grab(input_root) {
        let msg = format!("failed to scan input devices: {err}");
        emit_json_line(&format!(
            r#"{{"type":"error","code":"scan_failed","message":{}}}"#,
            json_escape(&msg)
        ));
        return Err(msg);
    }

    if keyboards.keyboards.is_empty() {
        let (code, msg) = if keyboards.permission_denied_count > 0 {
            (
                "permission_denied",
                "Permission denied opening keyboard event devices under /dev/input. Add your user to the 'input' group or install Edgepad's udev rules for global shortcut suppression.",
            )
        } else {
            (
                "no_keyboards",
                "No physical keyboard event devices were found under /dev/input.",
            )
        };
        emit_json_line(&format!(
            r#"{{"type":"error","code":{},"message":{}}}"#,
            json_escape(code),
            json_escape(msg)
        ));
        return Err(msg.to_string());
    }

    emit_json_line(&format!(
        r#"{{"type":"ready","backend":"evdev-grab","suppression":true,"device_count":{}}}"#,
        keyboards.keyboards.len()
    ));

    let stop_requested = Arc::new(AtomicBool::new(false));
    let cancel_requested = Arc::new(AtomicBool::new(false));
    let stop_stdin = stop_requested.clone();
    let cancel_stdin = cancel_requested.clone();

    // Non-blocking stdin control thread: exits cleanly on EOF (parent GUI closed).
    thread::Builder::new()
        .name("edgepad-recorder-ctl".to_string())
        .spawn(move || {
            let stdin = io::stdin();
            for line in stdin.lock().lines() {
                match line {
                    Ok(cmd) => match cmd.trim() {
                        "stop" => {
                            stop_stdin.store(true, Ordering::SeqCst);
                            break;
                        }
                        "cancel" => {
                            cancel_stdin.store(true, Ordering::SeqCst);
                            break;
                        }
                        _ => {}
                    },
                    Err(_) => {
                        cancel_stdin.store(true, Ordering::SeqCst);
                        break;
                    }
                }
            }
            // Parent closed stdin -> treat as cancel so grabs never linger.
            cancel_stdin.store(true, Ordering::SeqCst);
        })
        .map_err(|err| format!("failed to spawn recorder control thread: {err}"))?;

    let mut engine = ShortcutRecorderEngine::new();
    let deadline = Instant::now() + Duration::from_secs(timeout_secs.max(5));
    let mut last_rescan = Instant::now();

    while Instant::now() < deadline {
        if cancel_requested.load(Ordering::SeqCst) {
            engine.cancel();
            keyboards.release_all();
            emit_json_line(r#"{"type":"cancelled"}"#);
            return Ok(());
        }
        if stop_requested.load(Ordering::SeqCst) {
            if let Some(shortcut) = engine.confirm() {
                keyboards.release_all();
                emit_json_line(&shortcut_to_json("confirmed", &shortcut));
            } else {
                keyboards.release_all();
                emit_json_line(r#"{"type":"cancelled"}"#);
            }
            return Ok(());
        }

        if last_rescan.elapsed() >= Duration::from_secs(1) {
            let _ = keyboards.scan_and_grab(input_root);
            last_rescan = Instant::now();
        }

        let mut pollfds: Vec<libc::pollfd> = keyboards
            .keyboards
            .iter()
            .map(|kb| libc::pollfd {
                fd: kb.device.as_raw_fd(),
                events: libc::POLLIN,
                revents: 0,
            })
            .collect();

        if pollfds.is_empty() {
            emit_json_line(
                r#"{"type":"error","code":"device_disconnected","message":"All keyboards were disconnected during recording."}"#,
            );
            return Ok(());
        }

        let rc = unsafe { libc::poll(pollfds.as_mut_ptr(), pollfds.len() as libc::nfds_t, 50) };
        if rc < 0 {
            let err = io::Error::last_os_error();
            if err.kind() == io::ErrorKind::Interrupted {
                continue;
            }
            break;
        }
        if rc == 0 {
            continue;
        }

        let mut disconnected = Vec::new();
        for (idx, pfd) in pollfds.iter().enumerate() {
            if (pfd.revents & (libc::POLLERR | libc::POLLHUP | libc::POLLNVAL)) != 0 {
                disconnected.push(idx);
                continue;
            }
            if (pfd.revents & libc::POLLIN) == 0 {
                continue;
            }

            let key_events: Option<Vec<(u16, i32)>> = {
                let kb = &mut keyboards.keyboards[idx];
                match kb.device.fetch_events() {
                    Ok(events) => Some(
                        events
                            .filter(|ev| ev.event_type() == EventType::KEY)
                            .map(|ev| (ev.code(), ev.value()))
                            .collect(),
                    ),
                    Err(err) if err.kind() == io::ErrorKind::WouldBlock => Some(Vec::new()),
                    Err(_) => None,
                }
            };
            match key_events {
                Some(events) => {
                    for (code, value) in events {
                        match engine.handle_key_event(code, value) {
                            RecorderUpdate::None => {}
                            RecorderUpdate::ModifiersPreview { modifiers, display } => {
                                let mods = modifiers
                                    .iter()
                                    .map(|m| json_escape(m))
                                    .collect::<Vec<_>>()
                                    .join(",");
                                emit_json_line(&format!(
                                    r#"{{"type":"preview","modifiers":[{}],"display":{}}}"#,
                                    mods,
                                    json_escape(&display)
                                ));
                            }
                            RecorderUpdate::ShortcutDetected(shortcut) => {
                                emit_json_line(&shortcut_to_json("detected", &shortcut));
                            }
                            RecorderUpdate::Confirmed(shortcut) => {
                                keyboards.release_all();
                                emit_json_line(&shortcut_to_json("confirmed", &shortcut));
                                return Ok(());
                            }
                            RecorderUpdate::Cancelled => {
                                keyboards.release_all();
                                emit_json_line(r#"{"type":"cancelled"}"#);
                                return Ok(());
                            }
                        }
                    }
                }
                None => {
                    disconnected.push(idx);
                }
            }
        }

        for idx in disconnected.into_iter().rev() {
            keyboards.keyboards.remove(idx);
            let _ = keyboards.scan_and_grab(input_root);
            if keyboards.keyboards.is_empty() {
                emit_json_line(
                    r#"{"type":"error","code":"device_disconnected","message":"Keyboard disconnected during recording."}"#,
                );
                return Ok(());
            }
        }
    }

    keyboards.release_all();
    emit_json_line(r#"{"type":"cancelled","reason":"timeout"}"#);
    Ok(())
}

#[allow(dead_code)]
fn _touch_fs_import(_p: &Path) -> bool {
    fs::metadata(_p).is_ok()
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn detects_ctrl_alt_t_and_ignores_key_repeat() {
        let mut engine = ShortcutRecorderEngine::new();
        assert!(matches!(
            engine.handle_key_event(29, 1), // KEY_LEFTCTRL down
            RecorderUpdate::ModifiersPreview { .. }
        ));
        // Repeat of KEY_LEFTCTRL (value == 2) must be ignored
        assert_eq!(engine.handle_key_event(29, 2), RecorderUpdate::None);
        assert!(matches!(
            engine.handle_key_event(56, 1), // KEY_LEFTALT down
            RecorderUpdate::ModifiersPreview { .. }
        ));
        let update = engine.handle_key_event(20, 1); // KEY_T down
        match update {
            RecorderUpdate::ShortcutDetected(sc) => {
                assert_eq!(sc.modifiers, vec!["KEY_LEFTCTRL", "KEY_LEFTALT"]);
                assert_eq!(sc.key, "KEY_T");
                assert_eq!(sc.keys, vec!["KEY_LEFTCTRL", "KEY_LEFTALT", "KEY_T"]);
                assert_eq!(sc.display, "Ctrl + Alt + T");
            }
            other => panic!("unexpected update: {other:?}"),
        }

        // Releasing keys keeps detected shortcut ready for Enter/Stop
        assert_eq!(engine.handle_key_event(20, 0), RecorderUpdate::None);
        assert_eq!(engine.handle_key_event(56, 0), RecorderUpdate::None);
        assert_eq!(engine.handle_key_event(29, 0), RecorderUpdate::None);

        // Pressing Enter confirms
        match engine.handle_key_event(KEY_ENTER_CODE, 1) {
            RecorderUpdate::Confirmed(sc) => {
                assert_eq!(sc.display, "Ctrl + Alt + T");
            }
            other => panic!("expected Confirmed, got {other:?}"),
        }
    }

    #[test]
    fn escape_cancels_without_modifiers_and_modifier_only_cannot_confirm() {
        let mut engine = ShortcutRecorderEngine::new();
        engine.handle_key_event(29, 1); // Ctrl down
        engine.handle_key_event(29, 0); // Ctrl up
        assert!(engine.confirm().is_none());

        assert_eq!(
            engine.handle_key_event(KEY_ESC_CODE, 1),
            RecorderUpdate::Cancelled
        );
        assert_eq!(engine.state(), RecorderState::Cancelled);
    }

    #[test]
    fn ctrl_shift_esc_records_as_shortcut_because_modifiers_are_held() {
        let mut engine = ShortcutRecorderEngine::new();
        engine.handle_key_event(29, 1); // KEY_LEFTCTRL
        engine.handle_key_event(42, 1); // KEY_LEFTSHIFT
        match engine.handle_key_event(KEY_ESC_CODE, 1) {
            RecorderUpdate::ShortcutDetected(sc) => {
                assert_eq!(sc.keys, vec!["KEY_LEFTCTRL", "KEY_LEFTSHIFT", "KEY_ESC"]);
                assert_eq!(sc.display, "Ctrl + Shift + Esc");
            }
            other => panic!("expected Ctrl+Shift+Esc shortcut, got {other:?}"),
        }
    }

    #[test]
    fn super_e_and_alt_f4_and_single_function_key_record_accurately() {
        let mut engine = ShortcutRecorderEngine::new();
        engine.handle_key_event(125, 1); // KEY_LEFTMETA
        match engine.handle_key_event(18, 1) {
            RecorderUpdate::ShortcutDetected(sc) => {
                assert_eq!(sc.keys, vec!["KEY_LEFTMETA", "KEY_E"]);
                assert_eq!(sc.display, "Super + E");
            }
            other => panic!("expected Super+E, got {other:?}"),
        }

        let mut engine2 = ShortcutRecorderEngine::new();
        engine2.handle_key_event(56, 1); // KEY_LEFTALT
        match engine2.handle_key_event(62, 1) {
            RecorderUpdate::ShortcutDetected(sc) => {
                assert_eq!(sc.keys, vec!["KEY_LEFTALT", "KEY_F4"]);
                assert_eq!(sc.display, "Alt + F4");
            }
            other => panic!("expected Alt+F4, got {other:?}"),
        }

        let mut engine3 = ShortcutRecorderEngine::new();
        match engine3.handle_key_event(63, 1) {
            RecorderUpdate::ShortcutDetected(sc) => {
                assert!(sc.modifiers.is_empty());
                assert_eq!(sc.key, "KEY_F5");
                assert_eq!(sc.display, "F5");
            }
            other => panic!("expected F5, got {other:?}"),
        }
    }
}
