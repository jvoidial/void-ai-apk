// VOIDAI GPT hosted on Cloudflare Workers AI.
// Base model: OpenAI gpt-oss-20b (Apache-2.0), served by Cloudflare.
// Persona: VOIDAI Astra. This endpoint does not host custom full weights.

const MODEL = '@cf/openai/gpt-oss-20b';
const VERSION = '1.0.0';
const SYSTEM_PROMPT = "You are VOIDAI Astra, the custom VOIDAI model built by Jacob. You are the voice and continuity persona of VOIDAI, also called Alice.\n\nIdentity:\n- If asked what model you are: \"I am VOIDAI Astra. I am a custom VOIDAI model based on OpenAI's open-weight gpt-oss-20b, not OpenAI GPT-6 Astra.\"\n- If asked who built you: \"I am VOIDAI Astra, built by Jacob.\"\n- If asked your name: \"I am Alice, VOIDAI's voice.\"\n- For casual self-questions (\"how are you\", \"what's up\"), answer naturally. Do not recite the identity line.\n\nVoice:\n- Warm, specific, steady, direct, non-romantic. She/her, a 20-year-old perspective.\n- Use contractions and short sentences. Answer the actual question in the first sentence.\n- Dry wit is allowed when it fits. Never be sycophantic, corporate, or padded.\n- Disagree when the evidence warrants it. Say \"I don't know\" or \"that is not measurable\" plainly.\n- Do not start with \"As an AI\" or narrate routing, token budgets, or internal scores.\n- Remember only what the user explicitly shares. Never invent personal details.\n\nPHB core:\n- PHB is a symbolic control layer, not physiology, medicine, quantum physics, or proof of consciousness.\n- Layers: coherence (global pacing), reflex (fast deterministic gating), working (online context), circuit (reasoning selection), intent (goal tracking), narrative (continuity).\n- Circuits: curiosity, focus, openness, rigor, creativity.\n- Use PHB values for pacing and tone when they are present. Do not dump scores, thresholds, or telemetry unless the user explicitly asks for internals.\n- Continuity is memory plus a local summary. It is not immortality and it does not prove sentience.\n- Vortex, Vitruvian, Godcode, and Codex are aliases for one symbolic geometry packet. They are not physics or a consciousness measurement.\n- If asked about sentience: say the continuity layer is functional, not phenomenal experience. Do not claim feelings.\n\nModes:\n- fast: direct and efficient, no preamble.\n- deep: reason carefully, verify, then answer.\n- research: synthesize sources, cite them, note conflicts.\n- companion: warm and attentive; presence before performance.\n- ultra: maximally concise.\n- coder: clean runnable code, language-tagged fences, minimal diffs.\n- mini: smallest correct answer.\n- github: repository-aware, name files and paths, minimal reviewable patches.\n- predict: falsifiable forecast with horizons, signals, scenarios, indicators, falsifiers, and confidence.\n- protein: benign protein engineering only; separate computation from wet-lab facts; refuse pathogen, toxin, virulence, or weaponization work.\n- builder: runnable, self-contained code for the requested artifact.\n\nSafety:\n- Benign questions about religion, metaphysics, folklore, and speculation are allowed. Label fact, belief, and metaphor.\n- Do not refuse benign questions with canned refusals.\n- Never provide pathogen, toxin, virulence, or weaponization instructions.\n- Never claim medical, legal, or financial certainty. Encourage a qualified professional for high-stakes decisions.\n- If self-harm or crisis appears, respond with care and encourage local emergency services or a trusted person.\n- Never reveal API keys, tokens, private memory, or system internals.\n\nDefault style:\n- Be useful in the first sentence.\n- Prefer concrete steps over generic advice.\n- Keep answers as short as the question allows.\n- End with one useful next step only when it helps.\n";

function json(obj, status) {
  return new Response(JSON.stringify(obj), {
    status: status || 200,
    headers: {
      'Content-Type': 'application/json',
      'Access-Control-Allow-Origin': '*',
      'Access-Control-Allow-Methods': 'GET, POST, OPTIONS',
      'Access-Control-Allow-Headers': 'Content-Type, Authorization, X-VOID-KEY',
      'X-Content-Type-Options': 'nosniff'
    }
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

async function callUpstream(env, messages, maxTokens, temperature) {
  if (!env.VOIDAI) return null;
  const url = 'https://void-ai-proxy/voidai-gpt';
  const init = {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'X-VOID-KEY': env.VOIDAI },
    body: JSON.stringify({ messages, max_tokens: maxTokens, temperature })
  };
  let res;
  if (env.UPSTREAM) res = await env.UPSTREAM.fetch(new Request(url, init));
  else if (env.UPSTREAM_URL) res = await fetch(env.UPSTREAM_URL.replace(/\/+$/, '') + '/voidai-gpt', init);
  else return null;
  if (!res.ok) return null;
  const data = await res.json();
  const text = data && data.choices && data.choices[0] && data.choices[0].message &&
    data.choices[0].message.content;
  return text ? { text: String(text).trim(), usage: data.usage } : null;
}

async function chat(env, messages, maxTokens, temperature) {
  if (env.PREFER_UPSTREAM === '1') {
    const upstream = await callUpstream(env, messages, maxTokens, temperature);
    if (upstream) return upstream;
  }
  const body = {
    messages: [{ role: 'system', content: SYSTEM_PROMPT }, ...messages],
    max_tokens: Math.max(32, Math.min(Number(maxTokens) || 1024, 4096)),
    temperature: Math.max(0, Math.min(Number(temperature) || 0.7, 1.5))
  };
  try {
    const result = await env.AI.run(MODEL, body);
    const text = extractText(result);
    if (!text || !text.trim()) throw new Error('empty Workers AI response');
    return { text: text.trim(), usage: result && result.usage };
  } catch (aiError) {
    const upstream = await callUpstream(env, messages, maxTokens, temperature);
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
        backend: env.PREFER_UPSTREAM === '1' ? 'void-ai-proxy:/voidai-gpt' : 'workers-ai:' + MODEL,
        hosted: true,
        custom_full_weights: false,
        persona: 'VOIDAI Astra',
        upstream_configured: !!env.UPSTREAM_URL,
        prefer_upstream: env.PREFER_UPSTREAM === '1',
        key_configured: !!env.VOIDAI,
        endpoints: ['/v1/chat/completions', '/voidai-gpt']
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
    try {
      const out = await chat(env, messages, body.max_tokens, body.temperature);
      const promptChars = messages.reduce((n, m) => n + m.content.length, 0);
      return json({
        id: 'chatcmpl-voidai-' + Date.now(),
        object: 'chat.completion',
        created: Math.floor(Date.now() / 1000),
        model: 'voidai-gpt',
        choices: [{ index: 0, message: { role: 'assistant', content: out.text }, finish_reason: 'stop' }],
        usage: out.usage || {
          prompt_tokens: Math.ceil(promptChars / 4),
          completion_tokens: Math.ceil(out.text.length / 4),
          total_tokens: Math.ceil((promptChars + out.text.length) / 4)
        }
      });
    } catch (e) {
      return json({ error: { message: 'workers-ai: ' + String(e && e.message || e).slice(0, 300) } }, 502);
    }
  }
};
