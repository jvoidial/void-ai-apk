"""Small, reusable VOIDAI bot session.

The desktop tray app and ``voidai bot`` share this class. It keeps a bounded
conversation and sends each turn through the existing Worker/OpenAI client.
"""

from . import config, phb


DEFAULT_BOT_MODE = "research"
BOT_MODES = tuple(phb.MODES)
MAX_INPUT_CHARS = 32000
MAX_HISTORY_CHARS = 64000
MAX_TURNS = 64


class VoidBot:
    def __init__(self, client, mode=DEFAULT_BOT_MODE, user_id=None, max_turns=8):
        if mode not in BOT_MODES:
            raise ValueError("unknown bot mode: %s" % mode)
        self.client = client
        self.mode = mode
        self.user_id = config.sanitize_user(user_id)
        self.max_turns = min(MAX_TURNS, max(1, int(max_turns)))
        self.history = []

    def ask(self, text, mode=None, max_tokens=2048, temperature=0.5):
        text = (text or "").strip()
        if not text:
            raise ValueError("message is empty")
        if len(text) > MAX_INPUT_CHARS:
            raise ValueError("message exceeds %d characters" % MAX_INPUT_CHARS)
        selected = mode or self.mode
        if selected not in BOT_MODES:
            raise ValueError("unknown bot mode: %s" % selected)
        result = self.client.chat(
            self.history + [{"role": "user", "content": text}],
            mode=selected,
            user_id=self.user_id,
            max_tokens=max_tokens,
            temperature=temperature,
        )
        self.history.extend([
            {"role": "user", "content": text},
            {"role": "assistant", "content": result.text},
        ])
        self._trim_history()
        return result

    def _trim_history(self):
        del self.history[:-2 * self.max_turns]
        total = sum(len(item["content"]) for item in self.history)
        while len(self.history) > 2 and total > MAX_HISTORY_CHARS:
            total -= len(self.history[0]["content"]) + len(self.history[1]["content"])
            del self.history[:2]

    def reset(self):
        self.history.clear()

    def set_mode(self, mode):
        if mode not in BOT_MODES:
            raise ValueError("unknown bot mode: %s" % mode)
        self.mode = mode
