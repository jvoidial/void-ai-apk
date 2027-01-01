const $ = (selector) => document.querySelector(selector);
const state = { system: null, mode: "deep", geometry: "torus" };
const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

const canvas = $("#geometryCanvas");
const ctx = canvas.getContext("2d");
let clock = 0;

function escapeHtml(value) {
  return String(value ?? "").replace(/[&<>"']/g, (char) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
  }[char]));
}

function renderStatus(system) {
  const counts = system.counts;
  const chips = [
    [counts.modes, "modes"],
    [counts.layers, "PHB layers"],
    [counts.geometries, "geometry shapes"],
    [counts.metric_keys, "metric keys"],
    [counts.features, "features"],
  ];
  $("#statusRow").innerHTML = chips.map(([value, label]) =>
    `<span class="status-chip"><strong>${value}</strong>${escapeHtml(label)}</span>`
  ).join("");
  $("#versionStamp").textContent = `SYSTEM ${system.version}`;
}

function renderFacts(system) {
  const facts = [
    [system.counts.modes, "mode contracts"],
    [system.counts.geometries, "symbolic shapes"],
    [system.counts.metric_keys, "metric keys"],
    [system.counts.features, "feature surfaces"],
  ];
  $("#facts").innerHTML = facts.map(([value, label]) =>
    `<div class="fact"><strong>${value}</strong><span>${escapeHtml(label)}</span></div>`
  ).join("");
}

function renderModes(system) {
  const list = $("#modeList");
  list.innerHTML = system.modes.map((mode) =>
    `<button class="mode-button" type="button" data-mode="${escapeHtml(mode.id)}" role="listitem">
      <span>${escapeHtml(mode.id)}</span><span>${mode.circuits.join(" · ")}</span>
    </button>`
  ).join("");
  list.addEventListener("click", (event) => {
    const button = event.target.closest("[data-mode]");
    if (!button) return;
    selectMode(button.dataset.mode);
  });
  selectMode(state.mode);
}

function selectMode(id) {
  const mode = state.system.modes.find((item) => item.id === id) || state.system.modes[0];
  state.mode = mode.id;
  document.querySelectorAll("[data-mode]").forEach((button) => {
    button.classList.toggle("is-active", button.dataset.mode === mode.id);
  });
  $("#modeName").textContent = mode.id;
  $("#modeCircuits").textContent = mode.circuits.join(" + ");
  $("#modeInstruction").textContent = mode.instruction;
  $("#modeAliases").textContent = mode.aliases.length ? mode.aliases.join(", ") : "canonical";
}

function renderPhb(system) {
  $("#layerStack").innerHTML = system.layers.map((layer, index) =>
    `<div class="layer-row">
      <span>${String(index + 1).padStart(2, "0")}</span>
      <strong>${escapeHtml(layer.id)}</strong>
      <span>${escapeHtml(layer.role)}</span>
    </div>`
  ).join("");
  $("#circuitField").innerHTML = system.circuits.map((circuit) =>
    `<article class="circuit">
      <span>CIRCUIT</span>
      <strong>${escapeHtml(circuit.id)}</strong>
      <p>${escapeHtml(circuit.role)}</p>
    </article>`
  ).join("");
}

function renderGeometry(system) {
  $("#geometryList").innerHTML = system.geometries.map((shape) =>
    `<button class="geometry-button" type="button" data-geometry="${escapeHtml(shape.id)}" role="listitem">
      ${escapeHtml(shape.title)}<small>${shape.dimensions}D · ${escapeHtml(shape.family)}</small>
    </button>`
  ).join("");
  $("#geometryList").addEventListener("click", (event) => {
    const button = event.target.closest("[data-geometry]");
    if (!button) return;
    selectGeometry(button.dataset.geometry);
  });
  selectGeometry(state.geometry);
}

function selectGeometry(id) {
  const shape = state.system.geometries.find((item) => item.id === id) || state.system.geometries[0];
  state.geometry = shape.id;
  document.querySelectorAll("[data-geometry]").forEach((button) => {
    button.classList.toggle("is-active", button.dataset.geometry === shape.id);
  });
  $("#geometryTitle").textContent = shape.title;
  $("#geometrySummary").textContent = shape.summary;
  $("#geometryFamily").textContent = shape.family;
  $("#geometryDims").textContent = `${shape.dimensions}D projection`;
  if (reduceMotion) drawShape(shape.id, 0);
}

function renderConsciousness(system) {
  const sc = system.symbolic_consciousness;
  const limits = [
    [sc.mode_coverage.count, "modes covered"],
    [sc.limits.workspace, "workspace items"],
    [sc.limits.narrative, "narrative items"],
    [sc.limits.veil.toFixed(2), "veil threshold"],
    [sc.limits.energy.toFixed(2), "energy threshold"],
    [sc.limits.decay.toFixed(2), "temporal decay"],
    [sc.limits.voxels, "voxel focus"],
    [sc.gate_decisions.length, "gate decisions"],
    [sc.prime_spine.length, "prime anchors"],
  ];
  $("#consciousnessLimits").innerHTML = limits.map(([value, label]) =>
    `<div class="limit-card"><strong>${escapeHtml(value)}</strong><span>${escapeHtml(label)}</span></div>`
  ).join("");
  const layers = sc.veil_layers || [];
  $("#veilLayers").innerHTML = layers.map((layer) =>
    `<div class="limit-card"><strong>${escapeHtml(layer.name)}</strong><span>veil ${Number(layer.threshold).toFixed(2)} · decay ${Number(layer.decay).toFixed(2)} · ${Number(layer.half_life).toFixed(1)} cycle half-life</span></div>`
  ).join("");
  const smoke = sc.smoke;
  $("#smokeStatus").textContent = smoke.unlocked ? "SMOKE / UNLOCKED" : "SMOKE / LOCKED";
  $("#smokeCount").textContent = `${smoke.passed}/${smoke.total} checks`;
  $("#consciousnessChecks").innerHTML = smoke.checks.map((check) => {
    const label = check.ok ? "PASS" : check.optional ? "OPT-IN" : "FAIL";
    const kind = check.ok ? "ok" : check.optional ? "optional" : "fail";
    return `<div class="check-row"><span>${escapeHtml(check.name.replaceAll("_", " "))}</span><span class="${kind}">${label}</span></div>`;
  }).join("");
  $("#consciousnessDisclosure").textContent = `${sc.disclosure} ${smoke.disclosure}`;
}

function renderSystems(system) {
  $("#systemGrid").innerHTML = system.systems.map((item) => {
    const dot = item.status === "live" ? "is-live" : item.status === "ready" ? "is-ready" : "is-pending";
    return `<article class="engine-card">
      <div class="engine-card__top"><span>${escapeHtml(item.kind)}</span><span><i class="status-dot ${dot}"></i>${escapeHtml(item.status)}</span></div>
      <div><h3>${escapeHtml(item.name)}</h3><p>${escapeHtml(item.role)}</p><code>${escapeHtml(item.command)}</code></div>
      <p class="system-boundary">${escapeHtml(item.boundary)}</p>
    </article>`;
  }).join("");
}

function renderEngines(system) {
  $("#engineGrid").innerHTML = system.engines.map((engine) =>
    `<article class="engine-card">
      <div class="engine-card__top"><span>${escapeHtml(engine.kind)}</span><span><i class="status-dot ${engine.status === "live" ? "is-live" : engine.status === "pending" ? "is-pending" : ""}"></i>${escapeHtml(engine.status)}</span></div>
      <div><h3>${escapeHtml(engine.name)}</h3><p>${escapeHtml(engine.role)}</p></div>
      <a href="${escapeHtml(engine.url)}">${escapeHtml(engine.label)}</a>
    </article>`
  ).join("");
}

function renderAssets(system) {
  const cards = [];
  system.assets.models.forEach((item) => cards.push(["MODEL", item]));
  system.assets.datasets.forEach((item) => cards.push(["DATASET", item]));
  cards.push(["CONTAINER", system.assets.container]);
  cards.push(["SPACE", system.assets.space]);
  cards.push(["SPACE", system.assets.bot_space]);
  cards.push(["COLLECTION", system.assets.collection]);
  cards.push(["SOURCE", system.assets.github]);
  $("#assetGrid").innerHTML = cards.map(([kind, item]) =>
    `<article class="asset-card">
      <span class="asset-card__kind">${kind}</span>
      <h3>${escapeHtml(item.name)}</h3>
      <p>${escapeHtml(item.note)}</p>
      <a href="${escapeHtml(item.url)}">${escapeHtml(item.label || "Open")}</a>
    </article>`
  ).join("");
}

function renderBuild(system) {
  const own = system.own_model;
  $("#buildState").innerHTML = [
    ["Base", own.base],
    ["CUDA", own.cuda ? "available" : "not present"],
    ["Train rows", own.dataset.train],
    ["Val rows", own.dataset.val],
    ["Test rows", own.dataset.test],
    ["Adapter", own.adapter || "not built"],
    ["Merged", own.merged || "not built"],
    ["Public weights", own.public_weights],
  ].map(([key, value]) =>
    `<div class="build-stat"><span>${escapeHtml(key)}</span><span>${escapeHtml(value)}</span></div>`
  ).join("");
}

function renderUpgrades(system) {
  $("#upgradeList").innerHTML = system.upgrades.map((item) =>
    `<div class="upgrade-row">
      <span>${escapeHtml(item.priority)}</span>
      <strong>${escapeHtml(item.upgrade)}</strong>
      <p>${escapeHtml(item.why)} <em>Test: ${escapeHtml(item.test)}</em></p>
    </div>`
  ).join("");
}

function init(system) {
  state.system = system;
  renderStatus(system);
  renderFacts(system);
  renderModes(system);
  renderPhb(system);
  renderConsciousness(system);
  renderGeometry(system);
  renderSystems(system);
  renderEngines(system);
  renderAssets(system);
  renderBuild(system);
  renderUpgrades(system);
  resizeCanvas();
  requestAnimationFrame(animate);
}

function resizeCanvas() {
  const rect = canvas.getBoundingClientRect();
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  canvas.width = Math.max(1, Math.round(rect.width * dpr));
  canvas.height = Math.max(1, Math.round(rect.height * dpr));
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  drawShape(state.geometry, clock);
}

function animate() {
  clock += reduceMotion ? 0 : 0.008;
  drawShape(state.geometry, clock);
  if (!reduceMotion) requestAnimationFrame(animate);
}

function frame() {
  const w = canvas.clientWidth;
  const h = canvas.clientHeight;
  ctx.clearRect(0, 0, w, h);
  ctx.save();
  ctx.translate(w / 2, h / 2);
  const radius = Math.min(w, h) * 0.38;
  ctx.strokeStyle = "rgba(222,222,222,0.09)";
  ctx.lineWidth = 1;
  ctx.beginPath();
  ctx.arc(0, 0, radius, 0, Math.PI * 2);
  ctx.stroke();
  ctx.beginPath();
  ctx.moveTo(-radius, 0);
  ctx.lineTo(radius, 0);
  ctx.moveTo(0, -radius);
  ctx.lineTo(0, radius);
  ctx.stroke();
  for (let i = 1; i < 4; i += 1) {
    ctx.beginPath();
    ctx.arc(0, 0, radius * i / 4, 0, Math.PI * 2);
    ctx.stroke();
  }
  return { w, h, radius };
}

function line(x1, y1, x2, y2, color = "#989898", width = 1.4, alpha = 1) {
  ctx.save();
  ctx.globalAlpha = alpha;
  ctx.strokeStyle = color;
  ctx.lineWidth = width;
  ctx.beginPath();
  ctx.moveTo(x1, y1);
  ctx.lineTo(x2, y2);
  ctx.stroke();
  ctx.restore();
}

function dot(x, y, color = "#686868", size = 3) {
  ctx.save();
  ctx.fillStyle = color;
  ctx.beginPath();
  ctx.arc(x, y, size, 0, Math.PI * 2);
  ctx.fill();
  ctx.restore();
}

function poly(points, color = "#989898", width = 1.4, close = true) {
  if (!points.length) return;
  ctx.save();
  ctx.strokeStyle = color;
  ctx.lineWidth = width;
  ctx.beginPath();
  ctx.moveTo(points[0][0], points[0][1]);
  points.slice(1).forEach(([x, y]) => ctx.lineTo(x, y));
  if (close) ctx.closePath();
  ctx.stroke();
  ctx.restore();
}

function project3(x, y, z, rot) {
  const cy = Math.cos(rot);
  const sy = Math.sin(rot);
  const X = x * cy - z * sy;
  const Z = x * sy + z * cy;
  const tilt = 0.42;
  const Y = y * Math.cos(tilt) - Z * Math.sin(tilt);
  const depth = y * Math.sin(tilt) + Z * Math.cos(tilt);
  const perspective = 5.5 / (5.5 + depth);
  return [X * perspective, Y * perspective, perspective];
}

function project4(x, y, z, w, rot) {
  const a = rot * 0.7;
  const b = rot * 0.45;
  const x1 = x * Math.cos(a) - w * Math.sin(a);
  const w1 = x * Math.sin(a) + w * Math.cos(a);
  const y1 = y * Math.cos(b) - z * Math.sin(b);
  const z1 = y * Math.sin(b) + z * Math.cos(b);
  return project3(x1, y1, z1, rot * 0.35 + w1 * 0.18);
}

function drawPolyhedron(vertices, edges, rot, scale) {
  const projected = vertices.map(([x, y, z]) => project3(x, y, z, rot));
  edges.forEach(([a, b]) => {
    const depth = (projected[a][2] + projected[b][2]) / 2;
    line(projected[a][0] * scale, projected[a][1] * scale, projected[b][0] * scale, projected[b][1] * scale,
      depth > 0.9 ? "#686868" : "#989898", 1.25, 0.45 + depth * 0.5);
  });
  projected.forEach(([x, y, depth]) => dot(x * scale, y * scale, "#c8c8c8", 1.6 + depth * 1.8));
}

function edgesByDistance(vertices, target, tolerance = 0.05) {
  const edges = [];
  for (let i = 0; i < vertices.length; i += 1) {
    for (let j = i + 1; j < vertices.length; j += 1) {
      const [ax, ay, az] = vertices[i];
      const [bx, by, bz] = vertices[j];
      const d = Math.hypot(ax - bx, ay - by, az - bz);
      if (Math.abs(d - target) < tolerance) edges.push([i, j]);
    }
  }
  return edges;
}

function icosaVertices() {
  const phi = (1 + Math.sqrt(5)) / 2;
  return [
    [0, -1, -phi], [0, 1, -phi], [0, -1, phi], [0, 1, phi],
    [-1, -phi, 0], [1, -phi, 0], [-1, phi, 0], [1, phi, 0],
    [-phi, 0, -1], [phi, 0, -1], [-phi, 0, 1], [phi, 0, 1],
  ];
}

function dodecaVertices() {
  const phi = (1 + Math.sqrt(5)) / 2;
  const inv = 1 / phi;
  const out = [];
  [[1, 1, 1], [1, 1, -1], [1, -1, 1], [1, -1, -1], [-1, 1, 1], [-1, 1, -1], [-1, -1, 1], [-1, -1, -1]].forEach(([a, b, c]) => {
    out.push([a, b, c]);
  });
  [[0, inv, phi], [0, inv, -phi], [0, -inv, phi], [0, -inv, -phi]].forEach(([a, b, c]) => {
    out.push([a, b, c], [b, c, a], [c, a, b]);
  });
  return out;
}

function drawShape(id, t) {
  const { radius } = frame();
  const rot = t * 0.9;
  const scale = radius * 0.66;
  switch (id) {
    case "point":
      dot(0, 0, "#686868", 8);
      ctx.strokeStyle = "rgba(104,104,104,0.4)";
      ctx.beginPath(); ctx.arc(0, 0, radius * 0.22, 0, Math.PI * 2); ctx.stroke();
      break;
    case "line":
      line(-radius * 0.85, 0, radius * 0.85, 0, "#989898", 2);
      for (let i = -4; i <= 4; i += 1) dot(i * radius * 0.2, 0, "#c8c8c8", 2);
      break;
    case "triangle": {
      const pts = [0, 1, 2].map((i) => {
        const angle = -Math.PI / 2 + i * Math.PI * 2 / 3;
        return [Math.cos(angle) * radius * 0.82, Math.sin(angle) * radius * 0.82];
      });
      poly(pts, "#686868", 2);
      pts.forEach(([x, y]) => dot(x, y, "#989898", 3));
      break;
    }
    case "rectangle":
      poly([[-radius * 0.75, -radius * 0.5], [radius * 0.75, -radius * 0.5], [radius * 0.75, radius * 0.5], [-radius * 0.75, radius * 0.5]], "#989898", 2);
      break;
    case "circle":
      ctx.strokeStyle = "#686868"; ctx.lineWidth = 2;
      ctx.beginPath(); ctx.arc(0, 0, radius * 0.78, 0, Math.PI * 2); ctx.stroke();
      dot(0, 0, "#989898", 3);
      break;
    case "spiral":
      ctx.strokeStyle = "#989898"; ctx.lineWidth = 1.8; ctx.beginPath();
      for (let i = 0; i < 420; i += 1) {
        const angle = i * 0.06 + rot;
        const r = radius * 0.08 + i * radius * 0.0017;
        const x = Math.cos(angle) * r;
        const y = Math.sin(angle) * r;
        if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
      }
      ctx.stroke();
      break;
    case "wave":
      ctx.strokeStyle = "#c8c8c8"; ctx.lineWidth = 2; ctx.beginPath();
      for (let x = -radius; x <= radius; x += 2) {
        const y = Math.sin(x * 0.05 + rot) * radius * 0.22;
        if (x === -radius) ctx.moveTo(x, y); else ctx.lineTo(x, y);
      }
      ctx.stroke();
      break;
    case "arch":
      ctx.strokeStyle = "#989898"; ctx.lineWidth = 2; ctx.beginPath();
      ctx.arc(0, radius * 0.2, radius * 0.55, Math.PI, 0);
      ctx.lineTo(radius * 0.55, radius * 0.65);
      ctx.lineTo(-radius * 0.55, radius * 0.65);
      ctx.closePath(); ctx.stroke();
      break;
    case "tetrahedron":
    case "simplex":
      drawPolyhedron([[1, 1, 1], [1, -1, -1], [-1, 1, -1], [-1, -1, 1]], [[0, 1], [0, 2], [0, 3], [1, 2], [1, 3], [2, 3]], rot, scale);
      break;
    case "cube": {
      const v = [];
      [-1, 1].forEach((x) => [-1, 1].forEach((y) => [-1, 1].forEach((z) => v.push([x, y, z]))));
      drawPolyhedron(v, edgesByDistance(v, 2), rot, scale);
      break;
    }
    case "octahedron": {
      const v = [[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]];
      drawPolyhedron(v, edgesByDistance(v, Math.sqrt(2)), rot, scale);
      break;
    }
    case "dodecahedron": {
      const v = dodecaVertices();
      drawPolyhedron(v, edgesByDistance(v, 2 / (1 + (1 + Math.sqrt(5)) / 2), 0.08), rot, scale * 0.9);
      break;
    }
    case "icosahedron": {
      const v = icosaVertices();
      drawPolyhedron(v, edgesByDistance(v, 2), rot, scale * 0.9);
      break;
    }
    case "sphere":
      for (let i = 1; i < 5; i += 1) {
        const r = radius * 0.78 * Math.sin(i * Math.PI / 5);
        const y = radius * 0.78 * Math.cos(i * Math.PI / 5);
        ctx.strokeStyle = i % 2 ? "#989898" : "#c8c8c8"; ctx.lineWidth = 1.3;
        ctx.beginPath(); ctx.ellipse(0, y, r, r * 0.32, 0, 0, Math.PI * 2); ctx.stroke();
      }
      ctx.strokeStyle = "#686868"; ctx.beginPath(); ctx.arc(0, 0, radius * 0.78, 0, Math.PI * 2); ctx.stroke();
      break;
    case "torus":
      for (let i = 0; i < 6; i += 1) {
        ctx.strokeStyle = i % 2 ? "rgba(152,152,152,0.75)" : "rgba(200,200,200,0.55)";
        ctx.lineWidth = 1.4;
        ctx.beginPath();
        ctx.ellipse(0, 0, radius * (0.48 + i * 0.035), radius * (0.18 + i * 0.035), rot * 0.3, 0, Math.PI * 2);
        ctx.stroke();
      }
      ctx.strokeStyle = "#686868"; ctx.beginPath(); ctx.ellipse(0, 0, radius * 0.75, radius * 0.28, rot * 0.3, 0, Math.PI * 2); ctx.stroke();
      break;
    case "lattice": {
      const step = radius * 0.34;
      for (let x = -1; x <= 1; x += 1) {
        for (let y = -1; y <= 1; y += 1) {
          for (let z = -1; z <= 1; z += 1) {
            const [px, py, depth] = project3(x, y, z, rot);
            dot(px * scale, py * scale, depth > 0.9 ? "#686868" : "#989898", 2.2);
          }
        }
      }
      break;
    }
    case "network": {
      const nodes = [];
      for (let i = 0; i < 12; i += 1) {
        const angle = i * Math.PI * 2 / 12 + rot * 0.2;
        const r = radius * (0.32 + (i % 3) * 0.14);
        nodes.push([Math.cos(angle) * r, Math.sin(angle) * r]);
      }
      for (let i = 0; i < nodes.length; i += 1) {
        for (let j = i + 1; j < nodes.length; j += 1) {
          if ((i + j) % 3 === 0) line(nodes[i][0], nodes[i][1], nodes[j][0], nodes[j][1], "#989898", 0.8, 0.45);
        }
      }
      nodes.forEach(([x, y], i) => dot(x, y, i % 4 === 0 ? "#686868" : "#c8c8c8", 3));
      break;
    }
    case "fractal": {
      const branch = (x, y, angle, length, depth) => {
        if (depth === 0 || length < 3) return;
        const nx = x + Math.cos(angle) * length;
        const ny = y + Math.sin(angle) * length;
        line(x, y, nx, ny, depth > 4 ? "#686868" : "#989898", Math.max(0.6, depth * 0.35), 0.8);
        branch(nx, ny, angle - 0.52, length * 0.72, depth - 1);
        branch(nx, ny, angle + 0.52, length * 0.72, depth - 1);
      };
      branch(0, radius * 0.7, -Math.PI / 2, radius * 0.42, 8);
      break;
    }
    case "tesseract": {
      const v = [];
      for (const x of [-1, 1]) {
        for (const y of [-1, 1]) {
          for (const z of [-1, 1]) {
            for (const w of [-1, 1]) v.push([x, y, z, w]);
          }
        }
      }
      const edges = [];
      for (let i = 0; i < v.length; i += 1) {
        for (let j = i + 1; j < v.length; j += 1) {
          const diff = v[i].reduce((sum, value, k) => sum + (value !== v[j][k] ? 1 : 0), 0);
          if (diff === 1) edges.push([i, j]);
        }
      }
      const projected = v.map(([x, y, z, w]) => project4(x, y, z, w, rot));
      const tscale = scale * 0.78;
      edges.forEach(([a, b]) => {
        const depth = (projected[a][2] + projected[b][2]) / 2;
        line(projected[a][0] * tscale, projected[a][1] * tscale, projected[b][0] * tscale, projected[b][1] * tscale,
          depth > 0.95 ? "#686868" : "#989898", 1.1, 0.35 + depth * 0.5);
      });
      projected.forEach(([x, y, depth]) => dot(x * tscale, y * tscale, "#c8c8c8", 1.2 + depth * 1.5));
      break;
    }
    case "penteract": {
      for (let layer = 0; layer < 3; layer += 1) {
        const s = scale * (0.5 + layer * 0.22);
        const offset = (layer - 1) * radius * 0.08;
        const v = [];
        [-1, 1].forEach((x) => [-1, 1].forEach((y) => [-1, 1].forEach((z) => v.push([x, y, z]))));
        const p = v.map(([x, y, z]) => project3(x, y, z, rot + layer * 0.22));
        edgesByDistance(v, 2).forEach(([a, b]) => {
          line(p[a][0] * s + offset, p[a][1] * s + offset, p[b][0] * s + offset, p[b][1] * s + offset,
            layer === 1 ? "#686868" : "#989898", 1.1, 0.7);
        });
      }
      break;
    }
    case "hypersphere":
      for (let i = 0; i < 5; i += 1) {
        ctx.strokeStyle = i % 2 ? "#989898" : "#c8c8c8";
        ctx.lineWidth = 1.2;
        ctx.beginPath(); ctx.arc(0, 0, radius * (0.18 + i * 0.14), 0, Math.PI * 2); ctx.stroke();
      }
      dot(0, 0, "#686868", 4);
      break;
    case "mandala": {
      for (let ring = 0; ring < 4; ring += 1) {
        const r = radius * (0.22 + ring * 0.16);
        const petals = 8 + ring * 4;
        ctx.strokeStyle = ring % 2 ? "rgba(152,152,152,0.7)" : "rgba(104,104,104,0.65)";
        ctx.lineWidth = 1.1;
        for (let i = 0; i < petals; i += 1) {
          const a = i * Math.PI * 2 / petals + rot * 0.15;
          ctx.beginPath();
          ctx.ellipse(Math.cos(a) * r, Math.sin(a) * r, r * 0.28, r * 0.1, a, 0, Math.PI * 2);
          ctx.stroke();
        }
      }
      break;
    }
    case "labyrinth": {
      ctx.strokeStyle = "#989898"; ctx.lineWidth = 1.5; ctx.beginPath();
      for (let i = 0; i < 900; i += 1) {
        const angle = i * 0.035 + rot * 0.15;
        const r = radius * 0.1 + i * radius * 0.0008;
        const wobble = Math.sin(angle * 3) * radius * 0.05;
        const x = Math.cos(angle) * (r + wobble);
        const y = Math.sin(angle) * (r + wobble);
        if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
      }
      ctx.stroke();
      break;
    }
    default:
      dot(0, 0, "#686868", 6);
  }
  ctx.restore();
}

window.addEventListener("resize", resizeCanvas);
fetch("system.json", { cache: "no-store" })
  .then((response) => {
    if (!response.ok) throw new Error(`system.json ${response.status}`);
    return response.json();
  })
  .then(init)
  .catch((error) => {
    $("#modeInstruction").textContent = "The system manifest could not load. The page is static; check system.json.";
    console.error(error);
  });
