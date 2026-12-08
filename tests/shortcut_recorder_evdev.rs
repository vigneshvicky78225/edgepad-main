use std::fs;
use std::io::{BufRead, BufReader, Read, Write};
use std::path::PathBuf;
use std::process::{Command, Stdio};
use std::thread;
use std::time::{Duration, SystemTime, UNIX_EPOCH};

use edgepad::shortcut_recorder::{
    RecorderState, RecorderUpdate, ShortcutRecorderEngine, KEY_ENTER_CODE,
};
use evdev::{uinput::VirtualDevice, AttributeSet, EventType, InputEvent, KeyCode};

fn unique_temp_dir(prefix: &str) -> PathBuf {
    let nanos = SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .unwrap_or_default()
        .as_nanos();
    std::env::temp_dir().join(format!("{prefix}-{}-{nanos}", std::process::id()))
}

#[test]
fn recorder_engine_supports_all_modifier_combinations_and_resets_cleanly() {
    let mut engine = ShortcutRecorderEngine::new();

    // Multiple modifiers: Shift + Super + S
    engine.handle_key_event(42, 1); // KEY_LEFTSHIFT
    engine.handle_key_event(125, 1); // KEY_LEFTMETA
    match engine.handle_key_event(31, 1) {
        RecorderUpdate::ShortcutDetected(sc) => {
            assert_eq!(sc.modifiers, vec!["KEY_LEFTSHIFT", "KEY_LEFTMETA"]);
            assert_eq!(sc.key, "KEY_S");
            assert_eq!(sc.display, "Shift + Super + S");
        }
        other => panic!("expected Shift+Super+S, got {other:?}"),
    }

    // Release all keys -> no stuck state, can still confirm
    engine.handle_key_event(31, 0);
    engine.handle_key_event(125, 0);
    engine.handle_key_event(42, 0);

    let confirmed = engine.confirm().expect("shortcut should confirm");
    assert_eq!(
        confirmed.keys,
        vec!["KEY_LEFTSHIFT", "KEY_LEFTMETA", "KEY_S"]
    );
    assert_eq!(engine.state(), RecorderState::Completed);

    // Further events after completion are ignored
    assert_eq!(engine.handle_key_event(30, 1), RecorderUpdate::None);
}

#[test]
fn cli_record_shortcut_reports_no_keyboards_cleanly_on_empty_input_root() {
    let dir = unique_temp_dir("edgepad-empty-input-root");
    fs::create_dir_all(&dir).expect("temp input root should be created");

    let output = Command::new(env!("CARGO_BIN_EXE_edgepad"))
        .args(["record-shortcut", "--json", "--input-root"])
        .arg(&dir)
        .output()
        .expect("edgepad record-shortcut should run");

    let _ = fs::remove_dir_all(&dir);
    assert!(!output.status.success());
    let stdout = String::from_utf8_lossy(&output.stdout);
    assert!(
        stdout.contains(r#""code":"no_keyboards""#),
        "stdout was: {stdout}"
    );
}

#[test]
#[ignore = "requires /dev/uinput and permission to create and grab virtual input devices"]
fn live_uinput_keyboard_grab_suppresses_and_records_super_e_and_releases_grab() {
    let mut keys = AttributeSet::<KeyCode>::new();
    for code in 1..=255 {
        keys.insert(KeyCode(code));
    }
    let mut vkbd = VirtualDevice::builder()
        .expect("uinput virtual keyboard builder")
        .name("test uinput virtual keyboard")
        .with_keys(&keys)
        .expect("with_keys")
        .build()
        .expect("build virtual keyboard");

    let dev_paths: Vec<PathBuf> = vkbd
        .enumerate_dev_nodes_blocking()
        .expect("dev nodes")
        .filter_map(Result::ok)
        .collect();
    let vkbd_path = dev_paths.into_iter().next().expect("virtual keyboard path");
    thread::sleep(Duration::from_millis(120));

    let mut child = Command::new(env!("CARGO_BIN_EXE_edgepad"))
        .args(["record-shortcut", "--json", "--timeout", "10"])
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .spawn()
        .expect("record-shortcut should spawn");

    let stdout = child.stdout.take().expect("stdout");
    let mut reader = BufReader::new(stdout);
    let mut stdin = child.stdin.take().expect("stdin");

    let mut ready_line = String::new();
    reader.read_line(&mut ready_line).expect("read ready line");
    assert!(
        ready_line.contains(r#""type":"ready""#),
        "ready line was: {ready_line}"
    );

    // Verify grab is active by opening the virtual keyboard node and attempting grab from outside (must fail EBUSY)
    let mut probe = evdev::Device::open(&vkbd_path).expect("open vkbd");
    assert!(
        probe.grab().is_err(),
        "virtual keyboard must be exclusively grabbed (EVIOCGRAB) during recording"
    );

    // Emit Super + E, then Enter to confirm
    let emit_key = |dev: &mut VirtualDevice, code: u16, val: i32| {
        let ev = InputEvent::new(EventType::KEY.0, code, val);
        let syn = InputEvent::new(EventType::SYNCHRONIZATION.0, 0, 0);
        dev.emit(&[ev, syn]).expect("emit key");
    };
    emit_key(&mut vkbd, 125, 1); // KEY_LEFTMETA down
    emit_key(&mut vkbd, 18, 1); // KEY_E down
    thread::sleep(Duration::from_millis(30));
    emit_key(&mut vkbd, 18, 0);
    emit_key(&mut vkbd, 125, 0);
    thread::sleep(Duration::from_millis(30));
    emit_key(&mut vkbd, KEY_ENTER_CODE, 1);
    emit_key(&mut vkbd, KEY_ENTER_CODE, 0);

    let _ = stdin.write_all(b"stop\n");
    let status = child.wait().expect("child should exit");
    assert!(status.success(), "record-shortcut should exit 0");

    let mut out_str = ready_line;
    reader.read_to_string(&mut out_str).expect("read stdout");
    assert!(out_str.contains(r#""type":"ready""#), "stdout: {out_str}");
    assert!(
        out_str.contains(r#""suppression":true"#),
        "stdout: {out_str}"
    );
    assert!(
        out_str.contains(r#""type":"confirmed""#),
        "stdout: {out_str}"
    );
    assert!(
        out_str.contains(r#""display":"Super + E""#),
        "stdout: {out_str}"
    );

    // Verify grab was released immediately after recording finished
    probe
        .grab()
        .expect("virtual keyboard grab must be released after recording");
    let _ = probe.ungrab();
}
