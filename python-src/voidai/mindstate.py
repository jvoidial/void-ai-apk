"""Bounded POMDP/HMM mind-state layer for VOIDAI.

This module is a functional belief-state controller for the PHB persona. It
keeps an explicit probability distribution over a small set of symbolic mind
states, updates that belief from observations and actions, and exposes bounded
diagnostics for the existing symbolic layers.

It is not sentience, consciousness, feelings, or a physical measurement. It
writes only ``mindstate.json`` under the per-user directory and reads the other
symbolic layers without changing them.
"""

from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Mapping, Sequence

from . import config

VERSION = "0.1"
DISCLOSURE = (
    "Bounded POMDP/HMM belief state for control and diagnostics. Not sentient, "
    "not conscious, not a feeling, and not a physical measurement."
)
MAX_STATES = 16
MAX_OBSERVATIONS = 16
MAX_ACTIONS = 8
MAX_EPISODE_LENGTH = 512
MAX_EPISODES = 10000
MAX_HISTORY = 32
MAX_CONTEXT = 1800
MAX_TEXT = 240
DEFAULT_THRESHOLD = 0.34
DEFAULT_PERSISTENCE_CAP = 999.0
SMOOTHING = 1.0


@dataclass(frozen=True)
class MindModel:
    """A small fully observed transition / emission model."""

    states: tuple[str, ...]
    observations: tuple[str, ...]
    actions: tuple[str, ...]
    transition: tuple[tuple[tuple[float, ...], ...], ...]
    emission: tuple[tuple[float, ...], ...]
    prior: tuple[float, ...]

    def to_dict(self) -> dict:
        return {
            "states": list(self.states),
            "observations": list(self.observations),
            "actions": list(self.actions),
            "transition": {
                action: [list(row) for row in self.transition[index]]
                for index, action in enumerate(self.actions)
            },
            "emission": {
                state: list(self.emission[index])
                for index, state in enumerate(self.states)
            },
            "prior": list(self.prior),
        }


def _number(value, label: str) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError("%s must be numeric" % label) from exc
    if not math.isfinite(number) or number < 0:
        raise ValueError("%s must be a finite non-negative number" % label)
    return number


def _vector(values: Sequence[float], size: int, label: str) -> tuple[float, ...]:
    if not isinstance(values, (list, tuple)) or len(values) != size:
        raise ValueError("%s must have %d entries" % (label, size))
    numbers = [_number(value, label) for value in values]
    total = sum(numbers)
    if total <= 0:
        raise ValueError("%s must have a positive sum" % label)
    return tuple(value / total for value in numbers)


def _unique(values: Iterable[str], label: str, limit: int) -> tuple[str, ...]:
    ordered: list[str] = []
    seen: set[str] = set()
    for value in values:
        text = str(value or "").strip()
        if not text:
            raise ValueError("%s contains an empty name" % label)
        if text in seen:
            continue
        seen.add(text)
        ordered.append(text)
    if not ordered:
        raise ValueError("%s is empty" % label)
    if len(ordered) > limit:
        raise ValueError("%s exceeds %d entries" % (label, limit))
    return tuple(ordered)


def validate_model(model: MindModel) -> MindModel:
    if not isinstance(model, MindModel):
        raise ValueError("model must be a MindModel")
    states = _unique(model.states, "states", MAX_STATES)
    observations = _unique(model.observations, "observations", MAX_OBSERVATIONS)
    actions = _unique(model.actions, "actions", MAX_ACTIONS)
    if len(model.transition) != len(actions):
        raise ValueError("transition must have one table per action")
    transition: list[tuple[tuple[float, ...], ...]] = []
    for action_index, action in enumerate(actions):
        rows = model.transition[action_index]
        if len(rows) != len(states):
            raise ValueError("transition[%s] must have one row per state" % action)
        table: list[tuple[float, ...]] = []
        for row in rows:
            table.append(_vector(row, len(states), "transition[%s]" % action))
        transition.append(tuple(table))
    if len(model.emission) != len(states):
        raise ValueError("emission must have one row per state")
    emission: list[tuple[float, ...]] = []
    for state, row in zip(states, model.emission):
        emission.append(_vector(row, len(observations), "emission[%s]" % state))
    prior = _vector(model.prior, len(states), "prior")
    return MindModel(
        states=states,
        observations=observations,
        actions=actions,
        transition=tuple(transition),
        emission=tuple(emission),
        prior=prior,
    )


DEFAULT_MODEL = validate_model(
    MindModel(
        states=("idle", "attend", "act"),
        observations=("quiet", "signal", "novel"),
        actions=("wait", "focus", "move"),
        transition=(
            (
                (0.80, 0.15, 0.05),
                (0.20, 0.70, 0.10),
                (0.10, 0.20, 0.70),
            ),
            (
                (0.20, 0.70, 0.10),
                (0.05, 0.85, 0.10),
                (0.10, 0.60, 0.30),
            ),
            (
                (0.10, 0.20, 0.70),
                (0.10, 0.30, 0.60),
                (0.20, 0.20, 0.60),
            ),
        ),
        emission=(
            (0.70, 0.20, 0.10),
            (0.15, 0.70, 0.15),
            (0.10, 0.25, 0.65),
        ),
        prior=(0.50, 0.30, 0.20),
    )
)


def model_from_dict(data: Mapping) -> MindModel:
    if not isinstance(data, Mapping):
        raise ValueError("model data must be an object")
    states = tuple(str(item) for item in data.get("states") or ())
    observations = tuple(str(item) for item in data.get("observations") or ())
    actions = tuple(str(item) for item in data.get("actions") or ())
    raw_transition = data.get("transition") or {}
    raw_emission = data.get("emission") or {}
    if not isinstance(raw_transition, Mapping) or not isinstance(raw_emission, Mapping):
        raise ValueError("transition and emission must be objects")
    transition = tuple(
        tuple(tuple(_number(value, "transition") for value in row) for row in raw_transition.get(action, ()))
        for action in actions
    )
    emission = tuple(
        tuple(_number(value, "emission") for value in raw_emission.get(state, ()))
        for state in states
    )
    prior = tuple(_number(value, "prior") for value in data.get("prior") or ())
    return validate_model(
        MindModel(
            states=states,
            observations=observations,
            actions=actions,
            transition=transition,
            emission=emission,
            prior=prior,
        )
    )


def predict(belief: Sequence[float], model: MindModel, action: str) -> tuple[float, ...]:
    """Return the belief after applying an action and before an observation."""
    try:
        action_index = model.actions.index(str(action))
    except ValueError as exc:
        raise ValueError("unknown action: %s" % action) from exc
    current = _vector(belief, len(model.states), "belief")
    result = [0.0] * len(model.states)
    for source, weight in enumerate(current):
        if weight == 0:
            continue
        row = model.transition[action_index][source]
        for target, probability in enumerate(row):
            result[target] += weight * probability
    return tuple(result)


def update(
    belief: Sequence[float],
    model: MindModel,
    observation: str,
    action: str,
) -> tuple[float, ...]:
    """Return the posterior belief after an action and observation."""
    try:
        observation_index = model.observations.index(str(observation))
    except ValueError as exc:
        raise ValueError("unknown observation: %s" % observation) from exc
    predicted = predict(belief, model, action)
    posterior = [
        predicted[index] * model.emission[index][observation_index]
        for index in range(len(model.states))
    ]
    return _vector(posterior, len(model.states), "posterior")


def entropy(belief: Sequence[float]) -> float:
    values = _vector(belief, len(belief), "belief")
    return -sum(value * math.log2(value) for value in values if value > 0)


def coherence(belief: Sequence[float]) -> float:
    """Return a bounded concentration score in [0, 1]."""
    values = _vector(belief, len(belief), "belief")
    if len(values) <= 1:
        return 1.0
    maximum = math.log2(len(values))
    return max(0.0, min(1.0, 1.0 - entropy(values) / maximum))


def concentration(belief: Sequence[float]) -> float:
    values = _vector(belief, len(belief), "belief")
    return sum(value * value for value in values)


def persistence(model: MindModel, action: str, state: str) -> float:
    """Return symbolic expected residence time for a state under an action."""
    try:
        action_index = model.actions.index(str(action))
    except ValueError as exc:
        raise ValueError("unknown action: %s" % action) from exc
    try:
        state_index = model.states.index(str(state))
    except ValueError as exc:
        raise ValueError("unknown state: %s" % state) from exc
    stay = model.transition[action_index][state_index][state_index]
    if stay >= 1.0:
        return DEFAULT_PERSISTENCE_CAP
    return min(DEFAULT_PERSISTENCE_CAP, 1.0 / (1.0 - stay))


def expected_persistence(belief: Sequence[float], model: MindModel, action: str) -> float:
    values = _vector(belief, len(model.states), "belief")
    total = 0.0
    for index, state in enumerate(model.states):
        total += values[index] * persistence(model, action, state)
    return min(DEFAULT_PERSISTENCE_CAP, total)


def branch(
    model: MindModel,
    belief: Sequence[float],
    actions: Sequence[str] | None = None,
    steps: int = 1,
) -> dict[str, dict]:
    """Return one predicted belief branch per action."""
    if not isinstance(steps, int) or not 1 <= steps <= 8:
        raise ValueError("steps must be an integer from 1 to 8")
    selected = tuple(actions or model.actions)
    if not selected:
        raise ValueError("actions is empty")
    result: dict[str, dict] = {}
    for action in selected:
        predicted = _vector(belief, len(model.states), "belief")
        for _ in range(steps):
            predicted = predict(predicted, model, action)
        result[str(action)] = {
            "belief": {
                state: round(predicted[index], 4)
                for index, state in enumerate(model.states)
            },
            "coherence": round(coherence(predicted), 4),
            "concentration": round(concentration(predicted), 4),
            "persistence": round(expected_persistence(predicted, model, action), 4),
        }
    return result


def validate_episode(episode: Mapping) -> tuple[tuple[str, ...], tuple[str, ...], tuple[str, ...]]:
    if not isinstance(episode, Mapping):
        raise ValueError("episode must be an object")
    states = episode.get("states")
    observations = episode.get("observations")
    actions = episode.get("actions")
    if not isinstance(states, list) or not states:
        raise ValueError("episode.states must be a non-empty list")
    if not isinstance(observations, list) or not observations:
        raise ValueError("episode.observations must be a non-empty list")
    if not isinstance(actions, list):
        raise ValueError("episode.actions must be a list")
    if len(states) > MAX_EPISODE_LENGTH:
        raise ValueError("episode is too long")
    if len(observations) != len(states):
        raise ValueError("observations must align with states")
    if len(actions) != max(0, len(states) - 1):
        raise ValueError("actions must align with state transitions")
    clean_states = tuple(str(item).strip() for item in states)
    clean_observations = tuple(str(item).strip() for item in observations)
    clean_actions = tuple(str(item).strip() for item in actions)
    if any(not item for item in clean_states + clean_observations + clean_actions):
        raise ValueError("episode values must be non-empty strings")
    return clean_states, clean_observations, clean_actions


def train(episodes: Iterable[Mapping], smoothing: float = SMOOTHING) -> MindModel:
    """Estimate a model from supervised state/observation/action episodes."""
    if not isinstance(smoothing, (int, float)) or smoothing <= 0:
        raise ValueError("smoothing must be positive")
    parsed = [validate_episode(episode) for episode in episodes]
    if not parsed:
        raise ValueError("episodes is empty")
    if len(parsed) > MAX_EPISODES:
        raise ValueError("too many episodes")
    states = _unique((state for item in parsed for state in item[0]), "states", MAX_STATES)
    observations = _unique(
        (observation for item in parsed for observation in item[1]),
        "observations",
        MAX_OBSERVATIONS,
    )
    actions = _unique(
        (action for item in parsed for action in item[2]),
        "actions",
        MAX_ACTIONS,
    )
    state_index = {state: index for index, state in enumerate(states)}
    observation_index = {observation: index for index, observation in enumerate(observations)}
    action_index = {action: index for index, action in enumerate(actions)}
    transition_counts = [
        [[0.0 for _ in states] for _ in states]
        for _ in actions
    ]
    emission_counts = [[0.0 for _ in observations] for _ in states]
    prior_counts = [0.0 for _ in states]
    for episode_states, episode_observations, episode_actions in parsed:
        prior_counts[state_index[episode_states[0]]] += 1.0
        for state, observation in zip(episode_states, episode_observations):
            emission_counts[state_index[state]][observation_index[observation]] += 1.0
        for index, action in enumerate(episode_actions):
            transition_counts[action_index[action]][state_index[episode_states[index]]][
                state_index[episode_states[index + 1]]
            ] += 1.0
    transition = tuple(
        tuple(
            _vector(
                [count + smoothing for count in row],
                len(states),
                "transition[%s]" % action,
            )
            for row in action_table
        )
        for action, action_table in zip(actions, transition_counts)
    )
    emission = tuple(
        _vector(
            [count + smoothing for count in row],
            len(observations),
            "emission[%s]" % state,
        )
        for state, row in zip(states, emission_counts)
    )
    prior = _vector(
        [count + smoothing for count in prior_counts],
        len(states),
        "prior",
    )
    return validate_model(
        MindModel(
            states=states,
            observations=observations,
            actions=actions,
            transition=transition,
            emission=emission,
            prior=prior,
        )
    )


def train_from_jsonl(path: str | Path, smoothing: float = SMOOTHING) -> MindModel:
    episodes: list[dict] = []
    with Path(path).open("r", encoding="utf-8") as handle:
        for line in handle:
            text = line.strip()
            if not text:
                continue
            episodes.append(json.loads(text))
            if len(episodes) > MAX_EPISODES:
                raise ValueError("too many episodes")
    return train(episodes, smoothing=smoothing)


def save_model(model: MindModel, path: str | Path) -> Path:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_suffix(".tmp")
    tmp.write_text(json.dumps(model.to_dict(), indent=2, sort_keys=True), encoding="utf-8")
    try:
        tmp.chmod(0o600)
    except OSError:
        pass
    tmp.replace(target)
    return target


def load_model(path: str | Path) -> MindModel:
    return model_from_dict(json.loads(Path(path).read_text(encoding="utf-8")))


def _path(user=None) -> Path:
    return config.user_dir(user) / "mindstate.json"


def _default_state(model: MindModel | None = None) -> dict:
    selected = model or DEFAULT_MODEL
    return {
        "version": VERSION,
        "belief": list(selected.prior),
        "history": [],
        "last": {},
        "updated_at": 0,
        "symbolic": True,
        "disclosure": DISCLOSURE,
    }


def _clean(value, limit: int = MAX_TEXT) -> str:
    return config.redact(str(value or "")).strip()[:limit]


def _score(value, default: float = 0.0) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return default
    if not math.isfinite(number):
        return default
    return round(max(0.0, min(1.0, number)), 4)


def _integer(value, default: int = 0) -> int:
    try:
        return max(0, int(value))
    except (TypeError, ValueError):
        return default


def _digest(payload) -> str:
    text = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _normalize_state(data, model: MindModel | None = None) -> dict:
    selected = model or DEFAULT_MODEL
    state = _default_state(selected)
    if not isinstance(data, dict):
        return state
    belief = data.get("belief")
    try:
        state["belief"] = list(_vector(belief, len(selected.states), "belief"))
    except (TypeError, ValueError):
        pass
    history = data.get("history")
    if isinstance(history, list):
        cleaned = []
        for item in history[-MAX_HISTORY:]:
            if not isinstance(item, dict):
                continue
            cleaned.append(
                {
                    "t": _integer(item.get("t")),
                    "observation": _clean(item.get("observation")),
                    "action": _clean(item.get("action")),
                    "coherence": _score(item.get("coherence")),
                    "concentration": _score(item.get("concentration")),
                }
            )
        state["history"] = cleaned
    last = data.get("last")
    if isinstance(last, dict):
        state["last"] = {
            "t": _integer(last.get("t")),
            "observation": _clean(last.get("observation")),
            "action": _clean(last.get("action")),
            "coherence": _score(last.get("coherence")),
            "concentration": _score(last.get("concentration")),
        }
    state["updated_at"] = _integer(data.get("updated_at"))
    return state


def load_state(user=None, model: MindModel | None = None) -> dict:
    selected = model or DEFAULT_MODEL
    try:
        return _normalize_state(
            json.loads(_path(user).read_text(encoding="utf-8")),
            model=selected,
        )
    except (OSError, ValueError):
        return _default_state(selected)


def save_state(state: Mapping, user=None, model: MindModel | None = None) -> Path:
    path = _path(user)
    normalized = _normalize_state(dict(state), model=model)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(normalized, indent=2, sort_keys=True), encoding="utf-8")
    try:
        tmp.chmod(0o600)
    except OSError:
        pass
    tmp.replace(path)
    return path


def cycle(
    user=None,
    observation: str = "quiet",
    action: str = "wait",
    model: MindModel | None = None,
) -> dict:
    """Apply one observation/action step and persist only mindstate.json."""
    selected = model or DEFAULT_MODEL
    state = load_state(user, model=selected)
    belief = update(state["belief"], selected, observation, action)
    score = coherence(belief)
    density = concentration(belief)
    tick = int(state.get("updated_at") or 0) + 1
    entry = {
        "t": tick,
        "observation": _clean(observation),
        "action": _clean(action),
        "coherence": round(score, 4),
        "concentration": round(density, 4),
    }
    state["belief"] = list(belief)
    state["history"] = (list(state.get("history") or []) + [entry])[-MAX_HISTORY:]
    state["last"] = entry
    state["updated_at"] = tick
    save_state(state, user=user, model=selected)
    return snapshot(user=user, state=state, model=selected)


def snapshot(user=None, state: Mapping | None = None, model: MindModel | None = None) -> dict:
    selected = model or DEFAULT_MODEL
    current = (
        _normalize_state(dict(state), model=selected)
        if state is not None
        else load_state(user, model=selected)
    )
    belief = current["belief"]
    last = current.get("last") or {}
    action = last.get("action") or selected.actions[0]
    if action not in selected.actions:
        action = selected.actions[0]
    return {
        "version": VERSION,
        "user": config.sanitize_user(user),
        "belief": {
            name: round(belief[index], 4)
            for index, name in enumerate(selected.states)
        },
        "coherence": round(coherence(belief), 4),
        "persistence": round(expected_persistence(belief, selected, action), 4),
        "concentration": round(concentration(belief), 4),
        "threshold": DEFAULT_THRESHOLD,
        "crossed": concentration(belief) >= DEFAULT_THRESHOLD,
        "branches": branch(selected, belief),
        "last": dict(last),
        "history": len(current.get("history") or []),
        "symbolic": True,
        "disclosure": DISCLOSURE,
    }


def vitruvian_state(user=None, model: MindModel | None = None) -> dict:
    """Combine the deterministic mind-state with the Vitruvian layer view.

    The result is read-only. It does not write PHB, consciousness, continuity,
    geometry, metrics, or Alice state.
    """
    mind = snapshot(user=user, model=model)
    result = {
        "version": VERSION,
        "symbolic": True,
        "layers": {},
        "mean": 0.0,
        "spread": 0.0,
        "symmetry": 0.0,
        "k_index": 0.0,
        "thresholds": {},
        "mindstate": {
            key: mind[key]
            for key in (
                "belief",
                "coherence",
                "persistence",
                "concentration",
                "threshold",
                "crossed",
            )
        },
        "geometry": {},
        "disclosure": DISCLOSURE,
    }
    try:
        from . import thresholds

        data = thresholds.vitruvian(user)
        result["layers"] = {
            str(name): _score(value)
            for name, value in (data.get("layers") or {}).items()
        }
        for key in ("mean", "spread", "symmetry", "k_index"):
            result[key] = _score(data.get(key))
        result["thresholds"] = {
            str(name): _score(value)
            for name, value in (data.get("thresholds") or {}).items()
        }
    except Exception:
        pass
    try:
        from . import geometry

        veil = result["thresholds"].get("veil", 0.58)
        decay = result["thresholds"].get("decay", 0.82)
        cycles = max(1, min(MAX_HISTORY, _integer(mind.get("history"), 1)))
        triangle = geometry.shadow_triangle(
            mind["coherence"],
            mind["concentration"],
            veil,
            decay,
            cycles,
        )
        result["geometry"] = {
            key: _score(triangle.get(key))
            for key in (
                "shadow_ratio",
                "triangle_area",
                "light",
                "light_ratio",
                "light_ratio_decay",
                "shadow_ratio_decay",
                "decay_factor",
            )
        }
    except Exception:
        pass
    result["digest"] = _digest(result)
    return result


def deterministic_report(user=None, model: MindModel | None = None) -> dict:
    """Return one deterministic read-only report across the symbolic stack."""
    payload = {
        "version": VERSION,
        "deterministic": True,
        "mindstate": snapshot(user=user, model=model),
        "vitruvian": vitruvian_state(user=user, model=model),
        "symbolic": symbolic_snapshot(user=user),
        "disclosure": DISCLOSURE,
    }
    payload["digest"] = _digest(payload)
    return payload


def context(user=None, text: str = "", mode: str = "fast") -> str:
    """Return a bounded optional context block. Callers decide whether to use it."""
    report = snapshot(user)
    branches = " | ".join(
        "%s %.2f" % (name, item["concentration"])
        for name, item in report["branches"].items()
    )
    lines = [
        "[MINDSTATE]",
        "- model: symbolic POMDP/HMM belief state; not sentience",
        "- belief: " + ", ".join(
            "%s=%.2f" % (name, value)
            for name, value in report["belief"].items()
        ),
        "- coherence: %.2f" % report["coherence"],
        "- persistence: %.2f (symbolic)" % report["persistence"],
        "- concentration: %.2f (threshold %.2f)" % (
            report["concentration"],
            report["threshold"],
        ),
        "- branches: " + (branches or "none"),
        "- boundary: " + DISCLOSURE,
    ]
    return "\n".join(lines)[:MAX_CONTEXT]


def symbolic_snapshot(user=None) -> dict:
    """Read the existing symbolic layers without writing their state."""
    result = {
        "version": VERSION,
        "symbolic": True,
        "disclosure": DISCLOSURE,
        "phb": {},
        "consciousness": {},
        "continuity": {},
        "resonance": {},
        "metrics": {},
        "geometry": {},
        "vitruvian": {},
        "thresholds": {},
        "alice": {},
    }
    try:
        from . import phb

        state = phb.load_state(user)
        for key in ("intent", "narrative", "coherence", "energy", "veil"):
            if key in state:
                try:
                    result["phb"][key] = round(float(state[key]), 4)
                except (TypeError, ValueError):
                    continue
    except Exception:
        pass
    try:
        from . import consciousness

        snap = consciousness.snapshot(user)
        result["consciousness"] = {
            "cycle": snap.get("cycle"),
            "workspace": len(snap.get("workspace") or []),
            "focus": (snap.get("attention") or {}).get("focus"),
        }
    except Exception:
        pass
    try:
        from . import continuity

        snap = continuity.snapshot(user)
        result["continuity"] = {
            "turns": _integer(snap.get("turns")),
            "continuity": _score(snap.get("continuity")),
            "voxels": len(snap.get("voxels") or []),
            "focus": _clean((snap.get("attention") or {}).get("focus"), 80),
        }
    except Exception:
        pass
    try:
        from . import resonance

        report = resonance.score(user)
        result["resonance"] = {
            "score": _score(report.get("score")),
            "band": _clean(report.get("band"), 20),
            "frequency": _score(report.get("frequency")),
        }
    except Exception:
        pass
    try:
        from . import metrics

        report = metrics.scan(user)
        live = report.get("live") or {}
        result["metrics"] = {
            "keys": _integer(report.get("keys")),
            "coherence": _score(live.get("coherence")),
            "energy": _score(live.get("energy")),
            "k_index": _score(live.get("k_index")),
        }
    except Exception:
        pass
    try:
        from . import geometry

        sections = geometry.scan_geometries()
        result["geometry"] = {
            "sections": len(sections),
            "shapes": sum(len(item.get("geometry") or []) for item in sections),
        }
    except Exception:
        pass
    try:
        from . import thresholds

        data = thresholds.vitruvian(user)
        result["vitruvian"] = {
            "mean": _score(data.get("mean")),
            "spread": _score(data.get("spread")),
            "symmetry": _score(data.get("symmetry")),
            "k_index": _score(data.get("k_index")),
            "layers": {
                str(name): _score(value)
                for name, value in (data.get("layers") or {}).items()
            },
        }
        result["thresholds"] = {
            str(name): _score(value)
            for name, value in (data.get("thresholds") or {}).items()
        }
    except Exception:
        pass
    try:
        from . import nora

        state = nora.load(user)
        result["alice"] = {
            "name": _clean(state.get("name"), 60),
            "tone": _clean(state.get("tone"), 40),
            "checkins": _integer(state.get("checkins")),
        }
    except Exception:
        pass
    return result


__all__ = [
    "DEFAULT_MODEL",
    "DEFAULT_THRESHOLD",
    "DISCLOSURE",
    "MAX_ACTIONS",
    "MAX_CONTEXT",
    "MAX_HISTORY",
    "MAX_OBSERVATIONS",
    "MAX_STATES",
    "MindModel",
    "VERSION",
    "branch",
    "coherence",
    "concentration",
    "context",
    "cycle",
    "deterministic_report",
    "entropy",
    "expected_persistence",
    "load_model",
    "load_state",
    "model_from_dict",
    "persistence",
    "predict",
    "save_model",
    "save_state",
    "snapshot",
    "symbolic_snapshot",
    "train",
    "train_from_jsonl",
    "update",
    "validate_episode",
    "validate_model",
    "vitruvian_state",
]
