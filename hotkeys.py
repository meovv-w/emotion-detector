"""
Global Hotkey Manager using pynput.
Debounced to prevent double-trigger.
"""

import time
import threading
from pynput import keyboard


class HotkeyManager:
    def __init__(self):
        self._listener = None
        self._on_toggle = None
        self._on_quit = None
        self._pressed = set()
        self._last_toggle = 0  # debounce

    def register(self, on_toggle=None, on_quit=None):
        self._on_toggle = on_toggle
        self._on_quit = on_quit
        self._listener = keyboard.Listener(
            on_press=self._on_press,
            on_release=self._on_release,
        )
        self._listener.daemon = True
        self._listener.start()
        print("[Hotkeys] Ctrl+Shift+Space (select), Ctrl+Shift+Q (quit)")

    def _normalize_key(self, key):
        """Normalize key to a comparable value."""
        if hasattr(key, 'char') and key.char:
            return key.char
        return key

    def _check_combo(self):
        """Check if Ctrl+Shift+Space is pressed."""
        ctrl = (keyboard.Key.ctrl_l in self._pressed or
                keyboard.Key.ctrl_r in self._pressed)
        shift = (keyboard.Key.shift in self._pressed or
                 keyboard.Key.shift_r in self._pressed)
        space = keyboard.Key.space in self._pressed
        return ctrl and shift and space

    def _check_quit(self):
        """Check if Ctrl+Shift+Q is pressed."""
        ctrl = (keyboard.Key.ctrl_l in self._pressed or
                keyboard.Key.ctrl_r in self._pressed)
        shift = (keyboard.Key.shift in self._pressed or
                 keyboard.Key.shift_r in self._pressed)
        q = 'q' in self._pressed
        return ctrl and shift and q

    def _on_press(self, key):
        k = self._normalize_key(key)
        self._pressed.add(k)

        # Debounce: at least 0.5s between toggles
        now = time.time()
        if self._check_combo() and (now - self._last_toggle) > 0.5:
            self._last_toggle = now
            if self._on_toggle:
                # Use timer to avoid blocking the listener
                threading.Timer(0.05, self._on_toggle).start()

        if self._check_quit() and self._on_quit:
            threading.Timer(0.05, self._on_quit).start()

    def _on_release(self, key):
        k = self._normalize_key(key)
        self._pressed.discard(k)

    def stop(self):
        if self._listener:
            self._listener.stop()
