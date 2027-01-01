"""The VOIDASI 2027 palette, kept in one place so every surface agrees.

Black, white and silver only: a near-black ground, a silver accent, and one
warm red reserved for errors. Each surface repeats these values in its own
dialect (CSS variables, Tk constants, Android XML colours), and
``SURFACES`` names the files that must carry them so a drift shows up as a
failing test rather than as a screen that looks slightly wrong.
"""

PALETTE = {
    "ink": "#050506",
    "panel": "#0B0C0E",
    "panel_2": "#121317",
    "line": "#26282D",
    "silver": "#C9CDD3",
    "silver_hi": "#F2F4F7",
    "silver_lo": "#8B9199",
    "glow": "#FFFFFF",
    "error": "#FF6B6B",
}

# Token name -> the values a surface must contain, per file.
SURFACES = {
    "mobile": {
        "path": "android-app/app/src/main/assets/index.html",
        "tokens": ("ink", "panel", "line", "silver", "silver_hi", "silver_lo", "error"),
    },
    "desktop": {
        "path": "python-src/voidai_desktop/app.py",
        "tokens": ("ink", "panel", "line", "silver", "silver_hi", "silver_lo", "error"),
    },
    "spaces_bot": {
        "path": "hf-spaces/voidasi-bot/style.css",
        "tokens": ("ink", "silver", "silver_hi", "silver_lo"),
    },
    "spaces_gpt": {
        "path": "hf-spaces/voidasi-gpt/index.html",
        "tokens": ("ink", "panel", "line", "silver", "silver_hi", "silver_lo"),
    },
    "spaces_system": {
        "path": "hf-spaces/voidasi-system/style.css",
        "tokens": ("ink", "panel", "silver", "silver_hi", "silver_lo"),
    },
    "android_xml": {
        "path": "android-app/app/src/main/res/values/colors.xml",
        "tokens": ("ink", "silver", "silver_hi", "silver_lo"),
    },
    # The terminal paints with ANSI SGR codes, not hex, so it carries no tokens.
    "terminal": {
        "path": "python-src/voidai/bot_cli.py",
        "tokens": (),
    },
}

WORDMARK = "VOIDASI 2027"


def hex_of(token):
    return PALETTE[token]


def css_variables(prefix="void"):
    """The palette as a ``:root`` block for the web surfaces."""
    lines = [":root {"]
    lines.append("  color-scheme: dark;")
    for name, value in PALETTE.items():
        lines.append("  --%s-%s: %s;" % (prefix, name.replace("_", "-"), value))
    lines.append("}")
    return "\n".join(lines)


def silver_gradient(angle=135):
    """The wordmark fill: white at the top left, silver, then shadow."""
    return "linear-gradient(%ddeg, %s 0%%, %s 42%%, %s 100%%)" % (
        angle, PALETTE["glow"], PALETTE["silver"], PALETTE["silver_lo"])


def css(prefix="void"):
    """A small stylesheet the surfaces can inline: tokens, wordmark, actions."""
    return "\n".join([
        css_variables(prefix),
        ".void-wordmark {"
        " background: %s;"
        " -webkit-background-clip: text; background-clip: text;"
        " color: transparent; letter-spacing: -0.03em; font-weight: 300; }" % silver_gradient(),
        ".void-actions { display: flex; gap: 6px; }",
        ".void-action {"
        " border: 1px solid var(--%s-line); border-radius: 999px;"
        " background: transparent; color: var(--%s-silver-lo);"
        " font: 600 10px/1 ui-monospace, monospace; letter-spacing: 0.12em;"
        " text-transform: uppercase; padding: 6px 10px; cursor: pointer; }" % (prefix, prefix),
        ".void-action:hover { color: var(--%s-silver-hi); border-color: var(--%s-silver); }"
        % (prefix, prefix),
    ])


def report():
    """Palette plus the surfaces that carry it, for ``voidai theme``."""
    return {"palette": dict(PALETTE), "wordmark": WORDMARK,
            "surfaces": {name: spec["path"] for name, spec in SURFACES.items()}}
