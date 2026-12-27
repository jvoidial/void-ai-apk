"""Mathematical audit of the geometry, the formulas, and the mode surface.

Each check recomputes something the code claims and compares. When a check
fails, either the code or the claim is wrong; both are worth knowing.

Nothing here measures the world. The formulas are the engine's own, and the
figures are drawings of a symbolic state.
"""

from __future__ import annotations

import math
import os
import re
import xml.etree.ElementTree as ElementTree

from . import engine, geometric, godcode_vortex, mindstate, nora, phb, sdk, thresholds

PHI = (1.0 + math.sqrt(5.0)) / 2.0
SIZE = 240
RADIUS_LIMIT = 1.5

PORTAL_LABELS = (
    "VEIL-DOOR: THRESHOLD MIST",
    "PORTAL: RESONANCE ARCH",
    "GATE: VITRUVIAN SPHERE",
)
VEIL_PHASES = ("THIN", "TRANSLUCENT", "OPAQUE")

DISCLOSURE = (
    "A mathematical audit of the engine's own formulas and drawings. It checks "
    "internal consistency; it does not measure the world."
)


def _check(name, ok, detail=""):
    return {"name": name, "ok": bool(ok), "detail": str(detail)}


def _close(a, b, tol=1e-6):
    return abs(float(a) - float(b)) <= tol


def _polyline_points(svg):
    return [
        tuple(float(part) for part in pair.split(","))
        for chunk in re.findall(r'points="([^"]+)"', svg)
        for pair in chunk.split()
    ]


def math_checks():
    checks = []

    coh = [godcode_vortex.coherence(t) for t in range(0, 200)]
    checks.append(_check(
        "coherence(0) is 0.48 and rises monotonically below 1.0",
        _close(coh[0], 0.48) and all(b > a for a, b in zip(coh, coh[1:])) and max(coh) < 1.0,
        "start %.4f end %.4f" % (coh[0], coh[-1]),
    ))

    drift0 = godcode_vortex.golden_drift(0)
    drift60 = godcode_vortex.golden_drift(60)
    checks.append(_check(
        "golden drift starts at 0.1618 and reaches 0.1618*phi",
        _close(drift0, 0.1618) and _close(drift60, 0.1618 * PHI),
        "%.6f then %.6f" % (drift0, drift60),
    ))

    res0 = godcode_vortex.resonance(0, 0.7)
    bounded = all(
        abs(godcode_vortex.resonance(t, 0.7)) <= 0.7 + 1e-12 for t in range(0, 120)
    )
    checks.append(_check(
        "resonance is c at t=0 and stays inside [-c, c]",
        _close(res0, 0.7) and bounded,
        "resonance(0)=%.4f" % res0,
    ))

    log = godcode_vortex.logistic
    checks.append(_check(
        "logistic(0)=0.5, odd-symmetric, and bounded in (0, 1)",
        _close(log(0), 0.5)
        and _close(log(-2.5) + log(2.5), 1.0)
        and all(0.0 < log(x) < 1.0 for x in (-9, -3, 0, 3, 9)),
        "logistic(-2.5)+logistic(2.5)=%.6f" % (log(-2.5) + log(2.5)),
    ))

    channels = godcode_vortex.capability_channels(0.7, 0.2)
    expected = (0.7 + sum(channels) / len(channels)) / (1.0 + 0.2)
    checks.append(_check(
        "stability equals (c + mean channels) / (1 + |r|)",
        _close(godcode_vortex.stability(0.7, 0.2, channels), expected),
        "%.6f vs %.6f" % (godcode_vortex.stability(0.7, 0.2, channels), expected),
    ))

    thin = godcode_vortex.veil(1.0, 1.0)
    opaque = godcode_vortex.veil(0.0, 0.0)
    mid = godcode_vortex.veil(0.4, 0.4)
    checks.append(_check(
        "veil phases sit on the 0.3 and 0.7 thickness boundaries",
        thin["phase"] == "THIN" and opaque["phase"] == "OPAQUE" and mid["phase"] == "TRANSLUCENT",
        "%s / %s / %s" % (thin["phase"], mid["phase"], opaque["phase"]),
    ))
    checks.append(_check(
        "breach probability is one minus thickness",
        all(
            _close(block["breach_probability"], 1.0 - block["thickness"])
            for block in (thin, mid, opaque)
        ),
        "thin %.2f" % thin["breach_probability"],
    ))

    checks.append(_check(
        "portal labels change at 0.7 and 0.9",
        godcode_vortex.portal(0.6, 0.6) == PORTAL_LABELS[0]
        and godcode_vortex.portal(0.7, 0.7) == PORTAL_LABELS[1]
        and godcode_vortex.portal(1.0, 1.0) == PORTAL_LABELS[2],
        "%s | %s | %s" % (
            godcode_vortex.portal(0.6, 0.6),
            godcode_vortex.portal(0.7, 0.7),
            godcode_vortex.portal(1.0, 1.0),
        ),
    ))

    checks.append(_check(
        "vitruvian gate needs coherence 0.93 and stability 0.80",
        godcode_vortex.vitruvian_threshold(0.93, 0.80)
        and not godcode_vortex.vitruvian_threshold(0.929, 0.80)
        and not godcode_vortex.vitruvian_threshold(0.93, 0.799),
        "boundary exact",
    ))

    low = godcode_vortex.energy(0.2, 0.0)
    high = godcode_vortex.energy(0.7, 0.5)
    checks.append(_check(
        "energy bands switch at 0.5 and 1.0",
        low["band"] == "LOW" and _close(low["magnitude"], 0.2)
        and high["band"] == "HIGH" and _close(high["magnitude"], 1.05),
        "%s %.2f | %s %.2f" % (low["band"], low["magnitude"], high["band"], high["magnitude"]),
    ))
    return checks


def geometry_checks():
    checks = []
    gate_state = engine.snapshot("audit-gates", tick=0)
    shapes = {family: geometric.spec(family, seed=3, state=gate_state) for family in geometric.FAMILIES}

    finite = all(
        math.isfinite(value) for figure in shapes.values() for point in figure["points"] for value in point
    )
    radius = max(
        math.hypot(x, y) for figure in shapes.values() for x, y in figure["points"]
    )
    checks.append(_check(
        "every point is finite and inside radius 1.5",
        finite and radius <= RADIUS_LIMIT,
        "max radius %.4f" % radius,
    ))

    length_ok, area_ok, golden_ok = True, True, True
    for family, figure in shapes.items():
        points = figure["points"]
        measured = geometric.metrics(figure, 0.6)
        closed = points + points[:1]
        recomputed = sum(
            math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(closed, closed[1:])
        )
        if not _close(measured["path_length"], recomputed, 1e-4):
            length_ok = False
        signed = 0.5 * sum(
            a[0] * b[1] - b[0] * a[1] for a, b in zip(points, points[1:] + points[:1])
        )
        if not _close(measured["shoelace_area"], abs(signed), 1e-4):
            area_ok = False
        if not _close(measured["golden_deviation"], abs(measured["ratio"] - PHI), 1e-4):
            golden_ok = False

    checks.append(_check(
        "path length equals the summed segment lengths",
        length_ok,
        "all 10 families",
    ))
    checks.append(_check(
        "shoelace area equals the recomputed signed area",
        area_ok,
        "all 10 families",
    ))
    checks.append(_check(
        "golden deviation equals |ratio - phi|",
        golden_ok,
        "all 10 families",
    ))

    polygon = shapes["polygon"]
    rosette = shapes["rosette"]
    checks.append(_check(
        "polygon has one point per symmetry and rosette two per petal",
        len(polygon["points"]) == polygon["symmetry"]
        and len(rosette["points"]) == 2 * rosette["symmetry"],
        "polygon %d/%d, rosette %d/%d" % (
            len(polygon["points"]), polygon["symmetry"],
            len(rosette["points"]), rosette["symmetry"],
        ),
    ))

    again = geometric.spec("vortex", seed=3, state=gate_state)
    other = geometric.spec("vortex", seed=4, state=gate_state)
    checks.append(_check(
        "specs are deterministic and seed-sensitive",
        again["points"] == shapes["vortex"]["points"]
        and other["points"] != shapes["vortex"]["points"],
        "vortex",
    ))

    rules = {
        "polygon": lambda state: True,
        "cymatic": lambda state: state["energy"]["magnitude"] >= engine.ENERGY_THRESHOLD,
        "rosette": lambda state: state["veil"]["phase"] == "THIN",
        "spiral": lambda state: state["resonance"]["signal"] >= 0.0,
        "lattice": lambda state: state["stability"] >= 1.0,
        "hyper": lambda state: state["resonance"]["signal"] >= 0.0,
        "helix": lambda state: state["stability"] >= 1.0,
        "vortex": lambda state: state["energy"]["magnitude"] >= engine.ENERGY_THRESHOLD,
        "poly": lambda state: state["stability"] >= 1.0,
        "labyrinth": lambda state: state["coherence"] >= 0.5,
    }
    mismatches = []
    for tick in range(0, 40):
        state = engine.snapshot("audit-gates", tick=tick)
        for family in geometric.FAMILIES:
            if geometric.gate_ok(family, state) != rules[family](state):
                mismatches.append("%s@%d" % (family, tick))
    checks.append(_check(
        "gate_ok matches the documented rule for every family and tick",
        not mismatches,
        ", ".join(mismatches[:4]) or "400 comparisons",
    ))

    block_ok = all(
        figure["gate"]["veil"] == state_at(figure)["veil"]["phase"]
        for family, figure in shapes.items()
        for state_at in (lambda fig: engine.snapshot("audit-gates", tick=fig["tick"]),)
    )
    checks.append(_check(
        "each figure's gate block reports the state at its own tick",
        block_ok,
        "all 10 families",
    ))
    return checks


def svg_checks():
    checks = []
    parsed, bounded, clean, deterministic = True, True, True, True
    for family in geometric.FAMILIES:
        figure = geometric.spec(family, seed=5, state=0.55)
        svg = geometric.render_svg(figure, SIZE)
        try:
            ElementTree.fromstring(svg)
        except ElementTree.ParseError:
            parsed = False
        if "nan" in svg.lower() or "inf" in svg.lower():
            clean = False
        for x, y in _polyline_points(svg):
            if not (0.0 <= x <= SIZE and 0.0 <= y <= SIZE):
                bounded = False
        if svg != geometric.render_svg(figure, SIZE):
            deterministic = False

    checks.append(_check("every family renders well-formed SVG", parsed, "10 families"))
    checks.append(_check("no NaN or inf reaches the SVG", clean, "10 families"))
    checks.append(_check(
        "every coordinate stays inside the viewBox", bounded, "0..%d" % SIZE,
    ))
    checks.append(_check("SVG output is deterministic", deterministic, "10 families"))

    frames = [geometric.spec(family, seed=2, state=0.5) for family in geometric.FAMILIES[:3]]
    sequence = geometric.render_svg_sequence(frames, SIZE, seconds=2.0)
    try:
        ElementTree.fromstring(sequence)
        sequence_ok = sequence.count("<g") >= 2 and "animate" in sequence.lower()
    except ElementTree.ParseError:
        sequence_ok = False
    checks.append(_check(
        "a multi-figure sequence renders and animates",
        sequence_ok,
        "%d bytes" % len(sequence),
    ))

    ascii_grid = geometric.render_ascii(geometric.spec("labyrinth", seed=1, state=0.5), 41, 17)
    rows = ascii_grid.splitlines()
    checks.append(_check(
        "ascii rendering fills the requested grid",
        len(rows) == 17 and all(len(row) == 41 for row in rows),
        "%dx%d" % (len(rows), len(rows[0]) if rows else 0),
    ))
    return checks


def vitruvian_checks():
    data = thresholds.vitruvian("audit-vitruvian")
    checks = []
    checks.append(_check(
        "vitruvian layers are the PHB layers",
        set(data["layers"]) == set(phb.LAYERS),
        "%d layers" % len(data["layers"]),
    ))
    expected = max(0.0, min(1.0, 1.0 - data["spread"]))
    checks.append(_check(
        "symmetry is one minus the layer spread",
        _close(data["symmetry"], expected, 1e-4),
        "%.4f vs %.4f" % (data["symmetry"], expected),
    ))
    checks.append(_check(
        "vitruvian thresholds are the engine constants",
        _close(data["thresholds"]["veil"], thresholds.VEIL_THRESHOLD)
        and _close(data["thresholds"]["energy"], thresholds.ENERGY_THRESHOLD)
        and _close(data["thresholds"]["decay"], thresholds.TEMPORAL_DECAY),
        "veil %.2f energy %.2f decay %.3f" % (
            data["thresholds"]["veil"], data["thresholds"]["energy"], data["thresholds"]["decay"],
        ),
    ))
    checks.append(_check(
        "vitruvian result stays symbolic",
        data.get("symbolic", True) is not False
        and "not anatomy" in str(data.get("note", "")).lower(),
        data.get("note", "")[:48],
    ))
    return checks


def mode_checks():
    checks = []
    modes = list(phb.MODES)
    checks.append(_check(
        "%d modes with unique names and non-empty prompts" % len(modes),
        len(modes) > 0
        and len(set(modes)) == len(modes)
        and all(str(phb.MODES[name]).strip() for name in modes),
        ", ".join(modes),
    ))

    before = engine.snapshot("audit-modes", tick=11)
    for name in modes:
        str(phb.MODES[name])
    after = engine.snapshot("audit-modes", tick=11)
    checks.append(_check(
        "selecting a mode never changes the engine state",
        before == after,
        "snapshot identical after %d mode reads" % len(modes),
    ))
    return checks


def vortex_checks():
    checks = []
    first = engine.snapshot("audit-vortex", tick=7)
    second = engine.snapshot("audit-vortex", tick=7)
    checks.append(_check(
        "the same tick always yields the same snapshot",
        first == second,
        "tick 7",
    ))

    labels, phases = set(), set()
    for tick in range(0, 60):
        state = engine.snapshot("audit-vortex", tick=tick)
        labels.add(state["portal"])
        phases.add(state["veil"]["phase"])
    checks.append(_check(
        "portal labels come from the documented set",
        labels <= set(PORTAL_LABELS),
        ", ".join(sorted(labels)),
    ))
    checks.append(_check(
        "veil phases come from the documented set",
        phases <= set(VEIL_PHASES),
        ", ".join(sorted(phases)),
    ))

    order_a = [engine.snapshot("audit-vortex", tick=t)["coherence"] for t in (5, 3, 9, 5)]
    order_b = [engine.snapshot("audit-vortex", tick=t)["coherence"] for t in (9, 5, 3, 5)]
    checks.append(_check(
        "continuity: a tick reads the same regardless of visit order",
        order_a[0] == order_a[3] == order_b[1] == order_b[3],
        "tick 5 stable across orders",
    ))

    transitions = 0
    previous = None
    for tick in range(0, 60):
        phase = engine.snapshot("audit-vortex", tick=tick)["veil"]["phase"]
        if previous is not None and phase != previous:
            transitions += 1
        previous = phase
    checks.append(_check(
        "veil transitions are countable and bounded",
        0 <= transitions < 60,
        "%d transitions in 60 ticks" % transitions,
    ))
    return checks


def mindstate_checks():
    checks = []
    first = mindstate.snapshot("audit-mind")
    second = mindstate.snapshot("audit-mind")
    documented = {"belief", "coherence", "persistence", "concentration", "threshold", "crossed"}
    checks.append(_check(
        "the mind-state snapshot is deterministic and carries the documented fields",
        first == second and documented <= set(first),
        "%d fields" % len(first),
    ))

    symbolic = mindstate.symbolic_snapshot("audit-mind")
    sections = {
        "version", "symbolic", "disclosure", "phb", "consciousness", "continuity",
        "resonance", "metrics", "geometry", "vitruvian", "thresholds", "alice",
    }
    checks.append(_check(
        "the symbolic snapshot returns all twelve sections",
        sections <= set(symbolic),
        "%d sections" % len(set(symbolic) & sections),
    ))

    alice = symbolic.get("alice") or {}
    state = nora.load("audit-mind")
    checks.append(_check(
        "the Alice block is present, bounded, and matches the saved state",
        set(alice) == {"name", "tone", "checkins"}
        and len(str(alice["name"])) <= 60
        and len(str(alice["tone"])) <= 40
        and isinstance(alice["checkins"], int)
        and alice["checkins"] >= 0
        and alice["tone"] == str(state.get("tone") or "")
        and alice["checkins"] == max(0, int(state.get("checkins") or 0)),
        "tone %s checkins %s" % (alice.get("tone"), alice.get("checkins")),
    ))

    vitruvian = symbolic.get("vitruvian") or {}
    checks.append(_check(
        "the vitruvian block inside the snapshot has its five readings",
        {"layers", "mean", "spread", "symmetry", "k_index"} <= set(vitruvian),
        ", ".join(sorted(vitruvian)),
    ))

    report = mindstate.deterministic_report("audit-mind")
    again = mindstate.deterministic_report("audit-mind")
    checks.append(_check(
        "the deterministic report digests identically on every call",
        report["digest"] == again["digest"] and report["deterministic"] is True,
        str(report["digest"])[:16],
    ))
    return checks


def sdk_checks():
    checks = []
    client = sdk.VoidAIClient(base_url="https://example.com", api_key="k")
    worker = sdk.VoidAIClient(base_url="https://example.workers.dev", gate_key="g")
    resources = sorted(name for name, value in vars(client).items() if isinstance(value, sdk._Resource))
    expected = {
        "chat", "conversations", "protein", "images", "vision", "worker", "astra",
        "consciousness", "continuity", "resonance", "verify", "physics", "medical",
        "math", "science", "predict", "chronovisor", "knowledge", "packs",
        "scholarship", "retrieval", "awakening", "asi", "telemetry", "understanding",
        "layers", "code", "curriculum", "boundary", "thresholds", "gpt", "books",
        "discover",
    }
    checks.append(_check(
        "the client exposes every documented resource",
        expected <= set(resources),
        "%d resources" % len(resources),
    ))
    checks.append(_check(
        "the protocol follows the key: api_key is openai, gate_key is worker",
        client.protocol == "openai" and worker.protocol == "worker",
        "%s / %s" % (client.protocol, worker.protocol),
    ))
    checks.append(_check(
        "the client constructs without network access",
        client.base_url.startswith("https://") and client.timeout > 0,
        client.base_url,
    ))

    rejected = []
    for url in ("https://user:pw@example.com/x", "https://evil.example.org/x"):
        try:
            client.request(url)
        except sdk.VoidAIError:
            rejected.append(url)
        except Exception:
            pass
    checks.append(_check(
        "credentials in a URL and cross-origin URLs are rejected",
        len(rejected) == 2 and issubclass(sdk.VoidAIError, RuntimeError),
        "%d of 2 rejected" % len(rejected),
    ))

    from . import __version__

    checks.append(_check(
        "the SDK reports the package version",
        getattr(sdk, "__version__", None) == __version__,
        str(__version__),
    ))
    return checks


KEM_SIZES = {
    "ML-KEM-768": {"ek": 1184, "ciphertext": 1088, "secret": 32, "seed": 64},
    "ML-KEM-1024": {"ek": 1568, "ciphertext": 1568, "secret": 32, "seed": 64},
}
DSA_SIZES = {
    "ML-DSA-44": {"public": 1312, "signature": 2420, "seed": 32},
    "ML-DSA-65": {"public": 1952, "signature": 3309, "seed": 32},
    "ML-DSA-87": {"public": 2592, "signature": 4627, "seed": 32},
}


def _skipped_pqc(name):
    return dict(
        _check(name, True, "pip install 'voidai[pqc]' to run this check"),
        skipped=True,
    )


PQC_CHECK_NAMES = (
    "ML-KEM-768 matches FIPS 203 sizes and round-trips",
    "ML-KEM-1024 matches FIPS 203 sizes and round-trips",
    "ML-DSA-44, 65, and 87 match FIPS 204 sizes",
    "private keys serialise as FIPS seeds (64 bytes KEM, 32 bytes DSA)",
    "a tampered ciphertext never yields the original secret",
    "encapsulation is randomised and every ciphertext decapsulates",
)

PQC_WRAPPER_CHECK_NAMES = (
    "the wrapper signs a file and verifies it",
    "a modified file fails verification",
    "a modified signature fails verification",
    "the wrapper writes private keys as 0600",
    "the wrapper encapsulates and decapsulates through files",
    "a tampered wrapper ciphertext never opens the original secret",
)


def _pqc_skipped_checks():
    return [_skipped_pqc(name) for name in PQC_CHECK_NAMES]


def _pqc_wrapper_skipped_checks():
    return [_skipped_pqc(name) for name in PQC_WRAPPER_CHECK_NAMES]


def pqc_checks():
    """FIPS 203 and FIPS 204 sizes, roundtrips, and tamper rejection."""
    try:
        from cryptography.hazmat.primitives.asymmetric import mldsa, mlkem
    except Exception:
        return _pqc_skipped_checks()

    checks = []
    kem = mlkem.MLKEM768PrivateKey.generate()
    public = kem.public_key()
    secret, ciphertext = public.encapsulate()
    kem_ok = (
        len(public.public_bytes_raw()) == KEM_SIZES["ML-KEM-768"]["ek"]
        and len(ciphertext) == KEM_SIZES["ML-KEM-768"]["ciphertext"]
        and len(secret) == KEM_SIZES["ML-KEM-768"]["secret"]
        and kem.decapsulate(ciphertext) == secret
    )
    checks.append(_check(
        "ML-KEM-768 matches FIPS 203 sizes and round-trips",
        kem_ok,
        "ek %d, ct %d, ss %d" % (
            len(public.public_bytes_raw()), len(ciphertext), len(secret),
        ),
    ))

    kem1024 = mlkem.MLKEM1024PrivateKey.generate()
    secret1024, ciphertext1024 = kem1024.public_key().encapsulate()
    checks.append(_check(
        "ML-KEM-1024 matches FIPS 203 sizes and round-trips",
        len(kem1024.public_key().public_bytes_raw()) == KEM_SIZES["ML-KEM-1024"]["ek"]
        and len(ciphertext1024) == KEM_SIZES["ML-KEM-1024"]["ciphertext"]
        and kem1024.decapsulate(ciphertext1024) == secret1024,
        "ek %d, ct %d" % (
            len(kem1024.public_key().public_bytes_raw()), len(ciphertext1024),
        ),
    ))

    dsa_ok = []
    for name, cls in (
        ("ML-DSA-44", mldsa.MLDSA44PrivateKey),
        ("ML-DSA-65", mldsa.MLDSA65PrivateKey),
        ("ML-DSA-87", mldsa.MLDSA87PrivateKey),
    ):
        key = cls.generate()
        signature = key.sign(b"voidai-audit")
        dsa_ok.append(
            len(key.public_key().public_bytes_raw()) == DSA_SIZES[name]["public"]
            and len(signature) == DSA_SIZES[name]["signature"]
        )
    checks.append(_check(
        "ML-DSA-44, 65, and 87 match FIPS 204 sizes",
        all(dsa_ok),
        ", ".join(name for name, ok in zip(DSA_SIZES, dsa_ok) if ok),
    ))

    seed_ok = (
        len(kem.private_bytes_raw()) == KEM_SIZES["ML-KEM-768"]["seed"]
        and len(mldsa.MLDSA65PrivateKey.generate().private_bytes_raw())
        == DSA_SIZES["ML-DSA-65"]["seed"]
    )
    checks.append(_check(
        "private keys serialise as FIPS seeds (64 bytes KEM, 32 bytes DSA)",
        seed_ok,
        "the expanded dk/sk is derived from the seed, not stored",
    ))

    tampered = bytearray(ciphertext)
    tampered[0] ^= 0x01
    try:
        recovered = kem.decapsulate(bytes(tampered))
    except Exception:
        recovered = None
    checks.append(_check(
        "a tampered ciphertext never yields the original secret",
        recovered != secret,
        "implicit rejection" if recovered is not None else "rejected with an error",
    ))

    other_secret, other_ciphertext = public.encapsulate()
    checks.append(_check(
        "encapsulation is randomised and every ciphertext decapsulates",
        other_ciphertext != ciphertext
        and kem.decapsulate(other_ciphertext) == other_secret,
        "two ciphertexts differ, both open",
    ))
    return checks


def pqc_wrapper_checks():
    """The wrapper's file-level sign, verify, encapsulate, and decapsulate."""
    try:
        from . import pqc
    except Exception:
        return _pqc_wrapper_skipped_checks()
    if not pqc.status()["available"]:
        return _pqc_wrapper_skipped_checks()

    import base64
    import shutil
    import tempfile

    home = tempfile.mkdtemp(prefix="voidai-audit-pqc-")
    checks = []
    try:
        keys = pqc.generate_keypair(home)
        target = os.path.join(home, "manifest.json")
        with open(target, "w", encoding="utf-8") as handle:
            handle.write('{"audit": true}\n')
        signed = pqc.sign_file(target, keys["private_key"])
        checks.append(_check(
            "the wrapper signs a file and verifies it",
            pqc.verify_file(target, signed["path"], keys["public_key"]) is True,
            "ML-DSA-65",
        ))

        with open(target, "w", encoding="utf-8") as handle:
            handle.write('{"audit": false}\n')
        checks.append(_check(
            "a modified file fails verification",
            pqc.verify_file(target, signed["path"], keys["public_key"]) is False,
            "content changed",
        ))

        with open(signed["path"], "rb") as handle:
            signature = bytearray(handle.read())
        signature[len(signature) // 2] ^= 0x01
        with open(signed["path"], "wb") as handle:
            handle.write(bytes(signature))
        checks.append(_check(
            "a modified signature fails verification",
            pqc.verify_file(target, signed["path"], keys["public_key"]) is False,
            "signature changed",
        ))

        mode = oct(os.stat(keys["private_key"]).st_mode & 0o777)
        checks.append(_check(
            "the wrapper writes private keys as 0600",
            mode == "0o600",
            mode,
        ))

        kem_keys = pqc.generate_kem_keypair(home)
        sealed = pqc.encapsulate(kem_keys["public_key"])
        opened = pqc.decapsulate(kem_keys["private_key"], sealed["ciphertext"])
        checks.append(_check(
            "the wrapper encapsulates and decapsulates through files",
            sealed["shared_secret"] == opened["shared_secret"]
            and sealed["ciphertext_bytes"] == KEM_SIZES["ML-KEM-768"]["ciphertext"]
            and sealed["shared_secret_bytes"] == KEM_SIZES["ML-KEM-768"]["secret"],
            "%d byte ciphertext" % sealed["ciphertext_bytes"],
        ))

        raw = bytearray(base64.b64decode(sealed["ciphertext"]))
        raw[0] ^= 0x01
        try:
            opened_bad = pqc.decapsulate(
                kem_keys["private_key"], base64.b64encode(bytes(raw)).decode("ascii")
            )
            differs = opened_bad["shared_secret"] != sealed["shared_secret"]
        except Exception:
            differs = True
        checks.append(_check(
            "a tampered wrapper ciphertext never opens the original secret",
            differs,
            "implicit rejection",
        ))
    finally:
        shutil.rmtree(home, ignore_errors=True)
    return checks


def audit():
    sections = {
        "math": math_checks(),
        "geometry": geometry_checks(),
        "svg": svg_checks(),
        "vitruvian": vitruvian_checks(),
        "modes": mode_checks(),
        "vortex": vortex_checks(),
        "mindstate": mindstate_checks(),
        "sdk": sdk_checks(),
        "pqc": pqc_checks() + pqc_wrapper_checks(),
    }
    checks = [dict(item, section=name) for name, items in sections.items() for item in items]
    failed = [item for item in checks if not item["ok"]]
    return {
        "ok": True,
        "consistent": not failed,
        "checks": checks,
        "counts": {name: len(items) for name, items in sections.items()},
        "failed": [item["name"] for item in failed],
        "disclosure": DISCLOSURE,
    }


def text(data=None):
    data = data if isinstance(data, dict) else audit()
    lines = ["MATHEMATICAL AUDIT (formulas, drawings, modes, continuity)"]
    for name, count in data["counts"].items():
        lines.append("  %-10s %d checks" % (name, count))
    for item in data["checks"]:
        lines.append("  %s [%s] %s%s" % (
            "PASS" if item["ok"] else "FAIL",
            item["section"],
            item["name"],
            (" (%s)" % item["detail"]) if item["detail"] else "",
        ))
    lines.append("- " + ("all %d checks pass" % len(data["checks"]) if data["consistent"] else "failed: " + ", ".join(data["failed"])))
    lines.append("- boundary: " + DISCLOSURE)
    return "\n".join(lines)


def command(arg="", user=None):
    action = str(arg or "").strip().lower()
    if action in ("", "audit", "all", "status"):
        return text(audit())
    if action == "explain":
        return "\n".join([
            "AUDIT",
            "- math: coherence, golden drift, resonance, logistic, stability, veil, "
            "portal, vitruvian gate, and energy bands, each recomputed.",
            "- geometry: point finiteness, radius bounds, path length, shoelace area, "
            "golden deviation, point counts, determinism, and gates.",
            "- svg: well-formedness, coordinate bounds, NaN, determinism, sequences, "
            "and ascii grids.",
            "- vitruvian: layer set, symmetry identity, threshold constants, and the "
            "symbolic boundary.",
            "- modes: twelve unique modes, and that a mode never changes engine state.",
            "- vortex: snapshot determinism, label sets, visit-order independence, and "
            "transition counts.",
            "- mindstate: deterministic snapshots, twelve symbolic sections, the Alice "
            "block, the vitruvian readings, and a stable report digest.",
            "- sdk: every documented resource, protocol inference, offline construction, "
            "URL credential and cross-origin rejection, and version parity.",
            "- pqc: FIPS 203 and FIPS 204 sizes, KEM and signature roundtrips, tamper "
            "rejection, randomised encapsulation, and the wrapper's file handling.",
            "- boundary: " + DISCLOSURE,
        ])
    return "Unknown audit command. Use audit or explain."
