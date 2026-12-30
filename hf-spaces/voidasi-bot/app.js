(function () {
  "use strict";

  function text(value, fallback) {
    return typeof value === "string" && value.trim() ? value.trim() : (fallback || "");
  }

  function size(bytes) {
    var value = Number(bytes);
    if (!isFinite(value) || value < 0) return "";
    if (value < 1024) return value + " B";
    if (value < 1024 * 1024) return (value / 1024).toFixed(1) + " KB";
    if (value < 1024 * 1024 * 1024) return (value / (1024 * 1024)).toFixed(1) + " MB";
    return (value / (1024 * 1024 * 1024)).toFixed(2) + " GB";
  }

  function link(asset) {
    var item = document.createElement("li");
    var anchor = document.createElement("a");
    anchor.href = text(asset.url);
    anchor.textContent = text(asset.name, "asset");
    anchor.rel = "noopener";
    var meta = document.createElement("small");
    meta.textContent = size(asset.size);
    item.appendChild(anchor);
    item.appendChild(meta);
    return item;
  }

  function matching(assets, pattern) {
    if (!Array.isArray(assets)) return [];
    return assets.filter(function (asset) { return pattern.test(text(asset.name)); });
  }

  function group(title, assets) {
    if (!Array.isArray(assets) || !assets.length) return null;
    var box = document.createElement("article");
    box.className = "release-group";
    var heading = document.createElement("h3");
    heading.textContent = title;
    var count = document.createElement("span");
    count.textContent = assets.length + " files";
    heading.appendChild(count);
    var list = document.createElement("ul");
    list.className = "release-list";
    assets.forEach(function (asset) { list.appendChild(link(asset)); });
    box.appendChild(heading);
    box.appendChild(list);
    return box;
  }

  function render(data) {
    var latest = data && Array.isArray(data.releases) ? data.releases[0] : null;
    if (!latest) throw new Error("no releases");
    var stamp = document.getElementById("releaseStamp");
    if (stamp) stamp.textContent = text(latest.tag, "RELEASE");
    var meta = document.getElementById("releaseMeta");
    if (meta) {
      meta.textContent = text(latest.name, latest.tag) + " · published " +
        text(latest.published_at, "unknown") + " · " + text(latest.url, "");
    }
    var grid = document.getElementById("releaseGrid");
    if (!grid) return;
    grid.replaceChildren();
    var all = Array.isArray(latest.assets) ? latest.assets : [];
    var seen = new Set();
    function take(assets) {
      return (assets || []).filter(function (asset) {
        var name = text(asset.name);
        if (!name || seen.has(name)) return false;
        seen.add(name);
        return true;
      });
    }
    function pick(pattern, keepChecksums) {
      return all.filter(function (asset) {
        var name = text(asset.name);
        if (!keepChecksums && /\.sha256$/.test(name)) return false;
        return pattern.test(name);
      });
    }
    var sections = [
      ["Android and iOS apps", pick(/\.(apk|ipa)$/)],
      ["Desktop clients", pick(/-Desktop-/)],
      ["Terminal and Python packages", pick(/VOIDASI-TERMINAL-.*\.(zip|tar\.gz)$|^voidai-[0-9].*\.(whl|tar\.gz)$/)],
      ["Models and weights", pick(/\.(pt|safetensors)$|^voidasi-gpt-0\.6b-(README\.md|MODEL_STATUS\.json|TRAINING\.md|LICENSE)$/)],
      ["Source snapshot", pick(/-source\.zip$/)],
      ["Checksums, licences and metadata", pick(/\.(sha256|pem|sig|json|md|txt)$|^LICENSE$|^LICENSE-/, true)],
      ["Everything else", all]
    ];
    sections.forEach(function (section) {
      var node = group(section[0], take(section[1]));
      if (node) grid.appendChild(node);
    });
  }

  fetch("releases.json", { cache: "no-store" })
    .then(function (response) {
      if (!response.ok) throw new Error("release index " + response.status);
      return response.json();
    })
    .then(function (data) {
      render(data);
      return fetch("releases-history.json", { cache: "no-store" })
        .then(function (response) { return response.ok ? response.json() : null; })
        .then(function (history) {
          if (!history || !history.count) return;
          var meta = document.getElementById("releaseMeta");
          if (meta) meta.textContent += " · " + history.count + " releases indexed";
        });
    })
    .catch(function (error) {
      var meta = document.getElementById("releaseMeta");
      if (meta) meta.textContent = "Release index unavailable: " + error.message;
    });
})();
