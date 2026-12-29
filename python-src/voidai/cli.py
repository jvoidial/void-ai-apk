"""VOIDAI command line interface.

Examples:
    voidai                          # interactive session as the OS user
    voidai "explain quicksort"      # one-shot answer
    voidai --user alice --mode deep
    voidai --print-system           # show the PHB system prompt
"""

import argparse
import json
import os
import sys

from . import chat, commands, config, phb
from .llm import LLMClient, LLMError
from .sdk import VoidAIClient, VoidAIError
from .stdio import configure_stdio

from . import __version__


def _load_history(user, disabled=False):
    if disabled:
        return []
    try:
        with open(config.history_path(user), "r", encoding="utf-8") as handle:
            data = json.load(handle)
        if isinstance(data, list):
            return [
                {"role": item["role"], "content": config.redact(str(item["content"]))}
                for item in data
                if isinstance(item, dict)
                and item.get("role") in ("user", "assistant")
                and item.get("content")
            ][-2 * chat.MAX_HISTORY:]
    except (OSError, ValueError):
        pass
    return []


def _save_history(user, history, disabled=False):
    if disabled:
        return
    path = config.history_path(user)
    tmp = path.with_suffix(".tmp")
    try:
        with open(tmp, "w", encoding="utf-8") as handle:
            json.dump([
                {"role": item.get("role"), "content": config.redact(str(item.get("content", "")))}
                for item in history[-2 * chat.MAX_HISTORY:]
                if isinstance(item, dict) and item.get("role") in ("user", "assistant")
            ], handle, indent=2)
        try:
            os.chmod(tmp, 0o600)
        except OSError:
            pass
        tmp.replace(path)
    except OSError as exc:
        print("warning: could not save history: %s" % config.redact(str(exc)),
              file=sys.stderr)


def _client(args):
    return LLMClient(
        api_key=args.api_key or None,
        base_url=args.base_url or None,
        model=args.model or None,
        max_retries=args.retries,
    )


def _remote_client(args):
    return VoidAIClient(
        base_url=args.worker_url,
        gate_key=args.gate_key,
        api_key=args.supabase_token,
        model=args.model or None,
        max_retries=args.retries,
        protocol="worker",
    )


def _remote_emit(args, result, user):
    reply = config.redact(result.text)
    if args.json:
        print(json.dumps({
            "reply": reply,
            "user": user,
            "mode": result.mode,
            "model": result.model,
            "sources": config.redact_data(
                [item for item in (result.sources or []) if isinstance(item, dict)]
            ),
        }))
    else:
        print(reply)


def _remote_repl(args, user, mode, client):
    history = []
    print("VOIDAI Worker CLI - user=%s mode=%s" % (user, mode))
    print("Type @help for commands, @quit to exit.")
    while True:
        try:
            line = input("%s@%s> " % (user, mode))
        except EOFError:
            print()
            break
        except KeyboardInterrupt:
            print()
            continue

        text = line.strip()
        if not text:
            continue
        if text in ("@quit", "@exit"):
            break
        if text == "@clear":
            history.clear()
            print("history cleared")
            continue
        if text == "@history":
            if not history:
                print("no history")
            for item in history[-10:]:
                print("%s: %s" % (item["role"], config.redact(item["content"])))
            continue
        if text.startswith("@mode "):
            wanted = text[len("@mode "):].strip()
            if wanted not in phb.MODES:
                print("modes: " + ", ".join(sorted(phb.MODES)))
            else:
                mode = wanted
                print("mode set to %s" % mode)
            continue
        if text == "@help":
            print("@quit  @clear  @history  @mode MODE")
            print("Modes: " + ", ".join(sorted(phb.MODES)))
            continue

        try:
            result = client.chat(
                history + [{"role": "user", "content": text}],
                mode=mode,
                user_id=user,
            )
        except VoidAIError as exc:
            print("error: %s" % config.redact(str(exc)), file=sys.stderr)
            continue
        history.append({"role": "user", "content": config.redact(text)})
        history.append({"role": "assistant", "content": config.redact(result.text)})
        del history[:-2 * chat.MAX_HISTORY]
        print(config.redact(result.text))
    return 0


def _emit(args, reply, user, mode, model):
    reply = config.redact(reply)
    if args.json:
        print(json.dumps({"reply": reply, "user": user, "mode": mode, "model": model}))
    else:
        print(reply)


def _fail(args, message, code=2):
    message = config.redact(str(message))
    if args.json:
        print(json.dumps({"error": message}))
    else:
        print("error: " + message, file=sys.stderr)
    return code


def _build_parser():
    mode_default = config.default_mode()
    if mode_default not in phb.MODES:
        mode_default = "fast"
    parser = argparse.ArgumentParser(
        prog="voidai",
        description="VOIDAI CLI - GPT chat with the PHB human-agent basis.",
        epilog="Command groups: init, info, doctor, config, auth, gen, chat, bot, "
               "astra, models, facets, compute, weightless, archetype, health, "
               "capabilities, diagnose, api, conversations, protein, quantum, pqc, "
               "image, vision, deploy, serve, persona, phb, brain, vortex, "
               "continuity, engine, chronovisor. Run `voidai help` for details.",
    )
    parser.add_argument("prompt", nargs="*", help="prompt for a one-shot answer")
    parser.add_argument("-u", "--user", help="user id (default: $VOIDAI_USER or OS user)")
    parser.add_argument("-m", "--mode", default=mode_default, choices=sorted(phb.MODES),
                        help="answer mode (default: fast)")
    parser.add_argument("--model", help="model name (default: $OPENAI_MODEL or gpt-4o-mini)")
    parser.add_argument("--base-url", help="OpenAI-compatible base URL")
    parser.add_argument("--api-key", help="API key (default: $OPENAI_API_KEY)")
    parser.add_argument("--retries", type=int, default=1, help="retries on 429/5xx (default: 1)")
    parser.add_argument("--no-memory", action="store_true", help="do not read or write history")
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    parser.add_argument("--print-system", action="store_true", help="print the PHB system prompt and exit")
    parser.add_argument("--modes", action="store_true", help="list the answer modes and exit")
    parser.add_argument(
        "--ground",
        action="store_true",
        help="prepend local retrieval context so answers are sourced instead of recalled",
    )
    parser.add_argument("--worker-url", default=config.worker_url() or None,
                        help="use a VOIDAI Worker (or set VOIDAI_WORKER_URL)")
    parser.add_argument("--gate-key", default=config.worker_key() or None,
                        help="Worker X-VOID-KEY (or set VOIDAI_WORKER_KEY)")
    parser.add_argument("--supabase-token", default=config.supabase_token() or None,
                        help="optional Supabase access token for Worker memory (or set VOIDAI_SUPABASE_TOKEN)")
    parser.add_argument("--health", action="store_true", help="check Worker /health and exit")
    parser.add_argument("--version", action="version", version="voidai " + __version__)
    return parser


def _repl(args, user, mode, client):
    history = _load_history(user, args.no_memory)
    print("VOIDAI CLI - user=%s mode=%s model=%s" % (user, mode, client.model))
    print("Type @help for commands, @quit to exit.")
    while True:
        try:
            line = input("%s@%s> " % (user, mode))
        except EOFError:
            print()
            break
        except KeyboardInterrupt:
            print()
            continue

        text = line.strip()
        if not text:
            continue
        if text in ("@quit", "@exit"):
            break
        if text == "@clear":
            history.clear()
            _save_history(user, history, args.no_memory)
            print("history cleared")
            continue
        if text == "@history":
            if not history:
                print("no history")
            for item in history[-10:]:
                print("%s: %s" % (item["role"], config.redact(item["content"])))
            continue
        if text.startswith("@mode "):
            wanted = text[len("@mode "):].strip()
            if wanted not in phb.MODES:
                print("modes: " + ", ".join(sorted(phb.MODES)))
            else:
                mode = wanted
                print("mode set to %s" % mode)
            continue
        if text.startswith("@user "):
            user = config.sanitize_user(text[len("@user "):].strip())
            history = _load_history(user, args.no_memory)
            print("now user=%s" % user)
            continue

        try:
            reply = chat.answer(session_id=user, user_text=text, user_id=user,
                                history=history, mode=mode, client=client)
        except LLMError as exc:
            print("error: %s" % config.redact(str(exc)), file=sys.stderr)
            continue
        except ValueError as exc:
            print("error: %s" % config.redact(str(exc)), file=sys.stderr)
            continue
        _save_history(user, history, args.no_memory)
        print(config.redact(reply))
    return 0


GROUNDING_INSTRUCTION = (
    "Answer using only the context below. If the context does not contain the "
    "answer, say you do not have it instead of guessing."
)


def _apply_grounding(args, prompt):
    if not getattr(args, "ground", False) or not prompt:
        return prompt
    from . import retrieval

    return "%s\n\nContext:\n%s\n\nQuestion: %s" % (
        GROUNDING_INSTRUCTION,
        retrieval.context(prompt),
        prompt,
    )


def _run_chat(args):
    user = config.sanitize_user(args.user) if args.user else config.default_user()

    if args.modes:
        for name in sorted(phb.MODES):
            print(name)
        return 0

    if args.print_system:
        print(chat.system_prompt_for(user, args.mode))
        return 0

    if args.health:
        if not args.worker_url:
            return _fail(args, "--health requires --worker-url or VOIDAI_WORKER_URL", 2)
        try:
            data = _remote_client(args).health()
        except VoidAIError as exc:
            return _fail(args, str(exc), 3)
        print(json.dumps(config.redact_data(data), indent=2, sort_keys=True))
        return 0

    if args.worker_url:
        client = _remote_client(args)
        if args.prompt:
            prompt = " ".join(args.prompt).strip()
            prompt = _apply_grounding(args, prompt)
            try:
                result = client.chat(
                    [{"role": "user", "content": prompt}],
                    mode=args.mode,
                    user_id=user,
                )
            except VoidAIError as exc:
                return _fail(args, str(exc), 3)
            _remote_emit(args, result, user)
            return 0
        try:
            return _remote_repl(args, user, args.mode, client)
        except KeyboardInterrupt:
            print()
            return 130

    client = _client(args)

    if args.prompt:
        prompt = " ".join(args.prompt).strip()
        prompt = _apply_grounding(args, prompt)
        history = _load_history(user, args.no_memory)
        try:
            reply = chat.answer(session_id=user, user_text=prompt, user_id=user,
                                history=history, mode=args.mode, client=client)
        except LLMError as exc:
            return _fail(args, str(exc), 3)
        except ValueError as exc:
            return _fail(args, str(exc), 2)
        _save_history(user, history, args.no_memory)
        _emit(args, reply, user, args.mode, client.model)
        return 0

    if not client.configured():
        print("warning: no API key set; local commands (@help, @state, @memory, @map) still work.",
              file=sys.stderr)
    try:
        return _repl(args, user, args.mode, client)
    except KeyboardInterrupt:
        print()
        return 130


def main(argv=None):
    configure_stdio()
    args = list(sys.argv[1:] if argv is None else argv)
    if args and args[0] in commands.COMMANDS:
        return commands.run(args[0], args[1:])
    parser = _build_parser()
    return _run_chat(parser.parse_args(args))


if __name__ == "__main__":
    raise SystemExit(main())
