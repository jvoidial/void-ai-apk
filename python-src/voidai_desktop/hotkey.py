"""Optional global hotkey support.

Wayland and minimal X11 sessions may reject global listeners. The tray and
window remain usable when this returns False.
"""

import re
import sys


DEFAULT_HOTKEY = "Cmd+Shift+Space" if sys.platform == "darwin" else "Ctrl+Shift+Space"


def normalize_hotkey(value):
    text = (value or DEFAULT_HOTKEY).strip()
    if "<" in text:
        return text.lower()
    text = re.sub(r"\bCtrl\b", "<ctrl>", text, flags=re.I)
    text = re.sub(r"\bControl\b", "<ctrl>", text, flags=re.I)
    text = re.sub(r"\bShift\b", "<shift>", text, flags=re.I)
    text = re.sub(r"\bAlt\b", "<alt>", text, flags=re.I)
    text = re.sub(r"\b(?:Cmd|Command|Super|Meta)\b", "<cmd>", text, flags=re.I)
    text = re.sub(r"\bSpace\b", "<space>", text, flags=re.I)
    return text.lower()


class Hotkey:
    def __init__(self, callback, combo=DEFAULT_HOTKEY):
        self.callback = callback
        self.combo = normalize_hotkey(combo)
        self.listener = None
        self.error = ""

    def start(self):
        try:
            from pynput import keyboard
            self.listener = keyboard.GlobalHotKeys({self.combo: self.callback})
            self.listener.start()
            return True
        except Exception as exc:
            self.error = str(exc)
            return False

    def stop(self):
        if self.listener is not None:
            try:
                self.listener.stop()
            finally:
                self.listener = None
