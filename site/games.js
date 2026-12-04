(() => {
  const DATA = window.ANTHOLOGY_DATA;
  if (!DATA) return;

  const poems = DATA.poems;
  const escapeHtml = (window.AnthologyUI && window.AnthologyUI.escapeHtml) || ((s) => String(s));

  const STORAGE_KEY = "anthology_remixes_v1";
  const STOPWORDS = new Set([
    "a", "an", "and", "are", "as", "at", "be", "but", "by", "for", "from", "had",
    "has", "have", "he", "her", "his", "i", "if", "in", "into", "is", "it", "its",
    "me", "my", "no", "nor", "not", "of", "on", "or", "our", "she", "so", "that",
    "the", "thee", "their", "them", "then", "there", "they", "thine", "this", "thou",
    "thy", "to", "us", "was", "we", "were", "what", "when", "where", "which", "who",
    "will", "with", "would", "ye", "you", "your"
  ]);

  const VERSION_KEY = "anthologyGameVersion";

  // The games play either the older ("classic") text or, where one exists,
  // the modern translation. A poem with only a modern text always uses it.
  function hasVersionChoice(poem) {
    return !!poem.modern && !poem.modern_only;
  }

  function versionView(poem, version) {
    if (!poem.modern || (version !== "modern" && !poem.modern_only)) return poem;
    const m = poem.modern;
    return Object.assign({}, poem, {
      title: m.title || poem.title,
      verse: m.verse,
      verse_lines: m.verse_lines || m.verse.split("\n").filter((l) => l.trim()).length,
      playingModern: true,
    });
  }

  const gameState = {
    version: localStorage.getItem(VERSION_KEY) === "classic" ? "classic" : "modern",
    source: null, // the anthology entry; `poem` is the version of it being played
    poem: poems.find((p) => p.verse_lines <= 12) || poems[0],
    mode: "cloze",
    clozeRate: 0.3,
    clozeSeed: 1,
    clozeShowHints: false,
    clozeRevealOriginal: false,
    clozeEntries: {}, // tokenKey -> user typed string
    clozeTokens: [],  // parsed line tokens for current poem
    scrambleLines: [],
    scrambleCompare: false,
    scrambleShowHints: false,
    ghostLevel: "50", // "50", "75", "first", "blank"
    ghostMsg: "",
    reciteText: "",
    reciteResult: null,
    recitePeeked: false,
    reciteShowText: false,
    reciteMsg: "",
    close: { phase: "read" },
    afterRead: "cloze", // practice mode to offer once the poem has been read
    ghostEntries: {}, // lineIdx -> typed line
    ghostReveal: {},  // lineIdx -> bool
    ghostCompare: false,
  };

  const playSearchInput = document.getElementById("playSearchInput");
  const playPoemSelect = document.getElementById("playPoemSelect");
  const playRandomBtn = document.getElementById("playRandomBtn");
  const playShortBtn = document.getElementById("playShortBtn");
  const gameStage = document.getElementById("gameStage");
  const remixCountBadge = document.getElementById("remixCountBadge");

  function getRemixes() {
    try {
      return JSON.parse(localStorage.getItem(STORAGE_KEY) || "[]");
    } catch {
      return [];
    }
  }

  function saveRemix(entry) {
    const list = getRemixes();
    list.unshift({
      id: Date.now(),
      createdAt: new Date().toLocaleDateString(),
      ...entry,
    });
    localStorage.setItem(STORAGE_KEY, JSON.stringify(list));
    updateRemixBadge();
  }

  function deleteRemix(id) {
    const list = getRemixes().filter((r) => r.id !== id);
    localStorage.setItem(STORAGE_KEY, JSON.stringify(list));
    updateRemixBadge();
    renderGame();
  }

  function updateRemixBadge() {
    if (remixCountBadge) remixCountBadge.textContent = String(getRemixes().length);
  }

  function populatePlaySelect(query = "") {
    const q = query.trim().toLowerCase();
    const list = poems.filter((p) => {
      if (!q) return true;
      return `${p.title} ${p.author} ${p.origin}`.toLowerCase().includes(q);
    });
    playPoemSelect.innerHTML = "";
    for (const p of list.slice(0, 300)) {
      const opt = document.createElement("option");
      opt.value = String(p.id);
      opt.textContent = `${p.title} — ${p.author} (${p.verse_lines}L)`;
      if (gameState.poem && p.id === gameState.poem.id) opt.selected = true;
      playPoemSelect.appendChild(opt);
    }
    if (!list.length) {
      const opt = document.createElement("option");
      opt.textContent = "No matching poems";
      playPoemSelect.appendChild(opt);
    }
  }

  function seededRandom(seed) {
    let x = Math.sin(seed) * 10000;
    return () => {
      x = Math.sin(x + 1.2345) * 10000;
      return x - Math.floor(x);
    };
  }

  function normWord(w) {
    return w.toLowerCase().replace(/^[^a-z0-9]+|[^a-z0-9]+$/g, "");
  }

  function splitPoemUnits(verse) {
    const rawLines = verse.split("\n").map((l) => l.trim()).filter(Boolean);
    const hasProseBlock = rawLines.some((l) => l.length > 110);
    if (!hasProseBlock && rawLines.length > 2) {
      return { units: rawLines, segmented: false };
    }

    const splitSentences = (text) =>
      text
        .split(/(?<=[.!?]["”’'»)]?)\s+/)
        .map((s) => s.trim())
        .filter(Boolean);

    let units = [];
    for (const line of rawLines) {
      if (line.length > 90) {
        const parts = splitSentences(line);
        units.push(...parts);
      } else {
        units.push(line);
      }
    }

    // If a single-paragraph prose translation has only 1-2 sentences, split further on ; or :
    if (units.length <= 2 && rawLines.some((l) => l.length > 110)) {
      const deeper = [];
      for (const u of units) {
        if (u.length > 80) {
          deeper.push(
            ...u
              .split(/(?<=[;:])\s+/)
              .map((s) => s.trim())
              .filter(Boolean)
          );
        } else {
          deeper.push(u);
        }
      }
      units = deeper;
    }

    // Final fallback on comma boundaries if still <= 2 units for a long prose block
    if (units.length <= 2 && rawLines.some((l) => l.length > 140)) {
      const clauses = [];
      for (const u of units) {
        if (u.length > 90) {
          clauses.push(
            ...u
              .split(/(?<=,)\s+(?=[A-Za-z“"'])/)
              .map((s) => s.trim())
              .filter(Boolean)
          );
        } else {
          clauses.push(u);
        }
      }
      if (clauses.length > units.length) units = clauses;
    }

    const segmented =
      units.length !== rawLines.length ||
      units.some((u, idx) => u !== rawLines[idx]);
    return { units, segmented };
  }

  function preparePoem(source) {
    source = poems.find((x) => x.id === source.id) || source;
    const poem = versionView(source, gameState.version);
    gameState.source = source;
    gameState.poem = poem;
    gameState.clozeSeed = (gameState.clozeSeed % 997) + 1;
    gameState.clozeEntries = {};
    gameState.clozeRevealOriginal = false;
    buildClozeTokens();

    const { units, segmented } = splitPoemUnits(poem.verse);
    gameState.scrambleSegmented = segmented;
    gameState.scrambleLines = units.map((text, idx) => ({ origIdx: idx, text }));
    shuffleArray(gameState.scrambleLines, gameState.clozeSeed + poem.id);
    gameState.scrambleCompare = false;

    gameState.ghostEntries = {};
    gameState.ghostReveal = {};
    gameState.ghostCompare = false;
    gameState.ghostMsg = "";
    const rec = getRecord();
    gameState.ghostLevel = LADDER[Math.min(rec ? rec.step : 0, LADDER.length - 2)];
    resetRecite();
    resetClose();

    if (playPoemSelect) playPoemSelect.value = String(poem.id);
    renderGame();
  }

  function shuffleArray(arr, seed) {
    const rnd = seededRandom(seed);
    for (let i = arr.length - 1; i > 0; i--) {
      const j = Math.floor(rnd() * (i + 1));
      [arr[i], arr[j]] = [arr[j], arr[i]];
    }
    // Avoid trivial identical order when >= 2 lines
    if (arr.length >= 2 && arr.every((item, idx) => item.origIdx === idx)) {
      [arr[0], arr[1]] = [arr[1], arr[0]];
    }
  }

  function buildClozeTokens() {
    const lines = gameState.poem.verse.split("\n");
    const rnd = seededRandom(gameState.clozeSeed * 31 + gameState.poem.id);
    const parsed = [];
    const candidates = [];

    lines.forEach((line, lIdx) => {
      if (!line.trim()) {
        parsed.push({ blankLine: true, parts: [] });
        return;
      }
      // Split preserving whitespace and punctuation cleanly
      const rawParts = line.split(/(\s+)/);
      const parts = rawParts.map((tok, tIdx) => {
        if (/^\s+$/.test(tok) || !tok) {
          return { space: true, raw: tok };
        }
        const m = tok.match(/^([^A-Za-z0-9']*)([A-Za-z0-9'’-]+)([^A-Za-z0-9']*)$/);
        if (!m) return { space: false, raw: tok, word: tok, prefix: "", suffix: "", hidden: false };
        const [, prefix, core, suffix] = m;
        const clean = normWord(core);
        const key = `${lIdx}-${tIdx}`;
        const eligible = clean.length >= 3 && !STOPWORDS.has(clean);
        const item = { space: false, key, raw: tok, prefix, word: core, suffix, clean, eligible, hidden: false };
        if (eligible) candidates.push(item);
        return item;
      });
      parsed.push({ blankLine: false, parts });
    });

    // Pick target fraction of eligible content words
    const targetCount = Math.max(1, Math.round(candidates.length * gameState.clozeRate));
    const shuffledCandidates = candidates.slice();
    for (let i = shuffledCandidates.length - 1; i > 0; i--) {
      const j = Math.floor(rnd() * (i + 1));
      [shuffledCandidates[i], shuffledCandidates[j]] = [shuffledCandidates[j], shuffledCandidates[i]];
    }
    shuffledCandidates.slice(0, targetCount).forEach((c) => {
      c.hidden = true;
    });

    gameState.clozeTokens = parsed;
  }

  function versionToggleHtml() {
    const src = gameState.source;
    if (!src || !src.modern) return "";
    if (!hasVersionChoice(src)) return `<span class="game-version-note">Modern translation</span>`;
    const btn = (v, label) =>
      `<button type="button" class="version-tab${gameState.version === v ? " active" : ""}" data-game-version="${v}">${label}</button>`;
    return `<div class="version-tabs game-version-tabs" role="group" aria-label="Text to practice">${btn("modern", "Modern")}${btn("classic", "Classic")}</div>`;
  }

  function renderGameHeader(p) {
    return `
      <div class="game-header">
        <div>
          <h2>${escapeHtml(p.title)}</h2>
          <div class="game-subtitle">${escapeHtml(p.author)} (${escapeHtml(p.author_dates)}) · ${escapeHtml(p.origin)} · ${p.verse_lines} lines${p.playingModern ? " · modern translation" : ""}</div>
          ${progressLineHtml()}
        </div>
        <div class="game-header-actions">
          ${versionToggleHtml()}
          <button id="openInReaderBtn" class="btn btn-ghost btn-sm">Read Full Bio &amp; Notes</button>
        </div>
      </div>
    `;
  }

  function renderGame() {
    const p = gameState.poem;
    if (gameState.mode === "notebook") {
      renderNotebook();
      return;
    }
    if (gameState.mode === "progress") {
      renderProgress();
      return;
    }
    if (gameState.mode === "close") {
      renderClose(p);
    } else if (gameState.mode === "recite") {
      renderRecite(p);
    } else if (gameState.mode === "cloze") {
      renderCloze(p);
    } else if (gameState.mode === "scramble") {
      renderScramble(p);
    } else if (gameState.mode === "ghost") {
      renderGhost(p);
    }

    gameStage.querySelectorAll("[data-game-version]").forEach((btn) => {
      btn.addEventListener("click", () => {
        if (btn.dataset.gameVersion === gameState.version) return;
        gameState.version = btn.dataset.gameVersion;
        localStorage.setItem(VERSION_KEY, gameState.version);
        preparePoem(gameState.source);
      });
    });

    const openReaderBtn = document.getElementById("openInReaderBtn");
    if (openReaderBtn) {
      openReaderBtn.addEventListener("click", () => {
        if (window.AnthologyUI && window.AnthologyUI.openPoemById) {
          window.AnthologyUI.openPoemById(p.id);
        }
      });
    }
  }

  function renderCloze(p) {
    let totalHidden = 0;
    let exactCount = 0;
    let variantCount = 0;

    const linesHtml = gameState.clozeTokens
      .map((lineObj) => {
        if (lineObj.blankLine) return `<div class="cloze-stanza-break"></div>`;
        const inner = lineObj.parts
          .map((tok) => {
            if (tok.space) return tok.raw;
            if (!tok.hidden) return escapeHtml(tok.raw);
            totalHidden++;
            const val = gameState.clozeEntries[tok.key] || "";
            const normVal = normWord(val);
            let cls = "cloze-input";
            if (normVal) {
              if (normVal === tok.clean) {
                cls += " is-exact";
                exactCount++;
              } else {
                cls += " is-variant";
                variantCount++;
              }
            }
            const widthCh = Math.max(tok.word.length + 2, 6);
            const placeholder = gameState.clozeShowHints
              ? `${tok.word[0]}${"·".repeat(Math.max(1, tok.word.length - 1))}`
              : "";
            const revealHtml = gameState.clozeRevealOriginal
              ? `<span class="word-reveal-pill">(${escapeHtml(tok.word)})</span>`
              : "";
            return `${escapeHtml(tok.prefix)}<input class="${cls}" data-cloze-key="${tok.key}" style="width:${widthCh}ch" value="${escapeHtml(val)}" placeholder="${escapeHtml(placeholder)}" aria-label="Word blank" />${revealHtml}${escapeHtml(tok.suffix)}`;
          })
          .join("");
        return `<div class="cloze-line">${inner}</div>`;
      })
      .join("");

    const filled = exactCount + variantCount;
    const compareHtml =
      filled > 0 || gameState.clozeRevealOriginal
        ? buildClozeCompare(p)
        : "";

    gameStage.innerHTML = `
      ${renderGameHeader(p)}
      <div class="game-controls">
        <label style="font-size:0.85rem;color:var(--muted)">Blank density:
          <select id="clozeDensity">
            <option value="0.2" ${gameState.clozeRate === 0.2 ? "selected" : ""}>Gentle (20%)</option>
            <option value="0.3" ${gameState.clozeRate === 0.3 ? "selected" : ""}>Balanced (30%)</option>
            <option value="0.5" ${gameState.clozeRate === 0.5 ? "selected" : ""}>Deep (50%)</option>
          </select>
        </label>
        <button id="clozeReseedBtn" class="btn btn-ghost btn-sm">Pick Different Words</button>
        <button id="clozeHintBtn" class="btn btn-ghost btn-sm">${gameState.clozeShowHints ? "Hide First-Letter Hints" : "Show First-Letter Hints"}</button>
        <button id="clozeRevealBtn" class="btn btn-ghost btn-sm">${gameState.clozeRevealOriginal ? "Hide Poet's Words" : "Peek Poet's Words"}</button>
        <button id="clozeSaveRemixBtn" class="btn btn-primary btn-sm">Save My Remix</button>
      </div>
      <div class="status-banner">
        <span><strong>${filled} / ${totalHidden}</strong> blanks filled · <span style="color:#4c8c5b">${exactCount} matched</span> · <span style="color:#c88a2b">${variantCount} creative variants</span></span>
        <span style="color:var(--muted)">Type from memory or invent your own words!</span>
      </div>
      <div class="cloze-verse">${linesHtml}</div>
      ${compareHtml}
    `;

    gameStage.querySelectorAll(".cloze-input").forEach((inp) => {
      inp.addEventListener("input", (e) => {
        const key = e.target.dataset.clozeKey;
        gameState.clozeEntries[key] = e.target.value;
        // Update styling live without losing focus
        const tok = findClozeToken(key);
        const nv = normWord(e.target.value);
        e.target.classList.remove("is-exact", "is-variant");
        if (nv && tok) {
          e.target.classList.add(nv === tok.clean ? "is-exact" : "is-variant");
        }
        updateClozeStatusAndCompare(p);
      });
    });

    document.getElementById("clozeDensity").addEventListener("change", (e) => {
      gameState.clozeRate = parseFloat(e.target.value);
      gameState.clozeEntries = {};
      buildClozeTokens();
      renderGame();
    });
    document.getElementById("clozeReseedBtn").addEventListener("click", () => {
      gameState.clozeSeed++;
      gameState.clozeEntries = {};
      buildClozeTokens();
      renderGame();
    });
    document.getElementById("clozeHintBtn").addEventListener("click", () => {
      gameState.clozeShowHints = !gameState.clozeShowHints;
      renderGame();
    });
    document.getElementById("clozeRevealBtn").addEventListener("click", () => {
      gameState.clozeRevealOriginal = !gameState.clozeRevealOriginal;
      renderGame();
    });
    document.getElementById("clozeSaveRemixBtn").addEventListener("click", () => {
      const userText = assembleClozeVerse(false);
      saveRemix({
        mode: "Gentle Cloze",
        baseTitle: p.title,
        baseAuthor: p.author,
        text: userText,
      });
      alert("Saved your poem remix to the Remix Notebook!");
    });
  }

  function findClozeToken(key) {
    for (const lineObj of gameState.clozeTokens) {
      for (const tok of lineObj.parts) {
        if (tok.key === key) return tok;
      }
    }
    return null;
  }

  function assembleClozeVerse(highlightHtml = false) {
    return gameState.clozeTokens
      .map((lineObj) => {
        if (lineObj.blankLine) return "";
        return lineObj.parts
          .map((tok) => {
            if (tok.space) return tok.raw;
            if (!tok.hidden) return highlightHtml ? escapeHtml(tok.raw) : tok.raw;
            const typed = (gameState.clozeEntries[tok.key] || "").trim();
            if (!typed) {
              return highlightHtml ? `<span class="hl-variant">____</span>` : "____";
            }
            const isVariant = normWord(typed) !== tok.clean;
            const textOut = `${tok.prefix}${typed}${tok.suffix}`;
            if (highlightHtml && isVariant) {
              return `<span class="hl-variant">${escapeHtml(textOut)}</span>`;
            }
            return highlightHtml ? escapeHtml(textOut) : textOut;
          })
          .join("");
      })
      .join("\n");
  }

  function buildClozeCompare(p) {
    return `
      <div id="clozeCompareGrid" class="compare-grid">
        <div class="compare-box">
          <h3>Your Version</h3>
          <div class="compare-verse">${assembleClozeVerse(true)}</div>
        </div>
        <div class="compare-box">
          <h3>${escapeHtml(p.author)}'s Original</h3>
          <div class="compare-verse">${escapeHtml(p.verse)}</div>
        </div>
      </div>
    `;
  }

  function updateClozeStatusAndCompare(p) {
    const grid = document.getElementById("clozeCompareGrid");
    if (grid) {
      grid.outerHTML = buildClozeCompare(p);
    } else {
      const container = document.createElement("div");
      container.innerHTML = buildClozeCompare(p);
      gameStage.appendChild(container.firstElementChild);
    }
  }

  function renderScramble(p) {
    const inOrderCount = gameState.scrambleLines.filter((l, i) => l.origIdx === i).length;
    const total = gameState.scrambleLines.length;

    const listHtml = gameState.scrambleLines
      .map((item, idx) => {
        const isRight = gameState.scrambleShowHints && item.origIdx === idx;
        return `
          <div class="scramble-item ${isRight ? "in-place" : ""}" draggable="true" data-idx="${idx}">
            <span class="badge">${idx + 1}</span>
            <span class="scramble-text">${escapeHtml(item.text)}</span>
            <div class="scramble-actions">
              <button class="btn btn-ghost btn-sm move-up" data-idx="${idx}" ${idx === 0 ? "disabled" : ""} title="Move Up">↑</button>
              <button class="btn btn-ghost btn-sm move-down" data-idx="${idx}" ${idx === total - 1 ? "disabled" : ""} title="Move Down">↓</button>
            </div>
          </div>
        `;
      })
      .join("");

    const userArrangement = gameState.scrambleLines.map((x) => x.text).join("\n");
    const compareHtml = gameState.scrambleCompare
      ? `
        <div class="compare-grid">
          <div class="compare-box">
            <h3>Your Arrangement</h3>
            <div class="compare-verse">${escapeHtml(userArrangement)}</div>
          </div>
          <div class="compare-box">
            <h3>Original Order</h3>
            <div class="compare-verse">${escapeHtml(p.verse)}</div>
          </div>
        </div>
      `
      : "";

    gameStage.innerHTML = `
      ${renderGameHeader(p)}
      <div class="game-controls">
        <button id="scrambleShuffleBtn" class="btn btn-ghost btn-sm">Reshuffle Lines</button>
        <button id="scrambleHintBtn" class="btn btn-ghost btn-sm">${gameState.scrambleShowHints ? "Hide Position Hints" : "Show Position Hints"}</button>
        <button id="scrambleCompareBtn" class="btn btn-ghost btn-sm">${gameState.scrambleCompare ? "Hide Original" : "Compare with Original"}</button>
        <button id="scrambleSaveBtn" class="btn btn-primary btn-sm">Save My Arrangement</button>
      </div>
      <div class="status-banner">
        <span><strong>${inOrderCount} / ${total}</strong> ${gameState.scrambleSegmented ? "sentences/clauses" : "lines"} in original position</span>
        <span style="color:var(--muted)">${gameState.scrambleSegmented ? "Prose poem segmented by sentence/clause · " : ""}Drag or use ↑ / ↓ arrows to reorder</span>
      </div>
      <div id="scrambleList" class="scramble-list">${listHtml}</div>
      ${compareHtml}
    `;

    let dragSrcIdx = null;
    gameStage.querySelectorAll(".scramble-item").forEach((el) => {
      el.addEventListener("dragstart", (e) => {
        dragSrcIdx = Number(el.dataset.idx);
        el.classList.add("dragging");
        e.dataTransfer.effectAllowed = "move";
      });
      el.addEventListener("dragend", () => el.classList.remove("dragging"));
      el.addEventListener("dragover", (e) => e.preventDefault());
      el.addEventListener("drop", (e) => {
        e.preventDefault();
        const targetIdx = Number(el.dataset.idx);
        if (dragSrcIdx === null || dragSrcIdx === targetIdx) return;
        const [moved] = gameState.scrambleLines.splice(dragSrcIdx, 1);
        gameState.scrambleLines.splice(targetIdx, 0, moved);
        renderGame();
      });
    });

    gameStage.querySelectorAll(".move-up").forEach((btn) => {
      btn.addEventListener("click", () => {
        const i = Number(btn.dataset.idx);
        if (i > 0) {
          [gameState.scrambleLines[i - 1], gameState.scrambleLines[i]] = [
            gameState.scrambleLines[i],
            gameState.scrambleLines[i - 1],
          ];
          renderGame();
        }
      });
    });
    gameStage.querySelectorAll(".move-down").forEach((btn) => {
      btn.addEventListener("click", () => {
        const i = Number(btn.dataset.idx);
        if (i < gameState.scrambleLines.length - 1) {
          [gameState.scrambleLines[i + 1], gameState.scrambleLines[i]] = [
            gameState.scrambleLines[i],
            gameState.scrambleLines[i + 1],
          ];
          renderGame();
        }
      });
    });

    document.getElementById("scrambleShuffleBtn").addEventListener("click", () => {
      gameState.clozeSeed++;
      shuffleArray(gameState.scrambleLines, gameState.clozeSeed * 17 + p.id);
      renderGame();
    });
    document.getElementById("scrambleHintBtn").addEventListener("click", () => {
      gameState.scrambleShowHints = !gameState.scrambleShowHints;
      renderGame();
    });
    document.getElementById("scrambleCompareBtn").addEventListener("click", () => {
      gameState.scrambleCompare = !gameState.scrambleCompare;
      renderGame();
    });
    document.getElementById("scrambleSaveBtn").addEventListener("click", () => {
      saveRemix({
        mode: "Line Scramble",
        baseTitle: p.title,
        baseAuthor: p.author,
        text: userArrangement,
      });
      alert("Saved your arrangement to the Remix Notebook!");
    });
  }

  function makeGhostPrompt(line, level, seed) {
    if (level === "blank") return "Write this line from memory…";
    const isShort = (w) => w.replace(/['’-]/g, "").length <= 3;
    if (level === "first") {
      return line.replace(/[A-Za-z0-9'’-]+/g, (w) => {
        if (isShort(w)) return w;
        return w[0] + "_".repeat(Math.min(w.length - 1, 6));
      });
    }
    const hideFrac = level === "75" ? 0.75 : 0.5;
    const rnd = seededRandom(seed);
    return line.replace(/[A-Za-z0-9'’-]+/g, (w) => {
      if (isShort(w)) return w;
      if (rnd() < hideFrac) return "_".repeat(Math.min(w.length, 6));
      return w;
    });
  }

  // ---------- Progress, the practice ladder, and spaced review ----------
  //
  // Ghost Letters and Full Recitation are checked against the text. A clean
  // pass moves a poem up the ladder (half the words hidden -> most hidden ->
  // first letters -> blank lines -> full recitation); a passed recitation
  // schedules the next review further out each time.
  const PROGRESS_KEY = "anthology_progress_v1";
  const LADDER = ["50", "75", "first", "blank", "recite"];
  const LADDER_LABELS = {
    "50": "half the words hidden",
    "75": "most words hidden",
    first: "first letters only",
    blank: "blank lines",
    recite: "full recitation",
  };
  const REVIEW_DAYS = [1, 3, 7, 21, 60];
  const PASS_MARK = 0.9;
  const DROP_MARK = 0.6;

  function dayString(offsetDays = 0) {
    const d = new Date();
    d.setDate(d.getDate() + offsetDays);
    const pad = (n) => String(n).padStart(2, "0");
    return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
  }

  function daysUntil(day) {
    const [y, m, d] = day.split("-").map(Number);
    const [ty, tm, td] = dayString().split("-").map(Number);
    return Math.round((new Date(y, m - 1, d) - new Date(ty, tm - 1, td)) / 86400000);
  }

  function loadProgress() {
    try {
      const all = JSON.parse(localStorage.getItem(PROGRESS_KEY) || "{}");
      return all && typeof all === "object" ? all : {};
    } catch (e) {
      return {};
    }
  }

  function saveProgress(all) {
    localStorage.setItem(PROGRESS_KEY, JSON.stringify(all));
    updateDueBadge();
  }

  // Keyed by file path (stable across rebuilds) and by which text is played.
  function progressKey() {
    const version = gameState.poem.playingModern ? "modern" : "classic";
    return `${gameState.source.file}|${version}`;
  }

  function getRecord() {
    return loadProgress()[progressKey()] || null;
  }

  function updateRecord(change) {
    const all = loadProgress();
    const key = progressKey();
    const p = gameState.poem;
    const rec = all[key] || {
      file: gameState.source.file,
      version: p.playingModern ? "modern" : "classic",
      step: 0,
      stage: -1, // index into REVIEW_DAYS once a recitation has passed
      due: null,
      best: 0,
      passedOn: null,
    };
    rec.title = p.title;
    rec.author = p.author;
    change(rec);
    rec.last = dayString();
    all[key] = rec;
    saveProgress(all);
    return rec;
  }

  function isDue(rec) {
    return !!rec.due && daysUntil(rec.due) <= 0;
  }

  function dueLabel(rec) {
    if (!rec.due) return "not yet recited";
    const n = daysUntil(rec.due);
    if (n <= 0) return "due for review";
    return n === 1 ? "review tomorrow" : `review in ${n} days`;
  }

  function progressLineHtml() {
    const rec = getRecord();
    if (!rec) return "";
    return `<div class="game-progress-line">Step ${rec.step + 1} of ${LADDER.length}: ${LADDER_LABELS[LADDER[rec.step]]} · ${dueLabel(rec)}${rec.best ? ` · best ${Math.round(rec.best * 100)}%` : ""}</div>`;
  }

  function updateDueBadge() {
    const badge = document.getElementById("dueCountBadge");
    if (!badge) return;
    const n = Object.values(loadProgress()).filter(isDue).length;
    badge.textContent = String(n);
    badge.classList.toggle("badge-accent", n > 0);
  }

  function setMode(mode) {
    gameState.mode = mode;
    document.querySelectorAll(".mode-pill").forEach((x) => {
      x.classList.toggle("active", x.dataset.mode === mode);
    });
  }

  // ---------- Tolerant marking ----------
  // Case, punctuation and accents are ignored; words are compared in order.
  function normTok(w) {
    return w
      .toLowerCase()
      .normalize("NFD")
      .replace(/[̀-ͯ]/g, "")
      .replace(/[^a-z0-9]/g, "");
  }

  function wordsOf(text) {
    return text
      .split(/\s+/)
      .map((raw) => ({ raw, norm: normTok(raw) }))
      .filter((t) => t.norm);
  }

  // Longest common subsequence of two word lists. Returns, for each list,
  // which positions were matched.
  function matchWords(target, typed) {
    const n = target.length;
    const m = typed.length;
    const table = Array.from({ length: n + 1 }, () => new Uint16Array(m + 1));
    for (let i = n - 1; i >= 0; i--) {
      for (let j = m - 1; j >= 0; j--) {
        table[i][j] =
          target[i].norm === typed[j].norm
            ? table[i + 1][j + 1] + 1
            : Math.max(table[i + 1][j], table[i][j + 1]);
      }
    }
    const targetHit = new Array(n).fill(false);
    const typedHit = new Array(m).fill(false);
    let i = 0;
    let j = 0;
    while (i < n && j < m) {
      if (target[i].norm === typed[j].norm) {
        targetHit[i] = true;
        typedHit[j] = true;
        i++;
        j++;
      } else if (table[i + 1][j] >= table[i][j + 1]) {
        i++;
      } else {
        j++;
      }
    }
    return { matched: table[0][0], targetHit, typedHit };
  }

  function lineScore(line, typed) {
    const target = wordsOf(line);
    const mine = wordsOf(typed);
    if (!target.length) return { matched: 0, total: 0, exact: !mine.length };
    const { matched } = matchWords(target, mine);
    return {
      matched,
      total: target.length,
      exact: matched === target.length && mine.length === target.length,
    };
  }

  // ---------- Ghost Letters (the ladder's first four steps) ----------
  function ghostInputClass(line, val) {
    if (!val.trim()) return "";
    return lineScore(line, val).exact ? "is-exact" : "is-variant";
  }

  function checkGhost(p, lines) {
    let matched = 0;
    let total = 0;
    lines.forEach((line, idx) => {
      const s = lineScore(line, gameState.ghostEntries[idx] || "");
      total += s.total;
      if (!gameState.ghostReveal[idx]) matched += s.matched; // peeked lines earn nothing
    });
    const score = total ? matched / total : 0;
    const pct = Math.round(score * 100);
    const from = LADDER.indexOf(gameState.ghostLevel);
    let step = from;
    let msg;
    if (score >= PASS_MARK) {
      step = from + 1;
      msg = `${pct}% — a clean pass. Next step: ${LADDER_LABELS[LADDER[step]]}.`;
    } else if (score < DROP_MARK && from > 0) {
      step = from - 1;
      msg = `${pct}% — stepping back to ${LADDER_LABELS[LADDER[step]]} for another run.`;
    } else {
      msg = `${pct}% — ${Math.round(PASS_MARK * 100)}% moves you up a step. Fix the amber lines and check again.`;
    }
    updateRecord((rec) => {
      rec.step = step;
    });
    gameState.ghostMsg = msg;
    if (step !== from) {
      gameState.ghostEntries = {};
      gameState.ghostReveal = {};
      gameState.ghostCompare = false;
      if (LADDER[step] === "recite") {
        resetRecite();
        gameState.reciteMsg = msg;
        gameState.ghostMsg = "";
        setMode("recite");
      } else {
        gameState.ghostLevel = LADDER[step];
      }
    }
    renderGame();
  }

  function renderGhost(p) {
    const { units: lines } = splitPoemUnits(p.verse);
    let matchedLines = 0;

    const rowsHtml = lines
      .map((line, idx) => {
        const prompt = gameState.ghostReveal[idx]
          ? line
          : makeGhostPrompt(line, gameState.ghostLevel, idx * 19 + p.id);
        const val = gameState.ghostEntries[idx] || "";
        const state = ghostInputClass(line, val);
        if (state === "is-exact") matchedLines++;
        return `
          <div class="ghost-line-row">
            <div class="ghost-prompt">
              <span>${escapeHtml(prompt)}</span>
              <button class="btn btn-ghost btn-sm ghost-peek-btn" data-line-idx="${idx}" style="float:right;padding:0.1rem 0.4rem;font-size:0.72rem">${gameState.ghostReveal[idx] ? "Hide" : "Peek"}</button>
            </div>
            <input class="ghost-input ${state}" data-ghost-idx="${idx}" value="${escapeHtml(val)}" placeholder="Line ${idx + 1}" />
          </div>
        `;
      })
      .join("");

    const userText = lines
      .map((l, idx) => (gameState.ghostEntries[idx] || "").trim() || "…")
      .join("\n");

    const compareHtml = gameState.ghostCompare
      ? `
        <div class="compare-grid">
          <div class="compare-box">
            <h3>Your Lines</h3>
            <div class="compare-verse">${escapeHtml(userText)}</div>
          </div>
          <div class="compare-box">
            <h3>${escapeHtml(p.author)}'s Text</h3>
            <div class="compare-verse">${escapeHtml(p.verse)}</div>
          </div>
        </div>
      `
      : "";

    const levelOption = (value, label) =>
      `<option value="${value}" ${gameState.ghostLevel === value ? "selected" : ""}>${label}</option>`;
    const msgHtml = gameState.ghostMsg
      ? `<div class="result-banner">${escapeHtml(gameState.ghostMsg)}</div>`
      : "";

    gameStage.innerHTML = `
      ${renderGameHeader(p)}
      <div class="game-controls">
        <label style="font-size:0.85rem;color:var(--muted)">Step:
          <select id="ghostLevelSelect">
            ${levelOption("50", "1. Half the words hidden")}
            ${levelOption("75", "2. Most words hidden")}
            ${levelOption("first", "3. First letters only")}
            ${levelOption("blank", "4. Blank lines")}
          </select>
        </label>
        <button id="ghostCheckBtn" class="btn btn-primary btn-sm">Check My Lines</button>
        <button id="ghostCompareBtn" class="btn btn-ghost btn-sm">${gameState.ghostCompare ? "Hide Text" : "Compare with Text"}</button>
        <button id="ghostSaveBtn" class="btn btn-ghost btn-sm">Save as Remix</button>
      </div>
      ${msgHtml}
      <div class="status-banner">
        <span><strong><span id="ghostMatchCount">${matchedLines}</span> / ${lines.length}</strong> lines word-perfect</span>
        <span style="color:var(--muted)">Capitals and punctuation don't count. A peeked line earns nothing.</span>
      </div>
      <div>${rowsHtml}</div>
      ${compareHtml}
    `;

    gameStage.querySelectorAll(".ghost-input").forEach((inp) => {
      inp.addEventListener("input", (e) => {
        const idx = Number(e.target.dataset.ghostIdx);
        gameState.ghostEntries[idx] = e.target.value;
        e.target.classList.remove("is-exact", "is-variant");
        const state = ghostInputClass(lines[idx], e.target.value);
        if (state) e.target.classList.add(state);
        const count = document.getElementById("ghostMatchCount");
        if (count) count.textContent = String(gameStage.querySelectorAll(".ghost-input.is-exact").length);
      });
    });

    gameStage.querySelectorAll(".ghost-peek-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        const idx = Number(btn.dataset.lineIdx);
        gameState.ghostReveal[idx] = !gameState.ghostReveal[idx];
        renderGame();
      });
    });

    document.getElementById("ghostLevelSelect").addEventListener("change", (e) => {
      gameState.ghostLevel = e.target.value;
      gameState.ghostMsg = "";
      if (getRecord()) {
        updateRecord((rec) => {
          rec.step = LADDER.indexOf(gameState.ghostLevel);
        });
      }
      renderGame();
    });
    document.getElementById("ghostCheckBtn").addEventListener("click", () => checkGhost(p, lines));
    document.getElementById("ghostCompareBtn").addEventListener("click", () => {
      gameState.ghostCompare = !gameState.ghostCompare;
      renderGame();
    });
    document.getElementById("ghostSaveBtn").addEventListener("click", () => {
      saveRemix({
        mode: "Ghost Letters",
        baseTitle: p.title,
        baseAuthor: p.author,
        text: userText,
      });
      alert("Saved your version to the Remix Notebook!");
    });
  }

  // ---------- Full Recitation (the ladder's last step) ----------
  function resetRecite() {
    gameState.reciteText = "";
    gameState.reciteResult = null;
    gameState.recitePeeked = false;
    gameState.reciteShowText = false;
    gameState.reciteMsg = "";
  }

  function checkRecite(p) {
    const targetLines = p.verse.split("\n");
    const target = [];
    targetLines.forEach((line, lineIdx) => {
      wordsOf(line).forEach((t) => target.push(Object.assign(t, { lineIdx })));
    });
    const typed = wordsOf(gameState.reciteText);
    const { matched, targetHit, typedHit } = matchWords(target, typed);
    const score = target.length ? matched / Math.max(target.length, typed.length) : 0;

    // The poem's own text, with the words that were missed marked.
    let cursor = 0;
    const markedHtml = targetLines
      .map((line) =>
        line
          .split(/(\s+)/)
          .map((part) => {
            if (!normTok(part)) return escapeHtml(part);
            const hit = targetHit[cursor++];
            return hit ? escapeHtml(part) : `<span class="diff-miss">${escapeHtml(part)}</span>`;
          })
          .join("")
      )
      .join("\n");
    const extras = typed.filter((t, i) => !typedHit[i]).map((t) => t.raw);

    const counted = !gameState.recitePeeked;
    const passed = score >= PASS_MARK;
    const today = dayString();
    let outcome;
    if (!counted) {
      outcome = "You looked at the text during this attempt, so it isn't counted. Try again from memory.";
    } else {
      const rec = updateRecord((r) => {
        r.best = Math.max(r.best || 0, score);
        if (passed) {
          r.step = LADDER.length - 1;
          if (r.passedOn !== today) {
            r.stage = Math.min(r.stage + 1, REVIEW_DAYS.length - 1);
            r.due = dayString(REVIEW_DAYS[r.stage]);
            r.passedOn = today;
          }
        } else if (r.stage >= 0) {
          r.stage = Math.max(r.stage - 1, 0);
          r.due = dayString(1);
        }
      });
      if (passed) {
        const n = daysUntil(rec.due);
        outcome = `Passed. Next review in ${n} day${n === 1 ? "" : "s"}.`;
      } else if (rec.stage >= 0) {
        outcome = `Below the ${Math.round(PASS_MARK * 100)}% pass mark. It will come up again tomorrow.`;
      } else {
        outcome = `Below the ${Math.round(PASS_MARK * 100)}% pass mark. Study the marked words and try again, or go back to Ghost Letters.`;
      }
    }
    gameState.reciteResult = { score, matched, total: target.length, markedHtml, extras, outcome, passed: counted && passed };
    gameState.reciteMsg = "";
    renderGame();
  }

  function renderRecite(p) {
    const r = gameState.reciteResult;
    const resultHtml = r
      ? `
        <div class="result-banner ${r.passed ? "is-pass" : ""}">
          <strong>${Math.round(r.score * 100)}%</strong> · ${r.matched} of ${r.total} words in order. ${escapeHtml(r.outcome)}
        </div>
        <div class="compare-grid">
          <div class="compare-box">
            <h3>The Text <span class="diff-key">(<span class="diff-miss">marked</span> = missed or misplaced)</span></h3>
            <div class="compare-verse">${r.markedHtml}</div>
          </div>
          <div class="compare-box">
            <h3>What You Typed</h3>
            <div class="compare-verse">${escapeHtml(gameState.reciteText)}</div>
            ${r.extras.length ? `<p class="diff-extras">Not in the text: ${r.extras.map((w) => `<span class="diff-extra">${escapeHtml(w)}</span>`).join(" ")}</p>` : ""}
          </div>
        </div>
      `
      : "";
    const peekHtml =
      gameState.reciteShowText && !r
        ? `<div class="compare-box" style="margin-bottom:1rem"><h3>${escapeHtml(p.author)}'s Text</h3><div class="compare-verse">${escapeHtml(p.verse)}</div></div>`
        : "";
    const msgHtml = gameState.reciteMsg
      ? `<div class="result-banner is-pass">${escapeHtml(gameState.reciteMsg)}</div>`
      : "";

    gameStage.innerHTML = `
      ${renderGameHeader(p)}
      <div class="game-controls">
        <button id="reciteCheckBtn" class="btn btn-primary btn-sm">Check My Recitation</button>
        <button id="recitePeekBtn" class="btn btn-ghost btn-sm">${gameState.reciteShowText ? "Hide Text" : "Peek at Text"}</button>
        <button id="reciteClearBtn" class="btn btn-ghost btn-sm">Start Over</button>
      </div>
      ${msgHtml}
      <div class="status-banner">
        <span>Type the whole poem from memory, then check it.</span>
        <span style="color:var(--muted)">Capitals, punctuation and line breaks don't count. ${Math.round(PASS_MARK * 100)}% passes and schedules the next review.</span>
      </div>
      ${peekHtml}
      <textarea id="reciteInput" class="recite-input" rows="${Math.min(Math.max(p.verse_lines + 2, 8), 24)}" placeholder="Begin with the first line…" spellcheck="false">${escapeHtml(gameState.reciteText || "")}</textarea>
      ${resultHtml}
    `;

    document.getElementById("reciteInput").addEventListener("input", (e) => {
      gameState.reciteText = e.target.value;
    });
    document.getElementById("reciteCheckBtn").addEventListener("click", () => {
      if (!wordsOf(gameState.reciteText || "").length) return;
      checkRecite(p);
    });
    document.getElementById("recitePeekBtn").addEventListener("click", () => {
      gameState.reciteShowText = !gameState.reciteShowText;
      if (gameState.reciteShowText) gameState.recitePeeked = true;
      gameState.reciteResult = null;
      renderGame();
    });
    document.getElementById("reciteClearBtn").addEventListener("click", () => {
      resetRecite();
      renderGame();
    });
  }

  // ---------- Read first, then practice ----------
  //
  // A poem the reader has never met opens in Close Reading. Once it has been
  // read (or the reader chooses to skip ahead), it opens in the warm-ups or
  // at its step on the ladder from the next day on.
  const READ_KEY = "anthology_read_v1"; // file -> { first: day, how: "close" | "skip" }
  const MODE_LABELS = {
    close: "Close Reading",
    cloze: "Gentle Cloze",
    scramble: "Line Scramble",
    ghost: "Ghost Letters",
    recite: "Full Recitation",
  };
  const PRACTICE_MODES = ["cloze", "scramble", "ghost", "recite"];

  function loadReadLog() {
    try {
      const log = JSON.parse(localStorage.getItem(READ_KEY) || "{}");
      return log && typeof log === "object" ? log : {};
    } catch (e) {
      return {};
    }
  }

  function markRead(source, how) {
    try {
      const log = loadReadLog();
      if (log[source.file]) return;
      log[source.file] = { first: dayString(), how };
      localStorage.setItem(READ_KEY, JSON.stringify(log));
    } catch (e) {
      /* storage unavailable: the poem simply stays "unread" */
    }
  }

  function ladderRecordFor(source) {
    const all = loadProgress();
    return Object.values(all).find((r) => r && r.file === source.file) || null;
  }

  // The day this poem was first read, or "" if never. Older close-reading
  // logs and ladder records count too, so returning readers aren't sent back.
  function firstReadDay(source) {
    const entry = loadReadLog()[source.file];
    if (entry && entry.first) return entry.first;
    const rec = ladderRecordFor(source);
    if (rec) return rec.last || "0000-00-00";
    const closeDays = Object.entries(loadCloseLog())
      .filter(([, v]) => v && v.file === source.file)
      .map(([day]) => day)
      .sort();
    return closeDays[0] || "";
  }

  function nextPracticeMode(source) {
    const rec = ladderRecordFor(source);
    if (rec) return LADDER[rec.step] === "recite" ? "recite" : "ghost";
    return "cloze";
  }

  // Pick the mode a newly opened poem should start in.
  function openPoem(source) {
    const first = firstReadDay(source);
    const current = gameState.mode;
    if (PRACTICE_MODES.includes(current)) gameState.afterRead = current;
    if (!first) {
      if (current !== "close") setMode("close");
    } else if (current === "close" && first < dayString()) {
      setMode(nextPracticeMode(source));
    } else if (!PRACTICE_MODES.includes(current) && current !== "close") {
      setMode(first < dayString() ? nextPracticeMode(source) : "close");
    }
    preparePoem(source);
  }

  // ---------- Close Reading ----------
  //
  // Read the poem once, carefully; then it is hidden and three short rounds,
  // all generated from the text itself, test how closely it was read:
  //   1. the poem comes back with a few words swapped for others from the
  //      same poem, and the reader picks out the changed ones;
  //   2. lines with one word missing, and four words to choose from;
  //   3. a handful of lines, some of which belong to a different poem.
  const CLOSE_KEY = "anthology_close_reading_v1";
  // Filler words that are too easy to spot when moved, on top of STOPWORDS.
  const CLOSE_SKIP = new Set([
    "about", "again", "also", "always", "been", "before", "being", "both", "could", "does", "done",
    "each", "else", "even", "ever", "every", "here", "just", "like", "many", "more", "most", "much",
    "must", "never", "only", "other", "over", "perhaps", "shall", "should", "some", "still", "such",
    "than", "these", "those", "though", "through", "under", "until", "upon", "very", "whom", "whose",
    "while", "without", "yet", "hath", "doth", "thus", "unto", "have", "after", "because", "might",
  ]);

  // Enough lines and enough distinct content words to make the rounds fair.
  function closePlayable(p) {
    const words = new Set();
    closeTokens(p.verse).forEach((l) => l.parts.forEach((t) => t.eligible && words.add(t.norm)));
    return words.size >= 8 && splitPoemUnits(p.verse).units.length >= 4;
  }

  function loadCloseLog() {
    try {
      const log = JSON.parse(localStorage.getItem(CLOSE_KEY) || "{}");
      return log && typeof log === "object" ? log : {};
    } catch (e) {
      return {};
    }
  }

  function closeStreak(log) {
    let n = 0;
    // A streak survives until the end of today even if today isn't done yet.
    let offset = log[dayString()] ? 0 : -1;
    while (log[dayString(offset)]) {
      n++;
      offset--;
    }
    return n;
  }

  function dailyPoem() {
    const pool = poems.filter((p) => p.verse_lines >= 8 && !p.is_collection);
    const day = dayString();
    let h = 0;
    for (const ch of day) h = (h * 31 + ch.charCodeAt(0)) % 2147483647;
    return pool[(h * 7919) % pool.length] || poems[0];
  }

  function closeTokens(verse) {
    return verse.split("\n").map((line, lIdx) => {
      if (!line.trim()) return { blankLine: true, parts: [] };
      const parts = line.split(/(\s+)/).map((tok, tIdx) => {
        if (!tok || /^\s+$/.test(tok)) return { space: true, raw: tok };
        const m = tok.match(/^([^A-Za-z']*)([A-Za-z'’-]+)([^A-Za-z']*)$/);
        if (!m) return { raw: tok, key: `${lIdx}-${tIdx}`, prefix: "", word: tok, suffix: "", eligible: false };
        const [, prefix, word, suffix] = m;
        const norm = normTok(word);
        // Lower-case content words only: capitalised words are line openers
        // or proper nouns, and moving those gives the game away.
        const eligible =
          norm.length >= 4 && !STOPWORDS.has(norm) && !CLOSE_SKIP.has(norm) && /^[a-z]+$/.test(word);
        return { raw: tok, key: `${lIdx}-${tIdx}`, prefix, word, suffix, norm, eligible };
      });
      return { blankLine: false, parts };
    });
  }

  function wordShape(norm) {
    const m = norm.match(/(ing|ed|ly|s)$/);
    return m ? m[1] : "";
  }

  function pickOtherWords(tok, pool, count, rnd, taken) {
    const usable = pool.filter((w) => w !== tok.word && !taken.has(w));
    const near = (w) => Math.abs(w.length - tok.word.length) <= 3;
    const sameShape = usable.filter((w) => wordShape(w) === wordShape(tok.word) && near(w));
    const ordered = shuffled(sameShape, rnd).concat(shuffled(usable.filter((w) => !sameShape.includes(w)), rnd));
    return ordered.slice(0, count);
  }

  function shuffled(list, rnd) {
    const out = list.slice();
    for (let i = out.length - 1; i > 0; i--) {
      const j = Math.floor(rnd() * (i + 1));
      [out[i], out[j]] = [out[j], out[i]];
    }
    return out;
  }

  // Lines from another poem (same poet if possible, otherwise same era),
  // in the same kind of text the reader is playing.
  function impostorLines(p, realLines, count, rnd) {
    const others = poems.filter((x) => x.file !== p.file);
    const byPoet = others.filter((x) => x.author === p.author);
    const byEra = others.filter((x) => x.era_dir === p.era_dir && x.author !== p.author);
    const avg = realLines.reduce((n, l) => n + l.length, 0) / Math.max(realLines.length, 1);
    const fits = (l) => l.length >= avg * 0.6 && l.length <= avg * 1.6 && !realLines.includes(l);
    const found = [];
    for (const source of shuffled(byPoet, rnd).concat(shuffled(byEra, rnd)).slice(0, 40)) {
      const lines = splitPoemUnits(versionView(source, gameState.version).verse).units.filter(fits);
      if (lines.length) found.push(lines[Math.floor(rnd() * lines.length)]);
      if (found.length === count) break;
    }
    return found;
  }

  function resetClose() {
    gameState.close = { phase: "read" };
  }

  function startClose(p) {
    const rnd = seededRandom(Math.floor(Math.random() * 1e6) + p.id);
    const lines = closeTokens(p.verse);
    const eligible = [];
    lines.forEach((l) => l.parts.forEach((t) => t.eligible && eligible.push(t)));
    const pool = Array.from(new Set(eligible.map((t) => t.word)));
    if (!closePlayable(p)) {
      gameState.close = { phase: "tooshort" };
      return;
    }

    // Round 1: swap some words for other words of the poem.
    const order = shuffled(eligible, rnd);
    const changeCount = Math.min(6, Math.max(3, Math.round(eligible.length / 8)));
    const changed = {};
    const used = new Set();
    for (const tok of order.slice(0, changeCount)) {
      const [repl] = pickOtherWords(tok, pool, 1, rnd, used);
      if (!repl) continue;
      used.add(repl);
      changed[tok.key] = repl;
    }

    // Round 2: a missing word and four candidates, from untouched lines first.
    const changedLines = new Set(Object.keys(changed).map((k) => k.split("-")[0]));
    const rest = order.slice(changeCount);
    const fresh = rest.filter((t) => !changedLines.has(t.key.split("-")[0]));
    const questions = [];
    const seenLines = new Set();
    for (const tok of fresh.concat(rest)) {
      const lineNo = tok.key.split("-")[0];
      if (seenLines.has(lineNo) || changed[tok.key]) continue;
      seenLines.add(lineNo);
      const options = shuffled([tok.word].concat(pickOtherWords(tok, pool, 3, rnd, new Set())), rnd);
      questions.push({ key: tok.key, answer: tok.word, options });
      if (questions.length === 4) break;
    }

    // Round 3: real lines mixed with lines from another poem.
    const units = splitPoemUnits(p.verse).units;
    const real = shuffled(units.filter((l) => l.length >= 15), rnd).slice(0, 4);
    const fake = impostorLines(p, units, 2, rnd);
    const lineItems = shuffled(
      real.map((text) => ({ text, fake: false })).concat(fake.map((text) => ({ text, fake: true }))),
      rnd
    );

    gameState.close = {
      phase: "changes",
      lines,
      changed,
      picked: {},
      questions,
      answers: {},
      lineItems: fake.length ? lineItems : [],
      linePicks: {},
      checked: false,
      scores: {},
    };
  }

  function closeWordHtml(tok, text) {
    return `${escapeHtml(tok.prefix)}${escapeHtml(text)}${escapeHtml(tok.suffix)}`;
  }

  function closeRoundsTotal(c) {
    return c.lineItems.length ? 3 : 2;
  }

  function finishClose(p) {
    const c = gameState.close;
    const got = Object.values(c.scores).reduce((n, s) => n + s.got, 0);
    const outOf = Object.values(c.scores).reduce((n, s) => n + s.outOf, 0);
    c.pct = outOf ? Math.round((got / outOf) * 100) : 0;
    const log = loadCloseLog();
    const today = dayString();
    if (!log[today] || log[today].pct < c.pct) {
      log[today] = { file: gameState.source.file, title: p.title, author: p.author, pct: c.pct };
      localStorage.setItem(CLOSE_KEY, JSON.stringify(log));
    }
    markRead(gameState.source, "close");
    c.phase = "done";
  }

  function renderClose(p) {
    const c = gameState.close;
    const log = loadCloseLog();
    const streak = closeStreak(log);
    const today = log[dayString()];
    const daily = dailyPoem();
    const streakHtml = `<span style="color:var(--muted)">${today ? `Today's reading done (${today.pct}%). ` : ""}${streak ? `${streak}-day reading streak.` : "One careful reading a day builds a streak."}</span>`;
    const bind = (id, fn) => {
      const el = document.getElementById(id);
      if (el) el.addEventListener("click", fn);
    };
    let body = "";
    if (c.phase === "read" && !closePlayable(p)) c.phase = "tooshort";

    if (c.phase === "read" || c.phase === "tooshort") {
      const isDaily = daily.file === gameState.source.file;
      const unread = !firstReadDay(gameState.source);
      const skipTo = MODE_LABELS[gameState.afterRead] ? gameState.afterRead : "cloze";
      const intro = c.phase === "tooshort"
        ? "This one is too short for the reading rounds. Read it slowly, then move on to practice."
        : `${unread ? "New poem: read it closely before the memory games. " : ""}Read slowly, as often as you like. Then three short rounds: changed words, missing words, and lines that don't belong.`;
      body = `
        <div class="game-controls">
          ${c.phase === "tooshort"
            ? `<button id="closeReadDoneBtn" class="btn btn-primary btn-sm">I've Read It — Start Practicing</button>`
            : `<button id="closeStartBtn" class="btn btn-primary btn-sm">I've Read It — Hide the Poem</button>
               <button id="closeSkipBtn" class="btn btn-ghost btn-sm" title="Skip the reading rounds for this poem">Skip Ahead to ${MODE_LABELS[skipTo]}</button>`}
          ${isDaily ? `<span class="badge badge-accent">Today's poem</span>` : `<button id="closeDailyBtn" class="btn btn-ghost btn-sm">Go to Today's Poem</button>`}
        </div>
        <div class="status-banner">
          <span>${intro}</span>
          ${streakHtml}
        </div>
        <div class="close-verse">${escapeHtml(p.verse)}</div>
      `;
    } else if (c.phase === "changes") {
      const total = Object.keys(c.changed).length;
      let hits = 0;
      let falseAlarms = 0;
      const verseHtml = c.lines
        .map((line) => {
          if (line.blankLine) return `<div class="cloze-stanza-break"></div>`;
          const inner = line.parts
            .map((tok) => {
              if (tok.space) return tok.raw;
              if (!tok.norm) return escapeHtml(tok.raw);
              const repl = c.changed[tok.key];
              const picked = !!c.picked[tok.key];
              let cls = "close-word";
              let after = "";
              if (c.checked) {
                if (repl && picked) {
                  cls += " is-hit";
                  hits++;
                } else if (repl) cls += " is-missed";
                else if (picked) {
                  cls += " is-false";
                  falseAlarms++;
                }
                if (repl) after = `<span class="word-reveal-pill">(${escapeHtml(tok.word)})</span>`;
              } else if (picked) cls += " is-picked";
              return `<button type="button" class="${cls}" data-close-word="${tok.key}" ${c.checked ? "disabled" : ""}>${closeWordHtml(tok, repl || tok.word)}</button>${after}`;
            })
            .join("");
          return `<div class="cloze-line">${inner}</div>`;
        })
        .join("");
      if (c.checked) c.scores.changes = { got: Math.max(0, hits - falseAlarms), outOf: total };
      const pickedCount = Object.values(c.picked).filter(Boolean).length;
      body = `
        <div class="game-controls">
          ${c.checked ? `<button id="closeNextBtn" class="btn btn-primary btn-sm">Next Round</button>` : `<button id="closeCheckBtn" class="btn btn-primary btn-sm">Check (${pickedCount} picked)</button>`}
        </div>
        <div class="status-banner">
          <span><strong>Round 1 of ${closeRoundsTotal(c)}.</strong> ${c.checked ? `You found ${hits} of ${total}${falseAlarms ? `, with ${falseAlarms} wrong pick${falseAlarms === 1 ? "" : "s"}` : ""}. The poet's words are in brackets.` : `${total} words have been swapped for other words from this poem. Click the ones that don't belong.`}</span>
        </div>
        <div class="cloze-verse">${verseHtml}</div>
      `;
    } else if (c.phase === "words") {
      const byKey = {};
      c.lines.forEach((line) => line.parts.forEach((t) => t.key && (byKey[t.key] = { tok: t, line })));
      let right = 0;
      const qHtml = c.questions
        .map((q, qi) => {
          const { tok, line } = byKey[q.key];
          const lineHtml = line.parts
            .map((t) => {
              if (t.space) return t.raw;
              if (t.key !== q.key) return escapeHtml(t.raw);
              return c.checked ? `<strong>${closeWordHtml(t, t.word)}</strong>` : `${escapeHtml(t.prefix)}<span class="close-gap">______</span>${escapeHtml(t.suffix)}`;
            })
            .join("");
          const chosen = c.answers[qi];
          if (c.checked && chosen === q.answer) right++;
          const opts = q.options
            .map((o) => {
              let cls = "close-option";
              if (c.checked) {
                if (o === q.answer) cls += " is-hit";
                else if (o === chosen) cls += " is-missed";
              } else if (o === chosen) cls += " is-picked";
              return `<button type="button" class="${cls}" data-close-q="${qi}" data-close-opt="${escapeHtml(o)}" ${c.checked ? "disabled" : ""}>${escapeHtml(o)}</button>`;
            })
            .join("");
          return `<div class="close-question"><div class="close-question-line">${lineHtml}</div><div class="close-options">${opts}</div></div>`;
        })
        .join("");
      if (c.checked) c.scores.words = { got: right, outOf: c.questions.length };
      const answered = Object.keys(c.answers).length;
      body = `
        <div class="game-controls">
          ${c.checked ? `<button id="closeNextBtn" class="btn btn-primary btn-sm">${c.lineItems.length ? "Next Round" : "See My Result"}</button>` : `<button id="closeCheckBtn" class="btn btn-primary btn-sm" ${answered < c.questions.length ? "disabled" : ""}>Check</button>`}
        </div>
        <div class="status-banner">
          <span><strong>Round 2 of ${closeRoundsTotal(c)}.</strong> ${c.checked ? `${right} of ${c.questions.length} right.` : "Which word did the poet use? Every choice appears somewhere in the poem."}</span>
        </div>
        ${qHtml}
      `;
    } else if (c.phase === "lines") {
      const fakes = c.lineItems.filter((x) => x.fake).length;
      let found = 0;
      let wrong = 0;
      const rows = c.lineItems
        .map((item, i) => {
          const picked = !!c.linePicks[i];
          let cls = "close-line-option";
          if (c.checked) {
            if (item.fake && picked) {
              cls += " is-hit";
              found++;
            } else if (item.fake) cls += " is-missed";
            else if (picked) {
              cls += " is-false";
              wrong++;
            }
          } else if (picked) cls += " is-picked";
          return `<button type="button" class="${cls}" data-close-line="${i}" ${c.checked ? "disabled" : ""}>${escapeHtml(item.text)}${c.checked && item.fake ? ` <span class="word-reveal-pill">(from another poem)</span>` : ""}</button>`;
        })
        .join("");
      if (c.checked) c.scores.lines = { got: Math.max(0, found - wrong), outOf: fakes };
      body = `
        <div class="game-controls">
          ${c.checked ? `<button id="closeNextBtn" class="btn btn-primary btn-sm">See My Result</button>` : `<button id="closeCheckBtn" class="btn btn-primary btn-sm">Check</button>`}
        </div>
        <div class="status-banner">
          <span><strong>Round 3 of 3.</strong> ${c.checked ? `You caught ${found} of ${fakes}${wrong ? `, and doubted ${wrong} real line${wrong === 1 ? "" : "s"}` : ""}.` : `${fakes} of these lines come from a different poem. Click the ones that don't belong.`}</span>
        </div>
        <div class="close-line-list">${rows}</div>
      `;
    } else if (c.phase === "done") {
      const label = { changes: "Changed words", words: "Missing words", lines: "Lines that don't belong" };
      const parts = Object.entries(c.scores)
        .map(([k, s]) => `<li>${label[k]}: <strong>${s.got} / ${s.outOf}</strong></li>`)
        .join("");
      body = `
        <div class="result-banner is-pass"><strong>${c.pct}%</strong> on this reading. ${escapeHtml(streakHtml.replace(/<[^>]+>/g, ""))}</div>
        <ul class="close-summary">${parts}</ul>
        <div class="game-controls">
          <button id="closeToClozeBtn" class="btn btn-primary btn-sm">Warm Up: Gentle Cloze</button>
          <button id="closeToGhostBtn" class="btn btn-ghost btn-sm">Start Memorizing: Ghost Letters</button>
          <button id="closeAgainBtn" class="btn btn-ghost btn-sm">Read It Again</button>
          ${daily.file === gameState.source.file ? "" : `<button id="closeDailyBtn" class="btn btn-ghost btn-sm">Go to Today's Poem</button>`}
        </div>
        <p style="color:var(--muted)">Move on now, or come back tomorrow: from then on this poem opens in the practice games.</p>
        <div class="close-verse">${escapeHtml(p.verse)}</div>
      `;
    }

    gameStage.innerHTML = `${renderGameHeader(p)}${body}`;

    bind("closeStartBtn", () => {
      startClose(p);
      renderGame();
    });
    bind("closeDailyBtn", () => preparePoem(daily));
    const goPractice = (mode, how) => {
      markRead(gameState.source, how);
      setMode(mode);
      renderGame();
    };
    bind("closeSkipBtn", () => goPractice(MODE_LABELS[gameState.afterRead] ? gameState.afterRead : "cloze", "skip"));
    bind("closeReadDoneBtn", () => goPractice(MODE_LABELS[gameState.afterRead] ? gameState.afterRead : "cloze", "close"));
    bind("closeToClozeBtn", () => goPractice("cloze", "close"));
    bind("closeToGhostBtn", () => goPractice("ghost", "close"));
    bind("closeAgainBtn", () => {
      resetClose();
      renderGame();
    });
    bind("closeCheckBtn", () => {
      c.checked = true;
      renderGame();
    });
    bind("closeNextBtn", () => {
      c.checked = false;
      if (c.phase === "changes") c.phase = "words";
      else if (c.phase === "words" && c.lineItems.length) c.phase = "lines";
      else finishClose(p);
      renderGame();
    });
    gameStage.querySelectorAll("[data-close-word]").forEach((btn) => {
      btn.addEventListener("click", () => {
        c.picked[btn.dataset.closeWord] = !c.picked[btn.dataset.closeWord];
        renderGame();
      });
    });
    gameStage.querySelectorAll("[data-close-opt]").forEach((btn) => {
      btn.addEventListener("click", () => {
        c.answers[Number(btn.dataset.closeQ)] = btn.dataset.closeOpt;
        renderGame();
      });
    });
    gameStage.querySelectorAll("[data-close-line]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const i = Number(btn.dataset.closeLine);
        c.linePicks[i] = !c.linePicks[i];
        renderGame();
      });
    });
  }

  // ---------- My Progress ----------
  function practiceRecord(rec) {
    const source = poems.find((x) => x.file === rec.file);
    if (!source) return;
    if (hasVersionChoice(source) && gameState.version !== rec.version) {
      gameState.version = rec.version;
      localStorage.setItem(VERSION_KEY, gameState.version);
    }
    setMode(LADDER[rec.step] === "recite" ? "recite" : "ghost");
    preparePoem(source);
  }

  function renderProgress() {
    const all = loadProgress();
    const entries = Object.entries(all).map(([key, rec]) => Object.assign({ key }, rec));
    const due = entries.filter(isDue).sort((a, b) => a.due.localeCompare(b.due));
    const learning = entries.filter((r) => !r.due).sort((a, b) => (b.last || "").localeCompare(a.last || ""));
    const scheduled = entries.filter((r) => r.due && !isDue(r)).sort((a, b) => a.due.localeCompare(b.due));

    const row = (r) => `
      <article class="notebook-card progress-card">
        <div class="notebook-card-top">
          <div>
            <strong>${escapeHtml(r.title || r.file)}</strong> — ${escapeHtml(r.author || "")}
            <span class="badge" style="margin-left:0.4rem">${r.version === "modern" ? "Modern" : "Classic"}</span>
            <div class="game-progress-line">Step ${r.step + 1} of ${LADDER.length}: ${LADDER_LABELS[LADDER[r.step]]} · ${dueLabel(r)}${r.best ? ` · best ${Math.round(r.best * 100)}%` : ""}</div>
          </div>
          <div style="display:flex;gap:0.4rem">
            <button class="btn btn-primary btn-sm progress-practice" data-key="${escapeHtml(r.key)}">${isDue(r) ? "Review" : "Practice"}</button>
            <button class="btn btn-ghost btn-sm progress-remove" data-key="${escapeHtml(r.key)}">Remove</button>
          </div>
        </div>
      </article>
    `;
    const section = (title, list, empty) => `
      <h3 class="progress-heading">${title} <span class="badge">${list.length}</span></h3>
      ${list.length ? list.map(row).join("") : `<p style="color:var(--muted)">${empty}</p>`}
    `;

    gameStage.innerHTML = `
      <div class="game-header">
        <div>
          <h2>My Progress</h2>
          <div class="game-subtitle">Poems you have checked in Ghost Letters or Full Recitation. Saved in this browser only.</div>
        </div>
      </div>
      ${section("Due for review", due, "Nothing is due today.")}
      ${section("Learning", learning, "Check your lines in Ghost Letters to start a poem on the ladder.")}
      ${section("Scheduled", scheduled, "Pass a full recitation and the poem is scheduled for review after 1, 3, 7, 21 and 60 days.")}
    `;

    gameStage.querySelectorAll(".progress-practice").forEach((btn) => {
      btn.addEventListener("click", () => {
        const rec = loadProgress()[btn.dataset.key];
        if (rec) practiceRecord(rec);
      });
    });
    gameStage.querySelectorAll(".progress-remove").forEach((btn) => {
      btn.addEventListener("click", () => {
        const store = loadProgress();
        const rec = store[btn.dataset.key];
        if (!rec || !confirm(`Remove your progress for "${rec.title}"?`)) return;
        delete store[btn.dataset.key];
        saveProgress(store);
        renderGame();
      });
    });
  }

  function renderNotebook() {
    const list = getRemixes();
    const cardsHtml = list.length
      ? list
          .map(
            (r) => `
          <article class="notebook-card">
            <div class="notebook-card-top">
              <div>
                <strong>After "${escapeHtml(r.baseTitle)}"</strong> by ${escapeHtml(r.baseAuthor)}
                <span class="badge badge-accent" style="margin-left:0.4rem">${escapeHtml(r.mode)}</span>
                <span class="badge" style="margin-left:0.25rem">${escapeHtml(r.createdAt)}</span>
              </div>
              <div style="display:flex;gap:0.4rem">
                <button class="btn btn-ghost btn-sm copy-remix" data-id="${r.id}">Copy</button>
                <button class="btn btn-ghost btn-sm del-remix" data-id="${r.id}">Delete</button>
              </div>
            </div>
            <div class="compare-verse">${escapeHtml(r.text)}</div>
          </article>
        `
          )
          .join("")
      : `<p style="color:var(--muted)">No saved remixes yet. Play Gentle Cloze, Line Scramble, or Ghost Letters and save your version to collect your co-created poems here.</p>`;

    gameStage.innerHTML = `
      <div class="game-header">
        <div>
          <h2>My Remix Notebook</h2>
          <div class="game-subtitle">Every alternate word, reordered stanza, or personal version saved locally in your browser.</div>
        </div>
      </div>
      <div>${cardsHtml}</div>
    `;

    gameStage.querySelectorAll(".copy-remix").forEach((btn) => {
      btn.addEventListener("click", () => {
        const item = list.find((x) => x.id === Number(btn.dataset.id));
        if (item && navigator.clipboard) {
          navigator.clipboard.writeText(item.text);
          btn.textContent = "Copied!";
          setTimeout(() => (btn.textContent = "Copy"), 1200);
        }
      });
    });
    gameStage.querySelectorAll(".del-remix").forEach((btn) => {
      btn.addEventListener("click", () => deleteRemix(Number(btn.dataset.id)));
    });
  }

  // Wire controls
  document.querySelectorAll(".mode-pill").forEach((pill) => {
    pill.addEventListener("click", () => {
      const mode = pill.dataset.mode;
      if (PRACTICE_MODES.includes(mode)) {
        gameState.afterRead = mode;
        if (gameState.source) markRead(gameState.source, "skip");
      }
      setMode(mode);
      renderGame();
    });
  });

  playSearchInput.addEventListener("input", (e) => populatePlaySelect(e.target.value));
  playPoemSelect.addEventListener("change", (e) => {
    const p = poems.find((x) => x.id === Number(e.target.value));
    if (p) openPoem(p);
  });
  playRandomBtn.addEventListener("click", () => {
    const p = poems[Math.floor(Math.random() * poems.length)];
    if (p) openPoem(p);
  });
  playShortBtn.addEventListener("click", () => {
    const shorts = poems.filter((p) => p.verse_lines <= 10);
    const p = shorts[Math.floor(Math.random() * shorts.length)] || poems[0];
    if (p) openPoem(p);
  });

  window.AnthologyGames = {
    loadPoem(poemId) {
      const p = poems.find((x) => x.id === poemId);
      if (p) {
        openPoem(p);
      }
    },
  };

  updateRemixBadge();
  updateDueBadge();
  populatePlaySelect();
  openPoem(gameState.poem);
})();
