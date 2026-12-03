"""Small, reusable VOIDAI bot session.

The desktop tray app and ``voidai bot`` share this class. It keeps a bounded
conversation and sends each turn through the existing Worker/OpenAI client.
"""

from . import config


DEFAULT_BOT_MODE = "research"
BOT_MODES = ("fast", "research", "deep", "companion")


class VoidBot:
    def __init__(self, client, mode=DEFAULT_BOT_MODE, user_id=None, max_turns=8):
        if mode not in BOT_MODES:
            raise ValueError("unknown bot mode: %s" % mode)
        self.client = client
        self.mode = mode
        self.user_id = user_id or config.default_user()
        self.max_turns = max(1, int(max_turns))
        self.history = []

    def ask(self, text, mode=None, max_tokens=2048, temperature=0.5):
        text = (text or "").strip()
        if not text:
            raise ValueError("message is empty")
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
        del self.history[:-2 * self.max_turns]
        return result

    def reset(self):
        self.history.clear()

    def set_mode(self, mode):
        if mode not in BOT_MODES:
            raise ValueError("unknown bot mode: %s" % mode)
        self.mode = mode
