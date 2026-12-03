"""VOIDAI Desktop: a small Windows/Linux tray client.

The app reuses the existing Worker/SDK transport and PHB modes. It does not
embed provider keys; credentials live in the same 0600 config as the CLI.
"""

import argparse
import importlib.util
import json
import queue
import sys
import threading

try:
    import tkinter as tk
    from tkinter import messagebox, ttk
except Exception as exc:  # Tk is a system package on Linux.
    tk = None
    ttk = None
    messagebox = None
    TK_ERROR = str(exc)
else:
    TK_ERROR = ""

from voidai import VoidAIClient, __version__ as SDK_VERSION, config, phb
from voidai.bot import BOT_MODES, VoidBot

from . import __version__
from .hotkey import DEFAULT_HOTKEY, Hotkey
from .paths import asset_path
from .settings import connection, load as load_settings, save as save_settings
from .settings import save_connection, status as connection_status
from .tray import Tray


BG = "#060a0e"
PANEL = "#0b1319"
PANEL_2 = "#101b23"
TEXT = "#dce9f0"
MUTED = "#7f96a3"
ACCENT = "#56e0c0"
ACCENT_2 = "#ff5c9a"
ERROR = "#ff7a85"
FONT_FAMILY = "Helvetica Neue" if sys.platform == "darwin" else "Segoe UI"
FONT = (FONT_FAMILY, 10)
FONT_BOLD = (FONT_FAMILY, 10, "bold")
FONT_TITLE = (FONT_FAMILY, 15, "bold")


def _can_import(name):
    return importlib.util.find_spec(name) is not None


def diagnostics():
    return {
        "name": "voidai-desktop",
        "version": __version__,
        "sdk_version": SDK_VERSION,
        "tkinter": tk is not None,
        "tray": _can_import("pystray") and _can_import("PIL"),
        "hotkey": _can_import("pynput"),
        "connection": connection_status(),
        "grok": bool(connection_status().get("grok_key_set")),
        "config": str(config.config_path()),
    }


class SettingsDialog:
    def __init__(self, app):
        self.app = app
        self.top = tk.Toplevel(app.root)
        self.top.title("VOIDAI Settings")
        self.top.configure(bg=BG)
        self.top.geometry("540x760")
        self.top.transient(app.root)
        self.top.grab_set()
        self.top.protocol("WM_DELETE_WINDOW", self.close)
        self._build()

    def _field(self, parent, row, label, value="", secret=False):
        tk.Label(parent, text=label, bg=BG, fg=MUTED, anchor="w", font=FONT).grid(
            row=row, column=0, sticky="w", padx=12, pady=(8, 2)
        )
        entry = tk.Entry(
            parent, bg=PANEL_2, fg=TEXT, insertbackground=ACCENT, relief="flat",
            show="*" if secret else "", font=FONT, insertwidth=2, cursor="xterm",
        )
        entry.insert(0, value or "")
        entry.grid(row=row + 1, column=0, sticky="ew", padx=12, ipady=5)
        return entry

    def _build(self):
        body = tk.Frame(self.top, bg=BG)
        body.pack(fill="both", expand=True)
        body.columnconfigure(0, weight=1)
        conn = connection()
        saved = connection_status()

        tk.Label(body, text="CONNECTION", bg=BG, fg=ACCENT, anchor="w", font=FONT_BOLD).grid(
            row=0, column=0, sticky="w", padx=12, pady=(14, 0)
        )
        self.worker = self._field(body, 1, "Worker URL", conn["worker_url"] or "")
        self.gate = self._field(body, 3, "Worker gate key (%s)" % ("saved" if saved["gate_key_set"] else "not set"), secret=True)
        self.supabase = self._field(
            body, 5,
            "Supabase access token (%s)" % ("saved" if saved["supabase_token_set"] else "not set"),
            secret=True,
        )
        self.model = self._field(body, 7, "Model override", conn["model"] or "")

        tk.Label(body, text="GROK BOT (OPTIONAL)", bg=BG, fg=ACCENT, anchor="w", font=FONT_BOLD).grid(
            row=9, column=0, sticky="w", padx=12, pady=(18, 0)
        )
        self.grok_key = self._field(
            body, 10,
            "xAI API key (%s)" % ("saved" if saved["grok_key_set"] else "not set"),
            secret=True,
        )
        self.grok_model = self._field(body, 12, "Grok model", conn["grok_model"] or "grok-4")

        tk.Label(body, text="DESKTOP", bg=BG, fg=ACCENT, anchor="w", font=FONT_BOLD).grid(
            row=14, column=0, sticky="w", padx=12, pady=(18, 0)
        )
        self.hotkey = self._field(body, 15, "Global hotkey", self.app.settings["hotkey"])
        tk.Label(
            body, text="Use %s or pynput syntax such as <ctrl>+<alt>+v" % DEFAULT_HOTKEY,
            bg=BG, fg=MUTED, anchor="w", font=(FONT_FAMILY, 8),
        ).grid(row=17, column=0, sticky="w", padx=12)

        self.bot_mode = tk.StringVar(value=self.app.settings.get("bot_mode", "research"))
        tk.Label(body, text="Bot mode", bg=BG, fg=MUTED, anchor="w", font=FONT).grid(
            row=18, column=0, sticky="w", padx=12, pady=(10, 2)
        )
        ttk.Combobox(
            body, textvariable=self.bot_mode, values=list(BOT_MODES), state="readonly",
        ).grid(row=19, column=0, sticky="ew", padx=12)

        self.always = tk.BooleanVar(value=bool(self.app.settings.get("always_on_top", True)))
        tk.Checkbutton(
            body, text="Keep window above other apps", variable=self.always,
            bg=BG, fg=TEXT, selectcolor=PANEL_2, activebackground=BG,
            activeforeground=TEXT, font=FONT, cursor="hand2",
        ).grid(row=20, column=0, sticky="w", padx=8, pady=(8, 0))

        actions = tk.Frame(body, bg=BG)
        actions.grid(row=21, column=0, sticky="ew", padx=12, pady=16)
        tk.Button(
            actions, text="SAVE", command=self.save, bg=ACCENT, fg="#04110d",
            activebackground="#7af0d4", activeforeground="#04110d", relief="flat",
            font=FONT_BOLD, padx=18, pady=7, cursor="hand2",
        ).pack(side="right")
        tk.Button(
            actions, text="CANCEL", command=self.close, bg=PANEL_2, fg=TEXT,
            activebackground=PANEL, activeforeground=TEXT, relief="flat",
            font=FONT, padx=14, pady=7, cursor="hand2",
        ).pack(side="right", padx=8)
        tk.Button(
            actions, text="CLEAR CREDENTIALS", command=self.clear, bg=PANEL, fg=ERROR,
            activebackground=PANEL_2, activeforeground=ERROR, relief="flat",
            font=(FONT_FAMILY, 8), padx=8, pady=7, cursor="hand2",
        ).pack(side="left")

    def save(self):
        worker = self.worker.get().strip() or None
        gate = self.gate.get().strip() or None
        supabase = self.supabase.get().strip() or None
        model = self.model.get().strip() or None
        grok = self.grok_key.get().strip() or None
        grok_model = self.grok_model.get().strip() or None
        hotkey = self.hotkey.get().strip() or DEFAULT_HOTKEY
        save_connection(
            worker_url=worker, gate_key=gate, supabase_token=supabase, model=model,
            grok_key=grok, grok_model=grok_model,
        )
        save_settings({
            "hotkey": hotkey,
            "bot_mode": self.bot_mode.get(),
            "always_on_top": bool(self.always.get()),
        })
        self.app.apply_settings()
        self.close()

    def clear(self):
        if not messagebox.askyesno("VOIDAI", "Remove the saved Worker URL and credentials?"):
            return
        save_connection(worker_url="", gate_key="", supabase_token="", model="",
                        grok_key="", grok_model="")
        self.app.apply_settings()
        self.close()

    def close(self):
        try:
            self.top.grab_release()
        finally:
            self.top.destroy()


class DesktopApp:
    def __init__(self, start_visible=False, use_tray=True):
        if tk is None:
            raise RuntimeError("Tkinter is not available: %s" % TK_ERROR)
        self.start_visible = start_visible
        self.use_tray = use_tray
        self.settings = load_settings()
        self.mode = self.settings.get("mode", "fast")
        if self.mode not in phb.MODES:
            self.mode = "fast"
        self.bot_provider = "off"
        self.grok_bot = None
        self.busy = False
        self.queue = queue.Queue()
        self.tray = None
        self.hotkey = None
        self._shutdown = False
        self.root = tk.Tk()
        self.root.withdraw()
        self.root.title("VOIDAI")
        self.root.configure(bg=BG)
        self.root.minsize(420, 520)
        self.root.protocol("WM_DELETE_WINDOW", self.hide)
        self._set_icon()
        self._build()
        self._reload_bot()
        self.root.after(80, self._poll)

    def _set_icon(self):
        path = asset_path("voidai-logo.png")
        if path.is_file():
            try:
                self._icon = tk.PhotoImage(file=str(path))
                self.root.iconphoto(True, self._icon)
            except Exception:
                self._icon = None

    def _build(self):
        style = ttk.Style(self.root)
        try:
            style.theme_use("clam")
        except Exception:
            pass
        style.configure(
            "Void.TCombobox", fieldbackground=PANEL_2, background=PANEL_2,
            foreground=TEXT, arrowcolor=ACCENT, bordercolor=PANEL,
        )

        header = tk.Frame(self.root, bg=BG)
        header.pack(fill="x", padx=14, pady=(12, 0))
        tk.Label(header, text="VOIDAI", bg=BG, fg=TEXT, font=FONT_TITLE).pack(side="left")
        tk.Label(header, text="// DESKTOP", bg=BG, fg=ACCENT, font=(FONT_FAMILY, 8, "bold")).pack(
            side="left", padx=8, pady=(5, 0)
        )
        tk.Button(
            header, text="×", command=self.hide, bg=BG, fg=MUTED,
            activebackground=BG, activeforeground=TEXT, relief="flat",
            font=(FONT_FAMILY, 14), cursor="hand2",
        ).pack(side="right")
        tk.Button(
            header, text="⚙", command=self.open_settings, bg=BG, fg=MUTED,
            activebackground=BG, activeforeground=ACCENT, relief="flat",
            font=(FONT_FAMILY, 13), cursor="hand2",
        ).pack(side="right", padx=4)

        bar = tk.Frame(self.root, bg=BG)
        bar.pack(fill="x", padx=14, pady=(8, 6))
        self.mode_var = tk.StringVar(value=self.mode)
        self.mode_box = ttk.Combobox(
            bar, textvariable=self.mode_var, values=list(phb.MODES),
            state="readonly", width=12, style="Void.TCombobox",
        )
        self.mode_box.pack(side="left")
        self.bot_button = tk.Button(
            bar, text="BOT", command=self.toggle_bot, bg=PANEL_2, fg=MUTED,
            activebackground=PANEL, activeforeground=ACCENT, relief="flat",
            font=(FONT_FAMILY, 8, "bold"), padx=10, pady=4, cursor="hand2",
        )
        self.bot_button.pack(side="left", padx=(8, 4))
        self.grok_button = tk.Button(
            bar, text="GROK", command=self.toggle_grok, bg=PANEL_2, fg=MUTED,
            activebackground=PANEL, activeforeground=ACCENT, relief="flat",
            font=(FONT_FAMILY, 8, "bold"), padx=10, pady=4, cursor="hand2",
        )
        self.grok_button.pack(side="left", padx=(0, 8))
        self.status = tk.Label(bar, text="ready", bg=BG, fg=MUTED, font=(FONT_FAMILY, 8))
        self.status.pack(side="right")

        wrap = tk.Frame(self.root, bg=PANEL)
        wrap.pack(fill="both", expand=True, padx=14, pady=(0, 8))
        scroll = tk.Scrollbar(wrap, bg=PANEL, troughcolor=PANEL, activebackground=ACCENT)
        scroll.pack(side="right", fill="y")
        self.transcript = tk.Text(
            wrap, bg=PANEL, fg=TEXT, insertbackground=ACCENT, relief="flat",
            wrap="word", font=FONT, padx=12, pady=10, yscrollcommand=scroll.set,
            cursor="arrow",
        )
        self.transcript.pack(side="left", fill="both", expand=True)
        scroll.config(command=self.transcript.yview)
        self.transcript.tag_configure("user", foreground=ACCENT, font=FONT_BOLD)
        self.transcript.tag_configure("assistant", foreground=TEXT)
        self.transcript.tag_configure("muted", foreground=MUTED, font=(FONT_FAMILY, 9))
        self.transcript.tag_configure("error", foreground=ERROR)
        self.transcript.tag_configure("source", foreground=MUTED, font=(FONT_FAMILY, 8))
        self.transcript.configure(state="disabled")

        composer = tk.Frame(self.root, bg=BG)
        composer.pack(fill="x", padx=14, pady=(0, 12))
        self.input = tk.Text(
            composer, height=3, bg=PANEL_2, fg=TEXT, insertbackground=ACCENT,
            relief="flat", wrap="word", font=FONT, padx=8, pady=6,
            insertwidth=2, cursor="xterm",
        )
        self.input.pack(side="left", fill="both", expand=True)
        self.input.bind("<Return>", self._on_return)
        self.input.bind("<Shift-Return>", lambda _event: None)
        self.send_button = tk.Button(
            composer, text="SEND", command=self.send, bg=ACCENT, fg="#04110d",
            activebackground="#7af0d4", activeforeground="#04110d", relief="flat",
            font=FONT_BOLD, padx=14, pady=8, cursor="hand2",
        )
        self.send_button.pack(side="right", padx=(8, 0))
        self.root.bind("<Escape>", lambda _event: self.hide())
        self.root.bind("<Control-Shift-space>", lambda _event: self.show())
        if sys.platform == "darwin":
            self.root.bind("<Command-Shift-space>", lambda _event: self.show())
        self._append("system", "VOIDAI DESKTOP // %s to summon" % DEFAULT_HOTKEY, "muted")
        if not connection()["worker_url"]:
            self._append("system", "No Worker URL yet. Open Settings to connect.", "muted")

    def _reload_bot(self):
        try:
            client = VoidAIClient.from_config()
        except Exception as exc:
            client = None
            self._append("system", "Client error: " + config.redact(str(exc)), "error")
        bot_mode = self.settings.get("bot_mode", "research")
        if bot_mode not in BOT_MODES:
            bot_mode = "research"
        self.bot = VoidBot(client, mode=bot_mode)
        self.grok_bot = None
        grok_key = config.grok_key()
        if grok_key:
            try:
                grok_client = VoidAIClient(
                    base_url=config.grok_base_url(),
                    api_key=grok_key,
                    model=config.grok_model(),
                    protocol="openai",
                )
                self.grok_bot = VoidBot(grok_client, mode="research")
            except Exception as exc:
                self._append("system", "Grok error: " + config.redact(str(exc)), "error")

    def _on_return(self, event):
        if event.state & 0x0001:
            return None
        self.send()
        return "break"

    def _append(self, who, text, tag, label="VOIDAI"):
        self.transcript.configure(state="normal")
        if who == "user":
            self.transcript.insert("end", "\nYOU\n", "user")
        elif who == "assistant":
            self.transcript.insert("end", "\n%s\n" % label, "user")
        self.transcript.insert("end", str(text) + "\n", tag)
        self.transcript.see("end")
        self.transcript.configure(state="disabled")

    def _append_sources(self, sources):
        for source in sources or []:
            if not isinstance(source, dict):
                continue
            title = source.get("title") or source.get("url") or ""
            url = source.get("url") or ""
            line = title if not url or url == title else "%s — %s" % (title, url)
            if line:
                self._append("source", "  " + line, "source")

    def send(self):
        if self.busy:
            return
        text = self.input.get("1.0", "end").strip()
        if not text:
            return
        self.input.delete("1.0", "end")
        self._append("user", text, "user")
        if self.bot_provider == "grok":
            if self.grok_bot is None:
                self._append("system", "Grok is not configured. Add an xAI API key in Settings.", "error")
                self.open_settings()
                return
            bot, mode, label = self.grok_bot, "research", "GROK"
        else:
            bot = self.bot
            mode = self.settings.get("bot_mode", "research") if self.bot_provider == "voidai" else self.mode_var.get()
            label = "VOIDAI"
        self._set_busy(True)
        threading.Thread(target=self._ask, args=(text, mode, bot, label), name="voidai-request", daemon=True).start()

    def _ask(self, text, mode, bot, label):
        try:
            result = bot.ask(text, mode=mode)
            self.queue.put(("reply", result, label))
        except Exception as exc:
            self.queue.put(("error", config.redact(str(exc))))

    def _poll(self):
        while True:
            try:
                item = self.queue.get_nowait()
            except queue.Empty:
                break
            kind = item[0]
            payload = item[1] if len(item) > 1 else None
            label = item[2] if len(item) > 2 else "VOIDAI"
            if kind == "reply":
                self._on_reply(payload, label)
            elif kind == "error":
                self._append("system", "error: " + str(payload), "error")
                self._set_busy(False)
            elif kind == "show":
                self.show()
            elif kind == "new":
                self.new_chat()
            elif kind == "bot":
                self.toggle_bot()
            elif kind == "grok":
                self.toggle_grok()
            elif kind == "settings":
                self.open_settings()
            elif kind == "quit":
                self.quit()
                return
        if not self._shutdown:
            self.root.after(80, self._poll)

    def _on_reply(self, result, label="VOIDAI"):
        self._append("assistant", result.text, "assistant", label)
        self._append_sources(result.sources)
        self._set_busy(False)

    def _set_busy(self, value):
        self.busy = value
        self.send_button.configure(state="disabled" if value else "normal")
        self.status.configure(text="thinking..." if value else "ready")

    def _set_bot_provider(self, provider):
        if provider == "grok" and self.grok_bot is None:
            self._append("system", "Grok is not configured. Add an xAI API key in Settings.", "error")
            self.open_settings()
            return
        self.bot_provider = provider
        self.bot_button.configure(
            text="BOT ON" if provider == "voidai" else "BOT",
            fg=ACCENT if provider == "voidai" else MUTED,
            bg=PANEL if provider == "voidai" else PANEL_2,
        )
        self.grok_button.configure(
            text="GROK ON" if provider == "grok" else "GROK",
            fg=ACCENT if provider == "grok" else MUTED,
            bg=PANEL if provider == "grok" else PANEL_2,
        )
        self.mode_box.configure(state="disabled" if provider != "off" else "readonly")
        if provider == "voidai":
            self._append("system", "VOIDAI bot: live research with sources.", "muted")
        elif provider == "grok":
            self._append("system", "Grok bot: direct xAI chat (%s)." % config.grok_model(), "muted")
        else:
            self._append("system", "Bot mode off.", "muted")

    def toggle_bot(self):
        self._set_bot_provider("off" if self.bot_provider == "voidai" else "voidai")

    def toggle_grok(self):
        self._set_bot_provider("off" if self.bot_provider == "grok" else "grok")

    def new_chat(self):
        self.bot.reset()
        if self.grok_bot is not None:
            self.grok_bot.reset()
        self.transcript.configure(state="normal")
        self.transcript.delete("1.0", "end")
        self.transcript.configure(state="disabled")
        self._append("system", "New session.", "muted")
        self.show()

    def open_settings(self):
        if not self.root.winfo_viewable():
            self.show()
        SettingsDialog(self)

    def apply_settings(self):
        self.settings = load_settings()
        if self.settings.get("bot_mode") not in BOT_MODES:
            self.settings["bot_mode"] = "research"
        self._reload_bot()
        if self.bot_provider == "grok" and self.grok_bot is None:
            self._set_bot_provider("off")
        self.mode = self.settings.get("mode", "fast")
        if self.mode not in phb.MODES:
            self.mode = "fast"
        self.mode_var.set(self.mode)
        self.root.attributes("-topmost", bool(self.settings.get("always_on_top", True)))
        if self.hotkey is not None:
            self.hotkey.stop()
            self.hotkey = Hotkey(lambda: self.queue.put(("show", None)), self.settings.get("hotkey"))
            if not self.hotkey.start():
                self._append("system", "Hotkey unavailable: " + self.hotkey.error, "muted")
        self._append("system", "Settings saved.", "muted")

    def show(self):
        if self._shutdown:
            return
        self.root.deiconify()
        width = int(self.settings.get("width", 540))
        height = int(self.settings.get("height", 660))
        x, y = self.root.winfo_pointerxy()
        vx = self.root.winfo_vrootx()
        vy = self.root.winfo_vrooty()
        vw = self.root.winfo_vrootwidth() or self.root.winfo_screenwidth()
        vh = self.root.winfo_vrootheight() or self.root.winfo_screenheight()
        x = min(max(vx, x - width // 2), max(vx, vx + vw - width))
        y = min(max(vy, y - 60), max(vy, vy + vh - height))
        self.root.geometry("%dx%d+%d+%d" % (width, height, x, y))
        self.root.lift()
        if self.settings.get("always_on_top", True):
            self.root.attributes("-topmost", True)
        self.input.focus_set()
        self.input.mark_set("insert", "end")

    def hide(self):
        self.root.withdraw()

    def _start_services(self):
        if self.use_tray:
            self.tray = Tray(
                on_show=lambda: self.queue.put(("show", None)),
                on_new=lambda: self.queue.put(("new", None)),
                on_bot=lambda: self.queue.put(("bot", None)),
                on_grok=lambda: self.queue.put(("grok", None)),
                on_settings=lambda: self.queue.put(("settings", None)),
                on_quit=lambda: self.queue.put(("quit", None)),
            )
            if not self.tray.start():
                self._append("system", "Tray unavailable: " + self.tray.error, "muted")
        self.hotkey = Hotkey(lambda: self.queue.put(("show", None)), self.settings.get("hotkey"))
        if not self.hotkey.start():
            self._append("system", "Hotkey unavailable: " + self.hotkey.error, "muted")

    def run(self):
        self._start_services()
        if self.start_visible:
            self.show()
        self.root.mainloop()

    def quit(self):
        self._shutdown = True
        if self.hotkey is not None:
            self.hotkey.stop()
        if self.tray is not None:
            self.tray.stop()
        try:
            self.root.destroy()
        except Exception:
            pass


def main(argv=None):
    parser = argparse.ArgumentParser(prog="voidai-desktop", description="VOIDAI system-tray desktop client")
    parser.add_argument("--show", action="store_true", help="show the window on launch")
    parser.add_argument("--no-tray", action="store_true", help="disable the system tray icon")
    parser.add_argument("--check", action="store_true", help="print desktop diagnostics as JSON")
    parser.add_argument("--version", action="version", version="voidai-desktop " + __version__)
    args = parser.parse_args(argv)

    if args.check:
        print(json.dumps(diagnostics(), indent=2, sort_keys=True))
        return 0
    if tk is None:
        print("VOIDAI Desktop needs Tkinter: %s" % TK_ERROR, file=sys.stderr)
        return 1
    try:
        DesktopApp(start_visible=args.show, use_tray=not args.no_tray).run()
    except Exception as exc:
        print("VOIDAI Desktop: %s" % exc, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
