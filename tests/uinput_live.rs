use edgepad::core::{
    AxisRange, Capabilities, EdgeWidths, EngineOptions, Gesture, GestureDirection, Zone, ZoneSet,
};
use edgepad::proxy::{
    run_proxy_with_gesture_handler_and_ready, GestureHandler, ProxyMode, ProxyRunConfig,
    ProxyRunLimit, StopAfterFrameLimit,
};
use edgepad::raw::{RawEvent, RawOutputSink};
use edgepad::uinput::{build_virtual_touchpad, UinputRawOutputSink, VirtualTouchpadSpec};
use std::sync::mpsc;
use std::thread;
use std::time::Duration;

fn live_test_capabilities() -> Capabilities {
    Capabilities {
        slot_min: 0,
        slot_max: 4,
        x: AxisRange { min: 0, max: 1000 },
        y: AxisRange { min: 0, max: 700 },
    }
}

fn emit_frame(
    sink: &mut UinputRawOutputSink<evdev::uinput::VirtualDevice>,
    events: impl IntoIterator<Item = RawEvent>,
) -> Result<(), String> {
    for event in events {
        sink.emit(event)
            .map_err(|err| format!("failed to buffer raw event: {err:?}"))?;
    }
    sink.sync()
        .map_err(|err| format!("failed to emit uinput frame: {err:?}"))
}

#[test]
#[ignore = "requires /dev/uinput and permission to create virtual input devices"]
fn creates_virtual_touchpad_and_emits_center_contact() -> Result<(), String> {
    let spec = VirtualTouchpadSpec::named(live_test_capabilities(), "edgepad live test touchpad");
    let device = build_virtual_touchpad(&spec).map_err(|err| {
        format!(
            "failed to create virtual touchpad via /dev/uinput; load uinput and check permissions: {err}"
        )
    })?;
    let mut sink = UinputRawOutputSink::new(device);

    thread::sleep(Duration::from_millis(50));

    emit_frame(
        &mut sink,
        [
            RawEvent::abs_mt_slot(0),
            RawEvent::abs_mt_tracking_id(1),
            RawEvent::abs_mt_position_x(500),
            RawEvent::abs_mt_position_y(300),
            RawEvent::btn_touch(true),
            RawEvent::btn_tool_finger(true),
            RawEvent::abs_x(500),
            RawEvent::abs_y(300),
        ],
    )?;

    emit_frame(
        &mut sink,
        [
            RawEvent::abs_mt_slot(0),
            RawEvent::abs_mt_tracking_id(-1),
            RawEvent::btn_touch(false),
            RawEvent::btn_tool_finger(false),
        ],
    )
}

struct ChannelGestureHandler(mpsc::Sender<Gesture>);

impl GestureHandler for ChannelGestureHandler {
    fn handle_gesture(&mut self, gesture: Gesture) {
        let _ = self.0.send(gesture);
    }
}

fn live_press_hold_options() -> EngineOptions {
    EngineOptions {
        press_hold_zones: ZoneSet::from_zones([Zone::Left]),
        ..EngineOptions::default()
    }
}

fn create_live_source(
    name: &str,
) -> Result<
    (
        UinputRawOutputSink<evdev::uinput::VirtualDevice>,
        std::path::PathBuf,
    ),
    String,
> {
    let spec = VirtualTouchpadSpec::named(live_test_capabilities(), name);
    let mut device = build_virtual_touchpad(&spec)
        .map_err(|err| format!("failed to create live source touchpad: {err}"))?;
    let device_path = device
        .enumerate_dev_nodes_blocking()
        .map_err(|err| format!("failed to enumerate live source touchpad: {err}"))?
        .next()
        .ok_or_else(|| "live source touchpad exposed no event node".to_string())?
        .map_err(|err| format!("failed to resolve live source event node: {err}"))?;
    thread::sleep(Duration::from_millis(100));
    Ok((UinputRawOutputSink::new(device), device_path))
}

fn emit_left_hold(
    source: &mut UinputRawOutputSink<evdev::uinput::VirtualDevice>,
    tracking_id: i32,
    hold_ms: u64,
) -> Result<(), String> {
    emit_frame(
        source,
        [
            RawEvent::abs_mt_slot(0),
            RawEvent::abs_mt_tracking_id(tracking_id),
            RawEvent::abs_mt_position_x(20),
            RawEvent::abs_mt_position_y(300),
            RawEvent::btn_touch(true),
            RawEvent::btn_tool_finger(true),
        ],
    )?;
    thread::sleep(Duration::from_millis(hold_ms));
    emit_frame(
        source,
        [
            RawEvent::abs_mt_slot(0),
            RawEvent::abs_mt_tracking_id(-1),
            RawEvent::btn_touch(false),
            RawEvent::btn_tool_finger(false),
        ],
    )
}

#[test]
#[ignore = "requires /dev/uinput and permission to create and grab virtual input devices"]
fn live_proxy_recognizes_press_hold_from_real_uinput_frames() -> Result<(), String> {
    let (mut source, device_path) = create_live_source("edgepad live press-hold source")?;
    // Prime the kernel slot before edgepad opens the event node so uinput
    // suppresses unchanged axes and the proxy must seed and retain Type-B slot coordinates.
    emit_left_hold(&mut source, 99, 60)?;
    let (gesture_sender, gesture_receiver) = mpsc::channel();
    let (ready_sender, ready_receiver) = mpsc::channel();

    let proxy = thread::spawn(move || {
        let mut handler = ChannelGestureHandler(gesture_sender);
        run_proxy_with_gesture_handler_and_ready(
            &ProxyRunConfig {
                device_path,
                limit: ProxyRunLimit::Frames {
                    frame_boundaries: 2,
                    stop_after_limit: StopAfterFrameLimit::WhenIdle,
                },
                edge_widths: EdgeWidths::all(0.10),
                engine_options: live_press_hold_options(),
                slider_specs: Vec::new(),
                mode: ProxyMode::UinputGrab,
            },
            &mut handler,
            &mut |_| {
                ready_sender
                    .send(())
                    .map_err(|_| "live test readiness receiver disappeared".to_string())
            },
        )
    });

    ready_receiver
        .recv_timeout(Duration::from_secs(3))
        .map_err(|err| format!("live proxy did not become ready: {err}"))?;
    emit_left_hold(&mut source, 100, 650)?;

    let summary = proxy
        .join()
        .map_err(|_| "live proxy thread panicked".to_string())??;
    let gesture = gesture_receiver
        .recv_timeout(Duration::from_secs(2))
        .map_err(|err| {
            format!(
                "live proxy emitted no press-hold: {err}; runtime stats: {:?}",
                summary.stats
            )
        })?;

    assert_eq!(gesture.direction, GestureDirection::PressHold);
    assert_eq!(gesture.zone, Zone::Left);
    assert_eq!(summary.stats.gestures, vec![gesture]);
    Ok(())
}

#[test]
#[ignore = "requires /dev/uinput and permission to create and grab virtual input devices"]
fn live_proxy_confirms_press_hold_on_idle_deadline() -> Result<(), String> {
    let (mut source, device_path) = create_live_source("edgepad live press-hold-deadline source")?;
    let (gesture_sender, gesture_receiver) = mpsc::channel();
    let (ready_sender, ready_receiver) = mpsc::channel();

    let proxy = thread::spawn(move || {
        let mut handler = ChannelGestureHandler(gesture_sender);
        run_proxy_with_gesture_handler_and_ready(
            &ProxyRunConfig {
                device_path,
                limit: ProxyRunLimit::Frames {
                    frame_boundaries: 1,
                    stop_after_limit: StopAfterFrameLimit::WhenIdle,
                },
                edge_widths: EdgeWidths::all(0.10),
                engine_options: live_press_hold_options(),
                slider_specs: Vec::new(),
                mode: ProxyMode::UinputGrab,
            },
            &mut handler,
            &mut |_| {
                ready_sender
                    .send(())
                    .map_err(|_| "live test readiness receiver disappeared".to_string())
            },
        )
    });

    ready_receiver
        .recv_timeout(Duration::from_secs(3))
        .map_err(|err| format!("live proxy did not become ready: {err}"))?;
    emit_left_hold(&mut source, 200, 650)?;

    let summary = proxy
        .join()
        .map_err(|_| "live proxy thread panicked".to_string())??;
    let gesture = gesture_receiver
        .recv_timeout(Duration::from_secs(2))
        .map_err(|err| {
            format!(
                "idle deadline emitted no press-hold: {err}; runtime stats: {:?}",
                summary.stats
            )
        })?;

    assert_eq!(gesture.direction, GestureDirection::PressHold);
    assert_eq!(gesture.zone, Zone::Left);
    assert_eq!(summary.stats.gestures, vec![gesture]);
    assert!(!summary.stats.idle_drain_timed_out);
    Ok(())
}
