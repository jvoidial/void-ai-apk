"""Reusable VOIDAI BOT session shared by the CLI and desktop client.

The session keeps bounded history, adds safe file context, and stores only
text. Image attachments are analyzed through the Worker vision route before
the chat turn, so credentials and raw provider payloads never enter history.
"""

import base64
import mimetypes
import os
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from . import atlas, codex, coherence, config, consciousness, continuity, discovery, earth, health, longevity, metrics, nexus, nora, phb, placestate, quest, research_router, scan as knowledge_scan, unanswered, verify as verify_mod
from .llm import _content_text


DEFAULT_BOT_MODE = "research"
BOT_MODES = tuple(phb.MODES)


def _verify_enabled(value):
    if value is not None:
        return bool(value)
    return os.environ.get("VOIDAI_VERIFY", "").strip().lower() in ("1", "true", "yes", "on")


MAX_INPUT_CHARS = 32000
MAX_PROMPT_CHARS = MAX_INPUT_CHARS + 12000
MAX_HISTORY_CHARS = 64000
MAX_TURNS = 64
MAX_ATTACHMENTS = 8
MAX_TEXT_ATTACHMENT_BYTES = 512 * 1024
MAX_IMAGE_ATTACHMENT_BYTES = 8 * 1024 * 1024
MAX_ATTACHMENT_CHARS = 12000
IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp"}
SENSITIVE_NAMES = {
    ".env", ".netrc", ".npmrc", ".pypirc", ".htpasswd", ".git-credentials",
    "auth.json", "credentials", "credentials.json", "secrets", "secrets.json",
    "service-account.json", "token.json", "cookies.txt",
    "id_rsa", "id_dsa", "id_ecdsa", "id_ed25519",
}
SENSITIVE_SUFFIXES = {".pem", ".key", ".p12", ".pfx", ".jks", ".keystore", ".ppk", ".ovpn", ".kdbx"}
SENSITIVE_HOME_DIRS = (".ssh", ".gnupg", ".aws", ".azure", ".config/voidai")


@dataclass
class Attachment:
    name: str
    kind: str
    content: str
    size: int = 0
    path: str = ""

    def summary(self):
        return "%s (%s, %d bytes)" % (self.name, self.kind, self.size)


def _utcnow():
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _clean_name(value):
    name = Path(str(value or "attachment")).name
    return re.sub(r"[\x00-\x1f]+", " ", name).strip()[:120] or "attachment"


def _is_sensitive_path(path):
    resolved = path.expanduser().resolve()
    name = resolved.name.lower()
    if name in SENSITIVE_NAMES or name.startswith(".env"):
        return True
    if resolved.suffix.lower() in SENSITIVE_SUFFIXES:
        return True
    home = Path.home().resolve()
    for relative in SENSITIVE_HOME_DIRS:
        root = (home / relative).resolve()
        if resolved == root or root in resolved.parents:
            return True
    config_file = config.config_path().expanduser().resolve()
    if resolved == config_file:
        return True
    bot_home = (config.home() / "users").resolve()
    if resolved == bot_home or bot_home in resolved.parents:
        return True
    return False


def load_attachment(path):
    """Read a text/Image attachment or raise ValueError.

    Credential-bearing paths are refused before any bytes are read.
    """
    source = Path(str(path)).expanduser()
    if not source.is_file():
        raise ValueError("attachment not found: %s" % source)
    if _is_sensitive_path(source):
        raise ValueError("refusing to attach a credential-bearing file: %s" % source.name)
    size = source.stat().st_size
    suffix = source.suffix.lower()
    name = _clean_name(source.name)
    if suffix in IMAGE_SUFFIXES:
        if size > MAX_IMAGE_ATTACHMENT_BYTES:
            raise ValueError("image attachment exceeds %d MB" % (MAX_IMAGE_ATTACHMENT_BYTES // 1024 // 1024))
        mime = mimetypes.guess_type(name)[0] or "image/jpeg"
        encoded = base64.b64encode(source.read_bytes()).decode("ascii")
        return Attachment(name=name, kind="image", content="data:%s;base64,%s" % (mime, encoded),
                          size=size, path=str(source))
    if size > MAX_TEXT_ATTACHMENT_BYTES:
        raise ValueError("text attachment exceeds %d KB" % (MAX_TEXT_ATTACHMENT_BYTES // 1024))
    raw = source.read_bytes()
    if b"\x00" in raw:
        raise ValueError("unsupported binary attachment: %s" % name)
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        raise ValueError("attachment is not UTF-8 text: %s" % name)
    return Attachment(name=name, kind="text", content=text, size=size, path=str(source))


def _vision_text(payload):
    if isinstance(payload, str):
        return payload
    if not isinstance(payload, dict):
        return str(payload)
    choices = payload.get("choices")
    if isinstance(choices, list) and choices:
        message = choices[0].get("message") if isinstance(choices[0], dict) else None
        if isinstance(message, dict):
            content = _content_text(message.get("content"))
            if content:
                return content
    for key in ("text", "response", "description", "content"):
        if payload.get(key):
            return _content_text(payload[key])
    return ""


def _normalize_attachments(values):
    if isinstance(values, (str, Path, Attachment, dict)):
        values = [values]
    if values is not None and not isinstance(values, (list, tuple)):
        raise ValueError("attachments must be a list")
    out = []
    for value in values or []:
        if isinstance(value, Attachment):
            out.append(value)
        elif isinstance(value, (str, Path)):
            out.append(load_attachment(value))
        elif isinstance(value, dict):
            try:
                size = int(value.get("size") or 0)
            except (TypeError, ValueError):
                size = 0
            out.append(Attachment(
                name=_clean_name(value.get("name")),
                kind=str(value.get("kind") or "text"),
                content=str(value.get("content") or ""),
                size=max(0, size),
                path=str(value.get("path") or ""),
            ))
        else:
            raise ValueError("unsupported attachment value")
    if len(out) > MAX_ATTACHMENTS:
        raise ValueError("at most %d attachments per turn" % MAX_ATTACHMENTS)
    return out


class VoidBot:
    def __init__(self, client, mode=DEFAULT_BOT_MODE, user_id=None, max_turns=8, verify=None):
        if mode not in BOT_MODES:
            raise ValueError("unknown bot mode: %s" % mode)
        self.client = client
        self.mode = mode
        self.user_id = config.sanitize_user(user_id)
        self.max_turns = min(MAX_TURNS, max(1, int(max_turns)))
        self.verify = verify
        self.history = []
        self.system = ""
        self.title = ""
        self.created = _utcnow()
        self.updated = self.created
        self.last_sources = []
        self.last_reply = ""
        self.last_mode = mode

    def _describe_image(self, attachment):
        if self.client is None:
            return "[image %s: no client configured]" % attachment.name
        prompt = (
            "Describe this image for a text-only assistant. Include visible text, "
            "objects, people, layout, colors, and details relevant to the user's request. "
            "Do not guess hidden or personal information."
        )
        try:
            payload = self.client.vision.analyze(attachment.content, prompt=prompt)
            text = _vision_text(payload).strip()
            return text or "[image %s: vision returned no description]" % attachment.name
        except Exception as exc:
            return "[image %s could not be analyzed: %s]" % (
                attachment.name, config.redact(str(exc))[:300],
            )

    def _compose_prompt(self, text, attachments, mode=None):
        system_block = ""
        selected_mode = mode or self.mode
        phb_state = phb.nudge(phb.load_state(self.user_id), text)
        phb.save_state(phb_state, self.user_id)
        system_block += "[PHB SYSTEM]\n%s\n\n" % phb.system_prompt(selected_mode, state=phb_state)
        workspace = consciousness.cycle(
            text, user=self.user_id, mode=selected_mode,
            phb_state=phb_state, nora_state=nora.load(self.user_id),
        )
        workspace_context = consciousness.continuity_note(self.user_id, snapshot=workspace)
        if workspace_context:
            system_block += "[ALICE CONTINUITY]\n%s\n\n" % workspace_context
        if consciousness.wants_detail(text):
            system_block += "[ALICE INTERNAL STATE]\n%s\n\n" % consciousness.detail(
                self.user_id, phb_state=phb_state, mode=selected_mode, snapshot=workspace,
            )
        if nora.has_context(self.user_id, text):
            system_block += "[NORA CONTEXT]\n%s\n\n" % nora.context(self.user_id, text)
        continuity_context = continuity.context(self.user_id, text)
        if continuity_context:
            system_block += "[CONTINUITY ENGINE 0.1]\n%s\n\n" % continuity_context
        place_context = placestate.context(text)
        if place_context:
            system_block += place_context + "\n\n"
        codex_context = codex.context(text)
        if codex_context:
            system_block += codex_context + "\n\n"
        atlas_context = atlas.context(text)
        if atlas_context:
            system_block += atlas_context + "\n\n"
        earth_context = earth.context(text)
        if earth_context:
            system_block += earth_context + "\n\n"
        metrics_context = metrics.context(text)
        if metrics_context:
            system_block += metrics_context + "\n\n"
        longevity_context = longevity.context(text)
        if longevity_context:
            system_block += longevity_context + "\n\n"
        scan_context = knowledge_scan.context(text, user=self.user_id)
        if scan_context:
            system_block += scan_context + "\n\n"
        local_context = coherence.local_context(text, limit=3)
        if local_context:
            system_block += local_context + "\n\n"
        discovery_context = discovery.context(text, limit=4)
        if discovery_context:
            system_block += discovery_context + "\n\n"
        health_context = health.context(text, limit=2)
        if health_context:
            system_block += health_context + "\n\n"
        quest_context = quest.context(text, limit=2)
        if quest_context:
            system_block += quest_context + "\n\n"
        nexus_context = nexus.context(text, limit=2)
        if nexus_context:
            system_block += nexus_context + "\n\n"
        unanswered_context = unanswered.context(text, limit=2)
        if unanswered_context:
            system_block += unanswered_context + "\n\n"
        if self.system.strip():
            system_block += "[CUSTOM INSTRUCTIONS]\n%s\n\n" % config.redact(self.system.strip())
        if not attachments and not system_block:
            prompt = config.redact(text)
            if len(prompt) > MAX_PROMPT_CHARS:
                raise ValueError("message exceeds %d characters" % MAX_PROMPT_CHARS)
            return prompt
        header = "[USER]\n%s" % config.redact(text)
        if not attachments:
            prompt = system_block + header
            if len(prompt) > MAX_PROMPT_CHARS:
                raise ValueError("message exceeds %d characters" % MAX_PROMPT_CHARS)
            return prompt

        blocks = []
        for attachment in attachments:
            if attachment.kind == "image":
                content = config.redact(self._describe_image(attachment))
                label = "IMAGE"
            else:
                content = config.redact(attachment.content)
                label = "FILE"
            blocks.append((attachment, label, content))

        budget = MAX_PROMPT_CHARS - len(system_block) - len(header) - 240
        if budget < 400:
            raise ValueError("message plus attachments exceeds %d characters" % MAX_INPUT_CHARS)
        share = max(400, budget // max(1, len(blocks)))
        rendered = []
        for attachment, label, content in blocks:
            clipped = content[:min(share, MAX_ATTACHMENT_CHARS)]
            if len(content) > len(clipped):
                clipped += "\n[truncated to fit the %d-character turn budget]" % MAX_INPUT_CHARS
            rendered.append(
                "[ATTACHMENT %s: %s]\n<<<%s\n%s\n%s>>>" % (
                    label, attachment.name, label, clipped, label,
                )
            )
        prompt = system_block + "\n\n".join(rendered) + "\n\n" + header
        if len(prompt) > MAX_PROMPT_CHARS:
            raise ValueError("message plus attachments exceeds %d characters" % MAX_PROMPT_CHARS)
        return prompt

    def _send(self, prompt, mode, max_tokens, temperature, source_text=""):
        chat = self.client.astra.chat if getattr(self.client, "astra_profile", False) else self.client.chat
        result = chat(
            self.history + [{"role": "user", "content": prompt}],
            mode=mode,
            user_id=self.user_id,
            max_tokens=max_tokens,
            temperature=temperature,
        )
        if not str(getattr(result, "text", "") or "").strip():
            result.text = (
                "I don't have a confident answer to that as stated. "
                "Here is the bounded route instead:\n\n"
                + research_router.text(research_router.route(source_text or prompt, limit=2))
            )
        if _verify_enabled(self.verify):
            report = verify_mod.check(
                config.redact(result.text),
                prompt=prompt,
                mode=mode,
                sources=result.sources,
            )
            if not report["ok"]:
                result = chat(
                    self.history + [
                        {"role": "user", "content": prompt},
                        {"role": "system", "content": verify_mod.revision_block(report)},
                    ],
                    mode=mode,
                    user_id=self.user_id,
                    max_tokens=max_tokens,
                    temperature=temperature,
                )
        self.history.extend([
            {"role": "user", "content": prompt},
            {"role": "assistant", "content": config.redact(result.text)},
        ])
        self._trim_history()
        safe_source = config.redact(source_text) if source_text else ""
        safe_reply = config.redact(result.text)
        self.last_reply = safe_reply
        self.last_sources = list(result.sources or [])
        self.last_mode = result.mode or mode
        self.updated = _utcnow()
        if safe_source:
            nora.observe(safe_source, safe_reply, self.user_id)
        consciousness.reflect(safe_reply, user=self.user_id)
        phb_state = phb.reflect(phb.load_state(self.user_id), safe_source, safe_reply)
        phb.save_state(phb_state, self.user_id)
        continuity.record(
            user=self.user_id,
            text=safe_source,
            reply=safe_reply,
            mode=mode,
            phb_state=phb_state,
            snapshot=consciousness.snapshot(self.user_id),
            nora_state=nora.load(self.user_id),
        )
        if not self.title and prompt:
            first = prompt.split("[USER]", 1)[-1].strip().splitlines()[0]
            self.title = first[:80] or "VOIDAI BOT session"
        return result

    def ask(self, text, mode=None, max_tokens=2048, temperature=0.5, attachments=None):
        text = str(text or "").strip()
        attachments = _normalize_attachments(attachments)
        if not text and not attachments:
            raise ValueError("message is empty")
        if not text:
            text = "Use the attached files as context."
        if len(text) > MAX_INPUT_CHARS:
            raise ValueError("message exceeds %d characters" % MAX_INPUT_CHARS)
        selected = mode or self.mode
        if selected not in BOT_MODES:
            raise ValueError("unknown bot mode: %s" % selected)
        prompt = self._compose_prompt(text, attachments, mode=selected)
        return self._send(prompt, selected, max_tokens, temperature, source_text=text)

    def retry(self, max_tokens=2048, temperature=0.5):
        if len(self.history) < 2:
            raise ValueError("nothing to retry")
        last_user = self.history[-2]["content"]
        mode = self.last_mode
        del self.history[-2:]
        return self._send(last_user, mode, max_tokens, temperature, source_text=last_user)

    def undo(self):
        if len(self.history) < 2:
            raise ValueError("nothing to undo")
        removed = self.history[-2:]
        del self.history[-2:]
        if self.history:
            self.last_reply = self.history[-1]["content"]
            self.last_sources = []
        else:
            self.last_reply = ""
            self.last_sources = []
            self.title = ""
        self.updated = _utcnow()
        return removed

    def _trim_history(self):
        del self.history[:-2 * self.max_turns]
        total = sum(len(item["content"]) for item in self.history)
        while len(self.history) > 2 and total > MAX_HISTORY_CHARS:
            total -= len(self.history[0]["content"]) + len(self.history[1]["content"])
            del self.history[:2]

    def reset(self):
        self.history.clear()
        self.last_sources = []
        self.last_reply = ""
        self.title = ""
        self.updated = _utcnow()

    def set_mode(self, mode):
        if mode not in BOT_MODES:
            raise ValueError("unknown bot mode: %s" % mode)
        self.mode = mode

    def set_system(self, text):
        self.system = str(text or "").strip()

    def stats(self):
        return {
            "title": config.redact(self.title),
            "user": self.user_id,
            "mode": self.mode,
            "model": getattr(self.client, "model", ""),
            "turns": len(self.history) // 2,
            "chars": sum(len(item["content"]) for item in self.history),
            "system": bool(self.system),
            "created": self.created,
            "updated": self.updated,
        }

    def snapshot(self):
        return {
            "format": "voidai-bot-session",
            "version": 1,
            "title": config.redact(self.title),
            "created": self.created,
            "updated": self.updated,
            "user_id": self.user_id,
            "mode": self.mode,
            "system": config.redact(self.system),
            "history": [
                {"role": item["role"], "content": config.redact(item["content"])}
                for item in self.history
            ],
            "sources": config.redact_data(
                [item for item in self.last_sources if isinstance(item, dict)]
            ),
        }

    def restore(self, data):
        if not isinstance(data, dict) or data.get("format") != "voidai-bot-session":
            raise ValueError("not a VOIDAI BOT session file")
        mode = data.get("mode") or self.mode
        if mode not in BOT_MODES:
            raise ValueError("unknown bot mode in session: %s" % mode)
        history = []
        raw_history = data.get("history")
        raw_history = raw_history[-2 * self.max_turns:] if isinstance(raw_history, list) else []
        for item in raw_history:
            if not isinstance(item, dict):
                continue
            role = item.get("role")
            content = item.get("content")
            if role in ("user", "assistant") and content is not None:
                history.append({"role": role, "content": config.redact(str(content))})
        self.history = history[-2 * self.max_turns:]
        self.mode = mode
        self.system = config.redact(str(data.get("system") or ""))
        self.title = config.redact(str(data.get("title") or ""))
        self.created = str(data.get("created") or self.created)
        self.updated = str(data.get("updated") or self.updated)
        raw_sources = data.get("sources")
        raw_sources = raw_sources if isinstance(raw_sources, list) else []
        self.last_sources = config.redact_data(
            [item for item in raw_sources if isinstance(item, dict)]
        )
        self.last_reply = self.history[-1]["content"] if self.history else ""
        self.last_mode = mode
        return self

    @classmethod
    def from_snapshot(cls, client, data, user_id=None, max_turns=8):
        if not isinstance(data, dict):
            raise ValueError("not a VOIDAI BOT session file")
        bot = cls(client, mode=data.get("mode") or DEFAULT_BOT_MODE,
                  user_id=user_id or data.get("user_id"), max_turns=max_turns)
        return bot.restore(data)

    def export_markdown(self):
        lines = [
            "# %s" % (config.redact(self.title) or "VOIDAI BOT session"),
            "",
            "- User: `%s`" % self.user_id,
            "- Mode: `%s`" % self.mode,
            "- Model: `%s`" % (getattr(self.client, "model", "") or "unknown"),
            "- Created: %s" % self.created,
            "- Updated: %s" % self.updated,
            "",
        ]
        if self.system:
            lines.extend(["## Custom instructions", "", config.redact(self.system), ""])
        turn = 0
        for item in self.history:
            content = config.redact(item["content"])
            if item["role"] == "user":
                turn += 1
                lines.extend(["## Turn %d" % turn, "", "**You**", "", content, ""])
            else:
                lines.extend(["**VOIDAI BOT**", "", content, ""])
        if self.last_sources:
            lines.extend(["## Sources", ""])
            for source in self.last_sources:
                if not isinstance(source, dict):
                    continue
                title = config.redact(source.get("title") or source.get("url") or "source")
                url = config.redact(source.get("url") or "")
                lines.append("- [%s](%s)" % (title, url) if url else "- %s" % title)
            lines.append("")
        return "\n".join(lines).rstrip() + "\n"
