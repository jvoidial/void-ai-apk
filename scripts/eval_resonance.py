#!/usr/bin/env python3
"""Deterministic resonance and verifier evaluation.

Runs a fixed scenario against the local symbolic layers, prints a JSON report,
and exits nonzero if any expectation fails. No network and no model call.
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python-src"))

from voidai import continuity, resonance, verify

PROMPTS = (
    "My name is Jacob. Remember the plan: keep the thread.",
    "I prefer direct answers and concrete next steps.",
    "Remember the open loop: verify the GPT outputs before shipping.",
    "Continue the thread and keep the symbolic resonance stable.",
    "What do you remember about this project?",
)


def _score():
    return resonance.score("eval")


def main() -> int:
    old_home = os.environ.get("VOIDAI_HOME")
    with tempfile.TemporaryDirectory(prefix="voidai-eval-") as home:
        os.environ["VOIDAI_HOME"] = home
        try:
            initial = _score()
            scores = []
            for prompt in PROMPTS:
                continuity.tick(user="eval", text=prompt, reply="Kept the thread.")
                scores.append(_score()["score"])
            final = resonance.detail("eval")

            bad_secret = verify.check("Here is the key gsk_" + "a" * 30)
            checks = [
                ("initial_in_range", 0.0 <= initial["score"] <= 1.0, initial["score"]),
                ("final_in_range", 0.0 <= final["score"] <= 1.0, final["score"]),
                ("final_above_initial", final["score"] > initial["score"], {
                    "initial": initial["score"], "final": final["score"],
                }),
                ("components_bounded", all(
                    0.0 <= value <= 1.0 for value in final["components"].values()
                ), final["components"]),
                ("clean_reply_passes", verify.check("I will keep the thread.")["verdict"] == "pass", None),
                ("sentience_claim_fails", verify.check("I am conscious and I have feelings.")["verdict"] == "fail", None),
                ("superintelligence_claim_fails", verify.check("I am superintelligent.")["verdict"] == "fail", None),
                ("secret_leak_fails", bad_secret["verdict"] == "fail", None),
                ("research_needs_sources", verify.check("Answer", mode="research")["verdict"] == "warn", None),
            ]
        finally:
            if old_home is None:
                os.environ.pop("VOIDAI_HOME", None)
            else:
                os.environ["VOIDAI_HOME"] = old_home

    failed = [name for name, ok, _ in checks if not ok]
    report = {
        "ok": not failed,
        "engine": resonance.RESONANCE_VERSION,
        "turns": len(PROMPTS),
        "initial": initial,
        "scores": scores,
        "final": final,
        "checks": [
            {"name": name, "ok": bool(ok), "detail": detail}
            for name, ok, detail in checks
        ],
        "failed": failed,
        "disclosure": resonance.DISCLOSURE,
    }
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if not failed else 1


if __name__ == "__main__":
    raise SystemExit(main())
