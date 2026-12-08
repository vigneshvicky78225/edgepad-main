"""Linux evdev key definitions and metadata for Edgepad GUI.

Provides searchable key mappings with Linux key codes, canonical names,
human-readable descriptions, and categories.
"""

from __future__ import annotations

from typing import Any


def _k(
    code: int,
    name: str,
    friendly: str,
    category: str,
    description: str = "",
    aliases: list[str] | None = None,
) -> dict[str, Any]:
    return {
        "code": code,
        "name": name,
        "friendly": friendly,
        "category": category,
        "description": description or friendly,
        "aliases": aliases or [],
    }


KNOWN_KEYS: list[dict[str, Any]] = [
    # Brightness & Display
    _k(225, "KEY_BRIGHTNESSUP", "Brightness Up", "Display", "Increase screen brightness", ["brightness", "screen", "dim up"]),
    _k(224, "KEY_BRIGHTNESSDOWN", "Brightness Down", "Display", "Decrease screen brightness", ["brightness", "screen", "dim down"]),
    _k(230, "KEY_KBDILLUMUP", "Keyboard Backlight Up", "Display", "Increase keyboard backlight", ["backlight", "kbd", "keyboard light"]),
    _k(229, "KEY_KBDILLUMDOWN", "Keyboard Backlight Down", "Display", "Decrease keyboard backlight", ["backlight", "kbd", "keyboard light"]),
    _k(228, "KEY_KBDILLUMTOGGLE", "Keyboard Backlight Toggle", "Display", "Toggle keyboard backlight", ["backlight", "kbd", "keyboard light"]),
    _k(175, "KEY_DISPLAYTOGGLE", "Display Toggle", "Display", "Toggle external display / video out", ["monitor", "screen", "video"]),

    # Audio & Media
    _k(115, "KEY_VOLUMEUP", "Volume Up", "Audio", "Increase audio volume", ["vol", "sound", "loud"]),
    _k(114, "KEY_VOLUMEDOWN", "Volume Down", "Audio", "Decrease audio volume", ["vol", "sound", "quiet"]),
    _k(113, "KEY_MUTE", "Mute Audio", "Audio", "Mute or unmute audio output", ["sound", "silence", "unmute"]),
    _k(248, "KEY_MICMUTE", "Mute Microphone", "Audio", "Mute or unmute microphone", ["mic", "microphone"]),
    _k(164, "KEY_PLAYPAUSE", "Play / Pause Media", "Media", "Toggle media playback", ["play", "pause", "music"]),
    _k(207, "KEY_PLAY", "Play Media", "Media", "Start media playback", ["music"]),
    _k(119, "KEY_PAUSE", "Pause Media", "Media", "Pause media playback", ["break", "music"]),
    _k(166, "KEY_STOPCD", "Stop Media", "Media", "Stop media playback", ["stop"]),
    _k(163, "KEY_NEXTSONG", "Next Track", "Media", "Skip to next track", ["next", "skip", "forward"]),
    _k(165, "KEY_PREVIOUSSONG", "Previous Track", "Media", "Return to previous track", ["prev", "previous", "back"]),
    _k(208, "KEY_FASTFORWARD", "Fast Forward", "Media", "Fast-forward media", ["ff", "seek"]),
    _k(168, "KEY_REWIND", "Rewind", "Media", "Rewind media", ["rew", "seek"]),
    _k(226, "KEY_MEDIA", "Media Player", "Media", "Open media player", ["music", "player"]),
    _k(161, "KEY_EJECTCD", "Eject CD", "Media", "Eject optical drive", ["eject"]),

    # Navigation & Common Controls
    _k(1, "KEY_ESC", "Escape", "Navigation", "Escape key", ["esc", "cancel"]),
    _k(28, "KEY_ENTER", "Enter / Return", "Navigation", "Main Enter / Return key", ["enter", "return", "cr", "newline"]),
    _k(15, "KEY_TAB", "Tab", "Navigation", "Horizontal tab key", ["indent"]),
    _k(14, "KEY_BACKSPACE", "Backspace", "Navigation", "Delete character before cursor", ["bksp", "erase"]),
    _k(57, "KEY_SPACE", "Space", "Navigation", "Spacebar", ["spacebar", "blank"]),
    _k(110, "KEY_INSERT", "Insert", "Navigation", "Insert mode toggle", ["ins"]),
    _k(111, "KEY_DELETE", "Delete", "Navigation", "Forward delete key", ["del", "remove"]),
    _k(102, "KEY_HOME", "Home", "Navigation", "Move to start of line or page", ["begin"]),
    _k(107, "KEY_END", "End", "Navigation", "Move to end of line or page", ["finish"]),
    _k(104, "KEY_PAGEUP", "Page Up", "Navigation", "Scroll one page up", ["pgup", "page up"]),
    _k(109, "KEY_PAGEDOWN", "Page Down", "Navigation", "Scroll one page down", ["pgdn", "pgdown", "page down"]),
    _k(103, "KEY_UP", "Up Arrow", "Navigation", "Move cursor up", ["arrow", "up arrow"]),
    _k(108, "KEY_DOWN", "Down Arrow", "Navigation", "Move cursor down", ["arrow", "down arrow"]),
    _k(105, "KEY_LEFT", "Left Arrow", "Navigation", "Move cursor left", ["arrow", "left arrow"]),
    _k(106, "KEY_RIGHT", "Right Arrow", "Navigation", "Move cursor right", ["arrow", "right arrow"]),

    # Modifiers & System
    _k(125, "KEY_LEFTMETA", "Super / Meta / Windows", "Modifier", "Left Super / Windows / Meta key", ["super", "win", "windows", "meta", "cmd", "command", "mod4"]),
    _k(126, "KEY_RIGHTMETA", "Right Meta", "Modifier", "Right Super / Windows / Meta key", ["super", "win", "windows", "meta", "right super"]),
    _k(29, "KEY_LEFTCTRL", "Left Control", "Modifier", "Left Control modifier", ["ctrl", "control", "lctrl"]),
    _k(97, "KEY_RIGHTCTRL", "Right Control", "Modifier", "Right Control modifier", ["ctrl", "control", "rctrl"]),
    _k(42, "KEY_LEFTSHIFT", "Left Shift", "Modifier", "Left Shift modifier", ["shift", "lshift"]),
    _k(54, "KEY_RIGHTSHIFT", "Right Shift", "Modifier", "Right Shift modifier", ["shift", "rshift"]),
    _k(56, "KEY_LEFTALT", "Left Alt", "Modifier", "Left Alt modifier", ["alt", "lalt", "option"]),
    _k(100, "KEY_RIGHTALT", "Right Alt", "Modifier", "Right Alt / AltGr modifier", ["alt", "ralt", "altgr", "option"]),
    _k(58, "KEY_CAPSLOCK", "Caps Lock", "Modifier", "Toggle uppercase lock", ["caps", "capslock"]),
    _k(69, "KEY_NUMLOCK", "Num Lock", "System", "Toggle numeric keypad lock", ["numlock", "num"]),
    _k(70, "KEY_SCROLLLOCK", "Scroll Lock", "System", "Toggle scroll lock", ["scrolllock", "scrlk"]),
    _k(210, "KEY_PRINT", "Print Screen", "System", "Capture screenshot / Print Screen", ["prtsc", "printscreen", "screenshot"]),
    _k(99, "KEY_SYSRQ", "SysRq / Print Screen", "System", "System Request / Print Screen", ["sysrq", "prtsc", "screenshot"]),
    _k(127, "KEY_COMPOSE", "Compose / Context Menu", "System", "Compose or context menu key", ["compose", "context"]),
    _k(139, "KEY_MENU", "Menu", "System", "Application context menu key", ["menu", "context"]),
    _k(116, "KEY_POWER", "Power Button", "System", "System power action", ["power", "shutdown"]),
    _k(142, "KEY_SLEEP", "Sleep / Suspend", "System", "Put system to sleep", ["sleep", "suspend"]),
    _k(143, "KEY_WAKEUP", "Wakeup", "System", "Wake system from sleep", ["wake"]),

    # Function Keys (F1-F24)
    _k(59, "KEY_F1", "F1", "Function", "Function key F1", ["fn1", "help"]),
    _k(60, "KEY_F2", "F2", "Function", "Function key F2", ["fn2"]),
    _k(61, "KEY_F3", "F3", "Function", "Function key F3", ["fn3"]),
    _k(62, "KEY_F4", "F4", "Function", "Function key F4", ["fn4"]),
    _k(63, "KEY_F5", "F5", "Function", "Function key F5", ["fn5"]),
    _k(64, "KEY_F6", "F6", "Function", "Function key F6", ["fn6"]),
    _k(65, "KEY_F7", "F7", "Function", "Function key F7", ["fn7"]),
    _k(66, "KEY_F8", "F8", "Function", "Function key F8", ["fn8"]),
    _k(67, "KEY_F9", "F9", "Function", "Function key F9", ["fn9"]),
    _k(68, "KEY_F10", "F10", "Function", "Function key F10", ["fn10"]),
    _k(87, "KEY_F11", "F11", "Function", "Function key F11", ["fn11"]),
    _k(88, "KEY_F12", "F12", "Function", "Function key F12", ["fn12"]),
    _k(183, "KEY_F13", "F13", "Function", "Function key F13", ["fn13"]),
    _k(184, "KEY_F14", "F14", "Function", "Function key F14", ["fn14"]),
    _k(185, "KEY_F15", "F15", "Function", "Function key F15", ["fn15"]),
    _k(186, "KEY_F16", "F16", "Function", "Function key F16", ["fn16"]),
    _k(187, "KEY_F17", "F17", "Function", "Function key F17", ["fn17"]),
    _k(188, "KEY_F18", "F18", "Function", "Function key F18", ["fn18"]),
    _k(189, "KEY_F19", "F19", "Function", "Function key F19", ["fn19"]),
    _k(190, "KEY_F20", "F20", "Function", "Function key F20", ["fn20"]),
    _k(191, "KEY_F21", "F21", "Function", "Function key F21", ["fn21"]),
    _k(192, "KEY_F22", "F22", "Function", "Function key F22", ["fn22"]),
    _k(193, "KEY_F23", "F23", "Function", "Function key F23", ["fn23"]),
    _k(194, "KEY_F24", "F24", "Function", "Function key F24", ["fn24"]),

    # Alphabet
    _k(30, "KEY_A", "A", "Alphabet", "Letter A"),
    _k(48, "KEY_B", "B", "Alphabet", "Letter B"),
    _k(46, "KEY_C", "C", "Alphabet", "Letter C"),
    _k(32, "KEY_D", "D", "Alphabet", "Letter D"),
    _k(18, "KEY_E", "E", "Alphabet", "Letter E"),
    _k(33, "KEY_F", "F", "Alphabet", "Letter F"),
    _k(34, "KEY_G", "G", "Alphabet", "Letter G"),
    _k(35, "KEY_H", "H", "Alphabet", "Letter H"),
    _k(23, "KEY_I", "I", "Alphabet", "Letter I"),
    _k(36, "KEY_J", "J", "Alphabet", "Letter J"),
    _k(37, "KEY_K", "K", "Alphabet", "Letter K"),
    _k(38, "KEY_L", "L", "Alphabet", "Letter L"),
    _k(50, "KEY_M", "M", "Alphabet", "Letter M"),
    _k(49, "KEY_N", "N", "Alphabet", "Letter N"),
    _k(24, "KEY_O", "O", "Alphabet", "Letter O"),
    _k(25, "KEY_P", "P", "Alphabet", "Letter P"),
    _k(16, "KEY_Q", "Q", "Alphabet", "Letter Q"),
    _k(19, "KEY_R", "R", "Alphabet", "Letter R"),
    _k(31, "KEY_S", "S", "Alphabet", "Letter S"),
    _k(20, "KEY_T", "T", "Alphabet", "Letter T"),
    _k(22, "KEY_U", "U", "Alphabet", "Letter U"),
    _k(47, "KEY_V", "V", "Alphabet", "Letter V"),
    _k(17, "KEY_W", "W", "Alphabet", "Letter W"),
    _k(45, "KEY_X", "X", "Alphabet", "Letter X"),
    _k(21, "KEY_Y", "Y", "Alphabet", "Letter Y"),
    _k(44, "KEY_Z", "Z", "Alphabet", "Letter Z"),

    # Numbers
    _k(11, "KEY_0", "0", "Number", "Digit 0"),
    _k(2, "KEY_1", "1", "Number", "Digit 1"),
    _k(3, "KEY_2", "2", "Number", "Digit 2"),
    _k(4, "KEY_3", "3", "Number", "Digit 3"),
    _k(5, "KEY_4", "4", "Number", "Digit 4"),
    _k(6, "KEY_5", "5", "Number", "Digit 5"),
    _k(7, "KEY_6", "6", "Number", "Digit 6"),
    _k(8, "KEY_7", "7", "Number", "Digit 7"),
    _k(9, "KEY_8", "8", "Number", "Digit 8"),
    _k(10, "KEY_9", "9", "Number", "Digit 9"),

    # Punctuation & Symbols
    _k(12, "KEY_MINUS", "Minus (-)", "Symbol", "Hyphen / Minus sign", ["-", "dash", "hyphen", "underscore"]),
    _k(13, "KEY_EQUAL", "Equal (=)", "Symbol", "Equals / Plus sign", ["=", "equals", "plus"]),
    _k(26, "KEY_LEFTBRACE", "Left Bracket ([)", "Symbol", "Left square / curly bracket", ["[", "{", "lbracket", "brace"]),
    _k(27, "KEY_RIGHTBRACE", "Right Bracket (])", "Symbol", "Right square / curly bracket", ["]", "}", "rbracket", "brace"]),
    _k(39, "KEY_SEMICOLON", "Semicolon (;)", "Symbol", "Semicolon / Colon", [";", ":", "colon"]),
    _k(40, "KEY_APOSTROPHE", "Apostrophe (')", "Symbol", "Single / Double quote", ["'", "\"", "quote"]),
    _k(41, "KEY_GRAVE", "Grave / Backtick (`)", "Symbol", "Grave accent / Tilde", ["`", "~", "tilde", "backtick"]),
    _k(43, "KEY_BACKSLASH", "Backslash (\\)", "Symbol", "Backslash / Pipe", ["\\", "|", "pipe"]),
    _k(51, "KEY_COMMA", "Comma (,)", "Symbol", "Comma / Less than", [",", "<"]),
    _k(52, "KEY_DOT", "Period (.)", "Symbol", "Period / Dot / Greater than", [".", ">", "period"]),
    _k(53, "KEY_SLASH", "Forward Slash (/)", "Symbol", "Forward slash / Question mark", ["/", "?", "question"]),

    # Numeric Keypad
    _k(82, "KEY_KP0", "Keypad 0", "Keypad", "Numeric keypad 0", ["numpad", "num 0", "kp0"]),
    _k(79, "KEY_KP1", "Keypad 1", "Keypad", "Numeric keypad 1", ["numpad", "num 1", "kp1"]),
    _k(80, "KEY_KP2", "Keypad 2", "Keypad", "Numeric keypad 2", ["numpad", "num 2", "kp2"]),
    _k(81, "KEY_KP3", "Keypad 3", "Keypad", "Numeric keypad 3", ["numpad", "num 3", "kp3"]),
    _k(75, "KEY_KP4", "Keypad 4", "Keypad", "Numeric keypad 4", ["numpad", "num 4", "kp4"]),
    _k(76, "KEY_KP5", "Keypad 5", "Keypad", "Numeric keypad 5", ["numpad", "num 5", "kp5"]),
    _k(77, "KEY_KP6", "Keypad 6", "Keypad", "Numeric keypad 6", ["numpad", "num 6", "kp6"]),
    _k(71, "KEY_KP7", "Keypad 7", "Keypad", "Numeric keypad 7", ["numpad", "num 7", "kp7"]),
    _k(72, "KEY_KP8", "Keypad 8", "Keypad", "Numeric keypad 8", ["numpad", "num 8", "kp8"]),
    _k(73, "KEY_KP9", "Keypad 9", "Keypad", "Numeric keypad 9", ["numpad", "num 9", "kp9"]),
    _k(83, "KEY_KPDOT", "Keypad Decimal (.)", "Keypad", "Numeric keypad decimal point", ["numpad", "num .", "kpdot"]),
    _k(96, "KEY_KPENTER", "Keypad Enter", "Keypad", "Numeric keypad Enter", ["numpad", "num enter", "kp_enter", "kpenter"]),
    _k(78, "KEY_KPPLUS", "Keypad Plus (+)", "Keypad", "Numeric keypad plus", ["numpad", "num +", "kpplus"]),
    _k(74, "KEY_KPMINUS", "Keypad Minus (-)", "Keypad", "Numeric keypad minus", ["numpad", "num -", "kpminus"]),
    _k(55, "KEY_KPASTERISK", "Keypad Multiply (*)", "Keypad", "Numeric keypad multiply", ["numpad", "num *", "kpasterisk"]),
    _k(98, "KEY_KPSLASH", "Keypad Divide (/)", "Keypad", "Numeric keypad divide", ["numpad", "num /", "kpslash"]),
    _k(117, "KEY_KPEQUAL", "Keypad Equal (=)", "Keypad", "Numeric keypad equal", ["numpad", "num =", "kpequal"]),

    # Browser & Application Shortcuts
    _k(140, "KEY_CALC", "Calculator", "Apps", "Launch calculator", ["calc"]),
    _k(150, "KEY_WWW", "Web Browser", "Apps", "Launch web browser", ["browser", "internet"]),
    _k(155, "KEY_MAIL", "Mail", "Apps", "Launch email client", ["email"]),
    _k(158, "KEY_BACK", "Browser Back", "Apps", "Navigate back", ["back"]),
    _k(159, "KEY_FORWARD", "Browser Forward", "Apps", "Navigate forward", ["forward"]),
    _k(172, "KEY_HOMEPAGE", "Browser Home", "Apps", "Open browser homepage", ["home"]),
    _k(173, "KEY_REFRESH", "Browser Refresh", "Apps", "Reload current page", ["reload", "refresh"]),
    _k(217, "KEY_SEARCH", "Search", "Apps", "Open system or browser search", ["find"]),
]

_NAME_TO_CODE: dict[str, int] = {k["name"]: k["code"] for k in KNOWN_KEYS}
_CODE_TO_NAME: dict[int, str] = {k["code"]: k["name"] for k in KNOWN_KEYS}
_FRIENDLY_NAMES: dict[str, str] = {k["name"]: k["friendly"] for k in KNOWN_KEYS}

# Canonical modifier ordering (Linux / KDE desktop standard)
MODIFIER_ORDER = [
    "KEY_LEFTCTRL",
    "KEY_RIGHTCTRL",
    "KEY_LEFTALT",
    "KEY_RIGHTALT",
    "KEY_LEFTSHIFT",
    "KEY_RIGHTSHIFT",
    "KEY_LEFTMETA",
    "KEY_RIGHTMETA",
]

MODIFIER_DISPLAY = {
    "KEY_LEFTCTRL": "Ctrl",
    "KEY_RIGHTCTRL": "Ctrl",
    "KEY_LEFTALT": "Alt",
    "KEY_RIGHTALT": "Alt",
    "KEY_LEFTSHIFT": "Shift",
    "KEY_RIGHTSHIFT": "Shift",
    "KEY_LEFTMETA": "Super",
    "KEY_RIGHTMETA": "Super",
}


def get_key_code(name: str) -> int | None:
    upper = name.strip().upper()
    if not upper.startswith("KEY_"):
        upper = f"KEY_{upper}"
    return _NAME_TO_CODE.get(upper)


def get_key_name(code: int) -> str | None:
    return _CODE_TO_NAME.get(code)


def format_key_name(key_name: str) -> str:
    """Returns human-friendly label for a Linux key identifier."""
    if key_name in MODIFIER_DISPLAY:
        return MODIFIER_DISPLAY[key_name]
    if key_name in _FRIENDLY_NAMES:
        return _FRIENDLY_NAMES[key_name]
    if key_name.startswith("KEY_"):
        suffix = key_name[4:]
        if len(suffix) == 1:
            return suffix
        return suffix.capitalize()
    return key_name


def normalize_shortcut_keys(keys: list[str]) -> list[str]:
    """Sorts modifiers into canonical order (Ctrl -> Alt -> Shift -> Super) followed by primary keys."""
    modifiers: list[str] = []
    primary: list[str] = []

    seen = set()
    for k in keys:
        canonical = k.strip().upper()
        if not canonical.startswith("KEY_"):
            canonical = f"KEY_{canonical}"
        if canonical in seen:
            continue
        seen.add(canonical)
        if canonical in MODIFIER_ORDER:
            modifiers.append(canonical)
        else:
            primary.append(canonical)

    # Sort modifiers by canonical index
    modifiers.sort(key=lambda m: MODIFIER_ORDER.index(m) if m in MODIFIER_ORDER else 99)
    return modifiers + primary


def format_shortcut(keys: list[str]) -> str:
    """Formats a list of Linux key identifiers into a readable combination string (e.g. 'Ctrl + Shift + M')."""
    if not keys:
        return "None"
    normalized = normalize_shortcut_keys(keys)
    labels = [format_key_name(k) for k in normalized]
    return " + ".join(labels)


# Common Qt.Key (integer values) to evdev KEY_* mappings
QT_KEY_MAP: dict[int, str] = {
    # Qt.Key_Escape .. Qt.Key_Backtab
    0x01000000: "KEY_ESC",
    0x01000001: "KEY_TAB",
    0x01000002: "KEY_TAB",
    0x01000003: "KEY_BACKSPACE",
    0x01000004: "KEY_ENTER",
    0x01000005: "KEY_ENTER",
    0x01000006: "KEY_INSERT",
    0x01000007: "KEY_DELETE",
    0x01000008: "KEY_PAUSE",
    0x01000009: "KEY_PRINT",
    0x01000010: "KEY_HOME",
    0x01000011: "KEY_END",
    0x01000012: "KEY_LEFT",
    0x01000013: "KEY_UP",
    0x01000014: "KEY_RIGHT",
    0x01000015: "KEY_DOWN",
    0x01000016: "KEY_PAGEUP",
    0x01000017: "KEY_PAGEDOWN",
    0x01000020: "KEY_LEFTSHIFT",
    0x01000021: "KEY_LEFTCTRL",
    0x01000022: "KEY_LEFTMETA",
    0x01000023: "KEY_LEFTALT",
    0x01000024: "KEY_CAPSLOCK",
    0x01000025: "KEY_NUMLOCK",
    0x01000026: "KEY_SCROLLLOCK",
    # Function Keys F1-F12
    0x01000030: "KEY_F1",
    0x01000031: "KEY_F2",
    0x01000032: "KEY_F3",
    0x01000033: "KEY_F4",
    0x01000034: "KEY_F5",
    0x01000035: "KEY_F6",
    0x01000036: "KEY_F7",
    0x01000037: "KEY_F8",
    0x01000038: "KEY_F9",
    0x01000039: "KEY_F10",
    0x0100003A: "KEY_F11",
    0x0100003B: "KEY_F12",
    # Space and Symbols
    0x20: "KEY_SPACE",
    0x2D: "KEY_MINUS",
    0x3D: "KEY_EQUAL",
    0x5B: "KEY_LEFTBRACE",
    0x5D: "KEY_RIGHTBRACE",
    0x3B: "KEY_SEMICOLON",
    0x27: "KEY_APOSTROPHE",
    0x60: "KEY_GRAVE",
    0x5C: "KEY_BACKSLASH",
    0x2C: "KEY_COMMA",
    0x2E: "KEY_DOT",
    0x2F: "KEY_SLASH",
}

# Add ASCII alphabet (A-Z: 0x41..0x5A)
for _ord in range(ord("A"), ord("Z") + 1):
    QT_KEY_MAP[_ord] = f"KEY_{chr(_ord)}"

# Add ASCII numbers (0-9: 0x30..0x39)
for _ord in range(ord("0"), ord("9") + 1):
    QT_KEY_MAP[_ord] = f"KEY_{chr(_ord)}"


def parse_qt_key_event(qt_key: int, qt_modifiers: int) -> tuple[list[str], str]:
    """Converts a Qt key and modifier bitmask into canonical Linux key names and display string."""
    modifiers: list[str] = []
    # Qt.KeyboardModifier bitmasks:
    # ShiftModifier   = 0x02000000
    # ControlModifier = 0x04000000
    # AltModifier     = 0x08000000
    # MetaModifier    = 0x10000000
    if qt_modifiers & 0x04000000:
        modifiers.append("KEY_LEFTCTRL")
    if qt_modifiers & 0x08000000:
        modifiers.append("KEY_LEFTALT")
    if qt_modifiers & 0x02000000:
        modifiers.append("KEY_LEFTSHIFT")
    if qt_modifiers & 0x10000000:
        modifiers.append("KEY_LEFTMETA")

    # Resolve primary key
    primary_key = QT_KEY_MAP.get(qt_key)
    if primary_key is None and 0 < qt_key < 256:
        ch = chr(qt_key).upper()
        if "A" <= ch <= "Z" or "0" <= ch <= "9":
            primary_key = f"KEY_{ch}"

    # If the pressed key was itself a modifier, ensure it is recorded
    if qt_key == 0x01000021 and "KEY_LEFTCTRL" not in modifiers:
        modifiers.append("KEY_LEFTCTRL")
        primary_key = None
    elif qt_key == 0x01000023 and "KEY_LEFTALT" not in modifiers:
        modifiers.append("KEY_LEFTALT")
        primary_key = None
    elif qt_key == 0x01000020 and "KEY_LEFTSHIFT" not in modifiers:
        modifiers.append("KEY_LEFTSHIFT")
        primary_key = None
    elif qt_key == 0x01000022 and "KEY_LEFTMETA" not in modifiers:
        modifiers.append("KEY_LEFTMETA")
        primary_key = None

    all_keys = list(modifiers)
    if primary_key and primary_key not in all_keys:
        all_keys.append(primary_key)

    normalized = normalize_shortcut_keys(all_keys)
    display = format_shortcut(normalized)
    return normalized, display


def _matches_query(entry: dict[str, Any], q: str, q_compact: str) -> bool:
    """Return True if a key entry matches a lowercased query string."""
    if (
        q in entry["name"].lower()
        or q in entry["friendly"].lower()
        or q in entry["category"].lower()
        or q in entry.get("description", "").lower()
        or q == str(entry["code"])
    ):
        return True
    if q_compact and q_compact in entry["name"].lower().replace("_", ""):
        return True
    for alias in entry.get("aliases", []):
        if q in alias.lower():
            return True
    return False


def search_keys(query: str) -> list[dict[str, Any]]:
    """Filter KNOWN_KEYS by name, friendly label, category, description, aliases, or evdev code."""
    q = query.strip().lower()
    if not q:
        return list(KNOWN_KEYS)
    q_compact = q.replace(" ", "").replace("_", "").replace("-", "")
    return [k for k in KNOWN_KEYS if _matches_query(k, q, q_compact)]

