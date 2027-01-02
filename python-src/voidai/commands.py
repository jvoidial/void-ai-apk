"""Void-style command groups for the VOIDAI CLI.

The legacy ``voidai "prompt"`` interface stays available. These commands add
the grouped, agent-friendly surface used by modern deployment CLIs.
"""

import argparse
import base64
import hashlib
import json
import os
import shutil
import subprocess
import re
import sys
from pathlib import Path

from . import (
    __version__, archetypes, asi, astra, atlas, atlas_expand, awakening, biomed, books, build_plan, audit as audit_mod, calibration, chronovisor, clock, codehelp, codex, coherence, discover, config, consciousness, persistence, planet, readiness, spectrum, versions, virtualize, xref,
    accelerate, compress, compute, continuity, curriculum, earth, engine, facets, geometric, functional_analogs, github_auth, glp, gptcheck, hardware, knowledge, knowledge_packs, layers, longevity, mathlab, medical, metrics, mindscape, netsec, node, ownmodel, persona, phb, phb_mind, physics, placestate, predict, production, signin,
    geometry, godcode_vortex, magic, markov, providers, pseudoscience, pqc, quantum, resonance, retrieval, sacred, scholarship, science,
    isotopes, states_of_matter, synthesis, nuclear, geomagnetic, chemistry, poly, virology,
    scan as knowledge_scan, scan_notes, substrate, symbolic, telemetry, thresholds,
    release_audit, theory, trainer, understanding, verify, weightless, features,
)
from .bot import load_attachment
from .models import IMAGE_MODELS, catalog as model_catalog
from .sdk import VoidAIClient, VoidAIError

ROOT = Path(__file__).resolve().parents[2]
PROJECT_FILE = "voidai.json"
CONFIG_KEYS = {
    "model", "mode", "user", "worker_url", "gate_key", "supabase_token",
    "astra_url", "astra_key", "astra_model",
}

HELP = """VOIDAI CLI

Usage:
  voidai [prompt]                    legacy one-shot chat
  voidai                            legacy interactive session
  voidai <command> [options]

Project:
  init [dir]                        scaffold a VOIDAI client project
  info [--json]                     show package, config, and project info
  doctor [--online] [--json]        check local tools and Worker connectivity
  config path|show|set|unset        manage the user-level config
  auth login|status|logout          save Worker and Supabase credentials
  auth signin [--no-browser]        GitHub sign-in in the browser; saves the session
  auth github [--client-id ID]      GitHub OAuth device-flow login (code in browser)
  gen mode|client                   list modes or generate a client file
  models [--json]                   list modes, image models, and routing
  facets list|check PATH|coverage|build|plan  capability facets, dataset provenance, and training plan
  train doctor|plan|check-data|run|publish  training readiness, cost plan, and dataset gate
  release audit [--tag T]          verify a release against its signed manifest
  compute plan|estimate|corpora|grants  training budget, open corpora, and credit programs
  accelerate plan|roofline|fit         inference roofline, quantisation fit, and speculative ceiling
  compress plan|quant|rank            size at every quant level, low-rank, and pruning
  weightless plan|check|train|replay|quantum  no-weight symbolic calibration and replay
  glp inspect|validate|plan [VECTOR]    audit a GLP runtime steering vector
  archetype list|show|QUERY            bounded symbolic archetypes, including Jesus Christ 0.1
  synthesis QUESTION [--json]        five-layer INDEX/CALCULATION/FORECAST/MYTHIC/GAP report across scan, atlas, predict, and geometry
  mythic QUESTION [--json]           alias for synthesis

Worker:
  chat [prompt]                     chat through the Worker or OpenAI-compatible API
  bot [prompt]                      persistent research bot with source output
  astra [status|chat|serve|doctor]  VOIDAI Astra profile, chat, and local API
  health                            GET /health
  capabilities                      GET /capabilities
  diagnose                          GET /diagnose
  brain [parts]                     live PHB brain state, or the brain-parts index
  vortex [--seed S]                 GET /vortex (symbolic Vortex snapshot)
  symbolic [cmd] [text]             unified symbolic protocol (open, find, define, universe, atlas, predict, vortex, geometry, classify, terms)
  consciousness [status|cycle|zero|unlock|smoke|primes|concepts]  local symbolic consciousness 0.1 layer
  analogs [--json] [--context]      deterministic functional analog report (not sentience)
  api PATH [--method] [--data]      call any Worker path
  conversations list|save|delete    archived conversation operations
  protein status|fold|design[-llm]  protein studio operations
  image PROMPT --out FILE           generate an image
  vision IMAGE --prompt TEXT        describe a local image
  quantum bell|ghz|bb84|maxcut|run  local statevector circuits, BB84, QAOA
  pqc status|keygen|sign|verify     ML-DSA-65 and ML-KEM-768 tooling

Science:
  physics list|show|solve           deterministic SI physics calculator
  medical triage|bmi|bsa             safety-first triage and body metrics (not diagnosis)
  biomed [QUERY|audit]              bounded blood, DNA, virus, disease, and cure reference
  states [QUERY]                    states-of-matter index (bounded; not a complete list)
  isotopes [QUERY|weights]          isotope index and standard atomic weights; tritium is 3H
  nuclear                           atomic levels, binding energy, fusion and fission Q-values
  geomagnetic                       dipole field, dip, L-shell, gyrofrequency, Schumann cavity
  chemistry [mass|balance|gas|ph|gibbs|scan]  formulas, balancing, gases, pH, free energy
  poly [add|mul|div|gcd|deriv|integ|eval|roots]  exact rational polynomial algebra
  virology [herd|growth|moi|decay|translate|revcomp|codons]  epidemic and viral arithmetic
  features                          the feature set shared by every surface
  modes [--json]                    the PHB response modes and what each one does
  discover QUERY|--index|--state|--all [--limit N] [--source S] [--local]  discovery, state, geometry, PHB, vortex, and atlas report

Mind Lab:
  math evaluate|solve_linear|solve_quadratic|stats|matrix...  safe deterministic math
  science constants|convert|molar|ph|orbit|dna...             deterministic science reference
  markov stationary|simulate|entropy MATRIX                  deterministic Markov-chain arithmetic
  understand TEXT                                            domain, intent, entities, and plan
  predict brief|magic|surfaces|template|new|list|resolve|score  domain-aware brief, magic timeline, surfaces, ledger
  chronovisor timeline|scenarios|map|ledger                  symbolic timeline and state map (not past-viewing)
  virtualize map|grid|find|answer|explain                    map every state and mode (truth value: none)
  telemetry [--json] [--reset]                               bounded local metrics
  layers [--json]                                            hidden-layer inspector
  code outline|lint|scaffold|error|json|regex                static code helper (no execution)
  curriculum list|show|search                                A-level and beyond topic reference
  boundary CLAIM                                             alchemy/magic/astrology non-science classifier
  coherence [--json]                                       cross-surface engine, atlas, geometry, mode, and persona audit
  readiness [--json] [--tests]                             full-system wiring, preview, data, and production readiness audit
  persona [--json]                                           Alice identity, sentience boundary, and builder text
  phb [--json]                                               PHB human-agent basis, layer values, circuits, and modes
  continuity [state|detail|tick|context|reset]               local symbolic continuity engine
  resonance [state|detail]                                   local symbolic resonance diagnostic
  verify [TEXT] [--file] [--mode]                            deterministic reply checks
  calibrate [--top N]                                        symbolic KPI calibration sweep
  threshold state|embryo|vitruvian|k                         symbolic veil/decay/k-index model (not sentience)
  theory [--json]                                           audit KPI/geometry/veil/decay claims
  knowledge [QUERY|tree|audit|coverage] [--domain D] [--json]  Wikipedia-linked reference index
  sacred [QUERY|audit|coverage|keys|keyaudit] [--category C] [--json]  temples, sacred sites, and magic history (bounded)
  places [list|audit|state QUERY|dossier QUERY] [--json]      symbolic coherence/energy/voxel/light place states (not measurement)
  codex [scan|audit|QUERY] [--json]                          Houdini, Da Vinci, Jesus, DNA, scroll, and book layer scan (bounded)
  atlas read|add|remove|custom|expansion|index [all]|scan|audit|words|word WORD|QUERY  full atlas read, custom entries, derived layers/geometry/modes, atlas index
  substrate [scan|audit|QUERY] [--json]                     symbolic resonance, voxels, energy, detrium, k-index, gravity, matter, DNA/RNA
  earth [scan|audit|temples|QUERY] [--json]                 continents, oceans, regions, Earth systems, sacred sites, temple key audit
  metrics [keys|audit|index|QUERY] [--json]                coherence, persistence, energy, veil, voxels, thresholds, decay, k-index, mode index
  longevity [scan|audit|QUERY] [--json]                    longevity, aging, immortality, resurrection, historical Jesus
  scan [all|temples|portals|geometry|schumann|shadow|topics|audit] [--json]
  scan notes [list|add|remove|audit] ...                   add local place/topic notes over time
  mindmap [QUERY|audit|coverage|map] [--category C] [--json]  brain, consciousness, and symbolic map (not sentience)
  books [QUERY|audit|coverage] [--domain D] [--json]         classic book catalog and links
  retrieve QUERY [--limit N] [--context] [--json]            local knowledge/book/curriculum context
  packs [QUERY|coverage|audit] [--limit N] [--pack ID] [--json]  math, CS, science, paper, patent, and boundary packs
  papers QUERY [--source openalex|arxiv|pubmed|crossref] [--limit N] [--json]  live scholarly metadata search
  patents QUERY [--limit N] [--json]                        local patent catalog plus optional live USPTO ODP
  academics QUERY [--limit N] [--json]                      science and academic reference catalog
  claims QUERY [--limit N] [--json]                         pseudoscience and rejected-claim boundary catalog (alias: pseudoscience)
  magic [QUERY] [--limit N] [--json]                         bounded Kabbalah and world magic timeline (alias: magics)
  gpt [--json] [--require-torch] [--no-smoke]                VOIDASI GPT readiness check
  own-model status|dataset|train|serve|eval|ondevice|manifest|hardware|fit  full GPT basis: QLoRA, vLLM, and on-device
  node probe|submit|status|manifest [--endpoint URL]            drive a compute node on another device
  build plan|dispatch|publish                                   plan a full build, run it on a GPU node, publish it
  providers status [--json]                                     which external services this machine can reach
  engine [status|step|explain] [--json]                     one state for layers, resonance, and the Vitruvian geometry
  help                                                       print this help
  geometric [status|show F|svg F|animate F|find T|adapt F|unlocks|explain]  geometric mode: build, search, adapt, unlock shapes
  virtualize [map|grid|find|answer|explain]                  map states and modes; aliases: virtualise, vmap
  clock status|on [SECONDS]|off|advance|explain              opt-in cycle clock (off by default)
  spectrum strip|svg|recur|explain [SPAN]                    state to colour, and recurring states
  planet voxel N|layers|resonance|veil|keys SPAN|unlock KEY     voxel shells, reference modes, veil keys
  persistence report|dwell|peaks|entropy|thresholds [SPAN]      dwell times, prominence, entropy, thresholds
  versions audit|explain                                     every version string, and whether tracks agree
  xref audit|data|cli|chat|http|explain                     cross-reference CLI, chat, routes, docs, tests, data indexes, KPI
  audit audit|explain                                        recompute formulas, geometry, SVG, vitruvian, modes
  geometry scan|audit|schumann|show ID                          the geometry atlas and its audit
  asi [audit|plan] [--json]                                  capability audit and upgrade plan (not ASI)
  awaken [--cycles N] [--seed S] [--test] [--json]            bounded symbolic awakening test (not sentience)

Build:
  deploy worker|android|ios         build or deploy a target
  serve                             run the local HTTP server

Run `voidai <command> --help` for command flags.
"""


def _add_connection(parser, model=False):
    parser.add_argument("--worker-url", default=None,
                        help="Worker URL (default: $VOIDAI_WORKER_URL or config)")
    parser.add_argument("--gate-key", default=None,
                        help="Worker X-VOID-KEY (default: $VOIDAI_WORKER_KEY or config)")
    parser.add_argument("--supabase-token", default=None,
                        help="optional Supabase token for Worker memory")
    if model:
        parser.add_argument("--model", default=None, help="model name")
    parser.add_argument("--json", action="store_true", help="machine-readable output")


def _client(args, require_worker=False):
    worker = getattr(args, "worker_url", None) or config.worker_url()
    if require_worker and not worker:
        raise ValueError("a Worker URL is required; run `voidai auth login` or pass --worker-url")
    if worker:
        api_key = getattr(args, "supabase_token", None) or config.supabase_token()
    else:
        api_key = config.api_key()
    gate_key = getattr(args, "gate_key", None)
    if not gate_key and worker:
        gate_key = config.worker_key()
    return VoidAIClient(
        base_url=worker or config.base_url(),
        gate_key=gate_key or None,
        api_key=api_key or None,
        model=getattr(args, "model", None) or config.model(),
        protocol="worker" if worker else "openai",
    )


def _emit(args, data, text=None):
    if getattr(args, "json", False):
        print(json.dumps(data, indent=2, sort_keys=True, ensure_ascii=False))
    elif text is not None:
        print(text)
    else:
        print(json.dumps(data, indent=2, sort_keys=True, ensure_ascii=False))


def _fail(args, message, code=2):
    if getattr(args, "json", False):
        print(json.dumps({"error": config.redact(str(message))}, ensure_ascii=False))
    else:
        print("error: " + config.redact(str(message)), file=sys.stderr)
    return code


def _read_json(path):
    with open(path, "r", encoding="utf-8") as handle:
        return json.load(handle)


def _write_text(path, text, force=False):
    target = Path(path)
    if target.exists() and not force:
        raise ValueError("%s already exists; use --force" % target)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")
    return target


def cmd_chat(argv):
    from . import cli
    parser = cli._build_parser()
    parser.prog = "voidai chat"
    args = parser.parse_args(argv)
    return cli._run_chat(args)


def cmd_bot(argv):
    from .bot_cli import main as bot_main
    return bot_main(argv)


def cmd_models(argv):
    parser = argparse.ArgumentParser(
        prog="voidai models", description="List chat modes, image models, and routing."
    )
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    data = model_catalog()
    text = "\n".join([
        "CHAT MODES: " + ", ".join(data["chat_modes"]),
        "BOT MODES: " + ", ".join(data["bot_modes"]),
        "IMAGE MODELS: " + ", ".join(data["image_models"]),
        "PRIMARY: " + data["routing"]["primary"] + " via Groq",
        "FALLBACKS: " + ", ".join(data["routing"]["fallbacks"]),
        "CONSENSUS: " + ", ".join(data["routing"]["consensus"]),
        "ASTRA: " + ", ".join(data["astra"]["models"]) + " (" + data["astra"]["full_weights"] + ")",
        "PREMIUM: " + ", ".join(data["premium"]["models"]) +
        " (opt-in API access; no weights)",
        "VISION: Groq -> OpenRouter -> Gemini -> Workers AI",
    ])
    _emit(args, data, text)
    return 0


def cmd_facets(argv):
    parser = argparse.ArgumentParser(
        prog="voidai facets",
        description="Capability facets, dataset provenance, and the VOIDASI training plan.",
    )
    sub = parser.add_subparsers(dest="action")
    list_parser = sub.add_parser("list", help="list facets")
    list_parser.add_argument("--json", action="store_true")
    check = sub.add_parser("check", help="validate a JSONL or JSON dataset")
    check.add_argument("path")
    check.add_argument("--strict", action="store_true",
                       help="require facet labels, provenance, and the closed-model attestation")
    check.add_argument("--json", action="store_true")
    plan_parser = sub.add_parser("plan", help="show the open-weight training plan")
    plan_parser.add_argument("--json", action="store_true")
    coverage_parser = sub.add_parser("coverage", help="report facet, mode, geometry, and persona coverage")
    coverage_parser.add_argument("paths", nargs="+")
    coverage_parser.add_argument("--json", action="store_true")
    build_parser = sub.add_parser("build", help="add generated rows for every uncovered facet, mode, and geometry")
    build_parser.add_argument("--source", default="training/data/v2")
    build_parser.add_argument("--out", default="training/data/v3")
    build_parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    action = args.action or "list"
    if action == "coverage":
        records = []
        for path in args.paths:
            records.extend(facets.load_dataset(path))
        data = facets.coverage(records)
        _emit(args, data, facets.text_coverage(data))
        return 0 if not (data["facets"]["missing"] or data["modes"]["missing"]
                         or data["geometry"]["missing"]) else 1
    if action == "build":
        source, out = Path(args.source), Path(args.out)
        missing = [str(source / name) for name in ("train.jsonl", "val.jsonl")
                   if not (source / name).is_file()]
        if missing:
            print(
                "no source dataset: %s\n"
                "Build one first: `voidai facets plan` for the plan, then write rows and "
                "check them with `voidai facets coverage PATH`." % ", ".join(missing),
                file=sys.stderr,
            )
            return 1
        train = facets.load_dataset(source / "train.jsonl")
        val = facets.load_dataset(source / "val.jsonl")
        persona = facets.current_persona()
        restamped = facets.restamp_system(train + val, persona=persona)
        generated = facets.expand(train, persona=persona)
        stamped = facets.relabel_persona(train + val)
        rows = train + generated
        errors = [problem for row in rows for problem in facets.validate_record(row, strict=True)[0]]
        if errors:
            print("refusing to write: %d invalid rows, first: %s" % (len(errors), errors[0]), file=sys.stderr)
            return 1
        out.mkdir(parents=True, exist_ok=True)
        for name, items in (("train", rows), ("val", val)):
            with (out / (name + ".jsonl")).open("w", encoding="utf-8") as handle:
                for row in items:
                    handle.write(json.dumps(row, ensure_ascii=False) + "\n")
        report = facets.coverage(rows)
        report["generated"] = len(generated)
        report["persona_relabelled"] = stamped
        report["system_prompt_restamped"] = restamped
        report["source"] = str(source)
        (out / "coverage.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        _emit(args, report, facets.text_coverage(report))
        return 0
    if action == "check":
        report = facets.validate_dataset(args.path, strict=args.strict)
        _emit(args, report, facets.text(report))
        return 0 if report["ok"] else 1
    if action == "plan":
        data = facets.plan()
        _emit(args, data, facets.text_plan())
        return 0
    data = facets.manifest()
    _emit(args, data, facets.text_manifest())
    return 0


def cmd_compress(argv):
    parser = argparse.ArgumentParser(
        prog="voidai compress",
        description="Size at every quantisation level, plus low-rank and pruning.",
    )
    parser.add_argument("--params-b", type=float, help="parameters in billions (same as `plan`)")
    parser.add_argument("--dim", type=int, default=4096)
    parser.add_argument("--rank", type=int, default=256)
    parser.add_argument("--sparsity", type=float, default=0.5)
    parser.add_argument("--json", action="store_true")
    sub = parser.add_subparsers(dest="action")
    plan_parser = sub.add_parser("plan", help="full compression table")
    plan_parser.add_argument("--params-b", type=float, required=True)
    plan_parser.add_argument("--dim", type=int, default=4096)
    plan_parser.add_argument("--rank", type=int, default=256)
    plan_parser.add_argument("--sparsity", type=float, default=0.5)
    plan_parser.add_argument("--json", action="store_true")
    quant_parser = sub.add_parser("quant", help="quantisation table only")
    quant_parser.add_argument("--params-b", type=float, required=True)
    quant_parser.add_argument("--json", action="store_true")
    rank_parser = sub.add_parser("rank", help="low-rank factorisation ratio")
    rank_parser.add_argument("--dim", type=int, required=True)
    rank_parser.add_argument("--rank", type=int, required=True)
    rank_parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    action = args.action or "plan"
    if action == "quant":
        rows = compress.quant_table(args.params_b)
        if args.json:
            print(json.dumps(rows, indent=2))
        else:
            for row in rows:
                print("%-9s %6.2f GB %9.1f%% %8.1f%%"
                      % (row["quant"], row["gb"], row["pct_of_baseline"], row["saved_pct"]))
            print("- " + compress.DISCLOSURE)
        return 0
    if action == "rank":
        result = compress.low_rank(args.dim, args.rank)
        print(json.dumps(result, indent=2) if args.json else
              "%dx%d at rank %d -> %.1f%% of the original"
              % (result["dim"], result["dim"], result["rank"], result["pct_of_original"]))
        return 0
    if args.params_b is None:
        parser.print_help()
        return 2
    result = compress.plan(args.params_b, args.dim, args.rank, args.sparsity)
    print(json.dumps(result, indent=2) if args.json else compress.text_plan(result))
    return 0


def cmd_accelerate(argv):
    parser = argparse.ArgumentParser(
        prog="voidai accelerate",
        description="Plan inference throughput from bandwidth, compute, and quantisation.",
    )
    parser.add_argument("--json", action="store_true")
    sub = parser.add_subparsers(dest="action")
    plan_parser = sub.add_parser("plan", help="compare the common inference lanes")
    plan_parser.add_argument("--json", action="store_true")
    roof_parser = sub.add_parser("roofline", help="plan one model on one device")
    roof_parser.add_argument("--model", required=True,
                             choices=[item["id"] for item in accelerate.MODELS])
    roof_parser.add_argument("--quant", default="q4_k_m",
                             choices=sorted(accelerate.QUANT_BITS))
    roof_parser.add_argument("--hardware", required=True,
                             choices=[item["id"] for item in accelerate.HARDWARE])
    roof_parser.add_argument("--seq", type=int, default=4096)
    roof_parser.add_argument("--batch", type=int, default=1)
    roof_parser.add_argument("--acceptance", type=float, default=0.0,
                             help="speculative decoding acceptance rate, 0-0.99")
    roof_parser.add_argument("--draft-len", type=int, default=0)
    roof_parser.add_argument("--json", action="store_true")
    fit_parser = sub.add_parser("fit", help="does it fit in device memory")
    fit_parser.add_argument("--model", required=True,
                            choices=[item["id"] for item in accelerate.MODELS])
    fit_parser.add_argument("--quant", default="q4_k_m",
                            choices=sorted(accelerate.QUANT_BITS))
    fit_parser.add_argument("--hardware", required=True,
                            choices=[item["id"] for item in accelerate.HARDWARE])
    fit_parser.add_argument("--seq", type=int, default=4096)
    fit_parser.add_argument("--batch", type=int, default=1)
    fit_parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    action = args.action or "plan"
    if action == "roofline":
        result = accelerate.roofline(
            args.model, args.quant, args.hardware, seq=args.seq, batch=args.batch,
            acceptance=args.acceptance, draft_len=args.draft_len,
        )
        print(json.dumps(result, indent=2) if args.json else accelerate.text_roofline(result))
        return 0
    if action == "fit":
        result = accelerate.fit(args.model, args.quant, args.hardware,
                                seq=args.seq, batch=args.batch)
        if args.json:
            print(json.dumps(result, indent=2))
        else:
            print("%s %s on %s: %.2f GB of %.1f GB -> %s"
                  % (result["model"], result["quant"], result["hardware"],
                     result["total_gb"], result["capacity_gb"],
                     "fits" if result["fits"] else
                     "does not fit (%.2f GB over)" % result["overflow_gb"]))
            print("- " + result["disclosure"])
        return 0
    if args.json:
        print(json.dumps(accelerate.plan(), indent=2))
    else:
        print(accelerate.text_plan())
    return 0


def cmd_compute(argv):
    parser = argparse.ArgumentParser(
        prog="voidai compute",
        description="Estimate training compute, compare corpora, and list grants.",
    )
    sub = parser.add_subparsers(dest="action")
    plan_parser = sub.add_parser("plan", help="show the 0.1B-70B training tiers")
    plan_parser.add_argument("--json", action="store_true")
    estimate_parser = sub.add_parser("estimate", help="estimate one training run")
    estimate_parser.add_argument("--params-b", type=float, required=True,
                                 help="active parameters in billions")
    estimate_parser.add_argument("--tokens-b", type=float, required=True,
                                 help="training tokens in billions")
    estimate_parser.add_argument("--mode", default="pretrain",
                                 choices=sorted(compute.MODE_FACTORS))
    estimate_parser.add_argument("--gpu", default="h100",
                                 choices=[item["id"] for item in compute.GPU_CATALOG])
    estimate_parser.add_argument("--mfu", type=float, default=0.35)
    estimate_parser.add_argument("--overhead", type=float, default=2.5)
    estimate_parser.add_argument("--json", action="store_true")
    corpora_parser = sub.add_parser("corpora", help="list open training corpora")
    corpora_parser.add_argument("--json", action="store_true")
    grants_parser = sub.add_parser("grants", help="list free tiers and credit programs")
    grants_parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    action = args.action or "plan"
    if action == "estimate":
        item = compute.estimate(
            args.params_b,
            args.tokens_b,
            mode=args.mode,
            gpu_id=args.gpu,
            mfu=args.mfu,
            overhead=args.overhead,
        )
        _emit(args, item, compute.text_estimate(item))
        return 0
    if action == "corpora":
        data = {"corpora": [dict(item) for item in compute.CORPUS_CATALOG]}
        _emit(args, data, compute.text_corpora())
        return 0
    if action == "grants":
        data = {"grants": [dict(item) for item in compute.GRANTS]}
        _emit(args, data, compute.text_grants())
        return 0
    data = {"tiers": compute.recommended_tiers()}
    _emit(args, data, compute.text_plan())
    return 0


def cmd_weightless(argv):
    parser = argparse.ArgumentParser(
        prog="voidai weightless",
        description="Calibrate and replay the symbolic layer without neural weights.",
    )
    sub = parser.add_subparsers(dest="action")
    plan_parser = sub.add_parser("plan", help="show the weightless calibration plan")
    plan_parser.add_argument("--json", action="store_true")
    check = sub.add_parser("check", help="validate a JSONL or JSON example set")
    check.add_argument("path")
    check.add_argument("--json", action="store_true")
    train = sub.add_parser("train", help="grid-search veil and energy thresholds")
    train.add_argument("path")
    train.add_argument("--out", default="", help="write the calibration JSON and SHA-256 sidecar")
    train.add_argument("--sequence", action="store_true", help="carry memory across examples")
    train.add_argument("--json", action="store_true")
    replay_parser = sub.add_parser("replay", help="replay examples with fixed or calibrated thresholds")
    replay_parser.add_argument("path")
    replay_parser.add_argument("--calibration", default="", help="calibration JSON from `train`")
    replay_parser.add_argument("--veil", type=float, default=None)
    replay_parser.add_argument("--energy", type=float, default=None)
    replay_parser.add_argument("--sequence", action="store_true", help="carry memory across examples")
    replay_parser.add_argument("--json", action="store_true")
    quantum_parser = sub.add_parser("quantum", help="emit a toy statevector control trace")
    quantum_parser.add_argument("--theta", type=float, default=3.141592653589793 / 2)
    quantum_parser.add_argument("--shots", type=int, default=16)
    quantum_parser.add_argument("--seed", default="voidai")
    quantum_parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    action = args.action or "plan"
    if action == "check":
        report = weightless.validate_dataset(args.path)
        _emit(args, report, json.dumps(report, indent=2, sort_keys=True))
        return 0 if report["ok"] else 1
    if action == "train":
        report = weightless.validate_dataset(args.path)
        if not report["ok"]:
            print(json.dumps(report, indent=2, sort_keys=True), file=sys.stderr)
            return 1
        calibration = weightless.calibrate(
            weightless.load_examples(args.path),
            sequence=args.sequence,
        )
        if args.out:
            weightless.save_calibration(args.out, calibration)
        _emit(args, calibration, weightless.text_calibration(calibration))
        return 0
    if action == "replay":
        report = weightless.validate_dataset(args.path)
        if not report["ok"]:
            print(json.dumps(report, indent=2, sort_keys=True), file=sys.stderr)
            return 1
        veil = args.veil
        energy = args.energy
        if not args.calibration:
            sibling = Path(args.path).with_suffix(".calibration.json")
            if sibling.is_file():
                args.calibration = str(sibling)
        if args.calibration:
            calibration = weightless.load_calibration(args.calibration)
            best = calibration.get("best") or {}
            veil = veil if veil is not None else best.get("veil")
            energy = energy if energy is not None else best.get("energy")
        runner = weightless.replay_sequence if args.sequence else weightless.replay_independent
        result = runner(
            weightless.load_examples(args.path),
            veil=veil if veil is not None else consciousness.VEIL_THRESHOLD,
            energy=energy if energy is not None else consciousness.ENERGY_THRESHOLD,
        )
        _emit(args, result, weightless.text_report(result))
        return 0 if result["passed"] == result["examples"] else 1
    if action == "quantum":
        data = weightless.quantum_control(theta=args.theta, shots=args.shots, seed=args.seed)
        _emit(args, data, json.dumps(data, indent=2, sort_keys=True))
        return 0
    data = weightless.plan()
    _emit(args, data, weightless.text_plan())
    return 0


def cmd_archetype(argv):
    parser = argparse.ArgumentParser(
        prog="voidai archetype",
        description="Bounded symbolic archetypes with history, belief, and speculation labels.",
    )
    parser.add_argument("query", nargs="?", default="", help="id, title, or keyword")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    items = archetypes.find(args.query)
    data = {"archetypes": items, "disclosure": archetypes.DISCLOSURE}
    _emit(args, data, archetypes.text(args.query))
    return 0 if items else 1


def cmd_health(argv):
    parser = argparse.ArgumentParser(prog="voidai health", description="Check the Worker /health route.")
    _add_connection(parser)
    args = parser.parse_args(argv)
    try:
        data = _client(args, require_worker=True).health()
    except (VoidAIError, ValueError) as exc:
        return _fail(args, exc, 3)
    _emit(args, config.redact_data(data))
    return 0


def cmd_capabilities(argv):
    parser = argparse.ArgumentParser(prog="voidai capabilities", description="Read Worker capabilities.")
    _add_connection(parser)
    args = parser.parse_args(argv)
    try:
        data = _client(args, require_worker=True).worker.capabilities()
    except (VoidAIError, ValueError) as exc:
        return _fail(args, exc, 3)
    _emit(args, config.redact_data(data))
    return 0


def cmd_diagnose(argv):
    parser = argparse.ArgumentParser(prog="voidai diagnose", description="Read Worker diagnostics.")
    _add_connection(parser)
    args = parser.parse_args(argv)
    try:
        data = _client(args, require_worker=True).worker.diagnose()
    except (VoidAIError, ValueError) as exc:
        return _fail(args, exc, 3)
    _emit(args, config.redact_data(data))
    return 0


def cmd_brain(argv):
    parser = argparse.ArgumentParser(prog="voidai brain", description="Read the live PHB brain state.")
    parser.add_argument("query", nargs="*", default=[], help="parts, or empty for the live state")
    parser.add_argument("-u", "--user", help="user id (default: $VOIDAI_USER or OS user)")
    _add_connection(parser)
    args = parser.parse_args(argv)
    query = " ".join(args.query).strip().lower()
    if query in ("parts", "index", "map"):
        print(json.dumps(phb_mind.parts(), indent=2, sort_keys=True) if args.json
              else phb_mind.parts_text())
        return 0
    try:
        client = _client(args, require_worker=True)
    except ValueError as exc:
        if "worker url" not in str(exc).lower():
            return _fail(args, exc, 3)
        _emit(args, config.redact_data(phb_mind.snapshot(
            user=config.sanitize_user(args.user) if args.user else config.default_user())))
        return 0
    try:
        data = client.worker.brain()
    except (VoidAIError, ValueError) as exc:
        return _fail(args, exc, 3)
    _emit(args, config.redact_data(data))
    return 0


def cmd_persona(argv):
    parser = argparse.ArgumentParser(prog="voidai persona",
                                     description="Print the Alice identity text that every surface answers with.")
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    args = parser.parse_args(argv)
    data = {
        "identity": persona.identity_answer("who are you?") or persona.IDENTITY,
        "sentience": persona.identity_answer("are you sentient?") or persona.SENTIENCE,
        "symbolic": persona.identity_answer("is that symbolic consciousness?") or persona.SYMBOLIC,
        "builder": persona.identity_answer("who built you?") or persona.BUILDER,
        "boundary": persona.BOUNDARY,
    }
    if args.json:
        print(json.dumps(data, indent=2, ensure_ascii=False))
        return 0
    for key in ("identity", "sentience", "symbolic", "builder", "boundary"):
        print("%s: %s" % (key, data[key]))
    return 0


def cmd_phb(argv):
    parser = argparse.ArgumentParser(prog="voidai phb",
                                     description="Print the PHB human-agent basis and the current layer values.")
    parser.add_argument("-u", "--user", help="user id (default: $VOIDAI_USER or OS user)")
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    args = parser.parse_args(argv)
    user = config.sanitize_user(args.user) if args.user else config.default_user()
    state = engine.step(user=user)
    layers = {name: float(state.get("layers", {}).get(name, 0.0)) for name in phb.LAYERS}
    if args.json:
        print(json.dumps({
            "user": user,
            "layers": layers,
            "circuits": list(phb.CIRCUITS),
            "modes": list(phb.MODES),
            "persona": persona.IDENTITY,
            "boundary": persona.BOUNDARY,
        }, indent=2, ensure_ascii=False))
        return 0
    print(phb.describe(state))
    print("circuits: " + ", ".join(phb.CIRCUITS))
    print("modes (%d): %s" % (len(phb.MODES), ", ".join(sorted(phb.MODES))))
    print("persona: " + persona.IDENTITY)
    return 0


def cmd_vortex(argv):
    parser = argparse.ArgumentParser(prog="voidai vortex", description="Read a symbolic Vortex snapshot.")
    parser.add_argument("--seed", default="voidai")
    parser.add_argument("--steps", type=int, default=60)
    parser.add_argument("--attempts", type=int, default=12)
    _add_connection(parser)
    args = parser.parse_args(argv)
    try:
        client = _client(args, require_worker=True)
    except ValueError as exc:
        if "worker url" not in str(exc).lower():
            return _fail(args, exc, 3)
        _emit(args, config.redact_data(godcode_vortex.snapshot(
            seed=args.seed, steps=args.steps, attempts=args.attempts)))
        return 0
    try:
        data = client.worker.vortex(
            seed=args.seed, steps=args.steps, attempts=args.attempts,
        )
    except (VoidAIError, ValueError) as exc:
        return _fail(args, exc, 3)
    _emit(args, config.redact_data(data))
    return 0


def cmd_symbolic(argv):
    parser = argparse.ArgumentParser(
        prog="voidai symbolic",
        description="Run the unified VOIDAI symbolic protocol.",
    )
    parser.add_argument("command", nargs="?", default="describe",
                        help="describe, open, find QUERY, define WORD, universe QUERY, atlas QUERY, predict QUERY, vortex, geometry, classify, terms, portal_open, heal_start, scan_env, summon_jinn, cleanse_keys, immortality_on")
    parser.add_argument("text", nargs="*", help="claim or command text")
    parser.add_argument("--seed", default="voidai")
    parser.add_argument("--limit", type=int, default=12)
    parser.add_argument("-u", "--user", help="user id")
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    args = parser.parse_args(argv)
    user = config.sanitize_user(args.user) if args.user else config.default_user()
    context = {"repo": "voidai", "seed": args.seed, "user": user, "limit": args.limit}
    text = " ".join(args.text).strip()
    if text:
        context["text"] = text
    if args.command.lower() in ("describe", "help", "catalog"):
        result = symbolic.describe()
    else:
        result = symbolic.execute(args.command, context)
    if args.json or "protocol" in result:
        print(json.dumps(config.redact_data(result), indent=2, ensure_ascii=False))
    else:
        print(symbolic.format_text(result))
    return 0


def cmd_consciousness(argv):
    parser = argparse.ArgumentParser(
        prog="voidai consciousness",
        description="Inspect and exercise the local symbolic consciousness layer.",
    )
    parser.add_argument(
        "action", nargs="?", default="status",
        help="status, cycle TEXT, focus, why, reflect TEXT, reset, zero, unlock, lock, smoke, primes COUNT, concepts QUERY, ask TEXT, or probe",
    )
    parser.add_argument("text", nargs="*", help="text for cycle, reflect, or ask")
    parser.add_argument("-u", "--user", help="user id")
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    parser.add_argument("--cycles", type=int, default=3, help="probe cycles (default: 3)")
    parser.add_argument("--probe", default="", help="probe text for each cycle")
    args = parser.parse_args(argv)

    user = config.sanitize_user(args.user) if args.user else config.default_user()
    action = (args.action or "status").strip().lower()
    text = " ".join(args.text).strip()

    if action == "ask":
        if not text:
            print("error: usage: voidai consciousness ask TEXT", file=sys.stderr)
            return 2
        snapshot = consciousness.cycle(text, user=user)
        if consciousness.wants_detail(text):
            kind = "detail"
            report = consciousness.detail(user=user, snapshot=snapshot)
        else:
            kind = "summary"
            report = consciousness.continuity_note(user, snapshot=snapshot)
        if args.json:
            print(json.dumps({
                "user": user,
                "kind": kind,
                "report": report,
                "snapshot": snapshot,
                "disclosure": consciousness.DISCLOSURE,
            }, indent=2, sort_keys=True))
        else:
            print(report)
        return 0

    if action == "probe":
        probe_text = args.probe or "probe coherence voxel threshold narrative intent"
        snapshot = None
        for _ in range(max(1, int(args.cycles))):
            snapshot = consciousness.cycle(probe_text, user=user)
        report = consciousness.detail(user=user, snapshot=snapshot)
        if args.json:
            print(json.dumps({
                "user": user,
                "cycles": snapshot.get("cycle", 0),
                "report": report,
                "snapshot": snapshot,
                "disclosure": consciousness.DISCLOSURE,
            }, indent=2, sort_keys=True))
        else:
            print(consciousness.command("status", user=user))
            print()
            print(report)
        return 0

    if action in ("cycle", "reflect"):
        if not text:
            print("error: usage: voidai consciousness %s TEXT" % action, file=sys.stderr)
            return 2
        result = consciousness.command("%s %s" % (action, text), user=user)
    elif action in ("primes", "prime"):
        result = consciousness.command("primes %s" % text, user=user)
    elif action in ("concepts", "concept", "terms", "glossary"):
        result = consciousness.command("concepts %s" % text, user=user)
    elif action in (
        "status", "show", "focus", "why", "reset", "clear", "help",
        "zero", "unlock", "lock", "smoke", "theory",
    ):
        result = consciousness.command("status" if action == "show" else action, user=user)
    else:
        print("error: unknown consciousness action: %s" % action, file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps({
            "user": user,
            "action": action,
            "result": result,
            "snapshot": consciousness.snapshot(user),
            "disclosure": consciousness.DISCLOSURE,
        }, indent=2, sort_keys=True))
    else:
        print(result)
    return 0


def cmd_analogs(argv):
    parser = argparse.ArgumentParser(
        prog="voidai analogs",
        description="Deterministic functional analogs. Not sentience, consciousness, feelings, precognition, physical energy, or a mind clone.",
    )
    parser.add_argument("--user", default=None)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--context", action="store_true", help="compact prompt block")
    args = parser.parse_args(argv)
    if args.context:
        print(functional_analogs.context(user=args.user))
        return 0
    if args.json:
        print(json.dumps(functional_analogs.report(user=args.user), indent=2, sort_keys=True))
    else:
        print(functional_analogs.text(user=args.user))
    return 0


def _astra_client(args):
    overrides = {}
    if getattr(args, "worker_url", None):
        overrides["base_url"] = args.worker_url
    if getattr(args, "gate_key", None):
        overrides["gate_key"] = args.gate_key
    if getattr(args, "supabase_token", None):
        overrides["api_key"] = args.supabase_token
    if getattr(args, "model", None):
        overrides["model"] = args.model
    return VoidAIClient.from_astra(**overrides)


def _astra_text(health):
    modes = health.get("modes") if isinstance(health, dict) else None
    mode_text = ", ".join(modes) if isinstance(modes, list) else "unknown"
    return "\n".join([
        "VOIDAI Astra",
        "url: %s" % config.redact(config.astra_url()),
        "model: %s" % config.astra_model(),
        "status: %s" % (health.get("status") if isinstance(health, dict) else "unknown"),
        "version: %s" % (health.get("version") if isinstance(health, dict) else "unknown"),
        "base: %s" % (health.get("base_model") if isinstance(health, dict) else "unknown"),
        "modes: %s" % mode_text,
        "key: %s" % ("set" if (config.astra_key() or config.worker_key()) else "unset"),
    ])


def _astra_repl(args, user, mode, client):
    history = []
    print("VOIDAI Astra - user=%s mode=%s model=%s" % (user, mode, client.model))
    print("Type @help for commands, @quit to exit.")
    while True:
        try:
            line = input("astra@%s> " % mode)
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
            for item in history[-10:]:
                print("%s: %s" % (item["role"], config.redact(item["content"])))
            continue
        if text.startswith("@mode "):
            wanted = text[len("@mode "):].strip()
            try:
                mode = phb.normalize_mode(wanted)
                print("mode set to %s" % mode)
            except ValueError:
                print("modes: " + ", ".join(sorted(phb.MODES)))
            continue
        if text == "@help":
            print("@quit  @clear  @history  @mode MODE")
            print("Modes: " + ", ".join(sorted(phb.MODES)))
            continue
        try:
            result = client.astra.chat(
                history + [{"role": "user", "content": text}],
                mode=mode,
                user_id=user,
                max_tokens=getattr(args, "max_tokens", 2048),
                temperature=getattr(args, "temperature", 0.6),
            )
        except (VoidAIError, ValueError) as exc:
            print("error: %s" % config.redact(str(exc)), file=sys.stderr)
            continue
        history.append({"role": "user", "content": config.redact(text)})
        history.append({"role": "assistant", "content": config.redact(result.text)})
        del history[:-2 * 32]
        print(config.redact(result.text))
    return 0


def cmd_astra(argv):
    parser = argparse.ArgumentParser(
        prog="voidai astra",
        description="VOIDAI Astra profile, chat, diagnostics, and local API.",
    )
    sub = parser.add_subparsers(dest="action")
    for name in ("status", "capabilities", "models", "doctor"):
        item = sub.add_parser(name)
        _add_connection(item)
    chat = sub.add_parser("chat")
    _add_connection(chat, model=True)
    chat.add_argument("prompt", nargs="*", help="one-shot prompt; omit for interactive mode")
    chat.add_argument("--mode", default="companion", choices=sorted(phb.MODES))
    chat.add_argument("--user", default=None)
    chat.add_argument("--max-tokens", type=int, default=2048)
    chat.add_argument("--temperature", type=float, default=0.6)
    serve = sub.add_parser("serve")
    serve.add_argument("--host", default=None)
    serve.add_argument("--port", type=int, default=None)
    serve.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    action = args.action or "status"

    if action == "serve":
        if args.host:
            os.environ["VOIDAI_HOST"] = args.host
        if args.port:
            os.environ["VOIDAI_PORT"] = str(args.port)
        from . import server
        return server.main()

    try:
        client = _astra_client(args)
        if action == "status":
            data = client.astra.status()
            _emit(args, config.redact_data(data), _astra_text(data))
            return 0
        if action == "capabilities":
            data = client.astra.capabilities()
            _emit(args, config.redact_data(data))
            return 0
        if action == "models":
            data = client.astra.models()
            _emit(args, config.redact_data(data))
            return 0
        if action == "doctor":
            health = client.astra.status()
            caps = client.astra.capabilities()
            payload = {"status": "ok", "health": health, "capabilities": caps}
            _emit(args, config.redact_data(payload), _astra_text(health) + "\nready: yes")
            return 0
        user = config.sanitize_user(args.user) if args.user else config.default_user()
        if args.prompt:
            prompt = " ".join(args.prompt).strip()
            result = client.astra.chat(
                [{"role": "user", "content": prompt}],
                mode=args.mode,
                user_id=user,
                max_tokens=args.max_tokens,
                temperature=args.temperature,
            )
            _emit(args, {
                "reply": config.redact(result.text),
                "mode": result.mode,
                "model": result.model,
                "user": user,
                "sources": config.redact_data(result.sources),
            }, config.redact(result.text))
            return 0
        return _astra_repl(args, user, args.mode, client)
    except (VoidAIError, ValueError, OSError) as exc:
        return _fail(args, exc, 3)


def cmd_api(argv):
    parser = argparse.ArgumentParser(prog="voidai api", description="Call a Worker or OpenAI-compatible path.")
    parser.add_argument("path", help="path such as /capabilities or /v1/models")
    parser.add_argument("--method", default="GET", help="HTTP method (default: GET)")
    parser.add_argument("--data", help="JSON body or @file")
    _add_connection(parser)
    args = parser.parse_args(argv)
    payload = None
    if args.data:
        try:
            payload = _read_json(args.data[1:]) if args.data.startswith("@") else json.loads(args.data)
        except (OSError, ValueError) as exc:
            return _fail(args, "invalid --data: %s" % exc, 2)
    if args.method.upper() in ("POST", "PUT", "PATCH") and payload is None:
        payload = {}
    try:
        data = _client(args).request(args.path, method=args.method, payload=payload)
    except (VoidAIError, ValueError) as exc:
        return _fail(args, exc, 3)
    _emit(args, data)
    return 0


def cmd_conversations(argv):
    parser = argparse.ArgumentParser(prog="voidai conversations", description="Archived conversation operations.")
    sub = parser.add_subparsers(dest="action", required=True)
    for name in ("list", "save", "save-all", "delete"):
        item = sub.add_parser(name)
        _add_connection(item)
        if name in ("save", "save-all"):
            item.add_argument("--file", required=True, help="JSON conversation file")
        if name == "delete":
            item.add_argument("--id", help="conversation id")
            item.add_argument("--ids", nargs="+", help="conversation ids")
    args = parser.parse_args(argv)
    if args.action == "delete" and not args.id and not args.ids:
        return _fail(args, "delete requires --id or --ids", 2)
    try:
        client = _client(args, require_worker=True)
        if args.action == "list":
            data = client.conversations.list()
        elif args.action == "save":
            conversation = _read_json(args.file)
            if isinstance(conversation, dict):
                conversation = conversation.get("conversation", conversation)
            data = client.conversations.save(conversation)
        elif args.action == "save-all":
            payload = _read_json(args.file)
            conversations = payload.get("conversations", payload) if isinstance(payload, dict) else payload
            data = client.conversations.save_all(conversations)
        else:
            data = client.conversations.delete(args.id, args.ids)
    except (VoidAIError, ValueError, OSError) as exc:
        return _fail(args, exc, 3)
    _emit(args, config.redact_data(data))
    return 0


def cmd_protein(argv):
    parser = argparse.ArgumentParser(prog="voidai protein", description="Protein studio operations.")
    sub = parser.add_subparsers(dest="action", required=True)
    status = sub.add_parser("status")
    _add_connection(status)
    fold = sub.add_parser("fold")
    _add_connection(fold)
    fold.add_argument("--sequence")
    fold.add_argument("--file")
    fold.add_argument("--name", default="protein")
    design = sub.add_parser("design")
    _add_connection(design)
    design.add_argument("--target", required=True)
    design.add_argument("--options", help="JSON object of extra options")
    llm = sub.add_parser("design-llm")
    _add_connection(llm)
    llm.add_argument("--target", required=True)
    llm.add_argument("--seed-sequence")
    llm.add_argument("--options", help="JSON object of extra options")
    args = parser.parse_args(argv)
    try:
        client = _client(args, require_worker=True)
        if args.action == "status":
            data = client.protein.status()
        elif args.action == "fold":
            sequence = args.sequence
            if args.file:
                attachment = load_attachment(args.file)
                if attachment.kind != "text":
                    raise ValueError("protein fold requires a text sequence file")
                sequence = attachment.content.strip()
            if not sequence:
                return _fail(args, "fold requires --sequence or --file", 2)
            data = client.protein.fold(sequence, name=args.name)
        elif args.action == "design":
            options = _read_json(args.options[1:]) if args.options and args.options.startswith("@") else json.loads(args.options or "{}")
            if not isinstance(options, dict):
                raise ValueError("--options must be a JSON object")
            data = client.protein.design(args.target, **options)
        else:
            options = _read_json(args.options[1:]) if args.options and args.options.startswith("@") else json.loads(args.options or "{}")
            if not isinstance(options, dict):
                raise ValueError("--options must be a JSON object")
            data = client.protein.design_llm(args.target, args.seed_sequence, **options)
    except (VoidAIError, ValueError, OSError) as exc:
        return _fail(args, exc, 3)
    _emit(args, config.redact_data(data))
    return 0


def cmd_quantum(argv):
    parser = argparse.ArgumentParser(
        prog="voidai quantum", description="Local quantum circuit and BB84 tools."
    )
    sub = parser.add_subparsers(dest="action", required=True)
    for name in ("bell", "ghz", "bb84", "maxcut", "run", "status"):
        item = sub.add_parser(name)
        item.add_argument("--json", action="store_true")
        item.add_argument("--shots", type=int, default=1024)
        item.add_argument("--seed", default=None)
        if name == "ghz":
            item.add_argument("--qubits", type=int, default=3)
        if name == "bb84":
            item.add_argument("--bits", type=int, default=128)
            item.add_argument("--eve", action="store_true")
        if name == "maxcut":
            item.add_argument("--edges", help="JSON list of [left, right] edges")
            item.add_argument("--layers", type=int, default=2)
        if name == "run":
            item.add_argument("--qubits", type=int, default=2)
            item.add_argument("program", nargs="?", default="H 0; CX 0 1")
    args = parser.parse_args(argv)
    try:
        if args.action == "status":
            data = {
                "max_qubits": quantum.MAX_QUBITS,
                "max_gates": quantum.MAX_GATES,
                "max_shots": quantum.MAX_SHOTS,
                "disclosure": quantum.DISCLOSURE,
            }
            _emit(args, data, "PHB QUANTUM LAB\n- max qubits: %d\n- max gates: %d\n- max shots: %d\n%s" % (
                data["max_qubits"], data["max_gates"], data["max_shots"], data["disclosure"]))
            return 0
        if args.action == "bell":
            result = quantum.bell().run(shots=args.shots, seed=args.seed)
            _emit(args, result, quantum._circuit_text(result))
            return 0
        if args.action == "ghz":
            result = quantum.ghz(args.qubits).run(shots=args.shots, seed=args.seed)
            _emit(args, result, quantum._circuit_text(result))
            return 0
        if args.action == "bb84":
            result = quantum.bb84(bits=args.bits, eavesdropper=args.eve, seed=args.seed)
            _emit(args, result, quantum._bb84_text(result))
            return 0
        if args.action == "maxcut":
            edges = json.loads(args.edges) if args.edges else [(0, 1), (1, 2), (2, 3), (3, 0)]
            result = quantum.maxcut(edges, layers=args.layers, shots=args.shots, seed=args.seed)
            _emit(args, result, quantum._maxcut_text(result))
            return 0
        circuit = quantum.from_program(args.program, qubits=args.qubits)
        result = circuit.run(shots=args.shots, seed=args.seed)
        _emit(args, result, quantum._circuit_text(result))
        return 0
    except quantum.QuantumError as exc:
        return _fail(args, exc, 2)


def _redact_secret(data):
    visible = dict(data)
    secret = visible.get("shared_secret")
    if secret:
        visible["shared_secret_sha256"] = hashlib.sha256(base64.b64decode(secret)).hexdigest()
        visible["shared_secret"] = "<withheld; use --show-secret>"
    return visible


def cmd_pqc(argv):
    parser = argparse.ArgumentParser(
        prog="voidai pqc", description="Post-quantum cryptography tooling."
    )
    sub = parser.add_subparsers(dest="action", required=True)
    status = sub.add_parser("status")
    status.add_argument("--json", action="store_true")
    keygen = sub.add_parser("keygen")
    keygen.add_argument("--out", default=".")
    keygen.add_argument("--algorithm", default="ML-DSA-65")
    keygen.add_argument("--force", action="store_true")
    keygen.add_argument("--json", action="store_true")
    sign = sub.add_parser("sign")
    sign.add_argument("file")
    sign.add_argument("--key", required=True)
    sign.add_argument("--out", default=None)
    sign.add_argument("--json", action="store_true")
    verify = sub.add_parser("verify")
    verify.add_argument("file")
    verify.add_argument("--sig", required=True)
    verify.add_argument("--pub", required=True)
    verify.add_argument("--json", action="store_true")
    manifest = sub.add_parser("manifest")
    manifest.add_argument("paths", nargs="+")
    manifest.add_argument("--root", default=None)
    manifest.add_argument("--out", default="release-manifest.json")
    manifest.add_argument("--version", default="")
    manifest.add_argument("--sign", action="store_true")
    manifest.add_argument("--key", default=None)
    manifest.add_argument("--json", action="store_true")
    kem = sub.add_parser("kem-keygen")
    kem.add_argument("--out", default=".")
    kem.add_argument("--algorithm", default="ML-KEM-768")
    kem.add_argument("--force", action="store_true")
    kem.add_argument("--json", action="store_true")
    enc = sub.add_parser("encapsulate")
    enc.add_argument("--pub", required=True)
    enc.add_argument("--show-secret", action="store_true")
    enc.add_argument("--json", action="store_true")
    dec = sub.add_parser("decapsulate")
    dec.add_argument("--key", required=True)
    dec.add_argument("--ciphertext", required=True)
    dec.add_argument("--show-secret", action="store_true")
    dec.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.action == "status":
            data = pqc.status()
            _emit(args, data, "\n".join([
                "PQC available: %s" % data["available"],
                "cryptography: %s" % (data["cryptography"] or "not installed"),
                "ML-DSA: %s" % ", ".join(data["mldsa"]),
                "ML-KEM: %s" % ", ".join(data["mlkem"]),
                "OpenSSL: %s" % (data["openssl"] or "not found"),
                data["transport"],
                data["package_signing"],
            ]))
            return 0
        if args.action == "keygen":
            data = pqc.generate_keypair(args.out, algorithm=args.algorithm, force=args.force)
            _emit(args, data, "private: %s\npublic: %s\npublic sha256: %s" % (
                data["private_key"], data["public_key"], data["public_sha256"]))
            return 0
        if args.action == "sign":
            data = pqc.sign_file(args.file, args.key, args.out)
            _emit(args, data, "signature: %s\nsha256: %s" % (
                data["path"], data["signature_sha256"]))
            return 0
        if args.action == "verify":
            ok = pqc.verify_file(args.file, args.sig, args.pub)
            data = {"ok": ok, "file": args.file, "signature": args.sig, "public_key": args.pub}
            _emit(args, data, "signature valid" if ok else "signature INVALID")
            return 0 if ok else 1
        if args.action == "manifest":
            data = pqc.manifest(args.paths, root=args.root, version=args.version)
            target = pqc.write_manifest(data, args.out)
            signed = None
            if args.sign:
                if not args.key:
                    raise ValueError("--sign requires --key")
                signed = pqc.sign_file(target, args.key)
            result = {"manifest": str(target), "files": len(data["files"]), "signature": signed}
            _emit(args, result, "manifest: %s\nfiles: %d%s" % (
                target, len(data["files"]),
                ("\nsignature: " + signed["path"]) if signed else ""))
            return 0
        if args.action == "kem-keygen":
            data = pqc.generate_kem_keypair(args.out, algorithm=args.algorithm, force=args.force)
            _emit(args, data, "private: %s\npublic: %s" % (data["private_key"], data["public_key"]))
            return 0
        if args.action == "encapsulate":
            data = pqc.encapsulate(args.pub)
            visible = data if args.show_secret else _redact_secret(data)
            _emit(args, visible, "ciphertext: %s\nshared_secret: %s" % (
                visible["ciphertext"], visible["shared_secret"]))
            return 0
        data = pqc.decapsulate(args.key, args.ciphertext)
        visible = data if args.show_secret else _redact_secret(data)
        _emit(args, visible, "shared_secret: %s" % visible["shared_secret"])
        return 0
    except (pqc.PQCUnavailable, ValueError, OSError) as exc:
        return _fail(args, exc, 2)


def cmd_image(argv):
    parser = argparse.ArgumentParser(prog="voidai image", description="Generate an image through the Worker.")
    parser.add_argument("prompt")
    parser.add_argument("--out", default="voidai-image.jpg")
    parser.add_argument("--width", type=int, default=1024)
    parser.add_argument("--height", type=int, default=1024)
    parser.add_argument("--image-model", choices=IMAGE_MODELS, default="flux")
    parser.add_argument("--seed", type=int)
    _add_connection(parser)
    args = parser.parse_args(argv)
    if not (256 <= args.width <= 1536 and 256 <= args.height <= 1536):
        return _fail(args, "image dimensions must be between 256 and 1536", 2)
    try:
        result = _client(args, require_worker=True).images.generate(
            config.redact(args.prompt), width=args.width, height=args.height,
            model=args.image_model, seed=args.seed,
        )
        target = Path(args.out)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(result.data)
        try:
            os.chmod(target, 0o600)
        except OSError:
            pass
    except (VoidAIError, ValueError, OSError) as exc:
        return _fail(args, exc, 3)
    _emit(args, {
        "path": str(target),
        "bytes": len(result.data),
        "content_type": result.content_type,
        "provider": result.headers.get("X-Image-Provider"),
        "model": result.headers.get("X-Image-Model"),
    }, "wrote %s (%d bytes)" % (target, len(result.data)))
    return 0


def cmd_vision(argv):
    parser = argparse.ArgumentParser(prog="voidai vision", description="Describe a local image through the Worker.")
    parser.add_argument("image")
    parser.add_argument("--prompt", default="Describe this image.")
    _add_connection(parser)
    args = parser.parse_args(argv)
    try:
        attachment = load_attachment(args.image)
        if attachment.kind != "image":
            raise ValueError("vision requires an image file")
        data = config.redact_data(_client(args, require_worker=True).vision.analyze(
            attachment.content, prompt=config.redact(args.prompt),
        ))
    except (VoidAIError, ValueError, OSError) as exc:
        return _fail(args, exc, 3)
    _emit(args, data, data.get("text") if isinstance(data, dict) else None)
    return 0


def cmd_init(argv):
    parser = argparse.ArgumentParser(prog="voidai init", description="Scaffold a VOIDAI client project.")
    parser.add_argument("directory", nargs="?", default=".")
    parser.add_argument("--name", help="project name")
    parser.add_argument("--force", action="store_true", help="overwrite files in a non-empty directory")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    target = Path(args.directory).expanduser()
    if target.exists() and not target.is_dir():
        return _fail(args, "%s is not a directory" % target, 2)
    if target.exists() and any(target.iterdir()) and not args.force:
        return _fail(args, "%s is not empty; use --force" % target, 2)
    target.mkdir(parents=True, exist_ok=True)
    name = args.name or target.resolve().name
    project = {
        "name": name,
        "mode": "fast",
        "model": config.model(),
        "worker_url": "",
    }
    files = {
        PROJECT_FILE: json.dumps(project, indent=2) + "\n",
        "client.py": (
            'from voidai import VoidAIClient\n\n'
            'client = VoidAIClient.from_config()\n\n'
            'if __name__ == "__main__":\n'
            '    print(client.chat("Hello from VOIDAI").text)\n'
        ),
        "README.md": (
            "# %s\n\n"
            "VOIDAI client project.\n\n"
            "```sh\n"
            "voidai auth login --worker-url ... --gate-key ...\n"
            "python client.py\n"
            "voidai chat \"hello\"\n"
            "```\n"
        ) % name,
    }
    written = []
    for relative, text in files.items():
        written.append(str(_write_text(target / relative, text, force=args.force)))
    _emit(args, {"project": str(target.resolve()), "files": written}, "created " + ", ".join(written))
    return 0


def cmd_info(argv):
    parser = argparse.ArgumentParser(prog="voidai info", description="Show package, config, and project info.")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    project = None
    path = Path(PROJECT_FILE)
    if path.is_file():
        try:
            project = _read_json(path)
        except (OSError, ValueError):
            project = {"error": "invalid " + PROJECT_FILE}
    data = {
        "version": __version__,
        "python": sys.version.split()[0],
        "package": str(Path(__file__).resolve().parents[1]),
        "repo": str(ROOT),
        "config_path": str(config.config_path()),
        "config_exists": config.config_path().is_file(),
        "worker_url": config.redact(config.worker_url()),
        "gate_key_set": bool(config.worker_key()),
        "supabase_token_set": bool(config.supabase_token()),
        "model": config.model(),
        "mode": config.default_mode(),
        "modes": sorted(phb.MODES),
        "project": project,
    }
    _emit(args, config.redact_data(data))
    return 0



def _install_status(module_file, tree_root=None) -> dict:
    """Whether the imported package is this checkout or a snapshot of it.

    A stale site-packages copy shadows the tree and silently serves older
    modules, so the check names the modules that are missing from it.
    """
    installed = Path(module_file).resolve()
    tree_package = None
    for candidate in (Path(tree_root) if tree_root else None, Path.cwd()):
        if candidate is None:
            continue
        probe = (candidate / "python-src" / "voidai" / "__init__.py").resolve()
        if probe.is_file():
            tree_package = probe
            break
    entry = {"installed": str(installed),
             "tree": str(tree_package) if tree_package else ""}
    if tree_package is None:
        entry.update(ok=True, note="not running from a checkout")
        return entry
    entry["ok"] = installed.parent == tree_package.parent
    if not entry["ok"]:
        entry["hint"] = "pip install -e . to run the tree instead of the installed snapshot"
        missing = [name for name in ("chemistry", "poly", "virology")
                   if not (installed.parent / (name + ".py")).is_file()]
        if missing:
            entry["modules_missing"] = missing
    return entry


def _stack_checks(fetch=None) -> dict:
    """Compare the published stack with the tree, using no credentials."""
    if fetch is None:
        import urllib.request

        def fetch(url, timeout=8):
            request = urllib.request.Request(url, headers={"User-Agent": "voidai-stack-audit"})
            with urllib.request.urlopen(request, timeout=timeout) as response:
                return response.status, response.read(200000).decode("utf-8", "replace")

    results = {}
    tree_worker = ""
    worker_js = ROOT / "cloudflare-worker" / "worker.js"
    if worker_js.is_file():
        match = re.search(r"WORKER_VERSION\s*=\s*'([^']+)'", worker_js.read_text(encoding="utf-8"))
        tree_worker = match.group(1) if match else ""

    for name, url in (
        ("gpt_worker", "https://voidai-gpt.jacoboliverrevellangel.workers.dev/health"),
        ("proxy_worker", "https://void-ai-proxy.jacoboliverrevellangel.workers.dev/health"),
    ):
        try:
            status, body = fetch(url)
            data = json.loads(body)
            deployed = str(data.get("version") or "")
            entry = {"ok": status == 200 and data.get("status") == "ok",
                     "status": status, "version": deployed,
                     "model": data.get("model") or data.get("base_model")}
            if name == "proxy_worker" and tree_worker:
                entry["tree_version"] = tree_worker
                entry["matches_tree"] = deployed == tree_worker
                entry["ok"] = entry["ok"] and entry["matches_tree"]
            results[name] = entry
        except Exception as error:  # noqa: BLE001 - reported, not raised
            results[name] = {"ok": False, "error": str(error)[:120]}

    for space in ("voidasi-gpt", "voidasi-bot", "voidasi-system"):
        try:
            status, _ = fetch("https://huggingface.co/spaces/VOIDASI/%s" % space)
            results["space_" + space.replace("-", "_")] = {"ok": status == 200, "status": status}
        except Exception as error:  # noqa: BLE001
            results["space_" + space.replace("-", "_")] = {"ok": False, "error": str(error)[:120]}

    try:
        status, body = fetch("https://huggingface.co/api/datasets/VOIDASI/voidai-package/tree/main")
        files = [item["path"] for item in json.loads(body)]
        wheels = sorted(name for name in files if name.endswith(".whl"))
        latest = ""
        for name in wheels:
            match = re.search(r"-(\d+\.\d+\.\d+)-py3", name)
            if match:
                latest = max(latest, match.group(1))
        results["hf_package_wheel"] = {
            "ok": bool(latest) and latest == __version__,
            "latest_wheel_version": latest, "package_version": __version__,
            "wheels": len(wheels),
        }
    except Exception as error:  # noqa: BLE001
        results["hf_package_wheel"] = {"ok": False, "error": str(error)[:120]}

    return results


def cmd_doctor(argv):
    parser = argparse.ArgumentParser(prog="voidai doctor", description="Check local tools and Worker connectivity.")
    parser.add_argument("--online", action="store_true", help="also call the Worker /health")
    parser.add_argument("--stack", action="store_true",
                        help="audit the published stack: workers, Spaces, HF wheels")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    checks = {
        "python": {"ok": sys.version_info >= (3, 9), "version": sys.version.split()[0]},
        "package": {"ok": True, "version": __version__},
        "node": {"ok": shutil.which("node") is not None, "path": shutil.which("node")},
        "gh": {"ok": shutil.which("gh") is not None, "path": shutil.which("gh")},
        "java": {"ok": shutil.which("java") is not None, "path": shutil.which("java")},
        "wrangler": {"ok": (ROOT / "cloudflare-worker" / "wrangler.toml").is_file(),
                     "path": shutil.which("wrangler") or shutil.which("npx")},
        "worker_config": {"ok": bool(config.worker_url()), "url": config.redact(config.worker_url())},
        "gate_key": {"ok": bool(config.worker_key())},
        "local_install": _install_status(__file__, ROOT),
    }
    android = os.environ.get("ANDROID_HOME") or os.environ.get("ANDROID_SDK_ROOT")
    if not android:
        local = ROOT / "android-app" / "local.properties"
        if local.is_file():
            for line in local.read_text(encoding="utf-8").splitlines():
                if line.startswith("sdk.dir="):
                    android = line.split("=", 1)[1].strip()
    checks["android_sdk"] = {"ok": bool(android), "path": android}
    if args.online:
        try:
            health = _client(argparse.Namespace(worker_url=None, gate_key=None,
                                                supabase_token=None, model=None),
                             require_worker=True).health(timeout=5)
            checks["worker_health"] = {
                "ok": health.get("status") == "ok",
                "response": config.redact_data(health),
            }
        except (VoidAIError, ValueError) as exc:
            checks["worker_health"] = {"ok": False, "error": config.redact(str(exc))}
    if args.stack:
        checks["stack"] = _stack_checks()
    ok = checks["python"]["ok"] and checks["package"]["ok"]
    if args.stack:
        ok = ok and all(item.get("ok") for item in checks["stack"].values())
    data = {"ok": ok, "checks": checks}
    _emit(args, config.redact_data(data))
    return 0


def cmd_config(argv):
    parser = argparse.ArgumentParser(prog="voidai config", description="Manage the user-level config.")
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("path")
    sub.add_parser("show")
    set_parser = sub.add_parser("set")
    set_parser.add_argument("key")
    set_parser.add_argument("value")
    unset_parser = sub.add_parser("unset")
    unset_parser.add_argument("key")
    args = parser.parse_args(argv)
    data = config.load_config()
    if args.action == "path":
        print(config.config_path())
        return 0
    if args.action == "show":
        values = {}
        for key, value in data.items():
            values[key] = "[set]" if config.is_secret_key(key) and value else value
        for key, value in (("worker_url", config.worker_url()),
                           ("gate_key", config.worker_key()),
                           ("supabase_token", config.supabase_token())):
            if value:
                values[key] = "[set]" if config.is_secret_key(key) else config.redact(value)
        print(json.dumps({"path": str(config.config_path()), "values": values}, indent=2, sort_keys=True))
        return 0
    if args.action == "set":
        if args.key not in CONFIG_KEYS:
            return _fail(args, "unsupported config key", 2)
        value = args.value
        if args.key in ("worker_url", "astra_url"):
            try:
                value = netsec.validate_base_url(value)
            except ValueError as exc:
                return _fail(args, exc, 2)
        data[args.key] = value
        path = config.save_config(data)
        print("saved %s" % path)
        return 0
    data.pop(args.key, None)
    path = config.save_config(data)
    print("saved %s" % path)
    return 0


def cmd_auth(argv):
    parser = argparse.ArgumentParser(prog="voidai auth", description="Save or inspect Worker credentials.")
    sub = parser.add_subparsers(dest="action", required=True)
    login = sub.add_parser("login")
    login.add_argument("--worker-url", default=None)
    login.add_argument("--gate-key", default=None)
    login.add_argument("--supabase-token", default=None)
    login.add_argument("--astra-url", default=None)
    login.add_argument("--astra-key", default=None)
    login.add_argument("--astra-model", default=None)
    login.add_argument("--model", default=None)
    login.add_argument("--mode", default=None)
    login.add_argument("--user", default=None)
    signin_parser = sub.add_parser("signin", help="Sign in with GitHub in the browser and save the Supabase session")
    signin_parser.add_argument("--no-browser", action="store_true")
    signin_parser.add_argument("--timeout", type=int, default=180)
    signin_parser.add_argument("--json", action="store_true")
    github = sub.add_parser("github", help="GitHub OAuth device-flow login")
    github.add_argument("--client-id", default=os.environ.get("VOIDAI_GITHUB_CLIENT_ID", ""))
    github.add_argument("--scope", default=github_auth.DEFAULT_SCOPE)
    github.add_argument("--status", action="store_true")
    github.add_argument("--logout", action="store_true")
    github.add_argument("--json", action="store_true")
    status = sub.add_parser("status")
    status.add_argument("--json", action="store_true")
    sub.add_parser("logout")
    args = parser.parse_args(argv)
    if args.action == "signin":
        opener = (lambda _url: None) if args.no_browser else None
        try:
            session = signin.login(
                timeout=args.timeout, opener=opener,
                out=(lambda _line: None) if args.json else print,
            )
        except signin.SignInError as exc:
            return _fail(args, exc, 2)
        except KeyboardInterrupt:
            return _fail(args, "sign-in cancelled", 130)
        saved = signin.save_session(session)
        _emit(args, {
            "signed_in": True,
            "account": saved["account"],
            "expires_at": saved["expires_at"],
            "config": str(config.config_path()),
        }, "signed in as %s; session saved to %s" % (
            saved["account"] or "GitHub", config.config_path(),
        ))
        return 0
    if args.action == "github":
        if args.status:
            data = github_auth.status()
            _emit(args, data, "github_token=%s path=%s" % (
                "set" if data["token_set"] else "unset", data["path"],
            ))
            return 0
        if args.logout:
            removed = github_auth.logout()
            print("removed GitHub token" if removed else "no GitHub token stored")
            return 0
        client_id = args.client_id.strip() or os.environ.get("VOIDAI_GITHUB_CLIENT_ID", "").strip()
        if not client_id:
            return _fail(args, "set VOIDAI_GITHUB_CLIENT_ID or pass --client-id", 2)
        try:
            github_auth.device_login(client_id, scope=args.scope)
        except github_auth.GitHubAuthError as exc:
            return _fail(args, exc, 2)
        return 0
    if args.action == "status":
        account = signin.status()
        data = {
            "path": str(config.config_path()),
            "worker_url": config.redact(config.worker_url()),
            "gate_key_set": bool(config.worker_key()),
            "supabase_token_set": bool(config.supabase_token()),
            "signed_in": account["signed_in"],
            "account": account["account"],
            "expires_at": account["expires_at"],
            "refreshable": account["refreshable"],
            "astra_url": config.redact(config.astra_url()),
            "astra_model": config.astra_model(),
            "astra_key_set": bool(config.astra_key()),
            "github_token_set": github_auth.status()["token_set"],
            "github_token_path": github_auth.status()["path"],
        }
        _emit(args, data, "worker_url=%s gate_key=%s supabase_token=%s account=%s astra_url=%s astra_key=%s github_token=%s" % (
            data["worker_url"] or "unset",
            "set" if data["gate_key_set"] else "unset",
            "set" if data["supabase_token_set"] else "unset",
            data["account"] or ("signed in" if data["signed_in"] else "unset"),
            data["astra_url"] or "unset",
            "set" if data["astra_key_set"] else "unset",
            "set" if data["github_token_set"] else "unset",
        ))
        return 0
    if args.action == "logout":
        try:
            config.config_path().unlink()
        except FileNotFoundError:
            pass
        print("logged out")
        return 0
    data = config.load_config()
    if args.worker_url:
        try:
            data["worker_url"] = netsec.validate_base_url(args.worker_url)
        except ValueError as exc:
            return _fail(args, exc, 2)
    if args.astra_url:
        try:
            data["astra_url"] = netsec.validate_base_url(args.astra_url)
        except ValueError as exc:
            return _fail(args, exc, 2)
    for key, value in (("gate_key", args.gate_key),
                       ("supabase_token", args.supabase_token), ("model", args.model),
                       ("astra_key", args.astra_key), ("astra_model", args.astra_model),
                       ("mode", args.mode), ("user", args.user)):
        if value:
            data[key] = value
    if not data.get("worker_url") and not data.get("astra_url"):
        return _fail(args, "login requires --worker-url or --astra-url", 2)
    path = config.save_config(data)
    print("saved %s" % path)
    return 0


def cmd_gen(argv):
    parser = argparse.ArgumentParser(prog="voidai gen", description="Generate VOIDAI project files.")
    sub = parser.add_subparsers(dest="action", required=True)
    mode = sub.add_parser("mode")
    mode.add_argument("--json", action="store_true")
    client = sub.add_parser("client")
    client.add_argument("--out", default="client.py")
    client.add_argument("--force", action="store_true")
    args = parser.parse_args(argv)
    if args.action == "mode":
        _emit(args, {"modes": sorted(phb.MODES)})
        return 0
    text = (
        'from voidai import VoidAIClient\n\n'
        'client = VoidAIClient.from_config()\n\n'
        'if __name__ == "__main__":\n'
        '    print(client.chat("Hello from VOIDAI").text)\n'
    )
    try:
        path = _write_text(args.out, text, force=args.force)
    except (OSError, ValueError) as exc:
        return _fail(args, exc, 2)
    print("wrote %s" % path)
    return 0


def _deploy_command(kind):
    if kind == "worker":
        cwd = ROOT / "cloudflare-worker"
        if not (cwd / "wrangler.toml").is_file():
            raise ValueError("cloudflare-worker/wrangler.toml is missing")
        return cwd, ["npx", "wrangler", "deploy"] if shutil.which("npx") else ["wrangler", "deploy"]
    if kind == "android":
        cwd = ROOT / "android-app"
        return cwd, ["bash", "./gradlew", "assembleRelease"]
    if kind == "ios":
        cwd = ROOT / "ios-app"
        return cwd, ["bash", "./build-unsigned-ipa.sh"]
    raise ValueError("unknown deploy target")


def cmd_deploy(argv):
    parser = argparse.ArgumentParser(prog="voidai deploy", description="Build or deploy a VOIDAI target.")
    parser.add_argument("target", choices=["worker", "android", "ios"])
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    try:
        cwd, command = _deploy_command(args.target)
    except ValueError as exc:
        return _fail(args, exc, 2)
    if args.dry_run:
        _emit(args, {"cwd": str(cwd), "command": command}, " ".join(command))
        return 0
    try:
        completed = subprocess.run(command, cwd=str(cwd))
    except OSError as exc:
        return _fail(args, exc, 3)
    _emit(args, {"cwd": str(cwd), "command": command, "returncode": completed.returncode})
    return completed.returncode


def cmd_serve(argv):
    parser = argparse.ArgumentParser(prog="voidai serve", description="Run the local VOIDAI HTTP server.")
    parser.add_argument("--host", default=None)
    parser.add_argument("--port", type=int, default=None)
    args = parser.parse_args(argv)
    if args.host:
        os.environ["VOIDAI_HOST"] = args.host
    if args.port:
        os.environ["VOIDAI_PORT"] = str(args.port)
    from . import server
    return server.main()


def cmd_help(_argv):
    print(HELP, end="")
    return 0


def cmd_physics(argv):
    parser = argparse.ArgumentParser(
        prog="voidai physics",
        description="Deterministic SI physics calculator. Not a simulation or measurement.",
    )
    parser.add_argument("action", nargs="?", default="list", help="list, show FORMULA, or solve FORMULA key=value ...")
    parser.add_argument("formula", nargs="?", help="formula name for show or solve")
    parser.add_argument("values", nargs="*", help="key=value pairs for solve")
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    args = parser.parse_args(argv)
    action = (args.action or "list").strip().lower()

    if action in ("list", "ls", "help"):
        if args.json:
            print(json.dumps({"formulas": physics.formulas(), "disclosure": physics.DISCLOSURE}, indent=2, sort_keys=True))
        else:
            print(physics.text())
        return 0

    if action in ("show", "describe", "info"):
        if not args.formula:
            print("error: usage: voidai physics show FORMULA", file=sys.stderr)
            return 2
        try:
            meta = physics.describe(args.formula)
        except physics.PhysicsError as exc:
            print("error: " + str(exc), file=sys.stderr)
            return 2
        if args.json:
            print(json.dumps(meta, indent=2, sort_keys=True))
        else:
            print("%s(%s) -> %s" % (meta["name"], ", ".join(meta["args"]), meta["result_unit"]))
            print(meta["description"])
            for arg in meta["args"]:
                print("  %s: %s" % (arg, meta["units"][arg]))
        return 0

    if action in ("solve", "calc", "compute"):
        if not args.formula:
            print("error: usage: voidai physics solve FORMULA key=value ...", file=sys.stderr)
            return 2
        values = {}
        for item in args.values:
            if "=" not in item:
                print("error: expected key=value, got %s" % item, file=sys.stderr)
                return 2
            key, raw = item.split("=", 1)
            try:
                values[key] = float(raw)
            except ValueError:
                print("error: %s must be a number" % key, file=sys.stderr)
                return 2
        try:
            result = physics.solve(args.formula, **values)
        except physics.PhysicsError as exc:
            print("error: " + str(exc), file=sys.stderr)
            return 2
        if args.json:
            print(json.dumps(result, indent=2, sort_keys=True))
        else:
            print("%s = %s %s" % (result["formula"], result["result"], result["unit"]))
            print(result["disclosure"])
        return 0

    print("error: unknown physics action: %s" % action, file=sys.stderr)
    return 2


def cmd_medical(argv):
    parser = argparse.ArgumentParser(
        prog="voidai medical",
        description="Safety-first medical triage and body metrics. Not diagnosis.",
    )
    parser.add_argument("action", nargs="?", default="help", help="triage TEXT, bmi, bsa, or help")
    parser.add_argument("text", nargs="*", help="symptoms for triage")
    parser.add_argument("--age", type=float, help="age in years")
    parser.add_argument("--temperature-c", type=float, help="temperature in Celsius")
    parser.add_argument("--region", default="US", help="emergency-number region (US, UK, EU, AU, ...)")
    parser.add_argument("--weight-kg", type=float, help="weight in kilograms")
    parser.add_argument("--height-m", type=float, help="height in metres")
    parser.add_argument("--height-cm", type=float, help="height in centimetres")
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    args = parser.parse_args(argv)
    action = (args.action or "help").strip().lower()

    if action in ("help", "list"):
        print(medical.text())
        return 0

    if action == "triage":
        text = " ".join(args.text).strip()
        if not text:
            print("error: usage: voidai medical triage TEXT", file=sys.stderr)
            return 2
        result = medical.triage(text, age=args.age, temperature_c=args.temperature_c, region=args.region)
        if args.json:
            print(json.dumps(result, indent=2, sort_keys=True))
        else:
            print("Urgency: %s" % result["urgency"].upper())
            print(result["action"])
            if result["red_flags"]:
                print("Red flags: " + ", ".join(result["red_flags"]))
            if result["urgent_flags"]:
                print("Urgent flags: " + ", ".join(result["urgent_flags"]))
            if result["diagnosis_note"]:
                print(result["diagnosis_note"])
            print()
            print(result["disclosure"])
        return 0

    if action == "bmi":
        if args.weight_kg is None or args.height_m is None:
            print("error: usage: voidai medical bmi --weight-kg KG --height-m M", file=sys.stderr)
            return 2
        try:
            result = medical.bmi(args.weight_kg, args.height_m)
        except medical.MedicalError as exc:
            print("error: " + str(exc), file=sys.stderr)
            return 2
        if args.json:
            print(json.dumps(result, indent=2, sort_keys=True))
        else:
            print("BMI: %s (%s)" % (result["bmi"], result["category"]))
            print(result["note"])
        return 0

    if action == "bsa":
        if args.weight_kg is None or args.height_cm is None:
            print("error: usage: voidai medical bsa --weight-kg KG --height-cm CM", file=sys.stderr)
            return 2
        try:
            result = medical.bsa(args.weight_kg, args.height_cm)
        except medical.MedicalError as exc:
            print("error: " + str(exc), file=sys.stderr)
            return 2
        if args.json:
            print(json.dumps(result, indent=2, sort_keys=True))
        else:
            print("BSA: %s m^2" % result["bsa_m2"])
            print(result["formula"])
        return 0

    print("error: unknown medical action: %s" % action, file=sys.stderr)
    return 2


def _need(values, count, usage):
    if len(values) < count:
        raise ValueError("usage: " + usage)
    return values


def cmd_math(argv):
    parser = argparse.ArgumentParser(prog="voidai math", description="Safe deterministic math engine.")
    parser.add_argument("action", nargs="?", default="help")
    parser.add_argument("args", nargs="*")
    parser.add_argument("--var", action="append", default=[], help="variable key=value for evaluate")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    action = (args.action or "help").strip().lower()
    values = args.args

    def emit(payload, render):
        if args.json:
            print(json.dumps(payload, indent=2, sort_keys=True))
        else:
            print(render(payload))

    try:
        if action in ("help", "list"):
            print(mathlab.text())
            return 0
        if action in ("evaluate", "eval", "calc", "calculate", "solve"):
            _need(values, 1, "voidai math evaluate EXPR [--var x=1]")
            variables = {}
            for item in args.var:
                key, _, raw = item.partition("=")
                if not key or not raw:
                    raise ValueError("expected --var key=value")
                variables[key] = float(raw)
            result = mathlab.evaluate(" ".join(values), variables)
            emit({"ok": True, "result": result, "disclosure": mathlab.DISCLOSURE}, lambda data: "%s" % data["result"])
            return 0
        if action == "solve_linear":
            _need(values, 2, "voidai math solve_linear A B")
            result = mathlab.solve_linear(float(values[0]), float(values[1]))
            emit(result, lambda data: "x = %s" % data["x"])
            return 0
        if action == "solve_quadratic":
            _need(values, 3, "voidai math solve_quadratic A B C")
            result = mathlab.solve_quadratic(float(values[0]), float(values[1]), float(values[2]))

            def render_quad(data):
                if data["roots"]:
                    return "roots: " + ", ".join("%.6g" % root for root in data["roots"])
                return "complex roots: " + ", ".join("%.6g%+.6gi" % (item["real"], item["imag"]) for item in data["complex_roots"])

            emit(result, render_quad)
            return 0
        if action == "derivative":
            _need(values, 2, "voidai math derivative EXPR X")
            result = mathlab.derivative(" ".join(values[:-1]), float(values[-1]))
            emit({"ok": True, "result": result, "disclosure": mathlab.DISCLOSURE}, lambda data: "%s" % data["result"])
            return 0
        if action == "integral":
            _need(values, 3, "voidai math integral EXPR A B")
            result = mathlab.integral(" ".join(values[:-2]), float(values[-2]), float(values[-1]))
            emit({"ok": True, "result": result, "disclosure": mathlab.DISCLOSURE}, lambda data: "%s" % data["result"])
            return 0
        if action == "stats":
            _need(values, 1, "voidai math stats V1 V2 ...")
            result = mathlab.stats([float(value) for value in values])
            emit(result, lambda data: "count=%d mean=%s median=%s stdev=%s" % (data["count"], data["mean"], data["median"], data["stdev"]))
            return 0
        if action == "regression":
            _need(values, 2, "voidai math regression X1,Y1 X2,Y2 ...")
            xs, ys = [], []
            for item in values:
                x, _, y = item.partition(",")
                if not x or not y:
                    raise ValueError("expected X,Y pairs")
                xs.append(float(x))
                ys.append(float(y))
            result = mathlab.linear_regression(xs, ys)
            emit(result, lambda data: "slope=%s intercept=%s r_squared=%s" % (data["slope"], data["intercept"], data["r_squared"]))
            return 0
        if action in ("matrix_det", "matrix_inverse", "matrix_transpose"):
            _need(values, 1, "voidai math %s ROWS_JSON" % action)
            rows = json.loads(" ".join(values))
            result = getattr(mathlab, action)(rows)
            emit(result, lambda data: json.dumps(data, indent=2, sort_keys=True))
            return 0
        if action == "matrix_multiply":
            _need(values, 2, "voidai math matrix_multiply LEFT_JSON RIGHT_JSON")
            result = mathlab.matrix_multiply(json.loads(values[0]), json.loads(values[1]))
            emit(result, lambda data: json.dumps(data, indent=2, sort_keys=True))
            return 0
        if action == "primes":
            _need(values, 1, "voidai math primes LIMIT")
            result = mathlab.primes(int(values[0]))
            emit({"ok": True, "primes": result, "disclosure": mathlab.DISCLOSURE}, lambda data: ", ".join(str(value) for value in data["primes"]))
            return 0
        if action == "factor":
            _need(values, 1, "voidai math factor N")
            result = mathlab.factorize(int(values[0]))
            emit(result, lambda data: " x ".join("%s^%s" % (key, value) for key, value in data["factors"].items()))
            return 0
        if action == "gcd_lcm":
            _need(values, 2, "voidai math gcd_lcm A B")
            result = mathlab.gcd_lcm(int(values[0]), int(values[1]))
            emit(result, lambda data: "gcd=%s lcm=%s" % (data["gcd"], data["lcm"]))
            return 0
        if action in ("ncr", "combinations"):
            _need(values, 2, "voidai math ncr N R")
            result = mathlab.combinations(int(values[0]), int(values[1]))
            emit({"ok": True, "result": result, "disclosure": mathlab.DISCLOSURE}, lambda data: "%s" % data["result"])
            return 0
        if action in ("npr", "permutations"):
            _need(values, 2, "voidai math npr N R")
            result = mathlab.permutations(int(values[0]), int(values[1]))
            emit({"ok": True, "result": result, "disclosure": mathlab.DISCLOSURE}, lambda data: "%s" % data["result"])
            return 0
        if action == "is_prime":
            _need(values, 1, "voidai math is_prime N")
            result = mathlab.is_prime(int(values[0]))
            emit({"ok": True, "prime": result, "disclosure": mathlab.DISCLOSURE}, lambda data: "prime" if data["prime"] else "not prime")
            return 0
        if action == "divisors":
            _need(values, 1, "voidai math divisors N")
            result = mathlab.divisors(int(values[0]))
            emit({"ok": True, "divisors": result, "disclosure": mathlab.DISCLOSURE}, lambda data: ", ".join(str(value) for value in data["divisors"]))
            return 0
        if action == "totient":
            _need(values, 1, "voidai math totient N")
            result = mathlab.totient(int(values[0]))
            emit({"ok": True, "result": result, "disclosure": mathlab.DISCLOSURE}, lambda data: "%s" % data["result"])
            return 0
        if action == "fibonacci":
            _need(values, 1, "voidai math fibonacci N")
            result = mathlab.fibonacci(int(values[0]))
            emit({"ok": True, "result": result, "disclosure": mathlab.DISCLOSURE}, lambda data: "%s" % data["result"])
            return 0
        if action in ("binomial", "binomial_pmf"):
            _need(values, 3, "voidai math binomial N K P")
            result = mathlab.binomial_pmf(int(values[0]), int(values[1]), float(values[2]))
            emit({"ok": True, "result": result, "disclosure": mathlab.DISCLOSURE}, lambda data: "%.10g" % data["result"])
            return 0
        if action in ("normal", "normal_cdf"):
            _need(values, 1, "voidai math normal X [MU SIGMA]")
            mu = float(values[1]) if len(values) > 1 else 0.0
            sigma = float(values[2]) if len(values) > 2 else 1.0
            result = mathlab.normal_cdf(float(values[0]), mu, sigma)
            emit({"ok": True, "result": result, "disclosure": mathlab.DISCLOSURE}, lambda data: "%.10g" % data["result"])
            return 0
        if action == "bayes":
            _need(values, 3, "voidai math bayes PRIOR SENSITIVITY FALSE_POSITIVE")
            result = mathlab.bayes(float(values[0]), float(values[1]), float(values[2]))
            emit({"ok": True, **result, "disclosure": mathlab.DISCLOSURE}, lambda data: "posterior=%.6g evidence=%.6g" % (data["posterior"], data["evidence"]))
            return 0
        if action in ("circle", "circle_area"):
            _need(values, 1, "voidai math circle RADIUS")
            result = mathlab.circle_area(float(values[0]))
            emit({"ok": True, "area": result, "disclosure": mathlab.DISCLOSURE}, lambda data: "area=%.10g" % data["area"])
            return 0
        if action in ("triangle", "triangle_area"):
            _need(values, 3, "voidai math triangle A B C")
            result = mathlab.triangle_area(float(values[0]), float(values[1]), float(values[2]))
            emit({"ok": True, "area": result, "disclosure": mathlab.DISCLOSURE}, lambda data: "area=%.10g" % data["area"])
            return 0
        if action == "distance":
            _need(values, 4, "voidai math distance X1 Y1 X2 Y2")
            result = mathlab.distance(float(values[0]), float(values[1]), float(values[2]), float(values[3]))
            emit({"ok": True, "distance": result, "disclosure": mathlab.DISCLOSURE}, lambda data: "distance=%.10g" % data["distance"])
            return 0
        if action in ("compound", "compound_interest"):
            _need(values, 3, "voidai math compound PRINCIPAL RATE YEARS [PERIODS]")
            periods = int(values[3]) if len(values) > 3 else 1
            result = mathlab.compound_interest(float(values[0]), float(values[1]), float(values[2]), periods)
            emit({"ok": True, **result, "disclosure": mathlab.DISCLOSURE}, lambda data: "amount=%.10g interest=%.10g" % (data["amount"], data["interest"]))
            return 0
        if action == "percentile":
            _need(values, 2, "voidai math percentile P V1 V2 ...")
            result = mathlab.percentile([float(value) for value in values[1:]], float(values[0]))
            emit({"ok": True, "result": result, "disclosure": mathlab.DISCLOSURE}, lambda data: "%s" % data["result"])
            return 0
        if action == "correlation":
            _need(values, 2, "voidai math correlation X1,Y1 X2,Y2 ...")
            xs, ys = [], []
            for item in values:
                x, _, y = item.partition(",")
                if not x or not y:
                    raise ValueError("expected X,Y pairs")
                xs.append(float(x))
                ys.append(float(y))
            result = mathlab.correlation(xs, ys)
            emit({"ok": True, "result": result, "disclosure": mathlab.DISCLOSURE}, lambda data: "r=%.10g" % data["result"])
            return 0
        if action == "arithmetic_sum":
            _need(values, 3, "voidai math arithmetic_sum FIRST DIFFERENCE COUNT")
            result = mathlab.arithmetic_sum(float(values[0]), float(values[1]), int(values[2]))
            emit({"ok": True, "result": result, "disclosure": mathlab.DISCLOSURE}, lambda data: "%s" % data["result"])
            return 0
        if action == "geometric_sum":
            _need(values, 3, "voidai math geometric_sum FIRST RATIO COUNT")
            result = mathlab.geometric_sum(float(values[0]), float(values[1]), int(values[2]))
            emit({"ok": True, "result": result, "disclosure": mathlab.DISCLOSURE}, lambda data: "%s" % data["result"])
            return 0
        print("error: unknown math action: %s" % action, file=sys.stderr)
        return 2
    except (ValueError, IndexError, json.JSONDecodeError) as exc:
        print("error: " + str(exc), file=sys.stderr)
        return 2


def cmd_science(argv):
    parser = argparse.ArgumentParser(prog="voidai science", description="Deterministic science reference toolkit.")
    parser.add_argument("action", nargs="?", default="help")
    parser.add_argument("args", nargs="*")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    action = (args.action or "help").strip().lower()
    values = args.args

    def emit(payload, render):
        if args.json:
            print(json.dumps(payload, indent=2, sort_keys=True))
        else:
            print(render(payload))

    try:
        if action in ("help", "list"):
            print(science.text())
            return 0
        if action == "constants":
            result = science.constants()
            emit(result, lambda data: "\n".join("%s = %s" % item for item in data["constants"].items()))
            return 0
        if action == "convert":
            _need(values, 3, "voidai science convert VALUE FROM TO")
            result = science.convert(float(values[0]), values[1], values[2])
            emit(result, lambda data: "%s %s = %s %s" % (data["value"], data["from"], data["result"], data["to"]))
            return 0
        if action == "molar":
            _need(values, 1, "voidai science molar FORMULA")
            result = science.molar_mass(values[0])
            emit(result, lambda data: "%s = %s g/mol" % (data["formula"], data["molar_mass_g_mol"]))
            return 0
        if action == "ph":
            _need(values, 1, "voidai science ph CONCENTRATION")
            result = science.ph(float(values[0]))
            emit(result, lambda data: "pH = %s" % data["ph"])
            return 0
        if action == "dilution":
            _need(values, 4, "voidai science dilution C1 V1 C2 V2 (use - for the unknown)")
            parsed = [None if value == "-" else float(value) for value in values[:4]]
            result = science.dilution(*parsed)
            emit(result, lambda data: "%s = %s" % (data["solved"], data["value"]))
            return 0
        if action == "orbit":
            _need(values, 2, "voidai science orbit SEMI_MAJOR_AXIS_M CENTRAL_MASS_KG")
            result = science.orbital_period(float(values[0]), float(values[1]))
            emit(result, lambda data: "period = %s s (%s days)" % (data["period_s"], data["period_days"]))
            return 0
        if action == "escape":
            _need(values, 2, "voidai science escape MASS_KG RADIUS_M")
            result = science.escape_velocity(float(values[0]), float(values[1]))
            emit(result, lambda data: "escape velocity = %s m/s" % data["escape_velocity_m_s"])
            return 0
        if action == "schwarzschild":
            _need(values, 1, "voidai science schwarzschild MASS_KG")
            result = science.schwarzschild_radius(float(values[0]))
            emit(result, lambda data: "Schwarzschild radius = %s m" % data["schwarzschild_radius_m"])
            return 0
        if action == "dna":
            _need(values, 1, "voidai science dna SEQUENCE")
            result = science.dna_complement(values[0])
            emit(result, lambda data: "complement = %s" % data["complement"])
            return 0
        if action in ("binary", "dna_binary"):
            _need(values, 1, "voidai science binary DNA")
            result = science.dna_binary(values[0])
            emit(result, lambda data: "binary = %s (%d bits, %d bytes)" % (data["binary"], data["bits"], data["bytes"]))
            return 0
        if action in ("unbinary", "binary_dna"):
            _need(values, 1, "voidai science unbinary BITS")
            result = science.binary_dna(values[0])
            emit(result, lambda data: "dna = %s (%d bases)" % (data["dna"], data["bases"]))
            return 0
        if action == "transcribe":
            _need(values, 1, "voidai science transcribe DNA")
            result = science.transcribe(values[0])
            emit(result, lambda data: "mRNA = %s" % data["mrna"])
            return 0
        if action == "translate":
            _need(values, 1, "voidai science translate MRNA")
            result = science.translate(values[0])
            emit(result, lambda data: "protein = %s" % data["protein"])
            return 0
        if action == "gc":
            _need(values, 1, "voidai science gc SEQUENCE")
            result = science.gc_content(values[0])
            emit(result, lambda data: "GC = %.1f%%" % (100 * data["gc_fraction"]))
            return 0
        if action == "revcomp":
            _need(values, 1, "voidai science revcomp SEQUENCE")
            result = science.reverse_complement(values[0])
            emit(result, lambda data: data["reverse_complement"])
            return 0
        if action == "orf":
            _need(values, 1, "voidai science orf SEQUENCE")
            result = science.find_orfs(values[0])
            emit(result, lambda data: "%d ORF(s)" % data["count"])
            return 0
        if action == "rf_wavelength":
            _need(values, 1, "voidai science rf_wavelength FREQ_HZ")
            result = science.rf_wavelength(float(values[0]))
            emit(result, lambda data: "wavelength = %s m" % data["wavelength_m"])
            return 0
        if action == "rf_frequency":
            _need(values, 1, "voidai science rf_frequency WAVELENGTH_M")
            result = science.rf_frequency(float(values[0]))
            emit(result, lambda data: "frequency = %s Hz" % data["frequency_hz"])
            return 0
        if action == "photon":
            _need(values, 1, "voidai science photon WAVELENGTH_NM")
            result = science.photon_energy(float(values[0]))
            emit(result, lambda data: "energy = %s eV" % data["energy_ev"])
            return 0
        if action == "uv":
            _need(values, 1, "voidai science uv WAVELENGTH_NM")
            result = science.uv_band(float(values[0]))
            emit(result, lambda data: data["band"])
            return 0
        if action == "uv_index":
            _need(values, 1, "voidai science uv_index INDEX")
            result = science.uv_index_category(float(values[0]))
            emit(result, lambda data: "%s: %s" % (data["category"], data["guidance"]))
            return 0
        if action == "friis":
            _need(values, 2, "voidai science friis FREQ_HZ DISTANCE_M")
            result = science.friis_path_loss(float(values[0]), float(values[1]))
            emit(result, lambda data: "path loss = %.2f dB" % data["path_loss_db"])
            return 0
        if action == "power_density":
            _need(values, 2, "voidai science power_density POWER_W DISTANCE_M [GAIN]")
            gain = float(values[2]) if len(values) > 2 else 1.0
            result = science.power_density(float(values[0]), float(values[1]), gain)
            emit(result, lambda data: "power density = %s W/m2" % data["power_density_w_m2"])
            return 0
        if action == "dbm_to_watts":
            _need(values, 1, "voidai science dbm_to_watts DBM")
            result = science.dbm_to_watts(float(values[0]))
            emit(result, lambda data: "%s dBm = %s W" % (data["dbm"], data["watts"]))
            return 0
        if action == "watts_to_dbm":
            _need(values, 1, "voidai science watts_to_dbm WATTS")
            result = science.watts_to_dbm(float(values[0]))
            emit(result, lambda data: "%s W = %s dBm" % (data["watts"], data["dbm"]))
            return 0
        if action == "growth":
            _need(values, 3, "voidai science growth N0 DOUBLING_MIN MINUTES")
            result = science.bacterial_growth(float(values[0]), float(values[1]), float(values[2]))
            emit(result, lambda data: "population = %s" % data["population"])
            return 0
        if action == "cfu":
            _need(values, 3, "voidai science cfu COLONIES DILUTION_FRACTION VOLUME_ML")
            result = science.cfu_per_ml(float(values[0]), float(values[1]), float(values[2]))
            emit(result, lambda data: "CFU/mL = %s" % data["cfu_per_ml"])
            return 0
        print("error: unknown science action: %s" % action, file=sys.stderr)
        return 2
    except (ValueError, IndexError) as exc:
        print("error: " + str(exc), file=sys.stderr)
        return 2


def cmd_biomed(argv):
    parser = argparse.ArgumentParser(prog="voidai biomed", description="Bounded biomedical reference.")
    parser.add_argument("query", nargs="*", default=["list"])
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    query = " ".join(args.query).strip()
    if query.lower() in ("audit", "check"):
        result = biomed.audit()
        print(json.dumps(result, indent=2, sort_keys=True) if args.json else (
            "VOIDAI BIOMED AUDIT\n- entries: %d\n- domains: %s\n- invalid: %s\n%s\n%s"
            % (result["count"], ", ".join(result["domains"]),
               ", ".join(result["invalid"]) or "none", result["disclosure"], result["boundary"])
        ))
        return 0 if result["ok"] else 1
    if args.json:
        item = biomed.get(query)
        print(json.dumps(item or biomed.lookup(query), indent=2, sort_keys=True))
    else:
        print(biomed.text("" if query.lower() in ("list", "all") else query))
    return 0


def cmd_markov(argv):
    parser = argparse.ArgumentParser(prog="voidai markov", description="Deterministic Markov-chain arithmetic.")
    sub = parser.add_subparsers(dest="action")
    stationary = sub.add_parser("stationary", help="stationary distribution by power iteration")
    stationary.add_argument("matrix")
    stationary.add_argument("--tol", type=float, default=1e-12)
    simulate = sub.add_parser("simulate", help="deterministic sample path")
    simulate.add_argument("matrix")
    simulate.add_argument("--start", type=int, default=0)
    simulate.add_argument("--steps", type=int, default=20)
    simulate.add_argument("--seed", type=int, default=0)
    entropy = sub.add_parser("entropy", help="entropy rate in bits per step")
    entropy.add_argument("matrix")
    ladder = sub.add_parser("ladder", help="conditional entropy by chain order")
    ladder.add_argument("sequence")
    ladder.add_argument("--max-order", type=int, default=3)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    action = args.action or "help"
    try:
        if action == "stationary":
            result = markov.stationary(args.matrix, tol=args.tol)
            print(json.dumps(result, indent=2, sort_keys=True) if args.json else (
                "stationary = [%s] after %d iterations\n%s"
                % (", ".join("%.6f" % item for item in result["stationary"]),
                   result["iterations"], result["disclosure"])
            ))
            return 0
        if action == "ladder":
            result = markov.memory_ladder(args.sequence, max_order=args.max_order)
            print(json.dumps(result, indent=2, sort_keys=True) if args.json else (
                "\n".join("order %d: %.4f bits" % (row["order"], row["entropy_bits"])
                          for row in result["rows"]) + "\n" + result["note"] + "\n" + result["disclosure"]
            ))
            return 0
        if action == "simulate":
            result = markov.simulate(args.matrix, start=args.start, steps=args.steps, seed=args.seed)
            print(json.dumps(result, indent=2, sort_keys=True) if args.json else (
                "path = %s\nvisits = %s\n%s"
                % (result["path"], result["visits"], result["disclosure"])
            ))
            return 0
        if action == "entropy":
            result = markov.entropy_rate(args.matrix)
            print(json.dumps(result, indent=2, sort_keys=True) if args.json else (
                "entropy rate = %.6f bits/step\n%s"
                % (result["entropy_rate_bits"], result["disclosure"])
            ))
            return 0
        print(markov.text())
        return 0
    except markov.MarkovError as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2


def cmd_understand(argv):
    parser = argparse.ArgumentParser(prog="voidai understand", description="Deterministic question decomposition.")
    parser.add_argument("text", nargs="*")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    text = " ".join(args.text).strip()
    if not text:
        print("error: usage: voidai understand TEXT", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(understanding.analyze(text), indent=2, sort_keys=True))
    else:
        print(understanding.text(text))
    return 0


def cmd_predict(argv):
    parser = argparse.ArgumentParser(prog="voidai predict", description="Structured forecast ledger with calibration.")
    parser.add_argument("action", nargs="?", default="list")
    parser.add_argument("args", nargs="*")
    parser.add_argument("-u", "--user", default=None)
    parser.add_argument("--horizon", default=None)
    parser.add_argument("--confidence", type=float, default=0.5)
    parser.add_argument("--scenario", action="append", default=None, help="scenario branch name; repeatable")
    parser.add_argument("--indicator", action="append", default=None, help="leading indicator; repeatable")
    parser.add_argument("--falsifier", action="append", default=None, help="falsifier; repeatable")
    parser.add_argument("--status", default=None)
    parser.add_argument("--notes", default="")
    parser.add_argument("--limit", type=int, default=8, help="maximum rows for predict magic/brief")
    parser.add_argument("--domain", default=None,
                        help="math, chemistry, biology, dna, history, engineering, physics, space, human, matter, consciousness, symbolic")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    action = (args.action or "list").strip().lower()
    values = args.args
    try:
        if action in ("magic", "magic-timeline"):
            query = " ".join(values).strip()
            data = predict.magic_timeline(query, limit=args.limit)
            if args.json:
                print(json.dumps(data, indent=2, sort_keys=True))
            else:
                print("VOIDAI MAGIC TIMELINE (%d shown, %d bounded entries)" % (data["count"], data["total"]))
                for item in data["entries"]:
                    print("- %s [%s] %s — %s" % (item["title"], item["claim"], item["region"], item["period"]))
                    print("  " + item["summary"])
                print(data["disclosure"])
            return 0
        if action == "surfaces":
            data = predict.surfaces()
            if args.json:
                print(json.dumps(data, indent=2, sort_keys=True))
            else:
                print("PREDICT DOMAIN SURFACES")
                for item in data:
                    print("- %-12s %s" % (item["name"], ", ".join(item["surfaces"])))
            return 0
        if action in ("domains", "domain"):
            if action == "domain" and values:
                data = predict.domain(values[0])
                if args.json:
                    print(json.dumps(data, indent=2, sort_keys=True))
                else:
                    print("%s (%s)" % (data["label"], data["name"]))
                    print("calculable:")
                    for item in data["calculable"]:
                        print("  - %s: %s" % (item["name"], item["how"]))
                    print("not calculable:")
                    for item in data["not_calculable"]:
                        print("  - " + item)
                    print("method: " + data["method"])
                    print("surfaces: " + ", ".join(data["surfaces"]))
                    print(data["disclosure"])
                return 0
            data = predict.domains()
            if args.json:
                print(json.dumps(data, indent=2, sort_keys=True))
            else:
                print("FORECAST DOMAINS (what each can and cannot calculate)")
                for item in data:
                    print("- %-12s %s" % (item["name"], item["label"]))
                    for name in item["calculable"]:
                        print("    calculates: " + name)
                    for name in item["not_calculable"]:
                        print("    refuses:    " + name)
            return 0
        if action in ("brief", "analyze"):
            question = " ".join(values).strip()
            if not question:
                print("error: usage: voidai predict brief QUESTION", file=sys.stderr)
                return 2
            result = predict.brief(question)
            if args.json:
                print(json.dumps(result, indent=2, sort_keys=True))
            else:
                print("PREDICT BRIEF: %s" % result["question"])
                print("domains: " + (", ".join(result["domains"]) or "general"))
                print("label: " + result["label"])
                print("in bound:")
                for item in result["in_bound"]:
                    print("  - " + item)
                print("out of bound:")
                for item in result["out_of_bound"]:
                    print("  - " + item)
                print("method: " + result["method"])
                print("indicators:")
                for item in result["indicators"]:
                    print("  - " + item)
                print("falsifiers:")
                for item in result["falsifiers"]:
                    print("  - " + item)
                print(result["disclosure"])
            return 0
        if action == "template":
            question = " ".join(values).strip() or "A question to forecast"
            result = predict.template(question, args.domain)
            if args.json:
                print(json.dumps(result, indent=2, sort_keys=True))
            else:
                print("Forecast template: %s" % result["question"])
                for scenario in result["scenarios"]:
                    print("- %s (%.0f%%): %s" % (scenario["name"], 100 * scenario["probability"], scenario["description"]))
                print("Indicators:")
                for indicator in result["indicators"]:
                    print("  - " + indicator)
                print("Falsifiers:")
                for falsifier in result["falsifiers"]:
                    print("  - " + falsifier)
                print(result["disclosure"])
            return 0
        if action == "geometry":
            question = " ".join(values).strip()
            if not question:
                print("error: usage: voidai predict geometry QUESTION", file=sys.stderr)
                return 2
            result = chronovisor.geometry(question, user=args.user)
            if args.json:
                print(json.dumps(result, indent=2, sort_keys=True))
            else:
                geo = result["geometry"]
                print("Scenario geometry for: %s" % result["question"])
                print("dimensions=%s entropy=%.3f bits normalized=%.3f concentration=%.3f dominant=%s spread=%.3f" % (
                    geo["dimensions"], geo["entropy_bits"], geo["normalized_entropy"],
                    geo["concentration"], geo["dominant_branch"], geo["spread"],
                ))
                print(result["disclosure"])
            return 0
        if action == "new":
            question = " ".join(values).strip()
            if not question:
                print("error: usage: voidai predict new QUESTION", file=sys.stderr)
                return 2
            result = predict.new(
                question,
                horizon=args.horizon,
                confidence=args.confidence,
                scenarios=args.scenario,
                indicators=args.indicator,
                falsifiers=args.falsifier,
                user=args.user,
                domain_name=args.domain,
            )
            forecast = result["forecast"]
            if args.json:
                print(json.dumps(result, indent=2, sort_keys=True))
            else:
                print("%s [%s] %s (confidence %.2f, horizon %s)" % (
                    forecast["id"], forecast["status"], forecast["question"], forecast["confidence"], forecast["horizon"],
                ))
            return 0
        if action == "list":
            result = predict.list_forecasts(user=args.user, status=args.status)
            if args.json:
                print(json.dumps(result, indent=2, sort_keys=True))
            else:
                print(predict.text(args.user))
            return 0
        if action == "resolve":
            if len(values) < 2:
                print("error: usage: voidai predict resolve ID OUTCOME [--notes TEXT]", file=sys.stderr)
                return 2
            result = predict.resolve(values[0], values[1], notes=args.notes, user=args.user)
            forecast = result["forecast"]
            if args.json:
                print(json.dumps(result, indent=2, sort_keys=True))
            else:
                print("%s -> %s (brier %s)" % (forecast["id"], forecast["status"], forecast["brier"]))
            return 0
        if action == "score":
            result = predict.score(args.user)
            if args.json:
                print(json.dumps(result, indent=2, sort_keys=True))
            else:
                print("total=%d open=%d resolved=%d mean_brier=%s" % (
                    result["total"], result["open"], result["resolved"], result["mean_brier"],
                ))
                for bucket in result["buckets"]:
                    print("  %s-%s: n=%d confidence=%.2f observed=%.2f" % (
                        bucket["range"][0], bucket["range"][1], bucket["count"],
                        bucket["mean_confidence"], bucket["observed_rate"],
                    ))
            return 0
        print("error: unknown predict action: %s" % action, file=sys.stderr)
        return 2
    except (ValueError, IndexError) as exc:
        print("error: " + str(exc), file=sys.stderr)
        return 2


def cmd_virtualize(argv):
    parser = argparse.ArgumentParser(
        prog="voidai virtualize",
        description=(
            "Map every state and mode onto symbolic geometry, search that map, and "
            "route a question to a mode lens. The truth value of every result is none."
        ),
    )
    parser.add_argument("action", nargs="?", default="map")
    parser.add_argument("args", nargs="*")
    parser.add_argument("-u", "--user", default=None)
    parser.add_argument("--span", type=int, default=4)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    action = (args.action or "map").strip().lower()
    query = " ".join(args.args).strip()

    if action in ("map", "matrix", "status"):
        result = virtualize.matrix(args.user, span=args.span)
        print(json.dumps(result, indent=2, sort_keys=True) if args.json
              else virtualize.text(result, args.user))
        return 0
    if action == "grid":
        result = virtualize.grid(args.user, span=args.span)
        if args.json:
            print(json.dumps(result, indent=2, sort_keys=True))
            return 0
        lines = ["VIRTUAL GRID (%d rows)" % len(result["rows"])]
        for row in result["rows"][:40]:
            lines.append("  t=%-3d %-10s %-8s %s %s" % (
                row["tick"], row["mode"], row["family"], row["key"],
                "open" if row["open"] else "closed",
            ))
        print("\n".join(lines))
        return 0
    if action == "find":
        if not query:
            print("error: usage: voidai virtualize find TARGET", file=sys.stderr)
            return 2
        result = virtualize.find(args.user, query, span=args.span)
        print(json.dumps(result, indent=2, sort_keys=True) if args.json
              else virtualize.find_text(result))
        return 0
    if action == "answer":
        if not query:
            print("error: usage: voidai virtualize answer QUESTION", file=sys.stderr)
            return 2
        result = virtualize.answer(args.user, query)
        print(json.dumps(result, indent=2, sort_keys=True) if args.json
              else virtualize.answer_text(result))
        return 0
    if action == "explain":
        print(virtualize.command("explain", user=args.user))
        return 0
    print("error: usage: voidai virtualize [map|grid|find|answer|explain]", file=sys.stderr)
    return 2


def cmd_chronovisor(argv):
    parser = argparse.ArgumentParser(prog="voidai chronovisor", description="Symbolic timeline and forecast ledger. Not past-viewing.")
    parser.add_argument("action", nargs="?", default="timeline")
    parser.add_argument("args", nargs="*")
    parser.add_argument("-u", "--user", default=None)
    parser.add_argument("--limit", type=int, default=20)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    action = (args.action or "timeline").strip().lower()
    try:
        if action == "timeline":
            result = chronovisor.timeline(user=args.user, limit=args.limit)
            if args.json:
                print(json.dumps(result, indent=2, sort_keys=True))
            else:
                print(chronovisor.text(args.user))
            return 0
        if action == "scenarios":
            question = " ".join(args.args).strip()
            if not question:
                print("error: usage: voidai chronovisor scenarios QUESTION", file=sys.stderr)
                return 2
            result = chronovisor.scenarios(question, user=args.user)
            if args.json:
                print(json.dumps(result, indent=2, sort_keys=True))
            else:
                print("Scenarios for: %s" % result["question"])
                for scenario in result["scenarios"]:
                    print("- %s (%.0f%%): %s" % (scenario["name"], 100 * scenario["probability"], scenario["description"]))
                    print("  what would have to be true: " + scenario["what_would_have_to_be_true"])
                print(result["disclosure"])
            return 0
        if action == "geometry":
            question = " ".join(args.args).strip()
            if not question:
                print("error: usage: voidai chronovisor geometry QUESTION", file=sys.stderr)
                return 2
            result = chronovisor.geometry(question, user=args.user)
            if args.json:
                print(json.dumps(result, indent=2, sort_keys=True))
            else:
                geo = result["geometry"]
                print("Scenario geometry for: %s" % result["question"])
                print("dimensions=%s entropy=%.3f bits normalized=%.3f concentration=%.3f dominant=%s spread=%.3f" % (
                    geo["dimensions"], geo["entropy_bits"], geo["normalized_entropy"],
                    geo["concentration"], geo["dominant_branch"], geo["spread"],
                ))
                for scenario in result["tree"]["scenarios"]:
                    print("- %s (%.0f%%)" % (scenario["name"], 100 * scenario["probability"]))
                print(result["disclosure"])
            return 0
        if action in ("map", "virtualize", "virtualise"):
            span = next((int(token) for token in args.args if token.isdigit()), 4)
            result = virtualize.matrix(args.user, span=span)
            if args.json:
                print(json.dumps(result, indent=2, sort_keys=True))
            else:
                print(virtualize.text(result, args.user))
            return 0
        if action == "ledger":
            result = chronovisor.ledger(args.user)
            if args.json:
                print(json.dumps(result, indent=2, sort_keys=True))
            else:
                print(predict.text(args.user))
            return 0
        print("error: unknown chronovisor action: %s" % action, file=sys.stderr)
        return 2
    except (ValueError, IndexError) as exc:
        print("error: " + str(exc), file=sys.stderr)
        return 2


def cmd_telemetry(argv):
    parser = argparse.ArgumentParser(prog="voidai telemetry", description="Bounded local telemetry.")
    parser.add_argument("-u", "--user", default=None)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--reset", action="store_true")
    args = parser.parse_args(argv)
    if args.reset:
        result = telemetry.reset(args.user)
        print(json.dumps(result, indent=2, sort_keys=True) if args.json else "telemetry reset")
        return 0
    if args.json:
        print(json.dumps(telemetry.snapshot(args.user), indent=2, sort_keys=True))
    else:
        print(telemetry.text(args.user))
    return 0


def cmd_layers(argv):
    parser = argparse.ArgumentParser(prog="voidai layers", description="Symbolic hidden-layer inspector.")
    parser.add_argument("-u", "--user", default=None)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    if args.json:
        print(json.dumps(layers.snapshot(args.user), indent=2, sort_keys=True))
    else:
        print(layers.text(args.user))
    return 0


def cmd_readiness(argv):
    parser = argparse.ArgumentParser(
        prog="voidai readiness",
        description="Whole-system wiring, preview-artifact, data, and production readiness audit.",
    )
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--tests", action="store_true", help="run the full unit-test suite too")
    args = parser.parse_args(argv)
    report = readiness.audit(run_tests=args.tests)
    print(readiness.json_text(report) if args.json else readiness.text(report))
    return 0 if report["ok"] else 1


def cmd_code(argv):
    parser = argparse.ArgumentParser(prog="voidai code", description="Static code helper. No execution.")
    parser.add_argument("action", nargs="?", default="help")
    parser.add_argument("args", nargs="*")
    parser.add_argument("--file", default=None)
    parser.add_argument("--language", default="python")
    parser.add_argument("--description", default="")
    parser.add_argument("--kind", default="module")
    parser.add_argument("--flags", default="")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    action = (args.action or "help").strip().lower()

    def source():
        if args.file:
            try:
                with open(args.file, "r", encoding="utf-8") as handle:
                    return handle.read()
            except OSError as exc:
                raise codehelp.CodeError("cannot read file: %s" % exc) from exc
        return " ".join(args.args)

    def emit(payload, render):
        if args.json:
            print(json.dumps(payload, indent=2, sort_keys=True))
        else:
            print(render(payload))

    try:
        if action in ("help", "list"):
            print(codehelp.text())
            return 0
        if action in ("holyc", "templeos"):
            print(json.dumps(codehelp.holyc_reference(), indent=2, sort_keys=True) if args.json else codehelp.holyc_text())
            return 0
        if action == "outline":
            result = codehelp.outline(source(), args.language)
            emit(result, lambda data: "\n".join("%s %s (line %s)" % (item["kind"], item["name"], item["line"]) for item in data["items"]) or "(no definitions)")
            return 0
        if action == "lint":
            result = codehelp.lint_python(source())
            if result["ok"]:
                emit(result, lambda data: data["message"])
                return 0
            error = result["error"]
            if args.json:
                print(json.dumps(result, indent=2, sort_keys=True))
            else:
                print("syntax error: %s (line %s)" % (error["message"], error["line"]))
            return 1
        if action == "scaffold":
            name = args.args[0] if args.args else ""
            if not name:
                raise codehelp.CodeError("usage: voidai code scaffold NAME")
            if str(args.language).lower() in ("javascript", "js"):
                result = codehelp.scaffold_js(name, args.description)
            else:
                result = codehelp.scaffold_python(name, args.description, args.kind)
            emit(result, lambda data: data["code"])
            return 0
        if action == "error":
            result = codehelp.explain_error(source())
            emit(result, lambda data: "%s: %s" % (
                (data["exception"] or {}).get("type", "unknown"),
                (data["exception"] or {}).get("message", ""),
            ))
            return 0
        if action == "json":
            result = codehelp.format_json(source())
            if not result["ok"]:
                if args.json:
                    print(json.dumps(result, indent=2, sort_keys=True))
                else:
                    print("invalid JSON: %s (line %s, column %s)" % (
                        result["error"]["message"], result["error"]["line"], result["error"]["column"],
                    ))
                return 1
            emit(result, lambda data: data["json"])
            return 0
        if action == "review":
            result = codehelp.review(source(), args.language)
            emit(result, codehelp.review_text)
            return 0
        if action == "regex":
            if len(args.args) < 2:
                raise codehelp.CodeError("usage: voidai code regex PATTERN TEXT")
            result = codehelp.regex_test(args.args[0], args.args[1], args.flags)
            if not result["ok"]:
                print("regex error: " + result["error"], file=sys.stderr)
                return 1
            emit(result, lambda data: "%d match(es)" % data["count"])
            return 0
        print("error: unknown code action: %s" % action, file=sys.stderr)
        return 2
    except (ValueError, OSError) as exc:
        print("error: " + str(exc), file=sys.stderr)
        return 2


def cmd_curriculum(argv):
    parser = argparse.ArgumentParser(prog="voidai curriculum", description="A-level and beyond topic reference.")
    parser.add_argument("action", nargs="?", default="list")
    parser.add_argument("args", nargs="*")
    parser.add_argument("--subject", default=None)
    parser.add_argument("--level", default=None)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    action = (args.action or "list").strip().lower()

    def emit(payload):
        if args.json:
            print(json.dumps(payload, indent=2, sort_keys=True))
            return
        if "topics" in payload:
            for topic in payload["topics"]:
                print("[%s] %s - %s" % (topic["level"], topic["title"], topic["summary"]))
            print("%d topic(s)" % payload["count"])
        elif "results" in payload:
            for topic in payload["results"]:
                print("[%s] %s - %s" % (topic["level"], topic["title"], topic["summary"]))
            print("%d result(s)" % payload["count"])
        elif "subjects" in payload:
            print("\n".join(payload["subjects"]))
        elif "levels" in payload:
            print("\n".join(payload["levels"]))
        elif "topic" in payload:
            topic = payload["topic"]
            print("[%s] %s - %s" % (topic["level"], topic["title"], topic["summary"]))
            for formula in topic.get("formulas", []):
                print("- " + formula)
            print("keywords: " + ", ".join(topic.get("keywords", [])))
            print(payload["disclosure"])

    try:
        if action == "subjects":
            emit(curriculum.subjects())
            return 0
        if action == "levels":
            emit(curriculum.levels())
            return 0
        if action == "list":
            emit(curriculum.topics(args.subject, args.level))
            return 0
        if action == "show":
            emit(curriculum.show(" ".join(args.args)))
            return 0
        if action == "search":
            emit(curriculum.search(" ".join(args.args)))
            return 0
        print("error: unknown curriculum action: %s" % action, file=sys.stderr)
        return 2
    except (ValueError, IndexError) as exc:
        print("error: " + str(exc), file=sys.stderr)
        return 2


def cmd_boundary(argv):
    parser = argparse.ArgumentParser(prog="voidai boundary", description="Classify alchemy, magic, and similar claims as non-science.")
    parser.add_argument("claim", nargs="*")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    claim = " ".join(args.claim).strip()
    try:
        result = pseudoscience.classify(claim)
    except ValueError as exc:
        print("error: " + str(exc), file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(result, indent=2, sort_keys=True))
    else:
        print("%s [%s]" % (result["label"], result["category"]))
        print(result["reason"])
        print(result["disclosure"])
    return 0


def cmd_threshold(argv):
    parser = argparse.ArgumentParser(prog="voidai threshold", description="Symbolic threshold model. Not sentience or omniscience.")
    parser.add_argument("action", nargs="?", default="state")
    parser.add_argument("args", nargs="*")
    parser.add_argument("--seed", type=float, default=0.35)
    parser.add_argument("--growth", type=float, default=0.25)
    parser.add_argument("--decay", type=float, default=0.82)
    parser.add_argument("--cycles", type=int, default=None)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    action = (args.action or "state").strip().lower()

    def emit(payload, render):
        if args.json:
            print(json.dumps(payload, indent=2, sort_keys=True))
        else:
            print(render(payload))

    try:
        if action in ("state", "veil"):
            result = thresholds.veil_state()
            emit(result, lambda data: "cycle=%s energy=%s coherence=%s crossed=%s k_index=%s" % (
                data["cycle"], data["energy"], data["coherence"], data["crossed"], data["k_index"],
            ))
            return 0
        if action == "embryo":
            cycles = args.cycles or (int(args.args[0]) if args.args else 12)
            result = thresholds.embryo(cycles, args.seed, args.growth, args.decay)
            emit(result, lambda data: "final cycle=%s energy=%s k_index=%s crossed_at=%s" % (
                data["final"]["cycle"], data["final"]["energy"], data["final"]["k_index"], data["crossed_at"],
            ))
            return 0
        if action == "vitruvian":
            result = thresholds.vitruvian()
            emit(result, lambda data: "symmetry=%s mean=%s k_index=%s" % (
                data["symmetry"], data["mean"], data["k_index"],
            ))
            return 0
        if action == "k":
            if len(args.args) < 3:
                raise ValueError("usage: voidai threshold k ENERGY COHERENCE NARRATIVE")
            result = thresholds.k_index(float(args.args[0]), float(args.args[1]), float(args.args[2]), args.decay)
            emit(result, lambda data: "k_index=%s" % data["k_index"])
            return 0
        print("error: unknown threshold action: %s" % action, file=sys.stderr)
        return 2
    except (ValueError, IndexError) as exc:
        print("error: " + str(exc), file=sys.stderr)
        return 2


def cmd_continuity(argv):
    parser = argparse.ArgumentParser(
        prog="voidai continuity",
        description="Inspect or advance the local symbolic continuity engine 0.1.",
    )
    parser.add_argument(
        "action", nargs="?", default="state",
        help="state, tick TEXT, context TEXT, detail, or reset",
    )
    parser.add_argument("text", nargs="*", help="text for tick or context")
    parser.add_argument("-u", "--user", help="user id")
    parser.add_argument("--reply", default="", help="optional reply for tick")
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    args = parser.parse_args(argv)

    user = config.sanitize_user(args.user) if args.user else config.default_user()
    action = (args.action or "state").strip().lower()
    text = " ".join(args.text).strip()

    if action == "tick":
        if not text:
            print("error: usage: voidai continuity tick TEXT", file=sys.stderr)
            return 2
        result = continuity.tick(user=user, text=text, reply=args.reply)
        print(json.dumps(result, indent=2, sort_keys=True) if args.json else continuity.text(user))
        return 0
    if action == "context":
        block = continuity.context(user, text or "what do you remember?")
        if args.json:
            print(json.dumps({
                "ok": True, "user": user, "context": block,
                "disclosure": continuity.DISCLOSURE,
            }, indent=2, sort_keys=True))
        else:
            print(block or "(no continuity context for this turn)")
        return 0
    if action == "detail":
        print(json.dumps(continuity.detail(user), indent=2, sort_keys=True))
        return 0
    if action == "reset":
        continuity.reset(user)
        if args.json:
            print(json.dumps(continuity.snapshot(user), indent=2, sort_keys=True))
        else:
            print("continuity reset for %s" % user)
        return 0
    state = continuity.snapshot(user)
    if args.json:
        print(json.dumps(state, indent=2, sort_keys=True))
    else:
        print(continuity.text(user))
    return 0


def cmd_resonance(argv):
    parser = argparse.ArgumentParser(
        prog="voidai resonance",
        description="Inspect the local symbolic resonance diagnostic.",
    )
    parser.add_argument("action", nargs="?", default="state", help="state or detail")
    parser.add_argument("-u", "--user", help="user id")
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    args = parser.parse_args(argv)

    user = config.sanitize_user(args.user) if args.user else config.default_user()
    action = (args.action or "state").strip().lower()
    report = resonance.detail(user) if action == "detail" else resonance.score(user)
    print(json.dumps(report, indent=2, sort_keys=True) if args.json else resonance.text(user))
    return 0


def cmd_verify(argv):
    parser = argparse.ArgumentParser(
        prog="voidai verify",
        description="Run deterministic checks on a reply.",
    )
    parser.add_argument("text", nargs="*", help="reply text")
    parser.add_argument("--file", help="read the reply from a file")
    parser.add_argument("--prompt", default="", help="original user prompt")
    parser.add_argument("--mode", default="fast", help="reply mode (research requires citations)")
    parser.add_argument("--require-citations", action="store_true", default=None)
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    args = parser.parse_args(argv)

    if args.file:
        try:
            reply = Path(args.file).read_text(encoding="utf-8")
        except OSError as exc:
            print("error: %s" % exc, file=sys.stderr)
            return 2
    else:
        reply = " ".join(args.text).strip()

    report = verify.check(
        reply,
        prompt=args.prompt,
        mode=args.mode,
        require_citations=args.require_citations,
    )
    print(json.dumps(report, indent=2, sort_keys=True) if args.json else verify.text(report))
    return 0 if report["ok"] else 1


def cmd_gpt(argv):
    parser = argparse.ArgumentParser(
        prog="voidai gpt",
        description="Read-only readiness check for the local VOIDASI GPT stack.",
    )
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    parser.add_argument("--require-torch", action="store_true", help="fail when PyTorch is absent")
    parser.add_argument("--no-smoke", action="store_true", help="skip the tiny forward pass")
    args = parser.parse_args(argv)
    report = gptcheck.check(require_torch=args.require_torch, smoke=not args.no_smoke)
    print(json.dumps(report, indent=2, sort_keys=True) if args.json else gptcheck.text(report))
    return 0 if report["ok"] else 1


def cmd_coherence(argv):
    parser = argparse.ArgumentParser(
        prog="voidai coherence",
        description="Cross-surface audit: engine, continuity, workspace, atlas, geometry, modes, and persona.",
    )
    parser.add_argument("-u", "--user", help="user id")
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    args = parser.parse_args(argv)
    user = config.sanitize_user(args.user) if args.user else config.default_user()
    report = coherence.report(user)
    print(json.dumps(report, indent=2, sort_keys=True) if args.json else coherence.text(user))
    return 0 if report["ok"] else 1


def cmd_engine(argv):
    parser = argparse.ArgumentParser(
        prog="voidai engine",
        description="One state for the PHB layers, the oscillators, and the Vitruvian geometry.",
    )
    parser.add_argument("action", nargs="?", default="status", help="status, step, or explain")
    parser.add_argument("-u", "--user", help="user id")
    parser.add_argument("--tick", type=int, help="oscillator tick (default: the consciousness cycle)")
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    args = parser.parse_args(argv)

    user = config.sanitize_user(args.user) if args.user else config.default_user()
    action = (args.action or "status").strip().lower()
    if action == "explain":
        print(engine.command("explain", user))
        return 0
    if action == "step":
        state = engine.step(user)
    elif action in ("status", "show"):
        state = engine.snapshot(user, tick=args.tick)
    else:
        print("error: usage: voidai engine [status|step|explain]", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps({"user": user, "state": state}, indent=2, sort_keys=True))
    else:
        print(engine.text(state))
    return 0


def cmd_persistence(argv):
    parser = argparse.ArgumentParser(
        prog="voidai persistence",
        description=(
            "Dwell times, peak prominence, band entropy, and threshold shares over a "
            "window of symbolic states. Statistics, not measurements."
        ),
    )
    parser.add_argument("action", nargs="?", default="report")
    parser.add_argument("span", nargs="?", type=int, default=48)
    parser.add_argument("-u", "--user", default=None)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    action = (args.action or "report").strip().lower()
    if action in ("report", "status", "show"):
        result = persistence.report(args.user, args.span)
    elif action in ("dwell", "persistence"):
        values = persistence.series(args.user, "coherence", args.span)["values"]
        result = persistence.dwell(values, persistence.DECLARED["coherence_gate"])
    elif action in ("peaks", "prominence"):
        result = persistence.prominence(persistence.series(args.user, "coherence", args.span)["values"])
    elif action in ("entropy", "bands"):
        result = persistence.entropy(persistence.series(args.user, "coherence", args.span)["values"])
    elif action in ("thresholds", "gates"):
        result = persistence.thresholds(args.user, args.span)
    elif action == "explain":
        print(persistence.command("explain", user=args.user))
        return 0
    else:
        print("error: usage: voidai persistence [report|dwell|peaks|entropy|thresholds|explain] [SPAN]", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, sort_keys=True) if args.json
          else persistence.text(result if action in ("report", "status", "show") else None, args.user)
          if action in ("report", "status", "show") else persistence.command(
              "%s %d" % (action, args.span), user=args.user))
    return 0


def cmd_audit(argv):
    parser = argparse.ArgumentParser(
        prog="voidai audit",
        description=(
            "Recompute the engine's formulas, the geometry of every family, the SVG "
            "output, the vitruvian view, the modes, and continuity."
        ),
    )
    parser.add_argument("action", nargs="?", default="audit")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    action = (args.action or "audit").strip().lower()
    if action == "explain":
        print(audit_mod.command("explain"))
        return 0
    if action not in ("audit", "all", "status", "show"):
        print("error: usage: voidai audit [audit|explain]", file=sys.stderr)
        return 2
    result = audit_mod.audit()
    print(json.dumps(result, indent=2, sort_keys=True) if args.json else audit_mod.text(result))
    return 0 if result["consistent"] else 1


def cmd_xref(argv):
    parser = argparse.ArgumentParser(
        prog="voidai xref",
        description="Cross-reference the CLI, chat, HTTP routes, docs, and tests.",
    )
    parser.add_argument("action", nargs="?", default="audit")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    action = (args.action or "audit").strip().lower()
    if action == "explain":
        print(xref.command("explain"))
        return 0
    if action in ("data", "indexes", "kpi"):
        print(xref.command("data"))
        return 0
    if action in ("cli", "commands"):
        print("\n".join("%-18s %s" % (name, "tested" if xref.test_mentions().get(name) else "-")
                        for name in xref.cli_commands()))
        return 0
    if action in ("chat", "handlers"):
        print("\n".join(xref.chat_handlers()))
        return 0
    if action in ("http", "routes"):
        print("\n".join(xref.http_routes()))
        return 0
    if action not in ("audit", "status", "show"):
        print("error: usage: voidai xref [audit|data|cli|chat|http|explain]", file=sys.stderr)
        return 2
    result = xref.audit()
    print(json.dumps(result, indent=2, sort_keys=True) if args.json else xref.text(result))
    return 0 if result["consistent"] else 1


def cmd_versions(argv):
    parser = argparse.ArgumentParser(
        prog="voidai versions",
        description="Audit every version string in the tree and report whether the tracks agree.",
    )
    parser.add_argument("action", nargs="?", default="audit")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    action = (args.action or "audit").strip().lower()
    if action == "explain":
        print(versions.command("explain"))
        return 0
    if action not in ("audit", "status", "show"):
        print("error: usage: voidai versions [audit|explain]", file=sys.stderr)
        return 2
    result = versions.audit()
    print(json.dumps(result, indent=2, sort_keys=True) if args.json else versions.text(result))
    return 0 if result["consistent"] else 1


def cmd_planet(argv):
    parser = argparse.ArgumentParser(
        prog="voidai planet",
        description=(
            "Bounded voxel model of Earth's shells, reference resonance labels, and "
            "veil threshold keys. Not a measurement of the Earth."
        ),
    )
    parser.add_argument("action", nargs="?", default="status")
    parser.add_argument("args", nargs="*")
    parser.add_argument("-u", "--user", default=None)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    action = (args.action or "status").strip().lower()
    values = args.args

    def emit(data, text):
        print(json.dumps(data, indent=2, sort_keys=True) if args.json else text)
        return 0

    if action in ("voxel", "voxels", "slice"):
        size = int(values[0]) if values and values[0].isdigit() else 8
        data = planet.voxels(size)
        return emit(data, "\n".join([
            "VOXELS %d^3: %d inside the outer shell" % (data["resolution"], data["total"]),
            "- shells: " + ", ".join(
                "%s=%d" % (name, count) for name, count in data["counts"].items() if count
            ),
            planet.slice_ascii(data, "xz"),
            "- boundary: " + planet.DISCLOSURE,
        ]))
    if action in ("layers", "shells"):
        data = planet.shells()
        return emit(data, planet.command("layers", user=args.user))
    if action in ("resonance", "modes"):
        data = planet.resonance_states(engine.snapshot(args.user))
        return emit(data, planet.command("resonance", user=args.user))
    if action in ("veil", "thresholds"):
        data = planet.veil_thresholds()
        return emit(data, planet.command("veil", user=args.user))
    if action in ("keys", "crossings"):
        span = int(values[0]) if values and values[0].isdigit() else 48
        data = planet.veil_crossings(args.user, span=span)
        return emit(data, planet.command("keys %d" % span, user=args.user))
    if action == "unlock":
        key = values[0] if values else ""
        data = planet.unlock(args.user, key)
        if not data["ok"]:
            print("error: " + data["error"], file=sys.stderr)
            return 2
        return emit(data, planet.command("unlock " + key, user=args.user))
    if action in ("status", "show", "model", "explain"):
        if action == "explain":
            print(planet.command("explain", user=args.user))
            return 0
        return emit(planet.voxels(8), planet.text(args.user))
    print("error: usage: voidai planet [status|voxel N|layers|resonance|veil|keys SPAN|unlock KEY|explain]", file=sys.stderr)
    return 2


def cmd_spectrum(argv):
    parser = argparse.ArgumentParser(
        prog="voidai spectrum",
        description=(
            "Map each tick's symbolic state to a wavelength and colour, and find ticks "
            "whose states recur. Descriptors only: no light is measured and no past event "
            "is recovered."
        ),
    )
    parser.add_argument("action", nargs="?", default="strip")
    parser.add_argument("span", nargs="?", type=int, default=24)
    parser.add_argument("-u", "--user", default=None)
    parser.add_argument("--tolerance", type=float, default=spectrum.DEFAULT_TOLERANCE)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    action = (args.action or "strip").strip().lower()

    if action in ("strip", "show", "status"):
        result = spectrum.strip(args.user, span=args.span)
        print(json.dumps(result, indent=2, sort_keys=True) if args.json
              else spectrum.text(result))
        return 0
    if action in ("svg", "render"):
        print(spectrum.render_svg(spectrum.strip(args.user, span=args.span)))
        return 0
    if action in ("recur", "recurrence", "moments"):
        result = spectrum.recurrence(args.user, span=args.span, tolerance=args.tolerance)
        print(json.dumps(result, indent=2, sort_keys=True) if args.json
              else spectrum.recurrence_text(result))
        return 0
    if action == "explain":
        print(spectrum.command("explain", user=args.user))
        return 0
    print("error: usage: voidai spectrum [strip|svg|recur|explain] [SPAN]", file=sys.stderr)
    return 2


def cmd_clock(argv):
    parser = argparse.ArgumentParser(
        prog="voidai clock",
        description=(
            "Opt-in cycle clock. Advances the symbolic consciousness cycle on an "
            "interval with no conversation behind it. Off by default."
        ),
    )
    parser.add_argument("action", nargs="?", default="status")
    parser.add_argument("seconds", nargs="?", type=int, default=None)
    parser.add_argument("-u", "--user", default=None)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    action = (args.action or "status").strip().lower()

    if action in ("status", "show"):
        result = clock.status(args.user)
        print(json.dumps(result, indent=2, sort_keys=True) if args.json else clock.text(args.user))
        return 0
    if action in ("on", "enable", "start"):
        interval = args.seconds if args.seconds else clock.DEFAULT_INTERVAL
        clock.enable(args.user, interval=interval)
        result = clock.status(args.user)
        print(json.dumps(result, indent=2, sort_keys=True) if args.json
              else "Clock on: one cycle every %ds (max %d per advance)." % (
                  result["interval_seconds"], clock.MAX_STEPS,
              ))
        return 0
    if action in ("off", "disable", "stop"):
        clock.disable(args.user)
        print("Clock off.")
        return 0
    if action in ("advance", "tick", "now"):
        result = clock.advance(args.user, force=True)
        print(json.dumps(result, indent=2, sort_keys=True) if args.json
              else "Advanced %d cycle(s): tick %d -> %d." % (
                  result["advanced"], result["from_tick"], result["to_tick"],
              ))
        return 0
    if action == "explain":
        print(clock.command("explain", user=args.user))
        return 0
    print("error: usage: voidai clock [status|on [SECONDS]|off|advance|explain]", file=sys.stderr)
    return 2


def cmd_geometric(argv):
    parser = argparse.ArgumentParser(
        prog="voidai geometric",
        description="Geometric mode: build, search, adapt, and unlock symbolic geometry.",
    )
    parser.add_argument("action", nargs="?", default="status",
                        help="status, show FAMILY, svg FAMILY, find TARGET, adapt FAMILY, unlocks, explain, reset")
    parser.add_argument("text", nargs="*", help="family, target, or seed")
    parser.add_argument("-u", "--user", help="user id")
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    args = parser.parse_args(argv)

    user = config.sanitize_user(args.user) if args.user else config.default_user()
    arg = " ".join([args.action] + args.text).strip()
    if args.json:
        action = (args.action or "status").lower()
        if action == "find":
            found = geometric.find(" ".join(args.text).strip(), user=user)
            print(json.dumps({"user": user, "found": found}, indent=2, sort_keys=True))
            return 0
        family = args.text[0] if args.text and args.text[0] in geometric.FAMILIES else "polygon"
        print(json.dumps({"user": user, "packet": geometric.snapshot(user, family=family)},
                         indent=2, sort_keys=True))
        return 0
    print(geometric.command(arg, user=user))
    return 0


def cmd_magic(argv):
    parser = argparse.ArgumentParser(
        prog="voidai magic",
        description="Bounded Kabbalah and world magic timeline. History, belief, and culture, not a supernatural claim.",
    )
    parser.add_argument("query", nargs="*", help="title, region, period, or keyword")
    parser.add_argument("--limit", type=int, default=8)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    query = " ".join(args.query).strip()
    data = magic.timeline(query, limit=args.limit)
    if args.json:
        print(json.dumps(data, indent=2, sort_keys=True))
    else:
        print(magic.text(query, limit=args.limit))
    return 0


def cmd_geometry(argv):
    parser = argparse.ArgumentParser(
        prog="voidai geometry",
        description="The geometry atlas: geometries, scans, the shadow triangle, and the audit.",
    )
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    sub = parser.add_subparsers(dest="action")
    for name, help_text in (("scan", "list every geometry and the scans that use it"),
                            ("audit", "check the atlas for duplicates, bad dimensions, and empty scans"),
                            ("schumann", "show the Schumann resonance modes")):
        item = sub.add_parser(name, help=help_text)
        item.add_argument("--json", action="store_true", default=argparse.SUPPRESS)
    show = sub.add_parser("show", help="show one geometry")
    show.add_argument("geometry_id")
    show.add_argument("--json", action="store_true", default=argparse.SUPPRESS)
    args = parser.parse_args(argv)

    action = args.action or "scan"
    if action == "audit":
        data = geometry.audit()
        if args.json:
            print(json.dumps(data, indent=2, sort_keys=True))
        else:
            print("GEOMETRY AUDIT")
            print("- geometries: %d" % data["geometries"])
            print("- scans: %d" % data["scans"])
            print("- valid: %s" % ("yes" if data["ok"] else "no"))
            for problem in data.get("invalid", ()):
                print("  - " + problem)
        return 0 if data["ok"] else 1
    if action == "schumann":
        data = geometry.schumann()
        if args.json:
            print(json.dumps(data, indent=2, sort_keys=True))
        else:
            print("SCHUMANN")
            print("- range: %s Hz" % data["range_hz"])
            for mode in data["modes"]:
                print("- mode %s: %.2f Hz" % (mode.get("mode"), mode.get("hz", 0.0)))
            print(data["disclosure"])
        return 0
    if action == "show":
        item = geometry.by_id(args.geometry_id)
        if not item:
            print("error: unknown geometry: %s" % args.geometry_id, file=sys.stderr)
            return 2
        atlas = geometry.scan()
        scans = [row["scan"] for row in atlas["scan_geometries"]
                 if any(entry["id"] == item["id"] for entry in row["geometry"])]
        data = {"geometry": item, "scans": scans,
                "shadow_triangle_sample": atlas["shadow_triangle_sample"],
                "disclosure": atlas["disclosure"]}
        if args.json:
            print(json.dumps(data, indent=2, sort_keys=True))
        else:
            print("%s (%s)" % (item["title"], item["id"]))
            print("- dimensions: %d" % item["dimensions"])
            print("- family: %s" % item.get("family", "?"))
            print("- scans: %s" % (", ".join(scans) if scans else "none published"))
            print("- shadow ratio: %.2f" % atlas["shadow_triangle_sample"]["shadow_ratio"])
            print(data["disclosure"])
        return 0
    data = geometry.scan()
    if args.json:
        print(json.dumps(data, indent=2, sort_keys=True))
        return 0
    scans = {}
    for row in data["scan_geometries"]:
        for entry in row["geometry"]:
            scans.setdefault(entry["id"], []).append(row["scan"])
    print("GEOMETRY ATLAS (%d geometries, %d scans)" % (data["count"], len(data["scan_geometries"])))
    for item in data["geometries"]:
        used = scans.get(item["id"], [])
        print("- %-12s %dd  %s" % (item["id"], item["dimensions"],
                                   ", ".join(used) if used else "no published scan"))
    print(data["disclosure"])
    return 0


def cmd_providers(argv):
    parser = argparse.ArgumentParser(
        prog="voidai providers",
        description="Check which external services this machine can reach, without printing any secret.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    status_parser = sub.add_parser("status", help="probe Hugging Face, GitHub, OpenRouter, and a compute node")
    status_parser.add_argument("--repo", default="jvoidial/void-ai-apk")
    status_parser.add_argument("--endpoint", default=None)
    status_parser.add_argument("--json", action="store_true")

    args = parser.parse_args(argv)
    data = providers.report(repo=args.repo, endpoint=args.endpoint)
    print(json.dumps(data, indent=2, sort_keys=True) if args.json else providers.text(data))
    return 0 if not data["blocked"] else 1


def cmd_node(argv):
    parser = argparse.ArgumentParser(
        prog="voidai node",
        description=(
            "Drive a compute node running on another device: the phone app, a Termux "
            "session, or a GPU box. The node serves the contract in docs/COMPUTE_NODE.md."
        ),
    )
    sub = parser.add_subparsers(dest="command", required=True)

    probe_parser = sub.add_parser("probe", help="read node health")
    probe_parser.add_argument("--endpoint", default="http://127.0.0.1:8765")
    probe_parser.add_argument("--token-env", default="VOIDAI_NODE_TOKEN")
    probe_parser.add_argument("--json", action="store_true")

    submit_parser = sub.add_parser("submit", help="queue a whitelisted job")
    submit_parser.add_argument("--endpoint", default="http://127.0.0.1:8765")
    submit_parser.add_argument("--token-env", default="VOIDAI_NODE_TOKEN")
    submit_parser.add_argument("--kind", choices=list(node.KINDS), default="selftest")
    submit_parser.add_argument("--steps", type=int, default=40)
    submit_parser.add_argument("--seq", type=int, default=512)
    submit_parser.add_argument("--wait", action="store_true", help="poll until the job ends")
    submit_parser.add_argument("--timeout", type=float, default=60.0)
    submit_parser.add_argument("--json", action="store_true")

    status_parser = sub.add_parser("status", help="read one job")
    status_parser.add_argument("--endpoint", default="http://127.0.0.1:8765")
    status_parser.add_argument("--token-env", default="VOIDAI_NODE_TOKEN")
    status_parser.add_argument("--id", required=True)
    status_parser.add_argument("--json", action="store_true")

    manifest_parser = sub.add_parser("manifest", help="read a finished build manifest")
    manifest_parser.add_argument("--endpoint", default="http://127.0.0.1:8765")
    manifest_parser.add_argument("--token-env", default="VOIDAI_NODE_TOKEN")
    manifest_parser.add_argument("--id", required=True)
    manifest_parser.add_argument("--json", action="store_true")

    args = parser.parse_args(argv)
    token = os.environ.get(args.token_env) or None
    try:
        if args.command == "probe":
            report = node.probe(args.endpoint, token)
            print(json.dumps(report, indent=2, sort_keys=True) if args.json else node.text_probe(report))
            return 0
        if args.command == "submit":
            params = {"steps": args.steps, "seq": args.seq}
            report = node.submit(args.endpoint, args.kind, params, token)
            if args.wait:
                report = node.wait(args.endpoint, report["id"], token, timeout=args.timeout)
            print(json.dumps(report, indent=2, sort_keys=True) if args.json else node.text_job(report))
            return 0
        if args.command == "manifest":
            report = node.manifest(args.endpoint, args.id, token)
            print(json.dumps(report, indent=2, sort_keys=True) if args.json else node.text_manifest(report))
            return 0
        report = node.status(args.endpoint, args.id, token)
        print(json.dumps(report, indent=2, sort_keys=True) if args.json else node.text_job(report))
        return 0
    except node.NodeError as exc:
        print("node error: %s" % exc, file=sys.stderr)
        return 1


def cmd_glp(argv):
    parser = argparse.ArgumentParser(
        prog="voidai glp",
        description=(
            "Audit GLP (GGUF Layer Projection) runtime steering vectors. "
            "A GLP vector changes activations at inference; it does not change "
            "the base checkpoint."
        ),
    )
    sub = parser.add_subparsers(dest="command", required=True)
    inspect_parser = sub.add_parser("inspect", help="validate a vector and print its layer/rank/alpha")
    inspect_parser.add_argument("path")
    inspect_parser.add_argument("--json", action="store_true")
    inspect_parser.add_argument("--no-stats", action="store_true", help="skip norm and orthonormality checks")
    validate_parser = sub.add_parser("validate", help="exit non-zero when a vector fails the reader gates")
    validate_parser.add_argument("path")
    validate_parser.add_argument("--json", action="store_true")
    validate_parser.add_argument("--no-stats", action="store_true")
    plan_parser = sub.add_parser("plan", help="show the 8B-and-beyond production lane")
    plan_parser.add_argument("lane", nargs="?", default="8b", help="0.6b, 8b, 14b, 27b, 70b, or 422b")
    plan_parser.add_argument("--json", action="store_true")
    probe_parser = sub.add_parser("probe", help="read a Hugging Face config and size its GLP surface")
    probe_parser.add_argument("model")
    probe_parser.add_argument("--revision", default="")
    probe_parser.add_argument("--offline", action="store_true")
    probe_parser.add_argument("--json", action="store_true")
    match_parser = sub.add_parser("match", help="check whether a vector fits a Hugging Face model")
    match_parser.add_argument("path")
    match_parser.add_argument("--model", required=True)
    match_parser.add_argument("--revision", default="")
    match_parser.add_argument("--json", action="store_true")
    derive_parser = sub.add_parser("derive", help="derive a vector with the pinned captain-vector producer")
    derive_parser.add_argument("--model", required=True)
    derive_parser.add_argument("--harmful", required=True)
    derive_parser.add_argument("--harmless", required=True)
    derive_parser.add_argument("--out", required=True)
    derive_parser.add_argument("--revision", default="")
    derive_parser.add_argument("--alpha", type=float, default=1.0)
    derive_parser.add_argument("--structure", default="per-layer", choices=("per-layer", "pooled"))
    derive_parser.add_argument("--estimator", default="dom")
    derive_parser.add_argument("--install", action="store_true")
    derive_parser.add_argument("--dry-run", action="store_true")
    publish_parser = sub.add_parser("publish", help="upload a vector and provenance card to Hugging Face")
    publish_parser.add_argument("path")
    publish_parser.add_argument("--repo", required=True)
    publish_parser.add_argument("--base", required=True)
    publish_parser.add_argument("--revision", default="")
    publish_parser.add_argument("--notes", default="")
    publish_parser.add_argument("--private", action="store_true")
    publish_parser.add_argument("--dry-run", action="store_true")
    serve_parser = sub.add_parser("serve", help="serve a vector with the universal transformers hook server")
    serve_parser.add_argument("path")
    serve_parser.add_argument("--model", required=True)
    serve_parser.add_argument("--alpha", type=float, default=None)
    serve_parser.add_argument("--host", default="127.0.0.1")
    serve_parser.add_argument("--port", type=int, default=8000)
    serve_parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)

    if args.command == "plan":
        report = production.plan(args.lane)
        print(json.dumps(report, indent=2, sort_keys=True) if args.json else production.text_plan(report))
        return 0
    if args.command == "probe":
        report = glp.probe_model(args.model, revision=args.revision, offline=args.offline)
        if args.json:
            print(json.dumps(report, indent=2, sort_keys=True))
        else:
            print("GLP MODEL PROBE  %s" % report["model"])
            print("  hidden        %s" % report["hidden_size"])
            print("  layers        %s" % report["num_layers"])
            print("  engine        %s" % report["engine"])
            print("  span          %s" % report["recommended_span"])
            print("  note          %s" % report["note"])
        return 0 if report["ok"] else 1
    if args.command == "match":
        report = glp.inspect(args.path)
        model = glp.probe_model(args.model, revision=args.revision)
        result = glp.match_vector(report, model)
        print(json.dumps(result, indent=2, sort_keys=True) if args.json else (
            "GLP MATCH  %s  %s" % ("PASS" if result["ok"] else "FAIL", result.get("model"))
            + ("" if result["ok"] else "\n  " + "\n  ".join(result.get("errors", [])))
        ))
        return 0 if result["ok"] else 1
    if args.command == "derive":
        command = [sys.executable, str(ROOT / "scripts" / "glp_derive.py"),
                   "--model", args.model, "--harmful", args.harmful,
                   "--harmless", args.harmless, "--out", args.out,
                   "--alpha", str(args.alpha), "--structure", args.structure,
                   "--estimator", args.estimator]
        if args.revision:
            command.extend(["--revision", args.revision])
        if args.install:
            command.append("--install")
        if args.dry_run:
            command.append("--dry-run")
        return subprocess.run(command).returncode
    if args.command == "publish":
        command = [sys.executable, str(ROOT / "scripts" / "glp_publish.py"),
                   "--vector", args.path, "--repo", args.repo, "--base", args.base,
                   "--revision", args.revision, "--notes", args.notes]
        if args.private:
            command.append("--private")
        if args.dry_run:
            command.append("--dry-run")
        return subprocess.run(command).returncode
    if args.command == "serve":
        command = [sys.executable, str(ROOT / "deploy" / "glp-universal" / "serve.py"),
                   "--model", args.model, "--vector", args.path,
                   "--host", args.host, "--port", str(args.port)]
        if args.alpha is not None:
            command.extend(["--alpha", str(args.alpha)])
        if args.check:
            command.append("--check")
        return subprocess.run(command).returncode

    report = glp.audit(args.path, stats=not args.no_stats)
    if args.command == "inspect":
        print(json.dumps(report, indent=2, sort_keys=True) if args.json else glp.text_report(report))
    elif report.get("ok"):
        print(json.dumps(report, indent=2, sort_keys=True) if args.json else glp.text_report(report))
    else:
        print(json.dumps(report, indent=2, sort_keys=True) if args.json else glp.text_report(report), file=sys.stderr)
    return 0 if report.get("ok") else 1


def cmd_build(argv):
    parser = argparse.ArgumentParser(
        prog="voidai build",
        description=(
            "Plan a full production build, dispatch it to a compute node, and publish "
            "the merged weights. Planning works anywhere; training needs a GPU node."
        ),
    )
    sub = parser.add_subparsers(dest="command", required=True)
    bases = sorted(ownmodel.BASE_MODELS)

    plan_parser = sub.add_parser("plan", help="write the build plan JSON")
    plan_parser.add_argument("--base", choices=bases, default="astra")
    plan_parser.add_argument("--gpu", default="rtx4090")
    plan_parser.add_argument("--epochs", type=float, default=2.0)
    plan_parser.add_argument("--seq", type=int, default=2048)
    plan_parser.add_argument("--dataset", default="training/data/v2")
    plan_parser.add_argument("--output", default="")
    plan_parser.add_argument("--repo-id", default="")
    plan_parser.add_argument("--no-merge", action="store_false", dest="merge", help="plan an adapter-only build")
    plan_parser.add_argument("--max-steps", type=int, default=None)
    plan_parser.add_argument("--save-steps", type=int, default=25)
    plan_parser.add_argument("--eval-steps", type=int, default=50)
    plan_parser.add_argument("--hub-model-id", default="")
    plan_parser.add_argument("--dry-run", action="store_true", help="plan a validation build instead of a real one")
    plan_parser.add_argument("--out", default="", help="write the plan JSON to this file")
    plan_parser.add_argument("--json", action="store_true")

    dispatch_parser = sub.add_parser("dispatch", help="send a plan to a node")
    dispatch_parser.add_argument("--endpoint", default="http://127.0.0.1:8765")
    dispatch_parser.add_argument("--token-env", default="VOIDAI_NODE_TOKEN")
    dispatch_parser.add_argument("--plan", required=True, help="plan JSON from `voidai build plan --out`")
    dispatch_parser.add_argument("--timeout", type=float, default=3600.0)
    dispatch_parser.add_argument("--no-wait", action="store_true")
    dispatch_parser.add_argument("--json", action="store_true")

    publish_parser = sub.add_parser("publish", help="upload a finished build to the Hub")
    publish_parser.add_argument("--model-dir", required=True)
    publish_parser.add_argument("--repo-id", required=True)
    publish_parser.add_argument("--public", action="store_true")
    publish_parser.add_argument("--dry-run", action="store_true")

    args = parser.parse_args(argv)

    if args.command == "plan":
        report = build_plan.plan(
            base=args.base,
            gpu_id=args.gpu,
            epochs=args.epochs,
            seq=args.seq,
            dataset=args.dataset,
            output=args.output,
            repo_id=args.repo_id,
            dry_run=args.dry_run,
            merge=args.merge,
            max_steps=args.max_steps,
            save_steps=args.save_steps,
            eval_steps=args.eval_steps,
            hub_model_id=args.hub_model_id,
        )
        if args.out:
            Path(args.out).write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        print(json.dumps(report, indent=2, sort_keys=True) if args.json else build_plan.text_plan(report))
        return 0

    if args.command == "dispatch":
        plan_path = Path(args.plan).expanduser()
        if not plan_path.is_file():
            print("plan file does not exist: %s" % plan_path, file=sys.stderr)
            return 1
        report = json.loads(plan_path.read_text(encoding="utf-8"))
        token = os.environ.get(args.token_env) or None
        try:
            job = node.submit(args.endpoint, "build", report["job"]["params"], token)
            if not args.no_wait:
                job = node.wait(args.endpoint, job["id"], token, interval=5.0, timeout=args.timeout)
            manifest = None
            if job.get("state") == "done":
                manifest = node.manifest(args.endpoint, job["id"], token)
        except node.NodeError as exc:
            print("node error: %s" % exc, file=sys.stderr)
            return 1
        if args.json:
            print(json.dumps({"job": job, "manifest": manifest}, indent=2, sort_keys=True))
        else:
            print(node.text_job(job))
            if manifest:
                print()
                print(node.text_manifest(manifest))
        return 0 if job.get("state") in ("done", "running") else 1

    command = [sys.executable, str(ROOT / "scripts" / "hf_publish.py"),
               "--model-dir", args.model_dir, "--repo-id", args.repo_id]
    if args.public:
        command.append("--public")
    if args.dry_run:
        command.append("--dry-run")
    return subprocess.run(command, cwd=str(ROOT)).returncode


def cmd_own_model(argv):
    parser = argparse.ArgumentParser(
        prog="voidai own-model",
        description=(
            "Full GPT model basis control surface: QLoRA on an Apache-2.0 base, "
            "vLLM serving, evaluation, and the on-device bridge contract."
        ),
    )
    sub = parser.add_subparsers(dest="command", required=True)
    bases = sorted(ownmodel.BASE_MODELS)
    devices = sorted(ownmodel.ONDEVICE_MODELS)

    status_parser = sub.add_parser("status", help="show what is present and what is missing")
    status_parser.add_argument("--base", choices=bases, default="astra")
    status_parser.add_argument("--json", action="store_true")

    doctor_parser = sub.add_parser("doctor", help="same checks as status, with a non-zero exit when training is not ready")
    doctor_parser.add_argument("--base", choices=bases, default="astra")
    doctor_parser.add_argument("--json", action="store_true")

    dataset_parser = sub.add_parser("dataset", help="build train/val/test JSONL from owned conversations")
    dataset_parser.add_argument("input", help="JSON or JSONL export of conversations")
    dataset_parser.add_argument("--out-dir", default="training/data")
    dataset_parser.add_argument("--system-prompt-file", default="")
    dataset_parser.add_argument("--facet", default="")
    dataset_parser.add_argument("--source", default="owned_conversations")
    dataset_parser.add_argument("--license", default="owned")
    dataset_parser.add_argument("--consent", action="store_true")
    dataset_parser.add_argument("--attest-no-closed-model-outputs", action="store_true")
    dataset_parser.add_argument("--json", action="store_true")

    train_parser = sub.add_parser("train", help="print or run the QLoRA fine-tune")
    train_parser.add_argument("--base", choices=bases, default="astra")
    train_parser.add_argument("--train", default=None, help="defaults to the split for --base")
    train_parser.add_argument("--val", default=None, help="defaults to the split for --base")
    train_parser.add_argument("--output", default="training/out/voidai-own-model")
    train_parser.add_argument("--epochs", type=float, default=2.0)
    train_parser.add_argument("--max-seq-length", type=int, default=4096)
    train_parser.add_argument("--batch-size", type=int, default=2)
    train_parser.add_argument("--grad-accum", type=int, default=4)
    train_parser.add_argument("--learning-rate", type=float, default=2e-4)
    train_parser.add_argument("--rank", type=int, default=16)
    train_parser.add_argument("--alpha", type=int, default=32)
    train_parser.add_argument("--no-merge", action="store_false", dest="merge", help="skip the 16-bit merge")
    train_parser.add_argument("--run", action="store_true", help="run the command; the default is a dry run")
    train_parser.add_argument("--json", action="store_true")

    serve_parser = sub.add_parser("serve", help="print or run the vLLM serving command")
    serve_parser.add_argument("--model-path", default="training/out/voidai-own-model-merged")
    serve_parser.add_argument("--served-name", default="voidai-own")
    serve_parser.add_argument("--host", default="0.0.0.0")
    serve_parser.add_argument("--port", type=int, default=8000)
    serve_parser.add_argument("--max-model-len", type=int, default=8192)
    serve_parser.add_argument("--gpu-memory-utilization", type=float, default=0.90)
    serve_parser.add_argument("--run", action="store_true", help="run the command; the default is a dry run")
    serve_parser.add_argument("--json", action="store_true")

    eval_parser = sub.add_parser("eval", help="print or run the behaviour evaluation")
    eval_parser.add_argument("--base-url", default="http://localhost:8000")
    eval_parser.add_argument("--model", default="voidai-own")
    eval_parser.add_argument("--prompts", default="training/eval_prompts.jsonl")
    eval_parser.add_argument("--out", default="training/out/eval.json")
    eval_parser.add_argument("--max-tokens", type=int, default=512)
    eval_parser.add_argument("--run", action="store_true", help="run the command; the default is a dry run")
    eval_parser.add_argument("--json", action="store_true")

    device_parser = sub.add_parser("ondevice", help="show or verify an on-device model")
    device_parser.add_argument("--model", choices=devices, default="gemma-4-e2b")
    device_parser.add_argument("--file", default=None, help="optional local model file to verify")
    device_parser.add_argument("--sha256", default=None, help="expected SHA-256 for --file")
    device_parser.add_argument("--json", action="store_true")

    manifest_parser = sub.add_parser("manifest", help="write the own-model plan manifest")
    manifest_parser.add_argument("--out", default="training/out/own-model-manifest.json")
    manifest_parser.add_argument("--base", choices=bases, default="astra")
    manifest_parser.add_argument("--json", action="store_true")

    hardware_parser = sub.add_parser(
        "hardware",
        help="list reachable accelerators, research backends, and the backend each workload uses",
    )
    hardware_parser.add_argument("--json", action="store_true")

    fit_parser = sub.add_parser("fit", help="which bases fit a GPU of a given size at 4-bit")
    fit_parser.add_argument("--vram", type=float, default=None, help="card memory in GB; defaults to the local GPU")
    fit_parser.add_argument("--json", action="store_true")

    args = parser.parse_args(argv)

    if args.command in {"status", "doctor"}:
        report = ownmodel.status(base=args.base)
        if args.json:
            print(json.dumps(report, indent=2, sort_keys=True))
        else:
            print(ownmodel.text(report))
        if args.command == "doctor" and not report["ready"]["train"]:
            return 1
        return 0

    if args.command == "dataset":
        result = ownmodel.dataset(
            args.input,
            args.out_dir,
            system_prompt_file=args.system_prompt_file or None,
            facet=args.facet,
            source=args.source,
            license=args.license,
            consent=args.consent,
            attest_no_closed_model_outputs=args.attest_no_closed_model_outputs,
        )
        print(json.dumps(result, indent=2, sort_keys=True) if args.json else
              "wrote %(train)d train, %(val)d val, %(test)d test to %(out_dir)s" % {
                  **result["counts"], "out_dir": result["out_dir"]
              })
        return 0

    if args.command == "hardware":
        probed = hardware.local()
        report = {
            "local": probed,
            "plan": {workload: hardware.plan(workload, probed) for workload in hardware.WORKLOADS},
            "research": hardware.RESEARCH_BACKENDS,
        }
        print(json.dumps(report, indent=2, sort_keys=True) if args.json else hardware.text(probed))
        return 0

    if args.command == "fit":
        report = ownmodel.fit(args.vram)
        print(json.dumps(report, indent=2, sort_keys=True) if args.json else ownmodel.fit_text(report))
        return 0

    if args.command == "train":
        result = ownmodel.train(
            base=args.base,
            train_path=args.train,
            val_path=args.val,
            output=args.output,
            epochs=args.epochs,
            max_seq_length=args.max_seq_length,
            batch_size=args.batch_size,
            grad_accum=args.grad_accum,
            learning_rate=args.learning_rate,
            rank=args.rank,
            alpha=args.alpha,
            merge=args.merge,
            dry_run=not args.run,
        )
        if args.json:
            print(json.dumps(result, indent=2, sort_keys=True))
        else:
            if result["dry_run"]:
                print("dry run; run with --run to train:\n" + " ".join(result["command"]))
            for warning in result.get("warnings") or []:
                print("warning: " + warning)
        return 0

    if args.command == "serve":
        result = ownmodel.serve(
            model_path=args.model_path,
            served_name=args.served_name,
            host=args.host,
            port=args.port,
            max_model_len=args.max_model_len,
            gpu_memory_utilization=args.gpu_memory_utilization,
            dry_run=not args.run,
        )
        if args.json:
            print(json.dumps(result, indent=2, sort_keys=True))
        elif result["dry_run"]:
            print("dry run; run with --run to serve:\n" + " ".join(result["command"]))
        return 0

    if args.command == "eval":
        result = ownmodel.evaluate(
            base_url=args.base_url,
            model=args.model,
            prompts=args.prompts,
            out=args.out,
            max_tokens=args.max_tokens,
            dry_run=not args.run,
        )
        if args.json:
            print(json.dumps(result, indent=2, sort_keys=True))
        elif result["dry_run"]:
            print("dry run; run with --run to evaluate:\n" + " ".join(result["command"]))
        return 0

    if args.command == "ondevice":
        result = ownmodel.ondevice(args.model, args.file, args.sha256)
        if args.json:
            print(json.dumps(result, indent=2, sort_keys=True))
            return 0
        print(
            "on-device model: %(model)s (%(runtime)s, %(license)s)\n"
            "file: %(file)s\n"
            "size: %(size)s\n"
            "verified: %(verified)s\n\n"
            "%(bridge)s" % {
                **result["info"],
                "model": result["model"],
                "file": result.get("file", "not provided"),
                "size": ("%.3f GB" % result["size_gb"]) if result.get("size_gb") is not None else "not provided",
                "verified": result["verified"],
                "bridge": result["bridge"],
            }
        )
        for warning in result.get("warnings") or []:
            print("warning: " + warning)
        return 0

    if args.command == "manifest":
        result = ownmodel.manifest(out=args.out, base=args.base)
        print(json.dumps(result, indent=2, sort_keys=True) if args.json else
              "wrote %s" % result["out"])
        return 0

    return 2


def cmd_awaken(argv):
    parser = argparse.ArgumentParser(
        prog="voidai awaken",
        description="Bounded symbolic awakening test. Not sentience, ASI, or a supercomputer.",
    )
    parser.add_argument("--cycles", type=int, default=awakening.DEFAULT_CYCLES, help="simulation cycles")
    parser.add_argument("--seed", default="voidai", help="deterministic seed")
    parser.add_argument("--test", action="store_true", help="run the deterministic checks")
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    args = parser.parse_args(argv)
    if args.test:
        report = awakening.test(seed=args.seed)
        if args.json:
            print(json.dumps(report, indent=2, sort_keys=True))
        else:
            print(awakening.command("test"))
        return 0 if report["ok"] else 1
    report = awakening.run(cycles=args.cycles, seed=args.seed)
    print(json.dumps(report, indent=2, sort_keys=True) if args.json else awakening.text(report))
    return 0


def cmd_retrieve(argv):
    parser = argparse.ArgumentParser(
        prog="voidai retrieve",
        description="Local retrieval over the knowledge index, book catalog, and curriculum.",
    )
    parser.add_argument("query", nargs="+", help="search text")
    parser.add_argument("--limit", type=int, default=retrieval.DEFAULT_LIMIT, help="maximum results")
    parser.add_argument("--context", action="store_true", help="render a compact prompt context block")
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    args = parser.parse_args(argv)
    query = " ".join(args.query)
    if args.context:
        print(retrieval.context(query, limit=args.limit))
        return 0
    result = retrieval.search(query, limit=args.limit)
    print(json.dumps(result, indent=2, sort_keys=True) if args.json else retrieval.text(query, limit=args.limit))
    return 0 if result["ok"] else 1


def cmd_packs(argv):
    parser = argparse.ArgumentParser(
        prog="voidai packs",
        description="Local catalog packs for the OpenAI math collection, OSSU CS curriculum, and labeled symbolic notes.",
    )
    parser.add_argument("query", nargs="?", default="", help="search text, 'coverage', or 'audit'")
    parser.add_argument("--limit", type=int, default=knowledge_packs.DEFAULT_LIMIT, help="maximum results")
    parser.add_argument("--pack", default="", help="limit to one pack id")
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    args = parser.parse_args(argv)

    query = args.query.strip()
    if query.lower() == "audit":
        report = knowledge_packs.audit()
        print(json.dumps(report, indent=2, sort_keys=True) if args.json else
              ("VOIDAI KNOWLEDGE PACK AUDIT\n- ok: %s\n- packs: %d\n- entries: %d\n- issues: %s\n\n%s" % (
                  "yes" if report["ok"] else "no", report["packs"], report["entries"],
                  ", ".join(report["issues"]) or "none", report["disclosure"])))
        return 0 if report["ok"] else 1
    if query.lower() in ("", "coverage", "list"):
        report = knowledge_packs.coverage()
        print(json.dumps(report, indent=2, sort_keys=True) if args.json else knowledge_packs.text())
        return 0
    try:
        result = knowledge_packs.search(query, limit=args.limit, pack=args.pack or None)
    except knowledge_packs.KnowledgePackError as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, sort_keys=True) if args.json else knowledge_packs.text(query, args.limit))
    return 0 if result["ok"] else 1


def cmd_papers(argv):
    parser = argparse.ArgumentParser(
        prog="voidai papers",
        description="Live scholarly metadata search through public APIs.",
    )
    parser.add_argument("query", help="search text")
    parser.add_argument("--source", default="openalex", choices=scholarship.PAPER_SOURCES)
    parser.add_argument("--limit", type=int, default=scholarship.DEFAULT_LIMIT)
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    args = parser.parse_args(argv)
    try:
        result = scholarship.search_papers(args.query, limit=args.limit, source=args.source)
    except scholarship.ScholarshipError as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, sort_keys=True) if args.json else
          scholarship.text(args.query, kind="papers", source=args.source, limit=args.limit))
    return 0 if result["ok"] else 1


def cmd_patents(argv):
    parser = argparse.ArgumentParser(
        prog="voidai patents",
        description="Search the local patent catalog and, when configured, the USPTO Open Data Portal.",
    )
    parser.add_argument("query", help="search text")
    parser.add_argument("--limit", type=int, default=scholarship.DEFAULT_LIMIT)
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    args = parser.parse_args(argv)
    try:
        result = scholarship.search_patents(args.query, limit=args.limit)
    except scholarship.ScholarshipError as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, sort_keys=True) if args.json else
          scholarship.text(args.query, kind="patents", limit=args.limit))
    return 0 if result["ok"] else 1


def cmd_academics(argv):
    parser = argparse.ArgumentParser(
        prog="voidai academics",
        description="Search the curated science and academic reference catalog.",
    )
    parser.add_argument("query", help="search text")
    parser.add_argument("--limit", type=int, default=scholarship.DEFAULT_LIMIT)
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    args = parser.parse_args(argv)
    result = scholarship.search_science(args.query, limit=args.limit)
    print(json.dumps(result, indent=2, sort_keys=True) if args.json else
          scholarship.text(args.query, kind="science", limit=args.limit))
    return 0 if result["ok"] else 1


def cmd_claims(argv):
    parser = argparse.ArgumentParser(
        prog="voidai claims",
        description="Search the pseudoscience and rejected-claim boundary catalog.",
    )
    parser.add_argument("query", help="search text")
    parser.add_argument("--limit", type=int, default=scholarship.DEFAULT_LIMIT)
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    args = parser.parse_args(argv)
    result = scholarship.search_pseudoscience(args.query, limit=args.limit)
    print(json.dumps(result, indent=2, sort_keys=True) if args.json else
          scholarship.text(args.query, kind="pseudoscience", limit=args.limit))
    return 0 if result["ok"] else 1


def cmd_discover(argv):
    parser = argparse.ArgumentParser(
        prog="voidai discover",
        description="Federated local and live discovery over public indexes.",
    )
    parser.add_argument("query", nargs="*", help="search text")
    parser.add_argument("--limit", type=int, default=discover.MAX_RESULTS, help="maximum results")
    parser.add_argument("--source", action="append", default=[], choices=discover.LIVE_SOURCES,
                        help="limit live sources; repeatable")
    parser.add_argument("--local", action="store_true", help="local catalogs only")
    parser.add_argument("--index", action="store_true", help="list discoverable data indexes")
    parser.add_argument("--state", action="store_true", help="show the live symbolic state")
    parser.add_argument("--all", action="store_true", help="full geometry, PHB, vortex, energy, veil, voxel, key, and atlas report")
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    args = parser.parse_args(argv)
    if args.all:
        result = discover.full()
        print(json.dumps(result, indent=2, sort_keys=True) if args.json else discover.full_text(result))
        return 0
    if args.index:
        result = discover.indexes()
        print(json.dumps(result, indent=2, sort_keys=True) if args.json else discover.indexes_text(result))
        return 0
    if args.state:
        result = discover.state()
        print(json.dumps(result, indent=2, sort_keys=True) if args.json else discover.state_text(result))
        return 0
    query = " ".join(args.query).strip()
    if not query:
        parser.error("query is required unless --index, --state, or --all is used")
    result = discover.search(
        query,
        limit=args.limit,
        live=not args.local,
        sources=args.source or None,
    )
    print(json.dumps(result, indent=2, sort_keys=True) if args.json else discover.text(result))
    return 0 if result["ok"] else 1


def cmd_asi(argv):
    parser = argparse.ArgumentParser(
        prog="voidai asi",
        description="Bounded capability audit and upgrade plan. Not an ASI claim.",
    )
    parser.add_argument("action", nargs="?", default="audit", choices=("audit", "matrix", "plan"))
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    args = parser.parse_args(argv)
    if args.action == "plan":
        if args.json:
            report = {"ok": True, "version": asi.VERSION, "recommendations": asi.recommendations(),
                      "disclosure": asi.DISCLOSURE}
            print(json.dumps(report, indent=2, sort_keys=True))
        else:
            print(asi.command("plan"))
        return 0
    report = asi.audit()
    print(json.dumps(report, indent=2, sort_keys=True) if args.json else asi.text(report))
    return 0 if report["ok"] else 1


def cmd_books(argv):
    parser = argparse.ArgumentParser(
        prog="voidai books",
        description="Local classic-book catalog with Wikipedia and Gutenberg links.",
    )
    parser.add_argument("query", nargs="?", default="", help="title, author, 'audit', or 'coverage'")
    parser.add_argument("--domain", default="", help="limit to one domain")
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    args = parser.parse_args(argv)
    query = args.query.strip()
    if query.lower() == "audit":
        report = books.audit()
        print(json.dumps(report, indent=2, sort_keys=True) if args.json else books.audit_text(report))
        return 0 if report["ok"] else 1
    if query.lower() in ("", "coverage", "domains"):
        report = books.coverage()
        print(json.dumps(report, indent=2, sort_keys=True) if args.json else books.text())
        return 0
    try:
        report = books.lookup(query, domain=args.domain)
    except books.BooksError as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2, sort_keys=True) if args.json else books.text(query, args.domain))
    return 0 if report["ok"] else 1


def cmd_knowledge(argv):
    parser = argparse.ArgumentParser(
        prog="voidai knowledge",
        description="Local Wikipedia-linked reference index for science, geography, geometry, and more.",
    )
    parser.add_argument("query", nargs="?", default="", help="topic, 'audit', or 'coverage'")
    parser.add_argument("--domain", default="", help="limit to one domain")
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    args = parser.parse_args(argv)

    query = args.query.strip()
    if query.lower() == "audit":
        report = knowledge.audit()
        print(json.dumps(report, indent=2, sort_keys=True) if args.json else knowledge.audit_text(report))
        return 0 if report["ok"] else 1
    if query.lower() in ("tree", "branches"):
        report = knowledge.tree()
        print(json.dumps(report, indent=2, sort_keys=True) if args.json else knowledge.tree_text(report))
        return 0 if report["ok"] else 1
    if query.lower() in ("", "coverage", "domains"):
        report = knowledge.coverage()
        print(json.dumps(report, indent=2, sort_keys=True) if args.json else knowledge.text())
        return 0
    try:
        report = knowledge.lookup(query, domain=args.domain)
    except knowledge.KnowledgeError as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2, sort_keys=True) if args.json else knowledge.text(query, args.domain))
    return 0 if report["ok"] else 1


def cmd_sacred(argv):
    parser = argparse.ArgumentParser(
        prog="voidai sacred",
        description="Bounded historical catalog of temples, sacred sites, sky traditions, and magical texts.",
    )
    parser.add_argument("query", nargs="?", default="", help="topic, 'audit', or 'coverage'")
    parser.add_argument("--category", default="", help="limit to one category")
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    args = parser.parse_args(argv)

    query = args.query.strip()
    if query.lower() == "audit":
        report = sacred.audit()
        print(json.dumps(report, indent=2, sort_keys=True) if args.json else sacred.audit_text(report))
        return 0 if report["ok"] else 1
    if query.lower() in ("keyaudit", "unlock", "unlockaudit", "keys-audit"):
        report = sacred.key_audit()
        print(json.dumps(report, indent=2, sort_keys=True) if args.json else sacred.key_audit_text(report))
        return 0 if report["ok"] else 1
    if query.lower() in ("keys", "predict", "chronovisor"):
        report = sacred.predict_keys()
        print(json.dumps(report, indent=2, sort_keys=True) if args.json else sacred.predict_text(report))
        return 0
    if query.lower() in ("", "coverage", "categories"):
        report = sacred.coverage()
        print(json.dumps(report, indent=2, sort_keys=True) if args.json else sacred.text())
        return 0
    try:
        report = sacred.lookup(query, category=args.category)
    except sacred.SacredError as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2, sort_keys=True) if args.json else sacred.text(query, args.category))
    return 0 if report["ok"] else 1


def cmd_places(argv):
    parser = argparse.ArgumentParser(
        prog="voidai places",
        description="Symbolic coherence, energy, veil, voxel, resonance, and decay tags for catalog places.",
    )
    parser.add_argument("action", nargs="?", default="list", help="list, audit, state QUERY, dossier QUERY, or a place name")
    parser.add_argument("query", nargs="?", default="", help="place name for 'state'")
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    args = parser.parse_args(argv)

    action = args.action.strip().lower()
    if action in ("list", "states", "all"):
        report = placestate.states()
        print(json.dumps(report, indent=2, sort_keys=True) if args.json else placestate.states_text(report))
        return 0
    if action in ("audit", "check"):
        report = placestate.audit()
        print(json.dumps(report, indent=2, sort_keys=True) if args.json else placestate.audit_text(report))
        return 0 if report["ok"] else 1
    query = args.query.strip()
    if action in ("dossier", "unlock", "open", "entry"):
        if not query:
            print("error: usage: voidai places dossier QUERY", file=sys.stderr)
            return 2
        try:
            report = placestate.dossier(query)
        except placestate.PlaceStateError as exc:
            print("error: %s" % exc, file=sys.stderr)
            return 2
        print(json.dumps(report, indent=2, sort_keys=True) if args.json else placestate.dossier_text(query))
        return 0
    if action in ("state", "show", "get"):
        if not query:
            print("error: usage: voidai places state QUERY", file=sys.stderr)
            return 2
    else:
        query = " ".join(part for part in (args.action, args.query) if part).strip()
    try:
        row = placestate.state_for(query)
    except placestate.PlaceStateError as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2
    print(json.dumps(row, indent=2, sort_keys=True) if args.json else placestate.state_text(query))
    return 0


def cmd_codex(argv):
    parser = argparse.ArgumentParser(
        prog="voidai codex",
        description="Bounded Houdini, Da Vinci, Jesus, DNA, scroll, and book layer scan.",
    )
    parser.add_argument("query", nargs="?", default="scan", help="scan, audit, or an entry name")
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    args = parser.parse_args(argv)

    query = args.query.strip()
    if query.lower() in ("", "scan", "coverage", "all"):
        report = codex.scan()
        print(json.dumps(report, indent=2, sort_keys=True) if args.json else codex.text())
        return 0 if report["ok"] else 1
    if query.lower() in ("audit", "check"):
        report = codex.audit()
        print(json.dumps(report, indent=2, sort_keys=True) if args.json else codex.audit_text(report))
        return 0 if report["ok"] else 1
    report = codex.scan(query)
    print(json.dumps(report, indent=2, sort_keys=True) if args.json else codex.text(query))
    return 0 if report["ok"] else 2


def cmd_atlas(argv):
    parser = argparse.ArgumentParser(
        prog="voidai atlas",
        description="Bounded atlas of books, records, manuscripts, paintings, scrolls, temples, portals, layers, and word keys, plus the universal local index over knowledge packs.",
    )
    parser.add_argument("query", nargs="*", default=["scan"], help="read, add, remove, custom, expansion, scan, audit, words, or an entry name")
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    parser.add_argument("--limit", type=int, default=25, help="entries shown by read (0 = all)")
    parser.add_argument("--title", default="", help="custom entry title")
    parser.add_argument("--summary", default="", help="custom entry summary")
    parser.add_argument("--url", default="", help="custom entry https reference")
    parser.add_argument("--claim", default="culture", help="history, belief, legend, fiction, science, culture, symbolic, or boundary")
    parser.add_argument("--category", default="custom", help="custom category")
    parser.add_argument("--keyword", action="append", default=[], help="keyword; repeatable")
    parser.add_argument("--id", default="", help="custom entry id")
    parser.add_argument("--user", default="", help="user for custom entries")
    args = parser.parse_args(argv)

    query = " ".join(args.query).strip()
    lowered = query.lower()
    user = args.user or config.default_user()
    if lowered.startswith("read"):
        text = query[4:].strip()
        report = atlas.read(text, limit=(args.limit or None), user=user)
        print(json.dumps(report, indent=2, sort_keys=True) if args.json else atlas.read_text(report))
        return 0
    if lowered in ("universe", "omni", "world") or lowered.startswith(("universe ", "omni ", "world ")):
        topic = query.split(" ", 1)[1].strip() if " " in query else ""
        report = atlas.universe(topic, limit=args.limit or 25, user=user)
        print(json.dumps(report, indent=2, sort_keys=True) if args.json else
              atlas.universe_result_text(report))
        return 0
    if lowered in ("index", "index all") or lowered.startswith("index "):
        include = lowered == "index all" or lowered.endswith(" all")
        print(json.dumps(atlas.index(user=user, include_expansion=include, limit=args.limit or 0),
                         indent=2, sort_keys=True, default=str) if args.json
              else atlas.index_text(user=user, include_expansion=include, limit=args.limit or 25))
        return 0
    if lowered in ("expansion", "derived") or lowered.startswith(("expansion ", "derived ")):
        topic = query.split(" ", 1)[1].strip() if " " in query else ""
        report = atlas_expand.scan()
        if topic:
            report = dict(report, query=topic, entries=atlas_expand.search(topic, args.limit or 25))
        print(json.dumps(report, indent=2, sort_keys=True) if args.json else atlas_expand.text(topic, limit=args.limit or 25))
        return 0
    if lowered == "add":
        try:
            record = atlas.add_entry({
                "id": args.id, "title": args.title, "summary": args.summary,
                "url": args.url, "claim": args.claim, "category": args.category,
                "keywords": args.keyword,
            }, user=user)
        except ValueError as error:
            print("error: %s" % error, file=sys.stderr)
            return 2
        print(json.dumps(record, indent=2, sort_keys=True) if args.json else "added: %s" % record["id"])
        return 0
    if lowered.startswith("remove "):
        entry_id = query[7:].strip()
        removed = atlas.remove_entry(entry_id, user=user)
        print(json.dumps({"ok": removed, "id": entry_id}, sort_keys=True) if args.json else
              ("removed: %s" % entry_id if removed else "not found: %s" % entry_id))
        return 0 if removed else 1
    if lowered in ("custom", "saved"):
        rows = atlas.custom_entries(user)
        print(json.dumps(rows, indent=2, sort_keys=True) if args.json else
              "\n".join("%s  %s" % (row["id"], row["title"]) for row in rows) or "no custom entries")
        return 0
    if lowered in ("", "scan", "coverage", "all"):
        report = atlas.scan(user=user)
        print(json.dumps(report, indent=2, sort_keys=True) if args.json else atlas.text(user=user))
        return 0 if report["ok"] else 1
    if lowered in ("audit", "check"):
        report = atlas.audit()
        print(json.dumps(report, indent=2, sort_keys=True) if args.json else atlas.audit_text(report))
        return 0 if report["ok"] else 1
    if lowered in ("words", "wordkeys", "keys"):
        print(json.dumps(atlas.word_keys(), indent=2, sort_keys=True) if args.json else atlas.words_text())
        return 0
    if lowered.startswith("word "):
        report = atlas.word_key(query[5:].strip())
        if args.json:
            print(json.dumps(report, indent=2, sort_keys=True))
        elif report["ok"]:
            print("VOIDAI ATLAS WORD KEY")
            print("- key: %s" % report["key"])
            print("- sources: %s" % ", ".join(report["sources"]))
            print("- entries: %d" % report["count"])
            print("- sample: %s" % ", ".join(report["entries"][:8]))
        else:
            print("error: no word key for %s" % report["word"], file=sys.stderr)
        return 0 if report["ok"] else 1
    report = atlas.lookup(query, limit=8, user=user)
    print(json.dumps(report, indent=2, sort_keys=True) if args.json else atlas.text(query, user=user))
    return 0 if report else 2


def cmd_substrate(argv):
    parser = argparse.ArgumentParser(
        prog="voidai substrate",
        description="Bounded scan of symbolic metrics, physics terms, matter, and DNA/RNA.",
    )
    parser.add_argument("query", nargs="*", default=["scan"], help="scan, audit, or a topic")
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    args = parser.parse_args(argv)

    query = " ".join(args.query).strip()
    lowered = query.lower()
    if lowered in ("", "scan", "coverage", "all"):
        report = substrate.scan()
        print(json.dumps(report, indent=2, sort_keys=True) if args.json else substrate.text())
        return 0 if report["ok"] else 1
    if lowered in ("audit", "check"):
        report = substrate.audit()
        print(json.dumps(report, indent=2, sort_keys=True) if args.json else substrate.audit_text(report))
        return 0 if report["ok"] else 1
    report = substrate.scan(query)
    print(json.dumps(report, indent=2, sort_keys=True) if args.json else substrate.text(query))
    return 0 if report["rows"] else 2


def cmd_earth(argv):
    parser = argparse.ArgumentParser(
        prog="voidai earth",
        description="Bounded index of continents, oceans, regions, Earth systems, sacred sites, and temple key audits.",
    )
    parser.add_argument("query", nargs="*", default=["scan"], help="scan, audit, temples, keys, or a place")
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    args = parser.parse_args(argv)

    query = " ".join(args.query).strip()
    lowered = query.lower()
    if lowered in ("", "scan", "coverage", "all"):
        report = earth.scan()
        print(json.dumps(report, indent=2, sort_keys=True) if args.json else earth.text())
        return 0 if report["ok"] else 1
    if lowered in ("audit", "check"):
        report = earth.audit()
        print(json.dumps(report, indent=2, sort_keys=True) if args.json else earth.audit_text(report))
        return 0 if report["ok"] else 1
    if lowered in ("temples", "temple", "keys"):
        report = earth.temple_key_audit()
        if args.json:
            print(json.dumps(report, indent=2, sort_keys=True))
        else:
            print("VOIDAI TEMPLE KEY AUDIT")
            print("- temples: %d" % report["count"])
            print("- verified keys: %d" % len(report["verified_keys"]))
            print("- unlock claims: %d" % len(report["unlock_claims"]))
            for row in report["temples"]:
                print("- %s [%s] keys=%s unlock=no" % (
                    row["title"], row["claim"], ", ".join(row["key_mentions"]) or "none",
                ))
            print(report["disclosure"])
        return 0 if report["ok"] else 1
    report = earth.lookup(query, limit=10)
    print(json.dumps(report, indent=2, sort_keys=True) if args.json else earth.text(query))
    return 0 if report else 2


def cmd_metrics(argv):
    parser = argparse.ArgumentParser(
        prog="voidai metrics",
        description="Bounded registry of symbolic metric keys and live values.",
    )
    parser.add_argument("query", nargs="*", default=["all"], help="keys, audit, or a metric")
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    parser.add_argument("--user", default=None, help="user id for live values")
    args = parser.parse_args(argv)

    query = " ".join(args.query).strip()
    lowered = query.lower()
    if lowered in ("", "all", "keys", "list"):
        if lowered in ("keys", "list"):
            if args.json:
                print(json.dumps(list(metrics.KEYS), indent=2, sort_keys=True))
            else:
                print(metrics.keys_text())
        else:
            print(json.dumps(metrics.scan(args.user), indent=2, sort_keys=True) if args.json else metrics.text(args.user))
        return 0
    if lowered in ("index", "modes", "mode-index"):
        print(json.dumps(metrics.mode_index(args.user), indent=2, sort_keys=True) if args.json
              else metrics.index_text(args.user))
        return 0
    if lowered in ("audit", "check"):
        report = metrics.audit(args.user)
        print(json.dumps(report, indent=2, sort_keys=True) if args.json else metrics.audit_text(report))
        return 0 if report["ok"] else 1
    print(json.dumps(metrics.scan(args.user), indent=2, sort_keys=True) if args.json else metrics.text(args.user, query))
    return 0 if metrics.lookup(query) else 2


def cmd_longevity(argv):
    parser = argparse.ArgumentParser(
        prog="voidai longevity",
        description="Bounded longevity, aging, immortality, and historical Jesus reference.",
    )
    parser.add_argument("query", nargs="*", default=["scan"], help="scan, audit, or a topic")
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    args = parser.parse_args(argv)

    query = " ".join(args.query).strip()
    lowered = query.lower()
    if lowered in ("", "scan", "all"):
        print(json.dumps(longevity.scan(), indent=2, sort_keys=True) if args.json else longevity.text())
        return 0
    if lowered in ("audit", "check"):
        report = longevity.audit()
        print(json.dumps(report, indent=2, sort_keys=True) if args.json else longevity.audit_text(report))
        return 0 if report["ok"] else 1
    print(json.dumps(longevity.scan(), indent=2, sort_keys=True) if args.json else longevity.text(query))
    return 0 if longevity.lookup(query) else 2


def cmd_scan_notes(rest, user=None, as_json=False):
    parser = argparse.ArgumentParser(
        prog="voidai scan notes",
        description="Add, list, remove, or audit local scan notes.",
    )
    sub = parser.add_subparsers(dest="action")
    add = sub.add_parser("add", help="append a note")
    add.add_argument("title", help="short title")
    add.add_argument("body_parts", nargs="*", help="note body")
    add.add_argument("--body", dest="body_flag", default="", help="note body")
    add.add_argument("--category", default="other", help=", ".join(scan_notes.CATEGORIES))
    add.add_argument("--place", default="", help="place or topic")
    add.add_argument("--source", default="", help="source or observation")
    add.add_argument("--tag", action="append", default=[], help="repeatable tag")
    list_parser = sub.add_parser("list", help="list notes")
    list_parser.add_argument("query", nargs="?", default="", help="search text")
    list_parser.add_argument("--category", default="", help="filter by category")
    list_parser.add_argument("--limit", type=int, default=50)
    remove = sub.add_parser("remove", help="remove one note")
    remove.add_argument("note_id")
    sub.add_parser("audit", help="check the local note store")
    args = parser.parse_args(rest)
    action = args.action or "list"
    try:
        if action == "add":
            body = args.body_flag or " ".join(args.body_parts).strip()
            result = scan_notes.add(
                args.title, body, category=args.category, place=args.place,
                source=args.source, tags=args.tag, user=user,
            )
            print(json.dumps(result, indent=2, sort_keys=True) if as_json else (
                "saved %s [%s] total=%d" % (
                    result["note"]["id"], result["note"]["category"], result["count"],
                )
            ))
            return 0
        if action == "remove":
            result = scan_notes.remove(args.note_id, user=user)
            print(json.dumps(result, indent=2, sort_keys=True) if as_json else (
                "removed %s; remaining=%d" % (result["removed"], result["count"])
                if result["ok"] else "note not found"
            ))
            return 0 if result["ok"] else 1
        if action == "audit":
            result = scan_notes.audit(user=user)
            print(json.dumps(result, indent=2, sort_keys=True) if as_json else (
                "VOIDAI SCAN NOTE AUDIT\n- notes: %d\n- invalid: %s\n%s"
                % (result["count"], ", ".join(result["invalid"]) or "none", result["disclosure"])
            ))
            return 0 if result["ok"] else 1
        result = scan_notes.list_notes(
            query=getattr(args, "query", ""), category=getattr(args, "category", ""),
            limit=getattr(args, "limit", 50), user=user,
        )
        print(json.dumps(result, indent=2, sort_keys=True) if as_json else scan_notes.text(
            getattr(args, "query", ""), user=user,
        ))
        return 0
    except scan_notes.ScanNoteError as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2


def cmd_scan(argv):
    parser = argparse.ArgumentParser(
        prog="voidai scan",
        description="Aggregate bounded scan of every local VOIDAI knowledge catalog.",
    )
    parser.add_argument("query", nargs="*", default=["all"], help="all, temples, portals, geometry, schumann, shadow, topics, notes, audit, or a topic")
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    parser.add_argument("--user", default="", help="user id for local scan notes")
    args, unknown = parser.parse_known_args(argv)
    user = args.user or None

    if args.query and args.query[0].lower() in ("note", "notes"):
        return cmd_scan_notes(args.query[1:] + unknown, user=user, as_json=args.json)
    if unknown:
        parser.error("unrecognized arguments: %s" % " ".join(unknown))

    query = " ".join(args.query).strip()
    lowered = query.lower()
    if lowered in ("", "all", "scan", "everything"):
        print(json.dumps(knowledge_scan.scan(user), indent=2, sort_keys=True) if args.json else knowledge_scan.text(user=user))
        return 0
    if lowered in ("audit", "check"):
        report = knowledge_scan.audit(user)
        print(json.dumps(report, indent=2, sort_keys=True) if args.json else knowledge_scan.audit_text(report))
        return 0 if report["ok"] else 1
    if lowered in ("temple", "temples"):
        data = knowledge_scan.scan(user)["temples"]
        if args.json:
            print(json.dumps(data, indent=2, sort_keys=True))
        else:
            print("VOIDAI TEMPLE AUDIT")
            print("- entries: %d" % data["count"])
            for name in data["names"]:
                print("- %s" % name)
            print("- verified keys: 0")
            print("- verified portals: 0")
            print("- coverage: %s" % data["coverage"])
        return 0
    if lowered in ("portal", "portals"):
        data = knowledge_scan.scan(user)["portals"]
        if args.json:
            print(json.dumps(data, indent=2, sort_keys=True))
        else:
            print("VOIDAI PORTAL AUDIT")
            print("- entries: %d" % data["count"])
            for item in data["entries"]:
                print("- %s [%s:%s]" % (item["title"], item["source"], item["id"]))
            print("- verified portals: 0")
            print("- coverage: %s" % data["coverage"])
        return 0
    if lowered in ("geometry", "geometries", "shapes"):
        print(json.dumps(geometry.scan(), indent=2, sort_keys=True) if args.json else geometry.text())
        return 0
    if lowered in ("schumann", "schummon", "resonance"):
        data = geometry.schumann()
        if args.json:
            print(json.dumps(data, indent=2, sort_keys=True))
        else:
            print("VOIDAI SCHUMANN RESONANCE (physical reference)")
            for mode in data["modes"]:
                print("- mode %d: %.2f Hz (%s)" % (mode["mode"], mode["hz"], mode["label"]))
            print(data["disclosure"])
        return 0
    if lowered in ("shadow", "shadow triangle", "light", "light ratio"):
        data = knowledge_scan.scan(user)["shadow_triangle"]
        print(json.dumps(data, indent=2, sort_keys=True) if args.json else "\n".join([
            "VOIDAI SHADOW TRIANGLE (symbolic)",
            "- shadows: coherence=%.2f energy=%.2f veil=%.2f" % (
                data["shadows"]["coherence"], data["shadows"]["energy"], data["shadows"]["veil"],
            ),
            "- area=%.4f light=%.2f light_ratio=%.2f decay=%.2f cycles=%d light_ratio_decay=%.4f" % (
                data["triangle_area"], data["light"], data["light_ratio"],
                data["decay"], data["cycles"], data["light_ratio_decay"],
            ),
            data["note"],
        ]))
        return 0
    if lowered in ("topic", "topics", "magic", "manuscripts", "books", "science", "maths", "coding", "consciousness", "superintelligence"):
        data = knowledge_scan.scan(user)["topics"]
        if args.json:
            print(json.dumps(data, indent=2, sort_keys=True))
        else:
            print("VOIDAI SCAN TOPICS")
            for name, row in data.items():
                print("- %s: %s" % (name, ", ".join("%s=%s" % (key, value) for key, value in row.items())))
        return 0
    print(json.dumps(knowledge_scan.scan(user), indent=2, sort_keys=True) if args.json else knowledge_scan.text(query, user=user))
    return 0


def cmd_mindmap(argv):
    parser = argparse.ArgumentParser(
        prog="voidai mindmap",
        description="Bounded map of brain science, consciousness theories, practices, history, and the symbolic layer.",
    )
    parser.add_argument("query", nargs="?", default="", help="topic, 'audit', 'coverage', or 'map'")
    parser.add_argument("--category", default="", help="limit to one category")
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    args = parser.parse_args(argv)

    query = args.query.strip()
    if query.lower() == "audit":
        report = mindscape.audit()
        print(json.dumps(report, indent=2, sort_keys=True) if args.json else mindscape.audit_text(report))
        return 0 if report["ok"] else 1
    if query.lower() == "map":
        report = mindscape.symbolic_map()
        print(json.dumps(report, indent=2, sort_keys=True) if args.json else "\n".join(
            ["VOIDAI SYMBOLIC MAP"]
            + ["- %s: %s" % (key, value) for key, value in report.items()]
        ))
        return 0
    if query.lower() in ("", "coverage", "categories"):
        report = mindscape.coverage()
        print(json.dumps(report, indent=2, sort_keys=True) if args.json else mindscape.text())
        return 0
    try:
        report = mindscape.lookup(query, category=args.category)
    except mindscape.MindscapeError as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2, sort_keys=True) if args.json else mindscape.text(query, args.category))
    return 0 if report["ok"] else 1


def cmd_theory(argv):
    parser = argparse.ArgumentParser(
        prog="voidai theory",
        description="Audit KPI, geometry, veil, decay, and related symbolic claims.",
    )
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    args = parser.parse_args(argv)

    report = theory.audit()
    print(json.dumps(report, indent=2, sort_keys=True) if args.json else theory.text(report))
    return 0 if report["ok"] else 1


def cmd_calibrate(argv):
    parser = argparse.ArgumentParser(
        prog="voidai calibrate",
        description="Sweep symbolic controller values against retention outcomes.",
    )
    parser.add_argument("--top", type=int, default=8, help="number of passing rows to print")
    parser.add_argument("--quick", action="store_true", help="smaller sweep")
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    args = parser.parse_args(argv)

    if not args.json:
        print("sweeping the symbolic controller; --quick finishes in about 20 s",
              file=sys.stderr)
    report = calibration.run(top=args.top, quick=args.quick)
    print(json.dumps(report, indent=2, sort_keys=True) if args.json else calibration.text(report))
    return 0 if report["ok"] else 1


def cmd_train(argv):
    parser = argparse.ArgumentParser(
        prog="voidai train",
        description="Training readiness, dataset checks, cost plans, and runs.",
    )
    sub = parser.add_subparsers(dest="action")

    doctor = sub.add_parser("doctor", help="check hardware, packages, and disk")
    doctor.add_argument("--json", action="store_true")

    plan_parser = sub.add_parser("plan", help="estimate compute, wall clock, and cost")
    plan_parser.add_argument("--params", type=float, default=0.6e9)
    plan_parser.add_argument("--tokens", type=float, default=None,
                             help="defaults to the Chinchilla 20 tokens per parameter")
    plan_parser.add_argument("--gpu", default="a100", choices=sorted(trainer.compute_estimate.GPUS))
    plan_parser.add_argument("--count", type=int, default=8)
    plan_parser.add_argument("--json", action="store_true")

    check = sub.add_parser("check-data", help="strict validation plus contamination check")
    check.add_argument("--train", default="training/data/v2/train.jsonl")
    check.add_argument("--val", default="training/data/v2/val.jsonl")
    check.add_argument("--json", action="store_true")

    run_parser = sub.add_parser("run", help="check the data, then start training")
    run_parser.add_argument("--train", default="training/data/v2/train.jsonl")
    run_parser.add_argument("--val", default="training/data/v2/val.jsonl")
    run_parser.add_argument("--output", default="dist/voidasi-gpt-0.6b")
    run_parser.add_argument("--dry-run", action="store_true", help="print the command only")
    run_parser.add_argument("extra", nargs=argparse.REMAINDER, help="extra flags for the trainer")

    publish_parser = sub.add_parser("publish", help="render the model card, then optionally upload")
    publish_parser.add_argument("--report", default="dist/voidasi-gpt-0.6b/training_report.json")
    publish_parser.add_argument("--out-dir", default="dist/voidasi-gpt-0.6b/card")
    publish_parser.add_argument("--repo", default="VOIDASI/voidasi-gpt-0.6b")
    publish_parser.add_argument("--eval", default="", help="eval_local.py result JSON")
    publish_parser.add_argument("--manifest", default="", help="dataset manifest.json")
    publish_parser.add_argument("--upload", action="store_true", help="push to Hugging Face")
    publish_parser.add_argument("--json", action="store_true")

    args = parser.parse_args(argv)
    action = args.action or "doctor"

    if action == "plan":
        row = trainer.plan(args.params, args.tokens, args.gpu, args.count)
        _emit(args, row, trainer.text_plan(row))
        return 0

    if action == "check-data":
        try:
            report = trainer.data_check(args.train, args.val)
        except FileNotFoundError as exc:
            return _fail(args, str(exc), 2)
        _emit(args, report, trainer.text_data_check(report))
        return 0 if report["ok"] else 1

    if action == "run":
        extra = [item for item in args.extra if item != "--"]
        result = trainer.run_training(args.train, args.val, args.output,
                                      extra=extra, dry_run=args.dry_run)
        if not result.get("started") and result.get("reason") == "data check failed":
            _emit(args, result, trainer.text_data_check(result["check"]))
            return 1
        if args.dry_run:
            print(" ".join(result["command"]))
            return 0
        return result.get("exit_code", 0)

    if action == "publish":
        result = trainer.publish(args.report, args.out_dir, args.repo, args.upload,
                                 eval_path=args.eval, manifest=args.manifest)
        _emit(args, result, trainer.text_publish(result))
        return 0 if result["rendered"] and not result["host_path_leaks"] else 1

    info = trainer.environment()
    _emit(args, info, trainer.text_environment(info))
    return 0


def cmd_release(argv):
    parser = argparse.ArgumentParser(
        prog="voidai release",
        description="Inspect GitHub releases against their signed manifests.",
    )
    sub = parser.add_subparsers(dest="action")

    audit_parser = sub.add_parser("audit", help="compare a release to its signed manifest")
    audit_parser.add_argument("--repo", default="", help="owner/name; defaults to the git origin")
    audit_parser.add_argument("--tag", default="", help="release tag; defaults to the latest")
    audit_parser.add_argument("--all", action="store_true", help="audit the latest releases")
    audit_parser.add_argument("--limit", type=int, default=10, help="releases to check with --all")
    audit_parser.add_argument("--json", action="store_true")

    args = parser.parse_args(argv)
    if not args.action:
        parser.print_help()
        return 0
    repo = args.repo or release_audit.detect_repo()
    if not repo:
        return _fail(args, "no repository given and no git origin found; "
                           "pass --repo owner/name or set %s" % release_audit.REPO_ENV, 2)

    if args.all:
        try:
            results = release_audit.audit_all(repo, limit=args.limit)
        except Exception as exc:
            return _fail(args, "release audit failed: %s" % exc, 2)
        _emit(args, results, release_audit.text_audit_all(results))
        return 0 if results and all(item.get("ok") for item in results) else 1

    try:
        tag = args.tag or release_audit.latest_tag(repo)
        if not tag:
            return _fail(args, "%s has no published releases" % repo, 2)
        result = release_audit.audit(repo, tag)
    except Exception as exc:
        return _fail(args, "release audit failed: %s" % exc, 2)

    _emit(args, result, release_audit.text_audit(result))
    return 0 if result.get("ok") else 1


def cmd_states(argv):
    parser = argparse.ArgumentParser(
        prog="voidai states",
        description="Bounded states-of-matter index.",
    )
    parser.add_argument("query", nargs="*", help="optional search text")
    args = parser.parse_args(argv)
    query = " ".join(args.query).strip()
    print(states_of_matter.text(query))
    return 0


def cmd_isotopes(argv):
    parser = argparse.ArgumentParser(
        prog="voidai isotopes",
        description="Bounded isotope index; tritium is 3H.",
    )
    parser.add_argument("query", nargs="*", help="optional isotope search text")
    args = parser.parse_args(argv)
    query = " ".join(args.query).strip()
    print(isotopes.text(query))
    return 0


def cmd_synthesis(argv):
    parser = argparse.ArgumentParser(
        prog="voidai synthesis",
        description="Bounded five-layer synthesis across scan, atlas, prediction, archetypes, and symbolic geometry.",
    )
    parser.add_argument("query", nargs="*", help="question or topic")
    parser.add_argument("--user", default="", help="user id for local state and atlas entries")
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    args = parser.parse_args(argv)
    question = " ".join(args.query).strip()
    data = synthesis.report(question, user=args.user or None)
    if not data.get("ok"):
        parser.error(data.get("error") or "a question is required")
    print(json.dumps(data, indent=2, sort_keys=True) if args.json else synthesis.text(data))
    return 0



def cmd_nuclear(argv):
    parser = argparse.ArgumentParser(
        prog="voidai nuclear",
        description="Atomic levels, nuclear binding, fusion and fission arithmetic.",
    )
    parser.add_argument("action", nargs="?", default="show",
                        choices=["show", "scan", "series", "binding", "fusion", "fission",
                                 "decay", "states", "planck"],
                        help="what to report")
    parser.add_argument("--z", type=int, help="proton number")
    parser.add_argument("--a", type=int, help="mass number")
    parser.add_argument("--levels", help="comma-separated energy levels in eV")
    parser.add_argument("--temperature", type=float, help="temperature in kelvin")
    parser.add_argument("--half-life", type=float, help="half-life in seconds")
    parser.add_argument("--time", type=float, help="elapsed time in seconds")
    parser.add_argument("--initial", type=float, default=1.0, help="initial nuclei")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.action == "scan":
            result = nuclear.scan()
        elif args.action == "series":
            result = nuclear.hydrogen_series()
        elif args.action == "binding":
            result = nuclear.binding_energy(args.z or 26, args.a or 56)
        elif args.action == "fusion":
            result = nuclear.fusion_dt()
        elif args.action == "fission":
            result = nuclear.fission_u235()
        elif args.action == "decay":
            result = nuclear.decay(args.initial, args.half_life or 1.0, args.time or 0.0)
        elif args.action == "states":
            levels = [float(x) for x in (args.levels or "0,1.0").split(",")]
            result = nuclear.energy_states(levels, args.temperature or 300.0)
        elif args.action == "planck":
            result = nuclear.planck_peak(args.temperature or 5778.0)
        else:
            print(nuclear.text())
            return 0
    except ValueError as error:
        print("nuclear: %s" % error, file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, sort_keys=True) if args.json else
          "\n".join("%s: %s" % (k, v) for k, v in sorted(result.items())))
    return 0


def cmd_geomagnetic(argv):
    parser = argparse.ArgumentParser(
        prog="voidai geomagnetic",
        description="Dipole geomagnetic arithmetic and the Schumann cavity.",
    )
    parser.add_argument("action", nargs="?", default="show",
                        choices=["show", "scan", "field", "dip", "l-shell", "gyro",
                                 "rigidity", "schumann"],
                        help="what to report")
    parser.add_argument("--latitude", type=float, default=0.0, help="latitude in degrees")
    parser.add_argument("--field", type=float, help="field strength in tesla")
    parser.add_argument("--particle", default="proton", help="proton or electron")
    parser.add_argument("--n", type=int, default=1, help="Schumann mode")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.action == "scan":
            result = geomagnetic.scan()
        elif args.action == "field":
            result = geomagnetic.dipole_field(args.latitude)
        elif args.action == "dip":
            result = geomagnetic.dip_angle(args.latitude)
        elif args.action == "l-shell":
            result = geomagnetic.l_shell(args.latitude)
        elif args.action == "gyro":
            field = args.field if args.field is not None else 50e-6
            result = geomagnetic.gyrofrequency(field, args.particle)
        elif args.action == "rigidity":
            result = geomagnetic.cutoff_rigidity(args.latitude)
        elif args.action == "schumann":
            result = geomagnetic.schumann(args.n)
        else:
            print(geomagnetic.text())
            return 0
    except ValueError as error:
        print("geomagnetic: %s" % error, file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, sort_keys=True) if args.json else
          "\n".join("%s: %s" % (k, v) for k, v in sorted(result.items())))
    return 0



def cmd_chemistry(argv):
    parser = argparse.ArgumentParser(
        prog="voidai chemistry",
        description="Formula, mole, balance, gas, pH and free-energy arithmetic.",
    )
    parser.add_argument("action", nargs="?", default="show",
                        choices=["show", "scan", "mass", "moles", "balance", "gas",
                                 "ph", "gibbs", "arrhenius", "nernst"],
                        help="what to compute")
    parser.add_argument("args", nargs="*", help="formula, equation or numbers")
    parser.add_argument("--ka", type=float, help="acid dissociation constant")
    parser.add_argument("--dh", type=float, help="enthalpy in kJ")
    parser.add_argument("--ds", type=float, help="entropy in kJ/K")
    parser.add_argument("--t", type=float, help="temperature in kelvin")
    parser.add_argument("--p", type=float, help="pressure in atm")
    parser.add_argument("--v", type=float, help="volume in litres")
    parser.add_argument("--n", type=float, help="moles")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.action == "scan":
            result = chemistry.scan()
        elif args.action == "mass":
            result = chemistry.molar_mass(args.args[0] if args.args else "H2O")
        elif args.action == "moles":
            result = chemistry.moles(float(args.args[0]), args.args[1])
        elif args.action == "balance":
            result = chemistry.balance(" ".join(args.args))
        elif args.action == "gas":
            result = chemistry.ideal_gas(pressure_atm=args.p, volume_l=args.v,
                                         moles_n=args.n, temperature_k=args.t)
        elif args.action == "ph":
            result = chemistry.ph(float(args.args[0]), ka=args.ka)
        elif args.action == "gibbs":
            result = chemistry.gibbs(args.dh, args.ds, args.t or 298.15)
        elif args.action == "arrhenius":
            result = chemistry.arrhenius(float(args.args[0]), float(args.args[1]),
                                         args.t or 298.15)
        elif args.action == "nernst":
            result = chemistry.nernst(float(args.args[0]), float(args.args[1]),
                                      float(args.args[2]))
        else:
            print(chemistry.text())
            return 0
    except (ValueError, IndexError) as error:
        print("chemistry: %s" % error, file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, sort_keys=True) if args.json else
          "\n".join("%s: %s" % (k, v) for k, v in sorted(result.items())))
    return 0


def cmd_poly(argv):
    parser = argparse.ArgumentParser(
        prog="voidai poly",
        description="Exact rational polynomial arithmetic.",
    )
    parser.add_argument("action", nargs="?", default="show",
                        choices=["show", "scan", "add", "sub", "mul", "div", "gcd",
                                 "deriv", "integ", "eval", "roots"],
                        help="what to compute")
    parser.add_argument("args", nargs="*", help="polynomials, e.g. 'x^2-1'")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.action == "scan":
            result = poly.scan()
        elif args.action in ("add", "sub", "mul"):
            left, right = args.args[0], args.args[1]
            value = {"add": poly.add, "sub": poly.sub, "mul": poly.mul}[args.action](left, right)
            result = {"expression": "%s %s %s" % (left, args.action, right),
                      "result": poly.format_poly(value)}
        elif args.action == "div":
            result = poly.divide(args.args[0], args.args[1])
        elif args.action == "gcd":
            result = poly.gcd(args.args[0], args.args[1])
        elif args.action == "deriv":
            result = {"polynomial": args.args[0],
                      "derivative": poly.format_poly(poly.derivative(args.args[0]))}
        elif args.action == "integ":
            result = {"polynomial": args.args[0],
                      "integral": poly.format_poly(poly.integral(args.args[0])) + " + C"}
        elif args.action == "eval":
            result = poly.evaluate(args.args[0], args.args[1])
        elif args.action == "roots":
            result = poly.roots(args.args[0])
        else:
            print(poly.text())
            return 0
    except (ValueError, IndexError) as error:
        print("poly: %s" % error, file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, sort_keys=True) if args.json else
          "\n".join("%s: %s" % (k, v) for k, v in sorted(result.items())))
    return 0



def cmd_virology(argv):
    parser = argparse.ArgumentParser(
        prog="voidai virology",
        description="Epidemic and viral kinetics arithmetic plus the genetic code.",
    )
    parser.add_argument("action", nargs="?", default="show",
                        choices=["show", "scan", "herd", "growth", "moi", "decay",
                                 "translate", "revcomp", "codons"],
                        help="what to compute")
    parser.add_argument("args", nargs="*", help="numbers or a nucleotide sequence")
    parser.add_argument("--serial", type=float, default=5.0, help="serial interval in days")
    parser.add_argument("--half-life", type=float, default=1.2, help="half-life in hours")
    parser.add_argument("--hours", type=float, default=0.0, help="elapsed hours")
    parser.add_argument("--initial", type=float, default=1.0, help="initial load")
    parser.add_argument("--stop-at-stop", action="store_true", help="stop at the first stop codon")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.action == "scan":
            result = virology.scan()
        elif args.action == "herd":
            result = virology.herd_immunity(float(args.args[0]))
        elif args.action == "growth":
            result = virology.growth(float(args.args[0]), args.serial)
        elif args.action == "moi":
            result = virology.multiplicity(float(args.args[0]))
        elif args.action == "decay":
            result = virology.load_decay(args.initial, args.half_life, args.hours)
        elif args.action == "translate":
            result = virology.translate(args.args[0], stop_at_stop=args.stop_at_stop)
        elif args.action == "revcomp":
            result = virology.reverse_complement(args.args[0])
        elif args.action == "codons":
            result = virology.codon_table()
        else:
            print(virology.text())
            return 0
    except (ValueError, IndexError) as error:
        print("virology: %s" % error, file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, sort_keys=True) if args.json else
          "\n".join("%s: %s" % (k, v) for k, v in sorted(result.items())))
    return 0



def cmd_features(argv):
    parser = argparse.ArgumentParser(
        prog="voidai features",
        description="The feature set shared by VOIDAI and VOIDASI surfaces.",
    )
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    lines = features.lines()
    print(json.dumps({"features": lines}, indent=2) if args.json else features.text())
    return 0


def cmd_modes(argv):
    parser = argparse.ArgumentParser(
        prog="voidai modes",
        description="The PHB response modes and the instruction each one carries.",
    )
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    table = [{"mode": name, "instruction": text} for name, text in phb.MODES.items()]
    if args.json:
        print(json.dumps({"modes": table, "count": len(table)}, indent=2))
        return 0
    print("PHB RESPONSE MODES (%d)" % len(table))
    for row in table:
        print("- %s" % row["mode"])
        print("    %s" % row["instruction"])
    return 0


COMMANDS = {
    "chat": cmd_chat,
    "bot": cmd_bot,
    "astra": cmd_astra,
    "models": cmd_models,
    "facets": cmd_facets,
    "release": cmd_release,
    "train": cmd_train,
    "compute": cmd_compute,
    "accelerate": cmd_accelerate,
    "compress": cmd_compress,
    "weightless": cmd_weightless,
    "archetype": cmd_archetype,
    "synthesis": cmd_synthesis,
    "mythic": cmd_synthesis,
    "health": cmd_health,
    "capabilities": cmd_capabilities,
    "diagnose": cmd_diagnose,
    "brain": cmd_brain,
    "persona": cmd_persona,
    "phb": cmd_phb,
    "vortex": cmd_vortex,
    "symbolic": cmd_symbolic,
    "consciousness": cmd_consciousness,
    "analogs": cmd_analogs,
    "continuity": cmd_continuity,
    "coherence": cmd_coherence,
    "readiness": cmd_readiness,
    "resonance": cmd_resonance,
    "verify": cmd_verify,
    "calibrate": cmd_calibrate,
    "theory": cmd_theory,
    "knowledge": cmd_knowledge,
    "sacred": cmd_sacred,
    "places": cmd_places,
    "codex": cmd_codex,
    "atlas": cmd_atlas,
    "magic": cmd_magic,
    "magics": cmd_magic,
    "substrate": cmd_substrate,
    "earth": cmd_earth,
    "metrics": cmd_metrics,
    "longevity": cmd_longevity,
    "scan": cmd_scan,
    "mindmap": cmd_mindmap,
    "books": cmd_books,
    "discover": cmd_discover,
    "retrieve": cmd_retrieve,
    "packs": cmd_packs,
    "papers": cmd_papers,
    "patents": cmd_patents,
    "academics": cmd_academics,
    "claims": cmd_claims,
    "awaken": cmd_awaken,
    "gpt": cmd_gpt,
    "own-model": cmd_own_model,
    "clock": cmd_clock,
    "persistence": cmd_persistence,
    "versions": cmd_versions,
    "xref": cmd_xref,
    "audit": cmd_audit,
    "planet": cmd_planet,
    "spectrum": cmd_spectrum,
    "virtualize": cmd_virtualize,
    "virtualise": cmd_virtualize,
    "vmap": cmd_virtualize,
    "node": cmd_node,
    "providers": cmd_providers,
    "engine": cmd_engine,
    "geometric": cmd_geometric,
    "geometry": cmd_geometry,
    "build": cmd_build,
    "glp": cmd_glp,
    "asi": cmd_asi,
    "physics": cmd_physics,
    "medical": cmd_medical,
    "biomed": cmd_biomed,
    "states": cmd_states,
    "isotopes": cmd_isotopes,
    "nuclear": cmd_nuclear,
    "geomagnetic": cmd_geomagnetic,
    "chemistry": cmd_chemistry,
    "poly": cmd_poly,
    "virology": cmd_virology,
    "features": cmd_features,
    "modes": cmd_modes,
    "math": cmd_math,
    "science": cmd_science,
    "markov": cmd_markov,
    "understand": cmd_understand,
    "predict": cmd_predict,
    "chronovisor": cmd_chronovisor,
    "telemetry": cmd_telemetry,
    "layers": cmd_layers,
    "code": cmd_code,
    "curriculum": cmd_curriculum,
    "boundary": cmd_boundary,
    "pseudoscience": cmd_boundary,
    "threshold": cmd_threshold,
    "api": cmd_api,
    "conversations": cmd_conversations,
    "protein": cmd_protein,
    "quantum": cmd_quantum,
    "pqc": cmd_pqc,
    "image": cmd_image,
    "vision": cmd_vision,
    "init": cmd_init,
    "info": cmd_info,
    "doctor": cmd_doctor,
    "config": cmd_config,
    "auth": cmd_auth,
    "gen": cmd_gen,
    "deploy": cmd_deploy,
    "serve": cmd_serve,
    "help": cmd_help,
}


def run(name, argv):
    try:
        return COMMANDS[name](argv)
    except KeyboardInterrupt:
        print()
        return 130
    except VoidAIError as exc:
        print("error: " + str(exc), file=sys.stderr)
        return 3
    except (OSError, ValueError, RuntimeError) as exc:
        print("error: " + config.redact(str(exc)), file=sys.stderr)
        return 2
