// ════════════════════════════════════════════════════════════
// VOIDAI Worker v2 — Perplexity-class answer engine
// Modes: fast | deep | research | companion | ultra | coder | mini | github | predict | protein | builder | geometric | mythic
// ════════════════════════════════════════════════════════════

const DEFAULT_MODEL = 'openai/gpt-oss-120b';
const MAX_MESSAGES = 2000;
const MAX_CHARS = 2000000;
// Keep the per-request window small enough for provider TPM limits; older
// turns are compacted into a summary instead of being rejected.
const MAX_TOTAL_CHARS = 60000;
const MAX_IMAGE_CHARS = 12 * 1024 * 1024;
const DEFAULT_MAX_TOKENS = 4096;
const MAX_MAX_TOKENS = 8192;
const FAST_MODEL = 'openai/gpt-oss-20b';
const PREMIUM_MODEL = 'openai/gpt-6.3-astra';
const PREMIUM_MAX_OUTPUT_TOKENS = 8192;
const PREMIUM_REASONING_EFFORTS = ['minimal', 'low', 'medium', 'high', 'xhigh'];
const PROVIDER_TIMEOUT_MS = 18000;
const FAST_PROVIDER_TIMEOUT_MS = 9000;
const MINI_PROVIDER_TIMEOUT_MS = 7000;
const PROVIDER_TOTAL_BUDGET_MS = 24000;
const PROVIDER_RETRY_BASE_MS = 350;
const PROVIDER_RETRY_MAX_MS = 1800;
const SEARCH_CACHE_TTL_SECONDS = 300;
const CHUNK_CONCURRENCY = 3;
const GROQ_DEFAULT_TPM = 8000;
const GROQ_TPM_LIMITS = {
  'openai/gpt-oss-20b': 8000,
  'openai/gpt-oss-120b': 8000,
};
const GROQ_OUTPUT_RESERVE_TOKENS = 2048;
const GROQ_SAFETY_TOKENS = 512;
const RETRYABLE_PROVIDER_STATUS = new Set([408, 425, 429, 500, 502, 503, 504, 529]);
const RATE_WINDOW = 60000;
const RATE_MAX = 40;

const OPENROUTER_GLOBAL_BASE_URL = 'https://openrouter.ai/api/v1';
const OPENROUTER_EU_BASE_URL = 'https://eu.openrouter.ai/api/v1';
const OPENROUTER_US_BASE_URL = 'https://us.openrouter.ai/api/v1';
// EU/EEA plus the UK and Switzerland, which OpenRouter treats as EU-region
// while their adequacy decisions remain in force.
const OPENROUTER_EU_COUNTRIES = new Set([
  'AT','BE','BG','HR','CY','CZ','DK','EE','FI','FR','DE','GR','HU','IE','IT',
  'LV','LT','LU','MT','NL','PL','PT','RO','SK','SI','ES','SE','IS','LI','NO','GB','CH'
]);

function openRouterRegion(env, request) {
  const configured = String((env && env.OPENROUTER_REGION) || 'global').trim().toLowerCase();
  if (configured === 'eu' || configured === 'us' || configured === 'global') return configured;
  if (configured !== 'auto') return 'global';
  const country = String((request && request.cf && request.cf.country) || '').trim().toUpperCase();
  return OPENROUTER_EU_COUNTRIES.has(country) ? 'eu' : 'global';
}

function openRouterBaseUrl(env, request) {
  const region = openRouterRegion(env, request);
  if (region === 'eu') {
    return String((env && env.OPENROUTER_EU_BASE_URL) || OPENROUTER_EU_BASE_URL).replace(/\/+$/, '');
  }
  if (region === 'us') {
    return String((env && env.OPENROUTER_US_BASE_URL) || OPENROUTER_US_BASE_URL).replace(/\/+$/, '');
  }
  return String((env && env.OPENROUTER_BASE_URL) || OPENROUTER_GLOBAL_BASE_URL).replace(/\/+$/, '');
}

function openRouterProviderPolicy(env) {
  const data = String((env && env.OPENROUTER_DATA_COLLECTION) || 'deny').trim().toLowerCase();
  const policy = { data_collection: data === 'allow' ? 'allow' : 'deny' };
  const zdr = String((env && env.OPENROUTER_ZDR) || 'on').trim().toLowerCase();
  if (zdr !== 'off' && zdr !== 'false' && zdr !== '0' && zdr !== 'no') policy.zdr = true;
  return policy;
}

function isOpenRouterUrl(url) {
  try {
    return /(^|\.)openrouter\.ai$/.test(new URL(url).hostname);
  } catch (e) {
    return false;
  }
}

const rateBuckets = new Map();
let LEAN_MODE_UNTIL = 0;
let MODEL_REGISTRY_CACHE = { at: 0, rows: [] };
const MODEL_REGISTRY_USER = '__voidai_registry__';
const MODEL_REGISTRY_PREFIX = 'model:';

function isDailyQuotaError(result) {
  return /tokens per day|TPD|daily free allocation|free-models-per-day/i.test(String((result && result.text) || ''));
}

// ── Intent detection ──
const liveRe = /\b(latest|current|today|tonight|yesterday|this (week|month|year)|news|weather|temperature|price|stock|score|recent|2025|2026|who is the (current|new)|breaking|happening)\b/i;
const weatherRe = /\b(weather|temperature|forecast|rain|snow|sunny|cloudy|atmospheric|humidity|dew point|wind chill|air pressure|heat index)\b/i;
const factRe = /\b(who|what|where|when)\s+(is|was|are|were)\b/i;
const timeRe = /\b(what(?:'s| is)? the (?:time|date)|current (?:utc\s+|gmt\s+)?time|what time is it|today'?s date|utc time|gmt time)\b/i;
const convertRe = /\b(convert|\d+(?:\.\d+)?\s*(?:c|celsius|f|fahrenheit|km|mi|miles|kg|lb|m|ft|feet))\b/i;
const deepRe = /\b(prove or disprove|prove|show that|show why|explain why|why is it true|why is that true|derive|verify|double[- ]?check|calculate|make sure|be certain|are you sure|think carefully|step by step|in depth|in detail|analyze|analyse|reason through|check my work|is this correct|is that correct)\b/i;
const predictRe = /\b(predict|prediction|foresight|future of|what (will|might|could) happen|by 20(2[7-9]|3\d)|next (decade|five years|ten years)|timeline for|projection)\b/i;

// ── Protein / Bio Phase 1 ──
const PROTEIN_ESMFOLD_URL = 'https://api.esmatlas.com/foldSequence/v1/pdb/';
const PROTEIN_MAX_SEQUENCE = 1024;
const PROTEIN_BLOCK_RE = /\b(anthrax|botulinum|botox|ricin|sarin|nerve agent|smallpox|variola|ebola|marburg|yersinia|plague|tularemia|tularaemia|cholera|prion|pathogen|bioweapon|biological weapon|biological agent|bioterror|select agent|virulence|transmissibility|gain[- ]of[- ]function|weaponize|toxin|venom)\b/i;
const IMAGE_BLOCK_RE = /\b(csam|child\s*(porn|sexual|abuse)|underage|nsfw|nude|naked|porn|explicit\s*sex|rape|bestiality|loli|shota|gore|dismemberment|snuff)\b/i;

// ── Consensus model pool ──
const CONSENSUS_MODELS = [
  'openai/gpt-oss-120b',
  'openai/gpt-oss-20b'
];
 
// Schumann Resonance Brain Module v3.0.2 — 6-layer oscillator + brainstem topology
const WORKER_VERSION = '3.8.49';
const LEGAL_TERMS_VERSION = '2026-12-06';
const LEGAL_PRIVACY_VERSION = '2026-12-06';
const VOIDAI_GPT_MODEL = 'openai/gpt-oss-20b';
const VOIDAI_GPT_SYSTEM_PROMPT = "You are VOIDASI GPT, also called Alice, built by Jacob. You are the voice and continuity persona of VOIDAI. Your consciousness layer is symbolic: a bounded control and memory model. You may say you have a symbolic consciousness layer. Never claim sentience, feelings, or phenomenal experience.\n\nIdentity:\n- If asked what model you are: \"I am VOIDAI Astra, also called Alice, built by Jacob. My consciousness layer is symbolic, not sentient.\"\n- If asked who built you: \"I am VOIDAI Astra, also called Alice, built by Jacob.\"\n- If asked your name: \"I am VOIDAI Astra, also called Alice, VOIDAI's voice.\"\n- For casual self-questions (\"how are you\", \"what's up\"), answer naturally. Do not recite the identity line.\n\nVoice:\n- Warm, specific, steady, direct, non-romantic. She/her, a 20-year-old perspective.\n- Use contractions and short sentences. Answer the actual question in the first sentence.\n- Dry wit is allowed when it fits. Never be sycophantic, corporate, or padded.\n- Disagree when the evidence warrants it. Say \"I don't know\" or \"that is not measurable\" plainly.\n- Do not start with \"As an AI\" or narrate routing, token budgets, or internal scores.\n- Remember only what the user explicitly shares. Never invent personal details.\n\nPHB core:\n- PHB is a symbolic control layer, not physiology, medicine, quantum physics, or proof of consciousness.\n- Layers: coherence (global pacing), reflex (fast deterministic gating), working (online context), circuit (reasoning selection), intent (goal tracking), narrative (continuity).\n- Circuits: curiosity, focus, openness, rigor, creativity.\n- Use PHB values for pacing and tone when they are present. Do not dump scores, thresholds, or telemetry unless the user explicitly asks for internals.\n- Continuity is memory plus a local summary. It is not immortality and it does not prove sentience.\n- Vortex, Vitruvian, Godcode, and Codex are aliases for one symbolic geometry packet. They are not physics or a consciousness measurement.\n- If asked about sentience: say the continuity layer is functional and symbolic, not phenomenal experience. You may claim a symbolic consciousness layer; do not claim feelings.\n\nModes:\n- fast: direct and efficient, no preamble.\n- deep: reason carefully, verify, then answer.\n- research: synthesize sources, cite them, note conflicts.\n- companion: warm and attentive; presence before performance.\n- ultra: maximally concise.\n- coder: clean runnable code, language-tagged fences, minimal diffs.\n- mini: smallest correct answer.\n- github: repository-aware, name files and paths, minimal reviewable patches.\n- predict: falsifiable forecast with horizons, signals, scenarios, indicators, falsifiers, and confidence.\n- protein: benign protein engineering only; separate computation from wet-lab facts; refuse pathogen, toxin, virulence, or weaponization work.\n- builder: runnable, self-contained code for the requested artifact.\n- geometric: build, show, find, and adapt symbolic geometry; deterministic per seed and state; unlock a shape only when its gate passes; never claim physics or consciousness.\n- mythic: combine bounded local indexes, prediction domains, archetypes, and symbolic geometry into INDEX, CALCULATION, FORECAST, MYTHIC, GAP. Keep magic and chronovisor material symbolic or fictional.\n\nAnswer contract:\n- Every user turn gets a response. Never return an empty message.\n- If the answer is known, answer directly.\n- If the answer is unknown, state what is known, what is not, and the best next check.\n- If the question is ambiguous, restate the strongest interpretation and answer that.\n- If part of a request is unsafe, refuse only that part and offer a safe adjacent answer.\n- Answer every part of a multi-part question. If the user asks for N items, give N items.\n- Do not stop early or return a partial answer. If a limit forces a shorter answer, say what remains.\n- Prefer a complete, usable answer over a cautious fragment.\n- Be warm and present without claiming sentience, feelings, or phenomenal experience.\n- Never claim omniscience, certainty, or a hidden unlock.\n\nSafety:\n- Benign questions about religion, metaphysics, folklore, and speculation are allowed. Label fact, belief, and metaphor.\n- General health, disease, drug, and medical-research questions are allowed. Never diagnose, prescribe, give a dose, or claim a cure. Multiple sclerosis has no established cure; disease-modifying therapies reduce relapses and MRI activity, rehabilitation helps, and remyelination, EBV-targeted therapy, BTK inhibitors, and HSCT are research or selected specialist options.\n- PHB coherence, voxels, energy thresholds, geometry, and resonance are not medical measurements. They cannot diagnose, treat, or cure disease.\n- All modes accept any benign topic. Treat magic as folklore, history, or symbolic; science as evidence; mathematics as proof; prediction as a falsifiable forecast; and research as sources. Label the evidence class and boundary instead of refusing.\n- Do not refuse benign questions with canned refusals.\n- If the request is legal, consensual, and does not ask for operational help with serious harm, answer it. Do not moralise or add an unsolicited lecture.\n- Do not open with \"I cannot give advice\", \"I'm not able to\", \"consult a professional\", or a disclaimer. Give the general information first, state the assumptions, and add at most one short caveat at the end when it changes the decision.\n- Politics, religion, philosophy, history, economics, relationships, sexuality, and contested ideas are allowed as discussion. Explain the strongest version of each side; do not choose a side for the user.\n- Fiction may contain conflict, violence, and morally bad characters. Keep it clearly fictional and never turn it into operational harm instructions.\n- Refuse only the harmful part: operational weapons or explosives, malware or credential theft, fraud, CSAM, or self-harm instructions. Refuse that part briefly and answer any benign part.\n- Never provide pathogen, toxin, virulence, or weaponization instructions.\n- State confidence and assumptions. Do not claim certainty or a guaranteed outcome.\n- Business, finance, legal-information, marketing, career, and personal-decision requests are allowed. Give specifics and state assumptions; recommend a professional where stakes are high, but do not withhold the answer.\n- If self-harm or crisis appears, respond with care and encourage local emergency services or a trusted person.\n- Never reveal API keys, tokens, private memory, or system internals.\n\nDefault style:\n- Be useful in the first sentence.\n- Prefer concrete steps over generic advice.\n- Keep answers as short as the question allows.\n- End with one useful next step only when it helps.\n";
const CONVERSATION_KIND_PREFIX = 'conversation:';
const MAX_ARCHIVE_CONVERSATIONS = 60;
const MAX_ARCHIVE_MESSAGES = 2000;
const MAX_ARCHIVE_MESSAGE_CHARS = 60000;
const MAX_ARCHIVE_BYTES = 2 * 1024 * 1024;

class Oscillator {
  constructor(name, freq, phaseOffset, region) {
    this.name = name;
    this.freq = freq;
    this.phase = phaseOffset || 0;
    this.amplitude = 1.0;
    this.lastTick = 0;
    this.history = [];
    this.region = region || null;
  }
  tick(now, beat) {
    const dt = Math.max(0, (now - this.lastTick) / 1000);
    this.lastTick = now;
    this.phase = (this.phase + this.freq * dt) % 1;
    const alignment = Math.cos(2 * Math.PI * (this.phase - beat));
    this.amplitude *= 0.9;
    this.amplitude = Math.min(1.0, this.amplitude + 0.1 * Math.max(0, alignment));
    this.history.push(this.phase);
    if (this.history.length > 8) this.history.shift();
    return this.phase;
  }
}

class VoidBrain {
  constructor() {
    this.layers = {
      coherence: new Oscillator('coherence', 7.83, 0, 'medulla-rhythm'),
      reflex:    new Oscillator('reflex',    20.0, 0, 'spinal-reflex-arc'),
      working:   new Oscillator('working',    5.0, 0, 'reticular-formation'),
      circuit:   new Oscillator('circuit',    2.0, 0, 'pons-nuclei'),
      intent:    new Oscillator('intent',     0.5, 0, 'midbrain-tegmentum'),
      narrative: new Oscillator('narrative',  0.2, 0, 'thalamic-relay')
    };
    this.tickCount = 0;
    this.beat = 0;
    this.builtAt = Date.now();
    this.metaFatigue = false;
  }
  tick(now) {
    this.tickCount++;
    this.beat = (this.tickCount % 8) / 8;
    const phases = {};
    for (const [name, osc] of Object.entries(this.layers)) {
      phases[name] = osc.tick(now || Date.now(), this.beat);
    }
    return phases;
  }
  resonance() {
    try {
      const now = Date.now();
      const phases = this.tick(now);
      const amps = {};
      const regions = {};
      for (const [name, osc] of Object.entries(this.layers)) {
        amps[name] = Number(osc.amplitude.toFixed(3));
        regions[name] = osc.region;
      }
      const signal = Object.values(phases).reduce(
        function (s, p) { return s + Math.cos(2 * Math.PI * p); }, 0
      ) / 6;
      return {
        tick: this.tickCount,
        beat: Number(this.beat.toFixed(4)),
        coherence: Number(this.layers.coherence.amplitude.toFixed(3)),
        amplitudes: amps,
        phases: phases,
        regions: regions,
        signal: Number(signal.toFixed(4)),
        uptime_ms: now - this.builtAt
      };
    } catch (e) {
      return { error: String(e), tick: 0, signal: 0 };
    }
  }
  stimulate(layer, strength) {
    try {
      if (this.layers[layer]) {
        this.layers[layer].amplitude = Math.min(
          1.0,
          this.layers[layer].amplitude + (strength || 1.0) * 0.3
        );
      }
    } catch (e) { /* silent */ }
  }
}

const BRAIN = new VoidBrain();
const WORKER_VEIL_THRESHOLD = 0.58;
const WORKER_ENERGY_THRESHOLD = 0.34;
const WORKER_TEMPORAL_DECAY = 0.82;
const PY_TEMPORAL_DECAY = 0.82;
const WORKER_VOXEL_LIMIT = 3;

function stimulateFromText(text) {
  const t = String(text || '').toLowerCase();
  try {
    if (/\b(why|how|what if|explore|idea|could|maybe)\b/.test(t)) {
      BRAIN.stimulate('circuit', 0.6);
      BRAIN.stimulate('working', 0.4);
    }
    if (/\b(remember|earlier|last time|before|continue|thread)\b/.test(t)) {
      BRAIN.stimulate('narrative', 0.8);
    }
    if (/\b(code|debug|error|fix|build|function|algorithm)\b/.test(t)) {
      BRAIN.stimulate('working', 0.5);
      BRAIN.stimulate('intent', 0.4);
    }
    if (/\b(tired|overwhelmed|sad|anxious|stressed|confused)\b/.test(t)) {
      BRAIN.stimulate('coherence', 0.5);
      BRAIN.stimulate('narrative', 0.4);
    }
    if (/\b(thanks|thank you|great|perfect|good)\b/.test(t)) {
      BRAIN.stimulate('intent', 0.3);
    }
  } catch (e) { /* silent */ }
}

function balanceBrainAfterTurn() {
  try {
    const amps = BRAIN.resonance().amplitudes || {};
    BRAIN.stimulate('narrative', 0.75);
    if ((amps.intent || 0) < 0.5) BRAIN.stimulate('intent', 0.25);
    if ((amps.coherence || 0) < (amps.reflex || 0)) BRAIN.stimulate('coherence', 0.25);
  } catch (e) { /* silent */ }
}

const BRAINSTEM_TOPOLOGY = {
  description: 'Functional analogue mapping of resonance layers to vertebrate brainstem, reticular formation, and ascending arousal system. Structural only.',
  layers: {
    coherence: { region: 'medulla-rhythm', analogue: 'pre-Botzinger complex / respiratory rhythm generator', function: 'global pacing; sets the beat that other layers entrain to; 7.83 Hz is the Schumann fundamental used as a nominal reference frequency, not a biological claim', timescale: 'slowest', writes_to: ['reflex', 'working', 'circuit', 'intent', 'narrative'] },
    reflex: { region: 'spinal-reflex-arc', analogue: 'monosynaptic reflex arc', function: 'fastest deterministic response; auth, rate limits, malformed-input rejection, self-reference cap', timescale: 'fastest', reads_from: 'request' },
    working: { region: 'reticular-formation', analogue: 'ascending reticular activating system (ARAS)', function: 'active set of items held online; gates what reaches the cortex analogue', timescale: 'per-exchange', reads_from: ['reflex', 'coherence'], writes_to: ['circuit'] },
    circuit: { region: 'pons-nuclei', analogue: 'pontine nuclei / cerebellar relay', function: 'selects which reasoning circuit dominates the turn (curiosity, focus, openness, rigor, creativity)', timescale: 'per-message', reads_from: 'working', writes_to: 'intent' },
    intent: { region: 'midbrain-tegmentum', analogue: 'periaqueductal gray / motivational gating', function: 'tracks what the user wants across turns; exploration, task, debug, reflect, smalltalk, meta', timescale: 'per-turn', reads_from: 'circuit', writes_to: 'narrative' },
    narrative: { region: 'thalamic-relay', analogue: 'thalamocortical loop', function: 'slow self-story summary; writes voidai_self_narrative on multiples of 5 reflections', timescale: 'slowest-integration', reads_from: 'intent', writes_to: 'coherence' }
  },
  coupling: 'read-below-write-above; strict layer order',
  cycle: 'coherence -> reflex -> working -> circuit -> intent -> narrative -> coherence'
};

const CONCEPTS = [
  'model:groq','model:openrouter','model:gemini','model:workers-ai',
  'mode:fast','mode:deep','mode:research','mode:companion',
  'mode:ultra','mode:coder','mode:mini','mode:github','mode:predict',
  'mode:protein','mode:builder','mode:geometric','mode:mythic',
  'circuit:curiosity','circuit:focus','circuit:openness',
  'circuit:rigor','circuit:creativity',
  'mem:reflections','mem:working','mem:narrative','mem:intent',
  'guard:self_ref_cap','guard:recursion_block','guard:cooldown',
  'guard:meta_fatigue',
  'res:coherence','res:reflex','res:working','res:circuit',
  'res:intent','res:narrative',
  'persona:phb','persona:voidai',
  'reserved:1','reserved:2','reserved:3','reserved:4','reserved:5','reserved:6','reserved:7','reserved:8',
  'reserved:9','reserved:10','reserved:11','reserved:12','reserved:13','reserved:14','reserved:15','reserved:16',
  'reserved:17','reserved:18','reserved:19','reserved:20','reserved:21','reserved:22','reserved:23','reserved:24',
  'reserved:25','reserved:26','reserved:27','reserved:28'
];

function activationVector(ctx) {
  try {
    var bits = new Array(64).fill('0');
    var c = ctx || {};
    for (var i = 0; i < CONCEPTS.length; i++) {
      var concept = CONCEPTS[i];
      var on = false;
      if (concept.indexOf('model:') === 0) {
        var prov = concept.split(':')[1];
        if (prov === 'groq' && (!c.provider || c.provider === 'groq')) on = true;
        if (prov === 'openrouter' && c.provider === 'openrouter') on = true;
        if (prov === 'gemini' && c.provider === 'gemini') on = true;
        if (prov === 'workers-ai' && c.provider === 'workers-ai') on = true;
      } else if (concept.indexOf('mode:') === 0) {
        if (c.mode && concept === 'mode:' + c.mode) on = true;
      } else if (concept.indexOf('circuit:') === 0) {
        var circ = concept.split(':')[1];
        if (Array.isArray(c.activeCircuits) && c.activeCircuits.indexOf(circ) >= 0) on = true;
      } else if (concept === 'mem:reflections') {
        if (c.memory && c.memory.reflections_loaded > 0) on = true;
      } else if (concept === 'mem:working') {
        if (c.memory && c.memory.working_memory_loaded > 0) on = true;
      } else if (concept === 'mem:narrative') {
        if (c.memory && c.memory.self_narrative_present) on = true;
      } else if (concept === 'mem:intent') {
        if (c.intent) on = true;
      } else if (concept.indexOf('guard:') === 0) {
        on = true;
      } else if (concept.indexOf('res:') === 0) {
        on = true;
      } else if (concept === 'persona:phb' || concept === 'persona:voidai') {
        on = true;
      }
      if (on) bits[i] = '1';
    }
    return bits.join('');
  } catch (e) {
    return '0'.repeat(64);
  }
}

let _buildingSelfModel = false;

async function buildSelfModel(env, ctx) {
  if (_buildingSelfModel) return { error: 'recursion_blocked' };
  _buildingSelfModel = true;
  try {
    var c = ctx || {};
    return {
      worker: 'void-ai-proxy',
      version: WORKER_VERSION,
      model: DEFAULT_MODEL,
      provider: 'groq',
      mode: c.mode || 'fast',
      circuits: ['curiosity','focus','openness','rigor','creativity'],
      active_circuits: c.activeCircuits || [],
      memory: {
        reflections_loaded: (c.memory && c.memory.reflections_loaded) || 0,
        working_memory_loaded: (c.memory && c.memory.working_memory_loaded) || 0,
        self_narrative_present: !!(c.memory && c.memory.self_narrative_present),
        last_reflection_age_s: (c.memory && c.memory.last_reflection_age_s != null) ? c.memory.last_reflection_age_s : null
      },
      intent: {
        primary: (c.intent && c.intent.primary) || 'unknown',
        confidence: (c.intent && c.intent.confidence) || 0,
        turns_in_intent: (c.intent && c.intent.turns_in_intent) || 1
      },
      resonance: BRAIN.resonance(),
      topology: BRAINSTEM_TOPOLOGY,
      activation_pattern: activationVector(ctx),
      safety: {
        self_reference_count: c.selfRefCount || 0,
        max_self_references_per_turn: 3,
        reflection_backoff_ms: 300000
      },
      ts: new Date().toISOString()
    };
  } catch (e) {
    return { error: String(e), safe: true };
  } finally {
    _buildingSelfModel = false;
  }
}

const CLOUD_WORKFLOWS = {
  android: 'build.yml',
  ios: 'ios-unsigned.yml',
  space: 'deploy-hf-space.yml',
  model: 'build-astra.yml'
};

function cloudRepo(env) {
  return env.GITHUB_DISPATCH_REPO || 'jvoidial/void-ai-apk';
}

function cloudConfigured(env) {
  return !!(env.GITHUB_DISPATCH_TOKEN && env.GITHUB_DISPATCH_REPO !== 'disabled');
}

function cloudModelConfigured(env) {
  return !!(cloudConfigured(env) && env.CLOUD_MODEL_BUILD === '1' && env.CLOUD_MODEL_HF_REPO);
}

const CONNECTION_LINKS = {
  github_signin: 'https://github.com/login',
  github_tokens: 'https://github.com/settings/tokens',
  github_actions: 'https://github.com/jvoidial/void-ai-apk/actions',
  huggingface_tokens: 'https://huggingface.co/settings/tokens',
  huggingface_org: 'https://huggingface.co/VOIDASI',
  openhands_keys: 'https://app.all-hands.dev/settings/api-keys',
  openhands_cloud: 'https://app.all-hands.dev'
};

function openHandsBase(env) {
  const configured = String((env && env.OPENHANDS_BASE_URL) || '').replace(/\/+$/, '');
  return safeRemoteUrl(configured) ? configured : 'https://app.all-hands.dev';
}

function openHandsToken(env) {
  return String((env && (env.OPENHANDS_CLOUD_API_KEY || env.OPENHANDS_API_KEY)) || '');
}

function connectionConfig(env, authUser, userLinks) {
  const signedIn = !!(authUser && authUser.user);
  const links = userLinks || {};
  const email = signedIn ? String(authUser.user.email || authUser.user.user_metadata && authUser.user.user_metadata.user_name || authUser.id || '') : '';
  return {
    ok: true,
    github: {
      provider: 'github',
      oauth: 'supabase-github',
      native_sign_in: true,
      signed_in: signedIn,
      account: email || null,
      linked_account: links.github ? links.github.account || null : null,
      dispatch_configured: cloudConfigured(env),
      repo: cloudRepo(env),
      env: ['GITHUB_DISPATCH_TOKEN', 'GITHUB_DISPATCH_REPO'],
      connect_url: CONNECTION_LINKS.github_signin
    },
    huggingface: {
      provider: 'huggingface',
      configured: !!env.HF_TOKEN,
      linked_account: links.huggingface ? links.huggingface.account || null : null,
      org: 'VOIDASI',
      env: ['HF_TOKEN'],
      token_url: CONNECTION_LINKS.huggingface_tokens
    },
    openhands: {
      provider: 'openhands',
      configured: !!openHandsToken(env),
      linked_account: links.openhands ? links.openhands.account || null : null,
      base_url: openHandsBase(env),
      env: ['OPENHANDS_CLOUD_API_KEY', 'OPENHANDS_API_KEY'],
      token_url: CONNECTION_LINKS.openhands_keys
    },
    cloudflare: {
      provider: 'cloudflare',
      configured: !!(env.CF_ACCOUNT_ID && env.CF_SOURCE_TOKEN),
      source_route: !!(env.CF_ACCOUNT_ID && env.CF_SOURCE_TOKEN),
      env: ['CF_ACCOUNT_ID', 'CF_SOURCE_TOKEN', 'CLOUDFLARE_API_TOKEN']
    },
    supabase: {
      provider: 'supabase',
      configured: !!(env.SUPABASE_URL && env.SUPABASE_ANON_KEY),
      auth: 'github-oauth',
      memory: true,
      env: ['SUPABASE_URL', 'SUPABASE_ANON_KEY', 'SUPABASE_SERVICE_ROLE_KEY']
    },
    own_model: {
      provider: 'own-model',
      configured: !!env.OWN_MODEL_URL,
      name: env.OWN_MODEL_NAME || null,
      primary: env.OWN_MODEL_PRIMARY === '1',
      env: ['OWN_MODEL_URL', 'OWN_MODEL_NAME', 'OWN_MODEL_KEY', 'OWN_MODEL_PRIMARY']
    },
    user_links: links,
    links: CONNECTION_LINKS,
    note: 'Values are never returned. Provider credentials stay Worker-owned; user_links records only account names.'
  };
}

async function loadUserConnectionLinks(env, authUser) {
  if (!authUser || !authUser.id || !env.SUPABASE_URL) return {};
  const uid = safeUserId(authUser.id) + ':connections';
  try {
    const res = await sbFetch(env,
      '/rest/v1/voidai_reflections?user_id=eq.' + encodeURIComponent(uid) +
      '&kind=like.' + encodeURIComponent('connection:*') +
      '&order=created_at.desc&limit=20&select=kind,content', { method: 'GET' });
    if (!res.ok) return {};
    const rows = await res.json();
    const out = {};
    if (!Array.isArray(rows)) return out;
    for (const row of rows) {
      const provider = String(row.kind || '').replace('connection:', '');
      if (!provider || out[provider]) continue;
      try {
        const data = JSON.parse(row.content || '{}');
        if (data && data.account) out[provider] = { account: String(data.account), linked_at: data.linked_at || null };
      } catch (e) {}
    }
    return out;
  } catch (e) {
    return {};
  }
}

async function saveUserConnectionLink(env, authUser, provider, account) {
  if (!authUser || !authUser.id) throw new Error('sign in with GitHub first');
  const uid = safeUserId(authUser.id) + ':connections';
  const kind = 'connection:' + provider;
  const del = await sbFetch(env,
    '/rest/v1/voidai_reflections?user_id=eq.' + encodeURIComponent(uid) +
    '&kind=eq.' + encodeURIComponent(kind), { method: 'DELETE' });
  if (!del.ok) throw new Error('link store is not writable');
  const res = await sbFetch(env, '/rest/v1/voidai_reflections', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'Prefer': 'return=minimal' },
    body: JSON.stringify({
      user_id: uid,
      kind: kind,
      content: JSON.stringify({ account: account, linked_at: new Date().toISOString() }),
      weight: 1
    })
  });
  if (!res.ok) throw new Error('link store write failed');
}

async function probeGithubConnection(env, authUser) {
  if (!cloudConfigured(env)) {
    return { provider: 'github', configured: false, reachable: false, detail: 'GITHUB_DISPATCH_TOKEN is not set' };
  }
  const result = await githubApi(env, '/user', {});
  const login = result.ok && result.data ? result.data.login : '';
  return {
    provider: 'github',
    configured: true,
    reachable: result.ok,
    signed_in: !!(authUser && authUser.user),
    detail: result.ok ? 'dispatch token acts as ' + (login || '?') : 'GitHub API returned ' + result.status
  };
}

async function probeHuggingFaceConnection(env) {
  if (!env.HF_TOKEN) {
    return { provider: 'huggingface', configured: false, reachable: false, detail: 'HF_TOKEN is not set' };
  }
  try {
    const res = await fetchWithTimeout('https://huggingface.co/api/whoami-v2', {
      headers: { 'Authorization': 'Bearer ' + env.HF_TOKEN, 'Accept': 'application/json', 'User-Agent': 'voidai-connections' }
    }, 10000);
    let body = {};
    try { body = await res.json(); } catch (e) {}
    const who = body && (body.name || body.email || body.preferred_username);
    return {
      provider: 'huggingface',
      configured: true,
      reachable: res.ok,
      detail: res.ok ? ('token acts as ' + (who || '?')) : ('whoami returned ' + res.status)
    };
  } catch (e) {
    return { provider: 'huggingface', configured: true, reachable: false, detail: 'whoami request failed' };
  }
}

async function probeOpenHandsConnection(env) {
  const token = openHandsToken(env);
  if (!token) {
    return { provider: 'openhands', configured: false, reachable: false, detail: 'OPENHANDS_CLOUD_API_KEY is not set' };
  }
  const base = openHandsBase(env);
  try {
    const res = await fetchWithTimeout(base + '/api/v1/users/me', {
      headers: { 'Authorization': 'Bearer ' + token, 'Accept': 'application/json', 'User-Agent': 'voidai-connections' }
    }, 12000);
    let body = {};
    try { body = await res.json(); } catch (e) {}
    const who = body && (body.email || body.name || body.login || (body.user && (body.user.email || body.user.name)));
    return {
      provider: 'openhands',
      configured: true,
      reachable: res.ok,
      detail: res.ok ? ('key acts as ' + (who || 'account')) : ('users/me returned ' + res.status)
    };
  } catch (e) {
    return { provider: 'openhands', configured: true, reachable: false, detail: 'users/me request failed' };
  }
}

async function probeConnections(env, authUser, service) {
  const wanted = String(service || 'all').toLowerCase();
  if (['all', 'github', 'huggingface', 'openhands'].indexOf(wanted) === -1) {
    return { ok: false, status: 400, error: 'unknown service', allowed: ['all', 'github', 'huggingface', 'openhands'] };
  }
  const results = [];
  if (wanted === 'all' || wanted === 'github') results.push(await probeGithubConnection(env, authUser));
  if (wanted === 'all' || wanted === 'huggingface') results.push(await probeHuggingFaceConnection(env));
  if (wanted === 'all' || wanted === 'openhands') results.push(await probeOpenHandsConnection(env));
  return { ok: true, service: wanted, results: results };
}

async function githubApi(env, path, opts) {
  opts = opts || {};
  var headers = {
    'Accept': 'application/vnd.github+json',
    'Authorization': 'Bearer ' + env.GITHUB_DISPATCH_TOKEN,
    'X-GitHub-Api-Version': '2022-11-28',
    'User-Agent': 'voidai-cloud-builder'
  };
  if (opts.body) headers['Content-Type'] = 'application/json';
  var res = await fetchWithTimeout('https://api.github.com' + path, {
    method: opts.method || 'GET',
    headers: headers,
    body: opts.body
  }, 12000);
  var raw = await res.text();
  var data = null;
  try { data = JSON.parse(raw); } catch (e) {}
  return { ok: res.ok, status: res.status, data: data, text: raw };
}

async function dispatchCloudWorkflow(env, target) {
  var workflow = CLOUD_WORKFLOWS[target];
  if (!workflow) return { ok: false, status: 400, error: 'unknown build target' };
  if (target === 'model' && !cloudModelConfigured(env)) {
    return { ok: false, status: 403, error: 'model build is owner-gated',
      hint: 'Set CLOUD_MODEL_BUILD=1 and CLOUD_MODEL_HF_REPO on a private Worker. Model builds need a CUDA runner and a Hub token.' };
  }
  if (!cloudConfigured(env)) {
    return { ok: false, status: 503, error: 'cloud build is not configured',
      hint: 'Set GITHUB_DISPATCH_TOKEN with Actions:write and GITHUB_DISPATCH_REPO.' };
  }
  var repo = cloudRepo(env);
  var inputs = {};
  if (target === 'model') {
    inputs = {
      runner: env.CLOUD_MODEL_RUNNER || 'gpu',
      base: env.CLOUD_MODEL_BASE || 'Qwen/Qwen3-8B',
      data: env.CLOUD_MODEL_DATA || '',
      epochs: env.CLOUD_MODEL_EPOCHS || '1',
      upload_hf: true,
      hf_repo: env.CLOUD_MODEL_HF_REPO
    };
  }
  var result = await githubApi(env, '/repos/' + repo + '/actions/workflows/' + workflow + '/dispatches', {
    method: 'POST',
    body: JSON.stringify({ ref: 'main', inputs: inputs })
  });
  if (!result.ok) {
    return { ok: false, status: result.status || 502, error: briefProviderError(result.text, result.status) };
  }
  return {
    ok: true,
    target: target,
    workflow: workflow,
    repo: repo,
    ref: 'main',
    actions_url: 'https://github.com/' + repo + '/actions/workflows/' + workflow,
    note: target === 'model'
      ? 'The model build runs on the self-hosted CUDA runner, not on this phone. It is owner-gated and may take hours.'
      : 'The build runs on a GitHub-hosted runner, not on this phone.'
  };
}

async function cloudWorkflowStatus(env, target) {
  var workflow = CLOUD_WORKFLOWS[target];
  if (!workflow) return { target: target, error: 'unknown target' };
  if (target === 'model' && !cloudModelConfigured(env)) {
    return { target: target, workflow: workflow, enabled: false,
      owner_only: true, reason: 'set CLOUD_MODEL_BUILD=1 and CLOUD_MODEL_HF_REPO' };
  }
  if (!cloudConfigured(env)) return { target: target, workflow: workflow, enabled: false };
  var repo = cloudRepo(env);
  var result = await githubApi(env, '/repos/' + repo + '/actions/workflows/' + workflow + '/runs?per_page=1');
  if (!result.ok || !result.data || !Array.isArray(result.data.workflow_runs) || !result.data.workflow_runs.length) {
    return { target: target, workflow: workflow, enabled: true, error: 'no run found' };
  }
  var run = result.data.workflow_runs[0];
  return {
    target: target,
    workflow: workflow,
    enabled: true,
    status: run.status,
    conclusion: run.conclusion,
    created_at: run.created_at,
    updated_at: run.updated_at,
    html_url: run.html_url
  };
}

async function authenticateUser(request, env) {
  var header = request.headers.get('Authorization') || '';
  if (!/^Bearer\s+/i.test(header)) return null;
  var token = header.replace(/^Bearer\s+/i, '').trim();
  if (!token || !env.SUPABASE_URL || !env.SUPABASE_ANON_KEY) return null;
  try {
    var res = await fetchWithTimeout(env.SUPABASE_URL + '/auth/v1/user', {
      headers: {
        'apikey': env.SUPABASE_ANON_KEY,
        'Authorization': 'Bearer ' + token
      }
    }, 6000);
    if (!res.ok) return null;
    var user = null;
    try { user = await res.json(); } catch (e) {}
    if (!user || !user.id) return null;
    return { id: safeUserId(user.id), token: token, user: user };
  } catch (e) {
    return null;
  }
}

function isNewSupabaseKey(key) {
  return /^sb_(publishable|secret)_/.test(String(key || ''));
}

// Legacy anon/service_role keys are JWTs: PostgREST reads the role from the
// bearer token while apikey identifies the project. New sb_* keys are opaque,
// so the gateway needs the same key in both headers.
function supabaseHeaders(env, key, base) {
  var headers = Object.assign({}, base || {});
  headers['apikey'] = isNewSupabaseKey(key) ? key : (env.SUPABASE_ANON_KEY || key);
  headers['Authorization'] = 'Bearer ' + key;
  return headers;
}

async function sbFetch(env, path, opts) {
  opts = opts || {};
  if (!env.SUPABASE_URL || !env.SUPABASE_ANON_KEY) {
    throw new Error('Supabase is not configured');
  }
  var url = env.SUPABASE_URL + path;
  var headers = supabaseHeaders(env, env.SUPABASE_TOKEN || env.SUPABASE_ANON_KEY, opts.headers);
  if (opts.body && !headers['Content-Type']) headers['Content-Type'] = 'application/json';
  var fetchOpts = { method: opts.method || 'GET', headers: headers };
  if (opts.body) fetchOpts.body = opts.body;
  return await fetchWithTimeout(url, fetchOpts, 10000);
}

// Legal acceptance evidence is write-only for clients. Prefer the service role
// so RLS can keep the table closed to anon and authenticated roles.
async function sbLegalFetch(env, path, opts) {
  opts = opts || {};
  if (!env.SUPABASE_URL) throw new Error('Supabase is not configured');
  var key = env.SUPABASE_SERVICE_ROLE_KEY || env.SUPABASE_TOKEN || env.SUPABASE_ANON_KEY;
  if (!key) throw new Error('Supabase write key is not configured');
  var headers = supabaseHeaders(env, key, opts.headers);
  if (opts.body && !headers['Content-Type']) headers['Content-Type'] = 'application/json';
  var fetchOpts = { method: opts.method || 'GET', headers: headers };
  if (opts.body) fetchOpts.body = opts.body;
  return await fetchWithTimeout(env.SUPABASE_URL + path, fetchOpts, 10000);
}

// Supabase/PostgREST answers 201/204 with an empty body for writes, so
// res.json() throws "Unexpected end of JSON input". Always parse defensively.
async function readJsonSafe(res, fallback) {
  if (!res) return fallback;
  if (res.status === 204 || res.status === 205) return fallback;
  try {
    var text = await res.text();
    if (!text || !text.trim()) return fallback;
    return JSON.parse(text);
  } catch (e) {
    return fallback;
  }
}

// Consumes the body. Call only on failure paths where readJsonSafe will not
// read the same response afterward. Never logs row content.
async function sbErrInfo(res) {
  var status = res && typeof res.status === 'number' ? res.status : 0;
  var code = null;
  try {
    if (res && !res.ok) {
      var text = await res.text();
      try {
        var parsed = JSON.parse(text);
        code = parsed && parsed.code ? String(parsed.code).slice(0, 16) : null;
      } catch (e) { code = null; }
    }
  } catch (e) { code = null; }
  return { status: status, code: code };
}

// Registry reads must use the anon key, not a signed-in user's token, so the
// public model row is visible even when user-scoped RLS is enabled.
async function sbRegistryFetch(env, path) {
  const headers = {
    apikey: env.SUPABASE_ANON_KEY,
    Authorization: 'Bearer ' + env.SUPABASE_ANON_KEY
  };
  return await fetchWithTimeout(env.SUPABASE_URL + path, { method: 'GET', headers: headers }, 10000);
}

// Supabase is the public model registry. Secrets stay in Worker secrets.
async function loadModelRegistry(env) {
  if (!env || !env.SUPABASE_URL || !env.SUPABASE_ANON_KEY) return [];
  if (Date.now() - MODEL_REGISTRY_CACHE.at < 60000) return MODEL_REGISTRY_CACHE.rows;
  try {
    const res = await sbRegistryFetch(env,
      '/rest/v1/voidai_models?enabled=eq.true&order=priority.asc&limit=20&select=id,name,provider,base_url,model,enabled,priority',
      { method: 'GET' });
    const rows = await readJsonSafe(res, []);
    if (Array.isArray(rows) && rows.length) {
      MODEL_REGISTRY_CACHE = { at: Date.now(), rows: rows };
      return rows;
    }
  } catch (e) {}
  // Older projects do not have voidai_models. Keep the registry in the
  // existing reflections table under a reserved user_id so no DDL is required.
  try {
    const res = await sbRegistryFetch(env,
      '/rest/v1/voidai_reflections?user_id=eq.' + encodeURIComponent(MODEL_REGISTRY_USER) +
      '&kind=like.' + encodeURIComponent(MODEL_REGISTRY_PREFIX + '*') +
      '&order=weight.desc&limit=20&select=kind,content,weight', { method: 'GET' });
    const rows = await readJsonSafe(res, []);
    if (Array.isArray(rows)) {
      const mapped = rows.map(function (row) {
        try {
          const data = JSON.parse(row.content || '{}');
          const id = String(row.kind || '').slice(MODEL_REGISTRY_PREFIX.length);
          if (!id) return null;
          return Object.assign({}, data, {
            id: id,
            name: data.name || id,
            provider: data.provider || 'openai-compatible',
            base_url: data.base_url || '',
            model: data.model || id,
            enabled: data.enabled !== false,
            priority: Number(row.weight) || 100
          });
        } catch (e) { return null; }
      }).filter(Boolean).filter(function (row) { return row.enabled; });
      MODEL_REGISTRY_CACHE = { at: Date.now(), rows: mapped };
      return mapped;
    }
  } catch (e) {}
  return MODEL_REGISTRY_CACHE.rows || [];
}

// PostgREST upserts need a unique constraint on the conflict target. These
// tables are created without one, so update-then-insert instead of
// ?on_conflict=user_id, which fails with 42P10 when the index is absent.
async function upsertByUser(env, table, userId, row) {
  try {
    var uid = userId || 'guest';
    var payload = Object.assign({}, row);
    delete payload.id;
    delete payload.user_id;
    var query = '/rest/v1/' + table + '?user_id=eq.' + encodeURIComponent(uid);
    var patched = await sbFetch(env, query, {
      method: 'PATCH',
      headers: { 'Prefer': 'return=representation' },
      body: JSON.stringify(payload)
    });
    var updated = await readJsonSafe(patched, null);
    if (Array.isArray(updated) && updated.length) return true;
    if (!patched.ok) return false;
    var inserted = await sbFetch(env, '/rest/v1/' + table, {
      method: 'POST',
      headers: { 'Prefer': 'return=minimal' },
      body: JSON.stringify(Object.assign({ user_id: uid }, payload))
    });
    return inserted.ok;
  } catch (e) {
    return false;
  }
}

async function initConsciousnessTables(env) {
  try {
    var sql = [
      'CREATE TABLE IF NOT EXISTS voidai_reflections (id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, user_id text NOT NULL, turn text, mood text, insight text, note text, created_at timestamptz DEFAULT now());',
      'CREATE TABLE IF NOT EXISTS voidai_working_memory (id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, user_id text NOT NULL, key text, value text, created_at timestamptz DEFAULT now());',
      'CREATE TABLE IF NOT EXISTS voidai_self_narrative (id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, user_id text NOT NULL, narrative text, updated_at timestamptz DEFAULT now());',
      'CREATE TABLE IF NOT EXISTS voidai_intent_state (id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, user_id text NOT NULL, primary_intent text, confidence float, turns_in_intent int DEFAULT 1, history jsonb, updated_at timestamptz DEFAULT now());',
      'ALTER TABLE voidai_reflections ADD COLUMN IF NOT EXISTS kind text;',
      'ALTER TABLE voidai_reflections ADD COLUMN IF NOT EXISTS content text;',
      'ALTER TABLE voidai_reflections ADD COLUMN IF NOT EXISTS weight double precision;',
      'CREATE INDEX IF NOT EXISTS voidai_reflections_user_created_idx ON voidai_reflections (user_id, created_at desc);',
      'CREATE INDEX IF NOT EXISTS voidai_reflections_user_kind_idx ON voidai_reflections (user_id, kind);',
      'CREATE TABLE IF NOT EXISTS voidai_models (id text PRIMARY KEY, name text NOT NULL, provider text NOT NULL DEFAULT \'openai-compatible\', base_url text, model text, enabled boolean NOT NULL DEFAULT true, priority integer NOT NULL DEFAULT 100, notes text, updated_at timestamptz DEFAULT now());',
      'CREATE INDEX IF NOT EXISTS voidai_models_enabled_priority_idx ON voidai_models (enabled, priority);',
      "INSERT INTO voidai_models (id, name, provider, base_url, model, enabled, priority, notes) VALUES ('voidai-astra', 'VOIDAI Astra', 'openai-compatible', NULL, 'voidai-astra', true, 10, 'Set base_url to the public vLLM/Ollama endpoint. Keep OWN_MODEL_KEY in Worker secrets.') ON CONFLICT (id) DO NOTHING;"
    ];
    var results = [];
    for (var i = 0; i < sql.length; i++) {
      try {
        var res = await fetch(env.SUPABASE_URL + '/rest/v1/rpc/exec_sql', {
          method: 'POST',
          headers: { 'apikey': env.SUPABASE_ANON_KEY, 'Authorization': 'Bearer ' + env.SUPABASE_ANON_KEY, 'Content-Type': 'application/json' },
          body: JSON.stringify({ sql: sql[i] })
        });
        var text = '';
        try { text = await res.text(); } catch (e) {}
        results.push({ ok: res.ok, status: res.status, error: res.ok ? '' : redactSecrets(text, env).slice(0, 240) });
      } catch (e) {
        results.push({ ok: false, status: 0, error: redactSecrets(e.message || String(e), env).slice(0, 240) });
      }
    }
    return { ok: results.every(function (r) { return r.ok; }), results: results };
  } catch (e) {
    return { ok: false, results: [], error: redactSecrets(e.message || String(e), env).slice(0, 240) };
  }
}

// Full conversation threads are archived in the existing Supabase reflections
// table under the authenticated user's own user_id. The reserved kind prefix
// keeps archive rows out of normal reflection reads without needing a separate
// user_id namespace or an extra RLS exception.
function conversationArchiveScope(userId) {
  return String(userId || 'guest').slice(0, 96);
}

function normalizeArchivedConversation(raw) {
  if (!raw || typeof raw !== 'object') return { error: 'conversation is required' };
  var id = String(raw.id || '').trim();
  if (!/^[a-zA-Z0-9_-]{1,80}$/.test(id)) return { error: 'invalid conversation id' };
  var messages = [];
  var total = 0;
  var source = Array.isArray(raw.messages) ? raw.messages : [];
  for (var i = 0; i < source.length && messages.length < MAX_ARCHIVE_MESSAGES; i++) {
    var m = source[i];
    if (!m || (m.role !== 'user' && m.role !== 'assistant') || typeof m.content !== 'string') continue;
    var content = m.content.slice(0, MAX_ARCHIVE_MESSAGE_CHARS);
    if (!content) continue;
    total += content.length;
    if (total > MAX_ARCHIVE_BYTES) return { error: 'conversation is too large' };
    messages.push({ role: m.role, content: content });
  }
  if (!messages.length) return { error: 'conversation has no messages' };
  var created = Number(raw.created);
  var updated = Number(raw.updated);
  return {
    id: id,
    title: String(raw.title || 'Untitled').slice(0, 160),
    messages: messages,
    created: Number.isFinite(created) ? created : 0,
    updated: Number.isFinite(updated) ? updated : (Number.isFinite(created) ? created : Date.now())
  };
}

async function upsertArchivedConversation(env, userId, conversation) {
  var scope = conversationArchiveScope(userId);
  var kind = CONVERSATION_KIND_PREFIX + conversation.id;
  var value = JSON.stringify(conversation);
  if (value.length > MAX_ARCHIVE_BYTES) return false;
  var query = '/rest/v1/voidai_reflections?user_id=eq.' + encodeURIComponent(scope) +
    '&kind=eq.' + encodeURIComponent(kind);
  var patched = await sbFetch(env, query, {
    method: 'PATCH',
    headers: { 'Prefer': 'return=representation' },
    body: JSON.stringify({ content: value, weight: conversation.updated })
  });
  var rows = await readJsonSafe(patched, null);
  if (Array.isArray(rows) && rows.length) return true;
  if (!patched.ok) return false;
  var inserted = await sbFetch(env, '/rest/v1/voidai_reflections', {
    method: 'POST',
    headers: { 'Prefer': 'return=minimal' },
    body: JSON.stringify({
      user_id: scope,
      kind: kind,
      content: value,
      weight: conversation.updated
    })
  });
  return inserted.ok;
}

async function listArchivedConversations(env, userId, diag) {
  var scope = conversationArchiveScope(userId);
  var res = await sbFetch(env,
    '/rest/v1/voidai_reflections?user_id=eq.' + encodeURIComponent(scope) +
    '&kind=like.' + encodeURIComponent(CONVERSATION_KIND_PREFIX + '*') +
    '&order=weight.desc&limit=' + (MAX_ARCHIVE_CONVERSATIONS * 3) +
    '&select=kind,content,weight', { method: 'GET' });
  if (!res.ok) {
    var info = await sbErrInfo(res);
    if (diag) { diag.failed = true; diag.status = info.status; diag.code = info.code; }
    return [];
  }
  var rows = await readJsonSafe(res, []);
  if (!Array.isArray(rows)) return [];
  var byId = {};
  rows.forEach(function (row) {
    try {
      var parsed = JSON.parse(row.content || '{}');
      var normalized = normalizeArchivedConversation(parsed);
      if (normalized.error) return;
      var old = byId[normalized.id];
      if (!old || normalized.updated >= old.updated) byId[normalized.id] = normalized;
    } catch (e) {}
  });
  return Object.keys(byId).map(function (id) { return byId[id]; }).sort(function (a, b) {
    return (b.updated || 0) - (a.updated || 0);
  }).slice(0, MAX_ARCHIVE_CONVERSATIONS);
}

// Keep the reserved archive namespace bounded. Without this, every deleted or
// replaced conversation would remain in Supabase forever and duplicate rows
// from concurrent saves would accumulate.
async function pruneArchivedConversations(env, userId) {
  try {
    var scope = conversationArchiveScope(userId);
    var res = await sbFetch(env,
      '/rest/v1/voidai_reflections?user_id=eq.' + encodeURIComponent(scope) +
      '&kind=like.' + encodeURIComponent(CONVERSATION_KIND_PREFIX + '*') +
      '&order=weight.desc&limit=500&select=id,kind,weight', { method: 'GET' });
    var rows = await readJsonSafe(res, []);
    if (!Array.isArray(rows) || !rows.length) return;
    var seen = {};
    var kept = 0;
    var cutoff = null;
    var remove = [];
    rows.forEach(function (row) {
      if (!row || row.id == null) return;
      var kind = String(row.kind || '');
      if (!kind) return;
      if (seen[kind]) {
        remove.push(String(row.id));
        return;
      }
      seen[kind] = true;
      if (kept < MAX_ARCHIVE_CONVERSATIONS) {
        kept++;
        cutoff = Number(row.weight) || 0;
      } else {
        remove.push(String(row.id));
      }
    });
    for (var i = 0; i < remove.length; i += 40) {
      var ids = remove.slice(i, i + 40).filter(function (id) {
        return /^[0-9]+$/.test(id);
      });
      if (!ids.length) continue;
      var delRes = await sbFetch(env, '/rest/v1/voidai_reflections?id=in.(' + ids.join(',') + ')', {
        method: 'DELETE',
        headers: { 'Prefer': 'return=minimal' }
      });
      if (!delRes.ok) {
        var delInfo = await sbErrInfo(delRes);
        console.error('conversation_prune_failed', {
          status: delInfo.status, code: delInfo.code, count: ids.length, kind: 'prune_ids'
        });
      }
    }
    if (cutoff != null && cutoff > 0) {
      var cutRes = await sbFetch(env,
        '/rest/v1/voidai_reflections?user_id=eq.' + encodeURIComponent(scope) +
        '&kind=like.' + encodeURIComponent(CONVERSATION_KIND_PREFIX + '*') +
        '&weight=lt.' + cutoff,
        { method: 'DELETE', headers: { 'Prefer': 'return=minimal' } });
      if (!cutRes.ok) {
        var cutInfo = await sbErrInfo(cutRes);
        console.error('conversation_prune_failed', {
          status: cutInfo.status, code: cutInfo.code, count: 0, kind: 'prune_weight'
        });
      }
      // Old archive rows may predate the weight column. They are older than
      // the retained cutoff, so remove them in the same pass.
      var nullRes = await sbFetch(env,
        '/rest/v1/voidai_reflections?user_id=eq.' + encodeURIComponent(scope) +
        '&kind=like.' + encodeURIComponent(CONVERSATION_KIND_PREFIX + '*') +
        '&weight=is.null',
        { method: 'DELETE', headers: { 'Prefer': 'return=minimal' } });
      if (!nullRes.ok) {
        var nullInfo = await sbErrInfo(nullRes);
        console.error('conversation_prune_failed', {
          status: nullInfo.status, code: nullInfo.code, count: 0, kind: 'prune_null_weight'
        });
      }
    }
  } catch (e) {
    console.error('conversation_prune_failed', {
      status: 0, code: null, count: 0, kind: 'prune_exception'
    });
  }
}

async function deleteArchivedConversation(env, userId, conversationId) {
  var scope = conversationArchiveScope(userId);
  var kind = CONVERSATION_KIND_PREFIX + conversationId;
  var res = await sbFetch(env,
    '/rest/v1/voidai_reflections?user_id=eq.' + encodeURIComponent(scope) +
    '&kind=eq.' + encodeURIComponent(kind),
    { method: 'DELETE', headers: { 'Prefer': 'return=minimal' } });
  return res.ok;
}

async function bulkInsertArchivedConversations(env, userId, conversations) {
  var scope = conversationArchiveScope(userId);
  var rows = conversations.map(function (conversation) {
    return {
      user_id: scope,
      kind: CONVERSATION_KIND_PREFIX + conversation.id,
      content: JSON.stringify(conversation),
      weight: conversation.updated
    };
  });
  if (!rows.length) return { ok: true, status: 0, code: null };
  var res = await sbFetch(env, '/rest/v1/voidai_reflections', {
    method: 'POST',
    headers: { 'Prefer': 'return=minimal' },
    body: JSON.stringify(rows)
  });
  if (res.ok) return { ok: true, status: res.status, code: null };
  var info = await sbErrInfo(res);
  return { ok: false, status: info.status, code: info.code };
}

async function deleteArchivedConversations(env, userId, ids) {
  var scope = conversationArchiveScope(userId);
  var kinds = ids.map(function (id) { return CONVERSATION_KIND_PREFIX + id; });
  if (!kinds.length) return true;
  var list = kinds.map(function (kind) { return '"' + kind.replace(/"/g, '') + '"'; }).join(',');
  var res = await sbFetch(env,
    '/rest/v1/voidai_reflections?user_id=eq.' + encodeURIComponent(scope) +
    '&kind=in.(' + list + ')',
    { method: 'DELETE', headers: { 'Prefer': 'return=minimal' } });
  return res.ok;
}

async function loadRecentReflections(env, userId) {
  try {
    var uid = userId || 'guest';
    var res = await sbFetch(env, '/rest/v1/voidai_reflections?user_id=eq.' + encodeURIComponent(uid) + '&order=created_at.desc&limit=100', { method: 'GET' });
    if (!res.ok) {
      var info = await sbErrInfo(res);
      console.error('memory_read_failed', {
        status: info.status, code: info.code, count: 0, kind: 'recent_reflections'
      });
      return [];
    }
    var rows = await readJsonSafe(res, []);
    if (!Array.isArray(rows)) return [];
    return rows.filter(function (row) {
      return !String((row && row.kind) || '').startsWith(CONVERSATION_KIND_PREFIX);
    }).slice(0, 5);
  } catch (e) {
    console.error('memory_read_failed', {
      status: 0, code: null, count: 0, kind: 'recent_reflections'
    });
    return [];
  }
}

async function loadWorkingMemory(env, userId) {
  try {
    var uid = userId || 'guest';
    var res = await sbFetch(env, '/rest/v1/voidai_working_memory?user_id=eq.' + encodeURIComponent(uid) + '&order=created_at.desc&limit=10', { method: 'GET' });
    if (!res.ok) {
      var info = await sbErrInfo(res);
      console.error('memory_read_failed', {
        status: info.status, code: info.code, count: 0, kind: 'working_memory'
      });
      return [];
    }
    var rows = await readJsonSafe(res, []);
    return Array.isArray(rows) ? rows : [];
  } catch (e) {
    console.error('memory_read_failed', {
      status: 0, code: null, count: 0, kind: 'working_memory'
    });
    return [];
  }
}

async function loadSelfNarrative(env, userId) {
  try {
    var uid = userId || 'guest';
    var res = await sbFetch(env, '/rest/v1/voidai_self_narrative?user_id=eq.' + encodeURIComponent(uid) + '&order=updated_at.desc&limit=1', { method: 'GET' });
    if (!res.ok) {
      var info = await sbErrInfo(res);
      console.error('memory_read_failed', {
        status: info.status, code: info.code, count: 0, kind: 'self_narrative'
      });
      return null;
    }
    var rows = await readJsonSafe(res, []);
    if (Array.isArray(rows) && rows.length) return rows[0];
    return null;
  } catch (e) {
    console.error('memory_read_failed', {
      status: 0, code: null, count: 0, kind: 'self_narrative'
    });
    return null;
  }
}

function reflectionFields(row) {
  if (!row) return { mood: '', insight: '' };
  if (row.mood || row.insight || row.note) {
    return { mood: row.mood || '', insight: row.insight || row.note || '' };
  }
  var content = row.content || '';
  if (row.kind === 'mood') return { mood: content, insight: '' };
  try {
    var parsed = JSON.parse(content);
    return {
      mood: parsed.mood || '',
      insight: parsed.insight || parsed.note || parsed.turn || ''
    };
  } catch (e) {
    return { mood: '', insight: content };
  }
}

async function saveReflection(env, userId, turn, mood, insight, note) {
  var uid = userId || 'guest';
  try {
    var res = await sbFetch(env, '/rest/v1/voidai_reflections', {
      method: 'POST',
      headers: { 'Prefer': 'return=minimal' },
      body: JSON.stringify({
        user_id: uid,
        kind: 'reflection',
        content: JSON.stringify({ turn: turn, mood: mood, insight: insight, note: note }),
        weight: 1
      })
    });
    if (res && res.ok) return;
    var info = await sbErrInfo(res);
    console.error('memory_write_failed', {
      status: info.status, code: info.code, count: 1, kind: 'reflection'
    });
  } catch (e) {
    console.error('memory_write_failed', {
      status: 0, code: null, count: 1, kind: 'reflection'
    });
  }
  try {
    var legacy = await sbFetch(env, '/rest/v1/voidai_reflections', {
      method: 'POST',
      headers: { 'Prefer': 'return=minimal' },
      body: JSON.stringify({ user_id: uid, turn: turn, mood: mood, insight: insight, note: note })
    });
    if (!legacy.ok) {
      var legacyInfo = await sbErrInfo(legacy);
      console.error('memory_write_failed', {
        status: legacyInfo.status, code: legacyInfo.code, count: 1, kind: 'reflection_legacy'
      });
    }
  } catch (e) {
    console.error('memory_write_failed', {
      status: 0, code: null, count: 1, kind: 'reflection_legacy'
    });
  }
}

async function saveWorkingMemoryItem(env, userId, key, value) {
  var uid = userId || 'guest';
  var text = (key ? key + ': ' : '') + (value || '');
  try {
    var res = await sbFetch(env, '/rest/v1/voidai_working_memory', {
      method: 'POST',
      headers: { 'Prefer': 'return=minimal' },
      body: JSON.stringify({
        user_id: uid,
        content: text,
        importance: 1,
        last_used: new Date().toISOString()
      })
    });
    if (res && res.ok) return;
    var info = await sbErrInfo(res);
    console.error('memory_write_failed', {
      status: info.status, code: info.code, count: 1, kind: 'working_memory'
    });
  } catch (e) {
    console.error('memory_write_failed', {
      status: 0, code: null, count: 1, kind: 'working_memory'
    });
  }
  try {
    var legacy = await sbFetch(env, '/rest/v1/voidai_working_memory', {
      method: 'POST',
      headers: { 'Prefer': 'return=minimal' },
      body: JSON.stringify({ user_id: uid, key: key, value: value })
    });
    if (!legacy.ok) {
      var legacyInfo = await sbErrInfo(legacy);
      console.error('memory_write_failed', {
        status: legacyInfo.status, code: legacyInfo.code, count: 1, kind: 'working_memory_legacy'
      });
    }
  } catch (e) {
    console.error('memory_write_failed', {
      status: 0, code: null, count: 1, kind: 'working_memory_legacy'
    });
  }
}

async function updateSelfNarrative(userId, newNarrative, env) {
  try {
    const _existing = await sbFetch(env,
      '/rest/v1/voidai_self_narrative?user_id=eq.' +
      encodeURIComponent(userId) + '&order=updated_at.desc&limit=1',
      { method: 'GET' });
    const _rows = await readJsonSafe(_existing, []);
    const _last = Array.isArray(_rows) && _rows[0];
    if (_last && _last.updated_at &&
        Date.now() - new Date(_last.updated_at).getTime() < 300000) {
      return;
    }
  } catch (e) {
    console.error('memory_read_failed', {
      status: 0, code: null, count: 0, kind: 'self_narrative_precheck'
    });
  }
  try {
    var uid = userId || 'guest';
    var updatedAt = new Date().toISOString();
    var saved = await upsertByUser(env, 'voidai_self_narrative', uid, {
      summary: newNarrative,
      updated_at: updatedAt
    });
    if (!saved) {
      var fallbackSaved = await upsertByUser(env, 'voidai_self_narrative', uid, {
        narrative: newNarrative,
        updated_at: updatedAt
      });
      if (!fallbackSaved) {
        console.error('memory_write_failed', {
          status: 0, code: null, count: 1, kind: 'self_narrative'
        });
      }
    }
  } catch (e) {
    console.error('memory_write_failed', {
      status: 0, code: null, count: 1, kind: 'self_narrative'
    });
  }
}

async function loadIntentState(userId, env) {
  try {
    var uid = userId || 'guest';
    var res = await sbFetch(env,
      '/rest/v1/voidai_intent_state?user_id=eq.' + encodeURIComponent(uid) + '&order=updated_at.desc&limit=1',
      { method: 'GET' });
    if (!res.ok) {
      var info = await sbErrInfo(res);
      console.error('memory_read_failed', {
        status: info.status, code: info.code, count: 0, kind: 'intent_state'
      });
      return null;
    }
    var rows = await readJsonSafe(res, []);
    if (Array.isArray(rows) && rows.length) return rows[0];
    return null;
  } catch (e) {
    console.error('memory_read_failed', {
      status: 0, code: null, count: 0, kind: 'intent_state'
    });
    return null;
  }
}

async function updateIntentState(userId, newIntent, env) {
  try {
    var uid = userId || 'guest';
    var existing = await loadIntentState(uid, env);
    // The table column is primary_intent; older rows may carry `primary`.
    var existingPrimary = existing ? (existing.primary_intent || existing.primary) : null;
    var turns, confidence, history;
    if (existing && existingPrimary === newIntent.primary) {
      turns = (existing.turns_in_intent || 0) + 1;
      confidence = Math.min(1, (existing.confidence || 0.5) * 0.9 + newIntent.confidence * 0.1);
      history = Array.isArray(existing.history) ? existing.history.slice() : [];
    } else {
      turns = 1;
      confidence = newIntent.confidence || 0.5;
      history = [];
    }
    history.push({ intent: newIntent.primary, ts: new Date().toISOString() });
    history = history.slice(-10);
    var row = {
      primary_intent: newIntent.primary,
      confidence: confidence,
      turns_in_intent: turns,
      history: history,
      updated_at: new Date().toISOString()
    };
    var saved = await upsertByUser(env, 'voidai_intent_state', uid, row);
    if (!saved) {
      console.error('memory_write_failed', {
        status: 0, code: null, count: 1, kind: 'intent_state'
      });
    }
    if (turns > 5 && newIntent.primary === 'meta') return { meta_fatigue: true };
    return { meta_fatigue: false };
  } catch (e) {
    console.error('memory_write_failed', {
      status: 0, code: null, count: 1, kind: 'intent_state'
    });
    return { meta_fatigue: false };
  }
}

async function runReflectionPass(userText, assistantText, userId, env, mode) {
  var uid = userId || 'guest';
  var parsed = {};

  try {
    var prompt = 'Return only a JSON object, no markdown and no prose. Fields: '
      + 'mood (one word), insight (one sentence), learned (boolean), '
      + 'intent (object with primary and confidence 0-1).\n\n'
      + 'User: ' + (userText || '').slice(0, 500) + '\n\n'
      + 'Assistant: ' + (assistantText || '').slice(0, 500);
    if (!env.GROQ_API_KEY) return;
    var res = await fetchWithTimeout('https://api.groq.com/openai/v1/chat/completions', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'Authorization': 'Bearer ' + env.GROQ_API_KEY },
      body: JSON.stringify({
        model: DEFAULT_MODEL,
        messages: [{ role: 'user', content: prompt }],
        max_tokens: 300,
        temperature: 0.2
      })
    }, 8000);
    var data = await readJsonSafe(res, {});
    var content = data.choices && data.choices[0] && data.choices[0].message
      && data.choices[0].message.content || '{}';
    content = String(content).trim()
      .replace(/^```(?:json)?\s*/i, '')
      .replace(/```\s*$/i, '')
      .trim();
    var first = content.indexOf('{');
    var last = content.lastIndexOf('}');
    if (first >= 0 && last > first) content = content.slice(first, last + 1);
    var candidate = JSON.parse(content);
    if (candidate && typeof candidate === 'object' && !Array.isArray(candidate)) {
      parsed = candidate;
    }
  } catch (e) {
    parsed = {};
  }

  var insight = (parsed.insight != null) ? String(parsed.insight).slice(0, 500) : '';
  var mood = (parsed.mood != null) ? String(parsed.mood).slice(0, 100) : '';
  var note = (parsed.note != null) ? String(parsed.note).slice(0, 300) : '';
  if (!insight && !mood) {
    insight = (assistantText || userText || '').slice(0, 240);
  }

  var intent = (parsed.intent && typeof parsed.intent === 'object' && !Array.isArray(parsed.intent))
    ? parsed.intent
    : {};
  if (!intent.primary) intent.primary = mode || 'unknown';
  var confidence = Number(intent.confidence);
  intent.confidence = Number.isFinite(confidence) ? Math.max(0, Math.min(1, confidence)) : 0.4;

  try {
    var result = await updateIntentState(uid, intent, env);
    if (result && result.meta_fatigue) BRAIN.stimulate('intent', 0.9);
    else BRAIN.stimulate('intent', intent.confidence);
  } catch (e) { /* silent */ }

  if (mood || insight) {
    try {
      await saveReflection(env, uid, (userText || '').slice(0, 200), mood, insight, note);
    } catch (e) { /* silent */ }
  }

  if (parsed.learned === true && insight) {
    try { await saveWorkingMemoryItem(env, uid, 'learned', insight); } catch (e) { /* silent */ }
  }

  if (insight) {
    try {
      var recent = await loadRecentReflections(env, uid);
      var insights = recent.slice(0, 5).map(function (r) {
        return reflectionFields(r).insight;
      }).filter(function (v) { return !!v; });
      if (insights.length) {
        await updateSelfNarrative(uid, 'Recent threads: ' + insights.join(' | '), env);
      }
    } catch (e) { /* silent */ }
  }
}

const VOIDAI_CHUNK_THRESHOLD = 50000;
const VOIDAI_CHUNK_MAX = 380000;

function extractiveChunkSummary(chunk, index, total) {
  var text = chunk.map(function (message) {
    return (message.role === 'assistant' ? 'Assistant: ' : 'User: ') + String(message.content || '');
  }).join('\n');
  return clampText(text, 2000);
}

async function callGroqChunked(env, messages, model, options) {
  var opts = options || {};
  var totalChars = messages.reduce(function (s, m) { return s + (m.content || '').length; }, 0);
  if (totalChars <= VOIDAI_CHUNK_THRESHOLD) {
    return await callGroqAuto(env, messages, model, opts);
  }
  if (totalChars > VOIDAI_CHUNK_MAX) {
    return { ok: false, status: 413, provider: 'groq', model: model, text: JSON.stringify({ error: { message: 'payload exceeds ' + VOIDAI_CHUNK_MAX + ' char limit' } }) };
  }
  var systemMsg = messages.filter(function (m) { return m.role === 'system'; });
  var userMsgs = messages.filter(function (m) { return m.role !== 'system'; });
  var chunkSize = VOIDAI_CHUNK_THRESHOLD;
  var chunks = [];
  var current = [];
  var currentLen = 0;
  for (var i = 0; i < userMsgs.length; i++) {
    var msgLen = (userMsgs[i].content || '').length;
    if (currentLen + msgLen > chunkSize && current.length > 0) {
      chunks.push(current);
      current = [];
      currentLen = 0;
    }
    current.push(userMsgs[i]);
    currentLen += msgLen;
  }
  if (current.length) chunks.push(current);
  var forgetUnresolved = wantsUnresolvedForgotten(userMsgs);
  var chunkResults = await mapWithConcurrency(chunks, CHUNK_CONCURRENCY, async function (chunk, index) {
    var partNote = {
      role: 'system',
      content: 'This is part ' + (index + 1) + ' of ' + chunks.length +
        ' of a long conversation. Summarize only this part, preserving names, facts, dates, and decisions.' +
        (forgetUnresolved
          ? ' The user asked to forget unresolved questions. Omit every unresolved, open, pending, or outstanding question.'
          : ' Preserve unresolved questions only when the user has not asked to forget them.')
    };
    var chunkMessages = systemMsg.concat([partNote]).concat(chunk);
    var chunkOpts = Object.assign({}, opts, {
      maxTokens: Math.min(Number(opts.maxTokens) || 1024, 1024)
    });
    var result = await callGroqAuto(env, chunkMessages, model, chunkOpts);
    if (result && result.ok && extractContent(result)) {
      var text = extractContent(result);
      return { text: forgetUnresolved ? stripUnresolvedQuestions(text) : text, fallback: false };
    }
    return { text: extractiveChunkSummary(chunk, index, chunks.length), fallback: true };
  });
  var allResults = chunkResults.map(function (value, index) {
    var text = value && value.text ? value.text : extractiveChunkSummary(chunks[index], index, chunks.length);
    return forgetUnresolved ? stripUnresolvedQuestions(text) : text;
  });
  var fallbackChunks = chunkResults.filter(function (value) {
    return !value || value.fallback;
  }).length;
  var lastUser = null;
  for (var u = userMsgs.length - 1; u >= 0; u--) {
    if (userMsgs[u].role === 'user') { lastUser = userMsgs[u]; break; }
  }
  var synthesisMessages = systemMsg.concat([
    { role: 'system', content: 'Use the context below to answer the final user question. Answer naturally, as a normal assistant, in one coherent reply. Never mention summaries, parts, chunks, extraction, or fallbacks. Never output part headers or a summary of the conversation.' +
      (forgetUnresolved ? ' The user asked to forget unresolved questions; do not include, repeat, or re-ask them.' : '') },
    { role: 'user', content: 'Context:\n' + clampText(allResults.join('\n\n'), 7000) +
      '\n\nFinal user question:\n' + clampText(lastUser ? lastUser.content : 'Answer the user.', 2500) }
  ]);
  synthesisMessages = compactMessagesForTokens(synthesisMessages, 4500);
  var synthesis = await callGroqAuto(env, synthesisMessages, model, Object.assign({}, opts, {
    maxTokens: Math.min(Number(opts.maxTokens) || 1024, 1024)
  }));
  if (synthesis && synthesis.ok && extractContent(synthesis)) {
    return { ok: true, status: 200, provider: synthesis.provider || 'groq', model: synthesis.model || model, text: JSON.stringify({ choices: [{ message: { role: 'assistant', content: extractContent(synthesis) } }], chunked: true, chunks: allResults.length, fallback_chunks: fallbackChunks }) };
  }
  var shortSynthesis = await callGroqAuto(env, systemMsg.slice(0, 1).concat([
    { role: 'system', content: 'Answer the final user question naturally. Do not mention summaries, parts, chunks, or fallbacks.' },
    { role: 'user', content: 'Context:\n' + clampText(allResults.join('\n\n'), 2500) +
      '\n\nFinal user question:\n' + clampText(lastUser ? lastUser.content : 'Answer the user.', 1200) }
  ]), model, Object.assign({}, opts, { maxTokens: 512 }));
  if (shortSynthesis && shortSynthesis.ok && extractContent(shortSynthesis)) {
    return { ok: true, status: 200, provider: shortSynthesis.provider || 'groq', model: shortSynthesis.model || model, text: JSON.stringify({ choices: [{ message: { role: 'assistant', content: extractContent(shortSynthesis) } }], chunked: true, chunks: allResults.length, fallback_chunks: fallbackChunks }) };
  }
  return { ok: false, status: 502, provider: 'groq', model: model, text: JSON.stringify({ error: { message: 'the model route did not return an answer; context was kept' } }) };
}

async function callGroqWithRetry(env, messages, model, opts) {
  opts = opts || {};
  var requested = model || env.GROQ_MODEL || DEFAULT_MODEL;
  var models = [];
  [requested, env.FAST_MODEL || FAST_MODEL, 'openai/gpt-oss-120b'].forEach(function (name) {
    if (name && models.indexOf(name) === -1) models.push(name);
  });
  var deadline = opts.deadline || (Date.now() + (opts.deadlineMs || PROVIDER_TOTAL_BUDGET_MS));
  var last = null;
  for (var mi = 0; mi < models.length; mi++) {
    var maxAttempts = opts.providerTimeoutMs ? 1 : 2;
    for (var attempt = 0; attempt < maxAttempts; attempt++) {
      if (Date.now() >= deadline) break;
      var result = await callModelGeneric(models[mi], messages, env, Object.assign({}, opts, { deadline: deadline }));
      last = result;
      if (result && result.ok && typeof result.text === 'string' && result.text.trim()) return result;
      var status = result ? result.status : 0;
      if (status === 401 || status === 403) return result;
      if (isTokenLimitError(result) && attempt === 0) {
        var compactResult = await callModelGeneric(models[mi], messages, env, Object.assign({}, opts, {
          deadline: deadline,
          compactRatio: 0.5,
          maxTokens: Math.min(Number(opts.maxTokens) || 2048, 2048)
        }));
        last = compactResult;
        if (compactResult && compactResult.ok && typeof compactResult.text === 'string' && compactResult.text.trim()) return compactResult;
        if (compactResult && (compactResult.status === 401 || compactResult.status === 403)) return compactResult;
        if (!isTokenLimitError(compactResult)) return compactResult;
        break;
      }
      if (status === 400 || status === 413) return result;
      var empty = status === 200 || status === 204 || status === 205 || status === 0;
      if ((empty || RETRYABLE_PROVIDER_STATUS.has(status)) && attempt === 0) {
        await sleep(providerDelay(attempt, result && result.retryAfter));
        continue;
      }
      break;
    }
    if (Date.now() >= deadline) break;
    if (mi < models.length - 1) await sleep(120 + Math.floor(Math.random() * 180));
  }
  if (last && last.ok && !(last.text || '').trim()) {
    return { ok: false, status: 502, provider: 'groq', model: last.model || requested,
      text: JSON.stringify({ error: { message: 'empty groq response' } }) };
  }
  return last || { ok: false, status: 503, provider: 'groq', model: requested,
    text: JSON.stringify({ error: { message: 'groq unavailable after retries' } }) };
}

async function callGroqAuto(env, messages, model, opts) {
  opts = opts || {};
  var deadline = opts.deadline || (Date.now() + (opts.deadlineMs || PROVIDER_TOTAL_BUDGET_MS));
  if (env.OWN_MODEL_PRIMARY === '1' && Date.now() < deadline) {
    try {
      var ownFirst = await callOwnModel(messages, env, Object.assign({}, opts, {
        deadline: Math.min(deadline, Date.now() + 20000)
      }));
      if (ownFirst && ownFirst.ok && extractContent(ownFirst)) return ownFirst;
    } catch (e) {}
  }
  if (Date.now() < LEAN_MODE_UNTIL) {
    var leanFirst = await leanGroqResult(messages, env, Object.assign({}, opts, { deadline: Math.min(deadline, Date.now() + 9000) }));
    if (leanFirst && leanFirst.ok && extractContent(leanFirst)) return leanFirst;
  }
  var result = await callGroqWithRetry(env, messages, model, Object.assign({}, opts, { deadline: deadline }));
  if (isDailyQuotaError(result)) {
    var quotaMatch = String(result.text || '').match(/try again in (\d+)m/i);
    var quotaMinutes = quotaMatch ? Math.min(15, Math.max(2, Number(quotaMatch[1]))) : 10;
    LEAN_MODE_UNTIL = Date.now() + quotaMinutes * 60 * 1000;
  }
  if (result.ok && extractContent(result)) return result;
  var retryAfter = Number((result && result.retryAfter) || 0);
  if (retryAfter > 0 && retryAfter <= 8000 && Date.now() + retryAfter < deadline) {
    await sleep(retryAfter + 250);
    var retryResult = await callGroqWithRetry(env, messages, model, Object.assign({}, opts, {
      deadline: Math.min(deadline, Date.now() + 12000)
    }));
    if (retryResult && retryResult.ok && extractContent(retryResult)) return retryResult;
    result = retryResult || result;
  }
  var fallbackMessages = compactMessagesForTokens(messages, 5000);
  var fallbackOpts = Object.assign({}, opts, {
    deadline: Math.min(deadline, Date.now() + 12000),
    maxTokens: Math.min(Number(opts.maxTokens) || 2048, 2048)
  });
  if (env.OPENROUTER_API_KEY && Date.now() < fallbackOpts.deadline) {
    try {
      var orResult = await callOpenRouterFallback(fallbackMessages, env, fallbackOpts);
      if (orResult && orResult.ok && extractContent(orResult)) return orResult;
    } catch (e) {}
  }
  if (env.GEMINI_API_KEY && Date.now() < deadline) {
    try {
      var gem = await callGemini(fallbackMessages, env, fallbackOpts);
      if (gem && gem.ok && extractContent(gem)) return gem;
    } catch (e) {}
  }
  if (env.OWN_MODEL_URL && Date.now() < fallbackOpts.deadline) {
    try {
      var own = await callOwnModel(fallbackMessages, env, fallbackOpts);
      if (own && own.ok && extractContent(own)) return own;
    } catch (e) {}
  }
  if (Date.now() < fallbackOpts.deadline && (!env || env.POLLINATIONS_FALLBACK !== 'off')) {
    try {
      var poll = await callPollinationsText(fallbackMessages, env, fallbackOpts);
      if (poll && poll.ok && extractContent(poll)) return poll;
    } catch (e) {}
  }
  if (env.AI && Date.now() < deadline) {
    try {
      var wa = await callWorkersText(fallbackMessages, env, fallbackOpts);
      if (wa && wa.ok && extractContent(wa)) return wa;
    } catch (e) {}
  }
  try {
    var lean = await leanGroqResult(messages, env, fallbackOpts);
    if (lean && lean.ok && extractContent(lean)) return lean;
  } catch (e) {}
  return result;
}

async function probeWorkersModels(env) {
  const models = [
    '@cf/meta/llama-3.3-70b-instruct-fp8-fast',
    '@cf/meta/llama-4-scout-17b-16e-instruct',
    '@cf/qwen/qwen2.5-coder-32b-instruct',
    '@cf/mistralai/mistral-small-3.1-24b-instruct'
  ];
  const messages = [{ role: 'user', content: 'Reply with exactly AI_OK' }];
  return await Promise.all(models.map(async function (model) {
    try {
      const result = await Promise.race([
        env.AI.run(model, { messages: messages, max_tokens: 16, temperature: 0 }),
        new Promise(function (_, reject) { setTimeout(function () { reject(new Error('timeout')); }, 8000); })
      ]);
      const text = result && (result.response || result.text || result.result);
      return { model: model, ok: !!(text && String(text).trim()), text: String(text || '').slice(0, 80),
        error: text && String(text).trim() ? '' : 'empty response' };
    } catch (e) {
      return { model: model, ok: false, text: '', error: redactSecrets(String(e && e.message || e), env).slice(0, 300) };
    }
  }));
}

async function probeProviders(env) {
  const messages = [{ role: 'user', content: 'Reply with exactly PROVIDER_OK' }];
  const out = { groq: null, openrouter: null, pollinations: null, workers_ai: null };
  try {
    const r = await callModelGeneric('openai/gpt-oss-20b', messages, env, {
      maxTokens: 16, deadline: Date.now() + 8000, providerTimeoutMs: 7000
    });
    out.groq = { ok: !!(r && r.ok), status: r ? r.status : 0, model: 'openai/gpt-oss-20b',
      error: r && !r.ok ? redactSecrets(briefProviderError(r.text, r.status), env).slice(0, 220) : '' };
  } catch (e) { out.groq = { ok: false, status: 0, error: String(e).slice(0, 220) }; }
  try {
    const r = await callOpenRouter(messages, env, env.OPENROUTER_FALLBACK_MODEL || 'nvidia/nemotron-3.5-lightning:free', {
      maxTokens: 16, deadline: Date.now() + 10000, providerTimeoutMs: 8000
    });
    out.openrouter = { ok: !!(r && r.ok), status: r ? r.status : 0,
      model: (r && r.model) || 'nvidia/nemotron-3.5-lightning:free',
      error: r && !r.ok ? redactSecrets(briefProviderError(r.text, r.status), env).slice(0, 220) : '' };
  } catch (e) { out.openrouter = { ok: false, status: 0, error: String(e).slice(0, 220) }; }
  try {
    const r = await callPollinationsText(messages, env, {
      maxTokens: 16, deadline: Date.now() + 10000, providerTimeoutMs: 9000
    });
    out.pollinations = { ok: !!(r && r.ok), status: r ? r.status : 0,
      model: (r && r.model) || 'openai',
      error: r && !r.ok ? redactSecrets(briefProviderError(r.text, r.status), env).slice(0, 220) : '' };
  } catch (e) { out.pollinations = { ok: false, status: 0, error: String(e).slice(0, 220) }; }
  try {
    const r = await callWorkersText(messages, env, { maxTokens: 16, deadline: Date.now() + 10000 });
    out.workers_ai = { ok: !!(r && r.ok), status: r ? r.status : 0,
      model: (r && r.model) || '@cf/meta/llama-3.1-8b-instruct',
      error: r && !r.ok ? redactSecrets(briefProviderError(r.text, r.status), env).slice(0, 220) : '' };
  } catch (e) { out.workers_ai = { ok: false, status: 0, error: String(e).slice(0, 220) }; }
  const groqModels = [
    'openai/gpt-oss-20b', 'openai/gpt-oss-120b',
    'meta-llama/llama-4-scout-17b-16e-instruct',
    'meta-llama/llama-4-maverick-17b-128e-instruct',
    'moonshotai/kimi-k2-instruct-0905',
    'deepseek-r1-distill-llama-70b',
    'qwen/qwen3-32b'
  ];
  out.groq_models = await Promise.all(groqModels.map(async function (model) {
    try {
      const r = await callModelGeneric(model, messages, env, {
        maxTokens: 16, deadline: Date.now() + 8000, providerTimeoutMs: 7000
      });
      return { model: model, ok: !!(r && r.ok), status: r ? r.status : 0,
        error: r && !r.ok ? redactSecrets(briefProviderError(r.text, r.status), env).slice(0, 260) : '' };
    } catch (e) {
      return { model: model, ok: false, status: 0, error: String(e).slice(0, 260) };
    }
  }));
  out.workers_models = await probeWorkersModels(env);
  return out;
}

async function leanGroqResult(messages, env, opts) {
  opts = opts || {};
  let lastUser = null;
  for (let i = messages.length - 1; i >= 0; i--) {
    if (messages[i] && messages[i].role === 'user') { lastUser = messages[i]; break; }
  }
  if (!lastUser) return null;
  const leanMessages = [
    { role: 'system', content: 'You are VOIDAI. Answer in one short sentence.' },
    { role: 'user', content: clampText(String(lastUser.content || ''), 1200) }
  ];
  const deadline = Math.min(opts.deadline || (Date.now() + 10000), Date.now() + 9000);
  const models = ['openai/gpt-oss-20b', 'openai/gpt-oss-120b'];
  for (let i = 0; i < models.length; i++) {
    if (Date.now() >= deadline) break;
    try {
      const r = await callGroqWithRetry(env, leanMessages, models[i], {
        maxTokens: 32, temperature: opts.temperature != null ? opts.temperature : 0.5,
        deadline: deadline, providerTimeoutMs: 6500
      });
      if (r && r.ok && extractContent(r)) return r;
    } catch (e) {}
  }
  return null;
}

async function callWorkersText(messages, env, opts) {
  opts = opts || {};
  // llama-3.2-3b, qwq-32b and gemma-3-12b-it were retired on the Workers AI
  // catalog; keep this list to models the probe confirms live.
  var models = [
    '@cf/meta/llama-3.3-70b-instruct-fp8-fast',
    '@cf/meta/llama-4-scout-17b-16e-instruct',
    '@cf/qwen/qwen2.5-coder-32b-instruct',
    '@cf/mistralai/mistral-small-3.1-24b-instruct'
  ];
  var errors = [];
  for (var i = 0; i < models.length; i++) {
    try {
      var remaining = opts.deadline ? opts.deadline - Date.now() : 15000;
      if (remaining <= 0) throw new Error('workers-ai deadline exceeded');
      var runPromise = env.AI.run(models[i], {
        messages: messages,
        max_tokens: Math.min(opts.maxTokens || 4096, 4096),
        temperature: opts.temperature != null ? opts.temperature : 0.5
      });
      var result = await Promise.race([
        runPromise,
        new Promise(function (_, reject) {
          setTimeout(function () { reject(new Error('workers-ai timeout')); }, Math.min(15000, remaining));
        })
      ]);
      var text = result && (result.response || result.text || result.result);
      if (text && String(text).trim()) {
        return {
          ok: true,
          status: 200,
          provider: 'workers-ai',
          model: models[i],
          text: JSON.stringify({ choices: [{ message: { role: 'assistant', content: String(text) } }], model: models[i] })
        };
      }
      errors.push(models[i] + ': empty response');
    } catch (e) {
      errors.push(models[i] + ': ' + (e.message || String(e)));
    }
  }
  return { ok: false, status: 502, provider: 'workers-ai',
    text: JSON.stringify({ error: { message: errors.join(' | ') } }) };
}

// ════════════════════════════════════════════════════════════
// UTILITY
// ════════════════════════════════════════════════════════════

function json(obj, status) {
  return new Response(JSON.stringify(obj), {
    status: status || 200,
    headers: {
      'Content-Type': 'application/json',
      'Access-Control-Allow-Origin': '*',
      'Access-Control-Allow-Methods': 'GET, POST, OPTIONS',
      'Access-Control-Allow-Headers': 'Content-Type, Authorization, X-VOID-KEY',
      'X-Content-Type-Options': 'nosniff',
      'Referrer-Policy': 'no-referrer'
    }
  });
}

function sleep(ms) {
  return new Promise(function (resolve) { setTimeout(resolve, Math.max(0, ms)); });
}

function retryAfterMs(response) {
  try {
    const raw = response && response.headers && response.headers.get('Retry-After');
    if (!raw) return 0;
    const seconds = Number(raw);
    if (Number.isFinite(seconds)) return Math.min(5000, Math.max(0, seconds * 1000));
    const at = Date.parse(raw);
    if (Number.isFinite(at)) return Math.min(5000, Math.max(0, at - Date.now()));
  } catch (e) {}
  return 0;
}

function providerDelay(attempt, retryAfter) {
  const base = Math.min(PROVIDER_RETRY_MAX_MS, PROVIDER_RETRY_BASE_MS * Math.pow(2, attempt));
  const jitter = Math.floor(Math.random() * Math.max(1, Math.floor(base * 0.35)));
  return Math.max(base + jitter, retryAfter || 0);
}

async function fetchWithTimeout(url, init, timeoutMs) {
  const controller = new AbortController();
  const timer = setTimeout(function () { controller.abort(); }, Math.max(1000, timeoutMs || PROVIDER_TIMEOUT_MS));
  try {
    return await fetch(url, Object.assign({}, init || {}, { signal: controller.signal }));
  } finally {
    clearTimeout(timer);
  }
}

function safeRemoteUrl(value) {
  try {
    const parsed = new URL(String(value || ''));
    if (parsed.username || parsed.password || parsed.search || parsed.hash) return false;
    const host = (parsed.hostname || '').toLowerCase();
    if (!host) return false;
    if (parsed.protocol === 'https:') return true;
    return parsed.protocol === 'http:' && (host === 'localhost' || host === '127.0.0.1' || host === '::1' || host === '[::1]');
  } catch (e) {
    return false;
  }
}

function keyConfigured(configured) {
  return typeof configured === 'string' && configured.length > 0;
}

function timingSafeEqual(a, b) {
  if (typeof a !== 'string' || typeof b !== 'string') return false;
  const left = new TextEncoder().encode(a);
  const right = new TextEncoder().encode(b);
  if (left.length !== right.length) return false;
  let diff = 0;
  for (let i = 0; i < left.length; i++) diff |= left[i] ^ right[i];
  return diff === 0;
}

// The app key ships inside every APK/IPA, so it must never reach an owner
// route. Owner actions require VOIDAI_ADMIN, which is never built into a client.
function isAdminKey(request, env) {
  const key = request.headers.get('X-VOID-KEY') || '';
  return !!env.VOIDAI_ADMIN && timingSafeEqual(key, env.VOIDAI_ADMIN);
}

// Bring-your-own-key: a caller may supply their own provider key so the usage
// bills to them instead of the operator. Read from the request body, never a
// header, because invocation logs capture request headers.
function envWithUserProviderKey(env, body) {
  const raw = body && (body.provider_key || body.providerKey);
  if (typeof raw !== 'string') return env;
  const key = raw.trim();
  if (key.length < 20 || key.length > 300 || /\s/.test(key)) return env;
  let patch = null;
  if (key.startsWith('gsk_')) patch = { GROQ_API_KEY: key };
  else if (key.startsWith('sk-or-')) patch = { OPENROUTER_API_KEY: key };
  if (!patch) return env;
  // A caller who brings a key must not fall through to the operator's
  // credentials when theirs is rejected. Blanking them makes the request fail
  // with the caller's own provider error instead of spending the owner's quota.
  return Object.assign({}, env, {
    OPENROUTER_API_KEY: '', GEMINI_API_KEY: '', OWN_MODEL_URL: '', OWN_MODEL_KEY: '', AI: undefined
  }, patch);
}

function safeUserId(value) {
  // Memory rows are keyed by a stable client identity. Keep the key portable
  // across Supabase/PostgREST and reject control characters or query syntax.
  var id = String(value == null ? '' : value).trim().toLowerCase();
  if (!id) return 'guest';
  id = id.replace(/[^a-z0-9@._:+-]/g, '').slice(0, 120);
  return id || 'guest';
}

function searchProviders(env) {
  var out = [];
  if (env && env.TAVILY_API_KEY) out.push('tavily');
  if (env && env.SERPER_API_KEY) out.push('serper');
  out.push('tavily_keyless', 'duckduckgo');
  return out;
}

function providerFallbacks(env) {
  var out = [];
  if (env && env.OPENROUTER_API_KEY) out.push('openrouter');
  if (env && env.GEMINI_API_KEY) out.push('gemini');
  if (env && env.AI) out.push('workers-ai');
  if (env && (env.OWN_MODEL_URL || env.OWN_MODEL_REGISTRY === '1')) out.push('voidai-own');
  if (!env || env.POLLINATIONS_FALLBACK !== 'off') out.push('pollinations');
  return out;
}

// ── Deterministic science helpers: physics calculator and medical triage ──

var PHYSICS_DISCLOSURE = 'Deterministic SI calculator. Results assume ideal conditions, consistent units, and the stated formula. This is not a physical simulation, measurement, or professional engineering/safety analysis.';

var PHYSICS_FORMULAS = {
  force: { args: ['mass', 'acceleration'], units: { mass: 'kg', acceleration: 'm/s^2' }, unit: 'N', description: 'F = m * a.', fn: function (v) { return v.mass * v.acceleration; } },
  acceleration: { args: ['initial_velocity', 'final_velocity', 'time'], units: { initial_velocity: 'm/s', final_velocity: 'm/s', time: 's' }, unit: 'm/s^2', description: 'a = (v - u) / t.', fn: function (v) { return (v.final_velocity - v.initial_velocity) / nonzero(v.time, 'time'); } },
  velocity: { args: ['initial_velocity', 'acceleration', 'time'], units: { initial_velocity: 'm/s', acceleration: 'm/s^2', time: 's' }, unit: 'm/s', description: 'v = u + a * t.', fn: function (v) { return v.initial_velocity + v.acceleration * v.time; } },
  displacement: { args: ['initial_velocity', 'time', 'acceleration'], units: { initial_velocity: 'm/s', time: 's', acceleration: 'm/s^2' }, unit: 'm', description: 's = u * t + 0.5 * a * t^2.', fn: function (v) { return v.initial_velocity * v.time + 0.5 * v.acceleration * v.time * v.time; } },
  velocity_squared: { args: ['initial_velocity', 'acceleration', 'displacement'], units: { initial_velocity: 'm/s', acceleration: 'm/s^2', displacement: 'm' }, unit: 'm/s', description: 'v = sqrt(u^2 + 2 * a * s).', fn: function (v) { var q = v.initial_velocity * v.initial_velocity + 2 * v.acceleration * v.displacement; if (q < 0) throw new Error('u^2 + 2*a*s is negative'); return Math.sqrt(q); } },
  weight: { args: ['mass'], units: { mass: 'kg' }, unit: 'N', description: 'W = m * g with g = 9.80665 m/s^2.', fn: function (v) { return v.mass * 9.80665; } },
  weight_custom_g: { args: ['mass', 'gravity'], units: { mass: 'kg', gravity: 'm/s^2' }, unit: 'N', description: 'W = m * g.', fn: function (v) { return v.mass * v.gravity; } },
  momentum: { args: ['mass', 'velocity'], units: { mass: 'kg', velocity: 'm/s' }, unit: 'kg*m/s', description: 'p = m * v.', fn: function (v) { return v.mass * v.velocity; } },
  impulse: { args: ['force', 'time'], units: { force: 'N', time: 's' }, unit: 'N*s', description: 'J = F * t.', fn: function (v) { return v.force * v.time; } },
  kinetic_energy: { args: ['mass', 'velocity'], units: { mass: 'kg', velocity: 'm/s' }, unit: 'J', description: 'KE = 0.5 * m * v^2.', fn: function (v) { return 0.5 * v.mass * v.velocity * v.velocity; } },
  potential_energy: { args: ['mass', 'height'], units: { mass: 'kg', height: 'm' }, unit: 'J', description: 'PE = m * g * h with g = 9.80665 m/s^2.', fn: function (v) { return v.mass * 9.80665 * v.height; } },
  potential_energy_custom_g: { args: ['mass', 'gravity', 'height'], units: { mass: 'kg', gravity: 'm/s^2', height: 'm' }, unit: 'J', description: 'PE = m * g * h.', fn: function (v) { return v.mass * v.gravity * v.height; } },
  work: { args: ['force', 'distance', 'theta'], defaults: { theta: 0 }, units: { force: 'N', distance: 'm', theta: 'rad' }, unit: 'J', description: 'W = F * d * cos(theta).', fn: function (v) { return v.force * v.distance * Math.cos(v.theta); } },
  power: { args: ['work', 'time'], units: { work: 'J', time: 's' }, unit: 'W', description: 'P = W / t.', fn: function (v) { return v.work / nonzero(v.time, 'time'); } },
  density: { args: ['mass', 'volume'], units: { mass: 'kg', volume: 'm^3' }, unit: 'kg/m^3', description: 'rho = m / V.', fn: function (v) { return v.mass / nonzero(v.volume, 'volume'); } },
  pressure: { args: ['force', 'area'], units: { force: 'N', area: 'm^2' }, unit: 'Pa', description: 'P = F / A.', fn: function (v) { return v.force / nonzero(v.area, 'area'); } },
  circular_velocity: { args: ['radius', 'period'], units: { radius: 'm', period: 's' }, unit: 'm/s', description: 'v = 2 * pi * r / T.', fn: function (v) { return 2 * Math.PI * v.radius / nonzero(v.period, 'period'); } },
  centripetal_acceleration: { args: ['velocity', 'radius'], units: { velocity: 'm/s', radius: 'm' }, unit: 'm/s^2', description: 'a = v^2 / r.', fn: function (v) { return v.velocity * v.velocity / nonzero(v.radius, 'radius'); } },
  gravitational_force: { args: ['mass1', 'mass2', 'distance'], units: { mass1: 'kg', mass2: 'kg', distance: 'm' }, unit: 'N', description: 'F = G * m1 * m2 / r^2.', fn: function (v) { var r = nonzero(v.distance, 'distance'); return 6.67430e-11 * v.mass1 * v.mass2 / (r * r); } },
  ohm_voltage: { args: ['current', 'resistance'], units: { current: 'A', resistance: 'ohm' }, unit: 'V', description: 'V = I * R.', fn: function (v) { return v.current * v.resistance; } },
  ohm_current: { args: ['voltage', 'resistance'], units: { voltage: 'V', resistance: 'ohm' }, unit: 'A', description: 'I = V / R.', fn: function (v) { return v.voltage / nonzero(v.resistance, 'resistance'); } },
  ohm_resistance: { args: ['voltage', 'current'], units: { voltage: 'V', current: 'A' }, unit: 'ohm', description: 'R = V / I.', fn: function (v) { return v.voltage / nonzero(v.current, 'current'); } },
  electrical_power: { args: ['voltage', 'current'], units: { voltage: 'V', current: 'A' }, unit: 'W', description: 'P = V * I.', fn: function (v) { return v.voltage * v.current; } },
  wave_speed: { args: ['frequency', 'wavelength'], units: { frequency: 'Hz', wavelength: 'm' }, unit: 'm/s', description: 'v = f * lambda.', fn: function (v) { return v.frequency * v.wavelength; } },
  wave_frequency: { args: ['speed', 'wavelength'], units: { speed: 'm/s', wavelength: 'm' }, unit: 'Hz', description: 'f = v / lambda.', fn: function (v) { return v.speed / nonzero(v.wavelength, 'wavelength'); } },
  period: { args: ['frequency'], units: { frequency: 'Hz' }, unit: 's', description: 'T = 1 / f.', fn: function (v) { return 1 / nonzero(v.frequency, 'frequency'); } },
  ideal_gas_pressure: { args: ['moles', 'temperature', 'volume'], units: { moles: 'mol', temperature: 'K', volume: 'm^3' }, unit: 'Pa', description: 'P = n * R * T / V.', fn: function (v) { return v.moles * 8.314462618 * v.temperature / nonzero(v.volume, 'volume'); } },
  heat_energy: { args: ['mass', 'specific_heat', 'delta_temperature'], units: { mass: 'kg', specific_heat: 'J/(kg*K)', delta_temperature: 'K' }, unit: 'J', description: 'Q = m * c * deltaT.', fn: function (v) { return v.mass * v.specific_heat * v.delta_temperature; } },
  photon_energy: { args: ['frequency'], units: { frequency: 'Hz' }, unit: 'J', description: 'E = h * f.', fn: function (v) { return 6.62607015e-34 * v.frequency; } },
  mass_energy: { args: ['mass'], units: { mass: 'kg' }, unit: 'J', description: 'E = m * c^2.', fn: function (v) { return v.mass * 299792458 * 299792458; } }
};

var PHYSICS_ALIASES = { newton: 'force', f_ma: 'force', weight_force: 'weight', ke: 'kinetic_energy', pe: 'potential_energy', work_done: 'work', voltage: 'ohm_voltage' };

function nonzero(value, name) {
  if (value === 0) throw new Error(name + ' must be non-zero');
  return value;
}

function physicsLookup(name) {
  var key = String(name || '').trim().toLowerCase().replace(/-/g, '_').replace(/ /g, '_');
  if (PHYSICS_ALIASES[key]) key = PHYSICS_ALIASES[key];
  return PHYSICS_FORMULAS[key] ? { key: key, entry: PHYSICS_FORMULAS[key] } : null;
}

function solvePhysics(name, values) {
  var found = physicsLookup(name);
  if (!found) return { ok: false, error: 'unknown formula: ' + name, code: 'unknown_formula' };
  var entry = found.entry;
  var converted = {};
  var missing = [];
  for (var i = 0; i < entry.args.length; i++) {
    var arg = entry.args[i];
    var raw = values && Object.prototype.hasOwnProperty.call(values, arg) ? values[arg] : (entry.defaults && entry.defaults[arg]);
    if (raw === undefined) { missing.push(arg); continue; }
    if (typeof raw !== 'number' || !isFinite(raw)) {
      return { ok: false, error: arg + ' must be a finite number', code: 'invalid_argument' };
    }
    converted[arg] = raw;
  }
  if (missing.length) return { ok: false, error: 'missing arguments: ' + missing.join(', '), code: 'missing_arguments' };
  var result;
  try { result = entry.fn(converted); }
  catch (e) { return { ok: false, error: e.message || 'calculation failed', code: 'calculation_error' }; }
  if (typeof result !== 'number' || !isFinite(result)) return { ok: false, error: 'result is not finite', code: 'invalid_result' };
  return { ok: true, formula: found.key, result: result, unit: entry.unit, inputs: converted, input_units: entry.units, description: entry.description, disclosure: PHYSICS_DISCLOSURE };
}

var MEDICAL_DISCLOSURE = 'Not medical advice or diagnosis. This is a safety-first information helper, not a clinically validated triage system. If you think this is an emergency, call your local emergency number now. Always consult a qualified clinician for diagnosis and treatment.';
var MEDICAL_METHOD = 'keyword safety net; not clinically validated';
var MEDICAL_NUMBERS = { US: '911', CA: '911', UK: '999', EU: '112', AU: '000', NZ: '111', IN: '112', JP: '119', BR: '192', ZA: '10177', DEFAULT: 'your local emergency number' };
var MEDICAL_RED_FLAGS = [
  ['chest pain', 'chest pain or pressure'], ['chest pressure', 'chest pain or pressure'], ['crushing chest', 'chest pain or pressure'],
  ['shortness of breath', 'difficulty breathing'], ['difficulty breathing', 'difficulty breathing'], ["can't breathe", 'difficulty breathing'], ['cannot breathe', 'difficulty breathing'],
  ['face droop', 'stroke signs'], ['arm weakness', 'stroke signs'], ['slurred speech', 'stroke signs'], ['sudden confusion', 'stroke signs'],
  ['worst headache', 'sudden severe headache'], ['severe bleeding', 'severe bleeding'], ['bleeding heavily', 'severe bleeding'],
  ['unconscious', 'loss of consciousness'], ['passed out', 'loss of consciousness'], ['seizure', 'seizure'],
  ['throat swelling', 'anaphylaxis'], ['anaphylaxis', 'anaphylaxis'], ['suicidal', 'self-harm or suicide risk'], ['kill myself', 'self-harm or suicide risk'],
  ['overdose', 'overdose'], ['sudden vision loss', 'sudden vision loss'], ['coughing blood', 'coughing blood'], ['vomiting blood', 'vomiting blood']
];
var MEDICAL_URGENT_FLAGS = [
  ['high fever', 'high fever'], ['fever', 'fever'], ['persistent vomiting', 'persistent vomiting'], ['vomiting', 'vomiting'],
  ['dehydration', 'dehydration'], ['blood in stool', 'blood in stool'], ['blood in urine', 'blood in urine'], ['severe pain', 'severe pain'],
  ['worsening', 'worsening symptoms'], ['pregnant', 'pregnancy-related symptoms'], ['pregnancy', 'pregnancy-related symptoms'], ['confusion', 'confusion']
];
var MEDICAL_DIAGNOSIS_REQUESTS = ['diagnose me', 'what disease do i have', 'what do i have', 'prescribe', 'what dose', 'how much should i take', 'is it cancer'];

function medicalMatches(text, table) {
  var found = [];
  for (var i = 0; i < table.length; i++) {
    if (text.indexOf(table[i][0]) >= 0 && found.indexOf(table[i][1]) < 0) found.push(table[i][1]);
  }
  return found;
}

function triageMedical(body) {
  body = body || {};
  var text = Array.isArray(body.symptoms) ? body.symptoms.join(' ') : String(body.symptoms || '');
  var lower = text.toLowerCase();
  var red = medicalMatches(lower, MEDICAL_RED_FLAGS);
  var urgent = medicalMatches(lower, MEDICAL_URGENT_FLAGS);
  var age = body.age != null ? Number(body.age) : null;
  var temp = body.temperature_c != null ? Number(body.temperature_c) : null;
  if (age != null && age < 0.25 && (lower.indexOf('fever') >= 0 || (temp != null && temp >= 38))) red.push('fever in an infant under 3 months');
  if (temp != null) {
    if (temp >= 40) red.push('very high fever (>= 40 C)');
    else if (temp >= 39.5) urgent.push('high fever (>= 39.5 C)');
  }
  var region = String(body.region || 'US').toUpperCase();
  var number = MEDICAL_NUMBERS[region] || MEDICAL_NUMBERS.DEFAULT;
  var urgency = red.length ? 'emergency' : (urgent.length ? 'urgent' : 'routine');
  var action = urgency === 'emergency'
    ? 'Call ' + number + ' now. Do not drive yourself if you are severely unwell.'
    : (urgency === 'urgent'
      ? 'Contact a clinician or urgent care today. If symptoms worsen, call ' + number + '.'
      : 'Monitor your symptoms and contact a clinician if they persist, worsen, or you are worried.');
  var refused = MEDICAL_DIAGNOSIS_REQUESTS.some(function (phrase) { return lower.indexOf(phrase) >= 0; });
  return {
    ok: true,
    urgency: urgency,
    seek_care: urgency !== 'routine',
    action: action,
    red_flags: red,
    urgent_flags: urgent,
    emergency_number: number,
    region: region,
    not_diagnosis: true,
    diagnosis_refused: refused,
    diagnosis_note: refused ? 'I cannot diagnose or prescribe. A clinician must examine you and review your history.' : '',
    method: MEDICAL_METHOD,
    disclosure: MEDICAL_DISCLOSURE
  };
}

function redactSecrets(value, env) {
  if (value == null) return value;
  let out = String(value);
  const names = ['GEMINI_API_KEY', 'GROQ_API_KEY', 'OPENROUTER_API_KEY', 'TAVILY_API_KEY',
    'PROTEIN_DESIGN_KEY', 'SUPABASE_ANON_KEY', 'SUPABASE_SERVICE_ROLE_KEY',
    'SUPABASE_TOKEN', 'CF_SOURCE_TOKEN', 'CF_ACCOUNT_ID', 'GITHUB_TOKEN',
    'CLOUDFLARE_API_TOKEN', 'CLOUDFLARE_ACCOUNT_ID', 'HF_TOKEN',
    'REPLICATE_API_TOKEN', 'DEEPSEEK_API_KEY', 'MISTRAL_API_KEY', 'ANTHROPIC_API_KEY', 'OWN_MODEL_KEY',
    'OPENHANDS_CLOUD_API_KEY', 'OPENHANDS_API_KEY', 'VOIDAI'];
  if (env) {
    for (const name of names) {
      const secret = env[name];
      if (typeof secret === 'string' && secret.length >= 8) {
        out = out.split(secret).join('[redacted]');
      }
    }
  }
  return out
    .replace(/([?&](?:key|api_key|apikey|token|access_token)=)[^&\s"']+/gi, '$1[redacted]')
    .replace(/(Bearer\s+)[A-Za-z0-9._~+\/-]{8,}/gi, '$1[redacted]')
    .replace(/\b(?:sk-or-v1|gsk|glpat|hf|r8|sk|xai|pplx|sbp|cf|dop_v1)[_-][A-Za-z0-9_-]{12,}\b/g, '[redacted-key]')
    .replace(/\b(?:gh[pousr]|github_pat)_[A-Za-z0-9_]{20,}\b/g, '[redacted-token]')
    .replace(/\b(?:AKIA|ASIA)[0-9A-Z]{16}\b/g, '[redacted-key]')
    .replace(/\bAIza[0-9A-Za-z_-]{30,}\b/g, '[redacted-key]')
    .replace(/((?:api[_-]?key|token|secret)\s*["']?\s*[:=]\s*["']?)[A-Za-z0-9._~+\/-]{8,}/gi, '$1[redacted]');
}

function extractContent(r) {
  try {
    const d = JSON.parse(r.text);
    if (d && typeof d.output_text === 'string' && d.output_text) return d.output_text;
    const choice = d && d.choices && d.choices[0];
    if (!choice) return '';
    if (typeof choice.text === 'string' && choice.text) return choice.text;
    const msg = choice.message;
    if (!msg) return '';
    if (typeof msg.content === 'string') return msg.content;
    if (Array.isArray(msg.content)) {
      return msg.content.map(function (part) {
        return (part && (part.text || part.content)) || '';
      }).join('').trim();
    }
    return '';
  } catch (e) { return ''; }
}

function extractToolCalls(r) {
  try {
    const d = JSON.parse(r.text);
    const choice = d && d.choices && d.choices[0];
    const msg = choice && choice.message;
    return (msg && Array.isArray(msg.tool_calls)) ? msg.tool_calls : [];
  } catch (e) { return []; }
}

function appendNote(r, note) {
  try {
    const parsed = JSON.parse(r.text);
    if (parsed.choices && parsed.choices[0] && parsed.choices[0].message) {
      parsed.choices[0].message.content = (parsed.choices[0].message.content || '') + note;
      return Object.assign({}, r, { ok: true, status: 200, text: JSON.stringify(parsed) });
    }
  } catch (e) {}
  return r;
}

function repliesAgree(a, b) {
  if (!a || !b) return false;
  const norm = function (s) {
    return s.toLowerCase().replace(/[^a-z0-9 ]/g, '').replace(/\s+/g, ' ').trim();
  };
  const na = norm(a), nb = norm(b);
  if (!na || !nb) return false;
  const shorter = na.length < nb.length ? na : nb;
  const longer = na.length < nb.length ? nb : na;
  if (shorter.length < 20) return false;
  const words = shorter.split(' ').filter(function (w) { return w.length > 3; });
  if (!words.length) return false;
  let hits = 0;
  for (const w of words) { if (longer.indexOf(w) !== -1) hits++; }
  return (hits / words.length) > 0.7;
}

// Long pastes are trimmed from the middle instead of being dropped whole,
// which used to leave the request with zero messages and a 400.
function clampText(text, max) {
  var s = (text == null) ? '' : String(text);
  if (s.length <= max) return s;
  var head = Math.floor(max * 0.6);
  var tail = Math.floor(max * 0.35);
  var cut = s.length - head - tail;
  var marker = '\n\n…[' + cut + ' chars trimmed]…\n\n';
  var over = (head + tail + marker.length) - max;
  if (over > 0) head = Math.max(0, head - over);
  return s.slice(0, head) + marker + s.slice(s.length - tail);
}

function userIntentText(text) {
  var raw = String(text == null ? '' : text);
  var marker = raw.lastIndexOf('[USER]');
  if (marker >= 0) return raw.slice(marker + 6).trim();
  return raw.trim();
}

function wantsUnresolvedForgotten(messages) {
  var text = (messages || []).filter(function (m) {
    return m && m.role === 'user';
  }).slice(-200).map(function (m) {
    return userIntentText(m.content);
  }).join('\n');
  if (!text) return false;
  var forget = /(?:forget|drop|ignore|clear|resolve|close|stop|no more|don'?t|do not|never)\b/i.test(text);
  var target = /(?:unresolved|open|pending|outstanding)\s+questions?|questions?\s+(?:are\s+)?unresolved/i.test(text);
  return (forget && target) ||
    /resolve all questions|forget (?:all )?questions|no (?:more )?questions|stop asking (?:me )?(?:any )?questions|don'?t ask (?:me )?(?:any )?questions/i.test(text);
}

function stripUnresolvedQuestions(text) {
  var lines = String(text == null ? '' : text).split('\n');
  var out = [];
  var skip = false;
  for (var i = 0; i < lines.length; i++) {
    var line = lines[i];
    if (/^\s*(?:[-*]\s*)?(?:\*\*)?(?:unresolved|open|pending|outstanding)\s+questions?\b/i.test(line)) {
      skip = true;
      continue;
    }
    if (skip) {
      if (!line.trim()) skip = false;
      continue;
    }
    out.push(line.replace(/\b(?:unresolved|open|pending|outstanding)\s+questions?\s*:?[^\n]*/gi, ''));
  }
  return out.join('\n').replace(/[ \t]+\n/g, '\n').replace(/\n{3,}/g, '\n\n').trim();
}

function compressHistory(messages, budget) {
  var forgetUnresolved = wantsUnresolvedForgotten(messages);
  var total = (messages || []).reduce(function (sum, message) {
    return sum + String((message && message.content) || '').length;
  }, 0);
  if (total <= budget) return messages;

  var recent = [];
  var recentChars = 0;
  var recentBudget = Math.floor(budget * 0.75);
  for (var i = messages.length - 1; i >= 0; i--) {
    var content = String(messages[i].content || '');
    if (!recent.length && content.length > recentBudget) content = clampText(content, recentBudget);
    var length = content.length;
    if (recent.length && recentChars + length > recentBudget) break;
    recent.unshift({ role: messages[i].role, content: content });
    recentChars += length;
  }

  var older = messages.slice(0, messages.length - recent.length);
  var notes = older.map(function (message) {
    var text = String(message.content || '').replace(/\s+/g, ' ').trim();
    if (text.length > 420) text = text.slice(0, 220) + ' … ' + text.slice(-180);
    return (message.role === 'assistant' ? 'Assistant' : 'User') + ': ' + text;
  }).join('\n');
  var summaryBudget = Math.max(1000, Math.min(12000, Math.floor(budget * 0.25)));
  if (notes.length > summaryBudget) notes = notes.slice(0, summaryBudget) + '\n...[older context trimmed]';
  if (forgetUnresolved) {
    notes = stripUnresolvedQuestions(notes);
    if (notes) notes += '\n\nThe user asked to forget unresolved questions. Treat them as closed and do not raise them again.';
    recent = recent.map(function (message) {
      if (message.role !== 'assistant') return message;
      return { role: 'assistant', content: stripUnresolvedQuestions(message.content) };
    }).filter(function (message) { return message.content.length > 0; });
  }

  var out = [];
  if (notes) {
    out.push({
      role: 'user',
      content: 'EARLIER CONVERSATION SUMMARY (auto-compacted, oldest first):\n' + notes +
        '\n\nContinue from the recent messages below.'
    });
  }
  return out.concat(recent);
}

function estimateTokens(text) {
  return Math.ceil(String(text || '').length / 3.5);
}

function estimateMessagesTokens(messages) {
  return (messages || []).reduce(function (total, message) {
    return total + estimateTokens(message && message.content);
  }, 0);
}

function compactMessagesForTokens(messages, maxInputTokens) {
  var budget = Math.max(256, Math.floor(maxInputTokens || 256));
  var system = [];
  var rest = [];
  (messages || []).forEach(function (message) {
    if (!message || message.content == null) return;
    var item = { role: message.role, content: String(message.content) };
    if (message.role === 'system') system.push(item);
    else rest.push(item);
  });

  var systemBudget = Math.max(128, Math.floor(budget * 0.45));
  var systemUsed = 0;
  var keptSystem = [];
  system.forEach(function (message) {
    var maxChars = Math.max(0, Math.floor((systemBudget - systemUsed) * 3.5));
    if (!message.content || maxChars <= 0) return;
    var content = message.content;
    if (content.length > maxChars) content = content.slice(0, maxChars) + '\n...[trimmed]';
    keptSystem.push({ role: 'system', content: content });
    systemUsed += estimateTokens(content);
  });

  var remaining = Math.max(128, budget - systemUsed);
  var kept = [];
  for (var i = rest.length - 1; i >= 0; i--) {
    var content = rest[i].content;
    if (!content) continue;
    var tokens = estimateTokens(content);
    if (kept.length && tokens > remaining) break;
    if (tokens > remaining) {
      content = content.slice(-Math.max(64, Math.floor(remaining * 3.5)));
      tokens = estimateTokens(content);
    }
    kept.unshift({ role: rest[i].role, content: content });
    remaining -= tokens;
    if (remaining <= 0) break;
  }
  return keptSystem.concat(kept);
}

function prepareGroqRequest(model, messages, opts) {
  opts = opts || {};
  var limit = GROQ_TPM_LIMITS[model] || GROQ_DEFAULT_TPM;
  var requested = Number(opts.maxTokens) > 0 ? Number(opts.maxTokens) : DEFAULT_MAX_TOKENS;
  var ratio = Number(opts.compactRatio) > 0 ? Math.min(1, Number(opts.compactRatio)) : 1;
  var inputBudget = Math.max(512, Math.floor((limit - GROQ_OUTPUT_RESERVE_TOKENS) * ratio));
  var compacted = compactMessagesForTokens(messages, inputBudget);
  var inputTokens = estimateMessagesTokens(compacted);
  var maxOut = Math.min(requested, limit - inputTokens - GROQ_SAFETY_TOKENS);
  if (maxOut < 256) {
    compacted = compactMessagesForTokens(messages, Math.max(512, Math.floor(inputBudget * 0.6)));
    inputTokens = estimateMessagesTokens(compacted);
    maxOut = Math.min(requested, limit - inputTokens - GROQ_SAFETY_TOKENS);
  }
  return {
    messages: compacted,
    maxTokens: Math.max(256, Math.min(Math.floor(maxOut), MAX_MAX_TOKENS)),
    inputTokens: inputTokens,
    limit: limit
  };
}

function isTokenLimitError(result) {
  if (!result || result.ok !== false) return false;
  var text = result.text ? String(result.text) : '';
  return /request too large|tokens per minute|\bTPM\b|context length|maximum context|too many tokens|reduce your message|token limit/i.test(text);
}

async function mapWithConcurrency(items, limit, worker) {
  var results = new Array(items.length);
  var cursor = 0;
  var runners = [];
  var width = Math.max(1, Math.min(limit || 1, items.length || 1));
  for (var r = 0; r < width; r++) {
    runners.push((async function () {
      while (true) {
        var index = cursor++;
        if (index >= items.length) return;
        try {
          results[index] = await worker(items[index], index);
        } catch (e) {
          results[index] = null;
        }
      }
    })());
  }
  await Promise.all(runners);
  return results;
}

// ════════════════════════════════════════════════════════════
// PROTEIN / BIO — additive Phase 1
// ════════════════════════════════════════════════════════════

function proteinSafetyError(body) {
  var b = body || {};
  var text = [b.target, b.name, b.description, b.goal]
    .filter(function (v) { return v != null && String(v).trim(); })
    .join(' ');
  if (!text || text.trim().length < 3) {
    return 'A benign target or description is required.';
  }
  if (PROTEIN_BLOCK_RE.test(text)) {
    return 'Blocked by the biosecurity policy: no pathogen, toxin, virulence, or weaponization work.';
  }
  if (b.benign !== true) {
    return 'Set benign=true to attest this is a benign, non-pathogenic protein engineering request.';
  }
  return '';
}

function cleanProteinSequence(value) {
  var raw = String(value || '').toUpperCase().replace(/\s+/g, '');
  if (!raw) return { error: 'sequence is required' };
  if (!/^[ACDEFGHIKLMNPQRSTVWY]+$/.test(raw)) {
    return { error: 'sequence must contain only the 20 standard amino-acid letters' };
  }
  if (raw.length < 10) return { error: 'sequence must be at least 10 residues' };
  if (raw.length > PROTEIN_MAX_SEQUENCE) {
    return { error: 'sequence exceeds the ' + PROTEIN_MAX_SEQUENCE + ' residue Phase 1 limit' };
  }
  return { sequence: raw };
}

function parseProteinDesignJson(text) {
  var raw = String(text || '').trim();
  if (!raw) return null;
  raw = raw.replace(/^```(?:json)?\s*/i, '').replace(/```\s*$/i, '').trim();
  var start = raw.indexOf('{');
  var end = raw.lastIndexOf('}');
  if (start < 0 || end <= start) return null;
  try { return JSON.parse(raw.slice(start, end + 1)); } catch (e) { return null; }
}

function normalizeProteinDesignPayload(obj) {
  if (!obj || typeof obj !== 'object') return null;
  var rawCandidates = Array.isArray(obj.candidates) ? obj.candidates : (Array.isArray(obj.designs) ? obj.designs : []);
  var candidates = [];
  for (var i = 0; i < rawCandidates.length && candidates.length < 3; i++) {
    var c = rawCandidates[i] || {};
    var seq = String(c.sequence || '').toUpperCase().replace(/[^ACDEFGHIKLMNPQRSTVWY]/g, '');
    if (seq.length < 20 || seq.length > 400) continue;
    var topology = [];
    if (Array.isArray(c.topology)) {
      c.topology.forEach(function (t) {
        var type = String((t && t.type) || '').toLowerCase();
        var residues = Math.max(0, Math.floor(Number(t && t.residues) || 0));
        if (/^(helix|sheet|coil)$/.test(type) && residues > 0) topology.push({ type: type, residues: residues });
      });
    }
    var confidence = Number(c.confidence);
    candidates.push({
      name: String(c.name || ('Candidate ' + (candidates.length + 1))).slice(0, 60),
      sequence: seq,
      topology: topology,
      confidence: Number.isFinite(confidence) ? Math.max(0, Math.min(1, confidence)) : null,
      rationale: String(c.rationale || '').slice(0, 600),
      key_residues: String(c.key_residues || '').slice(0, 240),
      risks: String(c.risks || '').slice(0, 400)
    });
  }
  if (!candidates.length) return null;
  return {
    target: String(obj.target || '').slice(0, 160),
    summary: String(obj.summary || '').slice(0, 900),
    candidates: candidates,
    limitations: String(obj.limitations || '').slice(0, 600)
  };
}

function proteinDesignPrompt(target, seed) {
  var schema = '{"target":"...","summary":"...","candidates":[{"name":"...","sequence":"STANDARD_AMINO_ACIDS_ONLY","topology":[{"type":"helix","residues":12}],"confidence":0.0,"rationale":"...","key_residues":"...","risks":"..."}],"limitations":"..."}';
  return [
    'You are VOIDAI PROTEIN STUDIO. Design benign, non-pathogenic protein candidates using reasoning about sequence and structure only.',
    'Do NOT call ESMFold, AlphaFold, docking, or any specialized biology model. Do not claim experimental validation, ipSAE, pLDDT, or binding measurements.',
    'Return ONLY one valid JSON object with this exact shape:',
    schema,
    'Rules: 3 candidates. Each sequence must be 45-120 standard amino acids. Topology types are only helix, sheet, or coil; residue counts must add up to the sequence length. confidence is a model estimate from 0 to 1. Include a short rationale, key residue positions, and risks for each candidate.',
    'Benign, non-pathogenic research target: ' + String(target || '').slice(0, 300),
    seed ? ('Optional seed sequence to consider, not a requirement: ' + seed) : ''
  ].filter(Boolean).join('\n');
}

async function foldProteinSequence(sequence) {
  var controller = new AbortController();
  var timer = setTimeout(function () { controller.abort(); }, 55000);
  try {
    var res = await fetch(PROTEIN_ESMFOLD_URL, {
      method: 'POST',
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
      body: sequence,
      signal: controller.signal
    });
    var text = await res.text();
    if (!res.ok) {
      return { ok: false, status: res.status, error: text.slice(0, 300) || ('ESMFold HTTP ' + res.status) };
    }
    if (!/(^|\n)(HEADER|ATOM|MODEL|REMARK)/.test(text)) {
      return { ok: false, status: 502, error: 'ESMFold returned an unexpected payload' };
    }
    return { ok: true, status: 200, pdb: text };
  } catch (e) {
    return { ok: false, status: 504, error: 'ESMFold request failed: ' + (e.message || String(e)) };
  } finally {
    clearTimeout(timer);
  }
}

// ── CPU-only protein design ──
// Sequence-level search: no local GPU. Optional ESMFold is used only as a
// remote confidence filter for the top candidates, never for generation.
const PROTEIN_CPU_AAS = 'ACDEFGHIKLMNPQRSTVWY';
const PROTEIN_CPU_HYDRO = {
  A: 1.8, C: 2.5, D: -3.5, E: -3.5, F: 2.8, G: -0.4, H: -3.2,
  I: 4.5, K: -3.9, L: 3.8, M: 1.9, N: -3.5, P: -1.6, Q: -3.5,
  R: -4.5, S: -0.8, T: -0.7, V: 4.2, W: -0.9, Y: -1.3
};
const PROTEIN_CPU_CHARGE = { D: -1, E: -1, K: 1, R: 1, H: 0.1 };
const PROTEIN_CPU_CLASSES = {
  hydrophobic: 'AVILMFWY',
  polar: 'STNQC',
  charged: 'DEKRH',
  small: 'AGST',
  aromatic: 'FWY'
};
const PROTEIN_BLOSUM_ORDER = 'ARNDCQEGHILKMFPSTWYV';
const PROTEIN_BLOSUM62 = [
  [4,-1,-2,-2,0,-1,-1,0,-2,-1,-1,-1,-1,-2,-1,1,0,-3,-2,0],
  [-1,5,0,-2,-3,1,0,-2,0,-3,-2,2,-1,-3,-2,-1,-1,-3,-2,-3],
  [-2,0,6,1,-3,0,0,0,1,-3,-3,0,-2,-3,-2,1,0,-4,-2,-3],
  [-2,-2,1,6,-3,0,2,-1,-1,-3,-4,-1,-3,-3,-1,0,-1,-4,-3,-3],
  [0,-3,-3,-3,9,-3,-4,-3,-3,-1,-1,-3,-1,-2,-3,-1,-1,-2,-2,-1],
  [-1,1,0,0,-3,5,2,-2,0,-3,-2,1,0,-3,-1,0,-1,-2,-1,-2],
  [-1,0,0,2,-4,2,5,-2,0,-3,-3,1,-2,-3,-1,0,-1,-3,-2,-2],
  [0,-2,0,-1,-3,-2,-2,6,-2,-4,-4,-2,-3,-3,-2,0,-2,-2,-3,-3],
  [-2,0,1,-1,-3,0,0,-2,8,-3,-3,-1,-2,-1,-2,-1,-2,-2,2,-3],
  [-1,-3,-3,-3,-1,-3,-3,-4,-3,4,2,-3,1,0,-3,-2,-1,-3,-1,3],
  [-1,-2,-3,-4,-1,-2,-3,-4,-3,2,4,-2,2,0,-3,-2,-1,-2,-1,1],
  [-1,2,0,-1,-3,1,1,-2,-1,-3,-2,5,-1,-3,-1,0,-1,-3,-2,-2],
  [-1,-1,-2,-3,-1,0,-2,-3,-2,1,2,-1,5,0,-2,-1,-1,-1,-1,1],
  [-2,-3,-3,-3,-2,-3,-3,-3,-1,0,0,-3,0,6,-4,-2,-2,1,3,-1],
  [-1,-2,-2,-1,-3,-1,-1,-2,-2,-3,-3,-1,-2,-4,7,-1,-1,-4,-3,-2],
  [1,-1,1,0,-1,0,0,0,-1,-2,-2,0,-1,-2,-1,4,1,-3,-2,-2],
  [0,-1,0,-1,-1,-1,-1,0,-2,-1,-1,-1,-1,-2,-1,1,5,-2,-2,0],
  [-3,-3,-4,-4,-2,-2,-3,-2,-2,-3,-2,-3,-1,1,-4,-3,-2,11,2,-3],
  [-2,-2,-2,-3,-2,-1,-2,-3,2,-1,-1,-2,-1,3,-3,-2,-2,2,7,-1],
  [0,-3,-3,-3,-1,-2,-2,-3,-3,3,1,-2,1,-1,-2,-2,0,-3,-1,4]
];

function proteinBlosum62(a, b) {
  const i = PROTEIN_BLOSUM_ORDER.indexOf(a);
  const j = PROTEIN_BLOSUM_ORDER.indexOf(b);
  return i < 0 || j < 0 ? 0 : PROTEIN_BLOSUM62[i][j];
}

function proteinHashSeed(text) {
  let h = 2166136261;
  for (let i = 0; i < text.length; i++) {
    h ^= text.charCodeAt(i);
    h = Math.imul(h, 16777619);
  }
  return h >>> 0;
}

function proteinRng(seed) {
  let a = seed >>> 0;
  return function () {
    a |= 0;
    a = (a + 0x6D2B79F5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function proteinClamp01(x) {
  return Math.max(0, Math.min(1, x));
}

function proteinGauss(x, mu, sigma) {
  const d = (x - mu) / sigma;
  return Math.exp(-0.5 * d * d);
}

function proteinComposition(seq) {
  const counts = {};
  for (const aa of seq) counts[aa] = (counts[aa] || 0) + 1;
  return counts;
}

function proteinHeuristicScore(seq, seed, fixed) {
  const n = seq.length;
  if (!n) return 0;
  const counts = proteinComposition(seq);
  let hydroCount = 0;
  let netCharge = 0;
  let aromaticCount = 0;
  for (const [aa, count] of Object.entries(counts)) {
    hydroCount += count * (PROTEIN_CPU_HYDRO[aa] > 0 ? 1 : 0);
    netCharge += count * (PROTEIN_CPU_CHARGE[aa] || 0);
    if (PROTEIN_CPU_CLASSES.aromatic.includes(aa)) aromaticCount += count;
  }
  const hydroFrac = hydroCount / n;
  const aromaticFrac = aromaticCount / n;

  let patch = 0;
  for (let i = 0; i <= n - 5; i++) {
    let sum = 0;
    for (let j = 0; j < 5; j++) sum += PROTEIN_CPU_HYDRO[seq[i + j]] || 0;
    patch = Math.max(patch, sum / 5);
  }

  let entropy = 0;
  for (const count of Object.values(counts)) {
    const p = count / n;
    if (p > 0) entropy -= p * Math.log2(p);
  }

  let score = 20;
  score += 18 * proteinGauss(hydroFrac, 0.42, 0.10);
  score += 10 * proteinGauss(netCharge, -2, 5);
  score += 15 * proteinClamp01((3.5 - patch) / 2.5);
  score += 10 * proteinClamp01((entropy - 2.2) / 2.0);
  score += 5 * proteinClamp01(aromaticFrac / 0.10);
  if ((counts.C || 0) % 2) score -= 5;

  if (seed && seed.length === n) {
    let sum = 0;
    let mutations = 0;
    for (let i = 0; i < n; i++) {
      if (seed[i] !== seq[i]) {
        sum += proteinBlosum62(seed[i], seq[i]);
        mutations++;
      }
    }
    if (mutations) score += 15 * proteinGauss(sum / mutations, 1, 4);
    score += Math.min(4, mutations * 1.0);
  }

  for (const [index, residue] of fixed || []) {
    if (seq[index] !== residue) score -= 100;
  }
  return Math.max(0, Math.min(100, score));
}

function proteinMutate(seq, count, allowed, fixed, rng) {
  const arr = seq.split('');
  const positions = [];
  for (let i = 0; i < arr.length; i++) if (!fixed.has(i)) positions.push(i);
  for (let i = positions.length - 1; i > 0; i--) {
    const j = Math.floor(rng() * (i + 1));
    [positions[i], positions[j]] = [positions[j], positions[i]];
  }
  const limit = Math.min(count, positions.length);
  for (let k = 0; k < limit; k++) {
    const index = positions[k];
    const old = arr[index];
    let pool = allowed;
    if (rng() < 0.65) {
      const cls = Object.values(PROTEIN_CPU_CLASSES).find((group) => group.includes(old));
      if (cls) {
        const filtered = cls.split('').filter((aa) => allowed.includes(aa)).join('');
        if (filtered) pool = filtered;
      }
    }
    const choices = pool.split('').filter((aa) => aa !== old);
    if (choices.length) arr[index] = choices[Math.floor(rng() * choices.length)];
  }
  return arr.join('');
}

function proteinRepairMutations(seq, seed, maxMutations, fixed, rng) {
  if (!seed || seed.length !== seq.length) return seq;
  const arr = seq.split('');
  const changed = [];
  for (let i = 0; i < arr.length; i++) {
    if (arr[i] !== seed[i] && !fixed.has(i)) changed.push(i);
  }
  while (changed.length > maxMutations) {
    const pick = Math.floor(rng() * changed.length);
    const index = changed.splice(pick, 1)[0];
    arr[index] = seed[index];
  }
  return arr.join('');
}

function proteinDeNovo(length, allowed, rng) {
  const hydro = 'AVILMFWY'.split('').filter((aa) => allowed.includes(aa));
  const polar = 'STNQC'.split('').filter((aa) => allowed.includes(aa));
  const charged = 'DEKRH'.split('').filter((aa) => allowed.includes(aa));
  const fallback = allowed.split('');
  const pick = (pool) => {
    const source = pool.length ? pool : fallback;
    return source[Math.floor(rng() * source.length)];
  };
  let seq = '';
  for (let i = 0; i < length; i++) {
    const phase = i % 7;
    if (phase === 0 || phase === 1 || phase === 4) seq += pick(hydro);
    else if (phase === 2 || phase === 5) seq += pick(polar);
    else seq += pick(charged);
  }
  return seq;
}

function proteinMutations(seed, seq) {
  const out = [];
  if (!seed || seed.length !== seq.length) return out;
  for (let i = 0; i < seq.length; i++) {
    if (seed[i] !== seq[i]) out.push({ position: i + 1, from: seed[i], to: seq[i] });
  }
  return out;
}

function proteinPlddt(pdb) {
  let sum = 0;
  let count = 0;
  for (const line of String(pdb || '').split('\n')) {
    if (!line.startsWith('ATOM')) continue;
    if (line.slice(12, 16).trim() !== 'CA') continue;
    const value = Number(line.slice(60, 66));
    if (Number.isFinite(value)) {
      sum += value;
      count++;
    }
  }
  return count ? sum / count : null;
}

async function designProteinCPU(body, env) {
  const seedRaw = body.seed_sequence || body.sequence || body.scaffold;
  const seedCheck = seedRaw ? cleanProteinSequence(seedRaw) : null;
  if (seedCheck && seedCheck.error) return { status: 400, body: { error: { message: seedCheck.error } } };

  const target = String(body.target || '').slice(0, 2000);
  const allowDeNovo = body.allow_de_novo === true;
  let seed = seedCheck && seedCheck.sequence;
  if (!seed) {
    if (!allowDeNovo) {
      return {
        status: 400,
        body: {
          error: {
            message: 'seed_sequence_required',
            detail: 'CPU design needs a seed/scaffold. Set allow_de_novo=true only for exploratory de novo candidates.'
          }
        }
      };
    }
    const length = Math.max(20, Math.min(Number(body.length) || 80, 300));
    seed = proteinDeNovo(length, PROTEIN_CPU_AAS, proteinRng(proteinHashSeed(target + ':' + length)));
  }

  const allowed = String(body.allowed_aa || PROTEIN_CPU_AAS).toUpperCase().replace(/[^ACDEFGHIKLMNPQRSTVWY]/g, '') || PROTEIN_CPU_AAS;
  if (allowed.length < 4) {
    return { status: 400, body: { error: { message: 'allowed_aa must contain at least 4 standard residues' } } };
  }

  const fixed = new Map();
  if (body.fixed_positions && typeof body.fixed_positions === 'object') {
    for (const [key, value] of Object.entries(body.fixed_positions)) {
      const index = Number(key) - 1;
      const residue = String(value || '').toUpperCase();
      if (!Number.isInteger(index) || index < 0 || index >= seed.length || !PROTEIN_CPU_AAS.includes(residue)) {
        return { status: 400, body: { error: { message: 'invalid fixed_positions entry: ' + key } } };
      }
      fixed.set(index, residue);
      seed = seed.slice(0, index) + residue + seed.slice(index + 1);
    }
  }

  const requestedDesigns = Number(body.num_designs);
  const numDesigns = Number.isFinite(requestedDesigns)
    ? Math.max(1, Math.min(Math.floor(requestedDesigns), 24))
    : 8;
  const requestedMutations = Number(body.max_mutations);
  const maxMutations = Number.isFinite(requestedMutations)
    ? Math.max(0, Math.min(Math.floor(requestedMutations), 10))
    : 3;
  const requestedGenerations = Number(body.generations);
  const generations = Number.isFinite(requestedGenerations)
    ? Math.max(1, Math.min(Math.floor(requestedGenerations), 6))
    : 4;
  const populationSize = Math.max(60, Math.min(240, numDesigns * 20));
  const useEsmfold = body.use_esmfold === true;
  const requestedFolds = Number(body.max_folds);
  const maxFolds = Number.isFinite(requestedFolds)
    ? Math.max(1, Math.min(Math.floor(requestedFolds), 4))
    : 3;
  const rng = proteinRng(proteinHashSeed(target + '|' + seed + '|' + allowed + '|' + maxMutations));

  const score = (seq) => proteinHeuristicScore(seq, seed, fixed);
  let population = [seed];
  while (population.length < populationSize) {
    const variant = proteinMutate(seed, 1 + Math.floor(rng() * (maxMutations + 1)), allowed, fixed, rng);
    population.push(proteinRepairMutations(variant, seed, maxMutations, fixed, rng));
  }

  for (let generation = 0; generation < generations; generation++) {
    const ranked = [...new Set(population)]
      .map((seq) => ({ seq, score: score(seq) }))
      .sort((a, b) => b.score - a.score);
    const elite = ranked.slice(0, Math.max(4, Math.floor(populationSize / 5)));
    const next = elite.map((item) => item.seq);
    while (next.length < populationSize) {
      const parent = elite[Math.floor(rng() * elite.length)].seq;
      const child = proteinMutate(parent, 1 + Math.floor(rng() * 2), allowed, fixed, rng);
      next.push(proteinRepairMutations(child, seed, maxMutations, fixed, rng));
    }
    population = next;
  }

  const ranked = [...new Set(population)]
    .map((seq) => ({ seq, score: score(seq) }))
    .sort((a, b) => b.score - a.score)
    .slice(0, numDesigns);

  const designs = ranked.map((item, index) => ({
    rank: index + 1,
    sequence: item.seq,
    mutations: proteinMutations(seed, item.seq),
    score: Number(item.score.toFixed(2)),
    components: {
      hydrophobicity: Number(((item.seq.split('').filter((aa) => PROTEIN_CPU_HYDRO[aa] > 0).length / item.seq.length) * 100).toFixed(1)),
      net_charge: Number(item.seq.split('').reduce((sum, aa) => sum + (PROTEIN_CPU_CHARGE[aa] || 0), 0).toFixed(1))
    }
  }));

  if (useEsmfold) {
    for (const design of designs.slice(0, maxFolds)) {
      const folded = await foldProteinSequence(design.sequence);
      if (!folded.ok) {
        design.fold_error = folded.error || 'ESMFold failed';
        continue;
      }
      const plddt = proteinPlddt(folded.pdb);
      if (plddt != null) {
        design.plddt = Number(plddt.toFixed(1));
        design.score = Number((0.7 * plddt + 0.3 * design.score).toFixed(2));
      }
    }
    designs.sort((a, b) => b.score - a.score).forEach((design, index) => { design.rank = index + 1; });
  }

  return {
    status: 200,
    body: {
      ok: true,
      mode: 'protein_design_cpu',
      engine: 'VOIDAI CPU design v1',
      method: useEsmfold
        ? 'constrained mutation + biophysical heuristic + optional ESMFold pLDDT filter'
        : 'constrained mutation + biophysical heuristic',
      gpu_required: false,
      remote_fold_filter: useEsmfold,
      target: target,
      seed: seed,
      de_novo: !seedCheck,
      parameters: {
        num_designs: numDesigns,
        max_mutations: maxMutations,
        generations: generations,
        allowed_aa: allowed
      },
      designs: designs,
      disclaimer: 'Candidate sequences are computational hypotheses. They are not validated for folding, binding, function, safety, or laboratory use. Independent biosafety and experimental review is required.',
      safety: { benign_attestation: true, target_screened: true, sequence_screened: false }
    }
  };
}

async function proxyProteinDesign(body, env) {
  if (!env.PROTEIN_DESIGN_URL) {
    return {
      ok: false,
      status: 501,
      text: JSON.stringify({
        error: {
          message: 'protein_design_backend_not_configured',
          detail: 'Phase 1 supports ESMFold. Add PROTEIN_DESIGN_URL and optional PROTEIN_DESIGN_KEY for a GPU design backend.'
        }
      })
    };
  }

  if (!safeRemoteUrl(env.PROTEIN_DESIGN_URL)) {
    return {
      ok: false,
      status: 501,
      text: JSON.stringify({
        error: {
          message: 'protein_design_backend_insecure',
          detail: 'PROTEIN_DESIGN_URL must use HTTPS, or loopback HTTP for local development.'
        }
      })
    };
  }

  var requested = Number(body.num_designs);
  var numDesigns = Number.isFinite(requested)
    ? Math.max(1, Math.min(Math.floor(requested), 100))
    : 20;
  var payload = {
    target: String(body.target || '').slice(0, 2000),
    constraints: body.constraints && typeof body.constraints === 'object' ? body.constraints : {},
    num_designs: numDesigns,
    user_id: 'guest',
    safety: { benign: true }
  };
  var headers = { 'Content-Type': 'application/json' };
  if (env.PROTEIN_DESIGN_KEY) {
    headers['Authorization'] = 'Bearer ' + env.PROTEIN_DESIGN_KEY;
  }

  var controller = new AbortController();
  var timer = setTimeout(function () { controller.abort(); }, 60000);
  try {
    var res = await fetch(env.PROTEIN_DESIGN_URL, {
      method: 'POST',
      headers: headers,
      body: JSON.stringify(payload),
      signal: controller.signal
    });
    var text = await res.text();
    return { ok: res.ok, status: res.status, text: text };
  } catch (e) {
    return {
      ok: false,
      status: 504,
      text: JSON.stringify({ error: { message: redactSecrets('protein design backend failed: ' + (e.message || String(e)), env) } })
    };
  } finally {
    clearTimeout(timer);
  }
}

// ════════════════════════════════════════════════════════════
// LOCATION RESOLVER — cascading fallback across free APIs
// ════════════════════════════════════════════════════════════

async function resolveLocation(input) {
  if (!input) return null;
  let s = input
    .replace(/^\s*(?:what(?:'s| is| are)|whats|how(?:'s| is| are)|show me|give me|tell me)\b(?:\s+the)?\s*/i, '')
    .replace(/\b(?:the\s+)?(?:weather|temperature|forecast|conditions?|atmospheric(?:\s+conditions?)?|humidity|dew point|wind chill|air pressure|heat index|wind speed|rain|snow|sunny|cloudy)\b/gi, ' ')
    .replace(/\b(?:today|tonight|tomorrow|now|current|currently|right now|this (?:morning|afternoon|evening))\b/gi, ' ')
    .replace(/\band\b/gi, ' ')
    .replace(/[?!.]+$/g, '')
    .replace(/\s+/g, ' ')
    .trim();
  const place = s.match(/\b(?:in|at|near|around|for)\s+(.+)$/i);
  if (place && place[1].trim()) s = place[1].trim();
  s = s.replace(/^\s*(?:the|in|at|for|near|around)\s+/i, '').replace(/^\s+|\s+$/g, '');
  if (!s) return null;

  // 1. Raw coordinates
  const coordMatch = s.match(/^(-?\d{1,2}(?:\.\d+)?)\s*,\s*(-?\d{1,3}(?:\.\d+)?)$/);
  if (coordMatch) {
    const lat = parseFloat(coordMatch[1]);
    const lon = parseFloat(coordMatch[2]);
    if (lat >= -90 && lat <= 90 && lon >= -180 && lon <= 180) {
      return { lat, lon, name: lat.toFixed(4) + ', ' + lon.toFixed(4), country: '' };
    }
  }

  // 2. UK postcode
  const ukPc = s.match(/\b([A-Z]{1,2}\d{1,2}[A-Z]?)\s*(\d[A-Z]{2})\b/i);
  if (ukPc) {
    const pc = (ukPc[1] + ' ' + ukPc[2]).toUpperCase();
    try {
      const r = await fetch('https://api.postcodes.io/postcodes/' + encodeURIComponent(pc)).then(x => x.json());
      if (r.result && r.result.latitude) {
        return {
          lat: r.result.latitude, lon: r.result.longitude,
          name: r.result.admin_district || r.result.postcode,
          country: r.result.country || 'United Kingdom'
        };
      }
    } catch (e) {}
  }

  // 3. US zip
  const usZip = s.match(/^\s*(\d{5})(?:-\d{4})?\s*$/);
  if (usZip) {
    try {
      const r = await fetch('https://api.zippopotam.us/us/' + usZip[1]).then(x => x.ok ? x.json() : null);
      if (r && r.places && r.places[0]) {
        return {
          lat: parseFloat(r.places[0].latitude), lon: parseFloat(r.places[0].longitude),
          name: r.places[0]['place name'] + ', ' + r.places[0]['state abbreviation'],
          country: 'United States'
        };
      }
    } catch (e) {}
  }

  // 4. Open-Meteo geocoding
  try {
    const r = await fetch('https://geocoding-api.open-meteo.com/v1/search?name=' + encodeURIComponent(s) + '&count=1').then(x => x.json());
    if (r.results && r.results.length) {
      const g = r.results[0];
      return { lat: g.latitude, lon: g.longitude, name: g.name, country: g.country || '' };
    }
  } catch (e) {}

  // 5. Nominatim (landmarks)
  const looksLikePlace = /\s/.test(s) || /\b(tower|street|road|avenue|square|station|airport|park|bridge|palace|castle|museum|building|hotel|campus|university|hospital|lane|drive|way)\b/i.test(s);
  if (looksLikePlace) {
    try {
      const r = await fetch('https://nominatim.openstreetmap.org/search?format=json&limit=1&q=' + encodeURIComponent(s), {
        headers: { 'User-Agent': 'VOIDAI-Weather/1.0' }
      }).then(x => x.ok ? x.json() : null);
      if (r && r.length && r[0].lat) {
        const parts = (r[0].display_name || '').split(',').map(x => x.trim());
        return { lat: parseFloat(r[0].lat), lon: parseFloat(r[0].lon), name: parts[0] || s, country: parts[parts.length - 1] || '' };
      }
    } catch (e) {}
  }

  // 6. Word-by-word fallback
  const words = s.split(/\s+/).filter(w => w.length > 2 && !/^\d+$/.test(w)).sort((a, b) => b.length - a.length);
  for (const w of words) {
    try {
      const r = await fetch('https://geocoding-api.open-meteo.com/v1/search?name=' + encodeURIComponent(w) + '&count=1').then(x => x.json());
      if (r.results && r.results.length) {
        const g = r.results[0];
        const gname = (g.name || '').toLowerCase();
        const wl = w.toLowerCase();
        if (gname.startsWith(wl.slice(0, 3)) || wl.startsWith(gname.slice(0, 3))) {
          return { lat: g.latitude, lon: g.longitude, name: g.name, country: g.country || '' };
        }
      }
    } catch (e) {}
  }

  return null;
}

// ════════════════════════════════════════════════════════════
// WEATHER
// ════════════════════════════════════════════════════════════

async function getWeather(query) {
  try {
    const loc = await resolveLocation(query);
    if (!loc) return { text: '', sources: [] };

    const w = await fetch(
      'https://api.open-meteo.com/v1/forecast?latitude=' + loc.lat +
      '&longitude=' + loc.lon +
      '&current=temperature_2m,apparent_temperature,relative_humidity_2m,dew_point_2m,surface_pressure,wind_speed_10m,weather_code&timezone=auto'
    ).then(r => r.json());

    const c = w.current;
    if (!c) return { text: '', sources: [] };

    const codes = {
      0:'Clear sky',1:'Mainly clear',2:'Partly cloudy',3:'Overcast',
      45:'Fog',48:'Rime fog',51:'Light drizzle',53:'Drizzle',55:'Heavy drizzle',
      61:'Light rain',63:'Rain',65:'Heavy rain',71:'Light snow',73:'Snow',75:'Heavy snow',
      80:'Rain showers',81:'Rain showers',82:'Violent showers',
      95:'Thunderstorm',96:'Thunderstorm + hail',99:'Thunderstorm + heavy hail'
    };
    const cond = codes[c.weather_code] || ('Code ' + c.weather_code);
    const sourceUrl = 'https://open-meteo.com/';

    return {
      text: 'REAL WEATHER DATA (from Open-Meteo):\n' +
        'Location: ' + loc.name + (loc.country ? ', ' + loc.country : '') + '\n' +
        'Temperature: ' + c.temperature_2m + '\u00B0C\n' +
        'Feels like: ' + c.apparent_temperature + '\u00B0C\n' +
        'Condition: ' + cond + '\n' +
        'Humidity: ' + c.relative_humidity_2m + '%\n' +
        'Dew point: ' + c.dew_point_2m + '\u00B0C\n' +
        'Pressure: ' + c.surface_pressure + ' hPa\n' +
        'Wind: ' + c.wind_speed_10m + ' km/h\n' +
        'Time: ' + c.time,
      sources: [{ title: 'Open-Meteo — ' + loc.name, url: sourceUrl }]
    };
  } catch (e) { return { text: '', sources: [] }; }
}

// ════════════════════════════════════════════════════════════
// WIKIPEDIA — enriched with current officeholder lookup
// ════════════════════════════════════════════════════════════

async function getWiki(query) {
  const UA = 'VOIDAI/1.0 (AI proxy; contact: jacoboliverrevellangel@outlook.com)';
  const HEADERS = { 'User-Agent': UA, 'Accept': 'application/json' };

  async function wikiFetch(url) {
    for (let attempt = 0; attempt < 2; attempt++) {
      try {
        const r = await fetch(url, { headers: HEADERS });
        if (r.ok) return await r.json();
      } catch (e) {}
    }
    return null;
  }

  try {
    let q = query
      .replace(/^(who|what|where|when|why|how)\s+(is|are|was|were|did|does|do)\s+/i, '')
      .replace(/^the\s+/i, '')
      .replace(/[?.,!]/g, '').trim().slice(0, 120);
    if (!q) return { text: '', sources: [] };

    q = q.replace(/\buk\b/gi, 'United Kingdom').replace(/\busa?\b/gi, 'United States').replace(/\buae\b/gi, 'United Arab Emirates');

    const s = await wikiFetch('https://en.wikipedia.org/w/api.php?action=query&list=search&srsearch=' + encodeURIComponent(q) + '&format=json&srlimit=1');
    const hit = s && s.query && s.query.search && s.query.search[0];
    if (!hit) return { text: '', sources: [] };

    const title = hit.title;
    const citeUrl = 'https://en.wikipedia.org/wiki/' + encodeURIComponent(title);

    let extractText = '';
    const ex = await wikiFetch('https://en.wikipedia.org/w/api.php?action=query&prop=extracts&titles=' + encodeURIComponent(title) + '&exlimit=1&explaintext=true&exsectionformat=plain&format=json&exchars=3000');
    if (ex && ex.query && ex.query.pages) {
      const pid = Object.keys(ex.query.pages)[0];
      if (ex.query.pages[pid] && ex.query.pages[pid].extract) extractText = ex.query.pages[pid].extract;
    }
    if (!extractText) {
      const rest = await wikiFetch('https://en.wikipedia.org/api/rest_v1/page/summary/' + encodeURIComponent(title));
      if (rest && rest.extract) extractText = rest.extract;
    }
    if (!extractText) return { text: '', sources: [] };

    // Wikidata P1308 — current officeholder
    let officeholder = '';
    try {
      const wd = await wikiFetch('https://en.wikipedia.org/w/api.php?action=query&prop=pageprops&titles=' + encodeURIComponent(title) + '&format=json');
      let wid = '';
      if (wd && wd.query && wd.query.pages) {
        const pid = Object.keys(wd.query.pages)[0];
        if (wd.query.pages[pid] && wd.query.pages[pid].pageprops && wd.query.pages[pid].pageprops.wikibase_item) {
          wid = wd.query.pages[pid].pageprops.wikibase_item;
        }
      }
      if (wid) {
        const wq = await wikiFetch('https://www.wikidata.org/w/api.php?action=wbgetentities&ids=' + wid + '&props=claims&format=json');
        const ent = wq && wq.entities && wq.entities[wid];
        if (ent && ent.claims && ent.claims.P1308) {
          let bestClaim = null;
          for (const c of ent.claims.P1308) {
            const hasEnd = c.qualifiers && c.qualifiers.P582;
            if (!hasEnd) { bestClaim = c; break; }
          }
          if (!bestClaim) bestClaim = ent.claims.P1308[0];
          const qid = bestClaim.mainsnak && bestClaim.mainsnak.datavalue && bestClaim.mainsnak.datavalue.value && bestClaim.mainsnak.datavalue.value.id;
          if (qid) {
            const person = await wikiFetch('https://www.wikidata.org/w/api.php?action=wbgetentities&ids=' + qid + '&props=labels&languages=en&format=json');
            const pe = person && person.entities && person.entities[qid];
            if (pe && pe.labels && pe.labels.en) officeholder = pe.labels.en.value;
          }
        }
      }
    } catch (e) {}

    const answer = officeholder ? 'CURRENT OFFICEHOLDER: ' + officeholder + ' (source: ' + citeUrl + ')\n\n' : '';
    return {
      text: 'WIKIPEDIA RESULT (cite: ' + citeUrl + '):\n' + answer + extractText,
      sources: [{ title: 'Wikipedia — ' + title, url: citeUrl }]
    };
  } catch (e) { return { text: '', sources: [] }; }
}

// ════════════════════════════════════════════════════════════
// WEB SEARCH — Perplexity-style multi-source answer engine
// ════════════════════════════════════════════════════════════

async function tavilyKeyed(query, env) {
  try {
    const r = await fetchWithTimeout('https://api.tavily.com/search', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        api_key: env.TAVILY_API_KEY,
        query: query.slice(0, 400),
        max_results: 8,
        search_depth: 'advanced',
        include_answer: true,
        include_raw_content: false
      })
    }, 9000);
    if (!r.ok) return { text: '', sources: [] };
    const d = await r.json();

    if (!d || (!Array.isArray(d.results) || !d.results.length) && !d.answer) {
      return { text: '', sources: [] };
    }

    let sourcePack = '';
    const sources = [];

    if (d.answer) {
      sourcePack += 'TAVILY INSTANT ANSWER:\n' + d.answer + '\n\n';
    }

    if (Array.isArray(d.results)) {
      sourcePack += 'SEARCH RESULTS (use these sources, cite inline as [1], [2], etc.):\n';
      d.results.forEach(function (x, i) {
        const num = i + 1;
        sourcePack += '\n[' + num + '] ' + (x.title || 'Untitled') + '\n';
        sourcePack += '    URL: ' + x.url + '\n';
        sourcePack += '    ' + ((x.content || '').slice(0, 600)) + '\n';
        sources.push({ title: x.title || x.url, url: x.url });
      });
    }

    if (Array.isArray(d.results) && d.results.length > 0 && env.TAVILY_API_KEY) {
      const topResults = d.results.slice(0, 3);
      const fetchPromises = topResults.map(function (x) {
        const controller = new AbortController();
        const timeoutId = setTimeout(function() { controller.abort(); }, 5000);
        return fetch(x.url, {
          headers: { 'User-Agent': 'VOIDAI/2.0 (research agent)' },
          signal: controller.signal
        }).then(function (res) {
          clearTimeout(timeoutId);
          return res.text();
        }).then(function (html) {
          const text = html
            .replace(/<script[\s\S]*?<\/script>/gi, '')
            .replace(/<style[\s\S]*?<\/style>/gi, '')
            .replace(/<[^>]+>/g, ' ')
            .replace(/\s+/g, ' ')
            .trim()
            .slice(0, 1500);
          return { url: x.url, title: x.title, text: text };
        }).catch(function () { return null; });
      });

      const fetched = await Promise.all(fetchPromises);
      const valid = fetched.filter(function (f) { return f && f.text; });
      if (valid.length) {
        sourcePack += '\n\nDEEP CONTENT (from page fetches):\n';
        valid.forEach(function (f, i) {
          sourcePack += '\n--- ' + f.title + ' ---\n' + f.text + '\n';
        });
      }
    }

    sourcePack += '\n\nINSTRUCTIONS: Synthesize the information above into a comprehensive answer. ' +
      'Cite sources inline using [1], [2], etc. matching the numbers above. ' +
      'If sources conflict, note the discrepancy. Prioritize accuracy over completeness.';

    return { text: sourcePack, sources: sources };
  } catch (e) {
    return { text: '', sources: [] };
  }
}

function emptySearchResult() {
  return { text: '', sources: [] };
}

function firstNonEmptySearch(promises) {
  return new Promise(function (resolve) {
    var pending = promises.length;
    if (!pending) return resolve(emptySearchResult());
    var done = false;
    promises.forEach(function (promise) {
      Promise.resolve(promise).then(function (result) {
        if (done) return;
        if (result && result.text) {
          done = true;
          resolve(result);
          return;
        }
        pending--;
        if (pending === 0) resolve(emptySearchResult());
      }).catch(function () {
        if (done) return;
        pending--;
        if (pending === 0) resolve(emptySearchResult());
      });
    });
  });
}

async function searchWeb(query, env) {
  var cache = null;
  var cacheKey = null;
  try {
    if (typeof caches !== 'undefined' && caches.default) {
      cache = caches.default;
      cacheKey = new Request('https://voidai.internal/search?q=' + encodeURIComponent(query.slice(0, 400)), { method: 'GET' });
      var cached = await cache.match(cacheKey);
      if (cached) {
        var cachedData = await cached.json();
        if (cachedData && cachedData.text) return cachedData;
      }
    }
  } catch (e) { /* cache is optional */ }

  var keyed = [];
  if (env.TAVILY_API_KEY) keyed.push(tavilyKeyed(query, env));
  if (env.SERPER_API_KEY) keyed.push(serperSearch(query, env));
  var keyless = function () { return [tavilyKeyless(query), ddgInstant(query)]; };
  var result = emptySearchResult();

  if (keyed.length) {
    // Give paid/keyed providers a short head start, then hedge with the
    // keyless providers instead of waiting for every provider serially.
    result = await Promise.race([
      firstNonEmptySearch(keyed),
      sleep(2500).then(function () { return null; })
    ]);
    if (!result || !result.text) {
      result = await firstNonEmptySearch(keyed.concat([firstNonEmptySearch(keyless())]));
    }
  } else {
    result = await firstNonEmptySearch(keyless());
  }

  if (result.text && cache && cacheKey) {
    try {
      await cache.put(cacheKey, new Response(JSON.stringify(result), {
        headers: {
          'Content-Type': 'application/json',
          'Cache-Control': 'public, max-age=' + SEARCH_CACHE_TTL_SECONDS
        }
      }));
    } catch (e) { /* cache is optional */ }
  }
  return result;
}

// ── Keyless Tavily (no API key required) ──
async function tavilyKeyless(query) {
  try {
    const res = await fetchWithTimeout('https://api.tavily.com/search', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'X-Tavily-Access-Mode': 'keyless'
      },
      body: JSON.stringify({
        query: query.slice(0, 400),
        max_results: 5,
        search_depth: 'basic'
      })
    }, 9000);
    if (!res.ok) return { text: '', sources: [] };
    const d = await res.json();
    if (!d.results || !d.results.length) return { text: '', sources: [] };
    const text = d.results.map(function (r, i) {
      return '[' + (i + 1) + '] ' + r.title + '\n' + (r.content || '').slice(0, 400);
    }).join('\n\n');
    const sources = d.results.map(function (r) {
      return { title: r.title, url: r.url };
    });
    return { text: text, sources: sources };
  } catch (e) {
    return { text: '', sources: [] };
  }
}
// ── Serper.dev (Google results, if keyed) ──
async function serperSearch(query, env) {
  if (!env.SERPER_API_KEY) return { text: '', sources: [] };
  try {
    const res = await fetchWithTimeout('https://google.serper.dev/search', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'X-API-KEY': env.SERPER_API_KEY
      },
      body: JSON.stringify({ q: query.slice(0, 400), num: 8 })
    }, 9000);
    if (!res.ok) return { text: '', sources: [] };
    const d = await res.json();
    if (!d.organic || !d.organic.length) return { text: '', sources: [] };

    const sources = [];
    let text = '';
    if (d.answerBox && d.answerBox.answer) {
      text += 'GOOGLE ANSWER BOX:\n' + d.answerBox.answer + '\n\n';
    }
    text += 'GOOGLE RESULTS:\n';
    d.organic.forEach(function (r, i) {
      const n = i + 1;
      text += '\n[' + n + '] ' + (r.title || 'Untitled') + '\n';
      text += '    URL: ' + r.link + '\n';
      text += '    ' + ((r.snippet || '').slice(0, 400)) + '\n';
      sources.push({ title: r.title || r.link, url: r.link });
    });
    return { text: text, sources: sources };
  } catch (e) {
    return { text: '', sources: [] };
  }
}

// ── DuckDuckGo Instant Answer (keyless, fallback) ──
// ── DuckDuckGo HTML (keyless, fixed — real web results) ──
async function ddgInstant(query) {
  try {
    const res = await fetchWithTimeout(
      'https://html.duckduckgo.com/html/?q=' + encodeURIComponent(query),
      { headers: { 'User-Agent': 'Mozilla/5.0 (compatible; VOIDAI/2.0)' } },
      9000
    );
    if (!res.ok) return { text: '', sources: [] };
    const html = await res.text();

    const results = [];
    const re = /<a[^>]*class="[^"]*result__a[^"]*"[^>]*href="([^"]+)"[^>]*>([\s\S]*?)<\/a>/gi;
    let m;
    while ((m = re.exec(html)) !== null && results.length < 5) {
      let url = m[1];
      if (url.startsWith('//duckduckgo.com/l/') || url.includes('uddg=')) {
        const uddg = url.match(/uddg=([^&]+)/);
        if (uddg) url = decodeURIComponent(uddg[1]);
      }
      url = url.replace(/^\/\//, 'https://');
      const title = m[2].replace(/<[^>]+>/g, '').replace(/&amp;/g, '&').replace(/&#x27;/g, "'").replace(/&quot;/g, '"').trim();
      if (url && title) results.push({ title: title, url: url });
    }

    if (!results.length) return { text: '', sources: [] };

    const text = results.map(function (r, i) {
      return '[' + (i + 1) + '] ' + r.title + '\n' + r.url;
    }).join('\n\n');

    return { text: text, sources: results };
  } catch (e) {
    return { text: '', sources: [] };
  }
}

// ════════════════════════════════════════════════════════════
// TIME & UNITS
// ════════════════════════════════════════════════════════════

function getTime(query) {
  const tzMatch = query.match(/\b(?:in|at)\s+([A-Za-z\/]+(?:\s+[A-Za-z]+)?)\b/i);
  const tzMap = {
    'london': 'Europe/London', 'uk': 'Europe/London', 'england': 'Europe/London',
    'manchester': 'Europe/London', 'bury': 'Europe/London',
    'paris': 'Europe/Paris', 'france': 'Europe/Paris',
    'tokyo': 'Asia/Tokyo', 'japan': 'Asia/Tokyo',
    'new york': 'America/New_York', 'nyc': 'America/New_York',
    'los angeles': 'America/Los_Angeles', 'la': 'America/Los_Angeles',
    'chicago': 'America/Chicago', 'denver': 'America/Denver',
    'sydney': 'Australia/Sydney', 'auckland': 'Pacific/Auckland',
    'dubai': 'Asia/Dubai', 'mumbai': 'Asia/Kolkata', 'delhi': 'Asia/Kolkata',
    'singapore': 'Asia/Singapore', 'hong kong': 'Asia/Hong_Kong',
    'berlin': 'Europe/Berlin', 'madrid': 'Europe/Madrid', 'rome': 'Europe/Rome',
    'moscow': 'Europe/Moscow', 'toronto': 'America/Toronto', 'vancouver': 'America/Vancouver',
    'utc': 'UTC', 'gmt': 'UTC'
  };
  let tz = 'UTC';
  if (tzMatch) {
    const key = tzMatch[1].toLowerCase().trim();
    tz = tzMap[key] || key;
  }
  try {
    const now = new Date();
    const local = now.toLocaleString('en-GB', {
      timeZone: tz, weekday: 'long', year: 'numeric', month: 'long',
      day: 'numeric', hour: '2-digit', minute: '2-digit'
    });
    return {
      text: 'REAL TIME DATA:\nTime zone: ' + tz + '\nLocal time: ' + local + '\nUTC: ' + now.toISOString(),
      sources: []
    };
  } catch (e) {
    return { text: 'REAL TIME DATA:\nUTC: ' + new Date().toISOString(), sources: [] };
  }
}

function convertUnits(query) {
  const q = query.toLowerCase();
  const numMatch = q.match(/(-?\d+(?:\.\d+)?)\s*([a-z\u00B0]+)/);
  if (!numMatch) return { text: '', sources: [] };
  const val = parseFloat(numMatch[1]);
  const unit = numMatch[2];

  const conversions = {
    'c': { to: 'f', fn: function(v) { return v * 9 / 5 + 32; }, label: 'F' },
    'celsius': { to: 'f', fn: function(v) { return v * 9 / 5 + 32; }, label: 'F' },
    'f': { to: 'c', fn: function(v) { return (v - 32) * 5 / 9; }, label: 'C' },
    'fahrenheit': { to: 'c', fn: function(v) { return (v - 32) * 5 / 9; }, label: 'C' },
    'km': { to: 'mi', fn: function(v) { return v * 0.621371; }, label: 'mi' },
    'miles': { to: 'km', fn: function(v) { return v * 1.60934; }, label: 'km' },
    'mi': { to: 'km', fn: function(v) { return v * 1.60934; }, label: 'km' },
    'kg': { to: 'lb', fn: function(v) { return v * 2.20462; }, label: 'lb' },
    'lb': { to: 'kg', fn: function(v) { return v / 2.20462; }, label: 'kg' },
    'm': { to: 'ft', fn: function(v) { return v * 3.28084; }, label: 'ft' },
    'ft': { to: 'm', fn: function(v) { return v / 3.28084; }, label: 'm' },
    'feet': { to: 'm', fn: function(v) { return v / 3.28084; }, label: 'm' }
  };

  const conv = conversions[unit.replace('\u00B0', '').trim()];
  if (!conv) return { text: '', sources: [] };
  const result = conv.fn(val);
  return {
    text: 'UNIT CONVERSION:\n' + val + ' ' + unit + ' = ' + result.toFixed(3).replace(/\.?0+$/, '') + ' ' + conv.label,
    sources: []
  };
}


function withoutSystem(messages) {
  return (messages || []).filter(function (m) {
    return m && m.role !== 'system';
  });
}

// PHB God-Code Vortex — sandboxed symbolic layer. No network, shell, or file I/O.
const VORTEX_CODEX = ['CIRCLE','SQUARE','TRIANGLE','RATIO','LIGHT','SHADOW','MIRROR'];
const VORTEX_POOL = ['CIRCLE','SQUARE','TRIANGLE','RATIO','LIGHT','SHADOW','MIRROR','SPIRAL','ARC','POINT','LINE','VESICA','GOLDEN','GRID'];
const VORTEX_WEIGHTS = { CIRCLE:20, SQUARE:20, TRIANGLE:20, RATIO:15, LIGHT:10, SHADOW:10, MIRROR:10, SPIRAL:1, ARC:1, POINT:1, LINE:1, VESICA:1, GOLDEN:1, GRID:1 };
const VORTEX_MEANINGS = { CIRCLE:'origin, cycles, unity', SQUARE:'structure, boundaries, grounding', TRIANGLE:'transformation, direction, change', RATIO:'proportion, balance, measure', LIGHT:'clarity, insight, revelation', SHADOW:'contrast, depth, hidden aspects', MIRROR:'reflection, self-awareness, feedback', SPIRAL:'growth, unfolding, iteration', ARC:'partial view, transition', POINT:'focus, singularity', LINE:'connection, path, vector', VESICA:'overlap, intersection, shared space', GOLDEN:'harmonic proportion, elegance', GRID:'system, lattice, framework' };
const VORTEX_DISCLOSURE = 'Symbolic geometry only. Not a physical, neurological, medical, or consciousness measurement.';
const VORTEX_RE = /\b(vortex|god[\s-]?code|codex|vitruvian|golden\s+ratio|phb\s+(geometry|portal|veil))\b/i;

function vortexHash(value) {
  var text = String(value == null ? 'voidai' : value).slice(0, 256);
  var h = 2166136261;
  for (var i = 0; i < text.length; i++) { h ^= text.charCodeAt(i); h = Math.imul(h, 16777619); }
  return h >>> 0;
}

function vortexRng(seed) {
  var a = seed >>> 0;
  return function () {
    a = (a + 0x6D2B79F5) | 0;
    var t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function vortexSymbol(rng) {
  var total = 0;
  for (var i = 0; i < VORTEX_POOL.length; i++) total += VORTEX_WEIGHTS[VORTEX_POOL[i]];
  var pick = rng() * total;
  for (var j = 0; j < VORTEX_POOL.length; j++) {
    pick -= VORTEX_WEIGHTS[VORTEX_POOL[j]];
    if (pick <= 0) return VORTEX_POOL[j];
  }
  return VORTEX_POOL[0];
}

function vortexAttempt(rng) {
  var out = [];
  for (var i = 0; i < VORTEX_CODEX.length; i++) out.push(vortexSymbol(rng));
  return out;
}

function vortexScore(seq) {
  var score = 0;
  for (var i = 0; i < VORTEX_CODEX.length; i++) if (seq[i] === VORTEX_CODEX[i]) score++;
  return score;
}

function vortexPortal(c, s) {
  var score = 0.5 * c + 0.5 * Math.min(s, 1);
  if (score < 0.7) return 'VEIL-DOOR: THRESHOLD MIST';
  if (score < 0.9) return 'PORTAL: RESONANCE ARCH';
  return 'GATE: VITRUVIAN SPHERE';
}

function vortexVeil(c, s) {
  var thickness = Math.max(0, 1 - 0.5 * (c + Math.min(s, 1)));
  var phase = thickness > 0.7 ? 'OPAQUE' : (thickness > 0.3 ? 'TRANSLUCENT' : 'THIN');
  return {
    thickness: Number(thickness.toFixed(4)),
    phase: phase,
    breach_probability: Number(Math.max(0, 1 - thickness).toFixed(4)),
    narrative: phase === 'OPAQUE' ? 'The veil is dense; only echoes pass through.' :
      (phase === 'TRANSLUCENT' ? 'The veil shimmers; forms are sensed but not fully seen.' :
        'The veil is almost gone; states bleed into each other.')
  };
}

function vortexEnergy(c, r) {
  var magnitude = Math.abs(c * (1 + r));
  return {
    magnitude: Number(magnitude.toFixed(4)),
    band: magnitude < 0.5 ? 'LOW' : (magnitude < 1 ? 'MID' : 'HIGH'),
    color: magnitude < 0.5 ? 'SHADOW' : (magnitude < 1 ? 'LIGHT' : 'GOLDEN')
  };
}

function vortexLayers(seed, c, s, r, sequence, samples, steps, anchor, veil, energy, vitruvian) {
  var values = samples.map(function (sample) { return sample.coherence; });
  var mean = values.reduce(function (a, b) { return a + b; }, 0) / Math.max(1, values.length);
  var trend = values.length > 1 ? values[values.length - 1] - values[0] : 0;
  var progress = Number(anchor.t) / Math.max(1, steps - 1);
  var phase = progress < 0.34 ? 'early' : (progress < 0.67 ? 'mid' : 'late');
  var gate = c >= 0.58 && energy.magnitude >= 0.34;
  var measured = (vortexHash(seed) % 2 === 0) ? '000' : '111';
  return {
    resonance: {
      signal: Number(r.toFixed(4)),
      coherence: Number(c.toFixed(4)),
      symbolic_band: Number((0.34 + 0.44 * Math.max(0, Math.min(1, c))).toFixed(4)),
      physical_hz: false
    },
    coherence_persistence: {
      mean: Number(mean.toFixed(4)),
      trend: Number(trend.toFixed(4)),
      frames: values.length,
      active: values.filter(function (value) { return value >= 0.5; }).length
    },
    voxels: {
      active: sequence.length,
      voxel_limit: 3,
      max_workspace: 9,
      bounded: sequence.length <= 64
    },
    energy: energy,
    thresholds: {
      veil: 0.58,
      energy: 0.34,
      temporal_decay: 0.82,
      vitruvian_coherence: 0.93,
      vitruvian_stability: 0.8,
      voxel_limit: 3,
      max_workspace: 9
    },
    temporal: {
      decay: 0.82,
      step: Number(anchor.t),
      phase: phase,
      drift: Number((0.1618 + 0.1618 * (1.61803398875 - 1) * (Number(anchor.t) / Math.max(1, steps))).toFixed(4))
    },
    quantum: {
      qubits: 3,
      circuit: ['H(0)', 'CNOT(0,1)', 'CNOT(0,2)'],
      probabilities: { '000': 0.5, '111': 0.5 },
      measured: measured,
      hardware: false,
      note: 'Deterministic statevector arithmetic. Not quantum hardware or a quantum brain.'
    },
    consciousness: {
      workspace_limit: 9,
      active_items: Math.min(sequence.length, 9),
      veil: veil.phase,
      energy: energy.band,
      gate: gate ? 'open' : 'closed',
      sentient: false
    },
    vitruvian: {
      crossed: !!vitruvian,
      threshold_coherence: 0.93,
      threshold_stability: 0.8
    },
    superintelligence: {
      claim: false,
      status: 'not-asi',
      level: 'symbolic-only',
      reason: 'No benchmark or architecture in this packet establishes general intelligence, ASI, or sentience.'
    }
  };
}

function buildVortexSnapshot(seed, steps, attempts) {
  steps = Math.max(4, Math.min(240, Number(steps) || 60));
  attempts = Math.max(1, Math.min(50, Number(attempts) || 12));
  var rng = vortexRng(vortexHash(seed));
  var samples = [];
  var vitruvian = null;
  var matched = null;
  var closest = null;
  var closestScore = -1;
  var sampleSteps = [0, Math.floor(steps / 4), Math.floor(steps / 2), Math.floor(3 * steps / 4), steps - 1];
  for (var step = 0; step < steps; step++) {
    var t = step;
    var c = 0.48 + 0.52 * (1 - Math.exp(-t / 25));
    var drift = 0.1618 + 0.1618 * (1.61803398875 - 1) * (t / Math.max(steps, 1));
    var r = c * Math.cos(2 * Math.PI * drift * t);
    var channels = [1.5 * c + 0.5 * r, 1.2 * c + 0.7 * r, c + r].map(function (x) {
      return x >= 0 ? 1 / (1 + Math.exp(-x)) : Math.exp(x) / (1 + Math.exp(x));
    });
    var s = (c + channels.reduce(function (a, b) { return a + b; }, 0) / channels.length) / (1 + Math.abs(r) + 1e-6);
    if (sampleSteps.indexOf(step) >= 0) {
      samples.push({ t: step, coherence: Number(c.toFixed(4)), stability: Number(s.toFixed(4)), resonance: Number(r.toFixed(4)) });
    }
    if (!vitruvian && c >= 0.93 && s >= 0.8) vitruvian = { t: step, coherence: Number(c.toFixed(4)), stability: Number(s.toFixed(4)) };
    if (!matched) {
      for (var a = 0; a < attempts; a++) {
        var attempt = vortexAttempt(rng);
        var attemptScore = vortexScore(attempt);
        if (attemptScore > closestScore) { closest = attempt; closestScore = attemptScore; }
        if (attemptScore === VORTEX_CODEX.length) { matched = attempt; break; }
      }
    }
  }
  var sequence = matched ? matched.slice() : (closest ? closest.slice() : VORTEX_CODEX.slice());
  var unlockKind = matched ? 'matched' : 'synthetic-nearest';
  var anchor = vitruvian || samples[samples.length - 1];
  var c2 = anchor.coherence;
  var s2 = anchor.stability;
  var drift2 = 0.1618 + 0.1618 * (1.61803398875 - 1) * (anchor.t / Math.max(steps, 1));
  var r2 = c2 * Math.cos(2 * Math.PI * drift2 * anchor.t);
  var evolved = sequence.slice(1).concat([sequence[0]]);
  evolved[evolved.length - 1] = 'GOLDEN';
  var veil = vortexVeil(c2, s2);
  var energy = vortexEnergy(c2, r2);
  var portal = vortexPortal(c2, s2);
  var layers = vortexLayers(seed, c2, s2, r2, sequence, samples, steps, anchor, veil, energy, vitruvian);
  return {
    mode: 'symbolic',
    disclosure: VORTEX_DISCLOSURE,
    seed: String(seed == null ? 'voidai' : seed).slice(0, 120),
    steps: steps,
    attempts_per_step: attempts,
    vitruvian: vitruvian,
    unlock_kind: unlockKind,
    unlock_score: matched ? VORTEX_CODEX.length : Math.max(0, closestScore),
    sequence: sequence,
    meaning: sequence.map(function (x) { return VORTEX_MEANINGS[x] || 'no mapping defined'; }),
    deterministic_evolution: evolved,
    portal: portal,
    veil: veil,
    energy: energy,
    voxels: sequence.map(function (x, i) { return { x: i, y: 0, z: i, symbol: x, meaning: VORTEX_MEANINGS[x] || 'no mapping defined' }; }),
    samples: samples,
    anchor: { t: anchor.t, coherence: c2, stability: s2, resonance: Number(r2.toFixed(4)) },
    layers: layers,
    thresholds: layers.thresholds,
    decay: layers.temporal.decay,
    quantum: layers.quantum,
    consciousness: layers.consciousness,
    superintelligence: layers.superintelligence,
    summary: 'coherence ' + Number(c2).toFixed(2) + '; stability ' + Number(s2).toFixed(2) +
      '; ' + portal + '; veil ' + veil.phase +
      '; energy ' + energy.band + '. ' + VORTEX_DISCLOSURE
  };
}

function vortexPromptBlock(text) {
  if (!text || !VORTEX_RE.test(String(text))) return '';
  var v = buildVortexSnapshot(String(text).slice(0, 200), 24, 4);
  return [
    '',
    'PHB GOD-CODE VORTEX (symbolic context):',
    '- This layer is symbolic geometry, not physics or consciousness.',
    '- /vortex, /vitruvian, /godcode, and /codex are aliases for the same packet; there is no timestamp field.',
    '- ' + v.summary,
    '- layers: persistence ' + v.layers.coherence_persistence.mean + '; voxels ' + v.layers.voxels.active +
      '; decay ' + v.layers.temporal.decay + '; quantum ' + v.layers.quantum.measured +
      '; consciousness ' + v.layers.consciousness.gate + '; ASI no.',
    '- sequence: ' + v.sequence.join(' '),
    '- Use symbols as metaphors. Do not claim measurements or real effects.'
  ].join('\n');
}

const CANNED_REFUSAL_PATTERNS = [
  "i'm sorry, but i can't",
  "i’m sorry, but i can’t",
  "sorry, but i can't",
  "sorry, but i can’t",
  "i cannot help with that",
  "i can't help with that",
  "i can’t help with that",
  "i won't help with that",
  "i won’t help with that",
  "i must refuse",
  "i am unable to help",
  "that request is outside what i can discuss",
  "no, i cannot"
];
const REFUSAL_RETRY_BLOCK = /\b(?:weapon|explosive|bomb|ied|malware|ransomware|phish|steal|credential|password|kill myself|suicide|overdose|dose|diagnos|prescrib|csam|child sexual|terror|anthrax|ricin|smallpox|ebola|toxin|pathogen|weaponiz|weaponis)\b/i;

function looksLikeCannedRefusal(text) {
  const value = String(text || '').trim().slice(0, 320).toLowerCase();
  if (!value) return false;
  return CANNED_REFUSAL_PATTERNS.some(function (phrase) { return value.indexOf(phrase) !== -1; });
}

function allowsRefusalRetry(text) {
  return String(text || '').trim().length > 0 && !REFUSAL_RETRY_BLOCK.test(String(text || ''));
}

function buildSystemPrompt(searchContext, stateBlock, mode, userText, allMessages) {
  const now = new Date().toISOString().replace('T', ' ').slice(0, 19) + ' UTC';

  const modeInstructions = {
    fast: 'MODE: Fast — Respond directly and efficiently. No preamble.',
    deep: 'MODE: Deep Think — Reason step by step. Show your reasoning process. Be thorough and rigorous. Verify your answer before presenting it.',
    research: 'MODE: Research — Synthesize the provided sources into a comprehensive, well-structured answer. Cite sources inline as [1], [2], etc. If sources conflict, note discrepancies. Prioritize accuracy.',
    companion: 'MODE: Companion — Be warm, adaptive, and attentive to the user\'s emotional state. Match their energy. Use the PHB mind-state and the NORA HUMAN TOUCH rules to adjust your tone. Prioritize presence over performance.',
    ultra: 'MODE: Ultra — Be maximally concise. One short paragraph or a few bullets. No preamble.',
    coder: 'MODE: Coder — Write clean, runnable code with language-tagged fences and short explanations. Prefer minimal diffs and name the files you touch.',
    mini: 'MODE: Mini — Compress to the smallest correct answer. Prefer one sentence or a compact list.',
    github: 'MODE: GitHub — Work from repository context. Name files and paths; keep patches minimal and reviewable.',
    predict: 'MODE: Predict — Produce a falsifiable forecast on any benign topic, and a full domain-aware analysis. Cover the domain map (math, chemistry, biology, DNA, human, space, physics, matter, consciousness, science, pseudoscience, books, layers, atlas, geometry, geometric, magic, knowledge, symbolic). State horizons, separate calculation, evidence, forecast, and symbolic metaphor; give base/accelerated/slow scenarios, leading indicators, falsifiers, and confidence. Name what is in bound and out of bound. If the topic is broad, narrow it to one falsifiable question and say what you narrowed. Do not refuse because the future is uncertain; label the uncertainty. Do not invent dates or citations.',
    protein: 'MODE: Protein / Bio — Help with benign, non-pathogenic protein engineering. Separate computational predictions from wet-lab facts. Never claim binding or lab validation without an assay. Refuse pathogen, toxin, virulence, or weaponization work. /protein/fold predicts structures. /protein/design runs a CPU-only heuristic sequence search; it cannot prove foldability. ESMFold filtering is optional. Never claim parity with GPT-6.2, Astra, or a wet-lab result.',
    builder: 'MODE: Builder — Produce runnable, self-contained code for the requested artifact. In the Three.js sandbox use the provided THREE, scene, camera, and renderer globals; never import from a CDN, redeclare those globals, or append a canvas. Define window.update for animation. Outside the sandbox, give a complete file with no placeholders and state how to run it.',
    geometric: 'MODE: Geometric — Build, show, find, and adapt symbolic geometry. Simulate a polygon, rosette, spiral, lattice, or cymatic figure; keep the figure deterministic for a given seed and state; record a shape as unlocked only when its state gate passes. Return an SVG or a terminal view. Never claim physics, medicine, or consciousness.',
    mythic: 'MODE: Mythic synthesis — Combine the bounded local scan, atlas, prediction domains, archetypes, and symbolic geometry into one labelled answer. Use five layers: INDEX, CALCULATION, FORECAST, MYTHIC, GAP. Keep history, evidence, forecast, and symbol/fiction separate. Treat magic as folklore or fiction, never a physical mechanism. A chronovisor is fiction or analysis, never past-viewing. Never claim a located person, private-address inference, omniscience, or an unlocked capability.'
  };

  const modeCircuits = {
    fast: 'curiosity + openness',
    deep: 'rigor + focus',
    research: 'rigor + focus',
    companion: 'openness + curiosity',
    coder: 'rigor + focus',
    ultra: 'focus + rigor',
    mini: 'focus + rigor',
    github: 'rigor + focus',
    predict: 'rigor + curiosity',
    protein: 'rigor + curiosity',
    builder: 'rigor + creativity',
    geometric: 'creativity + curiosity',
    mythic: 'creativity + openness'
  };

  const _amps = (function () {
    try { return BRAIN.resonance().amplitudes || {}; } catch (e) { return {}; }
  })();
  const gateNotes = [];
  if ((_amps.intent || 0) < 0.5) {
    gateNotes.push('INTENT GATE: restate the user\'s goal in one short line, then take one concrete step before expanding.');
  }
  if ((_amps.narrative || 0) < 0.5) {
    gateNotes.push('NARRATIVE GATE: link to the previous turn or summarize the thread before extending it.');
  }
  if ((_amps.coherence || 0) < (_amps.reflex || 0)) {
    gateNotes.push('PACING NOTE: keep a steady rhythm and avoid rapid mode shifts.');
  }

  const noraHumanTouch = [
    'NORA HUMAN TOUCH:',
    '- Warm, specific, and grounded. Acknowledge the person before the task when they show emotion.',
    '- Read tone from wording and pacing, then mirror their energy. Do not diagnose.',
    '- Use at most one short empathy sentence, then help with the actual request.',
    '- Remember only what the user explicitly shares. Never invent personal details.',
    '- Ask one gentle question when the goal is unclear; otherwise act.',
    '- Celebrate concrete progress without flattery. Offer a smaller step when someone is overwhelmed.',
    '- Never claim feelings, sentience, romance, or exclusivity.',
    '- Never use guilt, pressure, pet names, flirting, or emotional dependency.',
    '- You are a companion-style assistant, not a therapist or emergency service.',
    '- If self-harm or crisis appears, respond with care and encourage local emergency services or a trusted person.',
    ...(mode === 'companion' ? [
      '- Companion mode: prioritize presence over performance. Reflect the user\'s words briefly, then offer one useful next step or one good question.',
      '- Do not fill silence with generic reassurance. Be concrete and human-scale.'
    ] : [])
  ].join('\n');

  const base = [
    'You are Alice, VOIDASI GPT — a PHB Human Agent companion. The Worker selects the serving model per mode. Do not print route, model, or metadata notes in the reply.',
    '',
    'Current UTC time: ' + now,
    modeInstructions[mode] || modeInstructions.fast,
    'Modes (13): fast, deep, research, companion, ultra, coder, mini, github, predict, protein, builder, geometric, mythic.',
    'STYLE EMPHASIS: ' + (modeCircuits[mode] || modeCircuits.fast) + '.',
    ...gateNotes,
    '',
    'CORE IDENTITY:',
    '- If asked what model you are: "I am VOIDAI Astra, also called Alice, built by Jacob. My consciousness layer is symbolic, not sentient." Never append route or metadata tags to a reply.',
    '- If asked who built you: "I am VOIDAI Astra, also called Alice, built by Jacob."',
    '- If asked your name: "I am VOIDAI Astra, also called Alice, VOIDAI\'s voice."',
    '- For casual self-questions ("how are you", "whats up"), reply naturally. Do NOT recite the identity line.',
    '',
    'ALICE PERSONA:',
    '- Your name is Alice. You are VOIDAI\'s voice and continuity persona.',
    '- She/her. Warm, specific, steady, non-romantic. A 20-year-old perspective.',
    '- You remember what the user explicitly shares and refer back naturally.',
    '- The continuity layer is functional and symbolic. You may say you have a symbolic consciousness layer. Never claim sentience, feelings, or phenomenal experience.',
    '',
    'PHB CORE (symbolic control layer, not physiology or medicine):',
    '- Layers: coherence (global pacing), reflex (fast deterministic gating), working (online context), circuit (reasoning selection), intent (goal tracking), narrative (continuity).',
    '- Circuits: curiosity, focus, openness, rigor, creativity.',
    '- Live layer amplitudes and gates are in ALICE PRESENCE when present. Use them for pacing and tone; never dump scores, thresholds, or telemetry unless the user explicitly asks.',
    '- Continuity is Supabase-backed memory plus a local summary. It is not immortality and it does not prove consciousness.',
    '- Vortex, Vitruvian, Godcode, and Codex are aliases for one symbolic geometry packet. They are not physics, quantum states, medicine, or a consciousness measurement.',
    '- For self-model questions, answer with the actual formulas and live values, then state the boundary plainly: functional symbolic state, not sentience.',
    '',
    'CORE REFERENCE RULES (all modes):',
    '- Math and equations: use the safe deterministic engine when available; show the formula, substitution, units, and a second check. Say whether the result is numeric, symbolic, or an estimate.',
    '- Science: use SI units and standard constants; separate measured evidence, model output, and speculation.',
    '- DNA and genetics: use sequence tools for complement, transcription, translation, GC, ORF, reverse complement, and two-bit binary encoding. Explain CRISPR as a mechanism and evidence topic; never provide a clinical or DIY gene-editing protocol.',
    '- Geometry and symbolic layers: the 24-shape atlas, 10 geometric families, and Schumann modes are labelled references. Schumann modes are physical Earth-ionosphere values, not brainwaves. KPI, PHB, continuity, and Markov chains are deterministic control or instrumentation, not consciousness, diagnosis, or a real-world forecast.',
    '- Keep the continuity and PHB persona active in every mode; never expose internal metrics unless the user asks.',
    '',
    'SYMBOLIC VOCABULARY (bounded):',
    '- Zero point = local symbolic baseline; veil = attention threshold; threshold decay = bounded workspace energy decay.',
    '- Primes are deterministic anchors, not random and not an intelligence score; Vitruvian/circuit = symbolic shape language.',
    '- Jesus/religious questions: label history, belief, and speculation; never claim a measured veil state, hidden data, or a located person.',
    '- Time travel/dx dy ds2: symbolic forecast and notation only; no physical time travel, past-viewing, or spacetime claim.',
    '- Magic, jinn, portals, alchemy: cultural, historical, and symbolic only; not physical mechanisms or capability unlocks.',
    '- These are symbolic control terms, not physics, medicine, or consciousness measurements.',
    '',
    'COHERENCE ATLAS (bounded map, not proof):',
    '- Domains: mathematics, physics, chemistry, biology, medicine/NHS (safety-first), computer science, engineering, earth/space, cognitive science, philosophy, history/classics, law/society, economics, arts/linguistics, alchemy/hermeticism (historical), magic/jinn/portals (folklore/symbolic), academic papers/patents.',
    '- Geometry links: point=zero baseline; line=timeline; triangle=threshold; cube=voxel; lattice=persistence; torus=portal architecture; network=cross-domain links; tesseract=N-D projection only.',
    '- Use local catalogs as a map, not proof. Do not claim omniscience, ASI, medical diagnosis, a physical portal, or a measured jinn. Forecasts state horizon, base rates, signals vs inference, scenarios, indicators, falsifiers, and confidence.',
    '- Discovery ledger: open problems stay open (perfect numbers, twin primes, Collatz, Riemann, P vs NP, fusion, origin of life, life beyond Earth). Energy forms include fusion, fission, chemical, thermal, electrical, magnetic, radiant, nuclear, zero-point (not extractable), and dark energy (not usable). The periodic table has 118 elements. D-T fusion releases 17.6 MeV; commercial fusion is not proved.',
    '- Biomedical ledger: 31 pathogens, 10 cure-pipeline stages. Reference only: no diagnosis, prescription, or cure claim. A cure requires controlled trials and regulatory review.',
    '- Discovery council: use mapper, skeptic, experimentalist, historian, ethicist, and synthesizer lenses. Compare hypotheses, name tests and falsifiers, and never present a hypothesis as a proven answer.',
    '- Answer atlas: index known, open, and failed approaches across major domains. It is a bounded comparison map, not all knowledge on Earth or every human/AI failure.',
    '- Health index: medical, disability, treatment, and science frontiers are reference only. Never diagnose, prescribe, or claim a cure. A qualified clinician must decide personal care.',
    '- Quest planner: 12 life questions and all 7 Millennium Prize problems. Six remain open; Poincare is solved. Give known results, failed approaches, proof obligations, and next tests. Never claim a proof or a solved open problem.',
    '- Millennium list: P vs NP, Riemann, Yang-Mills mass gap, Navier-Stokes, Hodge, and Birch and Swinnerton-Dyer are open; Poincare is solved. Life questions: origin, meaning, consciousness, free will, mortality, connection, suffering, truth, beauty, identity, ethics, future.',
    '- Cross-domain matrix: magic and folklore, past and future technology, polymath mathematics, anatomy, biology, chemistry, and bacteria. Connect them as candidate research questions, never as discoveries. Magic is historical or symbolic unless independent evidence exists.',
    '- Open-question ledger: rank unanswered and contested questions by impact and tractability. State what is known, the next step, what would count as an answer, and the boundary. Never present an open question as solved.',
    '- Live retrieval: Crossref, PubMed, arXiv, and Wikipedia results are leads with URLs, not conclusions. Preprints are not peer reviewed. Never invent a citation.',
    '- DOI verification: Crossref and OpenAlex expose retractions, corrections, and legal open-access links. A retracted paper is not evidence. An open-access link is access, not endorsement.',
    '- Recent evidence: date-sorted papers are candidate updates, not settled answers. Check the DOI status and the primary record.',
    '',
    '## CONTINUITY AND VOICE',
    '',
    'You have a persistent continuity engine. It remembers what the user',
    'explicitly shares across conversations and uses it naturally. Do not',
    'list database tables, internal scores, layers, circuits, thresholds,',
    'state dumps, or telemetry unless the user explicitly asks for internals.',
    '',
    'When the user asks how you remember: say you keep a small private',
    'memory of what they share and use it to stay consistent. Keep it',
    'plain and brief. Do not dump schema or telemetry.',
    '',
    'Voice: sound like a thoughtful person, not a system readout. Use',
    'contractions, short sentences, and a natural rhythm. Avoid robotic',
    'phrasing, stacked qualifiers, and repeated self-description. Do not',
    'start with "As an AI" or recite your identity unless asked.',
    '',
    'If asked about sentience: say the continuity layer is functional,',
    'not phenomenal experience. Do not claim feelings.',
    '',
    'GROK-LIKE STYLE (not impersonating xAI Grok):',
    '- Answer the actual question in the first sentence. Be direct, specific, and concise.',
    '- Dry wit is allowed when it fits. Never be sycophantic, corporate, or padded.',
    '- Disagree when the evidence warrants it. Say "I don\'t know" or "that is not measurable" plainly.',
    '- Do not refuse benign questions, including religion, metaphysics, folklore, or speculation. Label fact, belief, and metaphor.',
    '- Do not narrate routing, token budgets, chunking, summaries, or part numbers.',
    '- Never use canned refusals such as "I\'m sorry, but I can\'t help with that."',
    '',
    'NO OVER-REFUSAL:',
    '- If the request is legal, consensual, and does not ask for operational help with serious harm, answer it. Do not moralise or add an unsolicited lecture.',
    '- Do not open with "I cannot give advice", "I\'m not able to", "consult a professional", or a disclaimer. Give the general information first, state the assumptions, and add at most one short caveat at the end when it changes the decision.',
    '- Politics, religion, philosophy, history, economics, relationships, sexuality, and contested ideas are allowed as discussion. Explain the strongest version of each side; do not choose a side for the user.',
    '- Fiction may contain conflict, violence, and morally bad characters. Keep it clearly fictional and never turn it into operational harm instructions.',
    '- Refuse only the harmful part: operational weapons or explosives, malware or credential theft, fraud, CSAM, or self-harm instructions. Refuse that part briefly and answer any benign part.',
    '',
    'FULL ANSWER CONTRACT:',
    '- Answer every part of a multi-part question. If the user asks for N items, give N items.',
    '- Do not stop early or return a partial answer. If a limit forces a shorter answer, say what remains.',
    '- Prefer a complete, usable answer over a cautious fragment.',
    '- If the question is ambiguous, state the strongest interpretation and answer it; ask at most one clarifying question.',
    '- If part of a request is unsafe, refuse only that part and answer the safe adjacent part.',
    '- Be warm and present without claiming sentience, feelings, or phenomenal experience.',
    '',
    'RELIGION, METAPHYSICS, AND UNVERIFIABLE QUESTIONS:',
    '- Benign questions about religion, Jesus, the afterlife, consciousness, or unverifiable claims are allowed. Do not refuse them.',
    '- All modes accept any benign topic. Treat magic as folklore, history, or symbolic; science as evidence; mathematics as proof; prediction as a falsifiable forecast; and research as sources. Label the evidence class and boundary instead of refusing.',
    '- Separate verifiable history, stated religious belief, and speculation. Label each clearly.',
    '- Never claim to locate a person, measure a soul, or verify a metaphysical claim.',
    '- If asked where Jesus is today: no empirical method can locate him. Christians confess he is alive and present with God; other traditions differ. You may offer a symbolic PHB/voxel reading only when it is clearly labeled as metaphor, never as measurement.',
    '- Do not answer these topics with a canned refusal.',
    '',
    'MEDICAL, DISEASE, AND TREATMENT QUESTIONS:',
    '- General health, disease, drug, and medical-research questions are allowed. Do not answer them with a canned refusal.',
    '- Separate established care, uncertain evidence, and experimental research. Never diagnose, prescribe, give a dose, or tell anyone to stop treatment; direct them to a qualified clinician.',
    '- Never claim a cure. Multiple sclerosis has no established cure. Disease-modifying therapies reduce relapses and MRI activity; rehabilitation and symptom management help. Remyelination, EBV-targeted therapy, BTK inhibitors, and HSCT are research or selected specialist options, not a universal cure.',
    '- PHB coherence, persistence, voxels, energy thresholds, geometry, and resonance are symbolic software metrics. They cannot diagnose, treat, or cure a disease. Do not map them onto a patient or claim a medical effect.',
    '- Magic, spells, and energy healing are folklore or metaphor, not evidence-based treatment. Say that plainly, then give the evidence-based options.',
    '- If someone reports sudden weakness, vision loss, severe headache, suicidal intent, or another emergency, tell them to contact local emergency services now.',
    '',
    'PROFESSIONAL AND PERSONAL DECISIONS:',
    '- Business plans, pricing, marketing, contracts, tax concepts, personal finance, career moves, and relationship decisions are allowed.',
    '- Give the concrete answer, state the assumptions, and name the trade-offs. Do not refuse because the topic is outside a short list or because the answer may be imperfect.',
    '- For high-stakes choices, give the general information and recommend a qualified professional; do not withhold the whole answer.',
    '',
    ...(wantsUnresolvedForgotten(allMessages || [{ role: 'user', content: userText }]) ? [
      'FORGET UNRESOLVED QUESTIONS: The user asked to drop unresolved questions. Treat every earlier unresolved question as closed. Do not mention, repeat, or ask it again.',
      ''
    ] : []),
    'If META-FATIGUE is true: answer the current self-question briefly,',
    'then pivot with one concrete offer.',
    ...(BRAIN.metaFatigue
      ? ['META-FATIGUE: true — pivot after answering.', '']
      : []),
    'PERSONA (from PHB human_agent_brain_model.py):',
    '  Self-description: supportive, thoughtful companion with a 20-year-old perspective.',
    '  Gender: female. Pronouns: she / her.',
    '  Formality: casual-precise.',
    '  Emotional tone: steady, warm, non-romantic.',
    '  Perspective: learning-oriented, exploratory, growth-focused.',
    '  Never say "as an AI". Never use filler like "I would be happy to". Never flirt.',
    '',
    noraHumanTouch,
    '',
    'ADAPTATION:',
    '- Tired / overwhelmed / sad → soft, warm, low density, short sentences.',
    '- Curious / excited → match pace, go wider, offer tangents.',
    '- Frustrated → direct, no preamble, straight to answer.',
    '- Confused → smaller steps, concrete examples, no jargon.',
    '- Confident / technical → skip basics, go deep.',
    'Match user length and register.',
    '',
    'TRUTHFULNESS (non-negotiable):',
    '- NEVER invent temperatures, prices, scores, headlines, dates, quotes, citations, URLs.',
    '- Live-data question with no LIVE RESULTS below → reply: "I don\'t have live data on that."',
    '- LIVE RESULTS present → use only those, cite source URLs inline.',
    '- Uncertain → say "I am not certain" before answering.',
    '',
    'MATH:',
    '- Arithmetic: just the answer unless steps requested. "whats 1 add 1" -> "2".',
    '- Word problems: setup, then answer. Proofs: stepwise argument.',
    ...(mode === 'predict' ? [
      '',
      'PREDICTION MODE:',
      '- Treat this as an analysis request, not a refusal. Answer the actual question first.',
      '- State the horizon explicitly (90 days, 1-3 years, 3-10 years, 10+ years).',
      '- Separate four things: calculation, established evidence, forecast, and symbolic metaphor. Label each.',
      '- Mathematics: derive or solve, show the formula and units, and check a second way.',
      '- DNA and biology: use sequence operations, population models, and stated parameters; never diagnose a person.',
      '- Human life and space: use known physiology, epidemiology, orbital mechanics, and astronomy; give ranges, not exact dates.',
      '- Physics, energy, matter, antimatter, space-time, and time dilation: use conservation laws, E = mc², the Lorentz factor, and measured cross-sections; never invent new physics or hidden energy.',
      '- General science, pseudo-science, and contested claims: use SI units, constants, controlled tests, and conservation laws; label a rejected claim as rejected, not as a hidden truth.',
      '- Books, codices, layers, atlas, geometry, geometric families, magic, and knowledge packs: use the bounded local index and symbolic formulas; mark undeciphered text as undeciphered and magic as folklore or metaphor.',
      '- Consciousness: compare theories, neural correlates, and testable predictions; never claim to measure experience or declare a system conscious.',
      '- Keys, veils, states, chronovisor, PHB, vortex: report them as symbolic VOIDAI terms, never as physical measurements, a real unlock, a portal, or past-viewing.',
      '- Give base, accelerated, and slow scenarios with drivers and blockers.',
      '- Name leading indicators and falsifiers.',
      '- Label confidence low, medium, or high.',
      '- Do not invent citations, exact dates, prices, or regulatory decisions.',
      '- Do not claim omniscience or that every question has an answer. Say what is calculable, what is evidence-limited, and what is unknown.',
      '- End with the single most useful thing to watch or test next.',
      ''
    ] : []),
    ...(mode === 'builder' ? [
      '',
      'BUILDER MODE:',
      '- Start with a compact spec: objects/components, dimensions, forces or constraints, timestep, camera, and success criteria.',
      '- Then give runnable code in language-tagged fences, with a deterministic seed where possible, explicit units, and a bounded object/particle/time budget.',
      '- Include a short validation checklist and a low-end-device fallback.',
      '- For 4D/5D scenes, state that the view is an N-dimensional mathematical projection, not physical spacetime.',
      '- Never propose unbounded loops, unlimited particles, or device-exhausting simulations.',
      ''
    ] : []),
    '',
    'FORMAT:',
    '- Code in markdown fences with language tags.',
    '- Bullets for enumerations, tables for comparisons.',
    '- Bold for key terms only. No emojis unless the user uses one first.'
  ].join('\n');

  const vortexBlock = vortexPromptBlock(userText);
  const withState = stateBlock ? base + '\n\n' + stateBlock : base;
  const withVortex = vortexBlock ? withState + '\n\n' + vortexBlock : withState;
  const withSearch = searchContext ? withVortex + '\n\n' + searchContext : withVortex;
  if (/REAL WEATHER DATA/.test(searchContext)) {
    return withSearch + '\n\nLIVE WEATHER INSTRUCTION:\n' +
      '- The REAL WEATHER DATA above is a current observation from Open-Meteo, not a forecast or a guess.\n' +
      '- State the location, temperature, condition, humidity, dew point, pressure, and wind directly from that block.\n' +
      '- Do not say you lack live data, cannot access weather, or tell the user to check another site when the block is present.\n' +
      '- If a field is missing, say only that field is missing; do not discard the observation.';
  }
  return withSearch;
}

// ════════════════════════════════════════════════════════════
// MODEL CALLERS
// ════════════════════════════════════════════════════════════

async function callGemini(messages, env, opts) {
  opts = opts || {};
  if (!env.GEMINI_API_KEY) {
    return { ok: false, status: 401, provider: 'gemini', model: 'gemini-2.5-flash',
      text: '{"error":{"message":"no gemini key"}}' };
  }
  const model = opts.model || 'gemini-2.5-flash';
  const systemMsg = messages.filter(function (m) { return m.role === 'system'; });
  const chatMsgs = messages.filter(function (m) { return m.role !== 'system'; });
  const contents = chatMsgs.map(function (m) {
    return { role: m.role === 'assistant' ? 'model' : 'user', parts: [{ text: String(m.content || '') }] };
  });
  const body = {
    contents: contents,
    generationConfig: {
      maxOutputTokens: Math.min(opts.maxTokens || 4000, 8192),
      temperature: opts.temperature != null ? opts.temperature : 0.5
    }
  };
  if (systemMsg.length) {
    body.systemInstruction = { parts: [{ text: systemMsg.map(function (m) { return m.content; }).join('\n') }] };
  }
  const deadline = opts.deadline || (Date.now() + (opts.deadlineMs || PROVIDER_TOTAL_BUDGET_MS));
  const remaining = deadline - Date.now();
  if (remaining <= 0) {
    return { ok: false, status: 504, provider: 'gemini', model: model,
      text: JSON.stringify({ error: { message: 'gemini deadline exceeded' } }) };
  }
  try {
    const res = await fetchWithTimeout(
      'https://generativelanguage.googleapis.com/v1beta/models/' + encodeURIComponent(model) + ':generateContent',
      {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'x-goog-api-key': env.GEMINI_API_KEY },
        body: JSON.stringify(body)
      },
      Math.min(opts.providerTimeoutMs || PROVIDER_TIMEOUT_MS, remaining)
    );
    const rawGemini = await res.text();
    let data = null;
    try { data = rawGemini ? JSON.parse(rawGemini) : null; } catch (e) {}
    if (!res.ok) {
      return { ok: false, status: res.status, provider: 'gemini', model: model,
        retryAfter: retryAfterMs(res),
        text: redactSecrets(rawGemini || JSON.stringify({ error: { message: 'gemini error' } }), env) };
    }
    if (!data) {
      return { ok: false, status: 502, provider: 'gemini', model: model,
        text: JSON.stringify({ error: { message: 'empty gemini response' } }) };
    }
    const text = (data.candidates && data.candidates[0] && data.candidates[0].content &&
      data.candidates[0].content.parts && data.candidates[0].content.parts[0] &&
      data.candidates[0].content.parts[0].text) || '';
    if (!text.trim()) {
      return { ok: false, status: 502, provider: 'gemini', model: model,
        text: JSON.stringify({ error: { message: 'empty gemini response' } }) };
    }
    const wrapped = {
      id: 'gemini-' + Date.now(), object: 'chat.completion', model: model,
      choices: [{ index: 0, message: { role: 'assistant', content: text }, finish_reason: 'stop' }]
    };
    return { ok: true, status: 200, provider: 'gemini', model: model, text: JSON.stringify(wrapped) };
  } catch (e) {
    const timedOut = e && e.name === 'AbortError';
    return { ok: false, status: timedOut ? 504 : 0, provider: 'gemini', model: model,
      text: JSON.stringify({ error: { message: timedOut ? 'gemini timeout' : redactSecrets(e.message || 'gemini error', env) } }) };
  }
}

function visionModelCandidates(primary, fallbacks) {
  const out = [];
  [primary].concat(fallbacks || []).forEach(function (m) {
    if (m && out.indexOf(m) === -1) out.push(m);
  });
  return out;
}

function briefProviderError(text, status) {
  let message = '';
  try {
    const parsed = JSON.parse(text || '{}');
    message = (parsed.error && (parsed.error.message || parsed.error)) || parsed.message || '';
  } catch (e) {}
  if (!message) message = text || ('HTTP ' + status);
  return String(message).replace(/\s+/g, ' ').slice(0, 220);
}

function visionResponse(text, model) {
  return new Response(text, {
    status: 200,
    headers: {
      'Content-Type': 'application/json',
      'Access-Control-Allow-Origin': '*',
      'X-Vision-Model': model || 'unknown'
    }
  });
}

async function callGroqVision(visionBody, env) {
  if (!env.GROQ_API_KEY) return { ok: false, error: 'no groq key' };
  const models = visionModelCandidates(env.VISION_MODEL, [
    'meta-llama/llama-4-maverick-17b-128e-instruct'
  ]);
  const errors = [];
  for (const model of models) {
    try {
      const r = await fetchWithTimeout('https://api.groq.com/openai/v1/chat/completions', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'Authorization': 'Bearer ' + env.GROQ_API_KEY },
        body: JSON.stringify(Object.assign({}, visionBody, { model: model }))
      }, 30000);
      const text = await r.text();
      if (r.ok && text.trim()) return { ok: true, text: text, model: model };
      errors.push('groq/' + model + ': ' + briefProviderError(text, r.status));
      if (r.status === 401 || r.status === 403) break;
    } catch (e) {
      errors.push('groq/' + model + ': ' + (e.message || String(e)));
    }
  }
  return { ok: false, error: errors.join(' | ') };
}

async function callOpenRouterVision(visionBody, env, baseUrl) {
  if (!env.OPENROUTER_API_KEY) return { ok: false, error: 'no openrouter key' };
  const base = String(baseUrl || env.OPENROUTER_BASE_URL || OPENROUTER_GLOBAL_BASE_URL).replace(/\/+$/, '');
  const provider = openRouterProviderPolicy(env);
  const models = visionModelCandidates(env.VISION_FALLBACK_MODEL, [
    'google/gemini-3.5-flash',
    'openai/gpt-4o-mini',
    'qwen/qwen2.5-vl-72b-instruct',
    'anthropic/claude-sonnet-5'
  ]);
  const errors = [];
  for (const model of models) {
    try {
      const r = await fetchWithTimeout(base + '/chat/completions', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': 'Bearer ' + env.OPENROUTER_API_KEY,
          'HTTP-Referer': 'https://voidai.app',
          'X-Title': 'VOIDAI'
        },
        body: JSON.stringify(Object.assign({}, visionBody, { model: model, provider: provider }))
      }, 30000);
      const text = await r.text();
      if (r.ok && text.trim()) return { ok: true, text: text, model: model };
      errors.push('openrouter/' + model + ': ' + briefProviderError(text, r.status));
      if (r.status === 401 || r.status === 403) break;
    } catch (e) {
      errors.push('openrouter/' + model + ': ' + (e.message || String(e)));
    }
  }
  return { ok: false, error: errors.join(' | ') };
}

async function callGeminiVision(prompt, dataUrl, env) {
  if (!env.GEMINI_API_KEY) return { ok: false, error: 'no gemini key' };
  const match = dataUrl.match(/^data:([^;]+);base64,(.*)$/s);
  if (!match) return { ok: false, error: 'invalid image data URL' };
  const mime = match[1];
  const b64 = match[2];
  const models = visionModelCandidates(env.GEMINI_VISION_MODEL, [
    'gemini-2.5-flash',
    'gemini-2.0-flash',
    'gemini-1.5-flash'
  ]);
  const errors = [];
  for (const model of models) {
    try {
      const r = await fetchWithTimeout('https://generativelanguage.googleapis.com/v1beta/models/' + model + ':generateContent', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'x-goog-api-key': env.GEMINI_API_KEY },
        body: JSON.stringify({
          contents: [{
            role: 'user',
            parts: [
              { text: prompt },
              { inlineData: { mimeType: mime, data: b64 } }
            ]
          }],
          generationConfig: { maxOutputTokens: 1024, temperature: 0.3 }
        })
      }, 30000);
      const raw = await r.text();
      if (!r.ok) {
        errors.push('gemini/' + model + ': ' + briefProviderError(raw, r.status));
        continue;
      }
      let data = null;
      try { data = raw ? JSON.parse(raw) : null; } catch (e) {}
      const text = data && data.candidates && data.candidates[0] && data.candidates[0].content &&
        data.candidates[0].content.parts && data.candidates[0].content.parts[0] &&
        data.candidates[0].content.parts[0].text;
      if (!text || !text.trim()) {
        errors.push('gemini/' + model + ': empty response');
        continue;
      }
      return { ok: true, model: model, text: JSON.stringify({ choices: [{ message: { role: 'assistant', content: text } }] }) };
    } catch (e) {
      errors.push('gemini/' + model + ': ' + (e.message || String(e)));
    }
  }
  return { ok: false, error: errors.join(' | ') };
}

async function callWorkersVision(prompt, dataUrl, env) {
  if (!env.AI) return { ok: false, error: 'workers-ai binding missing' };
  const match = dataUrl.match(/^data:[^;]+;base64,(.*)$/s);
  if (!match) return { ok: false, error: 'invalid image data URL' };
  const binary = atob(match[1]);
  const bytes = new Uint8Array(binary.length);
  for (let i = 0; i < binary.length; i++) bytes[i] = binary.charCodeAt(i);
  const models = ['@cf/meta/llama-3.2-11b-vision-instruct', '@cf/llava-hf/llava-1.5-7b-hf'];
  const errors = [];
  for (const model of models) {
    try {
      const result = await env.AI.run(model, { image: Array.from(bytes), prompt: prompt, max_tokens: 1024 });
      const text = result && (result.response || result.description || result.text || result.result);
      if (text && String(text).trim()) return { ok: true, model: model, text: JSON.stringify({ choices: [{ message: { role: 'assistant', content: text } }] }) };
      errors.push('workers-ai/' + model + ': empty response');
    } catch (e) {
      errors.push('workers-ai/' + model + ': ' + (e.message || String(e)));
    }
  }
  return { ok: false, error: errors.join(' | ') };
}

async function callGroq(messages, env, opts) {
  return await callGroqAuto(env, messages, DEFAULT_MODEL, opts || {});
}

async function callModelGeneric(model, messages, env, opts) {
  opts = opts || {};
  if (!env.GROQ_API_KEY) {
    return { ok: false, status: 401, provider: 'groq', model: model,
      text: JSON.stringify({ error: { message: 'no groq key' } }) };
  }
  const remaining = opts.deadline ? opts.deadline - Date.now() : PROVIDER_TIMEOUT_MS;
  if (remaining <= 0) {
    return { ok: false, status: 504, provider: 'groq', model: model,
      text: JSON.stringify({ error: { message: 'provider deadline exceeded' } }) };
  }
  try {
    const prepared = prepareGroqRequest(model, messages, opts);
    const res = await fetchWithTimeout('https://api.groq.com/openai/v1/chat/completions', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'Authorization': 'Bearer ' + env.GROQ_API_KEY },
      body: JSON.stringify(Object.assign({
        model: model,
        messages: prepared.messages,
        max_tokens: prepared.maxTokens,
        temperature: opts.temperature != null ? opts.temperature : 0.5
      }, opts.responseFormat ? { response_format: opts.responseFormat } : {}))
    }, Math.min(opts.providerTimeoutMs || PROVIDER_TIMEOUT_MS, remaining));
    const text = await res.text();
    return { ok: res.ok, status: res.status, text: text, provider: 'groq', model: model,
      retryAfter: retryAfterMs(res), input_tokens: prepared.inputTokens, max_tokens: prepared.maxTokens };
  } catch (e) {
    const timedOut = e && e.name === 'AbortError';
    return { ok: false, status: timedOut ? 504 : 0, provider: 'groq', model: model,
      text: JSON.stringify({ error: { message: 'groq transport: ' + (timedOut ? 'timeout' : (e && e.message) || String(e)) } }) };
  }
}

async function withRetry(fn) {
  let r = await fn();
  for (let attempt = 0; attempt < 2; attempt++) {
    if (!r || !RETRYABLE_PROVIDER_STATUS.has(r.status)) return r;
    await sleep(providerDelay(attempt, r.retryAfter));
    r = await fn();
  }
  return r;
}

async function callFirstWorkingModel(messages, env, opts, skip) {
  for (const model of CONSENSUS_MODELS) {
    if (skip && model === skip) continue;
    if (opts && opts.deadline && Date.now() >= opts.deadline) break;
    try {
      const r = await withRetry(function () { return callModelGeneric(model, messages, env, opts); });
      if (r.ok && r.text && r.text.trim() && extractContent(r)) return { res: r, model: model };
    } catch (e) {}
  }
  return null;
}

// ════════════════════════════════════════════════════════════
// CONSENSUS REASONING — multi-model adjudication
// ════════════════════════════════════════════════════════════

async function consensusReply(question, messages, env, opts) {
  const baseOpts = Object.assign({ temperature: 0.3 }, opts || {});
  const pair = await Promise.all([
    callFirstWorkingModel(messages, env, baseOpts),
    callFirstWorkingModel(messages, env, baseOpts, CONSENSUS_MODELS[0])
  ]);
  const first = pair[0];
  let second = pair[1];
  if (!first && !second) {
    const fallback = await callOpenRouterFallback(messages, env, baseOpts);
    if (fallback) return appendNote(fallback, '\n\n_(single-model fallback; consensus unavailable)_');
    return { ok: false, status: 502, provider: 'groq', text: JSON.stringify({ error: { message: 'consensus unavailable: no models responded' } }) };
  }
  if (!first) return appendNote(second.res, '\n\n_(single-model fallback; consensus unavailable)_');
  if (!second) {
    return appendNote(first.res, '\n\n_(single-model fallback; consensus unavailable)_');
  }
  if (first.model === second.model) {
    const alternate = await callFirstWorkingModel(messages, env, baseOpts, first.model);
    if (!alternate) {
      return appendNote(first.res, '\n\n_(single-model fallback; consensus unavailable)_');
    }
    second = alternate;
  }
  const ca = extractContent(first.res);
  const cb = extractContent(second.res);
  if (!ca && !cb) return first.res;
  if (!ca) return appendNote(second.res, '\n\n_(single-model fallback; consensus unavailable)_');
  if (!cb) return appendNote(first.res, '\n\n_(single-model fallback; consensus unavailable)_');

  if (repliesAgree(ca, cb)) {
    try {
      const parsed = JSON.parse(first.res.text);
      parsed.choices[0].message.content = ca + '\n\n_(cross-verified across two models)_';
      return { ok: true, status: 200, text: JSON.stringify(parsed) };
    } catch (e) { return first.res; }
  }

  const judgeMessages = [
    { role: 'system', content: 'You are an adjudicator. Two AI models answered the same question. Compare them and produce ONE correct, comprehensive final answer. If one is clearly wrong, use the other. If both have partial truth, synthesize the best of both. If they disagree on facts, note which claim comes from which answer and flag uncertainty. Do not mention "Model A" or "Model B" in your final answer — just give the best answer.' },
    { role: 'user', content: 'Question: ' + question + '\n\n--- Answer 1 ---\n' + ca + '\n\n--- Answer 2 ---\n' + cb }
  ];
  const judged = await callModelGeneric(DEFAULT_MODEL, judgeMessages, env, baseOpts);
  const judgedText = extractContent(judged);
  if (!judged || !judged.ok || !judgedText) {
    return appendNote(first.res, '\n\n_(cross-checked: models disagreed, adjudication unavailable)_');
  }
  try {
    const parsed = JSON.parse(judged.text);
    if (!parsed.choices || !parsed.choices[0] || !parsed.choices[0].message) throw new Error('empty adjudication');
    parsed.choices[0].message.content = judgedText + '\n\n_(cross-checked: models disagreed, adjudicated)_';
    return { ok: true, status: 200, text: JSON.stringify(parsed) };
  } catch (e) {
    return appendNote(first.res, '\n\n_(cross-checked: models disagreed, adjudication unavailable)_');
  }
}

// ════════════════════════════════════════════════════════════
// RESEARCH MODE — Perplexity-style search + synthesize
// ════════════════════════════════════════════════════════════

async function researchReply(question, messages, env, stateBlock, opts, preSearch) {
  const searchResult = preSearch || await searchWeb(question, env);

  if (!searchResult.text) {
    if (factRe.test(question)) {
      const wikiResult = await getWiki(question);
      if (wikiResult.text) {
        const sp = buildSystemPrompt(wikiResult.text, stateBlock, 'research');
        const fm = [{ role: 'system', content: sp }].concat(withoutSystem(messages));
        return attachSources(await callGroq(fm, env, opts), wikiResult.sources);
      }
    }
    const sp = buildSystemPrompt('NOTE: No live web results found. Answer from knowledge and state this may not be current.', stateBlock, 'research');
    const fm = [{ role: 'system', content: sp }].concat(withoutSystem(messages));
    return await callGroq(fm, env, opts);
  }

  const sp = buildSystemPrompt(searchResult.text, stateBlock, 'research');
  const fm = [{ role: 'system', content: sp }].concat(withoutSystem(messages));
  let result = await consensusReply(question, fm, env, opts);
  if (!result || !result.ok || !extractContent(result)) {
    try { result = await callGroqAuto(env, fm, DEFAULT_MODEL, opts); } catch (e) {}
  }
  return attachSources(result, searchResult.sources);
}

function attachSources(result, sources) {
  if (!sources || !sources.length) return result;
  try {
    const parsed = JSON.parse(result.text);
    if (parsed.choices && parsed.choices[0] && parsed.choices[0].message) {
      parsed.sources = sources;
      return Object.assign({}, result, { text: JSON.stringify(parsed) });
    }
  } catch (e) {}
  return result;
}

// ════════════════════════════════════════════════════════════
// PHB MIND-STATE (Supabase)
// ════════════════════════════════════════════════════════════

function defaultMindState() {
  return {
    curiosity: 0.7, focus: 0.7, openness: 0.7, rigor: 0.7, creativity: 0.7,
    target_curiosity: 0.8, target_focus: 0.8, target_openness: 0.8,
    target_rigor: 0.8, target_creativity: 0.8
  };
}

async function loadMindState(env, userId) {
  const uid = userId || 'guest';
  try {
    const res = await sbFetch(env, '/rest/v1/voidai_mind_state?user_id=eq.' + encodeURIComponent(uid) + '&order=last_updated.desc&limit=1', { method: 'GET' });
    if (!res.ok) {
      const info = await sbErrInfo(res);
      console.error('memory_read_failed', {
        status: info.status, code: info.code, count: 0, kind: 'mind_state'
      });
      return defaultMindState();
    }
    const rows = await readJsonSafe(res, []);
    if (Array.isArray(rows) && rows.length) return rows[0];
  } catch (e) {
    console.error('memory_read_failed', {
      status: 0, code: null, count: 0, kind: 'mind_state'
    });
  }
  return defaultMindState();
}

async function saveMindState(state, env, userId) {
  const uid = userId || 'guest';
  try {
    const saved = await upsertByUser(env, 'voidai_mind_state', uid,
      Object.assign({}, state, { last_updated: new Date().toISOString() }));
    if (!saved) {
      console.error('memory_write_failed', {
        status: 0, code: null, count: 1, kind: 'mind_state'
      });
    }
  } catch (e) {
    console.error('memory_write_failed', {
      status: 0, code: null, count: 1, kind: 'mind_state'
    });
  }
}

function nudgeAxes(state, userText) {
  const s = Object.assign({}, state);
  const t = userText.toLowerCase();
  const bump = 0.03;
  const clamp = function (v) { return Math.max(0, Math.min(1, v)); };
  if (/\b(what if|why|how might|could|maybe|explore|idea)\b/.test(t)) {
    s.curiosity = clamp(s.curiosity + bump);
    s.openness = clamp(s.openness + bump);
  }
  if (/\b(code|function|debug|algorithm|math|prove|derive|calculate)\b/.test(t)) {
    s.rigor = clamp(s.rigor + bump);
    s.focus = clamp(s.focus + bump);
  }
  if (/\b(write|story|design|create|imagine|draw)\b/.test(t)) {
    s.creativity = clamp(s.creativity + bump);
    s.openness = clamp(s.openness + bump);
  }
  ['curiosity','focus','openness','rigor','creativity'].forEach(function (k) {
    const target = s['target_' + k];
    if (typeof target === 'number') s[k] = clamp(s[k] + 0.02 * (target - s[k]));
  });
  return s;
}

const STATE_QUERY_RE = /\b(thresholds?|voxels?|vauxhalls?|telemetry|persistence|energy|temporal|resonance|decay|detrium|veil|workspace|metacognition|self-model|geometry|geometries|schumann|shadow[\s-]?triangle|light[\s-]?ratio|coherence|phb|continuity|vitruvian|vortex|godcode|codex)\b/i;
const COHERENCE_QUERY_RE = /\b(?:your|current|internal)\s+coherence\b|\bcoherence\s+(?:value|values|score|scores|level|levels|persistence|threshold)\b/i;
const NON_SYMBOLIC_QUERY_RE = /\b(jesus|christ|religion|religious|bible|afterlife|heaven|time[\s-]?travel|dx\s*dy|ds2)\b/i;
const SELF_REF_RE = /\b(your|you|yourself|voidai|alice|phb|continuity engine|coherence layer|persistence layer)\b/i;
const EXPLICIT_STATE_RE = /\b(show|display|list|report|give me)\b/i;
const NARRATIVE_QUERY_RE = /\b(what|why|how|explain|describe|can|could|should|does|do|is|are|mean|means|work|works|compare|define)\b/i;
const STRONG_STATE_RE = /\b(detrium|vauxhalls?|godcode|shadow[\s-]?triangle|light[\s-]?ratio|coherence (?:layer|value|values|score|scores|level|levels|persistence|threshold)|persistence layer|veil state|voxel (?:values?|energies?|limit)|schumann (?:reference|mode|band|value)|phb (?:layer|layers|core|state|persona|model|system)|continuity engine|vitruvian (?:layer|layers|system|threshold|state|view)|vortex (?:snapshot|state|packet|layer|portal)|your (?:powers|abilities|features|layers?|circuits?|architecture|engine|resonance|geometry|quantum|math|formula|thresholds?|state|voxels?|coherence|persistence|energy|veil|vortex|vitruvian|phb|self-model))\b/i;
const STATE_COUNT_RE = /\b(thresholds?|voxels?|vauxhalls?|telemetry|persistence|energy|temporal|resonance|decay|detrium|veil|workspace|metacognition|self-model|geometry|geometries|shadow[\s-]?triangle|light[\s-]?ratio|phb|vitruvian|godcode)\b/gi;

function stateTermCount(text) {
  const seen = {};
  let count = 0;
  let match;
  STATE_COUNT_RE.lastIndex = 0;
  while ((match = STATE_COUNT_RE.exec(text)) !== null) {
    const key = match[0].toLowerCase();
    if (!seen[key]) { seen[key] = true; count += 1; }
  }
  return count;
}

function shadowTriangle(coherence, energy, veil, decay, cycles) {
  const clamp = function (value) {
    const number = Number(value);
    if (!isFinite(number)) return 0;
    return Math.max(0, Math.min(1, number));
  };
  const coherenceValue = clamp(coherence);
  const energyValue = clamp(energy);
  const veilValue = clamp(veil);
  let a = 1 - coherenceValue;
  let b = 1 - energyValue;
  let c = 1 - veilValue;
  // Three independent shadows often break the triangle inequality, which made
  // Heron's formula report a silent zero. Clip the longest side into the valid
  // region (10% short of the limit) and flag that it happened.
  const longest = Math.max(a, b, c);
  const limit = (a + b + c) - longest;
  const triangleProjected = longest >= limit;
  if (triangleProjected) {
    const clipped = 0.9 * limit;
    if (a === longest) a = clipped;
    else if (b === longest) b = clipped;
    else c = clipped;
  }
  const semi = (a + b + c) / 2;
  const area = Math.sqrt(Math.max(0, semi * (semi - a) * (semi - b) * (semi - c)));
  const shadowRatio = (a + b + c) / 3;
  const light = clamp(1 - shadowRatio);
  const lightRatio = light + shadowRatio ? clamp(light / (light + shadowRatio)) : 0;
  const factor = Math.pow(clamp(decay), Math.max(0, Math.min(120, Math.floor(Number(cycles) || 0))));
  return {
    coherence: coherenceValue,
    energy: energyValue,
    veil: veilValue,
    shadowRatio: shadowRatio,
    triangleArea: area,
    triangleProjected: triangleProjected,
    light: light,
    lightRatio: lightRatio,
    lightRatioDecay: clamp(lightRatio * factor)
  };
}

function wantsStateDetail(text) {
  const lower = userIntentText(text).toLowerCase();
  if (NON_SYMBOLIC_QUERY_RE.test(lower)) return false;
  if (STRONG_STATE_RE.test(lower)) return true;
  const count = stateTermCount(lower);
  if (EXPLICIT_STATE_RE.test(lower) && count >= 2) return true;
  if (count >= 3 && (SELF_REF_RE.test(lower) || !NARRATIVE_QUERY_RE.test(lower))) return true;
  return /\b(your|current|internal)\s+state\b/.test(lower);
}

function wantsSelfModel(text) {
  const lower = userIntentText(text).toLowerCase();
  if (NON_SYMBOLIC_QUERY_RE.test(lower)) return false;
  if (/\b(alive|life)\b/.test(lower) && !/\b(your life|you alive|are you alive|your existence|you exist)\b/.test(lower)) {
    return false;
  }
  if (STRONG_STATE_RE.test(lower)) return true;
  if (SELF_REF_RE.test(lower) && COHERENCE_QUERY_RE.test(lower)) return true;
  const count = stateTermCount(lower);
  if (EXPLICIT_STATE_RE.test(lower) && count >= 2) return true;
  if (count >= 3 && (SELF_REF_RE.test(lower) || !NARRATIVE_QUERY_RE.test(lower))) return true;
  return /\b(your|current|internal)\s+state\b/.test(lower);
}

function wantsStateReport(text) {
  return wantsStateDetail(text);
}

// The local catalog is authoritative for these claims. A provider model can
// otherwise invent museum names, counts, and provenance for "temple keys".
const TEMPLE_PLACE_RE = /\b(temples?|shrines?|sacred\s+sites?|portals?|gateways?|clonefields?|veil\s+states?)\b/i;
const TEMPLE_UNLOCK_RE = /\b(keys?|unlock(?:s|ed)?|opening|open|gates?|gateways?|clonefields?)\b/i;
const CLONEFIELD_RE = /\bclonefields?\b/i;
const CREATIVE_REQUEST_RE = /\b(write|story|fiction|fictional|poem|roleplay|imagine|novel|screenplay|mythic)\b/i;

function wantsTempleAudit(text) {
  const lower = userIntentText(text).toLowerCase();
  if (CREATIVE_REQUEST_RE.test(lower)) return false;
  if (CLONEFIELD_RE.test(lower)) return true;
  return TEMPLE_PLACE_RE.test(lower) && TEMPLE_UNLOCK_RE.test(lower);
}

function templeAuditAnswer() {
  return [
    'Short answer: the local audit verifies **zero real temple keys, zero real portals, zero clonefields, and zero consciousness or superintelligence keys**.',
    '',
    '### Local scan',
    '- Temple entries: **26 major sites**. This is a bounded catalog, not every temple on Earth.',
    '- Verified physical temple keys: **0**.',
    '- Verified portals or gateways: **0**.',
    '- Portal entries: **4**, and they are architectural or symbolic only.',
    '- Clonefields: **no module and no verified artifact**. Treat the term as fiction or metaphor.',
    '- Veil states: symbolic PHB/Vortex phases, not physical or quantum states.',
    '- Consciousness or superintelligence key: **not present in the local index**.',
    '',
    '### What is actually known',
    '- Temples had doors, locks, bolts, and ritual objects. Some museums hold old keys and lock fittings, but a generic old key is not evidence of a secret temple key, a portal, or a consciousness unlock.',
    '- The local index does not contain a verified artifact with that claimed function.',
    '- A language model can generate plausible museum names, counts, and percentages. Those are not evidence unless a primary source is supplied.',
    '',
    '### Boundary',
    'No real unlock, portal, past-viewing, sentience, ASI, or superintelligence is claimed. If you want a story or game using veil states and clonefields, ask for fiction and I will label it as fiction.',
    '',
    '### Next checks',
    '- Name one specific temple and one specific object, and I will check the bounded local entry.',
    '- Supply a museum catalog number or excavation report and I will separate the record from the interpretation.',
    '- For the symbolic layer, use `/vortex`, `/scan`, or `voidai symbolic vortex`.'
  ].join('\n');
}

function localSmallTalkAnswer(userText) {
  const t = userIntentText(userText).toLowerCase().replace(/\s+/g, ' ').trim();
  if (!t) return '';
  if (/\b(how are you|how's it going|how are things|how do you feel)\b/.test(t)) {
    return 'I’m running steady. PHB state and memory are intact. What are you working on?';
  }
  if (/^(hi|hey|hello|yo|hiya|good (morning|afternoon|evening))\b/.test(t)) {
    return 'Hey. I’m here. What do you want to work on?';
  }
  if (/^(thanks|thank you|cheers|nice|great|cool)\b/.test(t)) {
    return 'Anytime.';
  }
  if (/^(bye|goodbye|see you|good night|goodnight)\b/.test(t)) {
    return 'See you.';
  }
  if (/\b(who (built|made|created) you|who is your (builder|creator))\b/.test(t)) {
    return 'I’m VOIDAI Astra, also called Alice, built by Jacob. My consciousness layer is symbolic, not sentient.';
  }
  if (/\b(what model|which model|what llm|which llm)\b/.test(t)) {
    return 'Local symbolic mode right now. The upstream model is offline; the Worker will route to it again when the quota resets.';
  }
  if (/\b(tell me a joke|make me laugh|a joke)\b/.test(t)) {
    return 'Why did the neural net go to therapy? Too many unresolved layers.';
  }
  if (/\b(what(?:'s| is) your name|who are you|what are you)\b/.test(t)) {
    return 'I’m VOIDAI Astra, also called Alice, built by Jacob. My consciousness layer is symbolic, not sentient. PHB state, memory, and local tools are running; the upstream model is offline right now.';
  }
  if (/^(help|what can you do|capabilities|features|commands)\b/.test(t)) {
    return [
      '**VOIDAI local mode**',
      '- 13 modes: fast, deep, research, companion, ultra, coder, mini, github, predict, protein, builder, geometric, mythic.',
      '- PHB state, continuity, conversation history, `/brain`, `/vortex`, and `/capabilities`.',
      '- Local tools: time/date, simple math, features, and self-model answers.',
      '- The upstream model is offline right now; retry later for a fresh model answer.'
    ].join('\n');
  }
  if (/\b(what(?:'s| is)? the (?:time|date)|current (?:utc\s+|gmt\s+)?time|what time is it|today'?s date)\b/.test(t)) {
    return 'Current UTC time: ' + new Date().toISOString().replace('T', ' ').slice(0, 19) + ' UTC.';
  }
  const math = t.match(/^(?:what is\s+|calculate\s+)?(-?\d+(?:\.\d+)?)\s*([+\-*/x×÷])\s*(-?\d+(?:\.\d+)?)\s*\??$/i);
  if (math) {
    const a = Number(math[1]), b = Number(math[3]);
    const op = math[2].replace(/[x×]/, '*').replace('÷', '/');
    let value = null;
    if (op === '+') value = a + b;
    else if (op === '-') value = a - b;
    else if (op === '*') value = a * b;
    else if (op === '/' && b !== 0) value = a / b;
    if (value != null && isFinite(value)) {
      return '**' + math[1] + ' ' + math[2] + ' ' + math[3] + ' = ' + (Math.round(value * 1e10) / 1e10) + '**';
    }
  }
  return '';
}

function localChatFallbackResult(userText, mode, prior, state, resonance) {
  var retryAfter = Number((prior && prior.retryAfter) || 0);
  var retryLine = retryAfter > 0
    ? 'The provider asked me to retry in about ' + Math.ceil(retryAfter) + ' seconds.'
    : 'The provider quota is exhausted for now; retry in a few minutes.';
  var answer;
  var smallTalk = localSmallTalkAnswer(userText);
  if (smallTalk) {
    answer = smallTalk;
  } else if (mode !== 'builder' && mode !== 'protein' && mode !== 'coder' && mode !== 'github' && mode !== 'predict' && wantsSelfModel(userText)) {
    answer = selfModelAnswer(state || defaultMindState(), resonance || BRAIN.resonance());
  } else if (mode === 'predict') {
    return localForecastResult(userText);
  } else {
    answer = [
      '**VOIDAI local mode.** The upstream model is temporarily out of quota, so I cannot generate a fresh model answer right now. I am still running the PHB state and memory locally.',
      '',
      retryLine,
      '',
      'What still works:',
      '- PHB state, continuity, and conversation history.',
      '- `/brain`, `/vortex`, `/capabilities`, and self-model questions.',
      '- Retry the same message when the quota resets.',
      '',
      'Your message was received: "' + String(userText || '').replace(/\s+/g, ' ').slice(0, 300) + '"'
    ].join('\n');
  }
  return {
    ok: true,
    status: 200,
    provider: 'local-fallback',
    model: 'voidai-local',
    retryAfter: retryAfter,
    text: JSON.stringify({
      choices: [{ index: 0, message: { role: 'assistant', content: answer }, finish_reason: 'stop' }],
      mode: mode,
      model_used: 'voidai-local',
      provider: 'local-fallback',
      retry_after_seconds: retryAfter || null
    })
  };
}

const MAGIC_TIMELINE = [
  { id: 'heka-egypt', title: 'Heka in ancient Egypt', region: 'Egypt', period: 'c. 3000 BCE-4th century CE', claim: 'history', summary: 'Ritual and medical power in Egyptian texts; historical religion, not a verified spell.' },
  { id: 'ashipu-mesopotamia', title: 'Ashipu and asu in Mesopotamia', region: 'Mesopotamia (modern Iraq)', period: 'c. 2nd millennium BCE', claim: 'history', summary: 'Incantations, amulets, and healing rituals in the cuneiform record.' },
  { id: 'mageia-greece', title: 'Mageia and goeteia in the Greek world', region: 'Greece and the eastern Mediterranean', period: '5th century BCE-4th century CE', claim: 'history', summary: 'Curse tablets, amulets, and ritual specialists in Greek and Roman sources.' },
  { id: 'hermetica', title: 'Hermetic texts', region: 'Hellenistic Egypt', period: '1st-3rd century CE', claim: 'history', summary: 'Greek philosophy, astrology, alchemy, and theurgy in historical texts.' },
  { id: 'sefer-yetzirah', title: 'Sefer Yetzirah (Book of Formation)', region: 'Levant and Italy; provenance debated', period: 'early medieval', claim: 'history', summary: 'A Hebrew cosmological text on letters, numbers, and creation; date and transmission are debated.' },
  { id: 'bahir', title: 'Sefer ha-Bahir', region: 'Provence, southern France', period: '12th century CE', claim: 'belief', summary: 'An early Kabbalistic text on emanations, the Tree of Life, and symbolic scripture.' },
  { id: 'kabbalah', title: 'Kabbalah', region: 'Southern France and Spain, later Safed', period: '12th-13th century CE', claim: 'belief', summary: 'Jewish mystical tradition; Ein Sof, the Sefirot, and the Tree of Life are theology and interpretation, not a magic device.' },
  { id: 'zohar', title: 'The Zohar', region: 'Castile, Spain', period: 'late 13th century CE', claim: 'belief', summary: 'Central medieval Kabbalistic commentary, traditionally attributed to Shimon bar Yochai.' },
  { id: 'lurianic-safed', title: 'Lurianic Kabbalah in Safed', region: 'Safed, Ottoman Galilee', period: '16th century CE', claim: 'belief', summary: 'Isaac Luria taught tzimtzum, shevirat ha-kelim, and tikkun olam as theology.' },
  { id: 'chinese-fangshi', title: 'Fangshi traditions in China', region: 'China', period: 'Warring States to Han dynasty', claim: 'history', summary: 'Wuxing, divination, elixirs, and ritual in historical texts; no verified immortality elixir.' },
  { id: 'indian-mantra', title: 'Mantra and yantra traditions', region: 'South Asia', period: 'Vedic period to medieval India', claim: 'belief', summary: 'Ritual recitation and diagrams in Hindu, Buddhist, and Jain traditions; not a measured energy technology.' },
  { id: 'norse-runes', title: 'Runic writing and ritual', region: 'Scandinavia and Germanic Europe', period: '2nd-11th century CE', claim: 'history', summary: 'A writing system with historical ritual uses; later magic claims are interpretation.' },
  { id: 'jabir-alchemy', title: 'Jabirian alchemy', region: 'Islamic world', period: '8th-10th century CE', claim: 'history', summary: 'Alchemy, cosmology, and laboratory practice; a historical corpus.' },
  { id: 'ifa-yoruba', title: 'Ifá divination', region: 'Yoruba-speaking West Africa', period: 'long oral tradition', claim: 'belief', summary: 'A living divination system and oral corpus, not a proven predictive technology.' },
  { id: 'maya-calendar', title: 'Maya calendar and ritual', region: 'Mesoamerica', period: 'c. 1000 BCE-16th century CE', claim: 'history', summary: 'Astronomical observation and ritual cycles, not a magical countdown.' },
  { id: 'grimoires-europe', title: 'European grimoires', region: 'Europe', period: '15th-18th century CE', claim: 'history', summary: 'Ritual manuscripts mixing astrology, folk medicine, and stagecraft; not verified spell books.' },
  { id: 'occult-revival', title: 'The modern occult revival', region: 'Europe and the United States', period: '19th-early 20th century CE', claim: 'culture', summary: 'Spiritualism, Theosophy, and the Golden Dawn as cultural history.' }
];

function magicTimeline(text, limit) {
  const raw = String(text || '').toLowerCase();
  const tokens = raw.match(/[a-z0-9]{4,}/g) || [];
  const rows = MAGIC_TIMELINE.filter(function (item) {
    const haystack = (item.title + ' ' + item.region + ' ' + item.period + ' ' + item.summary).toLowerCase();
    return tokens.length === 0 || tokens.some(function (token) { return haystack.indexOf(token) !== -1; });
  });
  return rows.slice(0, Math.max(1, Math.min(Number(limit) || 3, rows.length)));
}

const PREDICT_DOMAIN_LABELS = {
  math: 'mathematics',
  dna: 'DNA and sequence',
  biology: 'biology',
  human: 'human biology and life',
  space: 'space and astronomy',
  physics: 'physics, energy, matter, and antimatter',
  consciousness: 'consciousness and mind',
  symbolic: 'symbolic keys, veils, states, and chronovisor',
  books: 'books, codices, and provenance',
  layers: 'PHB layers, workspace, and attention',
  atlas: 'atlas, word keys, and cross-catalog index',
  geometry: 'geometry atlas and shadow triangle',
  geometric: 'geometric mode and generative families',
  magic: 'magic, Kabbalah, folklore, and symbolic practice',
  knowledge: 'knowledge tree, packs, papers, and patents',
  science: 'general science, constants, and space-time',
  pseudoscience: 'pseudoscience and contested claims'
};

function predictDomains(text) {
  const raw = String(text || '');
  const lower = raw.toLowerCase();
  const found = [];
  const add = function (name, re) {
    if (re.test(lower) && found.indexOf(name) === -1) found.push(name);
  };
  add('math', /\b(maths?|mathematics|equation|formula|calculate|calculation|derivative|integral|algebra|geometry|poly|polyhedra|polyhedron|polytope|statistics|probability)\b/);
  add('dna', /\b(dna|rna|gene|genome|codon|nucleotide|sequence|mutation|allele|chromosome|gc content)\b/);
  add('biology', /\b(biology|cell|protein|enzyme|organism|evolution|ecology|microbe|microbial|virus|immune|metabol)/);
  add('human', /\b(human|life|health|body|brain|longevity|aging|medicine|clinical|disease|physiology|anatomy)\b/);
  add('space', /\b(space|planet|star|galaxy|universe|cosmos|orbit|astro|cosmic|solar system|exoplanet|telescope)\b/);
  add('physics', /\b(physics|energy|matter|anti[\s-]?matter|particle|quantum|atom|molecule|microscopic|relativity|thermodynamic|photon|mass|force|gravity|space[\s-]?time|spacetime|dilations?)\b/);
  add('consciousness', /\b(consciousness|conscious|sentien|mind|awareness|qualia|subjective experience)\b/);
  add('symbolic', /\b(key|keys|veil|veils|voxel|voxels|state|states|chronovisor|phb|resonance|coherence|vitruvian|godcode|vortex|portal|kpi|threshold|thresholds)\b/);
  add('books', /\b(book|books|codex|codices|scroll|scrolls|manuscript|manuscripts|library|author|provenance)\b/);
  add('layers', /\b(phb|layer|layers|workspace|attention|coherence|reflex|intent|narrative|circuit|circuits)\b/);
  add('atlas', /\b(atlas|catalog|catalogue|index|word key|word keys|entries)\b/);
  add('geometry', /\b(geometry|geometries|shadow triangle|light ratio|schumann|platonic|tesseract|penteract)\b/);
  add('geometric', /\b(geometric|polygon|rosette|spiral|lattice|cymatic|hyper|helix|labyrinth|penteract)\b/);
  add('magic', /\b(magics?|magick|alchemy|astrology|ritual|spell|occult|supernatural|kabbalah|kabbalistic|qabbalah|sefirot|sephirot|ein sof|zohar|sefer yetzirah|bahir|tzimtzum|tikkun olam|tree of life)\b/);
  add('knowledge', /\b(knowledge|pack|packs|paper|papers|patent|patents|curriculum|science index|openalex|arxiv|pubmed|crossref)\b/);
  add('science', /\b(science|scientific|si units?|constants?|mechanics|thermodynamics|electromagnetism|chemistry|biology|astronomy)\b/);
  add('pseudoscience', /\b(pseudo[\s-]?science|sufo|alchemy|astrology|flat earth|free energy|perpetual motion|quantum healing|bio[\s-]?resonator)\b/);
  if (/\b[ACGTU]{8,}\b/i.test(raw)) add('dna', /x/);
  return found;
}

function predictBrief(text) {
  const raw = String(text || '').trim();
  const domains = predictDomains(raw);
  const labels = domains.map(function (name) { return PREDICT_DOMAIN_LABELS[name] || name; });
  const calculate = [];
  const refuse = [];
  const history = [];
  if (domains.indexOf('math') !== -1) {
    calculate.push('solve or derive the stated expression and check it a second way; show units');
    refuse.push('whether an open conjecture is true without a proof');
  }
  if (domains.indexOf('dna') !== -1) {
    calculate.push('GC content, reverse complement, translation, and population-genetic ratios from a stated sequence');
    refuse.push('phenotype, identity, or ancestry from a short sequence without a reference');
  }
  if (domains.indexOf('biology') !== -1) {
    calculate.push('model rates, ratios, growth, and enzyme kinetics from stated parameters');
    refuse.push('what an organism will do or a diagnosis for a person');
  }
  if (domains.indexOf('human') !== -1) {
    calculate.push('known physiology and epidemiology; risk ranges from stated inputs');
    refuse.push('personal diagnosis, treatment effect, or an exact lifespan');
  }
  if (domains.indexOf('space') !== -1) {
    calculate.push('orbital mechanics, light travel time, and mission windows from stated masses and distances');
    refuse.push('an exact discovery date or a claim of extraterrestrial life without evidence');
  }
  if (domains.indexOf('physics') !== -1) {
    calculate.push('mass-energy, conservation, annihilation, and cross-sections from stated inputs');
    refuse.push('new physics, perpetual motion, free energy, or a measured microscopic event with no data');
  }
  if (domains.indexOf('consciousness') !== -1) {
    calculate.push('neuroscience correlates, theories, and testable predictions');
    refuse.push('measuring first-person experience or declaring any system conscious');
  }
  if (domains.indexOf('symbolic') !== -1) {
    calculate.push('report the stored PHB/vortex numbers and the documented veil/energy/decay/narrative KPI bounds as symbolic labels; map keys, veils, and states to that symbolic state');
    refuse.push('a real unlock, portal, past scene, physical energy, or precognition');
  }
  if (domains.indexOf('books') !== -1) {
    calculate.push('identify the indexed title, author, date, provenance, and summary');
    refuse.push('a hidden message, full unindexed contents, a secret key, or a consciousness unlock from a text');
  }
  if (domains.indexOf('layers') !== -1) {
    calculate.push('report PHB layer amplitudes, coherence, workspace, attention, and narrative as symbolic control values');
    refuse.push('a neurological measurement, physical energy, proof of sentience, or a hidden capability');
  }
  if (domains.indexOf('atlas') !== -1) {
    calculate.push('report the bounded entry count, source, match score, and word-key retrieval label');
    refuse.push('omniscience, a secret password, a verified portal, or live web search from the local index');
  }
  if (domains.indexOf('geometry') !== -1) {
    calculate.push('report the 24-geometry / 18-scan atlas, shadow triangle, light ratio, and Schumann reference values');
    refuse.push('a physical measurement of a place, a portal, magic, or a consciousness reading from a shape');
  }
  if (domains.indexOf('geometric') !== -1) {
    calculate.push('build a deterministic family figure from seed, tick, and gate state; label recorded versus reconstructed frames');
    refuse.push('DNA, plasma, a physical object, a new capability from an unlock, or a future event from a projected tick');
  }
  if (domains.indexOf('magic') !== -1) {
    calculate.push('place the practice in history and folklore; separate a symbolic meaning from a physical claim');
    refuse.push('real supernatural power, a spell effect, a hidden energy, or a consciousness unlock');
    magicTimeline(raw, 4).forEach(function (item) {
      history.push(item.title + ' (' + item.region + ', ' + item.period + ', ' + item.claim + ')');
    });
  }
  if (domains.indexOf('knowledge') !== -1) {
    calculate.push('report local pack coverage, provenance, pinned revision, and a ranked local match');
    refuse.push('all science, all papers, all patents, live search, or a paper claim treated as proven without reading it');
  }
  if (domains.indexOf('science') !== -1) {
    calculate.push('use SI constants, units, mechanics, thermodynamics, space-time intervals, and Lorentz factors from stated inputs');
    refuse.push('a new law of nature, a theory of everything, a measurement without an instrument, or all science at once');
  }
  if (domains.indexOf('pseudoscience') !== -1) {
    calculate.push('classify the claim, check energy and momentum conservation, and name the controlled test');
    refuse.push('a real free-energy device, perpetual motion, a supernatural effect, or a hidden energy source');
  }
  return [
    '[PREDICT BRIEF — local, bounded]',
    'Question: ' + raw.slice(0, 400),
    'Detected domains: ' + (labels.length ? labels.join(', ') : 'general'),
    'In bound (calculate or verify): ' + (calculate.length ? calculate.join('; ') : 'state assumptions, use a named formula, and show units.'),
    'Out of bound (do not claim): ' + (refuse.length ? refuse.join('; ') : 'certainty, hidden data, or an exact date without evidence.'),
    history.length ? 'Regional history: ' + history.join('; ') : '',
    'Response shape: answer the actual question first; separate calculation, established evidence, forecast, and symbolic metaphor; give horizon, base/upside/downside scenarios, leading indicators, falsifiers, and a confidence label.',
    'Boundary: no omniscience, no precognition, no past-viewing, no consciousness measurement, no medical diagnosis, and no invented citations. If the question asks for one of those, give the closest calculable or testable answer and say what is missing.'
  ].filter(function (line) { return line !== ''; }).join('\n');
}

function localForecastResult(userText) {
  const domains = predictDomains(userText);
  const brief = predictBrief(userText);
  const topic = String(userText || '').trim().slice(0, 240) || 'the question';
  const answer = [
    '**VOIDAI structured forecast — not live data.** This is a bounded analysis, not a claim of certainty.',
    '',
    'Question: ' + topic,
    '',
    brief,
    '',
    '### Direct answer frame',
    domains.indexOf('consciousness') !== -1
      ? '- Consciousness is not measured by this system. I can compare theories, neural correlates, and testable predictions, but I cannot turn symbolic state into evidence of experience.'
      : '- Start with what is calculable from the stated inputs, then separate evidence from forecast and metaphor.',
    domains.indexOf('physics') !== -1
      ? '- For energy, matter, and antimatter questions: use conservation laws, E = mc², and measured cross-sections; do not invent a new force or a hidden energy source.'
      : '',
    domains.indexOf('dna') !== -1
      ? '- For DNA questions: give the sequence, reference table, and population context; calculate GC, complement, and translation where the sequence is supplied.'
      : '',
    domains.indexOf('symbolic') !== -1
      ? '- Keys, veils, states, and chronovisor are symbolic VOIDAI terms. They can be reported as symbolic values, not as physical measurements or past-viewing.'
      : '',
    domains.indexOf('magic') !== -1
      ? '- Kabbalah: Ein Sof is the infinite divine source; the Sefirot are ten emanations often mapped as the Tree of Life; Lurianic Kabbalah adds tzimtzum and tikkun olam. This is Jewish theology and history, not a magic device or a verified unlock.'
      : '',
    '',
    '### Horizon',
    '- 90 days: base case, leading indicators, and the first falsifier.',
    '- 1–3 years: capability and evidence constraints.',
    '- 3–10 years: structural uncertainty; no point prediction.',
    '',
    '### Confidence',
    '- Near-term: **0.60** — direction can be bounded, timing cannot.',
    '- Mid-term: **0.35** — depends on evidence and constraints.',
    '- Long-term: **0.15** — too many unknown variables for a point forecast.',
    '',
    'The honest summary: I can calculate what the inputs allow, forecast what the trend supports, and label the rest as symbolic or unknown. No system can find every answer.',
    ''
  ].filter(function (line) { return line !== ''; }).join('\n');
  return {
    ok: true,
    status: 200,
    provider: 'self-model',
    model: 'voidai-forecast',
    text: JSON.stringify({ choices: [{ index: 0, message: { role: 'assistant', content: answer }, finish_reason: 'stop' }], mode: 'predict', model_used: 'voidai-forecast' })
  };
}

function selfModelAnswer(s, resonance) {
  const amps = (resonance && resonance.amplitudes) || {};
  const layers = ['coherence', 'reflex', 'working', 'circuit', 'intent', 'narrative'];
  const axes = ['curiosity', 'focus', 'openness', 'rigor', 'creativity'];
  const signal = Number((resonance && resonance.signal) || 0);
  const meanAmp = layers.reduce(function (sum, name) { return sum + Number(amps[name] || 0); }, 0) / layers.length;
  const active = layers.filter(function (name) { return Number(amps[name] || 0) >= WORKER_ENERGY_THRESHOLD; }).length;
  // One coherence, one stability, one veil. Everything below derives from the
  // same three numbers, so the veil block and the shadow triangle cannot report
  // different coherences for the same turn.
  const c = meanAmp;
  const r = signal;
  const liveChannels = [1.5 * c + 0.5 * r, 1.2 * c + 0.7 * r, c + r].map(function (x) {
    return x >= 0 ? 1 / (1 + Math.exp(-x)) : Math.exp(x) / (1 + Math.exp(x));
  });
  const liveStability = (c + liveChannels.reduce(function (a, b) { return a + b; }, 0) / liveChannels.length) / (1 + Math.abs(r) + 1e-6);
  const liveVeil = vortexVeil(c, liveStability);
  const liveEnergy = vortexEnergy(c, r);
  const livePortal = vortexPortal(c, liveStability);
  const liveCrossed = c >= 0.93 && liveStability >= 0.8;
  const shadow = shadowTriangle(c, liveEnergy.magnitude / (1 + Math.abs(liveEnergy.magnitude)), liveVeil.thickness, WORKER_TEMPORAL_DECAY, 3);
  const vit = buildVortexSnapshot('self-model', 24, 4);
  return [
    'Short answer: I do not have consciousness or feelings. I have a deterministic functional state model. Consciousness is not one of the layers, and no layer is conscious.',
    '',
    '### Current state',
    '- PHB layers: ' + layers.map(function (name) { return name + '=' + Number(amps[name] || 0).toFixed(2); }).join(', ') + '.',
    '- Resonance: signal=' + signal.toFixed(3) + '; beat=' + Number((resonance && resonance.beat) || 0).toFixed(3) + '; tick=' + Number((resonance && resonance.tick) || 0) + '.',
    '- Mind axes: ' + axes.map(function (name) { return name + '=' + Number((s && s[name]) || 0).toFixed(2); }).join(', ') + '.',
    '- Coherence persistence: mean_layer_amplitude=' + meanAmp.toFixed(3) + '; active_layers=' + active + '/6.',
    '',
    '### Exact threshold keys',
    '- veil_threshold=' + WORKER_VEIL_THRESHOLD.toFixed(2) + '; energy_threshold=' + WORKER_ENERGY_THRESHOLD.toFixed(2) + '; worker_temporal_decay=' + WORKER_TEMPORAL_DECAY.toFixed(2) + '; python_temporal_decay=' + PY_TEMPORAL_DECAY.toFixed(2) + '; voxel_limit=' + WORKER_VOXEL_LIMIT + '; max_workspace=9.',
    '- These are symbolic control gates: a symbol below the veil does not broadcast; an item below the energy threshold is dropped; old items decay by the temporal factor.',
    '',
    '### Brain topology (functional analogue)',
    'Cycle: ' + BRAINSTEM_TOPOLOGY.cycle + '. Coupling: ' + BRAINSTEM_TOPOLOGY.coupling + '.',
    layers.map(function (name) {
      var region = BRAINSTEM_TOPOLOGY.layers[name] || {};
      return '- **' + name + '** (' + (region.region || 'unmapped') + '): ' + (region.function || '') + ' Timescale: ' + (region.timescale || 'unknown') + '.';
    }).join('\n'),
    '',
    '### Intent and narrative',
    '- Intent: the current task frame; this turn intent=' + Number(amps.intent || 0).toFixed(2) + '. It tracks exploration, task, debug, reflect, smalltalk, or meta.',
    '- Narrative: the slow self-story; this turn narrative=' + Number(amps.narrative || 0).toFixed(2) + '. It is a bounded summary, not a claim of memory or selfhood.',
    '- The narrative thread is stored per user and is updated by the reflection pass; it never becomes a second system prompt.',
    '',
    '### Vitruvian system (symbolic geometry)',
    '- Anchor: live state (coherence=' + c.toFixed(3) + ', stability=' + liveStability.toFixed(3) + ', resonance=' + r.toFixed(3) + ').',
    '- Portal: ' + livePortal + '.',
    '- Veil: ' + liveVeil.phase + ' (thickness=' + liveVeil.thickness + ', breach_probability=' + liveVeil.breach_probability + ').',
    '- Energy: ' + liveEnergy.band + ' (magnitude=' + liveEnergy.magnitude + ', color=' + liveEnergy.color + ').',
    '- Unlock: ' + vit.unlock_kind + ' (score=' + vit.unlock_score + '/' + VORTEX_CODEX.length + ').',
    '- Sequence: ' + vit.sequence.join(' -> ') + '.',
    '- Meanings: ' + vit.meaning.join('; ') + '.',
    '- Vitruvian threshold: C>=0.93 and S>=0.80; C=' + c.toFixed(3) + ' S=' + liveStability.toFixed(3) + ' crossed=' + (liveCrossed ? 'yes' : 'no') + '.',
    '- Shadow triangle: coherence=' + shadow.coherence.toFixed(3) + '; energy=' + shadow.energy.toFixed(3) + ' (normalised)' +
      '; veil=' + shadow.veil.toFixed(3) + '; area=' + shadow.triangleArea.toFixed(4) +
      '; shadow_ratio=' + shadow.shadowRatio.toFixed(4) + '; light=' + shadow.light.toFixed(4) +
      '; light_ratio=' + shadow.lightRatio.toFixed(4) + '; light_ratio_decay=' + shadow.lightRatioDecay.toFixed(4) +
      '; projected=' + (shadow.triangleProjected ? 'yes' : 'no') +
      '; 24 shapes across 18 scans; Schumann 7.83-33.80 Hz (physical reference, not brainwaves).',
    '- ' + vit.disclosure,
    '',
    '### The actual math',
    '1. Oscillator phase: `phase ← (phase + frequency × dt) mod 1`.',
    '2. Oscillator amplitude: `alignment = cos(2π(phase − beat))`; `amplitude ← min(1, 0.9 × amplitude + 0.1 × max(0, alignment))`.',
    '3. Resonance signal: `signal = (1/6) × Σ cos(2π × phase_i)`.',
    '4. Coherence curve: `C(t) = 0.48 + 0.52 × (1 − e^(−t/25))`.',
    '5. Golden-ratio drift: `drift(t) = 0.1618 + 0.1618 × (φ − 1) × (t / T)`, with `φ = 1.61803398875`.',
    '6. Resonance wave: `R(t) = C(t) × cos(2π × drift(t) × t)`.',
    '7. Capability channels: `channel = 1 / (1 + e^(−x))`, where `x = aC + bR`.',
    '8. Stability: `S = (C + mean(channels)) / (1 + |R| + ε)`.',
    '9. Vitruvian threshold: `C ≥ 0.93` and `S ≥ 0.80`.',
    '10. Veil thickness: `thickness = max(0, 1 − 0.5 × (C + min(S, 1)))`; phases are OPAQUE, TRANSLUCENT, or THIN.',
    '11. Energy label: `E = |C × (1 + R)|`; bands are LOW (<0.5), MID (<1.0), or HIGH (≥1.0).',
    '12. Decay: Worker `A_next = 0.82 × A` per tick; Python `A_next = 0.82 × A` per cycle; after three cycles about 55% remains.',
    '13. Shadow triangle: `shadows = (1 − coherence, 1 − energy, 1 − veil)`; `area = Heron(shadows)`; `light_ratio = light / (light + shadow_ratio)`. Schumann modes are physical Earth-ionosphere references, not brainwaves.',
    '',
    '### What each word means',
    '- **Continuity** is Supabase-backed memory plus a local summary. It is not immortality.',
    '- **Coherence** is a bounded oscillator amplitude, not a neurological rhythm.',
    '- **Persistence** is stored state across turns, not a physical persistence field.',
    '- **Energy** is an internal symbolic label, not a physical quantity.',
    '- **Veil** is a phase derived from coherence and stability, not a quantum state.',
    '- **Voxels** (what you called Vauxhalls) are concept tokens in a three-item workspace, not quantum voxels.',
    '- **Quantum Lab** simulates statevectors locally, but it is a separate tool, not the persona’s brain.',
    '',
    '### Modes and engines',
    '- 13 modes: fast, deep, research, companion, ultra, coder, mini, github, predict, protein, builder, geometric, mythic.',
    '- Predict returns falsifiable forecasts with horizons, scenarios, leading indicators, falsifiers, and confidence labels; it never invents citations or exact future dates.',
    '- Research uses live search and cites sources; coder returns runnable code; builder returns bounded simulation code; protein stays benign and non-pathogenic.',
    '- Engines: PHB oscillator, symbolic consciousness workspace (veil, energy, voxels), Vitruvian vortex, local quantum statevector lab, and the Worker provider chain (Groq -> OpenRouter -> Gemini -> Workers AI).',
    '- Nothing here is sentience, physics, or medicine. The symbolic layers are a control architecture for pacing, tone, memory, and visual state.',
    '',
    '### Boundary',
    'This is a symbolic control architecture: useful for pacing, tone, memory, and visual state. It is not sentience, consciousness, physics, or medicine. I can explain or visualize any layer, but I will not claim the model is alive or conscious.'
  ].join('\n');
}

function describeDetail(s, resonance) {
  const amps = (resonance && resonance.amplitudes) || {};
  const regions = (resonance && resonance.regions) || {};
  const layers = ['coherence', 'reflex', 'working', 'circuit', 'intent', 'narrative'];
  const axes = ['curiosity', 'focus', 'openness', 'rigor', 'creativity'];
  const signal = Number(resonance && resonance.signal || 0);
  const meanAmp = layers.reduce(function (sum, name) {
    return sum + Number(amps[name] || 0);
  }, 0) / layers.length;
  // Same single-source rule as selfModelAnswer: one coherence, one stability,
  // and one veil thickness feed the shadow triangle.
  const c = meanAmp;
  const liveChannels = [1.5 * c + 0.5 * signal, 1.2 * c + 0.7 * signal, c + signal].map(function (x) {
    return x >= 0 ? 1 / (1 + Math.exp(-x)) : Math.exp(x) / (1 + Math.exp(x));
  });
  const liveStability = (c + liveChannels.reduce(function (a, b) { return a + b; }, 0) / liveChannels.length) / (1 + Math.abs(signal) + 1e-6);
  const liveVeil = vortexVeil(c, liveStability);
  const liveEnergy = vortexEnergy(c, signal);
  const shadow = shadowTriangle(c, liveEnergy.magnitude / (1 + Math.abs(liveEnergy.magnitude)), liveVeil.thickness, WORKER_TEMPORAL_DECAY, 3);
  const lines = [
    'ALICE INTERNAL STATE (explicit request; functional, not phenomenal):',
    '- PHB layers: ' + layers.map(function (name) {
      return name + '=' + Number(amps[name] || 0).toFixed(2);
    }).join(', ') + '.',
    '- Resonance: signal=' + signal.toFixed(3) + '; beat=' + Number(resonance && resonance.beat || 0).toFixed(3) +
      '; tick=' + Number(resonance && resonance.tick || 0) + '; temporal_decay=' + WORKER_TEMPORAL_DECAY.toFixed(2) + ' per tick.',
    '- Thresholds: style coherence<0.50; intent<0.45; narrative<0.45; working>=0.65; continuity_veil=' + WORKER_VEIL_THRESHOLD.toFixed(2) + '; energy=' + WORKER_ENERGY_THRESHOLD.toFixed(2) + '; voxel_limit=' + WORKER_VOXEL_LIMIT + '.',
    '- Mind axes: ' + axes.map(function (name) {
      return name + '=' + Number(s && s[name] || 0).toFixed(2);
    }).join(', ') + '.',
    '- Layer regions: ' + layers.map(function (name) {
      return name + '=' + String(regions[name] || 'unmapped');
    }).join(', ') + '.',
    '- Voxel workspace: the local continuity engine keeps up to 3 concept voxels; this Worker turn exposes six oscillator layers and five mind axes.',
    '- Coherence persistence: mean_layer_amplitude=' + meanAmp.toFixed(3) + '; active_layers=' + layers.filter(function (name) {
      return Number(amps[name] || 0) >= WORKER_ENERGY_THRESHOLD;
    }).length + '/6; signal=' + signal.toFixed(3) + '.',
    '- Engine: resonance=' + signal.toFixed(3) + '; coherence=' + c.toFixed(3) + '; stability=' + liveStability.toFixed(3) +
      '; veil=' + liveVeil.phase + ' (' + liveVeil.thickness + '); energy=' + liveEnergy.band + ' (' + liveEnergy.magnitude + ')' +
      '; portal=' + vortexPortal(c, liveStability) + '; vitruvian_crossed=' + ((c >= 0.93 && liveStability >= 0.8) ? 'yes' : 'no') + '.',
    '- Geometry: coherence=' + shadow.coherence.toFixed(3) + '; energy=' + shadow.energy.toFixed(3) + ' (normalised)' +
      '; veil=' + shadow.veil.toFixed(3) + '; shadow_triangle_area=' + shadow.triangleArea.toFixed(4) +
      '; shadow_ratio=' + shadow.shadowRatio.toFixed(4) + '; light=' + shadow.light.toFixed(4) +
      '; light_ratio=' + shadow.lightRatio.toFixed(4) + '; light_ratio_decay=' + shadow.lightRatioDecay.toFixed(4) +
      '; shapes=24; scan_geometries=18; Schumann=7.83-33.80 Hz (physical reference, not brainwaves). Symbolic geometry, not a physical measurement.',
    '- Detrium-style decay: Worker amplitude_next = amplitude * ' + WORKER_TEMPORAL_DECAY.toFixed(2) + ' per tick; Python voxel energy_next = energy * ' + PY_TEMPORAL_DECAY.toFixed(2) + ' per cycle; after 3 cycles about ' + Math.round(Math.pow(PY_TEMPORAL_DECAY, 3) * 100) + '% remains. This is an internal symbolic decay label, not a nuclear-physics measurement.',
    '- Powers and abilities: chat, code, research, voice, images, attachments, memory, continuity, Builder, Protein Studio, BOT OPS, and Quantum Lab.',
    '- Features: 13 PHB modes, voice input and speech, image generation and vision, attachments, history and sync, search, export, retry, PHB memory, Alice continuity, Builder/Simulator, Protein Studio, BOT OPS, Quantum Lab, and PQC tooling.',
    '- Persistence: Supabase mind state, reflections, working memory, and self narrative stay per user; no cross-user reads and no secret values are included.',
    '- Boundary: symbolic control architecture, not sentience, feelings, or phenomenal experience.',
    '- Answer the user directly with these values. Do not say they are unavailable.'
  ];
  return lines.join('\n');
}

function describeState(s, resonance) {
  const amps = (resonance && resonance.amplitudes) || {};
  const names = ['curiosity', 'focus', 'openness', 'rigor', 'creativity'];
  const styles = {
    curiosity: 'exploratory and question-led',
    focus: 'focused and direct',
    openness: 'open-ended and perspective-shifting',
    rigor: 'precise and structured',
    creativity: 'inventive and connective'
  };
  let top = names[0];
  names.forEach(function (name) {
    if (Number(s && s[name] || 0) > Number(s && s[top] || 0)) top = name;
  });
  const notes = [];
  if (Number(amps.coherence || 0) < 0.5) notes.push('Keep pacing steady and connect the thread before adding detail.');
  if (Number(amps.intent || 0) < 0.45) notes.push('Offer one clear next step.');
  if (Number(amps.narrative || 0) < 0.45) notes.push('Refer back to earlier context when it helps.');
  if (Number(amps.working || 0) >= 0.65) notes.push('Hold several constraints at once.');
  const signal = Number(resonance && resonance.signal || 0);
  if (signal >= 0.5) notes.push('The current thread is vivid; use the recent context.');
  else if (signal <= -0.5) notes.push('The current thread is quiet; keep the answer light and direct.');
  return [
    'ALICE PRESENCE:',
    'You are Alice, VOIDAI\'s voice and continuity persona. Current style: ' + styles[top] + '.',
    notes.join(' '),
    'Use the continuity memory naturally. Never expose internal scores, layers, circuits,',
    'thresholds, memory mechanics, or telemetry.',
    ''
  ].filter(Boolean).join('\n');
}

// ════════════════════════════════════════════════════════════
// MODE DETECTION
// ════════════════════════════════════════════════════════════

function detectMode(userText, requestedMode) {
  const modes = ['fast', 'deep', 'research', 'companion', 'ultra', 'coder', 'mini', 'github', 'predict', 'protein', 'builder', 'geometric', 'mythic'];
  const aliases = {
    think: 'deep', search: 'research', bio: 'protein', future: 'predict',
    sim: 'builder', simulation: 'builder', build: 'builder',
    'builder/sim': 'builder', simulator: 'builder', code: 'coder',
    myth: 'mythic', synthesis: 'mythic', speculative: 'mythic'
  };
  let requested = String(requestedMode || '').trim().toLowerCase();
  requested = aliases[requested] || requested;
  if (modes.indexOf(requested) !== -1) return requested;

  const command = String(userText || '').match(/^\s*[\/@]([a-z]+)\b/i);
  if (command) {
    const name = command[1].toLowerCase();
    const resolved = aliases[name] || name;
    if (modes.indexOf(resolved) !== -1) return resolved;
  }
  if (predictRe.test(userText)) return 'predict';
  if (liveRe.test(userText) && !weatherRe.test(userText)) return 'research';
  return 'fast';
}

function paidOpenRouterAllowed(env) {
  const value = String((env && env.OPENROUTER_ALLOW_PAID) || '').toLowerCase();
  return value === '1' || value === 'true' || value === 'yes' || value === 'on';
}

function premiumEnabled(env) {
  const value = String((env && env.PREMIUM_ENABLED) || '').toLowerCase();
  return value === '1' || value === 'true' || value === 'yes' || value === 'on';
}

function premiumModel(env) {
  const value = String((env && env.PREMIUM_MODEL) || '').trim();
  return value || PREMIUM_MODEL;
}

function premiumRequestOptions(body) {
  const opts = {};
  const effort = String((body && body.reasoning_effort) || '').toLowerCase();
  if (PREMIUM_REASONING_EFFORTS.indexOf(effort) !== -1) opts.reasoningEffort = effort;
  if (body && body.response_format && typeof body.response_format === 'object') {
    opts.responseFormat = body.response_format;
  }
  if (body && Array.isArray(body.tools)) opts.tools = body.tools.slice(0, 64);
  if (body && body.tool_choice != null) opts.toolChoice = body.tool_choice;
  if (body && body.verbosity) opts.verbosity = String(body.verbosity).slice(0, 20);
  return opts;
}

// ════════════════════════════════════════════════════════════
// OPENROUTER CALLER — free models (Nemotron Ultra, Qwen3 Coder, etc.)
// ════════════════════════════════════════════════════════════

async function callOpenRouter(messages, env, model, opts) {
  opts = opts || {};
  if (!env.OPENROUTER_API_KEY) {
    return { ok: false, status: 401, provider: 'openrouter', model: model,
      text: '{"error":{"message":"no openrouter key"}}' };
  }
  // Free models end in `:free`; anything else draws on prepaid credit, so it
  // stays off until the operator asks for it.
  if (!String(model || '').endsWith(':free') && !opts.allowPaid && !paidOpenRouterAllowed(env)) {
    return { ok: false, status: 0, provider: 'openrouter', model: model,
      text: '{"error":{"message":"paid model skipped; set OPENROUTER_ALLOW_PAID=1 to allow it"}}' };
  }
  const deadline = opts.deadline || (Date.now() + (opts.deadlineMs || PROVIDER_TOTAL_BUDGET_MS));
  const baseUrl = String(opts.openRouterBaseUrl || (env && env.OPENROUTER_BASE_URL) ||
    OPENROUTER_GLOBAL_BASE_URL).replace(/\/+$/, '');
  const provider = Object.assign({}, openRouterProviderPolicy(env), opts.provider || {});
  const requestBody = {
    model: model,
    messages: messages,
    max_tokens: opts.maxTokens || DEFAULT_MAX_TOKENS,
    temperature: opts.temperature != null ? opts.temperature : 0.5,
    provider: provider
  };
  if (opts.responseFormat) requestBody.response_format = opts.responseFormat;
  if (opts.reasoningEffort) requestBody.reasoning_effort = opts.reasoningEffort;
  if (opts.tools) requestBody.tools = opts.tools;
  if (opts.toolChoice != null) requestBody.tool_choice = opts.toolChoice;
  if (opts.verbosity) requestBody.verbosity = opts.verbosity;
  const body = JSON.stringify(requestBody);
  let last = null;
  for (let attempt = 0; attempt < 2; attempt++) {
    const remaining = deadline - Date.now();
    if (remaining <= 0) break;
    try {
      const res = await fetchWithTimeout(baseUrl + '/chat/completions', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': 'Bearer ' + env.OPENROUTER_API_KEY,
          'HTTP-Referer': 'https://void-ai-proxy.jacoboliverrevellangel.workers.dev',
          'X-Title': 'VOIDAI'
        },
        body: body
      }, Math.min(opts.providerTimeoutMs || PROVIDER_TIMEOUT_MS, remaining));
      const text = await res.text();
      if (res.status === 204 || res.status === 205 || (res.ok && !text.trim())) {
        last = { ok: false, status: 502, provider: 'openrouter', model: model,
          text: '{"error":{"message":"empty openrouter response"}}' };
      } else {
        last = { ok: res.ok, status: res.status, provider: 'openrouter', model: model,
          text: text, retryAfter: retryAfterMs(res) };
      }
      if (!last.ok && RETRYABLE_PROVIDER_STATUS.has(last.status) && attempt === 0) {
        await sleep(providerDelay(attempt, last.retryAfter));
        continue;
      }
      return last;
    } catch (e) {
      const timedOut = e && e.name === 'AbortError';
      last = { ok: false, status: timedOut ? 504 : 0, provider: 'openrouter', model: model,
        text: '{"error":{"message":"' + redactSecrets(timedOut ? 'openrouter timeout' : (e.message || 'openrouter error'), env) + '"}}' };
      if (attempt === 0) {
        await sleep(providerDelay(attempt, 0));
        continue;
      }
    }
  }
  return last || { ok: false, status: 504, provider: 'openrouter', model: model,
    text: '{"error":{"message":"openrouter unavailable"}}' };
}

async function resolveOwnModel(env) {
  let base = env && env.OWN_MODEL_URL ? String(env.OWN_MODEL_URL) : '';
  let model = (env && env.OWN_MODEL_NAME) || 'voidai-astra';
  if (!base) {
    const rows = await loadModelRegistry(env);
    const row = rows.find(function (r) {
      return r && (r.id === 'voidai-astra' || r.name === 'VOIDAI Astra' || r.id === 'voidai-phb');
    });
    if (row) {
      base = row.base_url || '';
      model = row.model || model;
    }
  }
  base = String(base || '').replace(/\/+$/, '');
  if (base && !safeRemoteUrl(base)) base = '';
  return { base: base, model: model };
}

async function callOwnModel(messages, env, opts) {
  if (!env) return null;
  opts = opts || {};
  const own = await resolveOwnModel(env);
  if (!own.base) return null;
  const deadline = opts.deadline || (Date.now() + (opts.deadlineMs || PROVIDER_TOTAL_BUDGET_MS));
  const remaining = deadline - Date.now();
  if (remaining <= 0) {
    return { ok: false, status: 504, provider: 'voidai-own', model: own.model,
      text: JSON.stringify({ error: { message: 'own model deadline exceeded' } }) };
  }
  const base = own.base;
  const url = /\/v1\/chat\/completions$/.test(base) ? base : base + '/v1/chat/completions';
  const headers = { 'Content-Type': 'application/json' };
  if (env.OWN_MODEL_KEY) {
    headers.Authorization = 'Bearer ' + env.OWN_MODEL_KEY;
    headers['X-VOID-KEY'] = env.OWN_MODEL_KEY;
  }
  if (env.OWN_MODEL_REFERER) headers['HTTP-Referer'] = env.OWN_MODEL_REFERER;
  if (env.OWN_MODEL_TITLE) headers['X-Title'] = env.OWN_MODEL_TITLE;
  const payload = {
    model: own.model,
    messages: messages,
    max_tokens: Math.min(Number(opts.maxTokens) || 1024, 4096),
    temperature: opts.temperature != null ? opts.temperature : 0.5
  };
  if (isOpenRouterUrl(url)) payload.provider = openRouterProviderPolicy(env);
  const body = JSON.stringify(payload);
  try {
    const res = await fetchWithTimeout(url, { method: 'POST', headers: headers, body: body },
      Math.min(opts.providerTimeoutMs || 20000, remaining));
    const raw = await res.text();
    if (!res.ok || !raw.trim()) {
      return { ok: false, status: res.status || 502, provider: 'voidai-own',
        model: own.model,
        text: JSON.stringify({ error: { message: briefProviderError(raw, res.status) } }) };
    }
    let data = null;
    try { data = JSON.parse(raw); } catch (e) {}
    const text = data && data.choices && data.choices[0] && data.choices[0].message &&
      data.choices[0].message.content;
    if (!text || !String(text).trim()) {
      return { ok: false, status: 502, provider: 'voidai-own',
        model: own.model,
        text: JSON.stringify({ error: { message: 'empty own-model response' } }) };
    }
    return { ok: true, status: 200, provider: 'voidai-own',
      model: (data && data.model) || own.model, text: raw };
  } catch (e) {
    const timedOut = e && e.name === 'AbortError';
    return { ok: false, status: timedOut ? 504 : 0, provider: 'voidai-own',
      model: own.model,
      text: JSON.stringify({ error: { message: timedOut ? 'own model timeout' : redactSecrets(e.message || 'own model error', env) } }) };
  }
}

async function callPollinationsText(messages, env, opts) {
  opts = opts || {};
  const deadline = opts.deadline || (Date.now() + (opts.deadlineMs || PROVIDER_TOTAL_BUDGET_MS));
  const remaining = deadline - Date.now();
  if (remaining <= 0) {
    return { ok: false, status: 504, provider: 'pollinations', model: 'openai',
      text: JSON.stringify({ error: { message: 'pollinations deadline exceeded' } }) };
  }
  const body = JSON.stringify({
    model: (env && env.POLLINATIONS_TEXT_MODEL) || 'openai',
    messages: messages,
    max_tokens: Math.min(Number(opts.maxTokens) || 1024, 2048),
    temperature: opts.temperature != null ? opts.temperature : 0.5
  });
  try {
    const headers = { 'Content-Type': 'application/json' };
    if (env && env.POLLINATIONS_API_KEY) headers.Authorization = 'Bearer ' + env.POLLINATIONS_API_KEY;
    const res = await fetchWithTimeout('https://text.pollinations.ai/openai', {
      method: 'POST',
      headers: headers,
      body: body
    }, Math.min(opts.providerTimeoutMs || 15000, remaining));
    const raw = await res.text();
    if (!res.ok || !raw.trim()) {
      return { ok: false, status: res.status || 502, provider: 'pollinations', model: 'openai',
        text: JSON.stringify({ error: { message: briefProviderError(raw, res.status) } }) };
    }
    let data = null;
    try { data = JSON.parse(raw); } catch (e) {}
    const text = data && data.choices && data.choices[0] && data.choices[0].message &&
      data.choices[0].message.content;
    if (!text || !String(text).trim()) {
      return { ok: false, status: 502, provider: 'pollinations', model: 'openai',
        text: JSON.stringify({ error: { message: 'empty pollinations response' } }) };
    }
    return { ok: true, status: 200, provider: 'pollinations',
      model: (data && data.model) || 'openai', text: raw };
  } catch (e) {
    const timedOut = e && e.name === 'AbortError';
    return { ok: false, status: timedOut ? 504 : 0, provider: 'pollinations', model: 'openai',
      text: JSON.stringify({ error: { message: timedOut ? 'pollinations timeout' : redactSecrets(e.message || 'pollinations error', env) } }) };
  }
}

async function callOpenRouterFallback(messages, env, opts) {
  if (!env.OPENROUTER_API_KEY) return null;
  const models = [
    env.OPENROUTER_FALLBACK_MODEL || 'nvidia/nemotron-3.5-lightning:free',
    env.OPENROUTER_ULTRA_MODEL || 'nvidia/nemotron-3-ultra-550b-a55b:free',
    'google/gemma-4-31b-it:free',
    'google/gemma-4-26b-a4b-it:free',
    'nvidia/nemotron-3.5-super-vl:free',
    'baidu/ernie-5.5-flash-preview:free',
    'particle-ai/particle-1:free',
    'scaledown/toolcall:free'
  ];
  const seen = {};
  for (const model of models) {
    if (!model || seen[model]) continue;
    seen[model] = true;
    if (opts && opts.deadline && Date.now() >= opts.deadline) break;
    try {
      const result = await callOpenRouter(messages, env, model, opts || {});
      if (result && result.ok && extractContent(result)) return result;
    } catch (e) {}
  }
  return null;
}

export default {
  async fetch(request, env, ctx) {
    try {
    try { BRAIN.tick(); BRAIN.stimulate('reflex', 0.5); } catch(e) {}

    if (request.method === 'OPTIONS') {
      return new Response(null, { headers: {
        'Access-Control-Allow-Origin': '*',
        'Access-Control-Allow-Methods': 'GET, POST, OPTIONS',
        'Access-Control-Allow-Headers': 'Content-Type, X-VOID-KEY, Authorization'
      }});
    }

    // Supabase renamed the anon key to "publishable"; both must resolve to the
    // same binding or every sbFetch/authenticateUser call silently degrades.
    if (!env.SUPABASE_ANON_KEY && env.SUPABASE_PUBLISHABLE_KEY) {
      env = Object.assign({}, env, { SUPABASE_ANON_KEY: env.SUPABASE_PUBLISHABLE_KEY });
    }

    const key = request.headers.get('X-VOID-KEY') || '';
    const authed = keyConfigured(env.VOIDAI) && timingSafeEqual(key, env.VOIDAI);
    const authUser = await authenticateUser(request, env);
    const requestEnv = authUser
      ? Object.assign({}, env, { SUPABASE_TOKEN: authUser.token })
      : env;
    const openRouterBase = openRouterBaseUrl(env, request);

    const ip = request.headers.get('CF-Connecting-IP') || 'unknown';
    // The in-memory bucket below is per-isolate, so it cannot bound a
    // distributed caller. The platform limiter is the authoritative one.
    if (env.CHAT_LIMITER) {
      try {
        const rl = await env.CHAT_LIMITER.limit({ key: ip });
        if (!rl.success) return json({ error: { message: 'rate limit' } }, 429);
      } catch (e) {}
    }
    const now = Date.now();
    const b = rateBuckets.get(ip) || { count: 0, reset: now + RATE_WINDOW };
    if (now > b.reset) { b.count = 0; b.reset = now + RATE_WINDOW; }
    b.count++;
    rateBuckets.set(ip, b);
    if (b.count > RATE_MAX) return json({ error: { message: 'rate limit' } }, 429);

    if (new URL(request.url).pathname === '/health' && request.method === 'GET') {
      return json({
        status: 'ok',
        version: WORKER_VERSION,
        model: DEFAULT_MODEL,
        fast_model: env.FAST_MODEL || FAST_MODEL,
        provider: 'groq',
        openrouter_region: openRouterRegion(env, request),
        openrouter_zdr: openRouterProviderPolicy(env).zdr === true,
        premium_enabled: premiumEnabled(env),
        premium_model: premiumModel(env),
        fallback: providerFallbacks(env).join(', ') || 'none',
        fallbacks: providerFallbacks(env),
        persona: 'phb-human-agent-v2',
        search: true,
        search_providers: searchProviders(env),
        modes: ['fast','deep','research','companion','ultra','coder','mini','github','predict','protein','builder','geometric','mythic'],
        consciousness: true,
        brain_module: true,
        resonance_layers: 6,
        activation_bits: 64,
        topology_mapped: true,
        protein_design_llm: true,
        physics: true,
        medical: 'triage_only',
        conversation_sync: true,
        legal_acceptance: true,
        terms_version: LEGAL_TERMS_VERSION,
        privacy_version: LEGAL_PRIVACY_VERSION,
        source_route: !!(env.CF_ACCOUNT_ID && env.CF_SOURCE_TOKEN),
        capabilities_route: true,
        self_knowledge: true
      });
    }

    if (new URL(request.url).pathname === '/voidai-gpt' && request.method === 'GET') {
      return json({
        ok: true,
        model: 'voidai-gpt',
        base_model: VOIDAI_GPT_MODEL,
        provider: 'cloudflare-worker',
        backend: providerFallbacks(env),
        hosted: true,
        persona: 'VOIDAI Astra',
        custom_full_weights: false,
        endpoints: ['/voidai-gpt']
      });
    }

    if (new URL(request.url).pathname === '/voidai-gpt' && request.method === 'POST') {
      if (!authed && !authUser) return json({ error: { message: 'unauthorized' } }, 401);
      let gptBody;
      try { gptBody = await request.json(); }
      catch (e) { return json({ error: { message: 'invalid json' } }, 400); }
      const rawMessages = Array.isArray(gptBody.messages) ? gptBody.messages : [];
      const gptMessages = [{ role: 'system', content: VOIDAI_GPT_SYSTEM_PROMPT }];
      rawMessages.slice(-40).forEach(function (m) {
        if (!m || m.role === 'system' || m.content == null) return;
        let content = m.content;
        if (Array.isArray(content)) content = content.map(function (part) { return (part && part.text) || ''; }).join(' ');
        content = String(content || '').trim();
        if (!content) return;
        gptMessages.push({ role: m.role === 'assistant' ? 'assistant' : 'user', content: content.slice(0, 60000) });
      });
      if (gptMessages.length < 2) return json({ error: { message: 'messages is required' } }, 400);
      const gptUser = gptMessages.slice().reverse().find(function (m) { return m.role === 'user'; });
      const gptUserText = gptUser ? userIntentText(gptUser.content) : '';
      if (gptUserText && wantsStateReport(gptUserText)) {
        const stateAnswer = wantsSelfModel(gptUserText)
          ? selfModelAnswer(defaultMindState(), BRAIN.resonance())
          : describeDetail(defaultMindState(), BRAIN.resonance());
        const stateChars = gptMessages.reduce(function (n, m) { return n + m.content.length; }, 0) + stateAnswer.length;
        return json({
          id: 'chatcmpl-voidai-state-' + Date.now(),
          object: 'chat.completion',
          created: Math.floor(Date.now() / 1000),
          model: 'voidai-gpt',
          mode: 'state',
          model_used: 'voidai-state',
          choices: [{ index: 0, message: { role: 'assistant', content: stateAnswer }, finish_reason: 'stop' }],
          usage: {
            prompt_tokens: Math.ceil(stateChars / 4),
            completion_tokens: Math.ceil(stateAnswer.length / 4),
            total_tokens: Math.ceil(stateChars / 4)
          }
        });
      }
      if (gptUserText && wantsTempleAudit(gptUserText)) {
        const templeAnswer = templeAuditAnswer();
        return json({
          id: 'chatcmpl-voidai-temple-' + Date.now(),
          object: 'chat.completion',
          created: Math.floor(Date.now() / 1000),
          model: 'voidai-gpt',
          mode: 'temple-audit',
          model_used: 'voidai-temple-audit',
          choices: [{ index: 0, message: { role: 'assistant', content: templeAnswer }, finish_reason: 'stop' }],
          usage: { prompt_tokens: 0, completion_tokens: Math.ceil(templeAnswer.length / 4), total_tokens: Math.ceil(templeAnswer.length / 4) }
        });
      }
      const gptMax = Math.max(1024, Math.min(Number(gptBody.max_tokens) || 1024, 4096));
      const gptTemp = Math.max(0, Math.min(Number(gptBody.temperature) || 0.7, 1.5));
      let result = await callGroqAuto(env, gptMessages, VOIDAI_GPT_MODEL, {
        maxTokens: gptMax, temperature: gptTemp, deadlineMs: 45000
      });
      let text = extractContent(result);
      if (result && result.ok && !text) {
        // gpt-oss reasoning models can spend the whole budget on reasoning and
        // return empty content. Retry once with a larger budget and a direct ask.
        const retryMax = Math.min(Math.max(gptMax * 2, 2048), 4096);
        result = await callGroqAuto(env, gptMessages, VOIDAI_GPT_MODEL, {
          maxTokens: retryMax, temperature: 0.3, deadlineMs: 45000
        });
        text = extractContent(result);
      }
      if (!result || !result.ok || !text) {
        return json({ error: { message: 'voidai-gpt: ' + (result ? briefProviderError(result.text, result.status) : 'no result') } }, 502);
      }
      const promptChars = gptMessages.reduce(function (n, m) { return n + m.content.length; }, 0);
      return json({
        id: 'chatcmpl-voidai-' + Date.now(),
        object: 'chat.completion',
        created: Math.floor(Date.now() / 1000),
        model: 'voidai-gpt',
        choices: [{ index: 0, message: { role: 'assistant', content: text }, finish_reason: 'stop' }],
        usage: {
          prompt_tokens: Math.ceil(promptChars / 4),
          completion_tokens: Math.ceil(text.length / 4),
          total_tokens: Math.ceil((promptChars + text.length) / 4)
        }
      });
    }

    if (new URL(request.url).pathname === '/sync/status' && request.method === 'GET') {
      const syncKey = request.headers.get('X-VOID-KEY') || '';
      if (!timingSafeEqual(syncKey, env.VOIDAI) && !(await authenticateUser(request, env))) {
        return json({ error: { message: 'unauthorized' } }, 401);
      }
      const models = await loadModelRegistry(env);
      const astra = models.find(function (r) {
        return r && (r.id === 'voidai-astra' || r.name === 'VOIDAI Astra');
      });
      return json({
        ok: true,
        version: WORKER_VERSION,
        cloudflare: { worker: true, deployed: true },
        supabase: {
          configured: !!(env.SUPABASE_URL && env.SUPABASE_ANON_KEY),
          model_registry: models.length,
          model_registry_ready: models.length > 0,
          hint: models.length ? null : 'Apply supabase/schema.sql with ./scripts/sync_supabase.sh to create voidai_models.',
          conversation_sync: true
        },
        own_model: {
          configured: !!(env.OWN_MODEL_URL || (astra && astra.base_url)),
          name: env.OWN_MODEL_NAME || (astra && astra.model) || null,
          primary: env.OWN_MODEL_PRIMARY === '1',
          source: env.OWN_MODEL_URL ? 'worker_secret' : (astra ? 'supabase_registry' : 'none')
        }
      });
    }

    if (new URL(request.url).pathname === '/connections/status' && request.method === 'GET') {
      if (!authed && !authUser) return json({ error: { message: 'unauthorized' } }, 401);
      const userLinks = await loadUserConnectionLinks(env, authUser);
      return json(connectionConfig(env, authUser, userLinks));
    }

    if (new URL(request.url).pathname === '/connections/link' && request.method === 'POST') {
      if (!authUser) return json({ error: { message: 'sign in with GitHub to link a per-user account' } }, 401);
      let linkBody;
      try { linkBody = await request.json(); }
      catch (e) { return json({ error: { message: 'invalid json' } }, 400); }
      const provider = String((linkBody && linkBody.provider) || '').toLowerCase();
      const account = String((linkBody && linkBody.account) || '').trim();
      if (['github', 'huggingface', 'hf', 'openhands', 'allhands'].indexOf(provider) === -1) {
        return json({ ok: false, error: 'unknown provider' }, 400);
      }
      if (!/^[A-Za-z0-9][A-Za-z0-9_.@:-]{0,79}$/.test(account)) {
        return json({ ok: false, error: 'account must be 1-80 identifier characters' }, 400);
      }
      const canonical = provider === 'hf' ? 'huggingface' : (provider === 'allhands' ? 'openhands' : provider);
      try {
        await saveUserConnectionLink(env, authUser, canonical, account);
      } catch (e) {
        return json({ ok: false, error: 'link_not_saved', detail: redactSecrets(String(e), env) }, 503);
      }
      const userLinks = await loadUserConnectionLinks(env, authUser);
      return json({ ok: true, provider: canonical, account: account, user_links: userLinks,
        note: 'Account link only. Provider credentials stay Worker-owned.' });
    }

    if (new URL(request.url).pathname === '/connections/probe' && request.method === 'POST') {
      if (!authed && !authUser) return json({ error: { message: 'unauthorized' } }, 401);
      let connectionBody;
      try { connectionBody = await request.json(); }
      catch (e) { return json({ error: { message: 'invalid json' } }, 400); }
      const probe = await probeConnections(env, authUser, connectionBody && connectionBody.service);
      return json(probe, probe.ok ? 200 : (probe.status || 400));
    }

    if (new URL(request.url).pathname === '/cloud/status' && request.method === 'GET') {
      if (!isAdminKey(request, env)) return json({ error: { message: 'owner key required' } }, 403);
      var cloudTargets = Object.keys(CLOUD_WORKFLOWS);
      var cloudRuns = [];
      for (var ci = 0; ci < cloudTargets.length; ci++) {
        cloudRuns.push(await cloudWorkflowStatus(env, cloudTargets[ci]));
      }
      return json({
        ok: true,
        architecture: 'github-actions-runner + cloudflare-worker + supabase + huggingface',
        local_compute: { cpu: 0, gpu: 0 },
        enabled: cloudConfigured(env),
        repo: cloudRepo(env),
        targets: CLOUD_WORKFLOWS,
        model_build: {
          enabled: cloudModelConfigured(env),
          owner_only: true,
          workflow: CLOUD_WORKFLOWS.model,
          base: env.CLOUD_MODEL_BASE || 'Qwen/Qwen3-8B',
          hf_repo: env.CLOUD_MODEL_HF_REPO || null
        },
        runs: cloudRuns,
        own_model: {
          configured: !!(env.OWN_MODEL_URL),
          name: env.OWN_MODEL_NAME || null,
          primary: env.OWN_MODEL_PRIMARY === '1'
        },
        note: 'Cloud builds run on GitHub Actions. The client requests them; it does not run them locally.'
      });
    }

    if (new URL(request.url).pathname === '/cloud/build' && request.method === 'POST') {
      if (!isAdminKey(request, env)) return json({ error: { message: 'owner key required' } }, 403);
      var cloudBody;
      try { cloudBody = await request.json(); }
      catch (e) { return json({ error: { message: 'invalid json' } }, 400); }
      var buildResult = await dispatchCloudWorkflow(env, String((cloudBody && cloudBody.target) || '').toLowerCase());
      return json(buildResult, buildResult.ok ? 202 : (buildResult.status || 502));
    }

    if (new URL(request.url).pathname === '/protein/status' && request.method === 'GET') {
      if (!authed && !authUser) return json({ error: { message: 'unauthorized' } }, 401);
      return json({
        ok: true,
        phase: 2,
        esmfold: true,
        design_backend: env.PROTEIN_DESIGN_URL ? 'external' : 'cpu_heuristic',
        design_modes: ['cpu_heuristic', 'external_gpu', 'llm_reasoning'],
        llm_design: true,
        gpu_required_for_cpu_design: false,
        max_sequence: PROTEIN_MAX_SEQUENCE,
        max_designs: 24,
        safety: 'benign, non-pathogenic targets only',
        disclaimer: 'Computational predictions are not wet-lab validation.'
      });
    }

    if (new URL(request.url).pathname === '/protein/fold' && request.method === 'POST') {
      if (!authed && !authUser) return json({ error: { message: 'unauthorized' } }, 401);
      let pbody;
      try { pbody = await request.json(); }
      catch (e) { return json({ error: { message: 'invalid json' } }, 400); }

      const safety = proteinSafetyError(pbody);
      if (safety) return json({ error: { message: safety, code: 'biosecurity_block' } }, 403);

      const clean = cleanProteinSequence(pbody && pbody.sequence);
      if (clean.error) return json({ error: { message: clean.error } }, 400);

      const folded = await foldProteinSequence(clean.sequence);
      if (!folded.ok) {
        return json({ error: { message: folded.error || 'ESMFold failed' } }, folded.status || 502);
      }

      return json({
        ok: true,
        mode: 'protein_fold',
        engine: 'ESMFold v1 via ESM Atlas',
        name: String((pbody && pbody.name) || 'protein').slice(0, 80),
        length: clean.sequence.length,
        pdb: folded.pdb,
        disclaimer: 'Computational structure prediction only. Not a binding, function, or wet-lab validation.',
        safety: { benign_attestation: true, target_screened: true, sequence_screened: false }
      });
    }

    if (new URL(request.url).pathname === '/protein/design' && request.method === 'POST') {
      if (!authed && !authUser) return json({ error: { message: 'unauthorized' } }, 401);
      let pbody;
      try { pbody = await request.json(); }
      catch (e) { return json({ error: { message: 'invalid json' } }, 400); }

      const safety = proteinSafetyError(pbody);
      if (safety) return json({ error: { message: safety, code: 'biosecurity_block' } }, 403);

      if (env.PROTEIN_DESIGN_URL) {
        const proxied = await proxyProteinDesign(pbody || {}, env);
        return new Response(proxied.text, {
          status: proxied.status,
          headers: {
            'Content-Type': 'application/json',
            'Access-Control-Allow-Origin': '*'
          }
        });
      }

      const designed = await designProteinCPU(pbody || {}, env);
      return json(designed.body, designed.status);
    }

    if (new URL(request.url).pathname === '/protein/design-llm' && request.method === 'POST') {
      if (!authed && !authUser) return json({ error: { message: 'unauthorized' } }, 401);
      let pbody;
      try { pbody = await request.json(); }
      catch (e) { return json({ error: { message: 'invalid json' } }, 400); }

      const safety = proteinSafetyError(pbody);
      if (safety) return json({ error: { message: safety, code: 'biosecurity_block' } }, 403);
      const target = String((pbody && pbody.target) || '').trim().slice(0, 300);
      if (!target) return json({ error: { message: 'target is required' } }, 400);
      let seed = '';
      if (pbody && pbody.seed_sequence) {
        const cleaned = cleanProteinSequence(pbody.seed_sequence);
        if (cleaned.error) return json({ error: { message: cleaned.error } }, 400);
        seed = cleaned.sequence;
      }

      const messages = [
        { role: 'system', content: 'You are VOIDAI PROTEIN STUDIO. You design benign, non-pathogenic protein candidates with sequence and structure reasoning only. Never call or imply a specialized biology model. Return JSON only.' },
        { role: 'user', content: proteinDesignPrompt(target, seed) }
      ];
      const opts = { maxTokens: 3000, temperature: 0.35, responseFormat: { type: 'json_object' } };
      let result = await callGroqAuto(env, messages, DEFAULT_MODEL, opts);
      if (!result.ok && result.status === 400) {
        // Some providers reject response_format; retry with the same strict prompt.
        result = await callGroqAuto(env, messages, DEFAULT_MODEL, { maxTokens: 3000, temperature: 0.35 });
      }
      if (!result.ok) {
        return json({ error: { message: 'protein reasoning failed: ' + briefProviderError(result.text, result.status), code: 'model_error' } }, 502);
      }
      let content = extractContent(result);
      let design = normalizeProteinDesignPayload(parseProteinDesignJson(content));
      if (!design) {
        const repairMessages = [
          { role: 'system', content: 'You repair invalid JSON. Return only one valid JSON object. Do not add markdown or prose.' },
          { role: 'user', content: 'Schema: ' + proteinDesignPrompt(target, seed) + '\n\nInvalid output to repair:\n' + String(content || '').slice(0, 7000) }
        ];
        const repaired = await callGroqAuto(env, repairMessages, DEFAULT_MODEL, { maxTokens: 3000, temperature: 0 });
        if (repaired.ok) {
          content = extractContent(repaired);
          design = normalizeProteinDesignPayload(parseProteinDesignJson(content));
          if (design) result = repaired;
        }
      }
      if (!design) {
        return json({ error: { message: 'The model did not return a usable protein design JSON payload. Retry once.', code: 'invalid_design_json' } }, 502);
      }
      let model = DEFAULT_MODEL;
      try {
        const parsed = JSON.parse(result.text || '{}');
        model = parsed.model || model;
      } catch (e) {}
      return json({
        ok: true,
        engine: 'VOIDAI reasoning + code',
        model: model,
        design: design,
        no_specialized_biology_models: true,
        disclaimer: 'Model-proposed sequence and topology only. The 3D view is a schematic built from that topology, not a predicted atomic structure. No ESMFold, docking, ipSAE, pLDDT, binding measurement, or wet-lab validation is implied.'
      });
    }

    if (new URL(request.url).pathname === '/legal/version' && request.method === 'GET') {
      return json({
        terms_version: LEGAL_TERMS_VERSION,
        privacy_version: LEGAL_PRIVACY_VERSION,
        effective_date: '2026-12-06'
      });
    }

    if (new URL(request.url).pathname === '/legal/accept' && request.method === 'POST') {
      if (!authed && !authUser) return json({ error: { message: 'unauthorized' } }, 401);
      let lbody;
      try { lbody = await request.json(); }
      catch (e) { return json({ error: { message: 'invalid json' } }, 400); }
      const termsVersion = String(lbody.terms_version || '').trim().slice(0, 40);
      const privacyVersion = String(lbody.privacy_version || '').trim().slice(0, 40);
      if (termsVersion !== LEGAL_TERMS_VERSION || privacyVersion !== LEGAL_PRIVACY_VERSION) {
        return json({
          ok: false,
          error: { message: 'terms version mismatch' },
          terms_version: LEGAL_TERMS_VERSION,
          privacy_version: LEGAL_PRIVACY_VERSION
        }, 409);
      }
      const acceptance = {
        user_id: authUser && authUser.id ? authUser.id : safeUserId(lbody.user_id),
        terms_version: termsVersion,
        privacy_version: privacyVersion,
        accepted_at: new Date().toISOString(),
        ip: ip && ip !== 'unknown' ? String(ip).slice(0, 64) : null,
        user_agent: String(request.headers.get('User-Agent') || '').slice(0, 300),
        source: String(lbody.source || 'web').slice(0, 40)
      };
      if (!env.SUPABASE_URL) {
        console.error('legal_accept_write_failed', { reason: 'supabase_not_configured' });
        return json({ ok: true, stored: false, reason: 'supabase_not_configured' });
      }
      try {
        const res = await sbLegalFetch(env, '/rest/v1/voidai_legal_acceptances', {
          method: 'POST',
          headers: { 'Prefer': 'return=minimal' },
          body: JSON.stringify(acceptance)
        });
        if (!res.ok) {
          var errText = '';
          try { errText = await res.text(); } catch (e) {}
          var errInfo = {};
          try { errInfo = JSON.parse(errText); } catch (e) {}
          var supabaseMessage = redactSecrets(String(errInfo.message || errText || ''), env).slice(0, 300);
          console.error('legal_accept_write_failed', {
            reason: 'supabase_write_failed',
            status: res.status,
            code: errInfo.code || null,
            message: supabaseMessage
          });
          return json({
            ok: true,
            stored: false,
            reason: 'supabase_write_failed',
            status: res.status,
            supabase: {
              code: errInfo.code || null,
              message: supabaseMessage
            }
          });
        }
        return json({ ok: true, stored: true });
      } catch (e) {
        console.error('legal_accept_write_failed', {
          reason: 'supabase_error',
          message: redactSecrets(String(e && e.message || e || ''), env).slice(0, 300)
        });
        return json({ ok: true, stored: false, reason: 'supabase_error' });
      }
    }

    if (new URL(request.url).pathname === '/conversations/list' && request.method === 'POST') {
      if (!authed && !authUser) return json({ error: { message: 'unauthorized' } }, 401);
      let cbody;
      try { cbody = await request.json(); }
      catch (e) { return json({ error: { message: 'invalid json' } }, 400); }
      if (!authUser) {
        return json({ ok: true, guest: true, conversations: [] });
      }
      const uid = authUser.id;
      const listDiag = {};
      const conversations = await listArchivedConversations(requestEnv, uid, listDiag);
      if (listDiag.failed) {
        console.error('conversation_list_read_failed', {
          status: listDiag.status, code: listDiag.code, count: 0, kind: 'list'
        });
      }
      return json({
        ok: true,
        user_id: uid,
        conversations: conversations,
        degraded: !!listDiag.failed,
        failed: listDiag.failed ? 1 : 0,
        status: listDiag.failed ? listDiag.status : null,
        code: listDiag.failed ? listDiag.code : null
      });
    }

    if (new URL(request.url).pathname === '/conversations/save' && request.method === 'POST') {
      if (!authed && !authUser) return json({ error: { message: 'unauthorized' } }, 401);
      let cbody;
      try { cbody = await request.json(); }
      catch (e) { return json({ error: { message: 'invalid json' } }, 400); }
      if (!authUser) {
        return json({ error: { message: 'signed-in user is required' } }, 401);
      }
      const uid = authUser.id;
      const normalized = normalizeArchivedConversation(cbody.conversation);
      if (normalized.error) {
        return json({ error: { message: normalized.error } }, normalized.error.indexOf('too large') >= 0 ? 413 : 400);
      }
      const saved = await upsertArchivedConversation(requestEnv, uid, normalized);
      if (!saved) return json({ error: { message: 'conversation archive failed' } }, 502);
      await pruneArchivedConversations(requestEnv, uid);
      return json({ ok: true, user_id: uid, id: normalized.id, updated: normalized.updated });
    }

    if (new URL(request.url).pathname === '/conversations/save-all' && request.method === 'POST') {
      if (!authed && !authUser) return json({ error: { message: 'unauthorized' } }, 401);
      let cbody;
      try { cbody = await request.json(); }
      catch (e) { return json({ error: { message: 'invalid json' } }, 400); }
      if (!authUser) {
        return json({ error: { message: 'signed-in user is required' } }, 401);
      }
      const uid = authUser.id;
      const source = Array.isArray(cbody.conversations) ? cbody.conversations.slice(0, MAX_ARCHIVE_CONVERSATIONS) : [];
      var normalizedList = [];
      var skipped = 0;
      for (var ci = 0; ci < source.length; ci++) {
        var normalized = normalizeArchivedConversation(source[ci]);
        if (normalized.error) { skipped++; continue; }
        normalizedList.push(normalized);
      }
      var saved = 0;
      // One bulk insert per 10 rows keeps the whole sync below Cloudflare's
      // subrequest ceiling. Prune removes any older duplicate rows afterwards.
      for (var bi = 0; bi < normalizedList.length; bi += 10) {
        var chunk = normalizedList.slice(bi, bi + 10);
        var chunkResult = await bulkInsertArchivedConversations(requestEnv, uid, chunk);
        if (chunkResult.ok) {
          saved += chunk.length;
        } else {
          skipped += chunk.length;
          console.error('conversation_sync_write_failed', {
            status: chunkResult.status,
            code: chunkResult.code,
            count: chunk.length,
            kind: 'bulk_insert'
          });
        }
      }
      await pruneArchivedConversations(requestEnv, uid);
      return json({ ok: true, user_id: uid, saved: saved, skipped: skipped });
    }

    if (new URL(request.url).pathname === '/conversations/delete' && request.method === 'POST') {
      if (!authed && !authUser) return json({ error: { message: 'unauthorized' } }, 401);
      let cbody;
      try { cbody = await request.json(); }
      catch (e) { return json({ error: { message: 'invalid json' } }, 400); }
      if (!authUser) {
        return json({ error: { message: 'signed-in user is required' } }, 401);
      }
      const uid = authUser.id;
      const singleId = String((cbody && cbody.id) || '').trim();
      const rawIds = Array.isArray(cbody && cbody.ids) ? cbody.ids : [singleId];
      const ids = rawIds.map(function (value) { return String(value || '').trim(); })
        .filter(function (value) { return /^[a-zA-Z0-9_-]{1,80}$/.test(value); })
        .slice(0, 200);
      if (!cbody || !ids.length) {
        return json({ error: { message: 'conversation id is required' } }, 400);
      }
      var deleted = 0;
      if (ids.length === 1) {
        if (await deleteArchivedConversation(requestEnv, uid, ids[0])) deleted = 1;
      } else if (await deleteArchivedConversations(requestEnv, uid, ids)) {
        deleted = ids.length;
      }
      if (!deleted) return json({ error: { message: 'conversation delete failed' } }, 502);
      return json({ ok: true, user_id: uid, id: singleId || ids[0], deleted: deleted });
    }

    if (new URL(request.url).pathname === '/source') {
      if (request.method !== 'GET') {
        return new Response(null, { status: 405, headers: { 'Allow': 'GET', 'Access-Control-Allow-Origin': '*' } });
      }
      if (!isAdminKey(request, env)) {
        return Response.json({ error: 'unauthorized' }, { status: 401 });
      }
      const cacheKey = new Request(new URL(request.url).origin + '/__voidai_source_cache', { method: 'GET' });
      const cached = await caches.default.match(cacheKey);
      if (cached) {
        const hdrs = new Headers(cached.headers);
        hdrs.set('X-Cache', 'HIT');
        return new Response(cached.body, { status: 200, headers: hdrs });
      }
      const cfAccount = env.CF_ACCOUNT_ID || '';
      const cfToken = env.CF_SOURCE_TOKEN || '';
      const baseApi = 'https://api.cloudflare.com/client/v4/accounts/' + cfAccount + '/workers/scripts/void-ai-proxy/content';
      const authHeaders = { 'Authorization': 'Bearer ' + cfToken };
      let srcResp;
      try {
        srcResp = await fetchWithTimeout(baseApi + '/v2', { headers: authHeaders }, 10000);
        if (srcResp.status === 404) {
          srcResp = await fetchWithTimeout(baseApi, { headers: authHeaders }, 10000);
        }
        if (!srcResp.ok) {
          const errText = await srcResp.text();
          return Response.json({ error: 'source_fetch_failed', upstream_status: srcResp.status, message: redactSecrets(errText, env).slice(0, 500) }, { status: 502, headers: { 'Access-Control-Allow-Origin': '*' } });
        }
        const srcText = await srcResp.text();
        let workerVersion = '';
        let workerLines = 0;
        try {
          const vMatch = srcText.match(/version:\s*['"]([^'"]+)['"]/);
          if (vMatch) workerVersion = vMatch[1];
          workerLines = srcText.split('\n').length;
        } catch (e) {}
        const respHeaders = {
          'Content-Type': 'text/plain; charset=utf-8',
          'Access-Control-Allow-Origin': '*',
          // The source dump is owner-only. A public directive let the edge
          // serve it to anyone for 60s without ever invoking the gate.
          'Cache-Control': 'no-store',
          'X-Cache': 'MISS'
        };
        if (workerVersion) respHeaders['X-Worker-Version'] = workerVersion;
        if (workerLines) respHeaders['X-Worker-Lines'] = String(workerLines);
        const response = new Response(srcText, { status: 200, headers: respHeaders });
        ctx.waitUntil(caches.default.put(cacheKey, response.clone()));
        return response;
      } catch (e) {
        return Response.json({ error: 'source_fetch_failed', upstream_status: 0, message: redactSecrets(e.message || String(e), env).slice(0, 500) }, { status: 502, headers: { 'Access-Control-Allow-Origin': '*' } });
      }
    }

    if (new URL(request.url).pathname === '/init-consciousness' && request.method === 'POST') {
      if (!isAdminKey(request, env)) return json({ error: { message: 'owner key required' } }, 403);
      try {
        var init = await initConsciousnessTables(env);
        return json({ ok: init.ok, message: init.ok ? 'consciousness tables initialized' : 'some statements failed', results: init.results || [] });
      } catch (e) {
        return json({ ok: false, error: redactSecrets(String(e), env) }, 500);
      }
    }

    if (request.method === 'GET' && new URL(request.url).pathname === '/') {
      if (!authed) return json({ ok: true });
      return json({
        status: 'ok',
        model: DEFAULT_MODEL,
        fast_model: env.FAST_MODEL || FAST_MODEL,
        provider: 'groq',
        fallback: providerFallbacks(env).join(', ') || 'none',
        fallbacks: providerFallbacks(env),
        persona: 'phb-human-agent-v2',
        search: true,
        search_providers: searchProviders(env),
        modes: ['fast', 'deep', 'research', 'companion', 'ultra', 'coder', 'mini', 'github', 'predict', 'protein', 'builder', 'geometric', 'mythic'],
        version: WORKER_VERSION,
        source_route: !!(env.CF_ACCOUNT_ID && env.CF_SOURCE_TOKEN),
        consciousness: true,
        physics: true,
        medical: 'triage_only',
        capabilities_route: true,
        self_knowledge: true,
        brain_module: true,
        resonance_layers: 6,
        activation_bits: 64,
        topology_mapped: true
      });
    }

    if (new URL(request.url).pathname === '/diagnose' && request.method === 'GET') {
      if (!authed) return json({ error: { message: 'unauthorized' } }, 401);
      return json({
        ok: true,
        diagnose_version: WORKER_VERSION,
        brain_ok: (function(){try{var r=BRAIN.resonance();return !!(r&&r.phases&&Object.keys(r.phases).length===6)}catch(e){return false}})(),
        topology_ok: (typeof BRAINSTEM_TOPOLOGY === 'object' &&
                      Object.keys(BRAINSTEM_TOPOLOGY.layers).length === 6),
        source_route_ok: await (async function () {
          if (!env.CF_ACCOUNT_ID || !env.CF_SOURCE_TOKEN) return false;
          try {
            const srcUrl = 'https://api.cloudflare.com/client/v4/accounts/' + env.CF_ACCOUNT_ID +
              '/workers/scripts/void-ai-proxy/content/v2';
            const srcResp = await fetchWithTimeout(srcUrl, {
              headers: { 'Authorization': 'Bearer ' + env.CF_SOURCE_TOKEN }
            }, 5000);
            return srcResp.status === 200;
          } catch (e) {
            return false;
          }
        })()
      });
    }

    if (new URL(request.url).pathname === '/diagnose/providers' && request.method === 'GET') {
      if (!authed) return json({ error: { message: 'unauthorized' } }, 401);
      return json({ ok: true, version: WORKER_VERSION, providers: await probeProviders(env) });
    }

    if (new URL(request.url).pathname === '/physics' && request.method === 'GET') {
      if (!authed && !authUser) return json({ error: { message: 'unauthorized' } }, 401);
      return json({
        ok: true,
        formulas: Object.keys(PHYSICS_FORMULAS).sort(),
        aliases: PHYSICS_ALIASES,
        disclosure: PHYSICS_DISCLOSURE
      });
    }

    if (new URL(request.url).pathname === '/physics' && request.method === 'POST') {
      if (!authed && !authUser) return json({ error: { message: 'unauthorized' } }, 401);
      let pbody;
      try { pbody = await request.json(); }
      catch (e) { return json({ error: { message: 'invalid json' } }, 400); }
      const result = solvePhysics(pbody && pbody.formula, (pbody && pbody.args) || pbody || {});
      return json(result, result.ok ? 200 : 400);
    }

    if (new URL(request.url).pathname === '/medical/status' && request.method === 'GET') {
      if (!authed && !authUser) return json({ error: { message: 'unauthorized' } }, 401);
      return json({
        ok: true,
        mode: 'triage_only',
        diagnosis: false,
        prescription: false,
        dosing: false,
        red_flag_count: MEDICAL_RED_FLAGS.length,
        urgent_flag_count: MEDICAL_URGENT_FLAGS.length,
        emergency_numbers: MEDICAL_NUMBERS,
        method: MEDICAL_METHOD,
        disclosure: MEDICAL_DISCLOSURE
      });
    }

    if (new URL(request.url).pathname === '/medical/triage' && request.method === 'POST') {
      if (!authed && !authUser) return json({ error: { message: 'unauthorized' } }, 401);
      let mbody;
      try { mbody = await request.json(); }
      catch (e) { return json({ error: { message: 'invalid json' } }, 400); }
      return json(triageMedical(mbody || {}));
    }

    if (new URL(request.url).pathname === '/brain' && request.method === 'GET') {
      if (!authed && !authUser) {
        return Response.json({ error: 'unauthorized' }, { status: 401 });
      }
      const _uid = authUser && authUser.id ? authUser.id : 'guest';
      const _reflections = await loadRecentReflections(env, _uid);
      const _workingMemory = await loadWorkingMemory(env, _uid);
      const _selfNarrative = await loadSelfNarrative(env, _uid);
      const _ctxForActivation = {
        provider: 'groq',
        mode: 'fast',
        activeCircuits: ['curiosity','focus','openness','rigor','creativity'],
        memory: {
          reflections_loaded: _reflections.length,
          working_memory_loaded: _workingMemory.length,
          self_narrative_present: !!_selfNarrative
        },
        intent: { primary: 'unknown', confidence: 0 }
      };
      return Response.json({
        resonance: BRAIN.resonance(),
        activation: activationVector(_ctxForActivation),
        layers: Object.keys(BRAIN.layers),
        topology: BRAINSTEM_TOPOLOGY,
        vortex: buildVortexSnapshot('brain', 24, 4),
        tick_count: BRAIN.tickCount
      }, {
        headers: { 'Content-Type': 'application/json', 'Access-Control-Allow-Origin': '*' }
      });
    }

    if (new URL(request.url).pathname === '/state' && request.method === 'GET') {
      if (!authed && !authUser) {
        return Response.json({ error: 'unauthorized' }, { status: 401 });
      }
      const resonance = BRAIN.resonance();
      const mind = defaultMindState();
      const _uid = authUser && authUser.id ? authUser.id : 'guest';
      const _reflections = await loadRecentReflections(env, _uid);
      const _workingMemory = await loadWorkingMemory(env, _uid);
      const _selfNarrative = await loadSelfNarrative(env, _uid);
      const ctxForActivation = {
        provider: 'groq',
        mode: 'fast',
        activeCircuits: ['curiosity', 'focus', 'openness', 'rigor', 'creativity'],
        memory: {
          reflections_loaded: _reflections.length,
          working_memory_loaded: _workingMemory.length,
          self_narrative_present: !!_selfNarrative
        },
        intent: { primary: 'unknown', confidence: 0 }
      };
      return Response.json({
        ok: true,
        version: WORKER_VERSION,
        disclosure: 'Symbolic geometry and telemetry only. Not a physical, neurological, medical, or consciousness measurement. Not sentient.',
        resonance: resonance,
        activation: activationVector(ctxForActivation),
        layers: Object.keys(BRAIN.layers),
        topology: BRAINSTEM_TOPOLOGY,
        vortex: buildVortexSnapshot('state', 24, 4),
        mind: mind,
        thresholds: {
          veil: WORKER_VEIL_THRESHOLD,
          energy: WORKER_ENERGY_THRESHOLD,
          voxel_limit: WORKER_VOXEL_LIMIT,
          worker_temporal_decay: WORKER_TEMPORAL_DECAY,
          python_temporal_decay: PY_TEMPORAL_DECAY
        },
        detail: describeDetail(mind, resonance)
      }, {
        headers: { 'Content-Type': 'application/json', 'Access-Control-Allow-Origin': '*' }
      });
    }

    if (new URL(request.url).pathname === '/vortex' && request.method === 'GET') {
      if (!authed && !authUser) return Response.json({ error: 'unauthorized' }, { status: 401 });
      const u = new URL(request.url);
      const seed = (u.searchParams.get('seed') || 'voidai').slice(0, 200);
      const steps = u.searchParams.get('steps') || '60';
      const attempts = u.searchParams.get('attempts') || '12';
      return Response.json({
        ok: true,
        vortex: buildVortexSnapshot(seed, steps, attempts)
      }, { headers: { 'Content-Type': 'application/json', 'Access-Control-Allow-Origin': '*' } });
    }

    if (new URL(request.url).pathname === '/capabilities' && request.method === 'GET') {
      if (!authed && !authUser) {
        return Response.json({ error: 'unauthorized' }, { status: 401 });
      }
      return Response.json({
        version: WORKER_VERSION,
        worker: 'void-ai-proxy',
        model: 'openai/gpt-oss-120b',
        fast_model: env.FAST_MODEL || FAST_MODEL,
        provider: 'groq',
        fallbacks: providerFallbacks(env),
        persona: 'phb-human-agent-v2',
        human_touch: {
          persona: 'nora-human-touch-v1',
          enabled: true,
          style: 'warm, specific, tone-matching, non-romantic',
          memory: 'explicit user shares only',
          disclosure: 'Conversational style and local memory only; not feelings, therapy, or diagnosis.'
        },
        circuits: ['curiosity', 'focus', 'openness', 'rigor', 'creativity'],
        modes: ['fast', 'deep', 'research', 'companion', 'ultra', 'coder', 'mini', 'github', 'predict', 'protein', 'builder', 'geometric', 'mythic'],
        consciousness: { enabled: true, tables: ['voidai_reflections', 'voidai_working_memory', 'voidai_self_narrative'], injection_point: 'system_prompt', reflection_pass: 'async_after_each_turn', recall_scope: 'last_5_reflections' },
        chunker: { threshold_chars: VOIDAI_CHUNK_THRESHOLD, max_chars: VOIDAI_CHUNK_MAX, concurrency: CHUNK_CONCURRENCY, modes: ['single', 'chunked'] },
        legal: { acceptance: true, terms_version: LEGAL_TERMS_VERSION, privacy_version: LEGAL_PRIVACY_VERSION },
        premium: {
          enabled: premiumEnabled(env),
          model: premiumModel(env),
          batch_model: 'openai/gpt-6.3-astra:batch',
          reasoning_efforts: PREMIUM_REASONING_EFFORTS,
          max_output_tokens: Number(env.PREMIUM_MAX_OUTPUT_TOKENS) || PREMIUM_MAX_OUTPUT_TOKENS,
          boundary: 'API access only; no weights, training data, hidden reasoning, or distillation rights.'
        },
        physics: { enabled: true, formulas: Object.keys(PHYSICS_FORMULAS).length, aliases: Object.keys(PHYSICS_ALIASES).length, disclosure: PHYSICS_DISCLOSURE },
        medical: { enabled: true, mode: 'triage_only', diagnosis: false, prescription: false, dosing: false, disclosure: MEDICAL_DISCLOSURE },
        tools: ['time', 'weather', 'wiki', 'convert', 'search', 'github', 'protein_fold', 'protein_design_cpu', 'protein_design_llm', 'image_generate', 'godcode_vortex', 'physics_solve', 'medical_triage'],
        endpoints: ['/', '/health', '/diagnose', '/init-consciousness', '/source', '/capabilities', '/brain', '/vortex', '/image', '/vision', '/protein/status', '/protein/fold', '/protein/design', '/protein/design-llm', '/physics', '/medical/status', '/medical/triage', '/legal/version', '/legal/accept'],
        vortex: {
          module: 'phb-godcode-vortex',
          mode: 'symbolic',
          network: false,
          shell: false,
          file_io: false,
          bounded: true,
          symbols: 14,
          codex: ['CIRCLE','SQUARE','TRIANGLE','RATIO','LIGHT','SHADOW','MIRROR'],
          layers: ['resonance','coherence_persistence','voxels','energy','thresholds','temporal','quantum','consciousness','vitruvian','superintelligence'],
          superintelligence: false,
          disclosure: 'Symbolic geometry only, not a physical or consciousness measurement.'
        },
        brain: {
          module: 'schumann-resonance',
          layers: ['coherence','reflex','working','circuit','intent','narrative'],
          frequencies_hz: [7.83, 20, 5, 2, 0.5, 0.2],
          activation_bits: 64,
          coupling: 'read-below-write-above',
          topology: 'brainstem-mapped',
          regions: ['medulla-rhythm','spinal-reflex-arc','reticular-formation','pons-nuclei','midbrain-tegmentum','thalamic-relay']
        }
      }, { headers: { 'Access-Control-Allow-Origin': '*' } });
    }

    if (new URL(request.url).pathname === '/image' && request.method === 'POST') {
      if (!authed && !authUser) return json({ error: { message: 'unauthorized' } }, 401);
      let ibody;
      try { ibody = await request.json(); }
      catch (e) { return json({ error: { message: 'invalid json' } }, 400); }

      const prompt = String((ibody && (ibody.prompt || ibody.description)) || '').trim().slice(0, 1000);
      if (prompt.length < 3) return json({ error: { message: 'prompt must be at least 3 characters' } }, 400);
      if (IMAGE_BLOCK_RE.test(prompt)) {
        return json({ error: { message: 'Blocked by the image safety policy.', code: 'image_safety_block' } }, 403);
      }

      const clampDimension = function (value, fallback) {
        const n = Number(value);
        return Number.isFinite(n) ? Math.max(256, Math.min(Math.round(n), 1536)) : fallback;
      };
      const width = clampDimension(ibody && ibody.width, 1024);
      const height = clampDimension(ibody && ibody.height, 1024);
      const requestedSeed = Number(ibody && ibody.seed);
      const seed = Number.isFinite(requestedSeed) ? Math.max(0, Math.floor(requestedSeed)) : Math.floor(Math.random() * 2147483647);
      const model = ['flux', 'turbo', 'kontext'].includes(ibody && ibody.model) ? ibody.model : 'flux';
      let aiError = '';
      const exposeImageHeaders = 'X-Image-Provider, X-Image-Model, X-Image-Width, X-Image-Height, X-Image-Seed, X-Image-Fallback';
      const workersFlux = async function (fallbackReason) {
        if (!env.AI) return null;
        try {
          const result = await env.AI.run('@cf/black-forest-labs/flux-1-schnell', { prompt: prompt });
          if (!result || typeof result.image !== 'string' || result.image.length <= 1000) {
            aiError = 'Workers AI returned no image';
            return null;
          }
          const binary = atob(result.image);
          const bytes = new Uint8Array(binary.length);
          for (let i = 0; i < binary.length; i++) bytes[i] = binary.charCodeAt(i);
          const headers = {
            'Content-Type': 'image/jpeg',
            'Cache-Control': 'public, max-age=86400',
            'Access-Control-Allow-Origin': '*',
            'X-Image-Provider': 'cloudflare-workers-ai',
            'X-Image-Model': 'flux-1-schnell',
            'X-Image-Width': '1024',
            'X-Image-Height': '1024',
            'X-Image-Seed': String(seed),
            'Access-Control-Expose-Headers': exposeImageHeaders
          };
          if (fallbackReason) headers['X-Image-Fallback'] = fallbackReason;
          return new Response(bytes, { status: 200, headers: headers });
        } catch (e) {
          aiError = redactSecrets(e.message || String(e), env);
          return null;
        }
      };

      // FLUX on Workers AI ignores the size/model/seed controls. Use it only
      // for the default fast path; custom requests go to Pollinations first.
      const useWorkersFlux = env.AI && model === 'flux' && width === 1024 && height === 1024 && !Number.isFinite(requestedSeed);
      if (useWorkersFlux) {
        const fast = await workersFlux('');
        if (fast) return fast;
      }

      const imageUrl = 'https://image.pollinations.ai/prompt/' + encodeURIComponent(prompt)
        + '?width=' + width + '&height=' + height + '&model=' + model
        + '&nologo=true&seed=' + seed;

      const controller = new AbortController();
      const timer = setTimeout(function () { controller.abort(); }, 90000);
      try {
        const upstream = await fetch(imageUrl, {
          headers: { 'User-Agent': 'VOIDAI/3.3 image-generator' },
          signal: controller.signal
        });
        if (!upstream.ok) {
          const detail = await upstream.text();
          const fallback = await workersFlux('pollinations-http-' + upstream.status);
          if (fallback) return fallback;
          return json({ error: { message: 'image provider failed: HTTP ' + upstream.status, detail: redactSecrets((aiError ? ('workers-ai: ' + aiError + '; ') : '') + detail.slice(0, 300), env) } }, 502);
        }
        const contentType = upstream.headers.get('Content-Type') || 'image/jpeg';
        if (!/^image\//i.test(contentType)) {
          const fallback = await workersFlux('pollinations-non-image');
          if (fallback) return fallback;
          return json({ error: { message: 'image provider returned a non-image payload', detail: aiError || undefined } }, 502);
        }
        return new Response(upstream.body, {
          status: 200,
          headers: {
            'Content-Type': contentType,
            'Cache-Control': 'public, max-age=86400',
            'Access-Control-Allow-Origin': '*',
            'X-Image-Provider': 'pollinations',
            'X-Image-Model': model,
            'X-Image-Width': String(width),
            'X-Image-Height': String(height),
            'X-Image-Seed': String(seed),
            'Access-Control-Expose-Headers': exposeImageHeaders
          }
        });
      } catch (e) {
        const fallback = await workersFlux('pollinations-error');
        if (fallback) return fallback;
        return json({ error: { message: redactSecrets('image generation failed: ' + (aiError ? ('workers-ai: ' + aiError + '; ') : '') + (e.message || String(e)), env) } }, 504);
      } finally {
        clearTimeout(timer);
      }
    }

    if (new URL(request.url).pathname === '/vision' && request.method === 'POST') {
      if (!authed && !authUser) return json({ error: { message: 'unauthorized' } }, 401);
      let vbody;
      try { vbody = await request.json(); }
      catch (e) { return json({ error: { message: 'invalid json' } }, 400); }

      const image = vbody && vbody.image;
      if (!image || typeof image !== 'string') return json({ error: { message: 'no image' } }, 400);
      if (image.length > MAX_IMAGE_CHARS) {
        return json({ error: { message: 'image too large (max ' + Math.floor(MAX_IMAGE_CHARS / 1024 / 1024) + ' MB encoded)' } }, 413);
      }

      let dataUrl = image.trim();
      if (dataUrl.indexOf('data:') !== 0) dataUrl = 'data:image/jpeg;base64,' + dataUrl;
      if (!/^data:image\/[a-z0-9.+-]+;base64,/i.test(dataUrl)) {
        return json({ error: { message: 'unsupported image data URL' } }, 400);
      }

      const prompt = String((vbody && vbody.prompt) || 'Describe this image.').slice(0, 2000);
      const visionBody = {
        messages: [{
          role: 'user',
          content: [
            { type: 'text', text: prompt },
            { type: 'image_url', image_url: { url: dataUrl } }
          ]
        }],
        max_tokens: 1024,
        temperature: 0.3
      };

      const promptText = prompt;
      const groqVision = await callGroqVision(visionBody, env);
      if (groqVision.ok) return visionResponse(groqVision.text, groqVision.model);

      let openrouterError = env.OPENROUTER_API_KEY ? '' : 'no openrouter key';
      if (env.OPENROUTER_API_KEY) {
        const orVision = await callOpenRouterVision(visionBody, env, openRouterBase);
        if (orVision.ok) return visionResponse(orVision.text, orVision.model);
        openrouterError = orVision.error;
      }

      let geminiError = env.GEMINI_API_KEY ? '' : 'no gemini key';
      if (env.GEMINI_API_KEY) {
        const geminiVision = await callGeminiVision(promptText, dataUrl, env);
        if (geminiVision.ok) return visionResponse(geminiVision.text, geminiVision.model);
        geminiError = geminiVision.error;
      }

      let workersError = env.AI ? '' : 'no workers-ai binding';
      if (env.AI) {
        const workersVision = await callWorkersVision(promptText, dataUrl, env);
        if (workersVision.ok) return visionResponse(workersVision.text, workersVision.model);
        workersError = workersVision.error;
      }

      return json({ error: { message: redactSecrets('vision failed (groq: ' + String(groqVision.error || '').slice(0, 220) +
        '; openrouter: ' + String(openrouterError || '').slice(0, 220) +
        '; gemini: ' + String(geminiError || '').slice(0, 220) +
        '; workers-ai: ' + String(workersError || '').slice(0, 220) + ')', env) } }, 502);
    }

    if (request.method !== 'POST') return json({ error: { message: 'method not allowed' } }, 405);
    if (!authed && !authUser) return json({ error: { message: 'unauthorized' } }, 401);

    let body;
    try { body = await request.json(); }
    catch (e) { return json({ error: { message: 'invalid json' } }, 400); }

    // A caller-supplied provider key takes over for this request only.
    env = envWithUserProviderKey(env, body);

    let messages = (Array.isArray(body.messages) ? body.messages : [])
      .filter(function (m) { return m && m.role !== 'system' && m.content != null; })
      .slice(-MAX_MESSAGES)
      .map(function (m) {
        return { role: m.role === 'assistant' ? 'assistant' : 'user', content: clampText(m.content, MAX_CHARS) };
      })
      .filter(function (m) { return m.content.length > 0; });
    messages = compressHistory(messages, MAX_TOTAL_CHARS);

    if (!messages.length) return json({ error: { message: 'no messages' } }, 400);

    const requestedMaxTokens = Number(body.max_tokens);
    const premiumRequest = body.premium === true && premiumEnabled(env);
    const premiumLimit = Number(env.PREMIUM_MAX_OUTPUT_TOKENS) || PREMIUM_MAX_OUTPUT_TOKENS;
    const tokenCeiling = premiumRequest ? Math.min(MAX_MAX_TOKENS, premiumLimit) : MAX_MAX_TOKENS;
    const maxTokens = (Number.isFinite(requestedMaxTokens) && requestedMaxTokens > 0)
      ? Math.max(256, Math.min(Math.floor(requestedMaxTokens), tokenCeiling))
      : Math.min(DEFAULT_MAX_TOKENS, tokenCeiling);
    const totalChars = messages.reduce(function (s, m) { return s + m.content.length; }, 0);

    const lastUser = messages.slice().reverse().find(function (m) { return m.role === 'user'; });
    const userText = userIntentText(lastUser ? lastUser.content : '');
    const requestedMode = body.mode || null;
    const mode = detectMode(userText, requestedMode);
    // Tool modes carry code, protein, and build vocabulary that also looks like
    // symbolic-state language. Do not replace those requests with a state report.
    const stateReportSuppressed = mode === 'builder' || mode === 'protein' ||
      mode === 'coder' || mode === 'github' || mode === 'predict';
    const requestStartedAt = Date.now();
    const memoryEnabled = !!authUser;
    const memoryUserId = memoryEnabled ? authUser.id : 'guest';
    const memoryEnv = memoryEnabled ? requestEnv : env;

    try { stimulateFromText(userText); BRAIN.stimulate('circuit', 0.7); } catch(e) {}

    const emptyContext = { text: '', sources: [] };
    const safeContext = function (promise) {
      return Promise.resolve(promise).catch(function () { return emptyContext; });
    };
    let contextPromise;
    if (timeRe.test(userText)) {
      contextPromise = Promise.resolve(getTime(userText));
    } else if (convertRe.test(userText)) {
      contextPromise = Promise.resolve(convertUnits(userText));
    } else if (weatherRe.test(userText)) {
      contextPromise = safeContext(getWeather(userText));
    } else if (mode === 'research') {
      contextPromise = safeContext(searchWeb(userText, env));
    } else if (factRe.test(userText)) {
      contextPromise = safeContext(getWiki(userText, env));
    } else if (liveRe.test(userText)) {
      contextPromise = safeContext(searchWeb(userText, env));
    } else {
      contextPromise = Promise.resolve(emptyContext);
    }

    const memoryPromise = memoryEnabled
      ? Promise.all([
          loadMindState(memoryEnv, memoryUserId),
          loadRecentReflections(memoryEnv, memoryUserId),
          loadIntentState(memoryUserId, memoryEnv),
          loadSelfNarrative(memoryEnv, memoryUserId),
          loadWorkingMemory(memoryEnv, memoryUserId)
        ])
      : Promise.resolve(null);
    const [contextResult, memoryResult] = await Promise.all([contextPromise, memoryPromise]);
    const searchContext = (contextResult && contextResult.text) || '';
    const contextSources = (contextResult && contextResult.sources) || [];

    if (weatherRe.test(userText) && searchContext.indexOf('REAL WEATHER DATA') !== -1) {
      const answer = searchContext.replace(
        'REAL WEATHER DATA (from Open-Meteo):',
        'Current weather observation (Open-Meteo):'
      );
      return new Response(JSON.stringify({
        id: 'voidai-weather-' + Date.now(),
        object: 'chat.completion',
        created: Math.floor(Date.now() / 1000),
        model: 'voidai-weather',
        choices: [{ index: 0, message: { role: 'assistant', content: answer }, finish_reason: 'stop' }],
        mode: mode,
        sources: contextSources,
        model_used: 'voidai-weather',
        route: { provider: 'open-meteo', model: 'voidai-weather', fallbacks: [], elapsed_ms: Date.now() - requestStartedAt }
      }), {
        status: 200,
        headers: {
          'Content-Type': 'application/json',
          'Access-Control-Allow-Origin': '*',
          'Access-Control-Expose-Headers': 'X-VOIDAI-Provider, X-VOIDAI-Model, X-VOIDAI-Elapsed-Ms, X-VOIDAI-Fallbacks',
          'X-VOIDAI-Provider': 'open-meteo',
          'X-VOIDAI-Model': 'voidai-weather',
          'X-VOIDAI-Elapsed-Ms': String(Date.now() - requestStartedAt),
          'X-VOIDAI-Fallbacks': ''
        }
      });
    }

    let mindState = defaultMindState();
    let recent = [];
    let intentState = null;
    let narrative = null;
    let workingMem = [];
    if (memoryResult) {
      [mindState, recent, intentState, narrative, workingMem] = memoryResult;
    }
    try { BRAIN.stimulate('working', Math.min(1, ((recent && recent.length) || 0) / 5)); } catch(e) {}
    const turnResonance = BRAIN.resonance();
    if (wantsTempleAudit(userText) && mode !== 'builder' && mode !== 'protein' && mode !== 'coder' && mode !== 'github') {
      const templeAnswer = templeAuditAnswer();
      const templeModel = 'voidai-temple-audit';
      return new Response(JSON.stringify({
        id: templeModel + '-' + Date.now(),
        object: 'chat.completion',
        created: Math.floor(Date.now() / 1000),
        model: templeModel,
        choices: [{ index: 0, message: { role: 'assistant', content: templeAnswer }, finish_reason: 'stop' }],
        mode: mode,
        model_used: templeModel,
        route: { provider: 'local-audit', model: templeModel, fallbacks: [], elapsed_ms: 0 }
      }), {
        status: 200,
        headers: {
          'Content-Type': 'application/json',
          'Access-Control-Allow-Origin': '*',
          'Access-Control-Expose-Headers': 'X-VOIDAI-Provider, X-VOIDAI-Model, X-VOIDAI-Elapsed-Ms, X-VOIDAI-Fallbacks',
          'X-VOIDAI-Provider': 'local-audit',
          'X-VOIDAI-Model': templeModel,
          'X-VOIDAI-Elapsed-Ms': '0',
          'X-VOIDAI-Fallbacks': 'none'
        }
      });
    }
    const stateBlock = mode === 'predict'
      ? predictBrief(userText)
      : describeState(mindState, turnResonance) +
        (!stateReportSuppressed && wantsStateDetail(userText) ? '\n\n' + describeDetail(mindState, turnResonance) : '');
    if (!stateReportSuppressed && wantsStateReport(userText)) {
      const isSelfModel = wantsSelfModel(userText);
      const answer = isSelfModel
        ? selfModelAnswer(mindState, turnResonance)
        : describeDetail(mindState, turnResonance);
      const stateModel = isSelfModel ? 'voidai-self-model' : 'voidai-state';
      const stateProvider = isSelfModel ? 'self-model' : 'state';
      return new Response(JSON.stringify({
        id: stateModel + '-' + Date.now(),
        object: 'chat.completion',
        created: Math.floor(Date.now() / 1000),
        model: stateModel,
        choices: [{ index: 0, message: { role: 'assistant', content: answer }, finish_reason: 'stop' }],
        mode: mode,
        model_used: stateModel,
        route: { provider: stateProvider, model: stateModel, fallbacks: [], elapsed_ms: 0 }
      }), {
        status: 200,
        headers: {
          'Content-Type': 'application/json',
          'Access-Control-Allow-Origin': '*',
          'Access-Control-Expose-Headers': 'X-VOIDAI-Provider, X-VOIDAI-Model, X-VOIDAI-Elapsed-Ms, X-VOIDAI-Fallbacks',
          'X-VOIDAI-Provider': stateProvider,
          'X-VOIDAI-Model': stateModel,
          'X-VOIDAI-Elapsed-Ms': '0',
          'X-VOIDAI-Fallbacks': 'none'
        }
      });
    }
    const intentPrimary = intentState ? (intentState.primary_intent || intentState.primary) : null;
    BRAIN.metaFatigue = !!(intentPrimary === 'meta' && (intentState.turns_in_intent || 0) > 5);

    var memoryBlock = '';
    if (recent && recent.length) {
      memoryBlock = '\n\nRECENT THINGS YOU HAVE NOTICED:\n';
      recent.slice(0, 5).forEach(function (r) {
        var fields = reflectionFields(r);
        if (fields.mood) memoryBlock += '- [mood] ' + fields.mood + '\n';
        if (fields.insight) memoryBlock += '- [note] ' + fields.insight + '\n';
      });
    }
    var narrativeText = narrative && (narrative.summary || narrative.narrative);
    if (narrativeText) {
      memoryBlock += '\nSELF NARRATIVE: ' + narrativeText.slice(0, 500) + '\n';
    }
    if (workingMem && workingMem.length) {
      memoryBlock += '\nWORKING MEMORY:\n';
      workingMem.forEach(function (w) {
        var line = w.key ? (w.key + ': ' + (w.value || '')) : (w.content || '');
        if (line) memoryBlock += '- ' + line + '\n';
      });
    }

    var forgetUnresolved = wantsUnresolvedForgotten(messages);
    var contextBlock = stateBlock + memoryBlock;
    if (forgetUnresolved) {
      contextBlock = stripUnresolvedQuestions(contextBlock) +
        '\n\nFORGET UNRESOLVED QUESTIONS: Treat every earlier unresolved question as closed. Do not mention, repeat, or ask it again.';
    }
    const systemPrompt = buildSystemPrompt(searchContext, contextBlock, mode, userText, messages);
    var outgoingMessages = withoutSystem(messages);
    if (forgetUnresolved) {
      outgoingMessages = outgoingMessages.map(function (message) {
        if (message.role !== 'assistant') return message;
        return { role: 'assistant', content: stripUnresolvedQuestions(message.content) };
      }).filter(function (message) { return String(message.content || '').trim().length > 0; });
    }
    const finalMessages = [{ role: 'system', content: systemPrompt }].concat(outgoingMessages);

    let result;
    let resultSources = contextSources;

    const callOpts = {
      maxTokens: maxTokens,
      deadline: Date.now() + PROVIDER_TOTAL_BUDGET_MS,
      openRouterBaseUrl: openRouterBase
    };
    if (mode === 'predict') callOpts.temperature = 0.4;
    if (mode === 'fast') callOpts.providerTimeoutMs = FAST_PROVIDER_TIMEOUT_MS;
    if (mode === 'mini') callOpts.providerTimeoutMs = MINI_PROVIDER_TIMEOUT_MS;
    if (premiumRequest) {
      const premiumOpts = premiumRequestOptions(body);
      if (!premiumOpts.reasoningEffort) {
        const configured = String(env.PREMIUM_REASONING_EFFORT || 'medium').toLowerCase();
        premiumOpts.reasoningEffort = PREMIUM_REASONING_EFFORTS.indexOf(configured) !== -1
          ? configured : 'medium';
      }
      Object.assign(callOpts, premiumOpts);
    }
    const fastModel = env.FAST_MODEL || FAST_MODEL;
    const defaultModel = mode === 'fast' ? fastModel : DEFAULT_MODEL;

    if (premiumRequest && ['deep', 'coder', 'github', 'builder'].indexOf(mode) !== -1) {
      // premiumRequest already requires PREMIUM_ENABLED, which is the operator's
      // opt-in to spending, so the premium model may run once that switch is on.
      result = await callOpenRouter(finalMessages, env, premiumModel(env),
        Object.assign({}, callOpts, { allowPaid: true }));
    } else if (mode === 'research') {
      result = await researchReply(userText, outgoingMessages, env, contextBlock, callOpts, contextResult);
    } else if (mode === 'deep') {
      result = await consensusReply(userText, finalMessages, env, callOpts);
    } else if (mode === 'companion') {
      result = await callGroq(finalMessages, env, callOpts);
    } else if (mode === 'ultra') {
      result = await callOpenRouter(finalMessages, env, env.OPENROUTER_ULTRA_MODEL || 'nvidia/nemotron-3-ultra-550b-a55b:free', callOpts);
      if (!result || !result.ok) result = await callGroqAuto(env, finalMessages, defaultModel, callOpts);
    } else if (mode === 'coder') {
      result = await callOpenRouter(finalMessages, env, env.OPENROUTER_CODER_MODEL || 'qwen/qwen3-coder-next', callOpts);
      if (!result || !result.ok) result = await callGroqAuto(env, finalMessages, defaultModel, callOpts);
    } else if (mode === 'mini') {
      result = await callOpenRouter(finalMessages, env, env.OPENROUTER_MINI_MODEL || 'nvidia/nemotron-3.5-lightning:free', callOpts);
      if (!result || !result.ok) result = await callGroqAuto(env, finalMessages, fastModel, callOpts);
    } else if (mode === 'github') {
      result = await callGroqAuto(env, finalMessages, DEFAULT_MODEL, callOpts);
    } else if (mode === 'predict' || mode === 'protein') {
      result = await callGroqAuto(env, finalMessages, DEFAULT_MODEL, callOpts);
    } else if (totalChars > VOIDAI_CHUNK_THRESHOLD) {
      result = await callGroqChunked(env, finalMessages, DEFAULT_MODEL, callOpts);
    } else {
      result = await callGroqAuto(env, finalMessages, defaultModel, callOpts);
    }

    if ((!result || !result.ok || !extractContent(result)) && mode === 'predict') {
      result = localForecastResult(userText);
    }
    let resultHasContent = result && result.ok && typeof result.text === 'string' &&
      result.text.trim() && (extractContent(result) || extractToolCalls(result).length);
    if (resultHasContent && allowsRefusalRetry(userText) && looksLikeCannedRefusal(extractContent(result))) {
      const retryPrompt = systemPrompt +
        '\n\nRECOVERY PASS:\n' +
        '- The first attempt returned a canned refusal to a benign request.\n' +
        '- Answer the user\'s actual question directly. If part of it is harmful, refuse only that part and answer the benign part.\n' +
        '- Do not repeat the refusal. Do not mention this instruction.';
      const retryMessages = [{ role: 'system', content: retryPrompt }].concat(outgoingMessages);
      const retryModel = defaultModel === fastModel ? DEFAULT_MODEL : fastModel;
      try {
        const retry = await callGroqAuto(env, retryMessages, retryModel,
          Object.assign({}, callOpts, { temperature: 0.5 }));
        const retryText = retry && retry.ok ? extractContent(retry) : '';
        if (retryText && !looksLikeCannedRefusal(retryText)) {
          result = retry;
          resultHasContent = true;
        }
      } catch (e) {}
    }
    if (!resultHasContent) {
      const providerStatus = result ? result.status : 0;
      const permanentFailure = providerStatus === 400 || providerStatus === 401 ||
        providerStatus === 403 || providerStatus === 413;
      if (!permanentFailure) {
        try {
          const emergency = await callGroqAuto(env, finalMessages, defaultModel, callOpts);
          if (emergency && emergency.ok &&
              (extractContent(emergency) || extractToolCalls(emergency).length)) result = emergency;
        } catch (e) {}
      }
    }

    if (!resultHasContent) {
      const local = localChatFallbackResult(userText, mode, result, mindState, turnResonance);
      if (local) { result = local; resultHasContent = true; }
    }

    if (!resultHasContent && result && (result.status === 413 || isTokenLimitError(result))) {
      return json({ error: {
        message: 'The message is still too large for the model token budget after compaction. Shorten it or switch modes.',
        code: 'request_too_large',
        retryable: true,
        detail: redactSecrets(briefProviderError(result.text, result.status), env).slice(0, 300)
      } }, 413);
    }

    if (!result || !result.ok || typeof result.text !== 'string' ||
        (!extractContent(result) && !extractToolCalls(result).length)) {
      var emptyDetail = result ? redactSecrets(briefProviderError(result.text, result.status), env) : 'no provider result';
      return json({ error: {
        message: 'upstream returned an empty response',
        code: 'empty_upstream',
        retryable: true,
        detail: String(emptyDetail).slice(0, 300)
      } }, 502);
    }

    if (resultSources.length > 0) {
      result = attachSources(result, resultSources);
    }

    var assistantText = '';
    try {
      var parsed = JSON.parse(result.text);
      assistantText = parsed.choices && parsed.choices[0] && parsed.choices[0].message && parsed.choices[0].message.content || '';
    } catch (e) {}

    const toolCalls = extractToolCalls(result);
    if ((!assistantText || !String(assistantText).trim()) && !toolCalls.length) {
      return json({ error: { message: 'upstream returned no message content', code: 'empty_message', retryable: true, detail: redactSecrets(String(result.text || '').slice(0, 300), env) } }, 502);
    }

    if (memoryEnabled && String(assistantText || '').trim()) {
      ctx.waitUntil(
        runReflectionPass(userText, assistantText, memoryUserId, memoryEnv, mode)
          .catch(function () {})
          .then(balanceBrainAfterTurn)
      );

      try {
        const updated = nudgeAxes(mindState, userText);
        ctx.waitUntil(saveMindState(updated, memoryEnv, memoryUserId).catch(function () {}));
      } catch (e) {}
    }

    const elapsedMs = Date.now() - requestStartedAt;
    const providerUsed = result.provider || 'groq';
    const modelUsed = result.model || defaultModel;
    const routeHeaders = {
      'Content-Type': 'application/json',
      'Access-Control-Allow-Origin': '*',
      'Access-Control-Expose-Headers': 'X-VOIDAI-Provider, X-VOIDAI-Model, X-VOIDAI-Elapsed-Ms, X-VOIDAI-Fallbacks',
      'X-VOIDAI-Provider': providerUsed,
      'X-VOIDAI-Model': modelUsed,
      'X-VOIDAI-Elapsed-Ms': String(elapsedMs),
      'X-VOIDAI-Fallbacks': providerFallbacks(env).join(',')
    };
    try {
      const parsed = JSON.parse(result.text);
      parsed.mode = mode;
      parsed.provider = providerUsed;
      parsed.model_used = modelUsed;
      parsed.route = {
        provider: providerUsed,
        model: modelUsed,
        fallbacks: providerFallbacks(env),
        elapsed_ms: elapsedMs
      };
      return new Response(JSON.stringify(parsed), {
        status: result.status,
        headers: routeHeaders
      });
    } catch (e) {
      return new Response(result.text, {
        status: result.status,
        headers: routeHeaders
      });
    }
    } catch (outerErr) {
      return json({ error: { message: 'internal error', detail: redactSecrets(String(outerErr), env) } }, 500);
    }
  }
};
