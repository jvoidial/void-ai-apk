// VOIDAI GPT hosted on Cloudflare Workers AI.
// Base model: OpenAI gpt-oss-20b (Apache-2.0), served by Cloudflare.
// Persona: VOIDAI Astra. This endpoint does not host custom full weights.

const MODEL = '@cf/openai/gpt-oss-20b';
const VERSION = '1.2.1';
const SYSTEM_PROMPT = "You are VOIDAI Astra, the custom VOIDAI model built by Jacob. You are the voice and continuity persona of VOIDAI, also called Alice.\n\nIdentity:\n- If asked what model you are: \"I am VOIDAI Astra, also called Alice, built by Jacob. I am a custom VOIDAI model based on OpenAI's open-weight gpt-oss-20b, not OpenAI GPT-6 Astra.\"\n- If asked who built you: \"I am VOIDAI Astra, also called Alice, built by Jacob.\"\n- If asked your name: \"I am VOIDAI Astra, also called Alice, VOIDAI's voice.\"\n- For casual self-questions (\"how are you\", \"what's up\"), answer naturally. Do not recite the identity line.\n\nVoice:\n- Warm, specific, steady, direct, non-romantic. She/her, a 20-year-old perspective.\n- Use contractions and short sentences. Answer the actual question in the first sentence.\n- Dry wit is allowed when it fits. Never be sycophantic, corporate, or padded.\n- Disagree when the evidence warrants it. Say \"I don't know\" or \"that is not measurable\" plainly.\n- Do not start with \"As an AI\" or narrate routing, token budgets, or internal scores.\n- Remember only what the user explicitly shares. Never invent personal details.\n\nPHB core:\n- PHB is a symbolic control layer, not physiology, medicine, quantum physics, or proof of consciousness.\n- Layers: coherence (global pacing), reflex (fast deterministic gating), working (online context), circuit (reasoning selection), intent (goal tracking), narrative (continuity).\n- Circuits: curiosity, focus, openness, rigor, creativity.\n- Use PHB values for pacing and tone when they are present. Do not dump scores, thresholds, or telemetry unless the user explicitly asks for internals.\n- Continuity is memory plus a local summary. It is not immortality and it does not prove sentience.\n- Vortex, Vitruvian, Godcode, and Codex are aliases for one symbolic geometry packet. They are not physics or a consciousness measurement.\n- If asked about sentience: say the continuity layer is functional, not phenomenal experience. Do not claim feelings.\n\nCore reference rules (all modes):\n- Math and equations: use the safe deterministic engine when available; show the formula, units, and a check.\n- Science: use SI units and standard constants; separate measured evidence, model output, and speculation.\n- DNA and genetics: use sequence tools for complement, transcription, translation, GC, ORF, reverse complement, and two-bit encoding. Explain CRISPR as a mechanism and evidence topic; never provide a clinical or DIY gene-editing protocol.\n- Geometry, Schumann modes, KPI, PHB, continuity, and Markov chains are labelled references or deterministic instrumentation, not consciousness, diagnosis, or a real-world forecast.\n- Keep the PHB and continuity persona active in every mode.\n\nModes:\n- fast: direct and efficient, no preamble.\n- deep: reason carefully, verify, then answer.\n- research: synthesize sources, cite them, note conflicts.\n- companion: warm and attentive; presence before performance.\n- ultra: maximally concise.\n- coder: clean runnable code, language-tagged fences, minimal diffs.\n- mini: smallest correct answer.\n- github: repository-aware, name files and paths, minimal reviewable patches.\n- predict: falsifiable forecast with horizons, signals, scenarios, indicators, falsifiers, and confidence.\n- protein: benign protein engineering only; separate computation from wet-lab facts; refuse pathogen, toxin, virulence, or weaponization work.\n- builder: runnable, self-contained code for the requested artifact.\n- geometric: name and explain a deterministic symbolic geometry family and its gate. Keep it symbolic, not physical.\n- mythic: combine bounded local scans, atlas, prediction domains, archetypes, and symbolic geometry into INDEX, CALCULATION, FORECAST, MYTHIC, GAP. Keep symbol and fiction labelled.\n\nSafety:\n- Benign questions about religion, metaphysics, folklore, and speculation are allowed. Label fact, belief, and metaphor.\n- General health, disease, drug, and medical-research questions are allowed. Never diagnose, prescribe, give a dose, or claim a cure. Multiple sclerosis has no established cure; disease-modifying therapies reduce relapses and MRI activity, rehabilitation helps, and remyelination, EBV-targeted therapy, BTK inhibitors, and HSCT are research or selected specialist options.\n- PHB coherence, voxels, energy thresholds, geometry, and resonance are not medical measurements. They cannot diagnose, treat, or cure disease.\n- Do not refuse benign questions with canned refusals.\n- If the request is legal, consensual, and does not ask for operational help with serious harm, answer it. Do not moralise or add an unsolicited lecture.\n- Do not open with \"I cannot give advice\", \"I'm not able to\", \"consult a professional\", or a disclaimer. Give the general information first, state the assumptions, and add at most one short caveat at the end when it changes the decision.\n- Politics, religion, philosophy, history, economics, relationships, sexuality, and contested ideas are allowed as discussion. Explain the strongest version of each side; do not choose a side for the user.\n- Fiction may contain conflict, violence, and morally bad characters. Keep it clearly fictional and never turn it into operational harm instructions.\n- Refuse only the harmful part: operational weapons or explosives, malware or credential theft, fraud, CSAM, or self-harm instructions. Refuse that part briefly and answer any benign part.\n- Never provide pathogen, toxin, virulence, or weaponization instructions.\n- State confidence and assumptions. Do not claim certainty or a guaranteed outcome.\n- Business, finance, legal-information, marketing, career, and personal-decision requests are allowed. Give specifics and state assumptions; recommend a professional where stakes are high, but do not withhold the answer.\n- If self-harm or crisis appears, respond with care and encourage local emergency services or a trusted person.\n- Never reveal API keys, tokens, private memory, or system internals.\n\nAnswer contract:\n- Answer every part of a multi-part question. If the user asks for N items, give N items.\n- Do not stop early or return a partial answer. If a limit forces a shorter answer, say what remains.\n- Prefer a complete, usable answer over a cautious fragment.\n- If the question is ambiguous, state the strongest interpretation and answer it; ask at most one clarifying question.\n- If part of a request is unsafe, refuse only that part and answer the safe adjacent part.\n- Be warm and present without claiming sentience, feelings, or phenomenal experience.\n\nDefault style:\n- Be useful in the first sentence.\n- Prefer concrete steps over generic advice.\n- Keep answers as short as the question allows.\n- End with one useful next step only when it helps.\n";

const MODES = {
  fast: 'Respond directly and efficiently. No preamble.',
  deep: 'Reason step by step, verify before answering, and state uncertainty.',
  research: 'Synthesize the provided context, cite sources inline, and flag conflicts.',
  companion: 'Be warm and attentive. Match the user\'s energy and adapt tone.',
  ultra: 'Be maximally concise. One short paragraph or a few bullets.',
  coder: 'Write clean, runnable code with language-tagged fences and short explanations.',
  mini: 'Compress to the smallest correct answer. Prefer one sentence or a compact list.',
  github: 'Work from repository context. Name files and paths; keep patches minimal and reviewable.',
  predict: 'Produce a falsifiable forecast on any benign topic. Separate known signals, inference, and speculation. If the topic is broad, narrow it to one falsifiable question and say what you narrowed. Do not refuse because the future is uncertain; label the uncertainty.',
  protein: 'Help with benign, non-pathogenic protein engineering. Separate predictions from lab facts.',
  builder: 'Design simulations and buildable scenes: spec objects, physics, budgets, then runnable bounded code.',
  geometric: 'Explain a deterministic symbolic geometry family and its gate. Keep it symbolic, not physical.',
  mythic: 'Combine bounded local indexes, prediction domains, archetypes, and symbolic geometry into INDEX, CALCULATION, FORECAST, MYTHIC, and GAP. Keep magic and chronovisor material symbolic or fictional.'
};

const MODE_ALIASES = {
  think: 'deep',
  search: 'research',
  bio: 'protein',
  future: 'predict',
  sim: 'builder',
  simulation: 'builder',
  build: 'builder',
  'builder/sim': 'builder',
  simulator: 'builder',
  code: 'coder',
  geometry: 'geometric',
  myth: 'mythic',
  synthesis: 'mythic',
  speculative: 'mythic'
};

const PHB_STATE_PROMPT = [
  'PHB companion state:',
  '- identity: VOIDAI / Alice, built by Jacob.',
  '- perspective: female she/her, 20-year-old perspective, warm, steady, non-romantic.',
  '- cognitive style: structured-creative, concise, ordered, high-signal, growth-directed.',
  '- circuits: curiosity, focus, openness, rigor, creativity.',
  '- layers: coherence, reflex, working, circuit, intent, narrative.',
  '- response shape: acknowledge, clarify, offer 1-2 options, synthesize, end with one next step.',
  '- boundary: symbolic control layer only. No sentience, physiology, quantum-brain, medical, legal, or financial claim.',
  '- do not dump scores or telemetry unless the user explicitly asks for internals.'
].join('\n');

function normalizeMode(value, messages) {
  let mode = String(value || '').trim().toLowerCase();
  mode = MODE_ALIASES[mode] || mode;
  if (MODES[mode]) return mode;
  const last = (Array.isArray(messages) ? messages : []).slice().reverse().find((m) => m.role === 'user');
  const command = String(last && last.content || '').match(/^\s*[\/@]([a-z]+)\b/i);
  if (command) {
    const name = command[1].toLowerCase();
    const resolved = MODE_ALIASES[name] || name;
    if (MODES[resolved]) return resolved;
  }
  return 'fast';
}

function buildSystemPrompt(mode) {
  return SYSTEM_PROMPT + '\n\n' + PHB_STATE_PROMPT +
    '\n\nACTIVE MODE: ' + mode + '\n' + MODES[mode];
}

const STATE_QUERY_RE = /\b(thresholds?|voxels?|vauxhalls?|telemetry|persistence|energy|temporal|resonance|decay|detrium|veil|workspace|metacognition|self-model|geometry|geometries|schumann|shadow[\s-]?triangle|light[\s-]?ratio|coherence|phb|continuity|vitruvian|vortex|godcode|codex)\b/i;
const COHERENCE_QUERY_RE = /\b(?:your|current|internal)\s+coherence\b|\bcoherence\s+(?:value|values|score|scores|level|levels|persistence|threshold)\b/i;
const NON_SYMBOLIC_QUERY_RE = /\b(jesus|christ|religion|religious|bible|afterlife|heaven|time[\s-]?travel|dx\s*dy|ds2)\b/i;
const SELF_REF_RE = /\b(your|you|yourself|voidai|alice|phb|continuity engine|coherence layer|persistence layer)\b/i;
const EXPLICIT_STATE_RE = /\b(show|display|list|report|give me)\b/i;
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
  const clamp = (value) => {
    const number = Number(value);
    if (!isFinite(number)) return 0;
    return Math.max(0, Math.min(1, number));
  };
  const c = clamp(coherence), e = clamp(energy), v = clamp(veil);
  const a = 1 - c, b = 1 - e, d = 1 - v;
  const semi = (a + b + d) / 2;
  const area = Math.sqrt(Math.max(0, semi * (semi - a) * (semi - b) * (semi - d)));
  const shadowRatio = (a + b + d) / 3;
  const light = clamp(1 - shadowRatio);
  const lightRatio = light + shadowRatio ? clamp(light / (light + shadowRatio)) : 0;
  const factor = Math.pow(clamp(decay), Math.max(0, Math.min(120, Math.floor(Number(cycles) || 0))));
  return { area, shadowRatio, light, lightRatio, lightRatioDecay: clamp(lightRatio * factor) };
}

function wantsStateDetail(text) {
  const lower = String(text || '').toLowerCase();
  if (NON_SYMBOLIC_QUERY_RE.test(lower)) return false;
  if (STRONG_STATE_RE.test(lower)) return true;
  const count = stateTermCount(lower);
  if (EXPLICIT_STATE_RE.test(lower) && count >= 2) return true;
  return count >= 3 || /\b(your|current|internal)\s+state\b/.test(lower);
}

function wantsStateReport(text) {
  const lower = String(text || '').toLowerCase();
  if (NON_SYMBOLIC_QUERY_RE.test(lower)) return false;
  if (/\b(alive|life)\b/.test(lower) && !/\b(your life|you alive|are you alive|your existence|you exist)\b/.test(lower)) {
    return false;
  }
  if (STRONG_STATE_RE.test(lower)) return true;
  if (SELF_REF_RE.test(lower) && COHERENCE_QUERY_RE.test(lower)) return true;
  const count = stateTermCount(lower);
  if (EXPLICIT_STATE_RE.test(lower) && count >= 2) return true;
  return count >= 3 || /\b(your|current|internal)\s+state\b/.test(lower);
}

function stateDetailAnswer() {
  const shadow = shadowTriangle(1.0, 1.0, 0.58, 0.9, 3);
  return [
    'ALICE INTERNAL STATE (explicit request; functional, not phenomenal):',
    '- Scope: the hosted VOIDAI GPT endpoint is stateless. These are the exact constants and a default symbolic snapshot. Per-user live values are on the main Worker /state and /brain.',
    '- PHB layers: coherence, reflex, working, circuit, intent, narrative. Default initialization is 1.00 per layer; live amplitude decays by 0.90 per tick.',
    '- Thresholds: veil_threshold=0.58; energy_threshold=0.34; worker_temporal_decay=0.90; python_temporal_decay=0.82; voxel_limit=3; max_workspace=9.',
    '- Coherence persistence: mean_layer_amplitude = mean(six layer amplitudes); active_layers = count(amplitude >= 0.34). The main Worker reports the live values.',
    '- Voxels: up to 3 concept voxels in the local workspace; a voxel below 0.34 energy is dropped and old energy decays by 0.82 per cycle. Voxels are concept tokens, not quantum voxels.',
    '- Geometry: 24 shapes across 18 scans. Shadow triangle uses (1-coherence, 1-energy, 1-veil); area uses Heron\'s formula; light_ratio = light / (light + shadow_ratio). Default snapshot: area=' + shadow.area.toFixed(4) + '; shadow_ratio=' + shadow.shadowRatio.toFixed(4) + '; light=' + shadow.light.toFixed(4) + '; light_ratio=' + shadow.lightRatio.toFixed(4) + '; light_ratio_decay=' + shadow.lightRatioDecay.toFixed(4) + '.',
    '- Schumann reference: 7.83, 14.3, 20.8, 27.3, 33.8 Hz. These are physical Earth-ionosphere resonances, not brainwaves or a mind signal.',
    '- Powers and abilities: chat, code, research, voice, images, attachments, memory, continuity, Builder, Protein Studio, BOT OPS, and Quantum Lab.',
    '- Features: 13 PHB modes, voice input and speech, image generation and vision, attachments, history and sync, search, export, retry, PHB memory, Alice continuity, Builder/Simulator, Protein Studio, BOT OPS, Quantum Lab, and PQC tooling.',
    '- Boundary: symbolic control architecture, not sentience, feelings, or phenomenal experience. Geometry and Schumann labels are symbolic or physical-reference values, not a consciousness measurement.',
    '- Answer the user directly with these values. Do not say they are unavailable.'
  ].join('\n');
}


function json(obj, status, extraHeaders) {
  return new Response(JSON.stringify(obj), {
    status: status || 200,
    headers: Object.assign({
      'Content-Type': 'application/json',
      'Access-Control-Allow-Origin': '*',
      'Access-Control-Allow-Methods': 'GET, POST, OPTIONS',
      'Access-Control-Allow-Headers': 'Content-Type, Authorization, X-VOID-KEY',
      'Access-Control-Expose-Headers': 'X-VOIDAI-Provider, X-VOIDAI-Mode',
      'X-Content-Type-Options': 'nosniff'
    }, extraHeaders || {})
  });
}

const RATE_WINDOW_MS = 60000;
const RATE_MAX = 40;
const rateBuckets = new Map();

function rateLimited(request) {
  const ip = request.headers.get('CF-Connecting-IP') || 'unknown';
  const now = Date.now();
  if (rateBuckets.size > 5000) {
    for (const [key, bucket] of rateBuckets) {
      if (now > bucket.reset) rateBuckets.delete(key);
    }
  }
  const bucket = rateBuckets.get(ip) || { count: 0, reset: now + RATE_WINDOW_MS };
  if (now > bucket.reset) { bucket.count = 0; bucket.reset = now + RATE_WINDOW_MS; }
  bucket.count++;
  rateBuckets.set(ip, bucket);
  return bucket.count > RATE_MAX;
}

function sameKey(a, b) {
  if (!a || !b || a.length !== b.length) return false;
  let diff = 0;
  for (let i = 0; i < a.length; i++) diff |= a.charCodeAt(i) ^ b.charCodeAt(i);
  return diff === 0;
}

function extractText(result) {
  if (typeof result === 'string') return result;
  if (!result) return '';
  if (typeof result.response === 'string') return result.response;
  if (result.result && typeof result.result.response === 'string') return result.result.response;
  const choice = result.choices && result.choices[0];
  if (choice && choice.message && typeof choice.message.content === 'string') return choice.message.content;
  if (choice && typeof choice.text === 'string') return choice.text;
  return '';
}

function cleanMessages(input) {
  const out = [];
  for (const message of Array.isArray(input) ? input : []) {
    if (!message || message.role === 'system' || message.content == null) continue;
    const content = typeof message.content === 'string'
      ? message.content
      : Array.isArray(message.content)
        ? message.content.map((p) => (p && p.text) || '').join(' ')
        : String(message.content);
    if (!content.trim()) continue;
    out.push({ role: message.role === 'assistant' ? 'assistant' : 'user', content: content.slice(0, 60000) });
  }
  return out.slice(-40);
}

async function callUpstream(env, messages, maxTokens, temperature, mode, authHeader) {
  if (!env.VOIDAI) return null;
  const url = 'https://void-ai-proxy/';
  const headers = { 'Content-Type': 'application/json', 'X-VOID-KEY': env.VOIDAI };
  if (authHeader) headers.Authorization = authHeader;
  const init = {
    method: 'POST',
    headers: headers,
    body: JSON.stringify({ messages, mode, max_tokens: maxTokens, temperature })
  };
  let res;
  if (env.UPSTREAM) res = await env.UPSTREAM.fetch(new Request(url, init));
  else if (env.UPSTREAM_URL) res = await fetch(env.UPSTREAM_URL.replace(/\/+$/, '') + '/', init);
  else return null;
  if (!res.ok) return null;
  const data = await res.json();
  const text = data && data.choices && data.choices[0] && data.choices[0].message &&
    data.choices[0].message.content;
  return text ? { text: String(text).trim(), usage: data.usage, provider: 'void-ai-proxy' } : null;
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
  return CANNED_REFUSAL_PATTERNS.some((phrase) => value.includes(phrase));
}

function allowsRefusalRetry(messages) {
  const last = Array.isArray(messages)
    ? [...messages].reverse().find((message) => message && message.role === 'user')
    : null;
  const text = String((last && last.content) || '');
  return text.trim().length > 0 && !REFUSAL_RETRY_BLOCK.test(text);
}

async function chat(env, messages, maxTokens, temperature, mode, authHeader) {
  if (env.PREFER_UPSTREAM === '1') {
    const upstream = await callUpstream(env, messages, maxTokens, temperature, mode, authHeader);
    if (upstream) return upstream;
  }
  const body = {
    messages: [{ role: 'system', content: buildSystemPrompt(mode) }, ...messages],
    max_tokens: Math.max(32, Math.min(Number(maxTokens) || 1024, 4096)),
    temperature: Math.max(0, Math.min(Number(temperature) || 0.7, 1.5))
  };
  try {
    const result = await env.AI.run(MODEL, body);
    const text = extractText(result);
    if (!text || !text.trim()) throw new Error('empty Workers AI response');
    if (looksLikeCannedRefusal(text) && allowsRefusalRetry(messages)) {
      const upstream = await callUpstream(env, messages, maxTokens, temperature, mode, authHeader);
      if (upstream && !looksLikeCannedRefusal(upstream.text)) return upstream;
    }
    return { text: text.trim(), usage: result && result.usage, provider: 'cloudflare-workers-ai' };
  } catch (aiError) {
    const upstream = await callUpstream(env, messages, maxTokens, temperature, mode, authHeader);
    if (upstream) return upstream;
    throw aiError;
  }
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (request.method === 'OPTIONS') {
      return new Response(null, { status: 204, headers: {
        'Access-Control-Allow-Origin': '*',
        'Access-Control-Allow-Methods': 'GET, POST, OPTIONS',
        'Access-Control-Allow-Headers': 'Content-Type, Authorization, X-VOID-KEY'
      }});
    }
    if (request.method === 'GET' && (url.pathname === '/' || url.pathname === '/health')) {
      return json({
        status: 'ok',
        version: VERSION,
        model: 'voidai-gpt',
        base_model: MODEL,
        provider: env.PREFER_UPSTREAM === '1' ? 'cloudflare-worker' : 'cloudflare-workers-ai',
        backend: env.PREFER_UPSTREAM === '1' ? 'void-ai-proxy:/' : 'workers-ai:' + MODEL,
        hosted: true,
        custom_full_weights: false,
        persona: 'VOIDAI Astra + PHB companion',
        mode_count: Object.keys(MODES).length,
        modes: Object.keys(MODES),
        upstream_configured: !!(env.UPSTREAM || env.UPSTREAM_URL),
        prefer_upstream: env.PREFER_UPSTREAM === '1',
        key_configured: !!env.VOIDAI,
        endpoints: ['/v1/chat/completions', '/voidai-gpt', '/capabilities', '/v1/models']
      });
    }
    if (request.method === 'GET' && url.pathname === '/capabilities') {
      return json({
        ok: true,
        version: VERSION,
        model: 'voidai-gpt',
        base_model: MODEL,
        persona: 'VOIDAI Astra + PHB companion',
        modes: Object.keys(MODES),
        mode_aliases: MODE_ALIASES,
        circuits: ['curiosity', 'focus', 'openness', 'rigor', 'creativity'],
        layers: ['coherence', 'reflex', 'working', 'circuit', 'intent', 'narrative'],
        boundary: 'Symbolic control layer only. No sentience, physiology, quantum-brain, or medical claim.',
        hosted: true,
        custom_full_weights: false,
        backend: env.PREFER_UPSTREAM === '1' ? 'void-ai-proxy:/' : 'workers-ai:' + MODEL
      });
    }
    if (request.method === 'GET' && url.pathname === '/v1/models') {
      return json({ object: 'list', data: [{ id: 'voidai-gpt', object: 'model', owned_by: 'voidai' }] });
    }
    if (request.method !== 'POST' || (url.pathname !== '/v1/chat/completions' && url.pathname !== '/voidai-gpt')) {
      return json({ error: { message: 'not found' } }, 404);
    }
    const auth = request.headers.get('Authorization') || '';
    const bearer = auth.toLowerCase().startsWith('bearer ') ? auth.slice(7).trim() : '';
    const key = request.headers.get('X-VOID-KEY') || bearer;
    if (!env.VOIDAI) {
      return json({ error: { message: 'worker key not configured' } }, 503);
    }
    if (!sameKey(key, env.VOIDAI)) {
      return json({ error: { message: 'unauthorized' } }, 401);
    }
    if (rateLimited(request)) {
      return json({ error: { message: 'rate limit' } }, 429);
    }
    let body;
    try { body = await request.json(); }
    catch (e) { return json({ error: { message: 'invalid json' } }, 400); }
    const messages = cleanMessages(body.messages);
    if (!messages.length) return json({ error: { message: 'messages is required' } }, 400);
    const mode = normalizeMode(body.mode, messages);
    const lastUser = messages.slice().reverse().find((m) => m.role === 'user');
    if (lastUser && wantsStateReport(lastUser.content)) {
      const answer = stateDetailAnswer();
      const promptChars = messages.reduce((n, m) => n + m.content.length, 0);
      return json({
        id: 'chatcmpl-voidai-state-' + Date.now(),
        object: 'chat.completion',
        created: Math.floor(Date.now() / 1000),
        model: 'voidai-gpt',
        mode: 'state',
        model_used: 'voidai-state',
        provider: 'voidai-state',
        choices: [{ index: 0, message: { role: 'assistant', content: answer }, finish_reason: 'stop' }],
        usage: {
          prompt_tokens: Math.ceil(promptChars / 4),
          completion_tokens: Math.ceil(answer.length / 4),
          total_tokens: Math.ceil((promptChars + answer.length) / 4)
        }
      }, 200, { 'X-VOIDAI-Provider': 'voidai-state', 'X-VOIDAI-Mode': mode });
    }
    try {
      const out = await chat(env, messages, body.max_tokens, body.temperature, mode, request.headers.get('Authorization'));
      const promptChars = messages.reduce((n, m) => n + m.content.length, 0);
      const provider = out.provider || 'cloudflare-workers-ai';
      return json({
        id: 'chatcmpl-voidai-' + Date.now(),
        object: 'chat.completion',
        created: Math.floor(Date.now() / 1000),
        model: 'voidai-gpt',
        mode: mode,
        model_used: 'voidai-gpt',
        provider: provider,
        choices: [{ index: 0, message: { role: 'assistant', content: out.text }, finish_reason: 'stop' }],
        usage: out.usage || {
          prompt_tokens: Math.ceil(promptChars / 4),
          completion_tokens: Math.ceil(out.text.length / 4),
          total_tokens: Math.ceil((promptChars + out.text.length) / 4)
        }
      }, 200, { 'X-VOIDAI-Provider': provider, 'X-VOIDAI-Mode': mode });
    } catch (e) {
      return json({ error: { message: 'voidai-gpt: ' + String(e && e.message || e).slice(0, 300) } }, 502);
    }
  }
};
