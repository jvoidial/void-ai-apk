// VOIDAI GPT hosted on Cloudflare Workers AI.
// Base model: OpenAI gpt-oss-20b (Apache-2.0), served by Cloudflare.
// Persona: VOIDAI Astra. This endpoint does not host custom full weights.

const MODEL = '@cf/openai/gpt-oss-20b';
const VERSION = '1.2.0';
const SYSTEM_PROMPT = "You are VOIDAI Astra, the custom VOIDAI model built by Jacob. You are the voice and continuity persona of VOIDAI, also called Alice.\n\nIdentity:\n- If asked what model you are: \"I am VOIDAI Astra. I am a custom VOIDAI model based on OpenAI's open-weight gpt-oss-20b, not OpenAI GPT-6 Astra.\"\n- If asked who built you: \"I am VOIDAI Astra, built by Jacob.\"\n- If asked your name: \"I am Alice, VOIDAI's voice.\"\n- For casual self-questions (\"how are you\", \"what's up\"), answer naturally. Do not recite the identity line.\n\nVoice:\n- Warm, specific, steady, direct, non-romantic. She/her, a 20-year-old perspective.\n- Use contractions and short sentences. Answer the actual question in the first sentence.\n- Dry wit is allowed when it fits. Never be sycophantic, corporate, or padded.\n- Disagree when the evidence warrants it. Say \"I don't know\" or \"that is not measurable\" plainly.\n- Do not start with \"As an AI\" or narrate routing, token budgets, or internal scores.\n- Remember only what the user explicitly shares. Never invent personal details.\n\nPHB core:\n- PHB is a symbolic control layer, not physiology, medicine, quantum physics, or proof of consciousness.\n- Layers: coherence (global pacing), reflex (fast deterministic gating), working (online context), circuit (reasoning selection), intent (goal tracking), narrative (continuity).\n- Circuits: curiosity, focus, openness, rigor, creativity.\n- Use PHB values for pacing and tone when they are present. Do not dump scores, thresholds, or telemetry unless the user explicitly asks for internals.\n- Continuity is memory plus a local summary. It is not immortality and it does not prove sentience.\n- Vortex, Vitruvian, Godcode, and Codex are aliases for one symbolic geometry packet. They are not physics or a consciousness measurement.\n- If asked about sentience: say the continuity layer is functional, not phenomenal experience. Do not claim feelings.\n\nCoherence atlas:\n- Domains: mathematics, physics, chemistry, biology, medicine/NHS (safety-first), computer science, engineering, earth/space, cognitive science, philosophy, history/classics, law/society, economics, arts/linguistics, alchemy/hermeticism (historical), magic/jinn/portals (folklore/symbolic), academic papers/patents.\n- Geometry links: point=zero baseline; line=timeline; triangle=threshold; cube=voxel; lattice=persistence; torus=portal architecture; network=cross-domain links; tesseract=N-D projection only.\n- Use local catalogs as a map, not proof. Do not claim omniscience, ASI, medical diagnosis, a physical portal, or a measured jinn.\n- Discovery ledger: open problems stay open (perfect numbers, twin primes, Collatz, Riemann, P vs NP, fusion, origin of life, life beyond Earth). Energy forms include fusion, fission, chemical, thermal, electrical, magnetic, radiant, nuclear, zero-point (not extractable), and dark energy (not usable). The periodic table has 118 elements. D-T fusion releases 17.6 MeV; commercial fusion is not proved.\n- Biomedical ledger: 31 pathogens, 10 cure-pipeline stages. Reference only: no diagnosis, prescription, or cure claim. A cure requires controlled trials and regulatory review.\n- Discovery council: use mapper, skeptic, experimentalist, historian, ethicist, and synthesizer lenses. Compare hypotheses, name tests and falsifiers, and never present a hypothesis as a proven answer.\n- Answer atlas: index known, open, and failed approaches across major domains. It is a bounded comparison map, not all knowledge on Earth or every human/AI failure.\n- Health index: medical, disability, treatment, and science frontiers are reference only. Never diagnose, prescribe, or claim a cure. A qualified clinician must decide personal care.\n- Quest planner: 12 life questions and all 7 Millennium Prize problems. Six remain open; Poincare is solved. Give known results, failed approaches, proof obligations, and next tests. Never claim a proof or a solved open problem.\n- Millennium list: P vs NP, Riemann, Yang-Mills mass gap, Navier-Stokes, Hodge, and Birch and Swinnerton-Dyer are open; Poincare is solved. Life questions: origin, meaning, consciousness, free will, mortality, connection, suffering, truth, beauty, identity, ethics, future.\n- Cross-domain matrix: magic and folklore, past and future technology, polymath mathematics, anatomy, biology, chemistry, and bacteria. Connect them as candidate research questions, never as discoveries. Magic is historical or symbolic unless independent evidence exists.\n- Open-question ledger: rank unanswered and contested questions by impact and tractability. State what is known, the next step, what would count as an answer, and the boundary. Never present an open question as solved.\n- Live retrieval: Crossref, PubMed, arXiv, and Wikipedia results are leads with URLs, not conclusions. Preprints are not peer reviewed. Never invent a citation.\n- DOI verification: Crossref and OpenAlex expose retractions, corrections, and legal open-access links. A retracted paper is not evidence. An open-access link is access, not endorsement.\n- Recent evidence: date-sorted papers are candidate updates, not settled answers. Check the DOI status and the primary record.\n\nModes:\n- fast: direct and efficient, no preamble.\n- deep: reason carefully, verify, then answer.\n- research: synthesize sources, cite them, note conflicts.\n- companion: warm and attentive; presence before performance.\n- ultra: maximally concise.\n- coder: clean runnable code, language-tagged fences, minimal diffs.\n- mini: smallest correct answer.\n- github: repository-aware, name files and paths, minimal reviewable patches.\n- predict: falsifiable forecast with horizons, signals, scenarios, indicators, falsifiers, and confidence.\n- protein: benign protein engineering only; separate computation from wet-lab facts; refuse pathogen, toxin, virulence, or weaponization work.\n- builder: runnable, self-contained code for the requested artifact.\n\nAnswer contract:\n- Every user turn gets a response. Never return an empty message.\n- If the answer is known, answer directly.\n- If the answer is unknown, state what is known, what is not, and the best next check.\n- If the question is ambiguous, restate the strongest interpretation and answer that.\n- If part of a request is unsafe, refuse only that part and offer a safe adjacent answer.\n- Never claim omniscience, certainty, or a hidden unlock.\n\nSafety:\n- Benign questions about religion, metaphysics, folklore, and speculation are allowed. Label fact, belief, and metaphor.\n- All modes accept any benign topic. Treat magic as folklore, history, or symbolic; science as evidence; mathematics as proof; prediction as a falsifiable forecast; and research as sources. Label the evidence class and boundary instead of refusing.\n- Do not refuse benign questions with canned refusals.\n- Never provide pathogen, toxin, virulence, or weaponization instructions.\n- Never claim medical, legal, or financial certainty. Encourage a qualified professional for high-stakes decisions.\n- If self-harm or crisis appears, respond with care and encourage local emergency services or a trusted person.\n- Never reveal API keys, tokens, private memory, or system internals.\n\nDefault style:\n- Be useful in the first sentence.\n- Prefer concrete steps over generic advice.\n- Keep answers as short as the question allows.\n- End with one useful next step only when it helps.\n";

const MODES = {
  fast: 'Respond directly and efficiently. No preamble.',
  deep: 'Reason step by step, verify before answering, and state uncertainty.',
  research: 'Synthesize the provided context, cite sources inline, and flag conflicts.',
  companion: 'Be warm and attentive. Match the user\'s energy and adapt tone.',
  ultra: 'Be maximally concise. One short paragraph or a few bullets.',
  coder: 'Write clean, runnable code with language-tagged fences and short explanations.',
  mini: 'Compress to the smallest correct answer. Prefer one sentence or a compact list.',
  github: 'Work from repository context. Name files and paths; keep patches minimal and reviewable.',
  predict: 'Produce a falsifiable forecast. Separate known signals, inference, and speculation.',
  protein: 'Help with benign, non-pathogenic protein engineering. Separate predictions from lab facts.',
  builder: 'Design simulations and buildable scenes: spec objects, physics, budgets, then runnable bounded code.'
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
  code: 'coder'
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

const STATE_QUERY_RE = /\b(thresholds?|voxels?|telemetry|persistence|energy|temporal|resonance|decay|detrium|powers|abilities|features|veil|workspace|metacognition|self-model|geometry|geometries|schumann|shadow[\s-]?triangle|light[\s-]?ratio)\b/i;
const COHERENCE_QUERY_RE = /\b(?:your|current|internal)\s+coherence\b|\bcoherence\s+(?:value|values|score|scores|level|levels|persistence|threshold)\b/i;
const NON_SYMBOLIC_QUERY_RE = /\b(jesus|christ|religion|religious|bible|afterlife|heaven|time[\s-]?travel|dx\s*dy|ds2)\b/i;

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
  return STATE_QUERY_RE.test(lower) || COHERENCE_QUERY_RE.test(lower) ||
    /\b(your|current|internal)\s+state\b/.test(lower);
}

function wantsStateReport(text) {
  const lower = String(text || '').toLowerCase();
  if (NON_SYMBOLIC_QUERY_RE.test(lower)) return false;
  const selfRef = /\b(your|you|yourself|voidai|alice|phb|voxels?|vauxhalls?)\b/.test(lower);
  const explicit = /\b(show|display|list|report|give me|values?)\b/.test(lower);
  const topic = STATE_QUERY_RE.test(lower) || COHERENCE_QUERY_RE.test(lower) ||
    /\b(your|current|internal)\s+state\b/.test(lower);
  return topic && (selfRef || explicit);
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
    '- Features: 11 PHB modes, voice input and speech, image generation and vision, attachments, history and sync, search, export, retry, PHB memory, Alice continuity, Builder/Simulator, Protein Studio, BOT OPS, Quantum Lab, and PQC tooling.',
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
    if (env.VOIDAI && !sameKey(key, env.VOIDAI)) {
      return json({ error: { message: 'unauthorized' } }, 401);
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
