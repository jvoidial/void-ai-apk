"""VOIDAI chat pipeline.

Ties together the PHB persona, per-user memory, the knowledge graph, the
continuity engine, the code helpers and the LLM client. Both the CLI and the
HTTP servers call :func:`answer`, so behaviour stays identical everywhere.
"""

import os
import re

from . import atlas, biomed, codex, config, consciousness, continuity, earth, engine, functional_analogs, geometric, godcode_vortex, longevity, metrics, nora, phb, phb_mind, placestate, quantum, scan as knowledge_scan, synthesis, verify as verify_mod, virtualize, clock, spectrum, planet, persistence, xref, audit as audit_mod
from .code_brain import best_code_context
from .code_reasoner import (
    convert_code,
    explain_code,
    fix_code,
    generate_code,
    improve_code,
    plan_code,
)
from .jules_continuity import engine_for
from .knowledge_layer import ingest, summarize_focus, summarize_map
from .llm import LLMClient
from .memory_mesh import classify, recall, recent, store_fragment, summary
from .metacognition import self_reflect, think_steps

MAX_HISTORY = 40
MAX_MESSAGE_CHARS = 32000
MAX_CONTEXT_CHARS = 6000

DEFAULT_PREDICTION_TOPIC = (
    "the future of AI, AGI, agentic software, robotics, brain-computer interfaces, "
    "synthetic biology, energy, and quantum computing over the next one to ten years"
)

_last_answer = {}

HELP_TEXT = """VOIDAI help

General:
- @help                 : show this help menu
- @state                : show PHB circuit levels
- @memory               : show what VOIDAI remembers about you
- @history              : show the last few saved messages
- @mode fast|deep|companion|research|coder|ultra|mini|github|predict|protein|builder|geometric|mythic
                         : set the answer mode (builder is builder/simulator)
- @user USER            : switch to another local profile
- @clear                : clear this session's history
- @quit / @exit         : exit the CLI

Knowledge / continuity:
- @focus TERM           : zoom in on a concept
- @map                  : show the knowledge map
- @thread TOPIC         : show a continuity thread
- @coherence            : show the continuity overview
- @sync                 : pull PHB layers back toward their targets
- @recap                : one-line recap of the previous answer
- @predict [TOPIC]      : structured technology forecast
- @protein [TOPIC]      : benign protein engineering help
- @future               : forecast the default AI/AGI/tech outlook
- @vortex [state|evolve]: symbolic PHB God-Code Vortex packet
- @godcode or @codex    : aliases for @vortex
- @engine [status|step|explain]: one state for the PHB layers, resonance, and the Vitruvian geometry
- @geometry [status|show F|svg F|animate F|find T|adapt F|timeline|at T|scrub F|window F|predict F|replay K|unlocks]: geometric mode
- @virtualize [map|grid|find T|answer Q|explain]: map every state and mode (truth value: none)
- @synthesis QUESTION   : five-layer index, calculation, forecast, mythic, and gap report
- @mythic QUESTION      : alias for @synthesis
- @clock [status|on S|off|advance|explain]: opt-in cycle clock (off by default)
- @spectrum [strip|svg|recur|explain] [SPAN]: state to colour, and recurring states
- @planet [voxel N|layers|resonance|veil|keys SPAN|unlock KEY]: voxel shells and veil keys
- @persistence [report|dwell|peaks|entropy|thresholds] [SPAN]: dwell, prominence, entropy
- @builder [TOPIC]: scaffold a bounded, runnable 3D object simulation
- @xref [audit|cli|chat|http]: cross-reference commands, handlers, routes, docs
- @audit: recompute formulas, geometry, SVG, vitruvian, modes, continuity
- @mind [status|sync|goal TEXT]: symbolic five-axis PHB mind state
- @consciousness [status|cycle TEXT|focus|why|trace|reflect TEXT|reset]
                         : functional symbolic workspace, veil, and self-model
- @analogs [context]     : deterministic functional analog report (not sentience)
- @nora [status|checkin|name TEXT|remember TEXT|win TEXT|loop TEXT]
                         : human-touch state, check-in, and local continuity
- @quantum [bell|ghz N|maxcut|run ...]: local quantum circuit simulator
- @qkd [BITS] [eve]     : BB84 key-exchange simulation

Thinking:
- @reason TEXT          : show reasoning steps
- @reflect              : reflect on the last answer

Code:
- @code SPEC            : generate code from a spec
- @fix CODE             : fix / debug code
- @improve CODE         : refactor / improve code
- @explain CODE         : explain code
- @plan SPEC            : plan architecture / modules
- @convert LANG CODE    : convert code to a target language"""


def user_key(user_id=None, session_id=None):
    return config.sanitize_user(user_id or session_id or None)


def _command(uid, text):
    """Run a @command. Returns (handled, result)."""
    if text == "@help":
        return True, HELP_TEXT
    if text == "@state":
        return True, phb.describe(phb.load_state(uid))
    if text == "@memory":
        counts = summary(uid)
        if not counts:
            return True, "No memory stored yet."
        lines = ["Memory for %s:" % uid]
        for kind in sorted(counts):
            lines.append("  %-10s %d" % (kind, counts[kind]))
        return True, "\n".join(lines)
    if text.startswith("@focus "):
        return True, summarize_focus(text[len("@focus "):].strip(), user=uid)
    if text == "@map":
        return True, summarize_map(user=uid)
    if text.startswith("@thread "):
        return True, engine_for(uid).continuity_view(text[len("@thread "):].strip())
    if text == "@coherence":
        return True, engine_for(uid).global_coherence()
    if text in ("@sync", "@sync now"):
        state = phb.sync(phb.load_state(uid))
        phb.save_state(state, uid)
        return True, "Synced. I re-anchored the thread and kept the recent context."
    if text in ("@recap", "@recap now"):
        last = _last_answer.get(uid, "").strip()
        if not last:
            return True, "No previous answer to recap yet."
        sentence = re.split(r"(?<=[.!?])\s+", last)[0]
        if len(sentence) > 300:
            sentence = sentence[:297].rstrip() + "..."
        return True, "Recap: " + sentence
    if text in ("@vortex", "@godcode", "@codex") or text.startswith(("@vortex ", "@godcode ", "@codex ")):
        arg = text.split(" ", 1)[1].strip() if " " in text else ""
        reply = godcode_vortex.command(arg, user=uid)
        _last_answer[uid] = reply
        return True, reply
    if text in ("@synthesis", "@mythic") or text.startswith(("@synthesis ", "@mythic ")):
        arg = text.split(" ", 1)[1].strip() if " " in text else ""
        reply = synthesis.command(arg, user=uid)
        _last_answer[uid] = reply
        return True, reply
    if text == "@geometry" or text.startswith("@geometry "):
        reply = geometric.command(text[len("@geometry"):].strip(), user=uid)
        _last_answer[uid] = reply
        return True, reply
    if text == "@audit" or text.startswith("@audit "):
        reply = audit_mod.command(text[len("@audit"):].strip(), user=uid)
        _last_answer[uid] = reply
        return True, reply
    if text == "@xref" or text.startswith("@xref "):
        reply = xref.command(text[len("@xref"):].strip(), user=uid)
        _last_answer[uid] = reply
        return True, reply
    if text == "@persistence" or text.startswith("@persistence "):
        reply = persistence.command(text[len("@persistence"):].strip(), user=uid)
        _last_answer[uid] = reply
        return True, reply
    if text == "@planet" or text.startswith("@planet "):
        reply = planet.command(text[len("@planet"):].strip(), user=uid)
        _last_answer[uid] = reply
        return True, reply
    if text == "@spectrum" or text.startswith("@spectrum "):
        reply = spectrum.command(text[len("@spectrum"):].strip(), user=uid)
        _last_answer[uid] = reply
        return True, reply
    if text == "@clock" or text.startswith("@clock "):
        reply = clock.command(text[len("@clock"):].strip(), user=uid)
        _last_answer[uid] = reply
        return True, reply
    if text == "@virtualize" or text.startswith("@virtualize "):
        reply = virtualize.command(text[len("@virtualize"):].strip(), user=uid)
        _last_answer[uid] = reply
        return True, reply
    if text == "@engine" or text.startswith("@engine "):
        reply = engine.command(text[len("@engine"):].strip(), user=uid)
        _last_answer[uid] = reply
        return True, reply
    if text == "@mind" or text.startswith("@mind "):
        reply = phb_mind.command(text[len("@mind"):].strip(), user=uid)
        _last_answer[uid] = reply
        return True, reply
    if text == "@consciousness" or text.startswith("@consciousness "):
        reply = consciousness.command(text[len("@consciousness"):].strip(), user=uid)
        _last_answer[uid] = reply
        return True, reply
    if text == "@analogs" or text.startswith("@analogs "):
        arg = text[len("@analogs"):].strip().lower()
        reply = functional_analogs.context(uid) if arg == "context" else functional_analogs.text(uid)
        _last_answer[uid] = reply
        return True, reply
    if text == "@nora" or text.startswith("@nora "):
        reply = nora.command(text[len("@nora"):].strip(), user=uid)
        _last_answer[uid] = reply
        return True, reply
    if text == "@quantum" or text.startswith("@quantum "):
        reply = quantum.command(text[len("@quantum"):].strip(), user=uid)
        _last_answer[uid] = reply
        return True, reply
    if text == "@qkd" or text.startswith("@qkd "):
        arg = text[len("@qkd"):].strip() or "32"
        reply = quantum.command("bb84 " + arg, user=uid)
        _last_answer[uid] = reply
        return True, reply
    if text.startswith("@reason "):
        return True, think_steps(text[len("@reason "):].strip())
    if text == "@reflect":
        return True, self_reflect(_last_answer.get(uid, "No previous answer stored."))

    code_commands = (
        ("@code ", lambda arg: generate_code(arg, user=uid)),
        ("@fix ", lambda arg: fix_code(arg, user=uid)),
        ("@improve ", lambda arg: improve_code(arg, user=uid)),
        ("@explain ", lambda arg: explain_code(arg, user=uid)),
        ("@plan ", lambda arg: plan_code(arg, user=uid)),
    )
    for prefix, handler in code_commands:
        if text.startswith(prefix):
            reply = handler(text[len(prefix):].strip())
            _last_answer[uid] = reply
            return True, reply

    if text.startswith("@convert "):
        parts = text.split(" ", 2)
        if len(parts) < 3:
            return True, "Usage: @convert TARGET_LANG CODE"
        reply = convert_code(parts[2], parts[1], user=uid)
        _last_answer[uid] = reply
        return True, reply

    return False, None


def _memory_context(uid, user_text, kind):
    lines = []
    recent_code = recall("code", limit=3, user=uid)
    recent_ideas = recall("ideas", limit=3, user=uid)
    recent_issues = recall("issues", limit=3, user=uid)
    if recent_code:
        lines.append("Recent code:")
        lines.extend("- " + f["text"] for f in recent_code)
    if recent_ideas:
        lines.append("Recent ideas:")
        lines.extend("- " + f["text"] for f in recent_ideas)
    if recent_issues:
        lines.append("Recent issues:")
        lines.extend("- " + f["text"] for f in recent_issues)

    code_ctx = best_code_context(limit=5, user=uid)
    if code_ctx:
        lines.append("Code/math/science context:")
        lines.append(code_ctx)

    counts = summary(uid)
    if counts:
        lines.append("Memory counts: " + ", ".join("%s=%d" % item for item in sorted(counts.items())))
    if nora.has_context(uid, user_text):
        lines.append(nora.context(uid, user_text))

    graph_info = ingest(user_text, user=uid)
    topic, _ = engine_for(uid).add_voxel(graph_info["concepts"], kind, user_text)
    lines.append("Continuity topic: %s (%d items)" % (topic, len(engine_for(uid).threads[topic])))
    continuity = consciousness.continuity_note(uid)
    if continuity:
        lines.append(continuity)

    context = "\n".join(lines)
    if len(context) > MAX_CONTEXT_CHARS:
        context = context[:MAX_CONTEXT_CHARS] + "\n...[context trimmed]"
    return context


def _verify_enabled(value):
    if value is not None:
        return bool(value)
    return os.environ.get("VOIDAI_VERIFY", "").strip().lower() in ("1", "true", "yes", "on")


def answer(session_id=None, user_text="", user_id=None, history=None, mode=None, client=None, verify=None):
    """Answer one turn.

    ``history`` (optional) is a mutable list of ``{"role", "content"}`` dicts.
    When provided, the user turn and the reply are appended to it.
    """
    uid = user_key(user_id=user_id, session_id=session_id)
    try:
        clock.advance(uid)
    except Exception:
        pass
    if history is not None and not isinstance(history, list):
        raise ValueError("history must be a list")
    if mode is not None:
        mode = phb.normalize_mode(mode)
    text = str(user_text or "").strip()
    if not text:
        return ""
    if len(text) > MAX_MESSAGE_CHARS:
        raise ValueError(
            "message too long (max %d chars)" % MAX_MESSAGE_CHARS
        )

    for prefix in ("@predict", "@future"):
        if text == prefix or text.startswith(prefix + " "):
            topic = text[len(prefix):].strip() or DEFAULT_PREDICTION_TOPIC
            text = "Forecast: " + topic
            mode = "predict"
            break

    if text == "@builder" or text.startswith("@builder "):
        topic = text[len("@builder"):].strip() or "Build a bounded, runnable 3D object simulation."
        text = topic
        mode = "builder"

    if text == "@protein" or text.startswith("@protein "):
        topic = text[len("@protein"):].strip() or "Help me plan a safe, benign protein engineering workflow."
        text = topic
        mode = "protein"

    handled, result = _command(uid, text)
    if handled:
        return result

    audit = knowledge_scan.temple_audit(text, user=uid)
    if audit:
        return audit

    phb_mind.observe(text, uid)
    kind = classify(text)
    store_fragment(kind, text, user=uid)

    state = phb.load_state(uid)
    state = phb.nudge(state, text)
    phb.save_state(state, uid)

    selected_mode = mode or "fast"
    workspace = consciousness.cycle(
        text, user=uid, mode=selected_mode, phb_state=state,
        nora_state=nora.load(uid), memory_items=recent(uid, limit=3),
        goal=phb_mind.load(uid)["goal"],
    )
    context = _memory_context(uid, text, kind)
    messages = [{"role": "system", "content": phb.system_prompt(selected_mode, state=state)}]
    continuity_context = continuity.context(uid, text)
    if continuity_context:
        messages.append({"role": "system", "content": continuity_context})
    place_context = placestate.context(text)
    if place_context:
        messages.append({"role": "system", "content": place_context})
    codex_context = codex.context(text)
    if codex_context:
        messages.append({"role": "system", "content": codex_context})
    atlas_context = atlas.context(text)
    if atlas_context:
        messages.append({"role": "system", "content": atlas_context})
    earth_context = earth.context(text)
    if earth_context:
        messages.append({"role": "system", "content": earth_context})
    biomed_context = biomed.context(text)
    if biomed_context:
        messages.append({"role": "system", "content": biomed_context})
    metrics_context = metrics.context(text)
    if metrics_context:
        messages.append({"role": "system", "content": metrics_context})
    longevity_context = longevity.context(text)
    if longevity_context:
        messages.append({"role": "system", "content": longevity_context})
    scan_context = knowledge_scan.context(text, user=uid)
    if scan_context:
        messages.append({"role": "system", "content": scan_context})
    if context:
        messages.append({"role": "system", "content": "INTERNAL CONTEXT (do not quote verbatim):\n" + context})
    if consciousness.wants_detail(text):
        messages.append({"role": "system", "content": consciousness.detail(
            uid, phb_state=state, mode=selected_mode, snapshot=workspace,
        )})
    if history:
        for item in history[-MAX_HISTORY:]:
            if not isinstance(item, dict):
                continue
            if item.get("role") in ("user", "assistant") and item.get("content"):
                messages.append({"role": item["role"], "content": str(item["content"])})
    messages.append({"role": "user", "content": text})

    if selected_mode == "mythic":
        # Mythic is the deterministic five-layer report. It never needs a provider.
        reply = synthesis.text(synthesis.report(text, user=uid))
    else:
        temperature = 0.4 if selected_mode == "predict" else 0.6
        llm = client or LLMClient()
        reply = llm.chat(messages, max_tokens=4096, temperature=temperature)
        if _verify_enabled(verify):
            report = verify_mod.check(reply, prompt=text, mode=selected_mode)
            if not report["ok"]:
                messages.append({"role": "system", "content": verify_mod.revision_block(report)})
                reply = llm.chat(messages, max_tokens=4096, temperature=temperature)
    _last_answer[uid] = reply
    nora.observe(text, reply, uid)
    consciousness.reflect(reply, user=uid)

    # Post-turn reflection: strengthen narrative continuity and rebalance layers.
    phb_state = phb.reflect(state, text, reply)
    phb.save_state(phb_state, uid)
    continuity.record(
        user=uid,
        text=text,
        reply=reply,
        mode=selected_mode,
        phb_state=phb_state,
        snapshot=consciousness.snapshot(uid),
        nora_state=nora.load(uid),
    )

    if history is not None:
        history.append({"role": "user", "content": text})
        history.append({"role": "assistant", "content": reply})
        del history[:-2 * MAX_HISTORY]

    return reply


def system_prompt_for(user_id=None, mode="fast"):
    uid = user_key(user_id=user_id)
    prompt = phb.system_prompt(mode=mode, state=phb.load_state(uid))
    return prompt
