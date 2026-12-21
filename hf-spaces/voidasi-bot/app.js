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
    [
      group("VOIDAI BOT", latest.bot_assets),
      group("Models and tools", latest.gpt_assets),
      group("Release assets", latest.assets)
    ].forEach(function (node) { if (node) grid.appendChild(node); });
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
