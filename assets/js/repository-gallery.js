(() => {
  "use strict";
  const get = id => document.getElementById("rg-" + id);
  const fields = ["category", "language", "owner", "maturity", "year"];
  const source = "https://raw.githubusercontent.com/aeirya/aeirya/master/catalog.json";
  const controls = [...fields, "search", "sort", "include-forks", "include-archived"];
  const year = r => (r.created || "").slice(0, 4);
  const value = (r, field) => field === "year" ? year(r) : (r[field] || "");
  const date = d => d ? d.slice(0, 10) : "Unknown";
  const el = (tag, text, cls) => {
    const node = document.createElement(tag);
    if (text !== undefined) node.textContent = text;
    if (cls) node.className = cls;
    return node;
  };
  let records = [];
  function safeRecord(r) {
    return r && typeof r.owner === "string" && typeof r.name === "string" &&
      /^[a-zA-Z0-9-]+$/.test(r.owner) && /^[a-zA-Z0-9_.-]+$/.test(r.name) &&
      r.url === "https://github.com/" + r.owner + "/" + r.name;
  }
  function populate() {
    for (const field of fields) {
      const values = [...new Set(records.map(r => value(r, field)).filter(Boolean))].sort();
      if (field === "year") values.reverse();
      for (const v of values) {
        const option = el("option", v);
        option.value = v;
        get(field).append(option);
      }
    }
  }
  function filtered() {
    const terms = get("search").value.toLowerCase().trim().split(/\s+/).filter(Boolean);
    return records.filter(r => {
      if (!get("include-forks").checked && r.fork === true) return false;
      if (!get("include-archived").checked && r.archived === true) return false;
      if (fields.some(f => get(f).value && get(f).value !== value(r, f))) return false;
      const haystack = [r.owner, r.name, r.description, r.category, r.language, r.maturity,
        ...(Array.isArray(r.topics) ? r.topics : [])].join(" ").toLowerCase();
      return terms.every(t => haystack.includes(t));
    }).sort((a, b) => {
      const name = () => (a.owner + "/" + a.name).localeCompare(b.owner + "/" + b.name);
      const sort = get("sort").value;
      if (sort === "name") return name();
      if (sort === "stars") return (b.stars ?? -1) - (a.stars ?? -1) || name();
      const f = sort === "created" ? "created" : "pushed";
      return (b[f] || "").localeCompare(a[f] || "") || name();
    });
  }
  function timeline() {
    const counts = new Map();
    for (const r of records) if (/^\d{4}$/.test(year(r))) counts.set(year(r), (counts.get(year(r)) || 0) + 1);
    const node = get("timeline");
    node.replaceChildren();
    if (!counts.size) {
      node.append(el("p", "Creation dates will appear after the first successful live refresh.", "rg-muted"));
      return;
    }
    const max = Math.max(...counts.values());
    for (const [y, n] of [...counts].sort((a, b) => a[0].localeCompare(b[0]))) {
      const button = el("button");
      button.type = "button";
      button.setAttribute("aria-label", y + ": " + n + " repositories");
      button.setAttribute("aria-pressed", String(get("year").value === y));
      const track = el("span", undefined, "rg-bar-track");
      const bar = el("span", undefined, "rg-bar");
      bar.style.width = (100 * n / max) + "%";
      track.append(bar);
      button.append(el("span", y), track, el("span", n));
      button.addEventListener("click", () => {
        get("year").value = get("year").value === y ? "" : y;
        render();
      });
      node.append(button);
    }
  }
  function card(r) {
    const box = el("article", undefined, "rg-card");
    const title = el("h3");
    const a = el("a", r.name);
    a.href = r.url;
    title.append(a);
    const domain = el("div", undefined, "rg-domain-row");
    domain.append(el("span", r.category || "Other", "rg-tag rg-tag--domain"),
      el("span", r.owner, "rg-muted"));
    box.append(title, domain);
    box.append(el("p", r.description || "No description available."));
    const tags = el("div", undefined, "rg-tags");
    if (r.language) tags.append(el("span", r.language, "rg-tag rg-tag--language"));
    if (r.maturity) tags.append(el("span", r.maturity,
      "rg-tag " + (r.maturity === "Unspecified" ? "rg-tag--unknown" : "rg-tag--maturity")));
    for (const topic of (Array.isArray(r.topics) ? r.topics : [])) {
      tags.append(el("span", topic, "rg-tag rg-tag--topic"));
    }
    box.append(tags);
    const stars = r.stars == null ? "" : " · ★ " + r.stars;
    box.append(el("div", "Created: " + date(r.created) + " · Last push: " + date(r.pushed) + stars, "rg-meta"));
    return box;
  }
  function render() {
    const list = filtered();
    get("count").textContent = list.length + " of " + records.length + " repositories";
    const results = get("results");
    results.replaceChildren();
    if (!list.length) results.append(el("p", "No repositories match these filters."));
    else {
      const fragment = document.createDocumentFragment();
      for (const r of list) fragment.append(card(r));
      results.append(fragment);
    }
    timeline();
  }
  for (const id of controls) get(id).addEventListener(id === "search" ? "input" : "change", render);
  get("reset").addEventListener("click", () => {
    for (const f of [...fields, "search"]) get(f).value = "";
    get("sort").value = "recent";
    get("include-forks").checked = get("include-archived").checked = true;
    render();
  });
  async function load() {
    try {
      const response = await fetch(source, {cache: "no-cache", credentials: "omit"});
      if (!response.ok) throw new Error("Catalog HTTP " + response.status);
      const data = await response.json();
      if (data.schema !== 1 || !Array.isArray(data.repositories)) throw new Error("Unknown catalog schema");
      records = data.repositories.filter(safeRecord);
      const owners = new Set(records.map(r => r.owner));
      get("summary").textContent = records.length + " public repositories · " + owners.size + " owners";
      get("notice").textContent = data.preview
        ? "Initial public inventory; metadata and fork status will be populated on the first successful refresh."
        : "Maturity is based on explicit repository topics or archive/fork flags; unspecified is not a quality judgment.";
      populate();
      render();
    } catch (error) {
      get("summary").textContent = "Catalog temporarily unavailable.";
      get("notice").textContent = "The Markdown catalog linked above is an alternative. Try refreshing this page later.";
      console.warn("Repository gallery:", error);
    }
  }
  load();
})();
