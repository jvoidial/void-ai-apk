"""System tray integration with a safe no-tray fallback."""

import sys
import threading

from .paths import asset_path


class Tray:
    def __init__(self, on_show, on_new, on_bot, on_settings, on_quit, on_grok=None):
        self.on_show = on_show
        self.on_new = on_new
        self.on_bot = on_bot
        self.on_grok = on_grok
        self.on_settings = on_settings
        self.on_quit = on_quit
        self.icon = None
        self.thread = None
        self.error = ""

    def _image(self):
        from PIL import Image, ImageDraw
        path = asset_path("voidai-logo.png")
        if path.is_file():
            image = Image.open(path).convert("RGBA")
            image.thumbnail((64, 64), Image.Resampling.LANCZOS)
            canvas = Image.new("RGBA", (64, 64), (4, 8, 12, 255))
            canvas.paste(image, ((64 - image.width) // 2, (64 - image.height) // 2), image)
            return canvas
        image = Image.new("RGBA", (64, 64), (4, 8, 12, 255))
        draw = ImageDraw.Draw(image)
        draw.ellipse((6, 6, 58, 58), outline=(86, 224, 192, 255), width=3)
        draw.line((18, 20, 32, 46, 46, 20), fill=(86, 224, 192, 255), width=4)
        return image

    def start(self):
        try:
            import pystray
            items = [
                pystray.MenuItem("Summon VOIDAI", lambda: self.on_show(), default=True),
                pystray.MenuItem("New chat", lambda: self.on_new()),
                pystray.MenuItem("VOIDAI Bot", lambda: self.on_bot()),
            ]
            if self.on_grok is not None:
                items.append(pystray.MenuItem("Grok Bot", lambda: self.on_grok()))
            items.extend([
                pystray.MenuItem("Settings", lambda: self.on_settings()),
                pystray.Menu.SEPARATOR,
                pystray.MenuItem("Quit", lambda: self.on_quit()),
            ])
            self.icon = pystray.Icon("voidai", self._image(), "VOIDAI", pystray.Menu(*items))
            if sys.platform == "darwin":
                # pystray's macOS backend shares Tk's NSApplication run loop.
                self.icon.run_detached()
            else:
                self.thread = threading.Thread(target=self.icon.run, name="voidai-tray", daemon=True)
                self.thread.start()
            return True
        except Exception as exc:
            self.error = str(exc)
            return False

    def stop(self):
        if self.icon is not None:
            try:
                self.icon.stop()
            finally:
                self.icon = None
