(() => {
  const $ = (id) => document.getElementById(id);
  const trendsEl = $("trends");
  const providersEl = $("providers");
  const ideasEl = $("ideas");
  const trendsMeta = $("trends-meta");
  const ideasMeta = $("ideas-meta");
  const btn = $("scan-btn");

  function fmt(n) {
    if (n == null || Number.isNaN(n)) return "—";
    if (n >= 1_000_000) return (n / 1_000_000).toFixed(1).replace(/\\.0$/, "") + "M";
    if (n >= 1_000) return (n / 1_000).toFixed(1).replace(/\\.0$/, "") + "K";
    return String(Math.round(n));
  }

  function platforms() {
    return [...document.querySelectorAll('input[name="plat"]:checked')].map((el) => el.value);
  }

  function renderProviders(list) {
    if (!list || !list.length) {
      providersEl.innerHTML = '<div class="empty">No provider status yet.</div>';
      return;
    }
    providersEl.innerHTML = list.map((p) => {
      const state = p.ok ? "ok" : "fail";
      return '<div class="prov">' +
        '<div class="prov-name">' + escapeHtml(p.platform_label) + '</div>' +
        '<div class="prov-state ' + state + '">' + (p.ok ? "ok" : "fail") +
        " · " + escapeHtml(p.freshness || "") +
        " · " + (p.count || 0) + " rows</div>" +
        (p.note ? '<div class="prov-note">' + escapeHtml(p.note) + "</div>" : "") +
        "</div>";
    }).join("");
  }

  function renderTrends(items, generatedAt) {
    if (!items || !items.length) {
      trendsEl.innerHTML = '<div class="empty"><strong>No trends matched.</strong> Try another niche, region, or enable more platforms.</div>';
      trendsMeta.textContent = "0 rows";
      return;
    }
    trendsMeta.textContent = items.length + " rows · " + (generatedAt ? new Date(generatedAt).toLocaleString() : "just now");
    trendsEl.innerHTML = items.map((it) => {
      const mom = it.momentum || "established";
      const peakH = Math.max(18, Math.min(56, Math.round((it.score || 0) * 0.56)));
      return '<article class="row">' +
        '<div class="peak ' + mom + '" style="height:' + peakH + 'px" title="score ' + Math.round(it.score || 0) + '"></div>' +
        '<div class="rank">' + (it.rank || "") + "</div>" +
        '<div class="row-body">' +
          '<h3 class="row-title"><a href="' + escapeAttr(it.url) + '" target="_blank" rel="noopener">' + escapeHtml(it.title || "(untitled)") + "</a></h3>" +
          '<div class="row-meta">' +
            '<span class="chip">' + escapeHtml(it.platform_label) + "</span>" +
            '<span class="chip ' + mom + '">' + mom + "</span>" +
            (it.author ? "<span>" + escapeHtml(it.author) + "</span>" : "") +
            "<span>" + fmt(it.views) + " views</span>" +
            "<span>" + fmt(it.velocity) + " v/h</span>" +
            (it.hashtags && it.hashtags.length ? "<span>#" + escapeHtml(it.hashtags.slice(0, 3).join(" #")) + "</span>" : "") +
          "</div>" +
        "</div>" +
        '<div class="score-block"><div class="score-num">' + Math.round(it.score || 0) + '</div><div class="score-label">score</div></div>' +
      "</article>";
    }).join("");
  }

  function renderIdeas(ideas) {
    if (!ideas || !ideas.length) {
      ideasEl.innerHTML = '<div class="empty">Ideas appear after a scan.</div>';
      ideasMeta.textContent = "";
      return;
    }
    ideasMeta.textContent = ideas.length + " suggestions";
    ideasEl.innerHTML = ideas.map((idea) => {
      const titles = (idea.title_angles || []).map((t) => "<li>" + escapeHtml(t) + "</li>").join("");
      const hooks = (idea.hook_ideas || []).map((t) => "<li>" + escapeHtml(t) + "</li>").join("");
      const tags = (idea.hashtags || []).map((t) => "#" + t).join(" ");
      return '<article class="idea">' +
        '<div class="idea-head">' +
          '<div class="idea-cluster">' + escapeHtml(idea.cluster) + "</div>" +
          '<span class="chip">' + escapeHtml(idea.platform_label) + "</span>" +
          '<span class="chip">' + escapeHtml(idea.format) + "</span>" +
        "</div>" +
        '<div class="idea-why">' + escapeHtml(idea.why || "") + "</div>" +
        "<h3>Title angles</h3><ul>" + titles + "</ul>" +
        "<h3>Hooks</h3><ul>" + hooks + "</ul>" +
        (tags ? "<h3>Hashtags</h3><p>" + escapeHtml(tags) + "</p>" : "") +
        (idea.sounds && idea.sounds.length ? "<h3>Sounds</h3><p>" + escapeHtml(idea.sounds.join(" · ")) + "</p>" : "") +
      "</article>";
    }).join("");
  }

  function escapeHtml(s) {
    return String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  }
  function escapeAttr(s) {
    return escapeHtml(s).replace(/\\n/g, "");
  }

  async function scan(ev) {
    if (ev) ev.preventDefault();
    const q = $("q").value.trim();
    const region = $("region").value;
    const lang = $("lang").value;
    const plats = platforms();
    if (!plats.length) {
      trendsEl.innerHTML = '<div class="empty">Pick at least one platform.</div>';
      return;
    }
    btn.disabled = true;
    btn.textContent = "Scanning…";
    trendsEl.innerHTML = '<div class="empty">Fetching and scoring…</div>';
    ideasEl.innerHTML = "";
    try {
      const params = new URLSearchParams({
        q, region, platforms: plats.join(","), limit: "40", lang, max_ideas: "6",
      });
      const [trendsRes, ideasRes] = await Promise.all([
        fetch("/api/trends?" + params.toString()),
        fetch("/api/ideas?" + params.toString()),
      ]);
      const trends = await trendsRes.json();
      const ideas = await ideasRes.json();
      renderProviders(trends.providers || ideas.providers || []);
      renderTrends(trends.items || [], trends.generated_at);
      renderIdeas(ideas.ideas || []);
    } catch (err) {
      trendsEl.innerHTML = '<div class="empty"><strong>Scan failed.</strong> ' + escapeHtml(err.message || String(err)) + "</div>";
    } finally {
      btn.disabled = false;
      btn.textContent = "Scan trends";
    }
  }

  $("scan-form").addEventListener("submit", scan);
  // Auto-scan on first paint so the dashboard never opens empty.
  scan();
})();
