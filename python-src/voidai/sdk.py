"""Standard-library client for the VOIDAI Worker and OpenAI-compatible APIs.

The client mirrors the resource style of modern deployment SDKs: ``client.chat``,
``client.conversations``, ``client.protein``, ``client.images``, and
``client.worker`` are small namespaces over one transport.
"""

import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field

from . import __version__, astra, config, netsec, premium, synthesis
from .llm import (
    RETRYABLE_STATUS, _chat_payload, _content_text, _retry_after_seconds,
    _retry_delay, fit_messages,
)

MAX_RESPONSE_BYTES = 32 * 1024 * 1024


class VoidAIError(RuntimeError):
    def __init__(self, message, status=None, body=None):
        super().__init__(config.redact(message))
        self.status = status
        self.body = config.redact(body)


@dataclass
class ChatResult:
    text: str
    mode: str = ""
    model: str = ""
    sources: list = field(default_factory=list)
    raw: dict = field(default_factory=dict)
    tool_calls: list = field(default_factory=list)


@dataclass
class ImageResult:
    data: bytes
    content_type: str = "image/jpeg"
    headers: dict = field(default_factory=dict)


class _Resource:
    def __init__(self, client):
        self._client = client


class ChatResource(_Resource):
    def __call__(self, messages, **kwargs):
        return self.create(messages, **kwargs)

    def create(self, messages, mode=None, user_id=None, max_tokens=4096,
               temperature=0.6, model=None, timeout=None, reasoning_effort=None,
               response_format=None, tools=None, tool_choice=None, verbosity=None,
               budget=None, max_message_chars=None):
        if isinstance(messages, str):
            messages = [{"role": "user", "content": messages}]
        if not isinstance(messages, (list, tuple)) or not messages:
            raise ValueError("messages must be a non-empty list")
        if model is not None and not isinstance(model, str):
            raise ValueError("model must be a string")
        provider = None
        if self._client.protocol != "worker" and config.is_openrouter_url(self._client.base_url):
            provider = config.openrouter_provider_policy()
        selected_model = model or self._client.model
        if premium.enabled() and premium.is_premium_model(selected_model):
            if budget is None:
                budget = premium.max_input_chars()
            if max_message_chars is None:
                max_message_chars = premium.max_input_chars()
        fit_kwargs = {}
        if budget is not None:
            fit_kwargs["budget"] = int(budget)
        if max_message_chars is not None:
            fit_kwargs["max_message_chars"] = int(max_message_chars)
        payload = _chat_payload(
            selected_model, fit_messages(messages, **fit_kwargs), max_tokens, temperature,
            reasoning=self._client.protocol != "worker", provider=provider,
            reasoning_effort=reasoning_effort, response_format=response_format,
            tools=tools, tool_choice=tool_choice, verbosity=verbosity,
        )
        # `mode` and `user_id` are VOIDAI Worker extensions; strict
        # OpenAI-compatible providers reject unknown fields.
        if self._client.protocol == "worker":
            if mode:
                from .phb import normalize_mode
                payload["mode"] = normalize_mode(mode)
            if user_id:
                payload["user_id"] = user_id
            for key, value in (
                ("reasoning_effort", reasoning_effort),
                ("response_format", response_format),
                ("tools", tools),
                ("tool_choice", tool_choice),
                ("verbosity", verbosity),
            ):
                if value is not None:
                    payload[key] = value
        attempts = max(1, self._client.max_retries + 1)
        tool_calls = []
        for attempt in range(attempts):
            data, status = self._client._request_with_status(
                "POST", self._client._chat_url(), payload, timeout=timeout
            )
            choices = data.get("choices") if isinstance(data, dict) else None
            if not isinstance(choices, list) or not choices:
                error = data.get("error") if isinstance(data, dict) else data
                if isinstance(data, dict) and not data:
                    if attempt + 1 < attempts:
                        time.sleep(_retry_delay(attempt))
                        continue
                    raise VoidAIError(
                        "Empty response from Worker (HTTP %s; 204/205 or blank body)" % status,
                        status=status,
                    )
                detail = error.get("message") if isinstance(error, dict) else error
                raise VoidAIError("No choices in response: %s" % str(detail)[:300], status=status)
            choice = choices[0] if isinstance(choices[0], dict) else {}
            message = choice.get("message")
            content = _content_text(message.get("content")) if isinstance(message, dict) else ""
            tool_calls = message.get("tool_calls") if isinstance(message, dict) else None
            if not isinstance(tool_calls, list):
                tool_calls = []
            if not content:
                content = _content_text(choice.get("text"))
            if not content and isinstance(data, dict):
                content = _content_text(data.get("output_text"))
            if not content and not tool_calls:
                if attempt + 1 < attempts:
                    time.sleep(0.5 * (attempt + 1))
                    continue
                raise VoidAIError("Response contained no message content")
            break
        sources = data.get("sources") if isinstance(data.get("sources"), list) else []
        return ChatResult(
            text=str(content or ""),
            mode=str(data.get("mode") or mode or ""),
            model=str(data.get("model_used") or data.get("model") or payload["model"]),
            sources=list(sources),
            raw=data,
            tool_calls=list(tool_calls),
        )


class ConversationsResource(_Resource):
    def list(self, timeout=None):
        return self._client._request(
            "POST", self._client._worker_url("/conversations/list"), {}, timeout=timeout
        )

    def save(self, conversation, timeout=None):
        return self._client._request(
            "POST", self._client._worker_url("/conversations/save"),
            {"conversation": conversation}, timeout=timeout,
        )

    def save_all(self, conversations, timeout=None):
        return self._client._request(
            "POST", self._client._worker_url("/conversations/save-all"),
            {"conversations": list(conversations)}, timeout=timeout,
        )

    def delete(self, conversation_id=None, ids=None, timeout=None):
        if not ids and not conversation_id:
            raise ValueError("conversation id or ids are required")
        if ids is not None and not isinstance(ids, (list, tuple)):
            raise ValueError("ids must be a list")
        payload = {"ids": list(ids)} if ids else {"id": conversation_id}
        return self._client._request(
            "POST", self._client._worker_url("/conversations/delete"),
            payload, timeout=timeout,
        )


class ProteinResource(_Resource):
    def status(self, timeout=None):
        return self._client._request(
            "GET", self._client._worker_url("/protein/status"), timeout=timeout
        )

    def fold(self, sequence, name="protein", timeout=None):
        return self._client._request(
            "POST", self._client._worker_url("/protein/fold"),
            {"sequence": sequence, "name": name}, timeout=timeout,
        )

    def design(self, target, timeout=None, **options):
        payload = {"target": target}
        payload.update(options)
        return self._client._request(
            "POST", self._client._worker_url("/protein/design"), payload, timeout=timeout
        )

    def design_llm(self, target, seed_sequence=None, timeout=None, **options):
        payload = {"target": target}
        if seed_sequence:
            payload["seed_sequence"] = seed_sequence
        payload.update(options)
        return self._client._request(
            "POST", self._client._worker_url("/protein/design-llm"), payload, timeout=timeout
        )


class ImagesResource(_Resource):
    def generate(self, prompt, width=1024, height=1024, model="flux", seed=None, timeout=120):
        payload = {"prompt": prompt, "width": width, "height": height, "model": model}
        if seed is not None:
            payload["seed"] = seed
        return self._client._image(payload, timeout=timeout)


class VisionResource(_Resource):
    def analyze(self, image, prompt="Describe this image.", timeout=None):
        return self._client._request(
            "POST", self._client._worker_url("/vision"),
            {"image": image, "prompt": prompt}, timeout=timeout,
        )


class AstraResource(_Resource):
    """Astra-specific helpers for Worker and Hugging Face endpoints."""

    def status(self, timeout=None):
        if self._client.protocol != "worker":
            return {
                "status": "ok",
                "model": self._client.model,
                "base_url": config.redact(self._client.base_url),
                "protocol": "openai",
                "key_set": bool(self._client.api_key),
            }
        return self._client.health(timeout=timeout)

    def capabilities(self, timeout=None):
        if self._client.protocol != "worker":
            from .phb import MODES
            return {
                "model": self._client.model,
                "persona": "VOIDAI Astra",
                "modes": sorted(MODES),
                "protocol": "openai",
            }
        return self._client.worker.capabilities(timeout=timeout)

    def models(self, timeout=None):
        if self._client.protocol != "worker":
            return {
                "object": "list",
                "data": [{"id": self._client.model, "object": "model", "owned_by": "voidai"}],
            }
        return self._client.request("/v1/models", timeout=timeout)

    def chat(self, messages, mode="companion", user_id=None, **kwargs):
        if self._client.protocol != "worker":
            if isinstance(messages, str):
                messages = [{"role": "user", "content": messages}]
            messages = list(messages)
            if not any(item.get("role") == "system" for item in messages):
                messages.insert(0, {"role": "system", "content": astra.system_prompt(mode)})
            return self._client.chat(messages, **kwargs)
        return self._client.chat(messages, mode=mode, user_id=user_id, **kwargs)


class ConsciousnessResource(_Resource):
    """Local symbolic consciousness state. This resource never uses the network."""

    def __init__(self, client, user=None):
        super().__init__(client)
        self.user = user

    def _user(self, user=None):
        return config.sanitize_user(
            user or self.user or os.environ.get("VOIDAI_USER") or "default"
        )

    def status(self, user=None):
        from . import consciousness
        return consciousness.snapshot(self._user(user))

    def cycle(self, text, mode="fast", user=None, **kwargs):
        from . import consciousness
        return consciousness.cycle(text, user=self._user(user), mode=mode, **kwargs)

    def detail(self, user=None, **kwargs):
        from . import consciousness
        return consciousness.detail(user=self._user(user), **kwargs)

    def ask(self, text, user=None):
        from . import consciousness
        uid = self._user(user)
        snapshot = consciousness.cycle(text, user=uid)
        if consciousness.wants_detail(text):
            return {
                "kind": "detail",
                "report": consciousness.detail(user=uid, snapshot=snapshot),
                "snapshot": snapshot,
            }
        return {
            "kind": "summary",
            "report": consciousness.continuity_note(uid, snapshot=snapshot),
            "snapshot": snapshot,
        }

    def reset(self, user=None):
        from . import consciousness
        return consciousness.reset(self._user(user))


class ContinuityResource(_Resource):
    """Local continuity engine 0.1. This resource never uses the network."""

    def __init__(self, client, user=None):
        super().__init__(client)
        self.user = user

    def _user(self, user=None):
        return config.sanitize_user(
            user or self.user or os.environ.get("VOIDAI_USER") or "default"
        )

    def status(self, user=None):
        from . import continuity
        return continuity.snapshot(self._user(user))

    def tick(self, text, reply="", mode="fast", user=None):
        from . import continuity
        return continuity.tick(
            user=self._user(user), text=text, reply=reply, mode=mode,
        )

    def context(self, text="", user=None):
        from . import continuity
        return continuity.context(self._user(user), text)

    def detail(self, user=None):
        from . import continuity
        return continuity.detail(self._user(user))

    def reset(self, user=None):
        from . import continuity
        return continuity.reset(self._user(user))


class ResonanceResource(_Resource):
    """Local symbolic resonance diagnostic. This resource never uses the network."""

    def __init__(self, client, user=None):
        super().__init__(client)
        self.user = user

    def _user(self, user=None):
        return config.sanitize_user(
            user or self.user or os.environ.get("VOIDAI_USER") or "default"
        )

    def status(self, user=None):
        from . import resonance
        return resonance.score(self._user(user))

    def detail(self, user=None):
        from . import resonance
        return resonance.detail(self._user(user))

    def text(self, user=None):
        from . import resonance
        return resonance.text(self._user(user))


class VerifyResource(_Resource):
    """Deterministic output checks. This resource never uses the network."""

    def check(self, reply, prompt="", mode="fast", sources=None, require_citations=None):
        from . import verify
        return verify.check(
            reply,
            prompt=prompt,
            mode=mode,
            sources=sources,
            require_citations=require_citations,
        )

    def revision(self, report):
        from . import verify
        return verify.revision_block(report)


class CompressResource(_Resource):
    """Local compression arithmetic. This resource never uses the network."""

    def plan(self, params_b, **kwargs):
        from . import compress
        return compress.plan(params_b, **kwargs)

    def quant_table(self, params_b):
        from . import compress
        return compress.quant_table(params_b)

    def low_rank(self, dim, rank):
        from . import compress
        return compress.low_rank(dim, rank)

    def prune(self, params_b, sparsity, **kwargs):
        from . import compress
        return compress.prune(params_b, sparsity, **kwargs)


class AccelerateResource(_Resource):
    """Local inference roofline planner. This resource never uses the network."""

    def plan(self):
        from . import accelerate
        return accelerate.plan()

    def roofline(self, model, quant, hardware, **kwargs):
        from . import accelerate
        return accelerate.roofline(model, quant, hardware, **kwargs)

    def fit(self, model, quant, hardware, **kwargs):
        from . import accelerate
        return accelerate.fit(model, quant, hardware, **kwargs)

    def hardware(self):
        from . import accelerate
        return [dict(item) for item in accelerate.HARDWARE]

    def models(self):
        from . import accelerate
        return [dict(item) for item in accelerate.MODELS]


class PhysicsResource(_Resource):
    """Local deterministic physics calculator. This resource never uses the network."""

    def formulas(self):
        from . import physics
        return physics.formulas()

    def describe(self, name):
        from . import physics
        return physics.describe(name)

    def solve(self, name, **values):
        from . import physics
        return physics.solve(name, **values)


class MedicalResource(_Resource):
    """Local safety-first triage helper. This resource never uses the network."""

    def triage(self, symptoms, **kwargs):
        from . import medical
        return medical.triage(symptoms, **kwargs)

    def bmi(self, weight_kg, height_m):
        from . import medical
        return medical.bmi(weight_kg, height_m)

    def bsa(self, weight_kg, height_cm):
        from . import medical
        return medical.bsa(weight_kg, height_cm)


class StatesResource(_Resource):
    """Local states-of-matter index. This resource never uses the network."""

    def scan(self):
        from . import states_of_matter
        return states_of_matter.scan()

    def lookup(self, query, limit=20):
        from . import states_of_matter
        return states_of_matter.lookup(query, limit=limit)

    def text(self, query=""):
        from . import states_of_matter
        return states_of_matter.text(query)


class IsotopesResource(_Resource):
    """Local isotope index. This resource never uses the network."""

    def scan(self):
        from . import isotopes
        return isotopes.scan()

    def lookup(self, query, limit=20):
        from . import isotopes
        return isotopes.lookup(query, limit=limit)

    def text(self, query=""):
        from . import isotopes
        return isotopes.text(query)


class MathResource(_Resource):
    """Local safe deterministic math engine. This resource never uses the network."""

    def evaluate(self, expression, **variables):
        from . import mathlab
        return mathlab.evaluate(expression, variables)

    def solve_linear(self, a, b):
        from . import mathlab
        return mathlab.solve_linear(a, b)

    def solve_quadratic(self, a, b, c):
        from . import mathlab
        return mathlab.solve_quadratic(a, b, c)

    def derivative(self, expression, x, h=1e-6):
        from . import mathlab
        return mathlab.derivative(expression, x, h)

    def integral(self, expression, a, b, n=1000):
        from . import mathlab
        return mathlab.integral(expression, a, b, n)

    def stats(self, values):
        from . import mathlab
        return mathlab.stats(values)

    def regression(self, xs, ys):
        from . import mathlab
        return mathlab.linear_regression(xs, ys)

    def matrix_det(self, rows):
        from . import mathlab
        return mathlab.matrix_det(rows)

    def matrix_inverse(self, rows):
        from . import mathlab
        return mathlab.matrix_inverse(rows)

    def matrix_multiply(self, left, right):
        from . import mathlab
        return mathlab.matrix_multiply(left, right)

    def matrix_transpose(self, rows):
        from . import mathlab
        return mathlab.matrix_transpose(rows)

    def primes(self, limit):
        from . import mathlab
        return mathlab.primes(limit)

    def factorize(self, n):
        from . import mathlab
        return mathlab.factorize(n)

    def gcd_lcm(self, a, b):
        from . import mathlab
        return mathlab.gcd_lcm(a, b)

    def combinations(self, n, r):
        from . import mathlab
        return mathlab.combinations(n, r)

    def permutations(self, n, r):
        from . import mathlab
        return mathlab.permutations(n, r)

    def is_prime(self, n):
        from . import mathlab
        return mathlab.is_prime(n)

    def divisors(self, n):
        from . import mathlab
        return mathlab.divisors(n)

    def totient(self, n):
        from . import mathlab
        return mathlab.totient(n)

    def fibonacci(self, n):
        from . import mathlab
        return mathlab.fibonacci(n)

    def binomial_pmf(self, n, k, p):
        from . import mathlab
        return mathlab.binomial_pmf(n, k, p)

    def normal_cdf(self, x, mu=0.0, sigma=1.0):
        from . import mathlab
        return mathlab.normal_cdf(x, mu, sigma)

    def bayes(self, prior, sensitivity, false_positive):
        from . import mathlab
        return mathlab.bayes(prior, sensitivity, false_positive)

    def circle_area(self, radius):
        from . import mathlab
        return mathlab.circle_area(radius)

    def triangle_area(self, a, b, c):
        from . import mathlab
        return mathlab.triangle_area(a, b, c)

    def distance(self, x1, y1, x2, y2):
        from . import mathlab
        return mathlab.distance(x1, y1, x2, y2)

    def compound_interest(self, principal, rate, years, periods=1):
        from . import mathlab
        return mathlab.compound_interest(principal, rate, years, periods)

    def percentile(self, values, p):
        from . import mathlab
        return mathlab.percentile(values, p)

    def correlation(self, xs, ys):
        from . import mathlab
        return mathlab.correlation(xs, ys)

    def arithmetic_sum(self, first, difference, count):
        from . import mathlab
        return mathlab.arithmetic_sum(first, difference, count)

    def geometric_sum(self, first, ratio, count):
        from . import mathlab
        return mathlab.geometric_sum(first, ratio, count)


class ScienceResource(_Resource):
    """Local deterministic science reference. This resource never uses the network."""

    def constants(self):
        from . import science
        return science.constants()

    def convert(self, value, from_unit, to_unit):
        from . import science
        return science.convert(value, from_unit, to_unit)

    def molar_mass(self, formula):
        from . import science
        return science.molar_mass(formula)

    def ph(self, concentration_mol_l):
        from . import science
        return science.ph(concentration_mol_l)

    def dilution(self, c1=None, v1=None, c2=None, v2=None):
        from . import science
        return science.dilution(c1, v1, c2, v2)

    def orbital_period(self, semi_major_axis_m, central_mass_kg):
        from . import science
        return science.orbital_period(semi_major_axis_m, central_mass_kg)

    def escape_velocity(self, mass_kg, radius_m):
        from . import science
        return science.escape_velocity(mass_kg, radius_m)

    def schwarzschild_radius(self, mass_kg):
        from . import science
        return science.schwarzschild_radius(mass_kg)

    def dna_complement(self, sequence):
        from . import science
        return science.dna_complement(sequence)

    def dna_binary(self, sequence):
        from . import science
        return science.dna_binary(sequence)

    def binary_dna(self, binary):
        from . import science
        return science.binary_dna(binary)

    def transcribe(self, dna):
        from . import science
        return science.transcribe(dna)

    def translate(self, mrna):
        from . import science
        return science.translate(mrna)

    def gc_content(self, sequence):
        from . import science
        return science.gc_content(sequence)


class BiomedResource(_Resource):
    """Local bounded biomedical reference. This resource never uses the network."""

    def text(self, query=""):
        from . import biomed
        return biomed.text(query)

    def lookup(self, query, limit=5):
        from . import biomed
        return biomed.lookup(query, limit=limit)

    def get(self, identifier):
        from . import biomed
        return biomed.get(identifier)

    def audit(self):
        from . import biomed
        return biomed.audit()


class MarkovResource(_Resource):
    """Local Markov-chain arithmetic. This resource never uses the network."""

    def stationary(self, matrix, tol=1e-12):
        from . import markov
        return markov.stationary(matrix, tol=tol)

    def simulate(self, matrix, start=0, steps=20, seed=0):
        from . import markov
        return markov.simulate(matrix, start=start, steps=steps, seed=seed)

    def entropy_rate(self, matrix, distribution=None):
        from . import markov
        return markov.entropy_rate(matrix, distribution=distribution)

    def text(self):
        from . import markov
        return markov.text()


class AtlasResource(_Resource):
    """Local atlas reader. It includes custom entries and the derived expansion."""

    def read(self, query="", limit=None, user=None, include_expansion=True):
        from . import atlas
        return atlas.read(query, limit=limit, user=user, include_expansion=include_expansion)

    def add(self, item, user=None):
        from . import atlas
        return atlas.add_entry(item, user=user)

    def remove(self, entry_id, user=None):
        from . import atlas
        return atlas.remove_entry(entry_id, user=user)

    def custom(self, user=None):
        from . import atlas
        return atlas.custom_entries(user)

    def universe(self, query="", limit=12, user=None):
        from . import atlas
        return atlas.universe(query, limit=limit, user=user)

    def universe_text(self, query="", limit=12, user=None):
        from . import atlas
        return atlas.universe_text(query, limit=limit, user=user)


class CoherenceResource(_Resource):
    """Local cross-surface wiring audit. It never calls the network."""

    def report(self, user=None):
        from . import coherence
        return coherence.report(user)

    def text(self, user=None):
        from . import coherence
        return coherence.text(user)


class MagicResource(_Resource):
    """Local Kabbalah and world magic timeline. This resource never uses the network."""

    def timeline(self, query=None, limit=8):
        from . import magic
        return magic.timeline(query, limit=limit)

    def scan(self):
        from . import magic
        return magic.scan()


class PredictResource(_Resource):
    """Local structured forecast ledger. This resource never uses the network."""

    def brief(self, question):
        from . import predict
        return predict.brief(question)

    def surfaces(self):
        from . import predict
        return predict.surfaces()

    def magic_timeline(self, query=None, limit=8):
        from . import predict
        return predict.magic_timeline(query, limit=limit)

    def template(self, question):
        from . import predict
        return predict.template(question)

    def new(self, question, **kwargs):
        from . import predict
        return predict.new(question, **kwargs)

    def list(self, status=None, user=None):
        from . import predict
        return predict.list_forecasts(user=user, status=status)

    forecasts = list

    def resolve(self, forecast_id, outcome, notes="", user=None):
        from . import predict
        return predict.resolve(forecast_id, outcome, notes=notes, user=user)

    def score(self, user=None):
        from . import predict
        return predict.score(user)

    def geometry(self, question, user=None):
        from . import chronovisor
        return chronovisor.geometry(question, user=user)


class ChronovisorResource(_Resource):
    """Local symbolic timeline. Not past-viewing and not precognition."""

    def timeline(self, user=None, limit=30):
        from . import chronovisor
        return chronovisor.timeline(user=user, limit=limit)

    def scenarios(self, question, user=None):
        from . import chronovisor
        return chronovisor.scenarios(question, user=user)

    def geometry(self, question, user=None):
        from . import chronovisor
        return chronovisor.geometry(question, user=user)

    def ledger(self, user=None):
        from . import chronovisor
        return chronovisor.ledger(user)


class GptResource(_Resource):
    """Read-only readiness checks for the local VOIDASI GPT stack."""

    def check(self, require_torch=False, smoke=True):
        from . import gptcheck
        return gptcheck.check(require_torch=require_torch, smoke=smoke)

    def text(self, report=None):
        from . import gptcheck
        return gptcheck.text(report)


class BooksResource(_Resource):
    """Local classic-book catalog. This resource never uses the network."""

    def lookup(self, query, domain=None, limit=8):
        from . import books
        return books.lookup(query, domain=domain, limit=limit)

    def coverage(self):
        from . import books
        return books.coverage()

    def audit(self):
        from . import books
        return books.audit()

    def text(self, query=None, domain=None):
        from . import books
        return books.text(query, domain)


class DiscoverResource(_Resource):
    """Federated local and live discovery. Live calls are bounded and allowlisted."""

    def search(self, query, limit=20, live=True, sources=None):
        from . import discover
        return discover.search(query, limit=limit, live=live, sources=sources)

    def text(self, query, limit=20, live=True, sources=None):
        from . import discover
        return discover.text(discover.search(query, limit=limit, live=live, sources=sources))

    def indexes(self):
        from . import discover
        return discover.indexes()

    def state(self):
        from . import discover
        return discover.state()

    def full(self):
        from . import discover
        return discover.full()

    def indexes_text(self):
        from . import discover
        return discover.indexes_text(discover.indexes())

    def state_text(self):
        from . import discover
        return discover.state_text(discover.state())

    def full_text(self):
        from . import discover
        return discover.full_text(discover.full())


class KnowledgeResource(_Resource):
    """Local Wikipedia-linked reference index. This resource never uses the network."""

    def lookup(self, query, domain=None, limit=6):
        from . import knowledge
        return knowledge.lookup(query, domain=domain, limit=limit)

    def coverage(self):
        from . import knowledge
        return knowledge.coverage()

    def tree(self):
        from . import knowledge
        return knowledge.tree()

    def tree_text(self, report=None):
        from . import knowledge
        return knowledge.tree_text(report)

    def audit(self):
        from . import knowledge
        return knowledge.audit()

    def text(self, query=None, domain=None):
        from . import knowledge
        return knowledge.text(query, domain)


class KnowledgePacksResource(_Resource):
    """Local catalog packs for OpenAI math, OSSU CS, and labeled symbolic notes."""

    def search(self, query, limit=6, pack=None):
        from . import knowledge_packs
        return knowledge_packs.search(query, limit=limit, pack=pack)

    def coverage(self):
        from . import knowledge_packs
        return knowledge_packs.coverage()

    def audit(self):
        from . import knowledge_packs
        return knowledge_packs.audit()

    def context(self, query, limit=4):
        from . import knowledge_packs
        return knowledge_packs.context(query, limit=limit)

    def text(self, query=None, limit=6):
        from . import knowledge_packs
        return knowledge_packs.text(query, limit)


class ScholarshipResource(_Resource):
    """Live paper/patent search and local science/claim catalogs."""

    def papers(self, query, limit=5, source="openalex"):
        from . import scholarship
        return scholarship.search_papers(query, limit=limit, source=source)

    def patents(self, query, limit=5):
        from . import scholarship
        return scholarship.search_patents(query, limit=limit)

    def science_catalog(self, query, limit=5):
        from . import scholarship
        return scholarship.search_science(query, limit=limit)

    def claims(self, query, limit=5):
        from . import scholarship
        return scholarship.search_pseudoscience(query, limit=limit)

    def coverage(self):
        from . import scholarship
        return scholarship.coverage()

    def audit(self):
        from . import scholarship
        return scholarship.audit()

    def text(self, query=None, kind="papers", source="openalex", limit=5):
        from . import scholarship
        return scholarship.text(query, kind=kind, source=source, limit=limit)


class RetrievalResource(_Resource):
    """Local retrieval over knowledge, books, curriculum, and packs."""

    def search(self, query, limit=6):
        from . import retrieval
        return retrieval.search(query, limit=limit)

    def context(self, query, limit=6):
        from . import retrieval
        return retrieval.context(query, limit=limit)

    def text(self, query=None, limit=6):
        from . import retrieval
        return retrieval.text(query, limit=limit)


class AwakeningResource(_Resource):
    """Bounded symbolic awakening test. Not a sentience or ASI claim."""

    def run(self, cycles=64, seed="voidai"):
        from . import awakening
        return awakening.run(cycles=cycles, seed=seed)

    def test(self, seed="symbolic-awakening"):
        from . import awakening
        return awakening.test(seed=seed)

    def text(self, report=None):
        from . import awakening
        return awakening.text(report)


class AsiResource(_Resource):
    """Bounded capability audit. Not an ASI or sentience claim."""

    def audit(self):
        from . import asi
        return asi.audit()

    def matrix(self):
        from . import asi
        return asi.matrix()

    def plan(self):
        from . import asi
        return asi.recommendations()

    def text(self, report=None):
        from . import asi
        return asi.text(report)


class TelemetryResource(_Resource):
    """Local bounded metrics. No message content or credentials."""

    def record(self, event, user=None, **fields):
        from . import telemetry
        return telemetry.record(event, user=user, **fields)

    def snapshot(self, user=None):
        from . import telemetry
        return telemetry.snapshot(user)

    def reset(self, user=None):
        from . import telemetry
        return telemetry.reset(user)


class UnderstandingResource(_Resource):
    """Local deterministic question decomposition."""

    def analyze(self, text):
        from . import understanding
        return understanding.analyze(text)


class LayersResource(_Resource):
    """Local symbolic hidden-layer inspector."""

    def snapshot(self, user=None):
        from . import layers
        return layers.snapshot(user)


class CodeResource(_Resource):
    """Local static code helper. It never executes user code."""

    def outline(self, code, language="python"):
        from . import codehelp
        return codehelp.outline(code, language)

    def lint_python(self, code):
        from . import codehelp
        return codehelp.lint_python(code)

    def scaffold_python(self, name, description="", kind="module"):
        from . import codehelp
        return codehelp.scaffold_python(name, description, kind)

    def scaffold_js(self, name, description=""):
        from . import codehelp
        return codehelp.scaffold_js(name, description)

    def explain_error(self, traceback_text):
        from . import codehelp
        return codehelp.explain_error(traceback_text)

    def format_json(self, text):
        from . import codehelp
        return codehelp.format_json(text)

    def regex_test(self, pattern, text, flags=""):
        from . import codehelp
        return codehelp.regex_test(pattern, text, flags)

    def review(self, code, language="python"):
        from . import codehelp
        return codehelp.review(code, language)


class CurriculumResource(_Resource):
    """Local A-level and beyond reference. Never uses the network."""

    def subjects(self):
        from . import curriculum
        return curriculum.subjects()

    def levels(self):
        from . import curriculum
        return curriculum.levels()

    def topics(self, subject=None, level=None):
        from . import curriculum
        return curriculum.topics(subject, level)

    def show(self, topic):
        from . import curriculum
        return curriculum.show(topic)

    def search(self, query):
        from . import curriculum
        return curriculum.search(query)


class BoundaryResource(_Resource):
    """Local classifier for alchemy, magic, and similar claims."""

    def classify(self, claim):
        from . import pseudoscience
        return pseudoscience.classify(claim)


class ThresholdResource(_Resource):
    """Local symbolic threshold model. Not sentience or omniscience."""

    def state(self, user=None):
        from . import thresholds
        return thresholds.veil_state(user)

    def embryo(self, cycles=12, seed=0.35, growth=0.25, decay=0.82):
        from . import thresholds
        return thresholds.embryo(cycles, seed, growth, decay)

    def vitruvian(self, user=None):
        from . import thresholds
        return thresholds.vitruvian(user)

    def k_index(self, energy, coherence, narrative, decay=0.82):
        from . import thresholds
        return thresholds.k_index(energy, coherence, narrative, decay)


class WorkerResource(_Resource):
    def health(self, timeout=None):
        return self._client.health(timeout=timeout)

    def capabilities(self, timeout=None):
        return self._client._request(
            "GET", self._client._worker_url("/capabilities"), timeout=timeout
        )

    def diagnose(self, timeout=None):
        return self._client._request(
            "GET", self._client._worker_url("/diagnose"), timeout=timeout
        )

    def source(self, timeout=None):
        return self._client._request_text(
            "GET", self._client._worker_url("/source"), timeout=timeout
        )

    def brain(self, timeout=None):
        """Read the live PHB resonance, activation vector, and topology."""
        return self._client._request(
            "GET", self._client._worker_url("/brain"), timeout=timeout
        )

    def vortex(self, seed="voidai", steps=60, attempts=12, timeout=None):
        """Read a deterministic symbolic Vortex snapshot."""
        query = urllib.parse.urlencode({
            "seed": str(seed)[:200],
            "steps": max(4, min(240, int(steps))),
            "attempts": max(1, min(50, int(attempts))),
        })
        return self._client._request(
            "GET", self._client._worker_url("/vortex") + "?" + query, timeout=timeout
        )


class SynthesisResource(_Resource):
    def __init__(self, client, user=None):
        super().__init__(client)
        self._user = user

    def _user_id(self, user=None):
        value = user if user is not None else self._user
        return str(value).strip() if value else None

    def report(self, question, user=None):
        return synthesis.report(question, user=self._user_id(user))

    def text(self, question, user=None):
        return synthesis.text(synthesis.report(question, user=self._user_id(user)))


class VoidAIClient:
    """Small client for VOIDAI's Worker protocol or any OpenAI-compatible API.

    Worker mode sends ``X-VOID-KEY`` and optionally a Supabase access token.
    OpenAI mode sends a bearer key and appends ``/chat/completions`` when the
    base URL does not already include it.
    """

    def __init__(self, base_url=None, api_key=None, gate_key=None, model=None,
                 timeout=60, max_retries=1, headers=None, protocol=None):
        try:
            self.base_url = netsec.validate_base_url(base_url or config.base_url())
        except ValueError as exc:
            raise VoidAIError(str(exc))
        if api_key is not None and not isinstance(api_key, str):
            raise VoidAIError("api_key must be a string")
        if gate_key is not None and not isinstance(gate_key, str):
            raise VoidAIError("gate_key must be a string")
        if model is not None and not isinstance(model, str):
            raise VoidAIError("model must be a string")
        self.gate_key = gate_key
        self.api_key = api_key
        self.model = model or config.model()
        self.timeout = timeout
        self.max_retries = max(0, int(max_retries))
        self.extra_headers = dict(headers or {})
        host = urllib.parse.urlparse(self.base_url).hostname or ""
        self.protocol = protocol or (
            "worker" if gate_key or host.endswith(".workers.dev") else "openai"
        )
        if self.protocol not in ("worker", "openai"):
            raise VoidAIError("unknown protocol: %s" % self.protocol)
        if self.protocol != "worker":
            self.gate_key = None
        self.chat = ChatResource(self)
        self.conversations = ConversationsResource(self)
        self.protein = ProteinResource(self)
        self.images = ImagesResource(self)
        self.vision = VisionResource(self)
        self.worker = WorkerResource(self)
        self.astra = AstraResource(self)
        self.consciousness = ConsciousnessResource(self)
        self.continuity = ContinuityResource(self)
        self.resonance = ResonanceResource(self)
        self.verify = VerifyResource(self)
        self.physics = PhysicsResource(self)
        self.accelerate = AccelerateResource(self)
        self.compress = CompressResource(self)
        self.medical = MedicalResource(self)
        self.states = StatesResource(self)
        self.isotopes = IsotopesResource(self)
        self.math = MathResource(self)
        self.science = ScienceResource(self)
        self.markov = MarkovResource(self)
        self.biomed = BiomedResource(self)
        self.predict = PredictResource(self)
        self.magic = MagicResource(self)
        self.atlas = AtlasResource(self)
        self.synthesis = SynthesisResource(self)
        self.coherence = CoherenceResource(self)
        self.chronovisor = ChronovisorResource(self)
        self.knowledge = KnowledgeResource(self)
        self.packs = KnowledgePacksResource(self)
        self.scholarship = ScholarshipResource(self)
        self.books = BooksResource(self)
        self.discover = DiscoverResource(self)
        self.retrieval = RetrievalResource(self)
        self.awakening = AwakeningResource(self)
        self.asi = AsiResource(self)
        self.gpt = GptResource(self)
        self.telemetry = TelemetryResource(self)
        self.understanding = UnderstandingResource(self)
        self.layers = LayersResource(self)
        self.code = CodeResource(self)
        self.curriculum = CurriculumResource(self)
        self.boundary = BoundaryResource(self)
        self.thresholds = ThresholdResource(self)
        self.astra_profile = False

    @classmethod
    def from_astra(cls, **overrides):
        """Build a client for a Worker or Hugging Face-hosted Astra model."""
        overrides.pop("protocol", None)
        base_url = (overrides.pop("base_url", None) or config.astra_url()).rstrip("/")
        host = (urllib.parse.urlparse(base_url).hostname or "").lower()
        protocol = "worker" if host.endswith(".workers.dev") else "openai"
        if protocol == "openai" and not (
            base_url.rstrip("/").endswith("/v1")
            or base_url.rstrip("/").endswith("/chat/completions")
        ):
            base_url = base_url.rstrip("/") + "/v1"
        gate_key = overrides.pop("gate_key", None)
        if gate_key is None and protocol == "worker":
            gate_key = config.astra_key() or config.worker_key()
        api_key = overrides.pop("api_key", None)
        if api_key is None:
            if protocol == "openai":
                api_key = config.astra_key() or os.environ.get("HF_TOKEN", "") or config.api_key()
            else:
                api_key = config.supabase_token()
        model = overrides.pop("model", None) or config.astra_model()
        client = cls(
            base_url=base_url,
            gate_key=gate_key or None,
            api_key=api_key or None,
            model=model,
            protocol=protocol,
            **overrides,
        )
        client.astra_profile = True
        return client

    @classmethod
    def from_config(cls, **overrides):
        """Build a client from env vars or the user-level CLI config."""
        base_url = overrides.pop("base_url", None)
        configured_worker = config.worker_url()
        worker = base_url or configured_worker
        protocol = overrides.pop("protocol", None)
        if not protocol:
            if base_url:
                host = urllib.parse.urlparse(base_url).hostname or ""
                same_worker = bool(configured_worker) and (
                    base_url.rstrip("/") == configured_worker.rstrip("/")
                )
                protocol = "worker" if same_worker or host.endswith(".workers.dev") else "openai"
            else:
                protocol = "worker" if configured_worker else "openai"
        if protocol == "worker" and not worker:
            raise VoidAIError(
                "Worker URL is required; set VOIDAI_WORKER_URL or pass base_url"
            )
        api_key = overrides.pop("api_key", None)
        if api_key is None:
            api_key = config.supabase_token() if protocol == "worker" else config.api_key()
        gate_key = overrides.pop("gate_key", None)
        if protocol == "worker" and gate_key is None:
            gate_key = config.worker_key()
        elif protocol != "worker":
            gate_key = None
        return cls(
            base_url=base_url or (worker if protocol == "worker" else config.base_url()),
            gate_key=gate_key or None,
            api_key=api_key or None,
            model=overrides.pop("model", None) or config.model(),
            protocol=protocol,
            **overrides,
        )

    @property
    def modes(self):
        from .phb import MODES
        return dict(MODES)

    def _chat_url(self):
        if self.protocol == "worker":
            return self.base_url
        if self.base_url.endswith("/chat/completions"):
            return self.base_url
        return self.base_url + "/chat/completions"

    def _worker_url(self, path):
        if self.protocol != "worker":
            raise VoidAIError("This endpoint requires Worker protocol")
        return self.base_url + "/" + path.lstrip("/")

    def _headers(self, json_body=False):
        headers = {
            "Accept": "application/json",
            "User-Agent": "VOIDAI-SDK/" + __version__,
        }
        if json_body:
            headers["Content-Type"] = "application/json"
        if self.api_key:
            headers["Authorization"] = "Bearer " + self.api_key
        if self.gate_key:
            headers["X-VOID-KEY"] = self.gate_key
        headers.update(self.extra_headers)
        return headers

    def _request_raw(self, method, url, payload=None, timeout=None, headers=None):
        body = json.dumps(payload).encode("utf-8") if payload is not None else None
        request_headers = self._headers(payload is not None)
        request_headers.update(headers or {})
        request = urllib.request.Request(
            url, data=body, headers=request_headers, method=method
        )
        opener = urllib.request.build_opener(netsec.NoRedirectHandler())
        attempt = 0
        while True:
            try:
                with opener.open(
                    request, timeout=timeout if timeout is not None else self.timeout
                ) as response:
                    raw = response.read(MAX_RESPONSE_BYTES + 1)
                    if len(raw) > MAX_RESPONSE_BYTES:
                        raise VoidAIError(
                            "Response exceeds %d bytes" % MAX_RESPONSE_BYTES,
                            status=response.status,
                        )
                    return raw, dict(response.headers), response.status
            except urllib.error.HTTPError as exc:
                raw = exc.read(MAX_RESPONSE_BYTES + 1) if exc.fp else b""
                if len(raw) > MAX_RESPONSE_BYTES:
                    raw = raw[:MAX_RESPONSE_BYTES]
                text = raw.decode("utf-8", "replace")
                if exc.code in RETRYABLE_STATUS and attempt < self.max_retries:
                    attempt += 1
                    time.sleep(_retry_delay(attempt, _retry_after_seconds(exc.headers)))
                    continue
                raise VoidAIError(
                    self._error_message(exc.code, text), status=exc.code, body=text
                )
            except urllib.error.URLError as exc:
                raise VoidAIError("Cannot reach %s: %s" % (url, exc.reason))
            except TimeoutError:
                raise VoidAIError("Request to %s timed out" % url)

    def _request_with_status(self, method, url, payload=None, timeout=None):
        raw, _headers, status = self._request_raw(method, url, payload, timeout=timeout)
        text = raw.decode("utf-8", "replace")
        if not text.strip():
            return {}, status
        try:
            return json.loads(text), status
        except ValueError:
            raise VoidAIError("Response was not JSON", status=status, body=text[:500])

    def _request(self, method, url, payload=None, timeout=None):
        data, _status = self._request_with_status(method, url, payload, timeout=timeout)
        return data

    def _request_text(self, method, url, timeout=None):
        raw, _headers, _status = self._request_raw(method, url, timeout=timeout)
        return raw.decode("utf-8", "replace")

    def _image(self, payload, timeout=None):
        raw, headers, status = self._request_raw(
            "POST", self._worker_url("/image"), payload, timeout=timeout,
            headers={"Accept": "image/*"},
        )
        content_type = headers.get("Content-Type", "application/octet-stream")
        if not content_type.lower().startswith("image/"):
            raise VoidAIError(
                "Image endpoint returned %s" % content_type,
                status=status, body=raw.decode("utf-8", "replace")[:500],
            )
        if not raw:
            raise VoidAIError("Image endpoint returned an empty body", status=status)
        return ImageResult(data=raw, content_type=content_type, headers=headers)

    @staticmethod
    def _error_message(status, raw):
        message = ""
        try:
            data = json.loads(raw) if raw and raw.strip() else {}
        except ValueError:
            data = {}
        error = data.get("error") if isinstance(data, dict) else None
        if isinstance(error, dict):
            message = error.get("message") or ""
        elif isinstance(error, str):
            message = error
        if not message:
            message = (raw or "").strip()[:300]
        else:
            message = str(message)[:300]
        return "HTTP %s%s" % (status, (": " + message) if message else "")

    def health(self, timeout=None):
        if self.protocol != "worker":
            raise VoidAIError("health() is only available for Worker protocol")
        data = self._request("GET", self.base_url + "/health", timeout=timeout)
        if not isinstance(data, dict):
            raise VoidAIError("Health response was not a JSON object")
        return data

    def request(self, path, method="GET", payload=None, timeout=None):
        """Call any Worker or OpenAI-compatible path through the configured auth."""
        if not isinstance(path, str) or not path.strip():
            raise VoidAIError("request path is required")
        path = path.strip()
        if path.startswith("http://") or path.startswith("https://"):
            parsed = urllib.parse.urlparse(path)
            if parsed.username or parsed.password:
                raise VoidAIError("absolute request URLs must not contain credentials")
            try:
                same_origin = netsec.is_same_origin(path, self.base_url)
            except ValueError:
                raise VoidAIError("absolute request URL has an invalid port")
            if not same_origin:
                raise VoidAIError("absolute request URLs must match the configured origin")
            url = path
        elif self.protocol == "worker":
            url = self._worker_url(path)
        else:
            url = self.base_url + "/" + path.lstrip("/")
        return self._request(method.upper(), url, payload, timeout=timeout)
