"""VOIDAI Desktop: a small Windows/Linux tray client.

The app reuses the existing Worker/SDK transport and PHB modes. It does not
embed provider keys; credentials live in the same 0600 config as the CLI.
"""

import argparse
import importlib.util
import json
import os
import queue
import sys
import threading
import time
from pathlib import Path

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

from voidai import VoidAIClient, __version__ as SDK_VERSION, config, consciousness, continuity, features, nora, phb, phb_mind, quantum, resonance, signin, symbolic, verify
from voidai.bot import BOT_MODES, VoidBot, load_attachment
from voidai.bot_cli import copy_text, speak_text
from voidai.models import catalog as model_catalog

from . import __version__
from .hotkey import DEFAULT_HOTKEY, Hotkey
from .paths import asset_path
from .settings import DEFAULT_WORKER_URL, connection, load as load_settings, save as save_settings
from .settings import clear_session, save_connection, save_session, session, status as connection_status
from .tray import Tray


BG = "#050506"
PANEL = "#0B0C0E"
PANEL_2 = "#121317"
TEXT = "#F2F4F7"
MUTED = "#8B9199"
ACCENT = "#C9CDD3"
ACCENT_2 = "#F2F4F7"
ERROR = "#FF6B6B"
LINE = "#26282D"
FONT_FAMILY = "Helvetica Neue" if sys.platform == "darwin" else "Segoe UI"
FONT = (FONT_FAMILY, 10)
FONT_BOLD = (FONT_FAMILY, 10, "bold")
FONT_TITLE = (FONT_FAMILY, 15, "bold")


def _can_import(name):
    return importlib.util.find_spec(name) is not None


def diagnostics(bot=False, gpt=False):
    return {
        "name": "voidasi-gpt-desktop" if gpt else "voidai-desktop",
        "variant": "gpt" if gpt else ("bot" if bot else "main"),
        "version": __version__,
        "sdk_version": SDK_VERSION,
        "continuity_engine": continuity.ENGINE_VERSION,
        "resonance_engine": resonance.RESONANCE_VERSION,
        "verifier": verify.VERIFIER_VERSION,
        "symbolic": symbolic.describe()["protocol"],
        "symbolic_commands": len(symbolic.describe()["commands"]),
        "tkinter": tk is not None,
        "tray": _can_import("pystray") and _can_import("PIL"),
        "hotkey": _can_import("pynput"),
        "connection": connection_status(),
        "signin": signin.status(),
        "config": str(config.config_path()),
        "models": model_catalog(),
    }


class SettingsDialog:
    def __init__(self, app):
        self.app = app
        self.top = tk.Toplevel(app.root)
        self.top.title("VOIDAI Settings")
        self.top.configure(bg=BG)
        self.top.geometry("540x560")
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

        tk.Label(body, text="DESKTOP", bg=BG, fg=ACCENT, anchor="w", font=FONT_BOLD).grid(
            row=9, column=0, sticky="w", padx=12, pady=(18, 0)
        )
        self.hotkey = self._field(body, 10, "Global hotkey", self.app.settings["hotkey"])
        tk.Label(
            body, text="Use %s or pynput syntax such as <ctrl>+<alt>+v" % DEFAULT_HOTKEY,
            bg=BG, fg=MUTED, anchor="w", font=(FONT_FAMILY, 8),
        ).grid(row=12, column=0, sticky="w", padx=12)

        self.bot_mode = tk.StringVar(value=self.app.settings.get("bot_mode", "fast"))
        tk.Label(body, text="VOIDASI BOT mode", bg=BG, fg=MUTED, anchor="w", font=FONT).grid(
            row=13, column=0, sticky="w", padx=12, pady=(10, 2)
        )
        ttk.Combobox(
            body, textvariable=self.bot_mode, values=list(BOT_MODES), state="readonly",
        ).grid(row=14, column=0, sticky="ew", padx=12)

        self.always = tk.BooleanVar(value=bool(self.app.settings.get("always_on_top", True)))
        tk.Checkbutton(
            body, text="Keep window above other apps", variable=self.always,
            bg=BG, fg=TEXT, selectcolor=PANEL_2, activebackground=BG,
            activeforeground=TEXT, font=FONT, cursor="hand2",
        ).grid(row=15, column=0, sticky="w", padx=8, pady=(8, 0))

        actions = tk.Frame(body, bg=BG)
        actions.grid(row=16, column=0, sticky="ew", padx=12, pady=16)
        tk.Button(
            actions, text="SAVE", command=self.save, bg=ACCENT, fg="#050506",
            activebackground="#FFFFFF", activeforeground="#050506", relief="flat",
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
        signed_in = connection_status()["signed_in"]
        tk.Button(
            actions, text="SIGN OUT" if signed_in else "SIGN IN WITH GITHUB",
            command=self.signin, bg=PANEL_2, fg=ACCENT,
            activebackground=PANEL, activeforeground=TEXT, relief="flat",
            font=(FONT_FAMILY, 8, "bold"), padx=8, pady=7, cursor="hand2",
        ).pack(side="left", padx=8)

    def save(self):
        worker = self.worker.get().strip() or None
        gate = self.gate.get().strip() or None
        supabase = self.supabase.get().strip() or None
        model = self.model.get().strip() or None
        hotkey = self.hotkey.get().strip() or DEFAULT_HOTKEY
        save_connection(worker_url=worker, gate_key=gate, supabase_token=supabase, model=model)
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
        save_connection(worker_url="", gate_key="", supabase_token="", model="")
        clear_session()
        self.app.apply_settings()
        self.app.refresh_account()
        self.close()

    def signin(self):
        self.close()
        self.app.toggle_signin()

    def close(self):
        try:
            self.top.grab_release()
        finally:
            self.top.destroy()


class DesktopApp:
    def __init__(self, start_visible=False, use_tray=True, bot_start=False, gpt_start=False):
        if tk is None:
            raise RuntimeError("Tkinter is not available: %s" % TK_ERROR)
        self.start_visible = start_visible
        self.use_tray = use_tray
        self.bot_start = bot_start
        self.gpt_start = gpt_start
        self.settings = load_settings()
        self.mode = self.settings.get("mode", "fast")
        if self.mode not in phb.MODES:
            self.mode = "fast"
        self.bot_enabled = False
        self._mode_before_bot = None
        self.pending_attachments = []
        self.last_prompt = ""
        self.last_reply = ""
        self.busy = False
        self.queue = queue.Queue()
        self.tray = None
        self.hotkey = None
        self._shutdown = False
        self.root = tk.Tk()
        self.root.withdraw()
        self.root.title("VOIDASI GPT" if self.gpt_start else "VOIDAI")
        self.root.configure(bg=BG)
        self.root.minsize(420, 520)
        self.root.protocol("WM_DELETE_WINDOW", self.hide)
        self._set_icon()
        self._build()
        self._reload_bot()
        if self.bot_start:
            self.toggle_bot()
        self.root.after(150, self._refresh_session)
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
        header_text = "VOIDASI GPT" if self.gpt_start else "VOIDAI"
        tk.Label(header, text=header_text, bg=BG, fg=TEXT, font=FONT_TITLE).pack(side="left")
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
        self.account_button = tk.Button(
            header, text=self._account_label(), command=self.toggle_signin,
            bg=PANEL_2, fg=ACCENT, activebackground=PANEL, activeforeground=TEXT,
            relief="flat", font=(FONT_FAMILY, 8, "bold"), padx=9, pady=4,
            cursor="hand2",
        )
        self.account_button.pack(side="right", padx=(0, 6))

        bar = tk.Frame(self.root, bg=BG)
        bar.pack(fill="x", padx=14, pady=(8, 6))
        self.mode_var = tk.StringVar(value=self.mode)
        self.mode_box = ttk.Combobox(
            bar, textvariable=self.mode_var, values=list(phb.MODES),
            state="readonly", width=12, style="Void.TCombobox",
        )
        self.mode_box.pack(side="left")
        self.bot_button = tk.Button(
            bar, text="VOIDASI BOT", command=self.toggle_bot, bg=PANEL_2, fg=MUTED,
            activebackground=PANEL, activeforeground=ACCENT, relief="flat",
            font=(FONT_FAMILY, 8, "bold"), padx=8, pady=4, cursor="hand2",
        )
        if not self.gpt_start:
            self.bot_button.pack(side="left", padx=8)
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
        self.transcript.bind("<Control-c>", self.copy_selection)
        self.transcript.bind("<Button-3>", self._transcript_menu)

        actions = tk.Frame(self.root, bg=BG)
        actions.pack(fill="x", padx=14, pady=(0, 6))
        for label, command in (
            ("COPY LAST", self.copy_last_reply),
            ("EDIT LAST", self.edit_last_prompt),
            ("PASTE", self.paste_clipboard),
        ):
            tk.Button(
                actions, text=label, command=command, bg=PANEL_2, fg=MUTED,
                activebackground=PANEL, activeforeground=ACCENT, relief="flat",
                font=(FONT_FAMILY, 8, "bold"), padx=9, pady=4, cursor="hand2",
            ).pack(side="left", padx=(0, 6))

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
        self.input.bind("<Control-v>", self.paste_clipboard)
        self.input.bind("<Control-Shift-V>", self.paste_clipboard)
        self.input.bind("<Button-3>", self._input_menu)
        self.send_button = tk.Button(
            composer, text="SEND", command=self.send, bg=ACCENT, fg=BG,
            activebackground=TEXT, activeforeground=BG, relief="flat",
            font=FONT_BOLD, padx=14, pady=8, cursor="hand2",
        )
        self.send_button.pack(side="right", padx=(8, 0))
        self.root.bind("<Escape>", lambda _event: self.hide())
        self.root.bind("<Control-Shift-space>", lambda _event: self.show())
        if sys.platform == "darwin":
            self.root.bind("<Command-Shift-space>", lambda _event: self.show())
        self._append("system", "VOIDAI DESKTOP // %s to summon" % DEFAULT_HOTKEY, "muted")
        if not connection_status()["gate_key_set"]:
            self._append("system", "Using the mobile Worker. Add the gate key in Settings to chat.", "muted")

    def _reload_bot(self):
        try:
            if config.worker_url():
                client = VoidAIClient.from_config()
            else:
                client = VoidAIClient(
                    base_url=DEFAULT_WORKER_URL,
                    gate_key=config.worker_key() or None,
                    api_key=config.supabase_token() or None,
                    model=config.model(),
                    protocol="worker",
                )
        except Exception as exc:
            client = None
            self._append("system", "Client error: " + config.redact(str(exc)), "error")
        bot_mode = self.settings.get("bot_mode", "fast")
        if bot_mode not in BOT_MODES:
            bot_mode = "fast"
        self.bot = VoidBot(client, mode=bot_mode)

    def _account_label(self):
        values = session()
        if not values["access_token"]:
            return "SIGN IN"
        return (values["account"] or "GITHUB LINKED").upper()[:24]

    def refresh_account(self):
        try:
            self.account_button.configure(text=self._account_label(), state="normal")
        except Exception:
            pass

    def toggle_signin(self):
        if session()["access_token"]:
            if messagebox and not messagebox.askyesno(
                "VOIDAI", "Sign out of GitHub on this desktop? Local chats stay on disk."
            ):
                return
            clear_session()
            self._reload_bot()
            self.refresh_account()
            self._append("system", "Signed out of GitHub.", "muted")
            return
        self.account_button.configure(text="SIGNING IN…", state="disabled")
        self._append("system", "Opening GitHub sign-in in your browser…", "muted")
        threading.Thread(target=self._signin_worker, name="voidai-signin", daemon=True).start()

    def _signin_worker(self):
        try:
            result = signin.login(out=lambda line: self.queue.put(("signin_notice", line)))
            self.queue.put(("signed_in", result))
        except Exception as exc:
            self.queue.put(("signin_failed", config.redact(str(exc))))

    def _refresh_session(self):
        values = session()
        if not values["refresh_token"]:
            return
        if values["expires_at"] and values["expires_at"] - 120 > time.time():
            return
        threading.Thread(
            target=self._refresh_worker, args=(values["refresh_token"],),
            name="voidai-session-refresh", daemon=True,
        ).start()

    def _refresh_worker(self, token):
        try:
            self.queue.put(("session_refreshed", signin.refresh_session(token)))
        except Exception as exc:
            self.queue.put(("signin_notice", "Session refresh failed: " + config.redact(str(exc))))

    def _transcript_menu(self, event):
        menu = tk.Menu(self.root, tearoff=0, bg=PANEL_2, fg=TEXT,
                       activebackground=PANEL, activeforeground=ACCENT, borderwidth=0)
        menu.add_command(label="Copy selection", command=self.copy_selection)
        menu.add_command(label="Copy last reply", command=self.copy_last_reply)
        try:
            menu.tk_popup(event.x_root, event.y_root)
        finally:
            menu.grab_release()
        return "break"

    def _input_menu(self, event):
        menu = tk.Menu(self.root, tearoff=0, bg=PANEL_2, fg=TEXT,
                       activebackground=PANEL, activeforeground=ACCENT, borderwidth=0)
        menu.add_command(label="Paste", command=self.paste_clipboard)
        menu.add_command(label="Edit last prompt", command=self.edit_last_prompt)
        try:
            menu.tk_popup(event.x_root, event.y_root)
        finally:
            menu.grab_release()
        return "break"

    def copy_last_reply(self):
        text = getattr(self, "last_reply", "")
        if not text:
            self.status.config(text="nothing to copy yet")
            return
        copy_text(text)
        self.status.config(text="last reply copied")

    def copy_selection(self, event=None):
        try:
            text = self.transcript.get("sel.first", "sel.last")
        except Exception:
            return None
        if text:
            copy_text(text)
            self.status.config(text="selection copied")
        return "break"

    def edit_last_prompt(self):
        text = getattr(self, "last_prompt", "")
        if not text:
            self.status.config(text="no prompt to edit yet")
            return
        self.input.delete("1.0", "end")
        self.input.insert("1.0", text)
        self.input.focus_set()
        self.input.mark_set("insert", "end-1c")
        self.status.config(text="editing last prompt")

    def paste_clipboard(self, event=None):
        try:
            text = self.root.clipboard_get()
        except Exception:
            self.status.config(text="clipboard is empty")
            return "break"
        if text:
            self.input.insert("insert", text)
        return "break"

    def _on_return(self, event):
        if event.state & 0x0001:
            return None
        self.send()
        return "break"

    def _append(self, who, text, tag):
        if who == "user":
            self.last_prompt = str(text)
        elif who == "assistant":
            self.last_reply = str(text)
        self.transcript.configure(state="normal")
        if who == "user":
            self.transcript.insert("end", "\nYOU\n", "user")
        elif who == "assistant":
            self.transcript.insert("end", "\nVOIDAI\n", "user")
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
        if self.bot_enabled and text.startswith("/"):
            if self._handle_bot_command(text):
                return
        attachments = list(self.pending_attachments) if self.bot_enabled else []
        if attachments:
            self.pending_attachments = []
            for attachment in attachments:
                self._append("system", "attachment: " + attachment.summary(), "muted")
        self._append("user", text, "user")
        self._set_busy(True)
        mode = self.settings.get("bot_mode", "fast") if self.bot_enabled else self.mode_var.get()
        threading.Thread(target=self._ask, args=(text, mode, attachments),
                         name="voidai-request", daemon=True).start()

    def _ask(self, text, mode, attachments=None):
        try:
            result = self.bot.ask(text, mode=mode, attachments=attachments)
            self.queue.put(("reply", result))
        except Exception as exc:
            self.queue.put(("error", config.redact(str(exc))))

    def _retry(self):
        try:
            self.queue.put(("reply", self.bot.retry()))
        except Exception as exc:
            self.queue.put(("error", config.redact(str(exc))))

    def _handle_bot_command(self, text):
        head, _, rest = text.partition(" ")
        command = head.lower()
        rest = rest.strip()
        if command in ("/help", "/bot"):
            self._append(
                "system",
                "VOIDASI BOT commands: /research TEXT, /image PROMPT, "
                "/vision PATH [| PROMPT], /attach PATH, /attachments, /detach, "
                "/retry, /export [PATH], /features, /quantum [CMD], /symbolic [CMD] [TEXT], /qkd [BITS], "
                "/mind [STATUS|SYNC|GOAL TEXT], /consciousness [STATUS|CYCLE|FOCUS|WHY|RESET], "
                "/nora [STATUS|CHECKIN|NAME|REMEMBER|WIN|LOOP], "
                "/speak [TEXT], /copy, /mode MODE, /new.",
                "muted",
            )
            return True
        if command == "/features":
            self._append("system", features.text(), "muted")
            return True
        if command == "/quantum":
            self._append("system", quantum.command(rest, user=self.bot.user_id), "muted")
            return True
        if command == "/symbolic":
            self._append("system", symbolic.command(rest, user=self.bot.user_id), "muted")
            return True
        if command == "/qkd":
            self._append("system", quantum.command("bb84 " + (rest or "64"), user=self.bot.user_id), "muted")
            return True
        if command == "/mind":
            self._append("system", phb_mind.command(rest, user=self.bot.user_id), "muted")
            return True
        if command == "/consciousness":
            self._append("system", consciousness.command(rest, user=self.bot.user_id), "muted")
            return True
        if command == "/nora":
            self._append("system", nora.command(rest, user=self.bot.user_id), "muted")
            return True
        if command == "/retry":
            if len(self.bot.history) < 2:
                self._append("system", "Nothing to retry yet.", "muted")
                return True
            last_user = self.bot.history[-2].get("content", "")
            self._append("user", "RETRY: " + last_user[:200], "user")
            self._set_busy(True)
            threading.Thread(target=self._retry, name="voidai-retry", daemon=True).start()
            return True
        if command == "/export":
            text = self.bot.export_markdown()
            if rest:
                target = Path(rest.strip("\"'")).expanduser()
                try:
                    target.write_text(text, encoding="utf-8")
                    try:
                        os.chmod(target, 0o600)
                    except OSError:
                        pass
                    self._append("system", "exported: " + str(target), "muted")
                except OSError as exc:
                    self._append("system", "export error: " + config.redact(str(exc)), "error")
                return True
            try:
                copy_text(text)
                self._append("system", "Conversation Markdown copied.", "muted")
            except Exception as exc:
                self._append("system", "export error: " + config.redact(str(exc)), "error")
            return True
        if command in ("/new", "/reset"):
            self.new_chat()
            return True
        if command == "/mode":
            if rest not in BOT_MODES:
                self._append("system", "Modes: " + ", ".join(BOT_MODES), "muted")
                return True
            self.settings["bot_mode"] = rest
            save_settings({"bot_mode": rest})
            self.mode_var.set(rest)
            self._append("system", "VOIDASI BOT mode: " + rest, "muted")
            return True
        if command == "/attach":
            if not rest:
                self._append("system", "Usage: /attach PATH", "muted")
                return True
            try:
                attachment = load_attachment(rest.strip("\"'"))
            except Exception as exc:
                self._append("system", "attachment error: " + config.redact(str(exc)), "error")
                return True
            self.pending_attachments.append(attachment)
            self._append("system", "staged: " + attachment.summary(), "muted")
            return True
        if command == "/attachments":
            if not self.pending_attachments:
                self._append("system", "No staged attachments.", "muted")
            else:
                for attachment in self.pending_attachments:
                    self._append("system", "staged: " + attachment.summary(), "muted")
            return True
        if command == "/detach":
            self.pending_attachments = []
            self._append("system", "Staged attachments cleared.", "muted")
            return True
        if command == "/research":
            if not rest:
                self._append("system", "Usage: /research TEXT", "muted")
                return True
            self._append("user", "RESEARCH: " + rest, "user")
            self._set_busy(True)
            threading.Thread(target=self._ask, args=(rest, "research"),
                             name="voidai-research", daemon=True).start()
            return True
        if command == "/image":
            if not rest:
                self._append("system", "Usage: /image PROMPT", "muted")
                return True
            self._append("user", "IMAGE: " + rest, "user")
            self._set_busy(True)
            threading.Thread(target=self._generate_image, args=(rest,),
                             name="voidai-image", daemon=True).start()
            return True
        if command == "/vision":
            path, _, prompt = rest.partition("|")
            path = path.strip().strip("\"'")
            if not path:
                self._append("system", "Usage: /vision PATH [| PROMPT]", "muted")
                return True
            try:
                attachment = load_attachment(path)
            except Exception as exc:
                self._append("system", "vision error: " + config.redact(str(exc)), "error")
                return True
            self._append("user", "VISION: " + attachment.name, "user")
            self._set_busy(True)
            threading.Thread(
                target=self._ask,
                args=(prompt.strip() or "Describe and analyze this image.", self.settings.get("bot_mode", "fast"), [attachment]),
                name="voidai-vision", daemon=True,
            ).start()
            return True
        if command == "/speak":
            target = rest or self.bot.last_reply
            if not target:
                self._append("system", "Nothing to speak yet.", "muted")
                return True
            threading.Thread(target=self._speak, args=(target,),
                             name="voidai-speak", daemon=True).start()
            return True
        if command == "/copy":
            target = rest or self.bot.last_reply
            if not target:
                self._append("system", "Nothing to copy yet.", "muted")
                return True
            try:
                copy_text(target)
                self._append("system", "Copied.", "muted")
            except Exception as exc:
                self._append("system", "copy error: " + config.redact(str(exc)), "error")
            return True
        return False

    def _generate_image(self, prompt):
        try:
            result = self.bot.client.images.generate(prompt)
            content_type = (getattr(result, "content_type", "") or "").lower()
            suffix = ".png" if "png" in content_type else ".webp" if "webp" in content_type else ".jpg"
            folder = config.home() / "images"
            folder.mkdir(parents=True, exist_ok=True)
            stamp = time.strftime("%Y%m%d-%H%M%S") + "-" + str(int(time.time() * 1000) % 1000)
            path = folder / ("voidai-" + stamp + suffix)
            path.write_bytes(result.data)
            try:
                os.chmod(path, 0o600)
            except OSError:
                pass
            self.queue.put(("notice", "**Image generated**\nPrompt: " + prompt + "\nSaved: " + str(path)))
        except Exception as exc:
            self.queue.put(("error", config.redact(str(exc))))

    def _speak(self, text):
        try:
            speak_text(text)
            self.queue.put(("notice", "Spoken."))
        except Exception as exc:
            self.queue.put(("error", config.redact(str(exc))))

    def _poll(self):
        while True:
            try:
                kind, payload = self.queue.get_nowait()
            except queue.Empty:
                break
            if kind == "reply":
                self._on_reply(payload)
            elif kind == "error":
                self._append("system", "error: " + str(payload), "error")
                self._set_busy(False)
            elif kind == "notice":
                self._append("assistant", str(payload), "assistant")
                self._set_busy(False)
            elif kind == "show":
                self.show()
            elif kind == "new":
                self.new_chat()
            elif kind == "bot":
                self.toggle_bot()
            elif kind == "signin_notice":
                self._append("system", str(payload), "muted")
            elif kind == "signed_in":
                save_session(payload)
                self._reload_bot()
                self.refresh_account()
                self._append(
                    "system",
                    "Signed in as " + (payload.get("account") or "GitHub") + ". Memory and links now follow this account.",
                    "muted",
                )
            elif kind == "signin_failed":
                self.refresh_account()
                self._append("system", "sign-in failed: " + str(payload), "error")
            elif kind == "session_refreshed":
                save_session(payload)
                self._reload_bot()
                self.refresh_account()
            elif kind == "settings":
                self.open_settings()
            elif kind == "quit":
                self.quit()
                return
        if not self._shutdown:
            self.root.after(80, self._poll)

    def _on_reply(self, result):
        self._append("assistant", result.text, "assistant")
        self._append_sources(result.sources)
        self._set_busy(False)

    def _set_busy(self, value):
        self.busy = value
        self.send_button.configure(state="disabled" if value else "normal")
        self.status.configure(text="thinking..." if value else "ready")

    def toggle_bot(self):
        self.bot_enabled = not self.bot_enabled
        self.root.title("VOIDASI BOT" if self.bot_enabled else "VOIDAI")
        if self.bot_enabled:
            self._mode_before_bot = self.mode_var.get()
            mode = self.settings.get("bot_mode", "fast")
            self.mode_var.set(mode)
            self.bot_button.configure(text="VOIDASI BOT ON", fg=ACCENT, bg=PANEL)
            self.mode_box.configure(state="disabled")
            detail = "live research with sources" if mode == "research" else "%s chat" % mode
            self._append(
                "system",
                "VOIDASI BOT: " + detail + ". Commands: /image, /vision, /attach, "
                "/research, /retry, /export, /features, /quantum, /symbolic, /qkd, /mind, /speak, /copy, /mode, /new.",
                "muted",
            )
        else:
            if self._mode_before_bot in phb.MODES:
                self.mode_var.set(self._mode_before_bot)
            self._mode_before_bot = None
            self.bot_button.configure(text="VOIDASI BOT", fg=MUTED, bg=PANEL_2)
            self.mode_box.configure(state="readonly")
            self._append("system", "VOIDASI BOT off.", "muted")

    def new_chat(self):
        self.bot.reset()
        self.pending_attachments = []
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
            self.settings["bot_mode"] = "fast"
        self._reload_bot()
        self.refresh_account()
        self.mode = self.settings.get("mode", "fast")
        if self.mode not in phb.MODES:
            self.mode = "fast"
        self.mode_var.set(self.settings.get("bot_mode", "fast") if self.bot_enabled else self.mode)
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
    parser.add_argument("--continuity", action="store_true", help="print local continuity engine state")
    parser.add_argument("--resonance", action="store_true", help="print local symbolic resonance diagnostic")
    parser.add_argument("--bot", action="store_true", help="start in VOIDASI BOT mode")
    parser.add_argument("--gpt", action="store_true", help="start the VOIDASI GPT desktop chat")
    parser.add_argument("--signin", action="store_true", help="sign in with GitHub in the browser, then exit")
    parser.add_argument("--signout", action="store_true", help="forget the saved GitHub session, then exit")
    parser.add_argument("--version", action="version", version="voidai-desktop " + __version__)
    args = parser.parse_args(argv)

    if args.signout:
        signin.sign_out()
        print("signed out")
        return 0
    if args.signin:
        try:
            saved = signin.save_session(signin.login())
        except signin.SignInError as exc:
            print("sign-in failed: " + config.redact(str(exc)), file=sys.stderr)
            return 2
        except KeyboardInterrupt:
            print("sign-in cancelled", file=sys.stderr)
            return 130
        print("signed in as " + (saved["account"] or "GitHub"))
        return 0
    if args.resonance:
        print(resonance.text(config.default_user()))
        return 0
    if args.continuity:
        print(continuity.text(config.default_user()))
        return 0
    if args.check:
        print(json.dumps(diagnostics(args.bot, args.gpt), indent=2, sort_keys=True))
        return 0
    if tk is None:
        print("VOIDAI Desktop needs Tkinter: %s" % TK_ERROR, file=sys.stderr)
        return 1
    try:
        DesktopApp(
            start_visible=args.show,
            use_tray=not args.no_tray,
            bot_start=args.bot,
            gpt_start=args.gpt,
        ).run()
    except Exception as exc:
        print("VOIDAI Desktop: %s" % exc, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
