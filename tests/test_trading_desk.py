"""Shared UI checks for the VOIDASI LOGIC paper Trading Desk."""

import os
import unittest

from voidai import features

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def read(relative):
    with open(os.path.join(ROOT, relative), encoding="utf-8") as handle:
        return handle.read()


class TradingDeskTests(unittest.TestCase):
    def setUp(self):
        self.html = read("android-app/app/src/main/assets/index.html")

    def test_trading_desk_is_wired_into_the_shared_ui(self):
        for marker in (
            'data-va-tool="trading"',
            'data-va-action="trading"',
            "window.voidaiOpenTradingDesk = open;",
            "trading-desk-modal",
            "voidai_trading_desk_v1",
            "MARKETS",
            "PAPER DESK",
            "BOT DESKS",
            "ADD BOT DESK",
            "RUN BOT TICK",
        ):
            self.assertIn(marker, self.html)

    def test_trading_desk_commands_and_bot_ops_entry(self):
        for marker in (
            "var tradingCmd = text.match",
            "window.voidaiOpenTradingDesk(tradingTab, tradingSymbol)",
            'id="bo-trading"',
            "window.voidaiOpenTradingDesk('bots')",
        ):
            self.assertIn(marker, self.html)

    def test_trading_desk_is_paper_only_and_has_no_exchange_credentials(self):
        self.assertIn("Paper-only trading desk", self.html)
        self.assertIn("no exchange connection", self.html)
        self.assertIn("no real funds", self.html)
        self.assertIn("financial advice", self.html)
        self.assertNotIn("apiKey", self.html)
        self.assertNotIn("privateKey", self.html)

    def test_voidasi_bot_brand_uses_logic(self):
        self.assertIn("VOIDASI LOGIC", self.html)
        self.assertIn("Ask VOIDASI LOGIC anything", self.html)
        self.assertNotIn("VOIDASI GROK", self.html)
        self.assertNotIn("va-grok-", self.html)

    def test_feature_manifest_includes_trading_desk(self):
        names = {name for name, _detail in features.FEATURES}
        self.assertIn("Trading Desk", names)
        self.assertIn("Real-money trading, exchange API keys, withdrawals, or financial advice",
                      features.NOT_INCLUDED)


if __name__ == "__main__":
    unittest.main(verbosity=2)
