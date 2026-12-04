(() => {
  const DATA = window.ANTHOLOGY_DATA;
  if (!DATA) {
    document.getElementById("resultsCount").textContent =
      "Error: Anthology data not loaded. Run scripts/build_site.py first.";
    return;
  }

  const poems = DATA.poems;
  const authors = DATA.authors;
  const eras = DATA.meta.eras;

  const state = {
    view: "explore",
    search: "",
    era: "",
    lang: "",
    gender: "",
    origin: "",
    type: "",
    theme: "",
    author: "",
    sort: "chronological",
    page: 1,
    perPage: 24,
    filtered: poems.slice(),
    modalIndex: -1,
    version: localStorage.getItem("anthologyVersion") || "modern",
  };

  // Elements
  const searchInput = document.getElementById("searchInput");
  const eraFilter = document.getElementById("eraFilter");
  const langFilter = document.getElementById("langFilter");
  const genderFilter = document.getElementById("genderFilter");
  const originFilter = document.getElementById("originFilter");
  const typeFilter = document.getElementById("typeFilter");
  const themeFilter = document.getElementById("themeFilter");
  const authorFilter = document.getElementById("authorFilter");
  const sortSelect = document.getElementById("sortSelect");
  const resultsCount = document.getElementById("resultsCount");
  const poemGrid = document.getElementById("poemGrid");
  const pagination = document.getElementById("pagination");

  const poetSearchInput = document.getElementById("poetSearchInput");
  const poetCount = document.getElementById("poetCount");
  const poetGrid = document.getElementById("poetGrid");
  const statsContainer = document.getElementById("statsContainer");

  const modal = document.getElementById("readerModal");
  const modalBackdrop = document.getElementById("modalBackdrop");
  const closeModalBtn = document.getElementById("closeModalBtn");
  const prevPoemBtn = document.getElementById("prevPoemBtn");
  const nextPoemBtn = document.getElementById("nextPoemBtn");

  function countBy(arr, keyFn) {
    const map = new Map();
    for (const item of arr) {
      const k = keyFn(item);
      map.set(k, (map.get(k) || 0) + 1);
    }
    return map;
  }

  function populateFilters() {
    const eraCounts = countBy(poems, (p) => p.era_dir);
    eraFilter.innerHTML = `<option value="">All Eras (${poems.length})</option>`;
    for (const e of eras) {
      const opt = document.createElement("option");
      opt.value = e.id;
      opt.textContent = `${e.title} (${eraCounts.get(e.id) || 0})`;
      eraFilter.appendChild(opt);
    }

    const fillSelect = (sel, label, countsMap, sortAlpha = false) => {
      sel.innerHTML = `<option value="">${label}</option>`;
      const entries = [...countsMap.entries()];
      if (sortAlpha) entries.sort((a, b) => a[0].localeCompare(b[0]));
      else entries.sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]));
      for (const [k, cnt] of entries) {
        const opt = document.createElement("option");
        opt.value = k;
        opt.textContent = `${k} (${cnt})`;
        sel.appendChild(opt);
      }
    };

    fillSelect(langFilter, "All Languages", countBy(poems, (p) => p.original_language));
    fillSelect(genderFilter, "All Genders", countBy(poems, (p) => p.gender));
    fillSelect(originFilter, "All Origins", countBy(poems, (p) => p.origin));
    fillSelect(authorFilter, "All Poets", countBy(poems, (p) => p.author), true);

    for (const t of DATA.meta.themes || []) {
      const n = poems.filter((p) => (p.themes || []).includes(t.id)).length;
      if (!n) continue;
      const opt = document.createElement("option");
      opt.value = t.id;
      opt.textContent = `${t.label} (${n})`;
      themeFilter.appendChild(opt);
    }
    themeFilter.closest(".filter-group").hidden = themeFilter.options.length < 2;
  }

  function applyFilters() {
    const q = state.search.trim().toLowerCase();
    let list = poems.filter((p) => {
      if (state.era && p.era_dir !== state.era) return false;
      if (state.lang && p.original_language !== state.lang) return false;
      if (state.gender && p.gender !== state.gender) return false;
      if (state.origin && p.origin !== state.origin) return false;
      if (state.author && p.author !== state.author) return false;
      if (state.theme && !(p.themes || []).includes(state.theme)) return false;
      if (state.type === "public_domain" && p.copyright_status !== "public_domain") return false;
      if (state.type === "fair_use_excerpt" && !p.is_excerpt) return false;
      if (state.type === "collection" && !p.is_collection) return false;
      if (state.type === "translated" && p.original_language === "English") return false;
      if (q) {
        const hay = `${p.title} ${p.author} ${p.origin} ${p.tradition} ${p.translator} ${p.verse}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });

    if (state.sort === "chronological") {
      list.sort((a, b) => a.id - b.id);
    } else if (state.sort === "author") {
      list.sort((a, b) => a.author.localeCompare(b.author) || a.title.localeCompare(b.title));
    } else if (state.sort === "title") {
      list.sort((a, b) => a.title.localeCompare(b.title));
    } else if (state.sort === "shortest") {
      list.sort((a, b) => a.verse_lines - b.verse_lines || a.id - b.id);
    } else if (state.sort === "longest") {
      list.sort((a, b) => b.verse_lines - a.verse_lines || a.id - b.id);
    }

    state.filtered = list;
    state.page = 1;
    renderExplore();
  }

  function renderExplore() {
    const total = state.filtered.length;
    const totalPages = Math.max(1, Math.ceil(total / state.perPage));
    if (state.page > totalPages) state.page = totalPages;

    const start = (state.page - 1) * state.perPage;
    const slice = state.filtered.slice(start, start + state.perPage);

    resultsCount.textContent = `Showing ${total === 0 ? 0 : start + 1}–${Math.min(start + state.perPage, total)} of ${total} poems`;

    poemGrid.innerHTML = "";
    if (!slice.length) {
      poemGrid.innerHTML = `<p style="color:var(--muted)">No poems match the current filters.</p>`;
    } else {
      for (let i = 0; i < slice.length; i++) {
        const p = slice[i];
        const card = document.createElement("article");
        card.className = "poem-card";
        card.tabIndex = 0;
        const snippetLines = p.verse.split("\n").filter((l) => l.trim()).slice(0, 4).join("\n");
        const tag = p.is_excerpt
          ? `<span class="badge badge-accent">Excerpt</span>`
          : p.is_collection
            ? `<span class="badge badge-accent">Set</span>`
            : `<span class="badge">${p.verse_lines} lines</span>`;
        const modernBadge = p.modern ? `<span class="badge badge-accent">Modern</span>` : "";

        card.innerHTML = `
          <div>
            <div class="card-top">
              <span class="badge">#${String(p.id).padStart(4, "0")}</span>
              ${tag}
              ${modernBadge}
            </div>
            <h3>${escapeHtml(p.title)}</h3>
            <div class="card-author">${escapeHtml(p.author)} · ${escapeHtml(p.date)}</div>
            <p class="card-snippet">${escapeHtml(snippetLines)}</p>
          </div>
          <div class="card-footer">
            <span>${escapeHtml(p.origin)}</span>
            <span>${escapeHtml(p.original_language)}</span>
          </div>
        `;
        const globalIdx = start + i;
        card.addEventListener("click", () => openModal(globalIdx));
        card.addEventListener("keydown", (ev) => {
          if (ev.key === "Enter" || ev.key === " ") {
            ev.preventDefault();
            openModal(globalIdx);
          }
        });
        poemGrid.appendChild(card);
      }
    }

    renderPagination(totalPages);
  }

  function renderPagination(totalPages) {
    pagination.innerHTML = "";
    if (totalPages <= 1) return;

    const makeBtn = (label, pageNum, disabled = false, active = false) => {
      const btn = document.createElement("button");
      btn.className = active ? "btn btn-primary btn-sm" : "btn btn-ghost btn-sm";
      btn.textContent = label;
      btn.disabled = disabled;
      btn.addEventListener("click", () => {
        state.page = pageNum;
        renderExplore();
        window.scrollTo({ top: 0, behavior: "smooth" });
      });
      return btn;
    };

    pagination.appendChild(makeBtn("← Prev", state.page - 1, state.page === 1));
    const windowStart = Math.max(1, state.page - 2);
    const windowEnd = Math.min(totalPages, state.page + 2);
    if (windowStart > 1) pagination.appendChild(makeBtn("1", 1));
    if (windowStart > 2) {
      const sp = document.createElement("span");
      sp.textContent = "…";
      pagination.appendChild(sp);
    }
    for (let pg = windowStart; pg <= windowEnd; pg++) {
      pagination.appendChild(makeBtn(String(pg), pg, false, pg === state.page));
    }
    if (windowEnd < totalPages - 1) {
      const sp = document.createElement("span");
      sp.textContent = "…";
      pagination.appendChild(sp);
    }
    if (windowEnd < totalPages) pagination.appendChild(makeBtn(String(totalPages), totalPages));
    pagination.appendChild(makeBtn("Next →", state.page + 1, state.page === totalPages));
  }

  function openModal(filteredIdx) {
    if (filteredIdx < 0 || filteredIdx >= state.filtered.length) return;
    state.modalIndex = filteredIdx;
    const p = state.filtered[filteredIdx];
    const authorInfo = authors[p.author] || {};

    const m = p.modern;
    let version = m ? state.version : "classic";
    if (p.modern_only && version === "classic") version = "modern";
    const tabs = document.getElementById("modalVersions");
    tabs.classList.toggle("hidden", !m);
    tabs.querySelectorAll(".version-tab").forEach((b) => {
      b.classList.toggle("active", b.dataset.version === version);
      b.hidden = b.dataset.version === "classic" && !!p.modern_only;
    });

    const shownLines = version === "modern" ? m.verse_lines : p.verse_lines;
    document.getElementById("modalNum").textContent =
      `#${String(p.id).padStart(4, "0")} · ${shownLines} verse lines`;
    document.getElementById("modalTitle").textContent =
      version === "modern" ? m.title : version === "original" && m.original_title ? m.original_title : p.title;

    const metaParts = [
      `<strong>${escapeHtml(p.author)}</strong> (${escapeHtml(p.author_dates)})`,
      escapeHtml(p.origin),
      escapeHtml(p.date),
      escapeHtml(p.era_title),
    ];
    if (version === "modern") {
      metaParts.push(`Translated from ${escapeHtml(p.original_language)} by ${escapeHtml(m.translator)}`);
    } else if (version === "original") {
      metaParts.push(`Original ${escapeHtml(p.original_language)} text`);
    } else if (p.original_language !== "English" && p.translator) {
      metaParts.push(`Translated from ${escapeHtml(p.original_language)} by ${escapeHtml(p.translator)}`);
    }
    document.getElementById("modalMeta").innerHTML = metaParts.join(" · ");
    document.getElementById("modalVerse").textContent =
      version === "modern" ? m.verse : version === "original" ? m.original : p.verse;

    const edBox = document.getElementById("modalEditorial");
    const note =
      version === "modern"
        ? `Translator's Note: ${m.note}`
        : version === "classic" && p.editorial_note
          ? `Editorial Note: ${p.editorial_note}`
          : "";
    edBox.textContent = note;
    edBox.classList.toggle("hidden", !note);

    document.getElementById("modalBio").innerHTML =
      `<strong>About ${escapeHtml(p.author)}:</strong> ${escapeHtml(authorInfo.bio || "")}`;
    document.getElementById("modalSource").textContent =
      version === "classic"
        ? `Source: ${p.source} · File: ${p.file}`
        : `Original text: ${m.original_source} · File: ${p.file.replace(/\.md$/, ".modern.md")}`;

    prevPoemBtn.disabled = filteredIdx === 0;
    nextPoemBtn.disabled = filteredIdx === state.filtered.length - 1;

    modal.classList.remove("hidden");
    history.replaceState(null, "", `#poem=${p.slug}`);
  }

  document.getElementById("modalVersions").addEventListener("click", (e) => {
    const btn = e.target.closest(".version-tab");
    if (!btn) return;
    state.version = btn.dataset.version;
    localStorage.setItem("anthologyVersion", state.version);
    openModal(state.modalIndex);
  });

  function closeModal() {
    modal.classList.add("hidden");
    if (location.hash.startsWith("#poem=")) {
      history.replaceState(null, "", location.pathname + location.search);
    }
  }

  function renderPoets() {
    const q = poetSearchInput.value.trim().toLowerCase();
    const authorCounts = countBy(poems, (p) => p.author);
    const list = Object.entries(authors)
      .filter(([name, info]) => {
        if (!authorCounts.get(name)) return false;
        if (!q) return true;
        return `${name} ${info.origin} ${info.tradition} ${info.bio}`.toLowerCase().includes(q);
      })
      .sort((a, b) => a[0].localeCompare(b[0]));

    poetCount.textContent = `${list.length} poets`;
    poetGrid.innerHTML = "";
    for (const [name, info] of list) {
      const cnt = authorCounts.get(name) || 0;
      const card = document.createElement("article");
      card.className = "poet-card";
      card.innerHTML = `
        <h3>${escapeHtml(name)}</h3>
        <div class="poet-meta">${escapeHtml(info.dates)} · ${escapeHtml(info.origin)} · ${cnt} poem${cnt === 1 ? "" : "s"}</div>
        <p class="poet-bio">${escapeHtml(info.bio)}</p>
      `;
      card.addEventListener("click", () => {
        state.author = name;
        authorFilter.value = name;
        switchView("explore");
        applyFilters();
      });
      poetGrid.appendChild(card);
    }
  }

  function renderStats() {
    const post1900 = poems.filter(
      (p) => p.era_dir === "06_early_twentieth_century" || p.era_dir === "07_mid_to_contemporary"
    ).length;
    const langs = countBy(poems, (p) => p.original_language);
    const origins = countBy(poems, (p) => p.origin);
    const genders = countBy(poems, (p) => p.gender);
    const eraCounts = countBy(poems, (p) => p.era_dir);

    const makeBars = (entries, maxVal) =>
      entries
        .map(
          ([label, val]) => `
        <div class="bar-row">
          <div class="bar-label"><span>${escapeHtml(label)}</span><strong>${val}</strong></div>
          <div class="bar-track"><div class="bar-fill" style="width:${(val / maxVal) * 100}%"></div></div>
        </div>`
        )
        .join("");

    const eraEntries = eras.map((e) => [e.title, eraCounts.get(e.id) || 0]);
    const maxEra = Math.max(...eraEntries.map((x) => x[1]), 1);
    const topLangs = [...langs.entries()].sort((a, b) => b[1] - a[1]).slice(0, 12);
    const topOrigins = [...origins.entries()].sort((a, b) => b[1] - a[1]).slice(0, 12);
    const genderEntries = [...genders.entries()].sort((a, b) => b[1] - a[1]);

    statsContainer.innerHTML = `
      <div class="kpi-row">
        <div class="kpi-card"><div class="kpi-value">${poems.length}</div><div class="kpi-label">Total Lyric Poems</div></div>
        <div class="kpi-card"><div class="kpi-value">${Object.keys(authors).length}</div><div class="kpi-label">Unique Poets</div></div>
        <div class="kpi-card"><div class="kpi-value">${post1900} (${((post1900 / poems.length) * 100).toFixed(1)}%)</div><div class="kpi-label">Post-1900 Poems</div></div>
        <div class="kpi-card"><div class="kpi-value">${langs.size}</div><div class="kpi-label">Original Languages</div></div>
        <div class="kpi-card"><div class="kpi-value">${origins.size}</div><div class="kpi-label">Cultures &amp; Regions</div></div>
      </div>
      <div class="stat-panel"><h2>Poems by Historical Era</h2>${makeBars(eraEntries, maxEra)}</div>
      <div class="stat-panel"><h2>Gender Representation</h2>${makeBars(genderEntries, poems.length)}</div>
      <div class="stat-panel"><h2>Top 12 Original Languages</h2>${makeBars(topLangs, topLangs[0][1])}</div>
      <div class="stat-panel"><h2>Top 12 Origins / Cultures</h2>${makeBars(topOrigins, topOrigins[0][1])}</div>
    `;
  }

  function switchView(viewName) {
    state.view = viewName;
    document.querySelectorAll(".tab-btn").forEach((b) => {
      b.classList.toggle("active", b.dataset.view === viewName);
    });
    document.querySelectorAll(".view").forEach((v) => {
      v.classList.toggle("active", v.id === `view-${viewName}`);
    });
    if (viewName === "poets") renderPoets();
    if (viewName === "stats") renderStats();
  }

  function escapeHtml(str) {
    return String(str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  // Event bindings
  document.querySelectorAll(".tab-btn").forEach((btn) => {
    btn.addEventListener("click", () => switchView(btn.dataset.view));
  });

  searchInput.addEventListener("input", (e) => {
    state.search = e.target.value;
    applyFilters();
  });
  eraFilter.addEventListener("change", (e) => {
    state.era = e.target.value;
    applyFilters();
  });
  langFilter.addEventListener("change", (e) => {
    state.lang = e.target.value;
    applyFilters();
  });
  genderFilter.addEventListener("change", (e) => {
    state.gender = e.target.value;
    applyFilters();
  });
  originFilter.addEventListener("change", (e) => {
    state.origin = e.target.value;
    applyFilters();
  });
  typeFilter.addEventListener("change", (e) => {
    state.type = e.target.value;
    applyFilters();
  });
  themeFilter.addEventListener("change", (e) => {
    state.theme = e.target.value;
    applyFilters();
  });
  authorFilter.addEventListener("change", (e) => {
    state.author = e.target.value;
    applyFilters();
  });
  sortSelect.addEventListener("change", (e) => {
    state.sort = e.target.value;
    applyFilters();
  });

  document.getElementById("clearFiltersBtn").addEventListener("click", () => {
    state.search = state.era = state.lang = state.gender = state.origin = state.type = state.theme = state.author = "";
    searchInput.value = eraFilter.value = langFilter.value = genderFilter.value = originFilter.value = typeFilter.value = themeFilter.value = authorFilter.value = "";
    state.sort = "chronological";
    sortSelect.value = "chronological";
    applyFilters();
  });

  document.getElementById("randomBtn").addEventListener("click", () => {
    switchView("explore");
    if (!state.filtered.length) return;
    const idx = Math.floor(Math.random() * state.filtered.length);
    openModal(idx);
  });

  const themeToggle = document.getElementById("themeToggle");
  themeToggle.addEventListener("click", () => {
    document.body.classList.toggle("dark");
    themeToggle.textContent = document.body.classList.contains("dark") ? "Light Mode" : "Dark Mode";
  });

  poetSearchInput.addEventListener("input", renderPoets);
  closeModalBtn.addEventListener("click", closeModal);
  modalBackdrop.addEventListener("click", closeModal);
  prevPoemBtn.addEventListener("click", () => openModal(state.modalIndex - 1));
  nextPoemBtn.addEventListener("click", () => openModal(state.modalIndex + 1));

  const playThisPoemBtn = document.getElementById("playThisPoemBtn");
  if (playThisPoemBtn) {
    playThisPoemBtn.addEventListener("click", () => {
      const p = state.filtered[state.modalIndex];
      closeModal();
      switchView("play");
      if (p && window.AnthologyGames) window.AnthologyGames.loadPoem(p.id);
    });
  }

  window.AnthologyUI = {
    switchView,
    escapeHtml,
    openPoemById(poemId) {
      switchView("explore");
      const idx = state.filtered.findIndex((p) => p.id === poemId);
      if (idx !== -1) {
        openModal(idx);
      } else {
        document.getElementById("clearFiltersBtn").click();
        const resetIdx = state.filtered.findIndex((p) => p.id === poemId);
        if (resetIdx !== -1) openModal(resetIdx);
      }
    },
  };

  document.addEventListener("keydown", (e) => {
    if (modal.classList.contains("hidden")) return;
    if (e.key === "Escape") closeModal();
    if (e.key === "ArrowLeft" && state.modalIndex > 0) openModal(state.modalIndex - 1);
    if (e.key === "ArrowRight" && state.modalIndex < state.filtered.length - 1) openModal(state.modalIndex + 1);
  });

  // Init
  populateFilters();
  applyFilters();

  if (location.hash.startsWith("#poem=")) {
    const slug = location.hash.slice(6);
    const idx = state.filtered.findIndex((p) => p.slug === slug);
    if (idx !== -1) openModal(idx);
  }
})();
